"""The done-line on a scene that the author did not draw: its truth is known at each pixel, and the ground is not flat.

    python other_scene.py SCRIPTS STORE        BENCH_PROGRAM set

30 planes of 1200 x 900 px. The ground rises from 300 to 6000 steps from left to right (in the other scene it is one level), so the noise runs from 10 to 49 steps. A slope in depth:
the plane that is sharp runs from 3 at the top to 26 at the bottom, so every row of the texture has its own sharp plane and no tile has edges. Above it, three bands of 150 px without
any texture. The texture is of three strengths, side by side: .2, .06 and .02 of the light. The last one lies under one plane's noise.

What is asked of every place, not of chosen ones: the error against the truth of the merge, of the plain average, and of the sharp plane by itself. A merge that is right is near the
better of the two everywhere. A clause that blurs, one that shifts by a pixel, and one that shows one plane too far off, each make it worse; each is run beside it."""
import pathlib
import shutil
import sys

import cv2
import numpy as np

scripts, store = sys.argv[1:3]
sys.path.insert(0, scripts)
import bench as b                                                       # noqa: E402

W, H, N, WHITE, GAIN, READ = 1200, 900, 30, 14848, .404, 1.334
pathlib.Path(store).mkdir(exist_ok=True)
soft = lambda a, s: cv2.GaussianBlur(np.ascontiguousarray(a, np.float32), (0, 0), float(s)) if s > .05 else np.asarray(a, np.float32)
fine = lambda a: a - soft(a, 3)
lot = np.random.default_rng(77)
texture = soft(lot.standard_normal((H, W)), .9)
texture /= texture.std()
x, y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
ground = 300 * (20 ** (x / (W - 1)))
strength = np.select([(x % 400) < 133, (x % 400) < 266], [.2, .06], .02).astype(np.float32)
TOP = 200
strength[y < TOP] = 0
best = 3 + 23 * np.clip((y - TOP) / (H - TOP), 0, 1)                      # the plane that is sharp there
COLOUR = np.float32([.7, 1, .5])
stack_ = np.stack([soft(texture, s) for s in np.arange(0, 12.01, .5)])   # blurred by 0, .5 .. 12 px


def clean(k):
    """The texture blurred by .8 px for each plane away from the sharp one."""
    if k is None:
        t = texture
    else:
        at = np.clip(.8 * abs(k - best) / .5, 0, 23.999)
        i = at.astype(int)
        f = at - i
        rows = np.arange(H)[:, None], np.arange(W)[None]
        t = stack_[i, rows[0], rows[1]] * (1 - f) + stack_[i + 1, rows[0], rows[1]] * f
    return (ground * (1 + strength * t))[..., None] * COLOUR


def noisy(k):
    light = clean(k)
    return np.float32(light + np.random.default_rng([77, k]).standard_normal(light.shape) * np.sqrt(GAIN * np.maximum(light, 0) + READ ** 2))


planes = [noisy(k) for k in range(N)]
truth, mean = clean(None), np.mean(planes, 0)
near = np.clip(np.rint(best), 0, N - 1).astype(int)
one = np.stack(planes)[near, np.arange(H)[:, None], np.arange(W)[None]]                      # the sharp plane at each row, with its noise
w = b.stack_from(planes, white=WHITE, noise=(GAIN, READ), store=store, what='a slope in depth that a program drew')
light = b.fold(w).light
same = np.array_equal(light, w.whole)
cpu = b.fold(w, on='processor').light
print(f'the fold is the kept merge: {same}; the processor gives the same values: {np.array_equal(light, cpu)}, the most between them {abs(light - cpu).max():.4f} steps')
wrong = {'blurred by .6 px': soft(light, .6), 'moved by one pixel': np.roll(light, 1, 1), 'from planes in the wrong order by three': np.stack(planes)[np.clip(near + 3, 0, N - 1), np.arange(H)[:, None], np.arange(W)[None]]}
shown = {'the merge': light, 'the average': mean, 'the sharp plane': one, **wrong}
part = {'no texture': (y > 20) & (y < TOP - 30)} | {f'texture {s}': (strength == np.float32(s)) & (y > TOP + 20) & (y < H - 20) & (abs((x % 400) - {.2: 66, .06: 200, .02: 333}[s]) < 50) for s in (.2, .06, .02)}
sigma = np.sqrt(GAIN * np.maximum(truth, 0) + READ ** 2)
print('\nThe error against the truth in units of one plane\'s noise at that pixel, root of the mean square, green. The average of 30 planes has .183 on even ground.')
for third, (lo, hi) in {'dark, 300 to 800': (0, 400), 'middle, 800 to 2200': (400, 800), 'light, 2200 to 6000': (800, 1200)}.items():
    print(f'  {third} steps')
    for name, on in part.items():
        cut = on & (x >= lo) & (x < hi)
        print(f'    {name:13s}' + '  '.join(f'{n} {np.sqrt((((v - truth) / sigma)[..., 1][cut] ** 2).mean()):.3f}' for n, v in shown.items()))
print('\nThe share of the fine detail that is held, by light and by strength of the texture: merge, average, sharp plane; green')
for name, on in list(part.items())[1:]:
    row = []
    for lo in (0, 400, 800):
        cut = on & (x >= lo) & (x < lo + 400)
        t = fine(truth[..., 1])[cut]
        row.append(' '.join(f'{(fine(v[..., 1])[cut] * t).sum() / (t * t).sum():.3f}' for v in (light, mean, one)))
    print(f'    {name}: ' + ' | '.join(row))
print('\nThe level: the mean of merge less truth in the part without texture, parts in 100,000 of the light, dark, middle, light; red, green, blue')
for lo in (0, 400, 800):
    cut = part['no texture'] & (x >= lo) & (x < lo + 400)
    print('   ', [[round(float(((v - truth) / truth)[..., c][cut].mean() * 1e5), 1) for c in range(3)] for v in (light, mean)])
shutil.rmtree(w.folder)
