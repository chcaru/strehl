"""qh-ux pass 2: a scratch library from qh-atlas's c19 renders (read only), one subject and stack each.

python -I lib.py KEY [KEY ...]     keys: ggs gs gw hq dfly bfly7-decode8 n11-decode8 ggs-ladder

Copies each render's files into lib/runs/KEY (log.txt becomes render.log), builds lib/state/Strehl/
projects.json (format 2: a Subject and a Stack node per key, one run record each), and puts sanitised
copies of the owner's develop and export presets beside it (export destinations and names emptied, so
nothing can resolve to an owner folder). Run records take sources and settings from the owner's catalog
copy for the same capture when there is one, else from the render's depth map's frame list.
"""
import json
import os
import pathlib
import shutil
import sys

ATLAS = pathlib.Path(r'C:\strehl-scratch\impl\qh-atlas\r')
S = pathlib.Path(r'C:\strehl-scratch\impl\qh-ux')
LIB = S / 'lib'
NAMES = {'ggs': 'Green-gold scarab', 'gs': 'Green scarab', 'gw': 'Glitter weevil', 'hq': 'Harlequin',
         'dfly': 'Dragonfly', 'bfly7-decode8': 'Butterfly', 'n11-decode8': 'Close-up n11',
         'ggs-ladder': 'Green-gold scarab ladder'}
FILES = ['result.tiff', 'master.tiff', 'evidence.strehl', 'live.strehl', 'highlight-report.jsonl',
         'result.depth.json', 'result.depth.tif', 'result.four-shot-groups.json']

owner = json.loads((S / 'owner' / 'projects.json').read_text(encoding='utf-8'))


def plain(v):
    return v[4:] if isinstance(v, str) and v.startswith('\\\\?\\') else v


runs, nodes = [], []
next_id = 1
for key in sys.argv[1:]:
    src = ATLAS / key
    log = (src / 'log.txt').read_text(encoding='utf-8', errors='replace')
    capture = next(l.split(': ', 1)[1] for l in log.splitlines() if l.startswith('capture: '))
    capture = str(pathlib.Path(capture))
    dst = LIB / 'runs' / key
    dst.mkdir(parents=True, exist_ok=True)
    for f in FILES:
        if (src / f).is_file() and not (dst / f).exists():
            shutil.copyfile(src / f, dst / f)
    shutil.copyfile(src / 'log.txt', dst / 'render.log')
    rec = next((r for r in owner['runs'] if plain(r['source']).lower() == capture.lower()), None)
    if rec is not None:
        sources = rec['sources']
        settings = rec.get('settings')
    else:
        meta = json.loads((src / 'result.depth.json').read_text())
        sources = []
        for name in meta['frames']:
            p = pathlib.Path(capture) / name
            st = p.stat()
            sources.append({'path': str(p), 'bytes': st.st_size, 'modified_ns': st.st_mtime_ns})
        settings = None
    run = {'directory': str(dst), 'source': capture,
           'output': str(dst / 'result.tiff'), 'log': str(dst / 'render.log'),
           'label': pathlib.Path(capture).name, 'created': int((src / 'result.tiff').stat().st_mtime),
           'status': 'Saved', 'frames': len(sources), 'sources': sources, 'settings': settings,
           'exposure': None, 'gate': None, 'workers': 32, 'pinned': False, 'imported': None}
    if settings is None:
        run.pop('settings')
    runs.append(run)
    sid, kid = next_id, next_id + 1
    next_id += 2
    nodes.append({'id': sid, 'parent': None, 'name': NAMES.get(key, key), 'kind': 'Subject', 'notes': '',
                  'expanded': True, 'stack': None, 'revisions': [], 'subject': {'created': run['created']}})
    stack = {'source': run['source'], 'sources': sources}
    if settings is not None:
        stack.update(settings=settings, exposure=None, gate=None, workers=32)
    nodes.append({'id': kid, 'parent': sid, 'name': run['label'], 'kind': 'Stack', 'notes': '',
                  'expanded': True, 'stack': stack, 'revisions': [run['directory']]})
    print(key, capture, 'owner record' if rec else 'synthesised sources', len(sources))
state = LIB / 'state' / 'Strehl'
state.mkdir(parents=True, exist_ok=True)
catalog = {'format': 2, 'layout': owner.get('layout', {}), 'runs': runs, 'nodes': nodes, 'selected': None,
           'photo_versions': [], 'photo_exports': [], 'export_directories': [], 'next_node_id': next_id}
(state / 'projects.json').write_text(json.dumps(catalog, indent=1), encoding='utf-8')
shutil.copyfile(S / 'owner' / 'develop-presets.json', state / 'develop-presets.json')
ex = json.loads((S / 'owner' / 'export-presets.json').read_text(encoding='utf-8'))
ex['destinations'] = {}
ex['names'] = {}
(state / 'export-presets.json').write_text(json.dumps(ex, indent=1), encoding='utf-8')
print(state / 'projects.json')
