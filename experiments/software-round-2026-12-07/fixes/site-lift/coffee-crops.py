"""Item 4.4: where the green-pair lift moves the coffee-bean byte-freeze row's samples, as crops.

  python coffee-crops.py render [full]   (both arms; the row's hashes checked when not `full`)
  python coffee-crops.py crops [full]    (census of the change and native crops where it is largest)

The row's own command and environment (crates/strehl-cli/tests/byte-freezes.tsv, row
coffee-bean-20-gate2-pyramid): `strehl stack D:/personal/macro/coffee-bean --merge pyramid --limit
20 --pyramid-gate 2.0 --out <tiff>` with every STREHL_* cleared, then STREHL_ALIGN=0,
STREHL_DEFECT=off and an empty STREHL_CACHE_DIR; `off` adds STREHL_GREEN_PAIR_LIFT=off.
Expected: on F0AA963E..., off 27077917... (the row's why). That output is binned (one RGB pixel per
2x2 quad), so it cannot show a green checker; `full` adds `--demosaic` (full sensor resolution,
Malvar), the same command otherwise, where the pair's own lattice is visible.

Crops: 256 px, native (no resampling), one display transform for every panel of a crop (white at
the OFF frame's 99th percentile of all samples, sRGB curve, camera-native RGB as written), and
|on - off| times a stated gain against the same white. Origins are the crop's top-left in output px.
"""
import hashlib
import os
import pathlib
import subprocess
import sys

import numpy as np

S = pathlib.Path('C:/strehl-scratch/sw/fixes/site-lift/coffee')
SHARED = pathlib.Path('C:/strehl-scratch/sw/shared/fixes/site-lift')
CLI = 'C:/strehl-scratch/sw/fixes/target-sl/release/strehl.exe'
STACK = 'D:/personal/macro/coffee-bean'
EXPECT = {'on': 'F0AA963E29DC2C76D60BB5610CE210E75E5FA4D0D9F04954570FAC5A1260051D',
          'off': '27077917D9A50C4B3BF771683080C69D4E78862865B55FF3522E7B42CD8CF533'}
C = 256
GAIN = 64


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 24), b''):
            h.update(b)
    return h.hexdigest().upper()


def arm_dir(arm, full):
    return S / (arm + ('-full' if full else ''))


def render(full):
    for arm in ('on', 'off'):
        d = arm_dir(arm, full)
        (d / 'cache').mkdir(parents=True, exist_ok=True)
        env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
        env.update({'STREHL_ALIGN': '0', 'STREHL_DEFECT': 'off', 'STREHL_CACHE_DIR': str(d / 'cache')})
        if arm == 'off':
            env['STREHL_GREEN_PAIR_LIFT'] = 'off'
        out = d / 'out.tiff'
        cmd = [CLI, 'stack', STACK, '--merge', 'pyramid', '--limit', '20', '--pyramid-gate', '2.0', '--out', str(out)]
        if full:
            cmd.append('--demosaic')
        with open(d / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
            p = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
        h = sha(out)
        note = '' if full else (' matches the row' if h == EXPECT[arm] else ' DIFFERS from ' + EXPECT[arm])
        print(arm, 'full' if full else 'row', 'exit', p.returncode, h + note)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)


def crops(full):
    import tifffile
    from PIL import Image
    on = tifffile.imread(arm_dir('on', full) / 'out.tiff').astype(np.float64)
    off = tifffile.imread(arm_dir('off', full) / 'out.tiff').astype(np.float64)
    print('shape', on.shape)
    d = np.abs(on - off)
    moved = d > 0
    print(f'samples differing {int(moved.sum())} of {on.size} ({100 * moved.mean():.2f} %), max {d.max():.0f}, '
          f'mean over all {d.mean():.3f}; per channel', [int(moved[..., c].sum()) for c in range(3)])
    for t in (1, 4, 16, 64, 256):
        print(f'  over {t} DN: {int((d > t).sum())}')
    h, w, _ = on.shape
    by, bx = h // 64, w // 64
    blk = d[:by * 64, :bx * 64].reshape(by, 64, bx, 64, 3).max((1, 3, 4))
    share = moved[:by * 64, :bx * 64].reshape(by, 64, bx, 64, 3).mean((1, 3, 4))
    print(f'64 px blocks with any change {int((blk > 0).sum())} of {by * bx}; over 10 % of samples moved {int((share > 0.1).sum())}; '
          f'with a change over 64 DN {int((blk > 64).sum())}')
    white = float(np.percentile(off, 99))
    print(f'white (off p99) {white:.0f}')
    picks = []
    for j, i in zip(*np.unravel_index(np.argsort(-blk, axis=None), blk.shape)):
        y0 = int(min(max(j * 64 + 32 - C // 2, 0), h - C))
        x0 = int(min(max(i * 64 + 32 - C // 2, 0), w - C))
        if all(abs(y0 - y) >= C or abs(x0 - x) >= C for y, x in picks):
            picks.append((y0, x0))
        if len(picks) >= 4:
            break
    SHARED.mkdir(parents=True, exist_ok=True)
    kind = 'full' if full else 'binned'
    for k, (y0, x0) in enumerate(picks):
        sl = (slice(y0, y0 + C), slice(x0, x0 + C))
        a, b, dd = on[sl] / white, off[sl] / white, GAIN * d[sl] / white
        gap = np.ones((C, 4, 3))
        panel = np.concatenate([srgb(b), gap, srgb(a), gap, srgb(dd)], 1)
        name = f'coffee-pair-{kind}-x{x0}-y{y0}-{C}px-off-on-diffx{GAIN}.png'
        Image.fromarray((panel * 255 + 0.5).astype(np.uint8)).save(SHARED / name)
        print(f'crop {k}: origin (x {x0}, y {y0}), max |d| {d[sl].max():.0f} DN, moved {100 * moved[sl].mean():.1f} %, '
              f'off median {np.median(off[sl]):.0f} DN; {name}')


full = len(sys.argv) > 2 and sys.argv[2] == 'full'
{'render': render, 'crops': crops}[sys.argv[1]](full)
