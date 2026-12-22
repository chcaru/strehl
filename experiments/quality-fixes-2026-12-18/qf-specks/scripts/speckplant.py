"""qf-specks, copied from the review of qf-closeupp0: lone bright sites planted into member 1 of some planes of an arm, in the RAW files.

    python -I speckplant.py <arm dir> <out arm dir> <out specks.csv> planes=4,12,20,28 [per=150]
                              [member=1] [levels=100,300,630,2000] [track=0] [seed=1000]

Member 1 of a four-shot group and the single-shot arm's frame of the same plane are the same RAW, and the same seed
gives the same sites, so both arms carry the same specks. Strengths 100, 300, 630 and 2,000 DN in turn, one site each,
random over the frame, at least 60 sites apart, clipped at 16,383. The files are copies in this lane's scratch.
Added by qf-specks: member=N plants in that shot instead of the first; levels; seed; track=1 gives every speck a second
site at 40 % beside it (right) and a third at 10 % below, as the dark frames' tracks have.
"""
import hashlib, json, pathlib, shutil, subprocess, sys
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import plant as P

arm, out, tab, *o = sys.argv[1:]
o = dict(x.split('=') for x in o)
arm, out = pathlib.Path(arm), pathlib.Path(out)
assert str(out).lower().startswith('c:\\strehl-scratch\\impl\\qf-specks\\arms\\'), out
shutil.copytree(arm, out)
ev = [json.loads(x) for x in open(arm / 'events.jsonl', encoding='utf-8')]
rows, got = [], {}
LV = [int(v) for v in o.get('levels', '100,300,630,2000').split(',')]
for k in (int(v) for v in o['planes'].split(',')):
    e = [e for e in ev if e['data']['ordinal'] == k][0]
    f = sorted(e['data']['response']['files'], key=lambda f: f['member_index'])[int(o.get('member', 1)) - 1]
    tmp = out / 'tmp'; tmp.mkdir()
    subprocess.run([P.TOOL, 'restore', str(out / (f['name'] + '.straw')), '--output-dir', str(tmp)], check=True, capture_output=True)
    buf = bytearray((tmp / f['name']).read_bytes())
    off, w, h = P.strip(buf)
    raw = np.frombuffer(buf, '<u2', w * h, off).reshape(h, w).copy()
    rng = np.random.default_rng(int(o.get('seed', 1000)) + k)
    pts = []
    while len(pts) < int(o.get('per', 150)):
        x, y = int(rng.integers(300, P.W - 300)), int(rng.integers(300, P.H - 300))
        if all(abs(x - a) > 60 or abs(y - b) > 60 for a, b in pts):
            pts.append((x, y))
    for n, (x, y) in enumerate(pts):
        a = LV[n % len(LV)]
        v = int(raw[P.Y0 + y, P.X0 + x])
        raw[P.Y0 + y, P.X0 + x] = min(v + a, 16383)
        if o.get('track') == '1':
            for dx, dy, q in ((1, 0, .4), (0, 1, .1)):
                raw[P.Y0 + y + dy, P.X0 + x + dx] = min(int(raw[P.Y0 + y + dy, P.X0 + x + dx]) + int(q * a), 16383)
        rows.append((k, x, y, a, v - 512))
    buf[off:off + w * h * 2] = raw.astype('<u2').tobytes()
    (tmp / f['name']).write_bytes(buf)
    (out / (f['name'] + '.straw')).unlink()
    subprocess.run([P.TOOL, 'pack', str(tmp / f['name']), str(out / (f['name'] + '.straw'))], check=True, capture_output=True)
    got[f['name']] = (hashlib.sha256(buf).hexdigest(), len(buf))
    shutil.rmtree(tmp)
def fix(x):
    if isinstance(x, dict):
        if x.get('name') in got and 'sha256' in x:
            x['sha256'], x['bytes'] = got[x['name']]
        for v in x.values(): fix(v)
    elif isinstance(x, list):
        for v in x: fix(v)
fix(ev)
with open(out / 'events.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
    fh.writelines(json.dumps(e) + '\n' for e in ev)
r = [json.loads(x) for x in open(arm / 'transfer-receipts.jsonl', encoding='utf-8')]
for x in r:
    if x['logical_name'] in got: x['sha256'] = got[x['logical_name']][0]
with open(out / 'transfer-receipts.jsonl', 'w', encoding='utf-8', newline='\n') as fh:
    fh.writelines(json.dumps(x) + '\n' for x in r)
shutil.copyfile(str(arm) + '.arm.json', str(out) + '.arm.json')
np.savetxt(tab, np.array(rows), fmt='%d', delimiter=',', header='plane,x,y,dn,under', comments='')
print('planted', len(rows), 'specks in', len(got), 'files')
