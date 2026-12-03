"""Cache frozen disease representations for every image in the disease training split."""
import argparse
import json
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import numpy as np
import pandas as pd
from PIL import Image, ImageOps
import torch
from torchvision.models import efficientnet_b0
from training.data import sha256

RUN = ROOT / 'runs/multiview_acquisition_20261202'


class Photos(torch.utils.data.Dataset):
    def __init__(self, rows):
        self.rows = rows

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows.iloc[index]
        with Image.open(ROOT / 'data' / row.path) as image:
            rgb = ImageOps.pad(image.convert('RGB'), (max(image.size),) * 2, color=0)
            pixels = np.asarray(rgb.resize((320, 320), Image.Resampling.BILINEAR)).copy()
        return torch.from_numpy(pixels).permute(2, 0, 1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--batch-size', type=int, default=16)
    parser.add_argument('--workers', type=int, default=2)
    args = parser.parse_args()
    torch.set_num_threads(4)
    RUN.mkdir(parents=True, exist_ok=True)
    manifest = ROOT / 'data/prepared/expanded_20261113/manifest.csv'
    rows = pd.read_csv(manifest, keep_default_na=False)
    rows = rows[rows['split'].eq('train')].sort_values('sample_id').reset_index(drop=True)
    rows.to_csv(RUN / 'auxiliary-training-manifest.csv', index=False)
    app = json.loads((ROOT / 'configs/capture_20261201/app-models.json').read_text())
    artifact = app['artifacts']['disease']
    assert sha256(ROOT / artifact['path']) == artifact['sha256']
    binding = dict(manifest_sha256=sha256(manifest), disease_sha256=artifact['sha256'],
                   implementation_sha256=sha256(Path(__file__)), image_size=320,
                   train_images=len(rows), sources=rows.source.value_counts().to_dict())
    binding_path = RUN / 'auxiliary-cache-binding.json'
    if binding_path.exists():
        assert json.loads(binding_path.read_text()) == binding
    else:
        binding_path.write_text(json.dumps(binding, indent=2), encoding='utf-8')
    model = efficientnet_b0(weights=None)
    model.classifier[1] = torch.nn.Linear(1280, 1)
    model.load_state_dict(torch.load(ROOT / artifact['path'], map_location='cpu', weights_only=True)['model'])
    model.cuda().eval()
    mean = torch.tensor([.485, .456, .406], device='cuda')[None, :, None, None]
    std = torch.tensor([.229, .224, .225], device='cuda')[None, :, None, None]
    cache = RUN / 'auxiliary-cache'
    cache.mkdir(exist_ok=True)
    started = time.time()
    complete = 0
    for start in range(0, len(rows), 512):
        path = cache / f'chunk-{start:06d}.npz'
        stop = min(start + 512, len(rows))
        if not path.exists():
            loader = torch.utils.data.DataLoader(Photos(rows.iloc[start:stop].reset_index(drop=True)),
                batch_size=args.batch_size, num_workers=args.workers, pin_memory=True)
            embeddings, scores = [], []
            with torch.inference_mode():
                for pixels in loader:
                    x = pixels.cuda(non_blocking=True).float() / 255
                    with torch.autocast('cuda'):
                        encoding = model.avgpool(model.features((x - mean) / std)).flatten(1)
                        score = model.classifier(encoding).flatten().sigmoid()
                    embeddings.append(encoding.cpu().numpy())
                    scores.append(score.float().cpu().numpy())
            np.savez(path, embeddings=np.concatenate(embeddings).astype(np.float16),
                     scores=np.concatenate(scores), sample_id=rows.sample_id.iloc[start:stop].to_numpy(dtype=str))
        complete = stop
        status = dict(stage='complete' if complete == len(rows) else 'caching',
                      images_completed=complete, images_total=len(rows), elapsed_seconds=time.time()-started)
        (RUN / 'cache-status.json').write_text(json.dumps(status, indent=2), encoding='utf-8')
        print(json.dumps(status), flush=True)


if __name__ == '__main__':
    main()
