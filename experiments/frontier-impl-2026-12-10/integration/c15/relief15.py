"""Candidate 15, check 4: Relief on in the packaged desktop, on scratch copies of two photographs.

One headless desktop (candidate 15's package) with a scratch catalog holding copies of the scarab's run (measured
ground key) and the weevil's (dark key), made from the lane's master copies. On the scarab:
- e0: Relief off; a preview of a native region across the silhouette and a full-size 16-bit sRGB TIFF export;
- set_relief 1.0; Relief's file is read back;
- e1: the preview and a full-size TIFF export again;
- undo (e2: preview, Relief, the file), redo (e3);
- a look edit (exposure +0.3) after the redo (e4: preview and the recipe the editor holds).
Then the weevil: set_relief 1.0 and a look edit (e5: preview and recipe).
relief15_cmp.py compares the previews with the exports and with fresh offline renders.

  python -I relief15.py <work>
"""
import base64
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import d15  # noqa: E402

EXE = d15.EXE['c15']
W, H = 9504, 6336
# 1000 px native regions round the lane's round 3 silhouette boxes.
PIX = {'scarab': (7770, 2590, 8770, 3590), 'weevil': (6410, 3090, 7410, 4090)}
BOX = {t: [x0 / W, y0 / H, x1 / W, y1 / H] for t, (x0, y0, x1, y1) in PIX.items()}

work = Path(sys.argv[1]).resolve()
work.mkdir(parents=True)
runs = {t: d15.make_run(t, work / f'run-{t}') for t in ('scarab', 'weevil')}
owner = json.loads(d15.OWNER_CATALOG.read_text(encoding='utf-8'))
records, nodes, stack_of = [], [], {}
for t, d in runs.items():
    src = str(d15.LIB / d15.PICS[t])
    rec = [r for r in owner['runs'] if d15.plain(r['directory']).lower() == src.lower()][0]
    rec = json.loads(json.dumps(rec))
    for key in ('directory', 'output', 'log'):
        rec[key] = d15.plain(rec[key]).replace(src, str(d))
    records.append(rec)
    node = [n for n in owner['nodes'] if any(d15.desk_plain_eq(r, src) for r in (n.get('revisions') or []))][0]
    node = json.loads(json.dumps(node))
    node['revisions'] = [rec['directory']]
    up, chain = node, []
    while up.get('parent') is not None:
        up = [n for n in owner['nodes'] if n['id'] == up['parent']][0]
        chain.append(json.loads(json.dumps(up)))
    for n in [node] + chain:
        if n['kind'] != 'Stack':
            n['revisions'] = []
        if all(m['id'] != n['id'] for m in nodes):
            nodes.append(n)
    stack_of[t] = node['id']
catalog = {'format': owner.get('format'), 'layout': owner.get('layout', {}), 'runs': records, 'nodes': nodes,
           'selected': None, 'next_node_id': max(n['id'] for n in nodes) + 1}
dw = work / 'desk'
(dw / 'state').mkdir(parents=True)
(dw / 'out').mkdir()
(dw / 'catalog.json').write_text(json.dumps(catalog, indent=2), encoding='utf-8')
settings = d15.dead_end_settings(dw)
code, out, err = d15.ctl(EXE, dw, 'launch', '--open-run', str(runs['scarab']), '--catalog', str(dw / 'catalog.json'),
                         '--output-dir', str(dw / 'out'), '--capture-settings', str(settings), timeout=120)
assert code == 0, (code, out, err)
pid = json.loads(out)['data']['pid']
rev = [0]


def snapshot():
    code, out, err = d15.ctl(EXE, dw, 'snapshot')
    assert code == 0, (code, err)
    data = json.loads(out)['data']
    rev[0] = data['revision']
    return data['result']


def call(command, timeout=240):
    snapshot()
    path = dw / 'request.json'
    path.write_text(json.dumps({'expected_revision': rev[0], 'command': command}), encoding='utf-8')
    code, out, err = d15.ctl(EXE, dw, 'call', '--request', str(path), timeout=timeout)
    try:
        return code, json.loads(out) if out.strip() else {'error': err}
    except json.JSONDecodeError:
        return code, {'raw': out, 'stderr': err}


def ready(limit=300):
    deadline = time.monotonic() + limit
    while True:
        snap = snapshot()
        busy = (snap.get('export_capabilities') or {}).get('busy') is True
        if snap.get('photo_ready') and not (snap.get('display') or {}).get('pending') and not busy:
            time.sleep(1.5)
            return snap
        assert time.monotonic() < deadline, 'photograph never ready'
        time.sleep(1.0)


