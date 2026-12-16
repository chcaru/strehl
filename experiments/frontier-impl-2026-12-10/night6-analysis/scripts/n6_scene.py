"""Night 6 analysis: is tonight's scene the one of nights 4 and 5 (same beetle, framing and focus)?

  python n6_scene.py <out dir>

- Focus positions and exposure of tonight's arm A against night 5's A1 (the same plan by the record).
- Image offset (band-pass cross-correlation of the stored first-green crops, n6_drift's registration): tonight's P5
  against night 4's C7 (focus 62 739 both); tonight's arm A against night 5's A1, plane by plane (member 1).
- Qa across nights: arm A against A1 plane by plane (A1's four members as the reference), and the same within one
  night as the control (A1's member 1 against the other three... not possible: a reference needs other frames at the
  plane, so A1's members against A1 leave-one-member-out).
- Overview images (1/8, orientation only, one transform each) of P5 frame 1, C7 frame 1, A6 and A1 at plane 16.
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from skimage.registration import phase_cross_correlation

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import n6_common as C  # noqa: E402

out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
W = np.outer(np.hanning(1024), np.hanning(1024))
lines = []


def say(*a):
    s = ' '.join(str(x) for x in a)
    print(s, flush=True)
    lines.append(s)


def crop(r):
    d = np.load(C.MDIR / 'crop' / r['stack'] / (r['frame'] + '.npz'))
    g = d['g'].astype(np.float64) - float(d['black'])
    g = g / max(g.mean(), 1.0)
    return (gaussian_filter(g, 1.5) - gaussian_filter(g, 8.0)) * W


def reg(a, b):
    s, err, _ = phase_cross_correlation(crop(a), crop(b), upsample_factor=20, normalization=None)
    return -s, err


A6, A1, P5, C7, N1 = (C.rows(t) for t in ('A6', 'A1', 'P5', 'C7', 'n1'))
f6 = sorted({r['focus'] for r in A6})
f1 = sorted({r['focus'] for r in A1})
say('arm A focus positions equal to A1:', f6 == f1, '| shutter', {r['shutter'] for r in A6}, {r['shutter'] for r in A1})
s, e = reg(C7[0], P5[0])
say('P5 frame 1 against C7 frame 1 (focus 62 739): offset y %+.2f x %+.2f lattice px (error %.3f)' % (s[0], s[1], e))
s, e = reg(P5[0], P5[4])
say('control: P5 group 2 against P5 group 1, member 1: y %+.2f x %+.2f (error %.3f)' % (s[0], s[1], e))
n1p = [r for r in N1 if r['focus'] == 62743]
if n1p:
    s, e = reg(n1p[0], P5[0])
    say('P5 frame 1 against night 3 n1 at 62 743: y %+.2f x %+.2f (error %.3f)' % (s[0], s[1], e))
    s, e = reg(n1p[0], C7[0])
    say('C7 frame 1 against night 3 n1 at 62 743: y %+.2f x %+.2f (error %.3f)' % (s[0], s[1], e))
by6, by1 = {}, {}
for r in A6:
    by6.setdefault(r['focus'], []).append(r)
for r in A1:
    by1.setdefault(r['focus'], []).append(r)
offs, qx, qself = [], [], []
for f in f6:
    a = sorted(by1[f], key=lambda r: r['member'])
    b = sorted(by6[f], key=lambda r: r['member'])
    s, _ = reg(a[0], b[0])
    offs.append(s)
    ref = C.ref_of([C.spec(r) for r in a])
    qx += [C.qa(C.spec(r), ref)[0] for r in b]
    for i, r in enumerate(a):
        ref_o = C.ref_of([C.spec(x) for j, x in enumerate(a) if j != i])
        qself.append(C.qa(C.spec(r), ref_o)[0])
offs = np.array(offs)
say('arm A against A1, plane by plane, member 1 offset: y median %+.2f (range %+.2f to %+.2f), x median %+.2f '
    '(range %+.2f to %+.2f) lattice px' % (np.median(offs[:, 0]), offs[:, 0].min(), offs[:, 0].max(),
                                          np.median(offs[:, 1]), offs[:, 1].min(), offs[:, 1].max()))
say('Qa, arm A against A1 at the same plane (A1 all four members):', C.summ(qx))
say('Qa, A1 against itself leaving one member out (the within-night control):', C.summ(qself))
# per plane: does the cross-night Qa depend on the plane (a focus offset would tilt it)?
pp = np.array(qx).reshape(len(f6), 4).mean(1)
say('cross-night Qa per plane (mean of 4), planes 1..32:', ' '.join('%.3f' % v for v in pp))


def overview(r, name):
    import subprocess
    import tempfile
    import rawpy
    codec = 'C:/strehl-scratch/impl/integration/c10/strehl-raw-archive.exe'
    folder = {'P5': 'night6', 'C7': 'night4', 'A6': 'night6', 'A1': 'night5'}[name.split('-')[0]]
    path = pathlib.Path('C:/strehl-scratch/impl/rig/caps') / folder / r['stack'] / r['frame']
    with tempfile.TemporaryDirectory(dir='C:/strehl-scratch/impl/night6-analysis/tmp') as td:
        p = subprocess.run([codec, 'restore', str(path), '--output-dir', td], capture_output=True, text=True)
        assert p.returncode == 0, p.stderr
        arw = next(pathlib.Path(td).glob('*.ARW'))
        with rawpy.imread(str(arw)) as raw:
            im = raw.raw_image_visible.copy()
            black = float(np.mean(raw.black_level_per_channel))
        arw.unlink()
    g = im[0::2, 1::2].astype(np.float64) - black
    h, w = g.shape
    sm = g[:h // 8 * 8, :w // 8 * 8].reshape(h // 8, 8, w // 8, 8).mean((1, 3))
    v = np.clip(sm / np.percentile(sm, 99.9), 0, 1) ** (1 / 2.2)
    Image.fromarray((v * 255).astype(np.uint8)).save(out / ('overview-%s.png' % name))


overview(P5[0], 'P5-frame1')
overview(C7[0], 'C7-frame1')
pl = f6[15]
overview(sorted(by6[pl], key=lambda r: r['member'])[0], 'A6-plane16')
overview(sorted(by1[pl], key=lambda r: r['member'])[0], 'A1-plane16')
(out / 'scene.txt').write_text('\n'.join(lines) + '\n', encoding='utf-8')
