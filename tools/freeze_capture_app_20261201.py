"""Bind completed local models and existing AIROGS validation threshold."""
import json
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import numpy as np
import pandas as pd
from training.data import sha256


def main():
    paths = dict(locator='runs/capture_20261201/segmentation/best.pt',
                 defects='runs/capture_20261201/defect_classifier.joblib',
                 disease='runs/followup_20261115/seed20261115/quota65_mixed50/validation_checkpoints/update_002400.pt',
                 quality='runs/formal_v3/quality_student/best.pt')
    valpath = ROOT/'runs/disc_quality_20261122/baseline_20261115_val.csv'
    val = pd.read_csv(valpath)
    threshold = float(np.quantile(val.loc[val.label.eq(0),'e'],.95,method='higher'))
    config = dict(artifacts={key:dict(path=path,sha256=sha256(ROOT/path)) for key,path in paths.items()},
                  disease_threshold=threshold,calibration='AIROGS-light-v2 validation, 767 images; negative-score 95th percentile; research threshold',
                  validation_predictions_sha256=sha256(valpath),quality_threshold=None,
                  disease_checkpoint='fixed update 2400, seed 20261115',quality_checkpoint='validation-selected best, formal_v3',
                  local_quality='injected-defect classifier; operator readability required')
    (ROOT/'configs/capture_20261201/app-models.json').write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(config,indent=2))


if __name__=='__main__':
    main()
