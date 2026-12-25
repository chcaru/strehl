"""Runs the loose tools on a second subject that is no beetle, and writes what each did on its card.

    python -B stock.py JOBS.json OUT                  the pictures, one pair a tool: before, after, under one light
    python -B stock.py JOBS.json OUT --write          the same, and a row on each card

JOBS.json holds what has no business in the repository: [{"tool", "master", "x", "y", "size", "subject", "which", "numbers",
"helped", "harmed"}], x and y being the first pixel of the place, upright; for `haze` "window", "program", "store" and "turn"
in place of a master. `did` on a row is reckoned from the pixels by the run. `helped` and `harmed` are what an agent saw in the
pair at full size, and are typed. A window is folded on the graphics card, so such a job takes the PC's lock first.
"""
import json
import pathlib
import sys

import cv2
import numpy as np
import tifffile

REPO = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / 'scripts'))
from bench import shelf as S                                                                     # noqa: E402

LUMA = np.float32([.2126, .7152, .0722])


def lifted(light, power=.6):
    """`split` for what it says of itself: dark parts lifted by a share of their distance to the level of the lit ones."""
    t = S.use('split', quiet=True)
    level, shapes, grain = t(light)
    top = float(np.percentile(level, 95))
    return t.join(np.minimum(level, top) ** power * top ** (1 - power) * np.maximum(level / top, 1), shapes, grain)


def lacquer(light, whole, white=.35, power=1.5):
    """Steps 1, 3, 4, 5 and 9 of the advice `look-b-deep`, by the tools that it names."""
    t = S.use('split', quiet=True)
    dark = S.use('soft-floor', quiet=True)(S.Place(light, whole=whole))
    level, shapes, grain = t(dark)
    level = white * (np.asarray(level) / white) ** np.where(level < white, power, .6)
    return S.use('pure', quiet=True)(t.join(level, np.asarray(shapes) ** 1.25, grain), white=white)


def upright(file):
    if file.endswith('.npy'):
        return np.load(file, mmap_mode='r')
    return np.rot90(tifffile.memmap(file, mode='r'))


def run(job):
    """(before, after) of one job."""
    name = job['tool']
    if 'window' in job:
        import bench
        w = bench.Window(job['window'], program=job['program'], store=job['store'], turn=job['turn'])
        t = S.use(name, quiet=True)
        return bench.fold(w).light, bench.fold(w, w.recipe | dict(t)).light
    master, x, y, n = upright(job['master']), job['x'], job['y'], job['size']
    m = 416
    r0, r1, c0, c1 = max(0, y - m), min(master.shape[0], y + n + m), max(0, x - m), min(master.shape[1], x + n + m)
    light, whole = np.array(master[r0:r1, c0:c1], np.float32), np.array(master[::8, ::8], np.float32)
    k = job.get('numbers', {})
    if name == 'split':
        out = lifted(light, **k)
    elif name == 'look-b-deep':
        out = lacquer(light, whole, **k)
    else:
        out = S.use(name, quiet=True)(S.Place(light, whole=whole), **k)
    at = np.s_[y - r0:y - r0 + n, x - c0:x - c0 + n]
    return light[at], np.asarray(out[at])


def pair(before, after, file, stops=0.):
    top = max(float(np.percentile(before, 99.5)), 1e-9) / 2 ** stops
    show = []
    for a in (before, after):
        i, j = ((n - 400) // 2 if n > 400 else 0 for n in a.shape[:2])
        v = np.clip(np.nan_to_num(a[i:i + 400, j:j + 400]) / top, 0, 1)
        show += [np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055), np.full((len(v), 6, 3), .4)]
    cv2.imwrite(str(file), (np.hstack(show[:-1]) * 255 + .5).astype(np.uint8)[..., ::-1])


if __name__ == '__main__':
    jobs, out = json.loads(pathlib.Path(sys.argv[1]).read_text('utf-8')), pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for job in jobs:
        before, after = run(job)
        words = S.did(np.asarray(before), after)
        file = out / f"{job['tool']}-{job['subject'].replace(' ', '-')}.png"
        pair(before, after, file, job.get('stops', 0.))
        print(f"{job['tool']}, {job['subject']}: {words}")
        if '--write' in sys.argv:
            row = dict(subject=job['subject'], mark=job['mark'], result='tried', helped=job.get('helped'),
                       harmed=job.get('harmed'), what=', '.join(f'{k} {v}' for k, v in job.get('numbers', {}).items()), did=words,
                       text=S.use(job['tool'], quiet=True).hash)
            S.add_row(REPO / 'shelf' / job['tool'] / 'card.toml', {k: v for k, v in row.items() if v})
    if '--write' in sys.argv:
        S.write()
        print('\n'.join(S.check()) or 'the shelf is sound')
