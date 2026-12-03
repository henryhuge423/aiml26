"""Build the active-acquisition report and render every page in both languages."""
import json
from pathlib import Path
import shutil
import subprocess
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pymupdf
from PIL import Image,ImageOps,ImageDraw
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'docs/progress/2026-12-01'
RUN=ROOT/'runs/active_capture_20261201'
BUILD=ROOT/'.build/active_capture_20261201/report'


def figures():
    budget=json.loads((RUN/'equal-budget-summary.json').read_text())
    disease=json.loads((RUN/'disease-summary.json').read_text())
    for lang in ('zh','en'):
        plt.rcParams.update({'font.family':'Microsoft YaHei' if lang=='zh' else 'DejaVu Sans','font.size':9,'axes.unicode_minus':False})
        fig,axes=plt.subplots(1,2,figsize=(10,3.2),layout='constrained')
        methods=['quality_refocus','defect_type','learned_gain']
        labels=['质量低优先，统一对焦','按缺陷类型','按预计收益'] if lang=='zh' else ['Quality priority + refocus','Defect type','Predicted gain']
        colors=['#a6b9a2','#729a69','#176c5b']
        for method,label,color in zip(methods,labels,colors):
            rows=[row for row in budget['records'] if row['method']==method]
            axes[0].plot([row['retakes'] for row in rows],[100*row['mean_gain'] for row in rows],marker='o',color=color,label=label,linewidth=2)
        axes[0].set_xlabel('调整次数 / 1,236 个情景' if lang=='zh' else 'Adjustments / 1,236 scenarios')
        axes[0].set_ylabel('平均局部细节增益（分）' if lang=='zh' else 'Mean local detail gain (points)')
        axes[0].legend(frameon=False,loc='upper left',fontsize=8)
        names=['first_capture',*methods]
        xs=list(range(4))
        values=[disease['methods'][name]['errors'] for name in names]
        axes[1].bar(xs,values,color=['#bfcdc1',*colors])
        axes[1].set_xticks(xs,['首拍','统一对焦','缺陷类型','预计收益'] if lang=='zh' else ['First','Refocus','Defect','Gain'])
        axes[1].set_ylabel('分类总错误 / 773 张' if lang=='zh' else 'Total errors / 773 images')
        axes[1].set_ylim(0,260)
        for x,value in zip(xs,values):axes[1].text(x,value+5,str(value),ha='center',fontsize=10,color='#234b3d')
        for ax in axes:
            ax.spines[['top','right']].set_visible(False);ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
        fig.savefig(OUT/f'active-results.{lang}.png',dpi=200);plt.close(fig)
    shutil.copyfile(ROOT/'.build/active_capture_20261201/website-demo-served.png',OUT/'active-website.png')


def build():
    BUILD.mkdir(parents=True,exist_ok=True)
    records={}
    for lang in ('zh','en'):
        stem=f'active-capture.{lang}';tex=OUT/f'{stem}.tex'
        subprocess.run(['pandoc',str(OUT/f'{stem}.md'),'-s','-t','latex','-o',str(tex),'-V','mainfont=Cambria',
            '-V','CJKmainfont=Microsoft YaHei','-V','monofont=Consolas','-V','fontsize=10pt',
            '-V','geometry:margin=0.65in','-V','colorlinks=true'],cwd=OUT,check=True,capture_output=True)
        value=tex.read_text(encoding='utf-8').replace('\\begin{figure}','\\begin{figure}[H]')
        value=value.replace('\\begin{document}','\\usepackage{float}\n\\setCJKmonofont{Microsoft YaHei}\n'+
            ('\\renewcommand{\\figurename}{图}\n' if lang=='zh' else '')+'\\begin{document}')
        tex.write_text(value,encoding='utf-8')
        for iteration in range(2):
            process=subprocess.run(['xelatex','-interaction=nonstopmode','-halt-on-error',f'-output-directory={BUILD}',str(tex)],cwd=OUT,capture_output=True)
            (BUILD/f'{stem}-build{iteration}.log').write_bytes(process.stdout+process.stderr);process.check_returncode()
        shutil.copyfile(BUILD/f'{stem}.pdf',OUT/f'{stem}.pdf')
        pages=[]
        with pymupdf.open(OUT/f'{stem}.pdf') as document:
            for i,page in enumerate(document):
                assert page.get_text().strip()
                path=BUILD/f'page-{lang}-{i+1:02d}.png';page.get_pixmap(matrix=pymupdf.Matrix(1.5,1.5)).save(path);pages.append(path)
        for start in range(0,len(pages),4):
            sheet=Image.new('RGB',(1700,2280),'#dddddd')
            for i,path in enumerate(pages[start:start+4]):
                image=ImageOps.contain(Image.open(path).convert('RGB'),(820,1080));x=(i%2)*850+(850-image.width)//2;y=(i//2)*1140+30
                sheet.paste(image,(x,y));ImageDraw.Draw(sheet).text((x,y-20),f'{lang.upper()} page {start+i+1}',fill='black')
            sheet.save(BUILD/f'contact-{lang}-{start//4+1}.jpg',quality=97)
        log=(BUILD/f'{stem}-build1.log').read_text(errors='replace')
        records[lang]=dict(pages=len(pages),all_pages_rendered=True,layout_warnings=[line for line in log.splitlines() if 'Overfull' in line or 'Missing character' in line])
    (OUT/'active-render-verification.json').write_text(json.dumps(records,indent=2),encoding='utf-8');print(json.dumps(records,indent=2))


if __name__=='__main__':figures();build()
