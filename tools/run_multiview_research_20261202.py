"""Run evidence training and evaluation while the robustness backbone trains on the GPU."""
import json
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
RUN = ROOT/'runs/multiview_acquisition_20261202'


def status(value):
    (RUN/'pipeline-status.json').write_text(json.dumps(value,indent=2),encoding='utf-8')
    print(json.dumps(value),flush=True)


def execute(script, label):
    status(dict(stage=label))
    with (RUN/f'{label}.stdout.log').open('w',encoding='utf-8') as out, (RUN/f'{label}.stderr.log').open('w',encoding='utf-8') as err:
        result = subprocess.run([sys.executable,'-u',str(ROOT/script)],cwd=ROOT,stdout=out,stderr=err)
    if result.returncode:
        status(dict(stage='failed',step=label,exit_code=result.returncode))
        raise SystemExit(result.returncode)


def main():
    status(dict(stage='waiting_for_auxiliary_cache'))
    while True:
        path = RUN/'cache-status.json'
        if path.exists() and json.loads(path.read_text())['stage']=='complete':
            break
        time.sleep(5)
    robust = ROOT/'runs/robust_backbone_20261202'
    robust.mkdir(exist_ok=True)
    with (robust/'stdout.log').open('w',encoding='utf-8') as out, (robust/'stderr.log').open('w',encoding='utf-8') as err:
        process = subprocess.Popen([sys.executable,'-u',str(ROOT/'tools/train_robust_backbone_20261202.py')],
                                   cwd=ROOT,stdout=out,stderr=err)
    (robust/'process.json').write_text(json.dumps(dict(pid=process.pid,launched_utc=time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime()))),encoding='utf-8')
    execute('tools/train_multiview_acquisition_20261202.py','evidence_training')
    execute('tools/evaluate_multiview_acquisition_20261202.py','evidence_evaluation')
    status(dict(stage='evidence_complete',robust_backbone_pid=process.pid,
                robust_backbone_exit_code=process.poll()))


if __name__=='__main__':
    main()
