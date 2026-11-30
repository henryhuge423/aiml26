"""Save a small primary-source review; this is not an exhaustive literature search."""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path

from bs4 import BeautifulSoup
import requests

ROOT = Path(__file__).resolve().parents[1]
TARGETS = [
    ('RFormer / Real Fundus', 'https://arxiv.org/abs/2201.00466',
     ['120 low- and high-quality', 'downstream']),
    ('HRF capture pairs', 'https://www5.cs.fau.de/research/data/fundus-images/',
     ['18 image pairs', 'examination had to be repeated']),
    ('EyeQ', 'https://raw.githubusercontent.com/HzFu/EyeQ/master/README.md',
     ['28,792', 'MICCAI 2019']),
    ('FunPiQ / EFIQA', 'https://arxiv.org/abs/2606.25915', ['Abstract:']),
]


def fetch(item):
    title, url, terms = item
    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()
        text = BeautifulSoup(response.content, 'html.parser').get_text(' ', strip=True)
        excerpts = []
        for term in terms:
            position = text.lower().find(term.lower())
            if position >= 0:
                excerpts.append(text[max(0, position - 100):position + 1400])
        return dict(title=title, url=url, status='retrieved',
                    sha256=hashlib.sha256(response.content).hexdigest(), excerpts=excerpts)
    except requests.RequestException as error:
        return dict(title=title, url=url, status='unavailable', error=type(error).__name__)


def main():
    with ThreadPoolExecutor(max_workers=4) as pool:
        sources = list(pool.map(fetch, TARGETS))
    value = dict(date='2026-11-29', scope='Targeted primary sources; no claim of exhaustive novelty coverage',
                 sources=sources)
    path = ROOT / 'docs/progress/2026-11-29/source-review.json'
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(value, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
