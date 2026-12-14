"""Lane expose-long: a survey-shaped fixture of night 5's beetle from its RAWs, for the exposure rule's tests.

  python -X faulthandler n5_fixture.py <archive tool> <capture (arm A1)> <out.json>

The night has no Calibrate survey of the beetle. This reads what a survey's census and body would read, from member 1
of every group of A1 (1 s, ISO 100, 32 planes over the subject's whole depth), each restored from its archive into
scratch, decoded with rawpy (the visible image copied inside the context) and deleted:
- subject sites: level (DN - black) / (white - black) at least 0.02 (the ground reads under 0.005);
- census per colour: the 99.9th, 99.99th percentile and the maximum of the subject sites, in units of this 1 s
  frame's full scale (nothing clips at 1 s, so no short frame is needed);
- body per colour: median, 99th and 99.9th percentile of the subject sites under 2 x the green 99.9th percentile
  (the survey sets aside highlights more than a stop over the body); top = the largest colour's 99.9th;
- advice.accept: the full exposure, 0.8 / top seconds (the survey's rule); advice.body_first: two stops over it
  (the survey's ceiling, BODY_FIRST_MAX_STOPS; its 1 % share limit is not evaluated here);
- step.tiles: 4 x 79, night 5's smallest count of the restoration's planned tiles on A (128 px) in the survey's
  64 px tiles (DERIVED: the survey's own count needs its dense cluster).
"""
import json
import pathlib
import subprocess
import sys

import numpy as np
import rawpy

tool, cap, outp = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
TMP = pathlib.Path('C:/strehl-scratch/impl/expose-long/raw/fixture')
TMP.mkdir(parents=True, exist_ok=True)
names = []
for ln in (cap / 'events.jsonl').read_text().splitlines():
    e = json.loads(ln)
    if e.get('event') == 'capture_buffered':
        for f in e['data']['response']['files']:
            if f['member_index'] == 1 and f.get('tier', 'base') == 'base':
                names.append(f['name'])
samples = {0: [], 1: [], 2: []}
n_sites = 0
for name in names:
    dst = TMP / name
    dst.unlink(missing_ok=True)
    r = subprocess.run([tool, 'restore', str(cap / (name + '.straw')), '--output-dir', str(TMP)], capture_output=True,
                       text=True)
    if r.returncode != 0:
        raise SystemExit(r.stderr)
    with rawpy.imread(str(dst)) as raw:
        img = raw.raw_image_visible.copy()
        cols = raw.raw_colors_visible.copy()
        black = float(np.mean(raw.black_level_per_channel))
        white = float(raw.white_level)
    dst.unlink()
    lev = (img.astype(np.float32) - black) / (white - black)
    subj = lev >= 0.02
    n_sites += int(subj.sum())
    for c, ids in ((0, [0]), (1, [1, 3]), (2, [2])):
        v = lev[subj & np.isin(cols, ids)]
        samples[c].append(v[::7] if len(v) > 2_000_000 else v)
    print(name, int(subj.sum()), flush=True)
TMP.rmdir()
allv = {c: np.concatenate(v) for c, v in samples.items()}
census = {}
for c, k in ((0, 'r'), (1, 'g'), (2, 'b')):
    v = allv[c]
    census[k] = dict(p999=float(np.percentile(v, 99.9)), p9999=float(np.percentile(v, 99.99)), max=float(v.max()))
g999 = census['g']['p999']
body = {}
for c, k in ((0, 'r'), (1, 'g'), (2, 'b')):
    v = allv[c][allv[c] < 2 * g999]
    body[k] = dict(p50=float(np.percentile(v, 50)), p99=float(np.percentile(v, 99)), p999=float(np.percentile(v, 99.9)))
top = max(body[k]['p999'] for k in 'rgb')
accept = 0.8 / top
fixture = {
    'source': 'night 5 beetle, arm A1 member-1 RAWs (lane expose-long scripts/n5_fixture.py); not a Calibrate survey',
    'shutters': {'iso': 100, 'long_effective_s': 1.0},
    'levels': [512.0, 15360.0],
    'body': dict(body, top=top, sites=n_sites),
    'census': dict(census, top=max(census[k]['max'] for k in 'rgb'), highlights=True),
    'advice': {'accept': {'s': accept}, 'body_first': {'s': 4.0 * accept}, 'suggested': 'accept'},
    'step': {'tiles': 4 * 79},
}
pathlib.Path(outp).write_text(json.dumps(fixture, indent=1) + '\n')
print(json.dumps(fixture, indent=1))
