"""Archive superseded presentation versions without moving training/data paths."""
from pathlib import Path
import hashlib
import json
import os
import re
import shutil

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / 'docs/presentation'
ARCHIVE = ROOT / 'archive/presentation_versions/2026-12-06'
KEEP = {'Group11_eye_finalpresentation_original_style.pptx',
        'Group11_eye_finalpresentation_original_style.pdf',
        'Group11_eye_finalpresentation_original_style_animated.pptx',
        'Group11_eye_finalpresentation_original_style_animated.pdf'}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    ARCHIVE.mkdir(parents=True, exist_ok=True)
    targets = [p for p in SOURCE.iterdir() if p.is_file() and p.suffix in {'.pptx', '.pdf'} and p.name not in KEEP]
    for name in ['demo', 'demo-faithful', 'demo-workbench']:
        path = SOURCE / name
        if path.exists():
            if name == 'demo' and (path / 'provenance.json').exists():
                meta = json.loads((path / 'provenance.json').read_text(encoding='utf-8'))
                if meta.get('version') == 'viewport-smooth-cursor':
                    continue
            targets.append(path)
    if not targets:
        print('No superseded active versions to archive', flush=True)
        return
    mappings, records = {}, []
    # Resolve and validate every recursive move before performing any of them.
    for source in targets:
        source = source.resolve()
        target = (ARCHIVE / source.name).resolve()
        assert source.is_relative_to(SOURCE.resolve())
        assert target.is_relative_to(ARCHIVE.resolve())
        assert not target.exists(), f'Archive target already exists: {target}'
        mappings[source] = target
        files = list(source.rglob('*')) if source.is_dir() else [source]
        for file in files:
            if file.is_file():
                destination = target / file.relative_to(source) if source.is_dir() else target
                records.append(dict(original=str(file.relative_to(ROOT)), archived=str(destination.relative_to(ROOT)), sha256=digest(file)))
    for source, target in mappings.items():
        shutil.move(str(source), str(target))
    for item in records:
        assert digest(ROOT / item['archived']) == item['sha256']
    for name in ['README.md', 'README.en.md']:
        source = SOURCE / name
        target = ARCHIVE / name
        if source.exists() and not target.exists():
            shutil.copyfile(source, target)
        mappings[source.resolve()] = target.resolve()
    def remap(path):
        for old, new in sorted(mappings.items(), key=lambda pair:len(str(pair[0])), reverse=True):
            if path == old or path.is_relative_to(old):
                return new / path.relative_to(old)
        return path
    # Preserve archived prose and adjust its local links for the new location.
    for name in ['README.md', 'README.en.md']:
        path = ARCHIVE / name
        if not path.exists(): continue
        text = path.read_text(encoding='utf-8')
        def link(match):
            target = match.group(1)
            if re.match(r'^[a-z]+:', target, re.I) or target.startswith('#'): return match.group(0)
            parts = target.split('#', 1)
            old = (SOURCE / parts[0]).resolve()
            new = remap(old)
            relative = os.path.relpath(new, ARCHIVE).replace('\\','/')
            if len(parts)>1: relative += '#' + parts[1]
            return '](' + relative + ')'
        path.write_text(re.sub(r'\]\(([^)]+)\)', link, text), encoding='utf-8')
    replacements = {str(old.relative_to(ROOT)).replace('\\','/'):str(new.relative_to(ROOT)).replace('\\','/')
                    for old,new in mappings.items() if old.name not in ['README.md','README.en.md']}
    # Historical builders now write into the archive instead of creating extra
    # active versions. Their model/data source paths stay unchanged.
    for name in ['build_presentation_demo.py','finalize_presentation_demo.py','record_workbench_demo.py',
                 'build_faithful_presentation_demo.py','record_redesigned_workbench.py']:
        path = ROOT / 'tools' / name
        if not path.exists(): continue
        text = path.read_text(encoding='utf-8')
        for old,new in sorted(replacements.items(), key=lambda pair:len(pair[0]), reverse=True):
            text = text.replace(old,new)
        path.write_text(text, encoding='utf-8')
    for path in ARCHIVE.rglob('*.json'):
        text = path.read_text(encoding='utf-8')
        for old,new in sorted(replacements.items(), key=lambda pair:len(pair[0]), reverse=True):
            text = text.replace(old,new).replace(old.replace('/','\\\\'),new.replace('/','\\\\'))
        path.write_text(text,encoding='utf-8')
    for item in records:
        item['archived_sha256'] = digest(ROOT / item['archived'])
    (ARCHIVE/'archive-manifest.json').write_text(json.dumps(dict(files=records, note='Binary presentations and images preserved; text references updated for the archive.'),indent=2)+'\n',encoding='utf-8')
    print('Archived',len(targets),'presentation files/directories;',len(records),'files verified',flush=True)


if __name__=='__main__': main()
