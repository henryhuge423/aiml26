"""Reproduce light capture experiments using previously explored paired data."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile

import cv2
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
from scipy.stats import binomtest
from sklearn.metrics import balanced_accuracy_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from training.retake_policy import capture_action, three_way_costs

OUT = ROOT / 'docs/progress/2026-11-29'
LOCAL = ROOT / 'runs/capture_feasibility_20261129'
PAIR_FILE = ROOT / 'runs/degradation_pilot_20261111/real_pairs_quality.csv'
METRIC_FILE = ROOT / 'docs/progress/2026-11-13/training-results/degradation-pair-statistics.csv'
ARCHIVES = {'Real Fundus': ROOT / 'data/external/real_fundus/Real_Fundus.zip',
            'HRF same-eye': ROOT / 'data/external_quality/HRF_allQuality.zip'}


def sha256(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(4 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')


def order_key(pair):
    return hashlib.sha256(f'20261129:{pair}'.encode()).hexdigest()


def wilson_correct(k, n):
    interval = binomtest(k, n).proportion_ci(confidence_level=.95, method='exact')
    return [interval.low, interval.high]


def quality_experiments():
    pairs = pd.read_csv(PAIR_FILE, dtype={'pair_id': str})
    assert len(pairs) == 138 and not pairs.duplicated(['source', 'pair_id']).any()
    metrics = pd.read_csv(METRIC_FILE, dtype={'pair_id': str})
    metrics['source'] = metrics.source.str.replace(' development', '', regex=False)
    for version, suffix in [('real_low', 'low'), ('high', 'high')]:
        sub = metrics.loc[metrics.version.eq(version)].drop(columns='version')
        sub = sub.rename(columns={c: f'{c}_{suffix}' for c in sub if c not in ('source', 'pair_id')})
        pairs = pairs.merge(sub, on=['source', 'pair_id'], how='left', validate='one_to_one')
    assert pairs.notna().all().all()
    real_ids = sorted(pairs.loc[pairs.source.eq('Real Fundus'), 'pair_id'], key=order_key)
    calibration = set(real_ids[:60])
    pairs['role'] = np.where(pairs.source.eq('HRF same-eye'), 'cross_source_replay',
                             np.where(pairs.pair_id.isin(calibration), 'calibration', 'within_source_replay'))
    cal = pairs[pairs.role.eq('calibration')]
    q = np.r_[cal.q_low, cal.q_high]
    y = np.r_[np.zeros(len(cal)), np.ones(len(cal))]
    candidates = np.r_[np.unique(q)[0] - 1e-9,
                       (np.unique(q)[1:] + np.unique(q)[:-1]) / 2,
                       np.unique(q)[-1] + 1e-9]
    accuracy = np.array([balanced_accuracy_score(y, q >= t) for t in candidates])
    # Fixed tie rule: median of all equally good cutoffs, never use replay labels.
    threshold = float(np.median(candidates[np.isclose(accuracy, accuracy.max())]))
    q_refs = {'threshold': threshold, 'calibration_balanced_accuracy': float(accuracy.max()),
              'calibration_pair_ids': real_ids[:60], 'replay_pair_ids': real_ids[60:],
              'split_note': 'All pairs were explored previously. This split is a replay, not independent validation.'}
    hint_cutoffs = {metric: np.quantile(cal[f'{metric}_high'], [.1, .9]).tolist()
                    for metric in ['mean_luminance', 'green_laplacian_variance', 'green_contrast_std']}
    result = {}
    for role, group in pairs.groupby('role', sort=False):
        entry = {'n_pairs': len(group), 'sources': group.source.unique().tolist()}
        for name, low, high in [('q', group.q_low, group.q_high),
                               ('sharpness', group.green_laplacian_variance_low, group.green_laplacian_variance_high),
                               ('contrast', group.green_contrast_std_low, group.green_contrast_std_high)]:
            selected = (high > low).astype(float) + .5 * (high == low)
            entry[name] = {'higher_reference_selected': float(selected.sum()), 'rate': float(selected.mean()),
                           'ties': int((high == low).sum()),
                           'exact_95pct': wilson_correct(int(selected.sum()), len(group)) if not (high == low).any() else None}
        for first in ['low', 'high']:
            retakes = accepted_high = unresolved = false_reject_high = accepted_low = 0
            for row in group.itertuples():
                values = [getattr(row, 'q_' + first), getattr(row, 'q_' + ('high' if first == 'low' else 'low'))]
                stage = capture_action(values[:1], threshold)
                needs = stage['action'] == 'retake'
                if needs:
                    retakes += 1
                    stage = capture_action(values, threshold)
                best_label = first if stage['best_capture_index'] == 0 else ('high' if first == 'low' else 'low')
                unresolved += stage['action'] == 'refer'
                accepted_high += stage['action'] == 'auto' and best_label == 'high'
                accepted_low += stage['action'] == 'auto' and best_label == 'low'
                false_reject_high += first == 'high' and needs
            entry[first + '_first'] = {'retakes': retakes, 'accepted_reference_high': accepted_high,
                                       'accepted_reference_low': accepted_low, 'unresolved': unresolved,
                                       'quality_false_rejection_of_reference_high': false_reject_high}
        entry['random_first_expected'] = {
            key: float((entry['low_first'][key] + entry['high_first'][key]) / 2)
            for key in ['retakes', 'accepted_reference_high', 'accepted_reference_low', 'unresolved']}
        hints = []
        for row in group.itertuples():
            tags = []
            if row.q_low < threshold:
                if row.mean_luminance_low < hint_cutoffs['mean_luminance'][0]: tags.append('check_exposure_dark')
                if row.mean_luminance_low > hint_cutoffs['mean_luminance'][1]: tags.append('check_exposure_bright')
                if row.green_laplacian_variance_low < hint_cutoffs['green_laplacian_variance'][0]: tags.append('check_focus_or_opacity')
                if row.green_contrast_std_low < hint_cutoffs['green_contrast_std'][0]: tags.append('check_contrast_or_illumination')
                if not tags: tags.append('manual_capture_check')
            hints.extend(tags)
        entry['low_capture_hint_counts_nonexclusive'] = pd.Series(hints).value_counts().to_dict()
        result[role] = entry
    pairs.to_csv(OUT / 'paired-replay.csv', index=False)
    return {'quality_threshold': q_refs, 'hint_cutoffs': hint_cutoffs, 'cohorts': result}, pairs


def registration(pairs):
    """Alignment-only feasibility: a low capture registered to another real capture."""
    cv2.setRNGSeed(20261129)
    sift = cv2.SIFT_create(nfeatures=2500)
    matcher = cv2.BFMatcher()
    chosen = pairs[pairs.role.eq('within_source_replay')].head(12)
    records = []
    previews = []
    with ZipFile(ARCHIVES['Real Fundus']) as archive:
        for row in chosen.itertuples():
            images = []
            for name in [row.low_image, row.high_image]:
                with archive.open(name) as stream, Image.open(stream) as im:
                    images.append(np.asarray(ImageOps.pad(im.convert('RGB'), (768, 768))))
            low, high = images
            k1, d1 = sift.detectAndCompute(cv2.cvtColor(low, cv2.COLOR_RGB2GRAY), None)
            k2, d2 = sift.detectAndCompute(cv2.cvtColor(high, cv2.COLOR_RGB2GRAY), None)
            good = [] if d1 is None or d2 is None or len(d2) < 2 else [m for m, n in matcher.knnMatch(d1, d2, k=2) if m.distance < .75 * n.distance]
            entry = {'pair_id': row.pair_id, 'ratio_matches': len(good), 'accepted': False,
                     'inliers': 0, 'inlier_fraction': 0., 'median_reprojection_pixels': None,
                     'p90_reprojection_pixels': None, 'valid_overlap_fraction': None}
            if len(good) >= 12:
                src = np.float32([k1[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
                dst = np.float32([k2[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
                h, mask = cv2.findHomography(src, dst, cv2.RANSAC, 3.)
                if h is not None and mask is not None and np.isfinite(h).all():
                    keep = mask.ravel().astype(bool)
                    errors = np.linalg.norm(cv2.perspectiveTransform(src, h) - dst, axis=2).ravel()[keep]
                    valid = cv2.warpPerspective(np.ones(low.shape[:2], np.uint8), h, (768, 768), flags=cv2.INTER_NEAREST)
                    overlap = float(valid.mean())
                    corners = cv2.perspectiveTransform(np.float32([[0,0],[767,0],[767,767],[0,767]]).reshape(-1,1,2), h)
                    area_ratio = abs(cv2.contourArea(corners)) / (767 * 767)
                    entry.update(inliers=int(keep.sum()), inlier_fraction=float(keep.mean()),
                                 median_reprojection_pixels=float(np.median(errors)),
                                 p90_reprojection_pixels=float(np.quantile(errors, .9)),
                                 valid_overlap_fraction=overlap, projected_area_ratio=float(area_ratio))
                    entry['accepted'] = bool(keep.sum() >= 12 and keep.mean() >= .5 and overlap >= .5 and .5 <= area_ratio <= 2)
                    if entry['accepted'] and len(previews) < 2:
                        warped = cv2.warpPerspective(low, h, (768, 768))
                        alpha = max(row.q_low, 0) / (max(row.q_low, 0) + max(row.q_high, 0))
                        fusion = np.where(valid[..., None].astype(bool), alpha * warped + (1-alpha) * high, high).astype(np.uint8)
                        strip = Image.new('RGB', (4 * 384, 384))
                        for i, data in enumerate([low, high, warped, fusion]):
                            strip.paste(Image.fromarray(data).resize((384, 384)), (384*i, 0))
                        previews.append((row.pair_id, strip))
            records.append(entry)
    pd.DataFrame(records).to_csv(OUT / 'registration.csv', index=False)
    if previews:
        sheet = Image.new('RGB', (1536, len(previews) * 384))
        for i, (_, strip) in enumerate(previews): sheet.paste(strip, (0, i * 384))
        sheet.save(OUT / 'registration-examples.png')
    accepted = [r for r in records if r['accepted']]
    return {'n_pairs': len(records), 'accepted': len(accepted), 'preview_pair_ids': [p for p, _ in previews],
            'median_inlier_fraction_accepted': float(np.median([r['inlier_fraction'] for r in accepted])) if accepted else None,
            'median_reprojection_pixels_accepted': float(np.median([r['median_reprojection_pixels'] for r in accepted])) if accepted else None,
            'note': 'Engineering alignment gate only; residuals are fitted-inlier residuals, not independent anatomical validation. Fusion adds no spatial resolution.'}


def cost_sensitivity():
    rows = []
    for c_r in [1., 3., 5.]:
        for residual in [0., 2., 8.]:
            for rho in [0., .25, .5, .75, 1.]:
                result = three_way_costs(12., rho, residual, retake_cost=c_r, referral_cost=10.)
                rows.append(dict(auto_risk=12., retake_cost=c_r, specialist_cost=10.,
                                 retake_success_probability=rho, residual_risk_after_success=residual,
                                 action=str(result['action']), expected_loss=float(result['expected_loss']),
                                 retake_expected_loss=float(result['costs'][1])))
    pd.DataFrame(rows).to_csv(OUT / 'cost-sensitivity.csv', index=False)
    return {'cases': len(rows), 'units': 'illustrative relative loss units, not money',
            'example': [r for r in rows if r['retake_cost'] == 1 and r['residual_risk_after_success'] == 2],
            'formula': 'retake_loss = c_r + rho*r_success + (1-rho)*c_specialist',
            'break_even_vs_specialist': 'rho > c_r/(c_specialist-r_success), when r_success < c_specialist',
            'retake_oracle_assumed': False, 'empirical_recoverability_estimated': False}


def data_availability():
    grape_path = ROOT / 'data/audit/data_expansion_20261113/grape_source_manifest.csv'
    grape = pd.read_csv(grape_path)
    sizes = grape.groupby(['patient_id', 'eye']).size()
    baseline_path = ROOT / 'runs/disc_quality_20261122/baseline_20261115_boundary.csv'
    baseline = pd.read_csv(baseline_path)
    funpiq = ROOT / 'data/external_quality/funpiq/FunPiQ_v1'
    eyeq = ROOT / 'data/external/eyeq/EyeQ_preprocess/original_img'
    originals = {p.stem: p for p in eyeq.iterdir() if p.suffix.lower() in {'.jpg', '.jpeg', '.png'}}
    imported_path = ROOT / 'data/audit/eyeq_acquisition_20261110/imported_originals.csv'
    imported = pd.read_csv(imported_path, keep_default_na=False)
    imported_by_stem = {Path(row.image).stem: row for row in imported.itertuples()}
    for stem, row in imported_by_stem.items():
        if Path(row.path).is_file():
            originals[stem] = Path(row.path)
    annotations = []
    for source in ('EyeQ', 'BRSET', 'mBRSET'):
        for mask in sorted((funpiq / source).glob('*.png')):
            with Image.open(mask) as im:
                values = np.asarray(im)
                labels = np.unique(values).tolist()
            assert set(labels).issubset({0, 1, 2, 3})
            original = originals.get(mask.stem) if source == 'EyeQ' else None
            imported_row = imported_by_stem.get(mask.stem) if source == 'EyeQ' else None
            original_display = ''
            if original:
                original_display = str(original.relative_to(ROOT) if original.is_relative_to(ROOT) else original).replace('\\', '/')
            annotations.append({'source': source, 'mask': str(mask.relative_to(ROOT)).replace('\\', '/'),
                                'labels': ';'.join(map(str, labels)), 'height': int(values.shape[0]),
                                'width': int(values.shape[1]),
                                'local_eyeq_original': original_display,
                                'eyeq_official_split': imported_row.eyeq_split if imported_row else '',
                                'active_exact_roles': imported_row.active_exact_roles if imported_row else '',
                                'mask_sha256': sha256(mask)})
    pd.DataFrame(annotations).to_csv(OUT / 'annotation-availability.csv', index=False)
    return {'grape': {'images': len(grape), 'patients': int(grape.patient_id.nunique()),
                      'eye_groups': len(sizes), 'eye_groups_with_multiple_visits': int((sizes > 1).sum()),
                      'disease_label_counts': {str(k): int(v) for k, v in grape.label.value_counts().items()},
                      'visit_counts': {str(k): int(v) for k, v in grape.visit.value_counts().items()},
                      'manifest_sha256': sha256(grape_path), 'suitable_for_immediate_retake': False},
            'funpiq': {'mask_counts': {s: sum(r['source'] == s for r in annotations) for s in ('EyeQ','BRSET','mBRSET')},
                       'eyeq_original_filename_matches': sum(bool(r['local_eyeq_original']) for r in annotations),
                       'matched_original_official_splits': {s: sum(bool(r['local_eyeq_original']) and r['eyeq_official_split'] == s for r in annotations) for s in ('train', 'test')},
                       'imported_manifest_sha256': sha256(imported_path),
                       'labels': {'0': 'background', '1': 'good', '2': 'usable', '3': 'bad'},
                       'artifact_type_labels_present': False,
                       'matching_note': 'Filename matches only; coordinate system, identity links, and source split need separate audit.'},
            'airogs_development': {'n': len(baseline), 'q_eyeq_quantiles': {str(k): float(v) for k,v in baseline.q_eyeq.quantile([0,.1,.5,.9,1]).items()},
                                   'expert_overall_quality_annotations': int(baseline.quality_overall_majority.notna().sum()),
                                   'baseline_sha256': sha256(baseline_path)}}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    LOCAL.mkdir(parents=True, exist_ok=True)
    source_hashes = {str(p.relative_to(ROOT)).replace('\\', '/'): sha256(p) for p in [PAIR_FILE, METRIC_FILE]}
    proof = json.loads((PAIR_FILE.parent / 'real_pairs_summary.json').read_text())
    for name, archive in ARCHIVES.items():
        digest = sha256(archive)
        assert digest == proof[name]['archive_sha256']
        source_hashes[str(archive.relative_to(ROOT)).replace('\\', '/')] = digest
    quality, pairs = quality_experiments()
    registration_result = registration(pairs)
    result = {'date': '2026-11-29', 'status': 'completed_light_feasibility', 'quality': quality,
              'registration': registration_result, 'cost_sensitivity': cost_sensitivity(),
              'data_availability': data_availability(),
              'quality_checkpoint_sha256': proof['checkpoint_sha256'],
              'quality_model': 'formal_v3 quality_student validation-selected best checkpoint; not EyeQ v1',
              'new_training_runs': 0, 'new_disease_inference': 0, 'reserved_test_inference': 0,
              'source_hashes': source_hashes}
    write_json(OUT / 'feasibility-results.json', result)
    print(json.dumps({'cohorts': quality['cohorts'], 'registration': registration_result,
                      'data_availability': result['data_availability']}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
