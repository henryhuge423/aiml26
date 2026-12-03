import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from training.data import sha256

if __name__=='__main__':
    config=json.loads((ROOT/'configs/capture_20261201/app-models.json').read_text())
    path='runs/active_capture_20261201/action-gain.joblib'
    config['artifacts']['actions']=dict(path=path,sha256=sha256(ROOT/path))
    ranker='runs/active_capture_20261201/capture-ranker.joblib'
    if (ROOT/ranker).exists():config['artifacts']['ranker']=dict(path=ranker,sha256=sha256(ROOT/ranker))
    config['workflow']='automatic action-gain recommendations; optional image observations'
    destination=ROOT/'configs/active_capture_20261201/app-models.json'
    destination.write_text(json.dumps(config,ensure_ascii=False,indent=2),encoding='utf-8')
    print(destination)
