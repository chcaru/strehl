"""Lane relief, round 3: Relief's field in a running desktop after what the review's staleness test could
not exercise: a dot on a photograph with the ground key, a preset applied, switching to another photograph
and back, and the master replaced under the same name by a different render (the nearest thing to a
re-stack without the rig), loaded again by the desktop's own path (switching away and back).

One desktop (round 3's head build) on scratch copies of the scarab's run (measured ground key) and the
weevil's, both in one scratch catalog as two revisions of one stack, with a granted folder holding an XMP
preset. After each step the agent's `preview` of two native regions is saved, with the recipe the editor
holds (development, the dots from their file, Relief) and the master it shows. `stale3_cmp.py` renders
each recipe offline in a fresh process and compares.

  python -I stale3.py <work> <scarab box: u0 v0 u1 v1> <dot box> <dot u v> <weevil box>
"""
import base64
import json
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk  # noqa: E402

work = Path(sys.argv[1]).resolve()
a = [float(v) for v in sys.argv[2:]]
boxes = {'scarab': {'body': a[0:4], 'dot': a[4:8]}, 'weevil': {'body': a[10:14]}}
dot_at = a[8:10]
work.mkdir(parents=True)
runs = {t: desk.make_run(t, work / f'run-{t}') for t in ('scarab', 'weevil')}
original = work / 'scarab-master-original.tiff'
shutil.copyfile(runs['scarab'] / 'master.tiff', original)
grant = work / 'grant'
grant.mkdir()
(grant / 'preset.xmp').write_text(
    '<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
    '<rdf:Description xmlns:crs="http://ns.adobe.com/camera-raw-settings/1.0/" crs:Exposure2012="+0.40" '
    'crs:Contrast2012="+15" crs:Shadows2012="+20" crs:Blacks2012="-10"/></rdf:RDF></x:xmpmeta>', encoding='utf-8')

# One catalog: both runs, each under a copy of its own stack node (the owner's catalog, read only), the
# node's revisions pointing at the scratch copies.
owner = json.loads(desk.OWNER_CATALOG.read_text(encoding='utf-8'))
records, nodes, stack_of = [], [], {}
for t, d in runs.items():
    src = str(desk.LIB / desk.PICS[t])
    rec = [r for r in owner['runs'] if desk.plain(r['directory']).lower() == src.lower()][0]
    rec = json.loads(json.dumps(rec))
    for key in ('directory', 'output', 'log'):
        rec[key] = desk.plain(rec[key]).replace(src, str(d))
    records.append(rec)
    node = [n for n in owner['nodes'] if any(desk.desk_plain_eq(r, src) for r in (n.get('revisions') or []))][0]
    node = json.loads(json.dumps(node))
    node['revisions'] = [rec['directory']]
    # Its subject and project, copied as they are.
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
           'selected': None,
           'next_node_id': max(n['id'] for n in nodes) + 1}
dw = work / 'desk'
(dw / 'state').mkdir(parents=True)
(dw / 'out').mkdir()
(dw / 'catalog.json').write_text(json.dumps(catalog, indent=2), encoding='utf-8')
settings = desk.dead_end_settings(dw)
code, out, err = desk.ctl(desk.EXE['head'], dw, 'launch', '--open-run', str(runs['scarab']), '--catalog',
                          str(dw / 'catalog.json'), '--output-dir', str(dw / 'out'), '--capture-settings',
                          str(settings), '--grant', str(grant), timeout=120)
assert code == 0, (code, out, err)
pid = json.loads(out)['data']['pid']


class S:
    revision = 0


def snapshot():
    code, out, err = desk.ctl(desk.EXE['head'], dw, 'snapshot')
    assert code == 0, (code, err)
    data = json.loads(out)['data']
    S.revision = data['revision']
    return data['result']


def call(command, timeout=120):
    snapshot()
    path = dw / 'request.json'
    path.write_text(json.dumps({'expected_revision': S.revision, 'command': command}), encoding='utf-8')
    code, out, err = desk.ctl(desk.EXE['head'], dw, 'call', '--request', str(path), timeout=timeout)
    try:
        return code, json.loads(out) if out.strip() else {'error': err}
    except json.JSONDecodeError:
        return code, {'raw': out, 'stderr': err}


