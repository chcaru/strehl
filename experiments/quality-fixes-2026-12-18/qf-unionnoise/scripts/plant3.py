"""qf-unionnoise: three passes and their union against a planted truth, on the harness that refused A8 (plant2.py, 2026-12-10).

    python -B plant3.py run <dir> <harness test exe> <noise> <spacing> <depth flat|rough> <slip px> [...four values again]
    python -B plant3.py table <dir>

The scene, the through-focus law, the per-plane faults and the score are plant2.py's, imported. New here: the planes. `spacing` is one
pass's step in plant planes (the butterfly's step is 1); the union has three times the planes at a third of it, dealt out in turn to
three passes. `slip`: passes 2 and 3 drawn that far off, in x and in y (left over by the alignment). `noise` multiplies the noise
amplitude of the butterfly's fine band (1 = its own, 3.16 = plant2's dim row).

Folded by the engine's own BandMerge (test plant_fold; its exponents set by PLANT_EXPONENT and PLANT_SHARPEN, a change to the test only):

    pass          one pass
    union         all planes
    group         every three neighbouring planes averaged first, one third of the variance given to the fold
    average       the mean of the three passes' folded pictures
    ... p2, p1    the exponent 2 or 1 in every band; fine1: 4 in the coarsest band falling to 1 in the finest
    oracle        the best linear sum of all planes with the true transfer (flat depth, no slip); a bound, not a method

Errors are over the one pass's, squared error against the scene after the best gain per tile and ring, B1 / B2 / B3 = 0.06-0.15 / 0.15-0.30 /
0.30-0.50 cycles a pixel. B3 also split: what differs between two noise draws would need a second fold; the detail delivered is given
instead: the gain of the picture on the scene per band (1 = all of it)."""
import json
import os
import pathlib
import subprocess
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'frontier-impl-2026-12-10' / 'matched-fusion'))
import plant2 as P

N = P.N


def gain(est, truth):
    a, t = np.fft.fft2(est - est.mean()), np.fft.fft2(truth - truth.mean())
    out = []
    for lo, hi in P.BANDS:
        k = (P.FR >= lo) & (P.FR < hi)
        out.append(float((a * np.conj(t)).real[k].sum() / (np.abs(t) ** 2)[k].sum()))
    return out


def write(d, planes, var, truth):
    d.mkdir(parents=True, exist_ok=True)
    truth.astype(np.float32).tofile(d / 'truth.f32')
    for r, s in enumerate(planes):
        np.stack(s).astype(np.float32).tofile(d / ('planes-s%d.f32' % r))
    (d / 'meta.json').write_text(json.dumps({'name': d.name, 'var_luma': float(var), 'end': 0}))


