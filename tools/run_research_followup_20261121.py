"""Complete the two missing matched-backbone seeds, with supervised children."""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from training.processes import ProcessJob

RUN = ROOT / 'runs/research_followup_20261121'
CONFIG = ROOT / 'configs/research_followup_20261121'
SEEDS = (20261115, 20261116)


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + '.tmp')
    temporary.write_text(json.dumps(value, indent=2), encoding='utf-8')
    temporary.replace(path)


def main():
    RUN.mkdir(parents=True, exist_ok=True)
    status_path = RUN / 'status.json'
    status = dict(status='preparing', pid=os.getpid(), seeds=list(SEEDS), completed=[],
                  started_at=dt.datetime.now(dt.timezone.utc).isoformat(),
                  protected_test_inference=False, optimizer_updates_per_run=2400)
    write(status_path, status)
    try:
        for seed in SEEDS:
            control = ROOT / f'configs/followup_20261115/seed{seed}/quota65_mixed50.json'
            config = json.loads(control.read_text(encoding='utf-8'))
            config.update(architecture='resnet50', run_dir=f'runs/research_followup_20261121/seed{seed}/resnet50')
            config_path = CONFIG / f'resnet50_seed{seed}.json'
            write(config_path, config)
            directory = ROOT / config['run_dir']
            summary = directory / 'run_summary.json'
            complete = summary.exists() and json.loads(summary.read_text())['budget_completed']
            commands = []
            if not complete:
                args = ['tools/train_research_followup_20261121.py', '--config', str(config_path)]
                if (directory / 'last.pt').exists():
                    args += ['--resume', str(directory / 'last.pt')]
                commands.append(('training', args))
            commands.append(('scoring', ['tools/analyze_research_followup_20261121.py', '--score-seed', str(seed)]))
            for phase, args in commands:
                status.update(status=phase, current_seed=seed)
                write(status_path, status)
                log = RUN / f'{phase}-seed{seed}.log'
                with log.open('ab', buffering=0) as stream, ProcessJob() as owner:
                    child = owner.popen([sys.executable, '-u', *args], cwd=ROOT,
                                        stdout=stream, stderr=subprocess.STDOUT)
                    code = child.wait()
                    if code:
                        raise RuntimeError(f'{phase} seed {seed} exited {code}; see {log}')
            status['completed'].append(seed)
            write(status_path, status)
        status.update(status='scoring_existing_seed', current_seed=20261117)
        write(status_path, status)
        with (RUN/'scoring-seed20261117.log').open('ab', buffering=0) as stream, ProcessJob() as owner:
            child = owner.popen([sys.executable, '-u', 'tools/analyze_research_followup_20261121.py',
                                 '--score-seed', '20261117'], cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT)
            if child.wait():
                raise RuntimeError('Scoring archived seed 20261117 failed')
        status.update(status='completed', finished_at=dt.datetime.now(dt.timezone.utc).isoformat())
        write(status_path, status)
    except BaseException as error:
        status.update(status='failed', error=str(error))
        write(status_path, status)
        raise


if __name__ == '__main__':
    main()
