"""Continue evidence extraction and both resource evaluations after the active reader run."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[1]
RUN=ROOT/'runs/native_roi_20261202'


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--wait-for-training',action='store_true')
    args=parser.parse_args()
    if args.wait_for_training:
        while not (RUN/'reader/training-summary.json').exists():time.sleep(5)
    environment=os.environ.copy()
    environment['PATH']=os.pathsep.join([str(ROOT/'.envs/training/Library/bin'),
        str(ROOT/'.envs/training/Scripts'),str(ROOT/'.envs/training'),environment.get('PATH','')])
    environment['PYTHONNOUSERSITE']='1'
    for stage,script in [('cache','cache_native_roi_20261202.py'),
        ('request_evaluation','evaluate_native_roi_20261202.py'),('resolution_evaluation','evaluate_resolution_budgets_20261202.py')]:
        (RUN/'pipeline-status.json').write_text(json.dumps(dict(stage=stage,status='running')),encoding='utf-8')
        subprocess.run([str(ROOT/'.envs/training/python.exe'),str(ROOT/'tools'/script)],cwd=ROOT,env=environment,check=True)
    (RUN/'pipeline-status.json').write_text(json.dumps(dict(stage='complete',status='complete')),encoding='utf-8')


if __name__=='__main__':main()
