"""Validation-fitted policies, geometry fidelity and paired development comparisons."""
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.special import logit
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools.analyze_expansion_results_20261113 import group_weights, weighted_metrics
from training.disc_analysis import METRICS, stable_order
from training.disc_quality import split_guard

OLD = ROOT/'runs/disc_quality_20261122'
OUT = ROOT/'docs/progress/2026-11-30'
SEEDS = (20261115, 20261116, 20261117)


def fit_gain(val, dev, target, local):
    columns = ['z', 'abs_z', 'squared_z']
    if local:
        columns += ['disc_' + metric for metric in METRICS] + ['diameter_model_px']
    model = make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), Ridge(alpha=10))
    return model.fit(val[columns], target).predict(dev[columns])


def threshold(frame, key):
    return np.quantile(frame.loc[frame.label.eq(0), key], .95, method='higher')


def plot_coverage(rows):
    frame = pd.DataFrame(rows)
    frame['risk'] = 100*frame.errors/frame.images
    curves = frame.groupby(['method','coverage']).risk.mean()
    for lang, labels in [('en',['Whole-image q','Local sharpness','Disease score','Disease score + q + local']),
                         ('zh',['整图质量分','局部锐度','疾病分数','疾病分数＋整图质量＋局部指标'])]:
        image = Image.new('RGB',(1250,420),'white')
        draw = ImageDraw.Draw(image)
        font = ImageFont.truetype('msyh.ttc' if lang=='zh' else 'arial.ttf',24)
        draw.text((45,8),'保留照片的错误率（%）' if lang=='zh' else 'Error in retained set (%)',font=font,fill='#253640')
        for percent in range(0,13,3):
            height = 330-21*percent
            draw.line((85,height,840,height),fill='#d6dddf',width=1)
            draw.text((62,height),str(percent),font=font,fill='#445560',anchor='rm')
        for percent in (50,70,80,90,100):
            draw.text((85+15*(percent-50),352),str(percent),font=font,fill='#445560',anchor='mm')
        draw.text((460,391),'自动保留的照片（%）' if lang=='zh' else 'Photographs retained (%)',font=font,fill='#253640',anchor='mm')
        for i,(method,label,color) in enumerate(zip(['q_alone','disc_sharpness_alone','disease','q_and_disc'],
                labels,['#a15b34','#78508a','#126a68','#2683af'])):
            curve = curves.loc[method]
            points = [(85+15*(c*100-50),330-21*risk) for c,risk in curve.items()]
            draw.line(points,fill=color,width=5 if i==2 else 3)
            for x,y in points:
                draw.ellipse((x-4,y-4,x+4,y+4),fill=color)
            y = 85+52*i
            draw.line((860,y,884,y),fill=color,width=4)
            draw.text((895,y),label,font=font,fill='#253640',anchor='lm')
        image.save(OUT/f'risk-coverage.{lang}.png')


