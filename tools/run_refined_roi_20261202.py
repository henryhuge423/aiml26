"""Run refined readout evaluation after preparation/training and shared global cache."""
import os
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[1]


def main():
    while not (ROOT/'runs/native_roi_20261202/cache-summary.json').exists() or not (ROOT/'runs/native_roi_20261202/refined/reader/training-summary.json').exists():time.sleep(5)
    environment=os.environ.copy()
    environment['PATH']=os.pathsep.join([str(ROOT/'.envs/training/Library/bin'),str(ROOT/'.envs/training/Scripts'),str(ROOT/'.envs/training'),environment.get('PATH','')])
    environment['PYTHONNOUSERSITE']='1'
    commands=[['cache_refined_roi_20261202.py'],
        ['evaluate_native_roi_20261202.py','--run','runs/native_roi_20261202/refined','--manifest','data/prepared/native_roi_refined_20261202/manifest.csv'],
        ['evaluate_resolution_budgets_20261202.py','--run','runs/native_roi_20261202/refined']]
    for command in commands:
        subprocess.run([str(ROOT/'.envs/training/python.exe'),str(ROOT/'tools'/command[0]),*command[1:]],cwd=ROOT,env=environment,check=True)


if __name__=='__main__':main()
