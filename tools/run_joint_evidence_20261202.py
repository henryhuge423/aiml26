"""Train as soon as policy caches are ready, evaluate when held-out caches finish."""
import json
from pathlib import Path
import subprocess
import sys
import time
ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/joint_evidence_20261202'


def run(script,stage):
    (RUN/'pipeline-status.json').write_text(json.dumps(dict(stage=stage),indent=2),encoding='utf-8')
    with (RUN/f'{stage}.stdout.log').open('w',encoding='utf-8') as out,(RUN/f'{stage}.stderr.log').open('w',encoding='utf-8') as err:
        result=subprocess.run([sys.executable,'-u',str(ROOT/script)],cwd=ROOT,stdout=out,stderr=err)
    if result.returncode:
        (RUN/'pipeline-status.json').write_text(json.dumps(dict(stage='failed',step=stage,exit_code=result.returncode)),encoding='utf-8')
        raise SystemExit(result.returncode)


def main():
    while not (RUN/'scenario-index-policy_train.csv').exists():
        time.sleep(5)
    run('tools/train_joint_evidence_20261202.py','training')
    while not (RUN/'scenario-index-evaluation.csv').exists():
        time.sleep(5)
    run('tools/evaluate_joint_evidence_20261202.py','evaluation')
    (RUN/'pipeline-status.json').write_text(json.dumps(dict(stage='complete')),encoding='utf-8')


if __name__=='__main__':
    main()
