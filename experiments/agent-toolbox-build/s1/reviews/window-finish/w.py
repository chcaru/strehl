"""Tools of this review: my own route to a finished window, straight through `strehl window` and never the bench.
A window's arrays lie on their side (master as stored); `up` turns them upright."""
import hashlib, json, os, pathlib, subprocess, sys, time
import numpy as np, tifffile
sys.dont_write_bytecode = True
G = pathlib.Path('G:/strehl-work/tb-review-window-finish'); R = pathlib.Path('G:/strehl-work')
EXE = pathlib.Path(os.environ.get('RV_EXE', G/'bin/strehl.exe'))
WIN = {'scarab': R/'tb3-window/store3/scarab', 'dragonfly': R/'tb3-window/store3/dragonfly', 'beetle': R/'tb3-window/store3/beetle',
       'mended': R/'qf-joinblack/judge/store/scarab-long', 'mended-colour': R/'qf-joinblack/judge/store/scarab-colour'}
MASTER = {'scarab': R/'qf-glintring/out/unset-gs/master.tiff', 'dragonfly': R/'qf-glintring/out/unset-dfly/master.tiff', 'beetle': R/'qf-pitfloor/masters/be-off/master.tiff'}
OFF = {'scarab': R/'qf-glintring/out/off-gs/master.tiff', 'dragonfly': R/'qf-glintring/out/off-dfly/master.tiff'}
RING4 = {'scarab': R/'qf-glintring/out/ring-gs/master.tiff', 'dragonfly': R/'qf-glintring/out/ring-dfly/master.tiff'}
REC = lambda n: R/f'tb3-window/fin/w1/{n}/finish.json'
RING = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_GLINT_LAYER_RADIUS': '8'}
CURE = {'STREHL_PYRAMID_PITS': 'two-reads', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
LAYEROFF = {'STREHL_GLINT_LAYER': 'off'}
up = lambda a: np.rot90(a, 1)
head = lambda d: json.loads((pathlib.Path(d)/'window.json').read_text())
def env():
    e = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_', 'BENCH_'))}
    for k, s in (('LOCALAPPDATA', 'local'), ('TEMP', 'temp'), ('TMP', 'temp'), ('STREHL_CACHE_DIR', 'cache')):
        e[k] = str(G/s); os.makedirs(e[k], exist_ok=True)
    return e | dict(STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
def call(*cmd, check=True, exe=None, **more):
    r = subprocess.run([str(c) for c in (exe or EXE, *cmd)], env=env() | more, capture_output=True, text=True, errors='replace')
    if check and r.returncode: raise SystemExit(f'exit {r.returncode}: {r.stderr[-1800:]}')
    return r
def finish(d, tag, sets=None, rec=None, light=None, on='processor', extra=(), check=True, exe=None):
    """Finished lying array (float32, 1.0 the white), the merge (12 site planes) and what the program said."""
    out = G/'out'/tag; h = head(d); cmd = ['window', d, '--on', on, '--finish', '--out', out, '--filled-by', h['build'][:12]]
    for k, v in (sets or {}).items(): cmd += ['--set', f'{k}={v}']
    if rec: cmd += ['--measured', rec]
    if 'noise' not in h: cmd += ['--camera', 'ILCE-7CR:100']
    if light is not None:
        out.mkdir(parents=True, exist_ok=True); np.asarray(light, '<f4').tofile(out/'in.f32'); cmd += ['--light', out/'in.f32']
    r = call(*cmd, *extra, check=check, exe=exe); out.mkdir(parents=True, exist_ok=True); (out/'log.txt').write_text(r.stdout+r.stderr, encoding='utf8')
    if r.returncode: return None, None, r
    told = json.loads((out/'fold.json').read_text()); f = told.get('finished') or told[on]['finished']
    a = tifffile.imread(out/f['file']); (out/f['file']).unlink()
    m = None if light is not None else np.fromfile(out/f'light-{on}.f32', '<f4').reshape(-1, h['rect'][3], h['rect'][2])
    for q in ('in.f32', f'light-{on}.f32'): (out/q).unlink(missing_ok=True)
    return a, m, told
def target(file, d):
    x, y, w, h = [2*v for v in head(d)['rect']]
    return np.array(tifffile.memmap(file, mode='r')[y:y+h, x:x+w])
def plane(d, h, k):
    _, _, w, H = h['rect']; n = w*H; out = []
    with open(pathlib.Path(d)/'planes.bin', 'rb') as f:
        for at, odd, _ in h['frames'][k]['blocks']:
            f.seek(at)
            if odd > n: p = np.frombuffer(f.read(4*n), '<f4').copy()
            else:
                p = np.frombuffer(f.read(2*n), '<u2').astype(np.float32); i = np.frombuffer(f.read(4*odd), '<u4'); p[i] = np.frombuffer(f.read(4*odd), '<f4')
            out.append(p.reshape(H, w))
    return np.array(out)
def dn(a, b, e=0):
    c = np.s_[e:a.shape[0]-e, e:a.shape[1]-e]; d = np.abs(a[c].astype(np.float64)-b[c])*65535
    return [round(float(v), 4) for v in (np.median(d), np.percentile(d, 99), d.max())]
def corner(d):
    """(x, y) of the upright array's first pixel in the upright picture of 6336 x 9504."""
    x, y, w, h = [2*v for v in head(d)['rect']]; return y, 9504-x-w
