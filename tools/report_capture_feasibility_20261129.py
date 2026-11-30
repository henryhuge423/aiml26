"""Build bilingual capture reports, figures, LaTeX, and page previews."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import pymupdf
from PIL import Image, ImageDraw, ImageOps

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'docs/progress/2026-11-29'
BUILD = ROOT / '.build/capture-feasibility-20261129'


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def figures():
    pairs = pd.read_csv(OUT / 'paired-replay.csv')
    result = json.loads((OUT / 'feasibility-results.json').read_text(encoding='utf-8'))
    threshold = result['quality']['quality_threshold']['threshold']
    costs = pd.read_csv(OUT / 'cost-sensitivity.csv')
    for lang in ('zh', 'en'):
        plt.rcParams.update({'font.family': 'Microsoft YaHei' if lang == 'zh' else 'DejaVu Sans',
                             'font.size': 10, 'axes.unicode_minus': False})
        fig, axes = plt.subplots(1, 2, figsize=(8.2, 2.6), layout='constrained', sharey=True)
        for ax, role, title in zip(axes, ['within_source_replay', 'cross_source_replay'],
                                   ['Real Fundus · 60 对回放', 'HRF · 18 对回放'] if lang == 'zh' else
                                   ['Real Fundus · 60 replay pairs', 'HRF · 18 replay pairs']):
            frame = pairs[pairs.role.eq(role)]
            for row in frame.itertuples():
                ax.plot([0, 1], [row.q_low, row.q_high], color='#7d919b', alpha=.3, lw=.7)
            ax.scatter(np.zeros(len(frame)), frame.q_low, color='#bc694b', s=9, zorder=3)
            ax.scatter(np.ones(len(frame)), frame.q_high, color='#247b93', s=9, zorder=3)
            ax.axhline(threshold, color='#424242', ls='--', lw=1)
            ax.set_xticks([0, 1], ['参考差图', '参考好图'] if lang == 'zh' else ['Reference poor', 'Reference better'])
            ax.set_xlim(-.15, 1.15)
            ax.set_ylim(0, 1)
            ax.set_title(title)
            ax.spines[['top', 'right']].set_visible(False)
        axes[0].set_ylabel('历史质量分 q' if lang == 'zh' else 'Archived quality score q')
        fig.savefig(OUT / f'capture-quality.{lang}.png', dpi=200)
        plt.close(fig)
        fig, axes = plt.subplots(1, 3, figsize=(8.2, 2.65), layout='constrained', sharey=True)
        for ax, residual in zip(axes, [0, 2, 8]):
            frame = costs[costs.residual_risk_after_success.eq(residual)]
            pivot = frame.pivot(index='retake_cost', columns='retake_success_probability', values='expected_loss')
            heat = ax.imshow(pivot.to_numpy(), cmap='YlGnBu', vmin=1, vmax=10, aspect='auto')
            ax.set_xticks(range(5), ['0', '.25', '.5', '.75', '1'])
            ax.set_yticks(range(3), ['1', '3', '5'])
            for i in range(3):
                for j in range(5):
                    value = pivot.iloc[i, j]
                    ax.text(j, i, f'{value:g}', ha='center', va='center', fontsize=9,
                            color='white' if value > 7 else '#222222')
            ax.set_title(('成功后的风险' if lang == 'zh' else 'Risk after success') + f' = {residual}')
            ax.set_xlabel('重拍成功概率' if lang == 'zh' else 'Retake success probability')
        axes[0].set_ylabel('重拍成本' if lang == 'zh' else 'Retake cost')
        fig.colorbar(heat, ax=axes, shrink=.8, label='最小损失' if lang == 'zh' else 'Minimum loss')
        fig.savefig(OUT / f'capture-cost.{lang}.png', dpi=200)
        plt.close(fig)


def build_reports():
    BUILD.mkdir(parents=True, exist_ok=True)
    records = {}
    for lang in ('zh', 'en'):
        stem = f'capture-feasibility.{lang}'
        tex = OUT / f'{stem}.tex'
        subprocess.run(['pandoc', str(OUT / f'{stem}.md'), '-s', '-t', 'latex', '-o', str(tex),
                        '-V', 'mainfont=Cambria', '-V', 'CJKmainfont=Microsoft YaHei',
                        '-V', 'monofont=Consolas', '-V', 'fontsize=10pt',
                        '-V', 'geometry:margin=0.65in', '-V', 'colorlinks=true'],
                       cwd=OUT, capture_output=True, check=True)
        text = tex.read_text(encoding='utf-8').replace('\\begin{figure}', '\\begin{figure}[H]')
        text = text.replace('\\begin{document}', '\\usepackage{float}\n\\setCJKmonofont{Microsoft YaHei}\n' +
                            ('\\renewcommand{\\figurename}{图}\n' if lang == 'zh' else '') + '\\begin{document}')
        tex.write_text(text, encoding='utf-8')
        for iteration in range(2):
            process = subprocess.run(['xelatex', '-interaction=nonstopmode', '-halt-on-error',
                                      f'-output-directory={BUILD}', str(tex)], cwd=OUT, capture_output=True)
            (BUILD / f'{stem}-build{iteration}.log').write_bytes(process.stdout + process.stderr)
            process.check_returncode()
        shutil.copyfile(BUILD / f'{stem}.pdf', OUT / f'{stem}.pdf')
        pages = []
        with pymupdf.open(OUT / f'{stem}.pdf') as document:
            text_records = []
            for i, page in enumerate(document):
                page_text = page.get_text()
                assert page_text.strip() and '\ufffd' not in page_text
                text_records.append(dict(page=i+1, characters=len(page_text), images=len(page.get_images())))
                path = BUILD / f'page-{lang}-{i+1:02d}.png'
                page.get_pixmap(matrix=pymupdf.Matrix(1.5, 1.5)).save(path)
                pages.append(path)
            for start in range(0, len(pages), 4):
                sheet = Image.new('RGB', (1600, 2180), '#dddddd')
                for i, path in enumerate(pages[start:start+4]):
                    thumb = ImageOps.contain(Image.open(path).convert('RGB'), (780, 1040))
                    x = (i % 2)*800 + (800-thumb.width)//2
                    y = (i // 2)*1090 + 25
                    sheet.paste(thumb, (x, y))
                    ImageDraw.Draw(sheet).text((x, y-20), f'{lang.upper()} page {start+i+1}', fill='black')
                sheet.save(BUILD / f'contact-{lang}-{start//4+1}.jpg', quality=97)
        log = (BUILD / f'{stem}-build1.log').read_text(errors='replace')
        records[lang] = dict(pages=len(pages), all_pages_rendered=True,
                             layout_warnings=[s for s in log.splitlines() if 'Overfull' in s or 'Missing character' in s],
                             page_inventory=text_records,
                             artifact_sha256={extension: sha256(OUT / f'{stem}.{extension}') for extension in ('md', 'tex', 'pdf')})
    (OUT / 'render-verification.json').write_text(json.dumps(records, indent=2), encoding='utf-8')
    print(json.dumps(records, indent=2))


if __name__ == '__main__':
    figures()
    build_reports()
