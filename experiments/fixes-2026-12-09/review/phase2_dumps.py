"""Review lane, phase 2 driver: per owner master, two finish-fix `dump`s (before: the saved recipe with
its backdrop removed, no seed; after: the same with `seed` under STREHL_GROUND_REGION=robust), each
under render.lock; then ground_probe.py, hdr_check.py (before dump) and the smooth-area noise
census for the dither (before dump); dumps deleted after.

  python phase2_dumps.py <finish-fix.exe> [--subject] <label>=<master dir> ...

--subject: only subject_keyed.py on the pair (second pass, added after the first showed the key
acting inside the life-size weevil's outline); overviews in C:/strehl-scratch/sw/shared/review.
"""
import json
import os
import pathlib
import subprocess
import sys
import time

import numpy as np
from scipy import ndimage as ndi

HERE = pathlib.Path(__file__).parent
LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
LOCK, QUIET = LOCKS / 'render.lock', LOCKS / 'host-quiet.lock'
S = pathlib.Path('C:/strehl-scratch/sw/review/p2')
RES = HERE / 'results'


def locked(cmd, env, tag):
    while True:
        while QUIET.exists() or LOCK.exists():
            time.sleep(30)
        try:
            fd = os.open(str(LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            continue
        os.write(fd, f'review {tag} {time.strftime("%Y-%m-%d %H:%M:%S")}\n'.encode())
        os.close(fd)
        break
    try:
        r = subprocess.run(cmd, env=env, capture_output=True, text=True)
    finally:
        LOCK.unlink(missing_ok=True)
    print(tag, 'rc', r.returncode, r.stdout[-400:], r.stderr[-400:], flush=True)
    assert r.returncode == 0, tag
    time.sleep(20)


def noise_census(d):
    """Smooth-area noise of the before view in 8-bit codes (dither regime)."""
    m = json.loads((d / 'meta.json').read_text())
    W, H = m['width'], m['height']
    f = np.memmap(d / 'disp.f32', dtype=np.float32, mode='r').reshape(H, W, 3)
    out = []
    for y0 in range(0, H - 512, 1024):
        for x0 in range(0, W - 512, 1024):
            t = np.asarray(f[y0:y0 + 512, x0:x0 + 512], np.float32) * 255
            y = 0.2126 * t[..., 0] + 0.7152 * t[..., 1] + 0.0722 * t[..., 2]
            g4 = ndi.gaussian_filter(y, 4)
            grad = np.hypot(*np.gradient(g4))
            smooth = (grad < 0.25) & (g4 > 8) & (g4 < 247)  # under a quarter code per px
            if smooth.mean() > 0.5:
                out.append(float(np.std((y - g4)[smooth])))
    return {'smooth_windows': len(out), 'noise_rms_codes_p10_p50_p90':
            [float(np.percentile(out, q)) for q in (10, 50, 90)] if out else None}


exe = sys.argv[1]
S.mkdir(parents=True, exist_ok=True)
base = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
only_subject = '--subject' in sys.argv
for arg in [a for a in sys.argv[2:] if a != '--subject']:
    label, mdir = arg.split('=', 1)
    mdir = pathlib.Path(mdir)
    r = json.loads((mdir / 'result.strehl-edits.json').read_text())
    r.pop('backdrop', None)
    r.pop('ground_key_seeded', None)
    rp = S / f'{label}-recipe.json'
    rp.write_text(json.dumps(r))
    bd, ad = S / f'{label}-before', S / f'{label}-after'
    locked([exe, 'dump', str(mdir / 'master.tiff'), str(rp), str(bd)], base, f'{label}-before')
    env = dict(base, STREHL_GROUND_REGION='robust')
    locked([exe, 'dump', str(mdir / 'master.tiff'), str(rp), str(ad), 'seed'], env, f'{label}-after')
    for f in ['disp.f32', 'dev.f32']:
        (ad / f).unlink(missing_ok=True)
    if only_subject:
        subprocess.run([sys.executable, str(HERE / 'subject_keyed.py'), str(bd), str(ad),
                        str(RES / 'subject-keyed.json'), label,
                        f'C:/strehl-scratch/sw/shared/review/{label}-subject-keyed-overview.png'], check=True)
        for d in (bd, ad):
            for f in d.iterdir():
                f.unlink()
            d.rmdir()
        continue
    subprocess.run([sys.executable, str(HERE / 'ground_probe.py'), str(mdir / 'master.tiff'), str(bd), str(ad),
                    str(RES / 'ground-probe.json'), label, 'C:/strehl-scratch/sw/shared/review'], check=True)
    subprocess.run([sys.executable, str(HERE / 'hdr_check.py'), str(bd), str(RES / 'hdr-check.json'), label], check=True)
    nc = noise_census(bd)
    print(label, 'noise', nc, flush=True)
    p = RES / 'smooth-noise.json'
    allr = json.loads(p.read_text()) if p.exists() else {}
    allr[label] = nc
    p.write_text(json.dumps(allr, indent=1))
    for d in (bd, ad):
        for f in d.iterdir():
            f.unlink()
        d.rmdir()