def one(root, exe, noise, spacing, dep, slip):
    tag = 'n%g-s%g-%s-slip%g' % (noise, spacing, dep, slip)
    seed = int(os.environ.get('PLANT3_SEED', 0))
    tag += '-seed%d' % seed if seed else ''
    root = root / tag
    _, g, fc, _ = P.calib()
    Fs = P.scene_field(g, fc, 7 + seed)
    sigma = P.noise_sigma(Fs) * noise
    rng = np.random.default_rng(31 + seed)
    depth = P.D_FLAT if dep == 'flat' else P.rough_depth(11 + seed)
    ks = [i * spacing / 3 for i in range(int(round(40 / spacing)) * 3 + 3)]
    planes = P.make_planes(Fs, sigma, depth, ks, rng)
    if slip:
        planes = [p if i % 3 == 0 else P.shift(p, slip if i % 3 == 2 else 0, slip if i % 3 == 1 else 0) for i, p in enumerate(planes)]
    truth = P.MEAN + np.fft.ifft2(Fs).real
    v = sigma ** 2 / 2
    write(root / 'pass', [planes[r::3] for r in range(3)], v, truth)
    write(root / 'union', [planes], v, truth)
    write(root / 'group', [[(planes[i] + planes[i + 1] + planes[i + 2]) / 3 for i in range(0, len(planes) - 2, 3)]], v / 3, truth)
    # The placebos: the fold told a third of the noise without any averaging, and the averages folded with the whole noise.
    write(root / 'union-told-third', [planes], v / 3, truth)
    write(root / 'group-told-whole', [[(planes[i] + planes[i + 1] + planes[i + 2]) / 3 for i in range(0, len(planes) - 2, 3)]], v, truth)
    for suffix, ex, sh in (('', None, None), ('p2', 2, 1), ('p1', 1, 1), ('fine1', 4, .7937)):
        env = dict(os.environ, PLANT2_DIR=str(root), PLANT2_VARIANTS='pass,union,group' + (',union-told-third,group-told-whole' if not suffix else '') if suffix in ('', 'p1') else 'union', PLANT2_ARMS='a0', PLANT_SUFFIX=suffix)
        if ex:
            env.update(PLANT_EXPONENT=str(ex), PLANT_SHARPEN=str(sh))
        r = subprocess.run([exe, 'plant_fold', '--ignored', '--nocapture', '--test-threads=1'], env=env, capture_output=True, text=True)
        if r.returncode or 'folded' not in r.stdout:
            raise SystemExit(r.stdout[-2000:] + r.stderr[-2000:])
    read = lambda f: np.fromfile(f, dtype='<f4').reshape(N, N).astype(np.float64)
    est = {'pass': read(root / 'pass' / 'out-s0-a0.f32')}
    est['pass p1'] = read(root / 'pass' / 'out-s0-a0p1.f32')
    est['average'] = sum(read(root / 'pass' / ('out-s%d-a0.f32' % r)) for r in range(3)) / 3
    for a in ('union', 'group', 'union-told-third', 'group-told-whole'):
        for s in ('', 'p2', 'p1', 'fine1'):
            f = root / a / ('out-s0-a0%s.f32' % s)
            if f.exists():
                est[(a + ' ' + s).strip()] = read(f)
    est['pass blurred 0.5 px (must fail)'] = P.gblur(est['pass'], .5)
    if dep == 'flat' and not slip:
        num, den, s = np.zeros((N, N), complex), np.zeros((N, N)), P.width(P.FR)
        for k, y in zip(ks, planes):
            H = np.exp(-(k - P.D_FLAT) ** 2 / (2 * s * s))
            num += H * np.fft.fft2(y)
            den += H * H
        num[0, 0] = den[0, 0] = 1.
        est['oracle'] = np.fft.ifft2(num / den).real
    e0, sig = P.tring(est['pass'], truth)
    res = {'planes in a pass': len(planes[0::3]), 'pass, error over signal': (e0 / sig).tolist(), 'arms': {}}
    for a, x in est.items():
        e, _ = P.tring(x, truth)
        res['arms'][a] = {'error over the pass': (e / e0).round(3).tolist(), 'detail delivered': np.round(gain(x, truth), 3).tolist()}
    (root / 'score.json').write_text(json.dumps(res, indent=1))
    for f in root.glob('*/planes-*.f32'):
        f.unlink()
    show(tag, res)


def show(tag, r):
    print('\n%s: %d planes a pass; the pass\'s error over the scene, B1 / B2 / B3: %s' % (tag, r['planes in a pass'], ' / '.join('%.2e' % x for x in r['pass, error over signal'])))
    for a, v in r['arms'].items():
        print('  %-32s error %s   detail %s' % (a, ' / '.join('%.2f' % x for x in v['error over the pass']), ' / '.join('%.2f' % x for x in v['detail delivered'])), flush=True)


if __name__ == '__main__':
    root = pathlib.Path(sys.argv[2])
    if sys.argv[1] == 'table':
        for f in sorted(root.glob('*/score.json')):
            show(f.parent.name, json.loads(f.read_text()))
    else:
        a = sys.argv[4:]
        for i in range(0, len(a), 4):
            one(root, sys.argv[3], float(a[i]), float(a[i + 1]), a[i + 2], float(a[i + 3]))
