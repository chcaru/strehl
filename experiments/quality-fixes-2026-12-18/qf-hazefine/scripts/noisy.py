"""Noise by the lane's own way (small.py), with the engine: every kept plane gets its own noise once more (its kept variance, seed 7000 + plane), the engine folds both, the difference is noise.
    python -B noisy.py make <window>      a copy with the noise added, planes stored whole (7 to 9 GB on G:)
    python -B noisy.py fold <window>      a `run` line of lane.py: the copy under the rule of today and from size 1, on the card
    python -B noisy.py read <window>      in judge.py's ten calm cells and in ten busy ones: rms of the difference over the light, new over old
A copy is this lane's own and is deleted afterwards."""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import cv2
import numpy as np
import own
sys.path.insert(0, '../../../../scripts')
import bench      # noqa: E402
G = pathlib.Path('G:/strehl-work/qf-hazefine')
K = 'G:/strehl-work/tb3-window/store2/'
do, w = sys.argv[1:]
d = G / 'noisy' / w
if do == 'make':
    d.mkdir(parents=True, exist_ok=True)
    W, at = bench.Window(K + w), 0
    n = W.about['rect'][2] * W.about['rect'][3]
    with open(d / 'planes.bin', 'wb') as f:
        for k, fr in enumerate(W.frames):
            v = W._read(k)
            v[:12] += np.random.default_rng(7000 + k).standard_normal(v[:12].shape, np.float32) * np.sqrt(np.maximum(v[12], 0))
            fr['blocks'] = []
            for p in v:
                b = p.astype('<f4').tobytes()
                fr['blocks'].append([at, n + 1, hashlib.sha256(b).hexdigest()])
                f.write(b)
                at += len(b)
    (d / 'whole.f32').write_bytes((pathlib.Path(K + w) / 'whole.f32').read_bytes())
    (d / 'window.json').write_text(json.dumps(W.about))
    print(w, 'planes', len(W.frames), 'bytes', at)
if do == 'fold':
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')} | {'LOCALAPPDATA': str(G / 'settings'), 'STREHL_CACHE_DIR': str(G / 'cache')}
    build = json.load(open(d / 'window.json'))['build']
    for arm, first in (('off', None), ('old', '2'), ('new', '1')):
        sets = ['--set', 'STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast', '--set', 'STREHL_PYRAMID_COARSE_EVIDENCE_FINEST=' + first] if first else []
        x = subprocess.run(['C:/strehl-scratch/impl/qf-hazefine/bin/strehl.exe', 'window', str(d), '--on', 'card', '--out', str(G / 'folds' / ('noisy-%s-%s' % (w, arm))), '--filled-by', build, *sets],
                           env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
        print(w, arm, 'exit', x.returncode, (x.stdout + x.stderr)[-500:], flush=True)
if do == 'read':
    a = json.load(open(K + w + '/window.json'))['rect']
    L = lambda t, arm: own.pic(np.fromfile(G / 'folds' / ('%s-%s-%s' % (t, w, arm)) / 'light-card.f32', '<f4').reshape(12, a[3], a[2]))      # noqa: E731
    z = np.load(G / 'out' / ('judge-%s.npz' % w))
    p = {n: L('mine', n) for n in ('off', 'old', 'new')}
    d = {n: L('noisy', n) - p[n] for n in p}
    light = np.maximum(cv2.GaussianBlur(p['off'], (0, 0), 6), 8)
    H, X = light.shape
    ok = z['ok'][:H // 96 * 2, :X // 96 * 2].reshape(H // 96, 2, X // 96, 2).all((1, 3))
    con = np.abs(cv2.GaussianBlur(p['off'], (0, 0), .8) - cv2.GaussianBlur(p['off'], (0, 0), 3)) / light
    busy = sorted(((con[i * 96:i * 96 + 96, j * 96:j * 96 + 96].mean(), i, j) for i, j in np.argwhere(ok)), reverse=True)[:10]
    for kind, cells in (('calm', [tuple(c) for c in z['calm']]), ('busy', [c[1:] for c in busy]), ('every judged', [tuple(c) for c in np.argwhere(ok)])):
        q = np.array([[np.sqrt(np.mean((d[n] / light)[i * 96:i * 96 + 96, j * 96:j * 96 + 96] ** 2)) for n in p] for i, j in cells])
        r = q[:, 2] / q[:, 1]
        print('%s, %s, %d cells | noise, %% of light, median: today %.2f, rule %.2f, new %.2f | new over rule: median %.2f, 90 %% %.2f, most %.2f | rule over today: median %.2f, most %.2f' % (
            w, kind, len(cells), *(100 * np.median(q, 0)), np.median(r), np.percentile(r, 90), r.max(), np.median(q[:, 1] / q[:, 0]), (q[:, 1] / q[:, 0]).max()))
