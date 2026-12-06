"""Update the classroom name in the two current decks and export their PDFs."""
from pathlib import Path
import re
import zipfile
from lxml import etree
import win32com.client

ROOT = Path(__file__).resolve().parents[1]
AUTHOR = 'Xinhao Jin; Zihan Fan; Jax Jian; Barzin Badiee'
NAME = re.compile(r'\bZheng(?:\s+Jian)?\b', re.I)


def main():
    scratch = ROOT / '.build/name-update-20261206'
    scratch.mkdir(parents=True, exist_ok=True)
    powerpoint = win32com.client.Dispatch('PowerPoint.Application')
    for name in ['Group11_eye_finalpresentation_original_style', 'Group11_eye_finalpresentation_original_style_animated']:
        source = ROOT / 'docs/presentation' / (name + '.pptx')
        target = scratch / source.name
        changes = 0
        with zipfile.ZipFile(source) as old, zipfile.ZipFile(target, 'w', compression=zipfile.ZIP_DEFLATED) as new:
            for info in old.infolist():
                content = old.read(info.filename)
                if info.filename.endswith('.xml') and (info.filename.startswith(('ppt/slides/', 'ppt/notesSlides/')) or info.filename == 'docProps/core.xml'):
                    tree = etree.fromstring(content)
                    modified = False
                    for node in tree.iter():
                        if node.text and NAME.search(node.text):
                            node.text = NAME.sub(lambda match: 'Jax Jian' if 'jian' in match.group().lower() else 'Jax', node.text)
                            changes += 1
                            modified = True
                    if info.filename == 'docProps/core.xml':
                        creator = tree.find('{http://purl.org/dc/elements/1.1/}creator')
                        if creator is not None: creator.text = AUTHOR; modified = True
                    if modified: content = etree.tostring(tree, encoding='UTF-8', xml_declaration=True, standalone=True)
                new.writestr(info, content)
        target.replace(source)
        deck = powerpoint.Presentations.Open(str(source), 0, 0, 0)
        try:
            deck.SaveAs(str(source.with_suffix('.pdf')), 32)
            deck.Slides(1).Export(str(scratch / (name + '-cover.png')), 'PNG', 1600, 900)
        finally: deck.Close()
        print(source.name, ':', changes, 'name references updated', flush=True)


if __name__ == '__main__': main()
