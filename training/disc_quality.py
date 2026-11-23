"""Optic-disc geometry and conservative JustRAIGS feature interpretation."""
from dataclasses import dataclass
from pathlib import PurePosixPath
import math
import numpy as np
import pandas as pd

FEATURES = ('ANRS', 'ANRI', 'RNFLDS', 'RNFLDI', 'BCLVS', 'BCLVI', 'NVT', 'DH', 'LD', 'LC')


def source_identifier(value):
    """Normalize a complete identifier; never remove a source or class prefix."""
    text = str(value).replace('\\', '/').strip()
    return PurePosixPath(text).stem.casefold()


def split_guard(rows, allowed=('val', 'boundary')):
    if rows.sample_id.duplicated().any():
        raise ValueError('duplicate sample_id')
    if not set(rows.split).issubset(allowed):
        raise ValueError('protected or unexpected role')
    if rows.related_group.eq('').any() or rows.related_group.isna().any():
        raise ValueError('missing association group')
    if (rows.groupby('related_group').split.nunique() > 1).any():
        raise ValueError('association group crosses roles')


def rim_abnormality(superior, inferior):
    if superior == 1 or inferior == 1:
        return 1
    if superior == 0 and inferior == 0:
        return 0
    return np.nan


def interpret_features(row):
    """Use all graders agreeing with final RG; ignore feature disagreements.

    The official website specifies the initial pair if their referral labels
    agree, otherwise the specialist plus any initial grader agreeing with the
    specialist. Negative photographs carry no feature-absence information.
    """
    if row.get('Final Label') != 'RG':
        return dict.fromkeys(FEATURES, np.nan)
    graders = [g for g in ('G1', 'G2', 'G3') if row.get(f'Label {g}') == 'RG']
    values = {}
    for feature in FEATURES:
        observed = [str(row.get(f'{g} {feature}', '')) for g in graders]
        values[feature] = int(observed[0]) if observed and len(set(observed)) == 1 and observed[0] in ('0', '1') else np.nan
    return values


def join_features(project_rows, label_rows, schema):
    """Join only unique complete source identifiers, preserving all project rows."""
    split_guard(project_rows)
    project = project_rows.copy()
    project['source_image_id'] = project[schema['project_id']].map(source_identifier)
    labels = label_rows.copy()
    labels['_id'] = labels[schema['label_id']].map(source_identifier)
    duplicate_ids = set(labels.loc[labels._id.duplicated(keep=False), '_id'])
    duplicate_ids |= set(project.loc[project.source_image_id.duplicated(keep=False), 'source_image_id'])
    indexed = labels.loc[~labels._id.isin(duplicate_ids)].set_index('_id')
    output = []
    for record in project.to_dict('records'):
        identity = record['source_image_id']
        status, rg, features = 'unmatched', np.nan, dict.fromkeys(FEATURES, np.nan)
        if identity in duplicate_ids:
            status = 'ambiguous_duplicate_identifier'
        elif identity in indexed.index:
            raw = indexed.loc[identity].to_dict()
            rg = {'RG': 1, 'NRG': 0}.get(raw.get('Final Label'), np.nan)
            if pd.isna(rg):
                status = 'missing_referral_label'
            elif int(record['label']) != rg:
                status = 'referral_label_conflict'
            else:
                status, features = 'matched', interpret_features(raw)
        output.append({**{k: record[k] for k in ('sample_id', 'split', 'related_group', 'source_image_id')},
                       'match_status': status, 'rg_label': rg, **features,
                       'rim_abnormality': rim_abnormality(features['ANRS'], features['ANRI']),
                       'feature_source': schema.get('source', 'JustRAIGS official CSV') if status == 'matched' else ''})
    joined = pd.DataFrame(output)
    audit = dict(project_images=len(project), label_images=len(labels),
                 match_counts=joined.match_status.value_counts().to_dict(),
                 duplicate_source_identifiers=len(duplicate_ids),
                 feature_available={f: int(joined[f].notna().sum()) for f in (*FEATURES, 'rim_abnormality')})
    return joined, audit


@dataclass
class DiscLocation:
    center_xy: tuple[float, float]
    diameter_px: float
    mask: np.ndarray
    status: str


def pad_geometry(width, height, size=320):
    side = max(width, height)
    return (side-width)//2, (side-height)//2, size/side


def to_model(center, diameter, width, height, size=320):
    left, top, scale = pad_geometry(width, height, size)
    return ((center[0]+left)*scale, (center[1]+top)*scale), diameter*scale


def to_file(center, diameter, width, height, size=320):
    left, top, scale = pad_geometry(width, height, size)
    return (center[0]/scale-left, center[1]/scale-top), diameter/scale


def location_from_mask(mask):
    if mask.ndim != 2:
        raise ValueError('mask must be two dimensional')
    ys, xs = np.where(mask)
    if not len(xs):
        return DiscLocation((math.nan, math.nan), math.nan, mask.astype(bool), 'empty_mask')
    center = float(xs.mean()), float(ys.mean())
    diameter = 2*math.sqrt(len(xs)/math.pi)
    status = 'mask_touches_border' if xs.min() == 0 or ys.min() == 0 or xs.max() == mask.shape[1]-1 or ys.max() == mask.shape[0]-1 else 'ok'
    return DiscLocation(center, diameter, mask.astype(bool), status)