log = []


def side(tag):
    p = runs[tag] / 'result.strehl-relief.json'
    return p.read_text(encoding='utf-8') if p.exists() else None


def capture(name, tag):
    snap = ready()
    recipe = snap['development']
    spots = runs[tag] / 'result.strehl-ground-spots.json'
    recipe['ground_spots'] = (json.loads(spots.read_text(encoding='utf-8')).get('ground_spots', [])
                              if spots.exists() else [])
    (work / f'{name}-recipe.json').write_text(json.dumps(recipe), encoding='utf-8')
    entry = {'name': name, 'tag': tag, 'relief': snap.get('relief'), 'relief_held': snap.get('relief_held'),
             'relief_file': side(tag), 'error': snap.get('error'), 'box': BOX[tag], 'pix': PIX[tag],
             'master': str(runs[tag] / 'master.tiff')}
    code, reply = call({'operation': 'preview', 'target': {'kind': 'final'},
                        'region': {'kind': 'rectangle', 'min': BOX[tag][:2], 'max': BOX[tag][2:]},
                        'max_side': 1024})
    try:
        data = (reply.get('image') or reply['data'].get('image') or reply['data']['result']['image'])['data']
        p = work / f'{name}-preview.png'
        p.write_bytes(base64.b64decode(data))
        entry['preview'] = str(p)
    except (KeyError, TypeError):
        entry['preview_error'] = json.dumps(reply)[:400]
    log.append(entry)
    print(json.dumps(entry), flush=True)
    return entry


def export_tiff(name, tag):
    code, reply = call({'operation': 'export', 'file_name': name, 'format': 'tiff', 'color_space': 'srgb',
                        'hdr': False})
    assert code == 0, reply
    deadline = time.monotonic() + 900
    while True:
        found = [p for p in (*runs[tag].glob(name + '.*'), *(dw / 'out').rglob(name + '.*')) if p.is_file()]
        if found and (snapshot().get('export_capabilities') or {}).get('busy') is not True:
            time.sleep(2.0)
            dest = work / f'{name}.tiff'
            shutil.move(str(found[0]), dest)
            log.append({'name': name, 'export': str(dest)})
            print('export', name, dest, flush=True)
            return dest
        assert time.monotonic() < deadline, 'export never appeared'
        time.sleep(2.0)


def develop(change):
    recipe = snapshot()['development']
    change(recipe)
    code, reply = call({'operation': 'set_develop', 'recipe': recipe})
    log.append({'name': 'set_develop', 'code': code, 'reply': json.dumps(reply)[:200]})


def step(name, command):
    code, reply = call(command)
    log.append({'name': name, 'code': code, 'reply': json.dumps(reply)[:300]})
    print(name, code, json.dumps(reply)[:300], flush=True)


try:
    ready()
    capture('e0-scarab-off', 'scarab')
    export_tiff('e0-scarab-off-export', 'scarab')
    step('set_relief 1.0', {'operation': 'set_relief', 'strength': 1.0})
    capture('e1-scarab-relief1.00', 'scarab')
    export_tiff('e1-scarab-relief100-export', 'scarab')
    step('undo', {'operation': 'undo'})
    capture('e2-scarab-undo', 'scarab')
    step('redo', {'operation': 'redo'})
    capture('e3-scarab-redo', 'scarab')
    develop(lambda r: r['global'].__setitem__('exposure', round(r['global']['exposure'] + 0.3, 3)))
    capture('e4-scarab-look-edit', 'scarab')
    step('select weevil', {'operation': 'select_run', 'stack_id': stack_of['weevil'], 'run_index': 0})
    time.sleep(3)
    ready()
    step('set_relief 1.0 weevil', {'operation': 'set_relief', 'strength': 1.0})
    develop(lambda r: r['global'].__setitem__('contrast', r['global']['contrast'] + 10))
    capture('e5-weevil-relief1.00-look-edit', 'weevil')
finally:
    time.sleep(3)
    code, out, err = d15.ctl(EXE, dw, 'shutdown', timeout=60)
    gone = False
    for _ in range(120):
        alive = d15.subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'], capture_output=True,
                                   text=True).stdout
        if str(pid) not in alive:
            gone = True
            break
        time.sleep(1.0)
    (work / 'report.json').write_text(json.dumps({'log': log, 'shutdown': [code, gone],
                                                  'relief_files': {t: side(t) for t in runs}}, indent=1),
                                      encoding='utf-8')
    print('done', code, 'gone' if gone else 'STILL RUNNING', flush=True)