def main():
    features = pd.read_csv(OLD/'completion/disc_features.csv')
    tx = pd.read_csv(OUT/'transmission-predictions.csv')
    table = features.merge(tx, on=['related_group','sample_id','split'], validate='one_to_one')
    split_guard(table)
    assert len(table) == len(features) == len(tx) == 1540
    assert table.filter(regex='_bytes$').to_numpy().max() <= 8192
    n_fallback = int(sum(~table.loc[table.split.eq('boundary'), 'paired_roi']))
    rankings = pd.read_csv(OLD/'completion/ranking_scores.csv')
    details, error_ranks, retained, changes, drift = [], [], [], {}, []
    auc_changes = []

    def compare(name, difference):
        changes.setdefault(name, []).append(difference)

    for seed in SEEDS:
        roles = {}
        for role in ('val','boundary'):
            baseline = pd.read_csv(OLD/f'baseline_{seed}_{role}.csv')
            cols = ['related_group','sample_id','label','q_eyeq','e','r']
            roles[role] = table.loc[table.split.eq(role)].merge(baseline[cols],
                on=['sample_id','related_group'], validate='one_to_one').sort_values('sample_id')
        val, dev = roles['val'], roles['boundary']
        assert len(val) == 767 and len(dev) == 773
        y = dev.label.to_numpy()
        groups = dev.related_group.to_numpy()
        e_cut, r_cut = threshold(val, 'e'), threshold(val, 'r')
        for frame in (val, dev):
            frame['z'] = logit(frame.e.clip(1e-6,1-1e-6)) - logit(e_cut)
            frame['abs_z'] = frame.z.abs()
            frame['squared_z'] = frame.z**2
            rerun = frame[f'original_{seed}']
            drift.append(dict(seed=seed, split=frame.split.iat[0], max_abs=float(abs(rerun-frame.e).max()),
                              changed_calls=int(((rerun > e_cut) != (frame.e > e_cut)).sum())))

        risk_data = rankings[rankings.seed.eq(seed)].pivot(index='sample_id', columns='scheme', values='risk').loc[dev.sample_id]
        err = ((dev.e.to_numpy() > e_cut) != y)
        weights = group_weights(groups,2000,20261130)
        auc_changes.append(weighted_metrics(err.astype(int),risk_data.q_and_disc.to_numpy(),weights)['auc']
                           - weighted_metrics(err.astype(int),risk_data.q.to_numpy(),weights)['auc'])
        risk_data['q_alone'] = -dev.q_eyeq.to_numpy()
        sharp = 'disc_log_laplacian_variance'
        risk_data['disc_sharpness_alone'] = -dev[sharp].fillna(val[sharp].median()).to_numpy()
        for name in ('disease','q','disc','q_and_disc','q_alone','disc_sharpness_alone'):
            risk = risk_data[name].to_numpy()
            order = stable_order(risk, dev.sample_id)
            error_ranks.append(dict(seed=seed, method=name, error_auc=roc_auc_score(err,risk)))
            for coverage in (.5,.7,.8,.9,1):
                keep = order[len(order)-int(np.floor(coverage*len(order))):]
                retained.append(dict(seed=seed,method=name,coverage=coverage,images=len(keep),errors=int(err[keep].sum())))

        def record(task, name, calls, count, byte_count=None):
            details.append(dict(seed=seed,task=task,method=name,fn=int(sum((y==1)&~calls)),
                                fp=int(sum((y==0)&calls)),actions=count,mean_bytes=byte_count))

        # Switch to R for a fixed number of development photographs. Fit paired error reduction on val.
        v_err = ((val.e > e_cut) != val.label).astype(int)
        v_alt = ((val.r > r_cut) != val.label).astype(int)
        calls = {}
        slots = int(np.ceil(.2*len(dev)))
        for name in ('e_only','r_all','score','score_local'):
            use = np.zeros(len(dev), dtype=bool)
            if name == 'r_all':
                use[:] = True
            elif name != 'e_only':
                benefit = fit_gain(val, dev, v_err-v_alt, name=='score_local')
                use[stable_order(benefit, dev.sample_id)[:slots]] = True
            calls[name] = np.where(use, dev.r > r_cut, dev.e > e_cut)
            record('compute',name,calls[name],int(sum(use)))
        compare('compute_local_minus_score_errors',
                (calls['score_local']!=y).astype(int) - (calls['score']!=y).astype(int))

        # Packet choice happens on the device using the existing original-image E score.
        primary = {}
        uniform, disc = (f'{m}_{seed}' for m in ('uniform','disc'))
        gain = ((val[uniform]>e_cut)!=val.label).astype(int) - ((val[disc]>e_cut)!=val.label).astype(int)
        for name in ('original','uniform','base_only','disc','off_disc','switch_score','switch_local'):
            if name.startswith('switch'):
                use = dev.paired_roi & (fit_gain(val,dev,gain,name=='switch_local')>0)
                score = np.where(use,dev[disc],dev[uniform])
                sizes = np.where(use,dev.disc_bytes,dev.uniform_bytes)
                n = int(use.sum())
            else:
                score = dev[f'{name}_{seed}'].to_numpy()
                sizes = None if name=='original' else dev[name+'_bytes']
                n = int(dev.paired_roi.sum()) if name in ('disc','off_disc') else 0
            pred = score > e_cut
            primary[name] = (pred!=y).astype(int)
            record('transmission',name,pred,n,None if sizes is None else float(np.mean(sizes)))
            details[-1]['disease_auc'] = roc_auc_score(y,score)
            if not name.startswith('switch'):
                cut = threshold(val,f'{name}_{seed}')
                record('transmission_recalibrated',name,score>cut,n)
        for a,b in [('disc','uniform'),('disc','base_only'),('disc','off_disc'),('switch_local','switch_score'),('switch_local','uniform')]:
            compare(f'{a}_minus_{b}_errors',primary[a]-primary[b])
        delta = primary['disc'] - primary['base_only']
        for name, flag in [('tile_corrects',delta==-1),('tile_harms',delta==1)]:
            details.append(dict(seed=seed,task='paired_tile_flips',method=name,
                                positive=int(sum(flag & (y==1))), negative=int(sum(flag & (y==0)))))

    intervals = {}
    for name, rows in changes.items():
        dif = np.mean(rows, axis=0)
        repeats = (weights@dif) / weights.sum(axis=1) * len(dif)
        intervals[name] = dict(mean=float(dif.sum()),paired_95=np.percentile(repeats,[2.5,97.5]).tolist())
    geometry = pd.read_csv(OUT/'geometry-fidelity.csv')
    assert geometry.groupby('method').size().eq(229).all()
    pivot = geometry.pivot(index='sample_id',columns='method',values='disc_mae')
    distribution = {key:dev[key].quantile([.1,.5,.9]).to_list() for key in
                    ['q_eyeq','disc_log_laplacian_variance','whole_log_laplacian_variance']}
    error_auc = pd.DataFrame(error_ranks).pivot(index='seed', columns='method', values='error_auc')
    result = dict(seeds=SEEDS, development_images=len(dev),positive=int(y.sum()),groups=len(set(groups)),
                  error_auc_local_added_to_score_and_q=dict(mean=float((error_auc.q_and_disc-error_auc.q).mean()),
                      paired_95=np.percentile(np.mean(auc_changes,axis=0),[2.5,97.5]).tolist()),
                  fallback_images=n_fallback, budget_bytes=8192, score_drift=drift,
                  development_quantiles_10_50_90=distribution,paired_differences=intervals,
                  geometry_mean=geometry.groupby('method')[['disc_mae','field_outside_disc_mae','bytes']].mean().to_dict('index'),
                  geometry_lower_disc_mae={m:int((pivot[m]<pivot.uniform).sum()) for m in ['expert','predicted']})
    (OUT/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    for filename,rows in [('decision-metrics',details),('error-ranking',error_ranks),('risk-coverage',retained)]:
        pd.DataFrame(rows).to_csv(OUT/f'{filename}.csv',index=False)
    plot_coverage(retained)


if __name__=='__main__':
    main()