def ready(limit=300):
    deadline = time.monotonic() + limit
    while True:
        snap = snapshot()
        if snap.get('photo_ready') and not (snap.get('display') or {}).get('pending'):
            time.sleep(1.5)
            return snap
        assert time.monotonic() < deadline, 'photograph never ready'
        time.sleep(1.0)


log = []


def capture(name, tag, master):
    snap = ready()
    recipe = snap['development']
    spots = runs[tag] / 'result.strehl-ground-spots.json'
    recipe['ground_spots'] = (json.loads(spots.read_text(encoding='utf-8')).get('ground_spots', [])
                              if spots.exists() else [])
    (work / f'{name}-recipe.json').write_text(json.dumps(recipe), encoding='utf-8')
    entry = {'name': name, 'tag': tag, 'master': str(master), 'master_sha': desk.sha(master),
             'relief': snap.get('relief'), 'spots': len(recipe['ground_spots']), 'previews': {}}
    for region, box in boxes[tag].items():
        code, reply = call({'operation': 'preview', 'target': {'kind': 'final'},
                            'region': {'kind': 'rectangle', 'min': box[:2], 'max': box[2:]}, 'max_side': 1024},
                           timeout=240)
        try:
            data = (reply.get('image') or reply['data'].get('image') or reply['data']['result']['image'])['data']
            p = work / f'{name}-{region}-preview.png'
            p.write_bytes(base64.b64decode(data))
            entry['previews'][region] = {'png': str(p), 'box': box}
        except (KeyError, TypeError):
            entry['previews'][region] = {'error': json.dumps(reply)[:300]}
    log.append(entry)
    print(json.dumps(entry), flush=True)


def select(tag):
    code, reply = call({'operation': 'select_run', 'stack_id': stack_of[tag], 'run_index': 0})
    print('select', tag, code, json.dumps(reply)[:200], flush=True)
    time.sleep(3)


try:
    ready()
    print(call({'operation': 'set_relief', 'strength': 1.0}), flush=True)
    capture('e00-scarab-relief1.00', 'scarab', original)
    code, reply = call({'operation': 'clear_ground_spot', 'at': dot_at, 'reach_px': 12})
    print('dot', code, json.dumps(reply)[:300], flush=True)
    log.append({'name': 'dot', 'code': code, 'reply': json.dumps(reply)[:400]})
    capture('e01-scarab-dot', 'scarab', original)
    code, reply = call({'operation': 'import_preset', 'grant_id': 'folder-1', 'relative_path': 'preset.xmp'})
    print('preset', code, json.dumps(reply)[:300], flush=True)
    log.append({'name': 'preset', 'code': code, 'reply': json.dumps(reply)[:400]})
    time.sleep(3)
    capture('e02-scarab-preset', 'scarab', original)
    select('weevil')
    print(call({'operation': 'set_relief', 'strength': 1.0}), flush=True)
    capture('e03-weevil-relief1.00', 'weevil', runs['weevil'] / 'master.tiff')
    select('scarab')
    capture('e04-scarab-again', 'scarab', original)
    select('weevil')
    ready()
    # The scarab's master replaced under the same name by a different render while the desktop is open.
    altered = work / 'scarab-master-altered.tiff'
    r = desk.subprocess.run([str(desk.EXE['alter']), str(original), str(altered), '3000', '3400', '1.6'],
                            capture_output=True, text=True)
    print('alter', r.returncode, r.stdout.strip(), r.stderr[-300:], flush=True)
    shutil.copyfile(altered, runs['scarab'] / 'master.tiff')
    select('scarab')
    capture('e05-scarab-new-master', 'scarab', altered)
finally:
    time.sleep(3)
    code, out, err = desk.ctl(desk.EXE['head'], dw, 'shutdown', timeout=60)
    gone = False
    for _ in range(120):
        alive = desk.subprocess.run(['tasklist', '/FI', f'PID eq {pid}', '/NH'], capture_output=True,
                                    text=True).stdout
        if str(pid) not in alive:
            gone = True
            break
        time.sleep(1.0)
    (work / 'report.json').write_text(json.dumps({'log': log, 'boxes': boxes, 'dot_at': dot_at,
                                                  'shutdown': [code, gone]}, indent=1), encoding='utf-8')
    print('done', code, 'gone' if gone else 'STILL RUNNING', flush=True)
