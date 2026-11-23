"""Capture public source metadata without fetching image archives."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'runs/disc_quality_20261122/source_metadata'
URLS = {
    'justraigs': 'https://zenodo.org/api/records/10035093',
    'automorph': 'https://raw.githubusercontent.com/rmaphoh/AutoMorph/main/README.md',
    'automorph_api': 'https://api.github.com/repos/rmaphoh/AutoMorph/contents/README.md',
    'refuge': 'https://refuge.grand-challenge.org/Details/',
    'chaksu': 'https://pmc.ncbi.nlm.nih.gov/articles/PMC9898274/',
    'refuge_hf': 'https://huggingface.co/api/datasets?search=REFUGE&limit=15',
}


def fetch(item):
    key, url = item
    try:
        response = requests.get(url, timeout=25)
        response.raise_for_status()
        (OUT / f'{key}.txt').write_text(response.text, encoding='utf-8')
        return dict(source=key, url=url, status=response.status_code, bytes=len(response.content))
    except Exception as exc:
        return dict(source=key, url=url, error=f'{type(exc).__name__}: {exc}')


if __name__ == '__main__':
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(6) as pool:
        records = list(pool.map(fetch, URLS.items()))
    (OUT/'availability.json').write_text(json.dumps(records, indent=2), encoding='utf-8')
    print(json.dumps(records, indent=2))
