"""Execute the final pixel-consistent shared diagnostic update and budget study."""
import os
from pathlib import Path
import subprocess
ROOT=Path(__file__).resolve().parents[1]


def main():
    environment=os.environ.copy()
    environment['PATH']=os.pathsep.join([str(ROOT/'.envs/training/Library/bin'),str(ROOT/'.envs/training/Scripts'),str(ROOT/'.envs/training'),environment.get('PATH','')])
    environment['PYTHONNOUSERSITE']='1'
    manifest='data/prepared/native_roi_canonical_20261202/manifest.csv'
    commands=[['cache_canonical_roi_20261202.py'],
        ['evaluate_native_roi_20261202.py','--run','runs/native_roi_20261202/canonical','--manifest',manifest],
        ['train_conditioned_fundus_20261202.py','--base','runs/native_roi_20261202/canonical','--run','runs/native_roi_20261202/canonical_conditioned'],
        ['evaluate_native_roi_20261202.py','--run','runs/native_roi_20261202/canonical_conditioned','--manifest',manifest,'--raw-fixed-readout'],
        ['evaluate_resolution_budgets_20261202.py','--run','runs/native_roi_20261202/canonical_conditioned']]
    for command in commands:
        subprocess.run([str(ROOT/'.envs/training/python.exe'),str(ROOT/'tools'/command[0]),*command[1:]],cwd=ROOT,env=environment,check=True)


if __name__=='__main__':main()
