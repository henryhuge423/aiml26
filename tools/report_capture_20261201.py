"""Build bilingual capture reports and render every PDF page for review."""
import json
from pathlib import Path
import shutil
import subprocess

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pymupdf
from PIL import Image, ImageOps, ImageDraw

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/progress/2026-12-01'
BUILD=ROOT/'.build/capture_20261201/report'
RUN=ROOT/'runs/capture_20261201'


def figures():
    history=json.loads((RUN/'segmentation/run_summary.json').read_text())['history']
    previous=json.loads((ROOT/'runs/disc_quality_20261122/completion/localization_validation.json').read_text())
    current=json.loads((RUN/'geometry-summary.json').read_text())
    for lang in ('zh','en'):
        plt.rcParams.update({'font.family':'Microsoft YaHei' if lang=='zh' else 'DejaVu Sans','font.size':10,'axes.unicode_minus':False})
        fig,axes=plt.subplots(1,2,figsize=(10,3.4),layout='constrained')
        cameras=['Bosch','Forus','Remidio']
        xs=range(3)
        axes[0].bar([x-.18 for x in xs],[100*previous['per_camera'][c]['coverage_fraction'] for c in cameras],width=.34,color='#b3c5b8',label='旧回归定位器' if lang=='zh' else 'Previous regressor')
        axes[0].bar([x+.18 for x in xs],[100*current['per_camera'][c]['coverage_fraction'] for c in cameras],width=.34,color='#196c60',label='新分割定位器' if lang=='zh' else 'New segmenter')
        axes[0].axhline(90,color='#946d39',linestyle='--',linewidth=1)
        axes[0].set_xticks(list(xs),cameras)
        axes[0].set_ylim(0,105)
        axes[0].set_ylabel('合格裁剪（%）' if lang=='zh' else 'Qualified crops (%)')
        axes[0].legend(loc='lower right',frameon=False)
        axes[1].plot([r['epoch'] for r in history],[r['validation_soft_dice'] for r in history],color='#196c60',linewidth=2)
        selected=history[28]
        axes[1].scatter([29],[selected['validation_soft_dice']],color='#946d39',s=36,zorder=3)
        axes[1].annotate('第 29 轮' if lang=='zh' else 'Epoch 29',(29,selected['validation_soft_dice']),xytext=(19,.949),arrowprops={'arrowstyle':'->','color':'#946d39'},color='#946d39')
        axes[1].set_xlabel('训练轮次' if lang=='zh' else 'Epoch')
        axes[1].set_ylabel('留出验证软 Dice' if lang=='zh' else 'Held-out validation soft Dice')
        axes[1].set_ylim(.925,.973)
        for ax in axes:
            ax.spines[['top','right']].set_visible(False)
            ax.grid(axis='y',alpha=.15)
            ax.set_axisbelow(True)
        fig.savefig(OUT/f'training-geometry.{lang}.png',dpi=200)
        plt.close(fig)
    shutil.copyfile(ROOT/'.build/capture_20261201/frontend-retake.png',OUT/'frontend-retake.png')
    shutil.copyfile(ROOT/'.build/capture_20261201/frontend-mobile.png',OUT/'frontend-mobile.png')


def build():
    BUILD.mkdir(parents=True,exist_ok=True)
    verification={}
    for lang in ('zh','en'):
        stem=f'capture-workflow.{lang}'
        tex=OUT/f'{stem}.tex'
        subprocess.run(['pandoc',str(OUT/f'{stem}.md'),'-s','-t','latex','-o',str(tex),
            '-V','mainfont=Cambria','-V','CJKmainfont=Microsoft YaHei','-V','monofont=Consolas',
            '-V','fontsize=10pt','-V','geometry:margin=0.65in','-V','colorlinks=true'],cwd=OUT,check=True,capture_output=True)
        value=tex.read_text(encoding='utf-8').replace('\\begin{figure}','\\begin{figure}[H]')
        value=value.replace('\\begin{document}','\\usepackage{float}\n\\setCJKmonofont{Microsoft YaHei}\n'+
            ('\\renewcommand{\\figurename}{图}\n' if lang=='zh' else '')+'\\begin{document}')
        tex.write_text(value,encoding='utf-8')
        for iteration in range(2):
            process=subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error',f'-output-directory={BUILD}',str(tex)],cwd=OUT,capture_output=True)
            (BUILD/f'{stem}-build{iteration}.log').write_bytes(process.stdout+process.stderr)
            process.check_returncode()
        shutil.copyfile(BUILD/f'{stem}.pdf',OUT/f'{stem}.pdf')
        pages=[]
        with pymupdf.open(OUT/f'{stem}.pdf') as document:
            for i,page in enumerate(document):
                value=page.get_text()
                assert value.strip() and '\ufffd' not in value
                path=BUILD/f'page-{lang}-{i+1:02d}.png'
                page.get_pixmap(matrix=pymupdf.Matrix(1.4,1.4)).save(path)
                pages.append(path)
        for start in range(0,len(pages),4):
            contact=Image.new('RGB',(1700,2280),'#dddddd')
            for i,path in enumerate(pages[start:start+4]):
                thumbnail=ImageOps.contain(Image.open(path).convert('RGB'),(820,1080))
                x=(i%2)*850+(850-thumbnail.width)//2
                y=(i//2)*1140+30
                contact.paste(thumbnail,(x,y))
                ImageDraw.Draw(contact).text((x,y-20),f'{lang.upper()} page {start+i+1}',fill='black')
            contact.save(BUILD/f'contact-{lang}-{start//4+1}.jpg',quality=97)
        log=(BUILD/f'{stem}-build1.log').read_text(errors='replace')
        verification[lang]=dict(pages=len(pages),all_pages_rendered=True,
            layout_warnings=[s for s in log.splitlines() if 'Overfull' in s or 'Missing character' in s])
    (OUT/'render-verification.json').write_text(json.dumps(verification,indent=2),encoding='utf-8')
    print(json.dumps(verification,indent=2))


if __name__=='__main__':
    figures()
    build()
