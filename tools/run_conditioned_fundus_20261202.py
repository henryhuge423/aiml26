"""Continue the shared conditional diagnostic reader once refined representations exist."""
import os
from pathlib import Path
import subprocess
import time
ROOT=Path(__file__).resolve().parents[1]


def main():
    while not (ROOT/'runs/native_roi_20261202/refined/evaluation-summary.json').exists():time.sleep(5)
    environment=os.environ.copy()
    environment['PATH']=os.pathsep.join([str(ROOT/'.envs/training/Library/bin'),str(ROOT/'.envs/training/Scripts'),str(ROOT/'.envs/training'),environment.get('PATH','')])
    environment['PYTHONNOUSERSITE']='1'
    commands=[['train_conditioned_fundus_20261202.py'],
        ['evaluate_native_roi_20261202.py','--run','runs/native_roi_20261202/conditioned','--manifest','data/prepared/native_roi_refined_20261202/manifest.csv','--raw-fixed-readout'],
        ['evaluate_resolution_budgets_20261202.py','--run','runs/native_roi_20261202/conditioned'],
        ['evaluate_native_feedback_20261202.py','--run','runs/native_roi_20261202/conditioned']]
    for command in commands:
        subprocess.run([str(ROOT/'.envs/training/python.exe'),str(ROOT/'tools'/command[0]),*command[1:]],cwd=ROOT,env=environment,check=True)


if __name__=='__main__':main()
