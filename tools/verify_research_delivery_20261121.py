"""Check final research artifacts and numerical/capacity invariants."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from urllib.parse import unquote

import numpy as np
import pandas as pd
from scipy.special import expit, logit
from sklearn.metrics import roc_auc_score
import pymupdf

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/progress/2026-11-21'


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    r=read(OUT/'research-results.json')
    assert not r['protected_test_inference']
    for seed,proof in r['provenance'].items():
        assert all(proof['matched_exposure'].values())
        assert proof['inference_roles']==['val','boundary']
        assert proof['training_summary']['budget_completed']
        assert proof['training_summary']['optimizer_updates']==2400
        for checkpoint in proof['checkpoints'].values():
            for path_key,hash_key in [('checkpoint','checkpoint_sha256'),('validation_path','validation_sha256'),
                                      ('development_path','development_sha256')]:
                assert digest(ROOT/checkpoint[path_key])==checkpoint[hash_key]
    for stage,seeds in r['by_stage'].items():
        for seed,entry in seeds.items():
            assert entry['airogs']['images']==773 and entry['airogs']['positives']==380
            assert entry['pooled']['images']==2053 and entry['pooled']['positives']==814
            if stage=='budget_end':
                assert entry['updates']=={'e':2400,'r':2400}
            for cohort in ('airogs','pooled'):
                k=int(np.ceil(.1*entry[cohort]['images']))
                for policy,counts in entry[cohort]['scenarios']['observed']['policies'].items():
                    c=counts['photo_counts']
                    assert c['reviewed']==k
                    assert c['fn_before']==c['fn_remaining']+c['fn_captured']
                    assert c['fp_before']==c['fp_remaining']+c['fp_captured']
                    assert c['errors_remaining']==c['fn_remaining']+c['fp_remaining']
                    if 'negative_risk' in policy:
                        assert c['fp_captured']==0
            for scenario in entry['airogs']['scenarios'].values():
                for policy,values in scenario['policies'].items():
                    assert np.isclose(values['expected_final_fn_per1000'],
                                      values['remaining_fn_per1000']+.14*values['review_positives_per1000'])
                    assert np.isclose(values['expected_final_fp_per1000'],
                                      values['remaining_fp_per1000']+.036*values['review_negatives_per1000'])
    frozen=read(OUT/'frozen-development-candidates.json')
    reconstructed=0
    for stage,seeds in frozen['candidates'].items():
        for seed,rule in seeds.items():
            parts=[]
            for model,record in rule['models'].items():
                checkpoint=ROOT/record['path']
                assert digest(checkpoint)==record['sha256']
                if model=='e':
                    path=checkpoint.parent.parent/f'development/update_{record["update"]:06d}/predictions.csv'
                else:
                    path=ROOT/r['provenance'][seed]['checkpoints'][str(record['update'])]['development_path']
                frame=pd.read_csv(path,float_precision='round_trip')
                frame=frame.loc[frame.source.eq('airogs-light-v2') & frame.condition.eq('original')].sort_values('sample_id')
                parts.append(frame.rename(columns={'prediction':model}))
            assert list(parts[0].sample_id)==list(parts[1].sample_id)
            fit=rule['posterior_fit']
            logits=logit(np.clip(np.column_stack([parts[0].e,parts[1].r]),1e-6,1-1e-6))
            features=(logits-np.array(fit['scaler_mean']))/np.array(fit['scaler_scale'])
            p=expit(features@np.array(fit['coefficients'])+fit['intercept'])
            y=parts[0].label.to_numpy()==1
            t=rule['classification_threshold']
            called=p>t
            uncertainty=-abs(logit(np.clip(p,1e-6,1-1e-6))-logit(t))
            retained=np.ones(len(p),bool)
            retained[np.argsort(-uncertainty,kind='stable')[:78]]=False
            expected=r['by_stage'][stage][seed]['airogs']
            counts=expected['scenarios']['observed']['policies']['stack_uncertainty']['photo_counts']
            assert int((retained & y & ~called).sum())==counts['fn_remaining']
            assert int((retained & ~y & called).sum())==counts['fp_remaining']
            assert np.isclose(roc_auc_score(y,p),expected['auc']['stack'])
            reconstructed+=1
    paths=[ROOT/f'README{suffix}.md' for suffix in ('','.en')]
    paths += [ROOT/f'docs/{folder}/README{suffix}.md' for folder in ('progress',) for suffix in ('','.en')]
    paths += [ROOT/f'docs/operations/next-steps{suffix}.md' for suffix in ('','.en')]
    paths += [OUT/f'research-synthesis.{lang}.md' for lang in ('zh','en')]
    missing=[]
    for path in paths:
        text=path.read_text(encoding='utf-8')
        for raw in re.findall(r'\]\(([^\n)]+)\)',text):
            if raw.startswith(('http:','https:','#','mailto:')):
                continue
            target=unquote(raw.strip('<>').split('#',1)[0])
            if target and not (path.parent/target).exists():
                missing.append(dict(document=path.relative_to(ROOT).as_posix(),target=target))
    assert not missing,missing
    rendered=read(OUT/'render-verification.json')
    artifacts={}
    for lang in ('zh','en'):
        for extension in ('md','tex','pdf'):
            path=OUT/f'research-synthesis.{lang}.{extension}'
            assert path.stat().st_size>1000
            artifacts[path.name]=digest(path)
        assert not rendered[lang]['layout_warnings'],rendered[lang]['layout_warnings']
        doc=pymupdf.open(OUT/f'research-synthesis.{lang}.pdf')
        extracted='\n'.join(page.get_text() for page in doc)
        assert '\ufffd' not in extracted and all(page.get_text().strip() for page in doc)
        for seed in ('20261115','20261116','20261117'):
            assert seed in extracted
        assert len(doc)==rendered[lang]['pages']
    loader=read(OUT/'validation-loader-verification.json')
    replay=read(OUT/'resume-verification.json')
    assert loader['validation_tensors_exact'] and replay['all_training_records_exact']
    inventory=read(OUT/'disc-review-inventory.json')
    assert not inventory['reviewer_labels_available']
    assert sum(inventory['roles'].values())==inventory['images']
    record=dict(passed=True,protected_test_inference=False,
                three_seed_training_exposure_matched=True,review_capacity_checked=True,
                human_replacement_equations_checked=True,selected_and_final_updates_separate=True,
                bilingual_links_valid=True,pdf_text_and_layout_checks_passed=True,
                frozen_classifiers_reconstructed=reconstructed,
                blinded_reader_annotations_pending=True,artifact_sha256=artifacts)
    (OUT/'delivery-verification.json').write_text(json.dumps(record,indent=2),encoding='utf-8')
    print(json.dumps(record,indent=2))


if __name__=='__main__':
    main()
