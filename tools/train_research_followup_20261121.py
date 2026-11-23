"""Use archived training semantics with a serial validation loader to save RAM."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from training import engine
from training.data import load_rows, sha256

BASE_LOADER = engine.loader


def validation_serial_loader(rows, config, root, train, epoch=0, indices=None):
    execution = config if train else dict(config, num_workers=0)
    return BASE_LOADER(rows, execution, root, train, epoch, indices)


def verify_loader():
    import torch
    config = json.loads((ROOT/'configs/backbone_20261118/resnet50.json').read_text())
    config = dict(config, device='cpu', num_workers=2)
    rows = load_rows(ROOT/config['manifest'], 'glaucoma', 'val', ROOT/config['release'])[:32]
    expected = list(BASE_LOADER(rows, config, ROOT, False))
    observed = list(validation_serial_loader(rows, config, ROOT, False))
    assert len(expected) == len(observed)
    for a, b in zip(expected, observed):
        assert torch.equal(a[0], b[0]) and torch.equal(a[1], b[1]) and a[2] == b[2]
    proof = dict(images=len(rows), validation_tensors_exact=True, labels_exact=True, ids_exact=True,
                 train_loader_unchanged=True, manifest_sha256=sha256(ROOT/config['manifest']),
                 execution_wrapper_sha256=sha256(Path(__file__)))
    path = ROOT/'docs/progress/2026-11-21/validation-loader-verification.json'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(proof, indent=2), encoding='utf-8')
    print(json.dumps(proof, indent=2))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path)
    parser.add_argument('--resume', type=Path)
    parser.add_argument('--verify-loader', action='store_true')
    args = parser.parse_args()
    if args.verify_loader:
        verify_loader()
        return
    if args.config is None:
        parser.error('--config is required for training')
    config = json.loads(args.config.read_text())
    run = ROOT/config['run_dir']
    run.mkdir(parents=True, exist_ok=True)
    record = dict(validation_num_workers=0, training_num_workers=config['num_workers'],
                  execution_wrapper_sha256=sha256(Path(__file__)),
                  training_input_fingerprint=engine.fingerprint_inputs(config, ROOT),
                  training_loader_unchanged=True)
    (run/'execution-settings.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    engine.loader = validation_serial_loader
    engine.train(args.config, ROOT, args.resume)


if __name__ == '__main__':
    main()
