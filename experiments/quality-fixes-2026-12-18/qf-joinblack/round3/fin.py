"""Shared by round 3: the kept windows, the arms, and one run of `strehl window --finish`. Arrays lie in the sensor's own direction, as the master does.
Upright x, y of a pixel at row, col of a place: see `upright` and `where`."""
import json
import os
import pathlib
import subprocess
import sys

import numpy as np
import tifffile

HERE = pathlib.Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[4] / 'scripts'), str(HERE.parents[2] / 'reviews/qf-joinblack')]
from bench import render                                                         # noqa: E402

G, B = pathlib.Path('G:/strehl-work/qf-joinblack'), pathlib.Path('G:/strehl-work/tb3-window')
OUT = G / 'fin'
PROGRAM = os.environ.get('ROUND3_PROGRAM', str(G / 'bin/strehl-m10.exe'))
OFF = {'STREHL_GLINT_LAYER': 'off'}
PITS = {'STREHL_PYRAMID_PITS': 'two-reads', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
RING = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_GLINT_LAYER_RADIUS': '8'}
ONE = {'STREHL_PYRAMID_ONE_EXPOSURE': 'on'}
KEPT = {'scarab': B / 'store3/scarab', 'dragonfly': B / 'store3/dragonfly'}
MINE = {'scarab': G / 'judge/store/scarab-colour', 'dragonfly': G / 'judge/store/dragonfly-colour'}      # their planes joined with STREHL_HIGHLIGHT_EDGE=colour
# 'best with round 2' is not one fold: the engine refuses the two switches together. together.py lays it from two folds.
ARMS = {'scarab': {'today': (KEPT, {}), 'today, layer off': (KEPT, OFF), 'round 2': (MINE, ONE), 'round 2, layer off': (MINE, ONE | OFF),
                   'rule alone': (KEPT, ONE), 'rule alone, layer off': (KEPT, ONE | OFF),
                   'best': (KEPT, PITS | RING), 'best, new join': (MINE, PITS | RING), 'best with round 2': (MINE, None), 'best, round 2 first': (MINE, None)},
        'dragonfly': {'today': (KEPT, {}), 'today, layer off': (KEPT, OFF), 'round 2': (MINE, ONE), 'round 2, layer off': (MINE, ONE | OFF), 'rule alone': (KEPT, ONE), 'rule alone, layer off': (KEPT, ONE | OFF)}}
SUBJECT = {'scarab': 81.5, 'dragonfly': 114.7}                                    # the subject's level, from today's render's log
TEN = [(3960, 4561), (4137, 4517), (3889, 5698), (4143, 4786), (4240, 4515), (4266, 4286), (4263, 5029), (4100, 4904), (4595, 4212), (3835, 5157)]
LINES = {'hair': (1820, 5552), 'ridge': (3155, 4707)}
LOST = {'scarab': (4869, 4976), 'dragonfly': (3274, 3108)}                          # a small real glint that today's glint layer wipes out (the reviewer's search)
slug = lambda a: a.replace(', ', '-').replace(' ', '-')


def head(name, whose=KEPT):
    return json.loads((whose[name] / 'window.json').read_bytes())


def where(name, x, y):
    """Row, col of an upright pixel."""
    X, Y, w, _ = (2 * v for v in head(name)['rect'])
    return x - Y, 2 * head(name)['grid'][0] - 1 - y - X


def cut_edge(name, x, y):
    """Px from an upright pixel to the nearest side of the window."""
    _, _, w, h = (2 * v for v in head(name)['rect'])
    i, j = where(name, x, y)
    return min(i, j, h - 1 - i, w - 1 - j)


def upright(name, i, j):
    X, Y, w, _ = (2 * v for v in head(name)['rect'])
    return i + Y, 2 * head(name)['grid'][0] - 1 - j - X


def measured(name):
    """The whole picture's numbers: the window lane's, worked back from today's master."""
    f = B / 'fin/w1' / name
    r = json.loads((f / 'it0.record.json').read_text()) | {'restoration': json.loads((f / 'kernels.json').read_text()), 'subject': SUBJECT[name]}
    out = OUT / name / 'numbers.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(r))
    return out


def finish(name, folder, sets, on='processor', light=None, tag='run', program=None):
    """One finished window. Its caller holds the card's lock."""
    out = OUT / name / tag
    cmd = [program or PROGRAM, 'window', folder, '--on', on, '--finish', '--measured', measured(name), '--out', out, '--filled-by', head(name)['build'], '--camera', 'ILCE-7CR:100']
    for k, v in sets.items():
        cmd += ['--set', '%s=%s' % (k, v)]
    if light is not None:
        light.astype('<f4').tofile(OUT / name / (tag + '.light'))
        cmd += ['--light', OUT / name / (tag + '.light')]
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')} | {'STREHL_CACHE_DIR': str(OUT / 'cache'), 'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
    done = subprocess.run([str(c) for c in cmd], env=env, capture_output=True, text=True, errors='replace')
    assert done.returncode == 0, done.stderr[-1500:]
    told = json.loads((out / 'fold.json').read_text())
    told = told['finished'] if light is not None else told[on]['finished']
    a = tifffile.imread(out / told['file']).astype(np.float32)
    (out / told['file']).unlink()
    if light is not None:
        (OUT / name / (tag + '.light')).unlink()
    return a, told


def planes(name, whose=KEPT, only=None):
    """Each plane's light on the merge's grid: number, 12 site planes."""
    h = head(name, whose)
    n = h['rect'][2] * h['rect'][3]
    with open(whose[name] / 'planes.bin', 'rb') as f:
        for fr in h['frames']:
            if only is not None and fr['plane'] not in only:
                continue
            out = np.empty((12, n), '<f4')
            for v, (at, listed, _) in zip(out, fr['blocks'][:12]):
                f.seek(at)
                if listed > n:
                    v[:] = np.frombuffer(f.read(4 * n), '<f4')
                else:
                    b = f.read(2 * n + 8 * listed)
                    v[:] = np.frombuffer(b, '<u2', n)
                    v[np.frombuffer(b, '<u4', listed, 2 * n)] = np.frombuffer(b, '<f4', listed, 2 * n + 4 * listed)
            yield fr['plane'], out.reshape(12, h['rect'][3], h['rect'][2])


def arm(name, a):
    return np.load(OUT / name / (slug(a) + '.npy'))
