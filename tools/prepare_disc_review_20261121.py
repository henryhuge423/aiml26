"""Prepare blinded disc-visibility review of development photographs only."""
from __future__ import annotations

import json
from pathlib import Path
import shutil
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd

from tools.analyze_research_followup_20261121 import (
    AIROGS, SEEDS, RUN, load_seed, data_for_analysis, sha256, write_json)

OUT = RUN / 'disc_visibility_review'


def main():
    val_reference, dev_reference, _ = data_for_analysis()
    dev = dev_reference.loc[dev_reference.source.eq(AIROGS)].copy()
    joint_misses, both_correct_positive = [], []
    for seed in SEEDS:
        v, d, _ = load_seed(seed, 'validation_selected', val_reference, dev_reference)
        v = v.loc[v.source.eq(AIROGS)]
        d = d.loc[d.source.eq(AIROGS)]
        t = {m: float(np.quantile(v.loc[v.label.eq(0), m], .95, method='higher')) for m in ('e', 'r')}
        joint_misses.append((d.e <= t['e']) & (d.r <= t['r']) & d.label.eq(1))
        both_correct_positive.append((d.e > t['e']) & (d.r > t['r']) & d.label.eq(1))
    dev['shared_miss_seeds'] = np.sum(joint_misses, axis=0)
    dev['correct_positive_seeds'] = np.sum(both_correct_positive, axis=0)
    cases = dev.loc[dev.shared_miss_seeds >= 2].copy()
    controls = dev.loc[dev.correct_positive_seeds.eq(3)].copy()
    matched = []
    matched_cases = {}
    quality_differences = []
    used_groups = set(cases.related_group)
    for _, case in cases.sort_values('sample_id').iterrows():
        available = controls.loc[~controls.related_group.isin(used_groups)]
        if available.empty:
            break
        nearest = available.loc[(available.q_eyeq-case.q_eyeq).abs().idxmin()]
        matched.append(nearest.sample_id)
        matched_cases[nearest.sample_id] = case.sample_id
        quality_differences.append(abs(float(nearest.q_eyeq)-float(case.q_eyeq)))
        used_groups.add(nearest.related_group)
    negatives = dev.loc[dev.label.eq(0) & ~dev.related_group.isin(used_groups)]
    negatives = negatives.sample(n=min(len(cases), len(negatives)), random_state=20261121)
    selected = pd.concat([cases.assign(study_role='shared_miss'),
                          controls.loc[controls.sample_id.isin(matched)].assign(study_role='quality_matched_positive'),
                          negatives.assign(study_role='negative_control')]).sample(frac=1, random_state=20261121)
    assert set(selected['split']) == {'boundary'} and selected.sample_id.is_unique
    OUT.mkdir(parents=True, exist_ok=True)
    image_root = OUT / 'images'
    image_root.mkdir(exist_ok=True)
    rows, keys = [], []
    for i, (_, row) in enumerate(selected.iterrows(), start=1):
        blind_id = f'DV-{i:03d}'
        source = (ROOT/'data'/row.path).resolve()
        assert source.is_relative_to((ROOT/'data').resolve()) and sha256(source) == row.sha256
        target = image_root / f'{blind_id}{source.suffix.lower()}'
        shutil.copyfile(source, target)
        rows.append(dict(blind_id=blind_id, image=target.relative_to(OUT).as_posix(),
                         disc_fully_visible='', cup_assessable='', rim_assessable='',
                         focus_grade='', disc_center_x_fraction='', disc_center_y_fraction='',
                         disc_diameter_fraction_of_image_width='', reviewer_id='', notes=''))
        keys.append(dict(blind_id=blind_id, sample_id=row.sample_id, source=row.source,
                         label=int(row.label), related_group=row.related_group,
                         study_role=row.study_role, q=float(row.q_eyeq),
                         matched_case_sample_id=matched_cases.get(row.sample_id,''),
                         shared_miss_seeds=int(row.shared_miss_seeds), image_sha256=row.sha256))
    worksheet = OUT/'blinded-worksheet.csv'
    key = OUT/'analysis-key-do-not-show-readers.csv'
    pd.DataFrame(rows).to_csv(worksheet, index=False)
    pd.DataFrame(keys).to_csv(key, index=False)
    instructions = {
        'zh': '''# 视盘可判读性盲法标注

只向阅片者提供 images 文件夹和 blinded-worksheet.csv。请在看不到参照标签、模型分数和 analysis-key 文件的情况下标注。视盘是视神经离开眼球的位置，视杯是视盘中央的凹陷，神经视网膜缘是视杯与视盘外缘之间的组织。

disc_fully_visible、cup_assessable、rim_assessable 填 yes / no / unclear。focus_grade 填 good / borderline / poor，针对视盘区域。定位坐标和直径均除以图像宽度或高度，取 0–1；无法定位时留空并记录原因。标注阅片者编号，必要时说明取景、曝光或其他问题。请勿从清晰度推断阴性诊断。

这是一组规则开发病例，用于判断共享漏诊是否与视盘信息缺失相关，并估计区域定位可行性。病例按三个选中模型的结果抽取，并包含全图质量相近的阳性对照和阴性对照；不能据此估计人群中问题的发生率。至少两名阅片者分别标注，分歧单独讨论。还需要独立临床参考才能评价重拍后转诊的准确性。
''',
        'en': '''# Blinded review of optic-disc visibility

Give readers only the images directory and blinded-worksheet.csv. Keep reference labels, model scores, and the analysis-key file hidden. The optic disc is where the optic nerve leaves the eye; the cup is its central depression, and the neuroretinal rim is the tissue between the cup and the disc boundary.

Use yes / no / unclear for disc_fully_visible, cup_assessable, and rim_assessable. Grade focus in the disc region as good / borderline / poor. Normalize center coordinates and diameter by image width or height as applicable, in 0–1. Leave localization blank when it cannot be determined and record the reason. Record reader identity and relevant framing, exposure, or other findings. Clear focus does not establish a negative diagnosis.

These are rule-development cases sampled to study whether shared misses involve missing disc information and whether disc localization is feasible. The set includes positive controls matched on whole-image quality and negative controls; it cannot estimate population prevalence. Use at least two independent readers and adjudicate disagreements separately. Measuring referral accuracy after a retake requires an independent clinical reference.
'''}
    for language, text in instructions.items():
        (OUT/f'README.{language}.md').write_text(text, encoding='utf-8')
    write_json(ROOT/'docs/progress/2026-11-21/disc-review-inventory.json', dict(
        images=len(selected), groups=int(selected.related_group.nunique()),
        roles=selected.study_role.value_counts().to_dict(), reviewer_labels_available=False,
        shared_miss_definition='both architectures miss in at least two matched seeds; validation-selected weights',
        matching='positive controls nearest whole-image quality, without reusing linked groups',
        quality_match_mean_absolute_difference=float(np.mean(quality_differences)),
        quality_match_max_absolute_difference=float(np.max(quality_differences)),
        worksheet=worksheet.relative_to(ROOT).as_posix(), worksheet_sha256=sha256(worksheet),
        analysis_key_sha256=sha256(key), protected_test_inference=False))
    print(f'Prepared {len(selected)} blinded development images at {OUT}', flush=True)


if __name__ == '__main__':
    main()
