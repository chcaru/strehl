"""Round five, F12 and Relief: a layer before the curve on a made picture with a ground key, by `strehl develop`. How far beside it does each file change? layer5.py [old|head]"""
import os; os.environ['GUARD_GB'] = '2.5'
from kit import *
from PIL import Image; Image.MAX_IMAGE_PIXELS = None
import cv2
WHO = {'old': MAIN, 'head': HEAD}; W, H = 3168, 1056            # the key reaches 3 + 3 px here
OUT = R / 'tmp' / f'layer-{time.time_ns()}'; OUT.mkdir(parents=True); ST = OUT / 'state'; (OUT / 'store').mkdir(); BASE = env(ST, True)
os.environ.update({k: v for k, v in BASE.items() if k not in ('USERPROFILE', 'HOME')} | {'BENCH_HISTORY': str(HEAD / 'strehl-history.exe'), 'BENCH_STORE': str(OUT / 'store'), 'STREHL_EDIT_HISTORY': 'on'})
sys.path.insert(0, str(WT / 'scripts')); from bench import history as bh
run = OUT / 'run'; run.mkdir(); y, x = np.mgrid[:H, :W]; rng = np.random.default_rng(5)
r = np.hypot((x - W / 2) / (W * .3), (y - H / 2) / (H * .4)); body = np.where(r < 1, (.25 + .2 * np.sin(x / 9) * np.sin(y / 7)) * np.where(x > W / 2, 1, .2), 0) + .0012 + .0008 * rng.random((H, W)); del r
rgb = np.stack([body, body * 1.2, body * .7], -1).astype('f4'); del body
tifffile.imwrite(run / 'master.tiff', rgb, photometric='rgb', metadata=None, software='Strehl scene-linear master v1', description=LINEAR); tifffile.imwrite(run / 'result.tiff', (rgb.clip(0, 1) ** (1 / 2.2) * 65535).astype('u2'), photometric='rgb'); del rgb
(run / 'render.log').write_text(f'wrote           : result.partial.tiff ({W} x {H}, 16-bit RGB, Malvar-He-Cutler demosaic)\n'); (run / 'strehl-keeps.json').write_text('{"format": 2, "settings_number": 3, "said_by": "a person"}', 'utf-8'); e = run / 'result.strehl-edits.json'
KEY = {'backdrop': {'key': 'ground', 'enabled': True, 'pedestal': 0.0, 'threshold': .004, 'softness': .5}}
class P(bh.Kept): settings_file, folder, author, size, turn, name = e, run, 'agent r', (W, H), 0, 'made'
PLACE = {'on the ground': (2750, 120, 100, 100), 'over the edge': (2480, 480, 160, 120)}
plain = json.loads(e.read_text('utf-8')) if e.exists() else None; recs = {}
for name, (a, b, c, d) in PLACE.items():
    g = bh.layer(P(), np.zeros((d, c, 3), 'f4') + (.05, .4, .6), at=(a, b), before='curve', marks=['drawn'], name=name); recs[name] = json.loads(e.read_text('utf-8')); model(HEAD, e, ST, 'undo', True, number=g.lines[0]); plain = json.loads(e.read_text('utf-8'))
KINDS = {'p.png': [], 't.tiff': [], 'j.jpg': [], 'a.avif': [], 'h.avif': ['--hdr'], 'g.avif': ['--hdr', '--gain-map']}
def read(f): return tifffile.imread(f) if f.suffix == '.tiff' else np.asarray(Image.open(f))
def dev(exe, name, rec, relief, more):
    e.write_text(json.dumps(rec), 'utf-8'); q = run / 'result.strehl-relief.json'; q.unlink(missing_ok=True); relief and q.write_text(json.dumps({'format': 1, 'relief': relief[0], 'bare': relief[1]})); f = OUT / name; f.unlink(missing_ok=True)
    p = subprocess.run([str(exe / 'strehl.exe'), 'develop', str(run / 'master.tiff'), '--out', str(f), '--recipe', str(e), '--side-files', *more], capture_output=True, text=True, encoding='utf-8', env=BASE)
    if p.returncode: say('   refused', (p.stdout + p.stderr)[-300:])
    return f if f.exists() else None
for who in [a for a in sys.argv[1:] if a in WHO] or ['old', 'head']:
    for name, (a, b, c, d) in PLACE.items():
        for what, relief, extra, kinds in (('no Relief', None, {}, KINDS), ('Relief 0.8 as set today (bare)', (.8, True), {}, ('t.tiff',)), ('Relief 0.8 of an older file', (.8, False), {}, ('t.tiff',)), ('Glints 0.5', None, {'glints': .5}, ('t.tiff',))):
            for k in kinds:
                A, B = (dev(WHO[who], n + k, rec | KEY | extra, relief, KINDS[k]) for n, rec in (('with-', recs[name]), ('out-', plain)))
                if not (A and B): continue
                A, B = read(A).astype('i4'), read(B).astype('i4'); off = abs(A - B).max(-1); full = 65535 if off.max() > 255 or k == 't.tiff' else 255; own = off[b:b + d, a:a + c].copy(); dark = B.max(-1) == 0; off[b:b + d, a:a + c] = 0; yy, xx = np.nonzero(off); far = int(np.maximum(np.maximum(a - xx, xx - (a + c - 1)), np.maximum(b - yy, yy - (b + d - 1))).max()) if len(xx) else 0
                g = off[dark]; say(f'{who:4} {name}, {what}, {k}', f'beside it {len(xx)} of {off.size} px, the farthest {far} px, at the most {off.max()} and in the middle {np.median(off[off > 0]) if len(xx) else 0:.0f} of {full}; of the black ground {(g > 0).sum()} px, up to {g.max() if g.size else 0}; on it {100 * (own > full / 64).mean():.0f} %')
