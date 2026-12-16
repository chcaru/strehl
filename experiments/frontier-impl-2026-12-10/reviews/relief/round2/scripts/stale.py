"""Review of lane relief, round 2, point 2: is Relief's field ever stale in a running desktop?

One desktop (this branch's round 2 build) on a scratch copy of a run, Relief 1.00. After each edit, the
agent's `preview` of a native region (it renders through the same process-wide field cache as the view and
the exports) is saved, with the recipe the editor holds (development + Relief). Afterwards each recipe is
rendered offline by a fresh process (`review-relief-dump view`, no cache shared), and the two are compared.
A stale field shows as a difference larger than dither (1 code).

  python -I stale.py <tag> <work> <u0> <v0> <u1> <v1>
"""
import base64
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import desk  # noqa: E402

desk.EXE['new2'] = Path(r'C:\strehl-scratch\impl\review-relief\bin\Strehl-review2.exe')
tag, work = sys.argv[1], Path(sys.argv[2]).resolve()
box = [float(v) for v in sys.argv[3:7]]
work.mkdir(parents=True)
run = desk.make_run(tag, work / 'run')
s = desk.Session(desk.EXE['new2'], work / 'desk', tag, run)
log = []


def settle():
    time.sleep(1.0)


def capture(name):
    snap = s.snapshot()
    recipe = snap['development']
    spots = run / 'result.strehl-ground-spots.json'
    if spots.exists():
        recipe['ground_spots'] = json.loads(spots.read_text(encoding='utf-8')).get('ground_spots', [])
    relief = snap.get('relief')
    (work / f'{name}-recipe.json').write_text(json.dumps(recipe), encoding='utf-8')
    code, reply = s.call({'operation': 'preview', 'target': {'kind': 'final'},
                          'region': {'kind': 'rectangle', 'min': box[:2], 'max': box[2:]}, 'max_side': 1024},
                         timeout=180)
    img = None
    try:
        data = (reply.get('image') or reply['data'].get('image') or reply['data']['result']['image'])['data']
        (work / f'{name}-preview.png').write_bytes(base64.b64decode(data))
        img = str(work / f'{name}-preview.png')
    except (KeyError, TypeError):
        pass
    entry = {'name': name, 'relief': relief, 'preview_code': code, 'preview': img,
             'reply': None if img else json.dumps(reply)[:400]}
    log.append(entry)
    print(json.dumps(entry), flush=True)


def develop(change):
    recipe = s.snapshot()['development']
    change(recipe)
    code, reply = s.call({'operation': 'set_develop', 'recipe': recipe})
    settle()
    return code, json.dumps(reply)[:200]


print(s.call({'operation': 'set_relief', 'strength': 1.0}), flush=True)
settle()
capture('e00-base')
develop(lambda r: r.__setitem__('glints', 0.7))
capture('e01-glints0.7')
develop(lambda r: r.setdefault('heals', []).append(
    {'center': [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2], 'radius': [0.008, 0.012], 'source_offset': [-0.03, 0.0]}))
capture('e02-heal')
bd = s.snapshot()['development'].get('backdrop')
if bd:
    develop(lambda r: r['backdrop'].__setitem__('threshold', r['backdrop']['threshold'] * 1.5))
    capture('e03-backdrop')
code, reply = s.call({'operation': 'clear_ground_spot', 'at': [0.03, 0.03]})
log.append({'name': 'dot', 'code': code, 'reply': json.dumps(reply)[:300]})
settle()
capture('e04-dot')
develop(lambda r: r['global'].__setitem__('temperature', r['global']['temperature'] + 15))
capture('e05-warmth')
develop(lambda r: r['global'].__setitem__('exposure', r['global']['exposure'] + 2.0))
capture('e06-exposure+2')
print(s.call({'operation': 'undo'}), flush=True)
settle()
capture('e07-undo')
print(s.call({'operation': 'redo'}), flush=True)
settle()
capture('e08-redo')
develop(lambda r: r['global'].__setitem__('exposure', r['global']['exposure'] - 4.0))
capture('e09-exposure-2')
print(s.call({'operation': 'set_relief', 'strength': 1.25}), flush=True)
settle()
capture('e10-relief1.25')
import psutil  # noqa: E402
mi = psutil.Process(s.pid).memory_info()
mem = {'peak_private_gb': round(mi.peak_pagefile / 2**30, 2), 'peak_working_set_gb': round(mi.peak_wset / 2**30, 2),
       'private_now_gb': round(mi.private / 2**30, 2)}
print('memory', mem, flush=True)
close = s.close()
(work / 'report.json').write_text(json.dumps({'log': log, 'memory': mem, 'close': close, 'box': box}, indent=1),
                                  encoding='utf-8')
print('done', close)
