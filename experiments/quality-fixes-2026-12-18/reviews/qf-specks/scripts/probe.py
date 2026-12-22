"""qf-review-specks: the engine's own test (strehl_core::site_hits::reject, through the example site-hits-probe) on real
planes under other settings, wrong witnesses and plants.

    python -I probe.py <capture> <run with groups json> <out npz> <first> <last> <step>

Arms, each on the same four frames of a plane:
  final      the constants as they are (must give the sites the render's log names: the probe's own check)
  blind      witness shares at 10: no shot can object, so only the background test stands (what the witness must stop)
  displaced  every other shot read 400 rows (times its number) away: the witness looks at the wrong place
  shuffled   the shots' files given in the order 2, 3, 4, 1 with the offsets left as they are
  nodim      the background test off, the witness at a tenth
  parked     the witness at a quarter, the background test off: the rule as the parked lane left it
  dim0.2 / dim0.4, wit0.2 / wit0.3    one constant moved
  all        no witness and no background test: every lone site not beside a clipped sample (the pool the real points of
             light for the controls are drawn from)
  plants     1200 strikes a plane, at places drawn by the brightness of the place, seed 100 + plane"""
import pathlib
import subprocess
import sys
import tempfile

import cv2
import numpy as np

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import cap

EXE = cap.SCR / 'bin' / 'site-hits-probe.exe'
BASE = dict(k=8, witness=.25, alone=.1, radius=2, floor=320, dim=.1)
ARMS = {
    'final': {}, 'blind': dict(witness=10, alone=10), 'displaced': {}, 'shuffled': {}, 'nodim': dict(dim=1e9),
    'parked': dict(alone=.25, dim=1e9), 'dim0.2': dict(dim=.2), 'dim0.4': dict(dim=.4), 'wit0.2': dict(alone=.2), 'wit0.3': dict(alone=.3),
    'all': dict(witness=10, alone=10, dim=1e9),
}
LEVELS = [(-50, 10), (10, 60), (60, 300), (300, 1500), (1500, 12000)]
AMPS = [100, 150, 200, 300, 630, 1500, 4000]


def plants(A, seed, n=1200):
    """-> the frames with strikes added, and rows (shot, x, y, amplitude, level of the place, sites in the track, colour).
    The level is the median of the 5 x 5 (24 others) as decoded. A quarter are tracks of 2 to 5 sites."""
    rng = np.random.default_rng(seed)
    B = [a.copy() for a in A]
    soft = cv2.medianBlur(A[0], 5)
    rows, used = [], np.zeros((cap.H // 16 + 1, cap.W // 16 + 1), bool)
    want = n // len(LEVELS)
    for lo, hi in LEVELS:
        y, x = np.nonzero((soft[40:-40:3, 40:-40:3] >= lo) & (soft[40:-40:3, 40:-40:3] < hi))
        if not len(y):
            continue
        got = 0
        for j in rng.permutation(len(y)):
            px, py = 40 + 3 * int(x[j]) + int(rng.integers(0, 3)), 40 + 3 * int(y[j]) + int(rng.integers(0, 3))
            if used[py // 16, px // 16]:
                continue
            used[py // 16, px // 16] = True
            m, amp = int(rng.integers(0, 4)), int(AMPS[rng.integers(0, len(AMPS))])
            r = A[m][py - 2:py + 3, px - 2:px + 3].ravel()
            level = float(np.median(np.delete(r, 12)))
            size = int(rng.integers(2, 6)) if rng.random() < .25 else 1
            tx, ty, q = px, py, amp
            step = [(1, 0), (0, 1), (1, 1), (-1, 1)][rng.integers(0, 4)]
            for t in range(size):
                B[m][ty, tx] = min(int(B[m][ty, tx]) + int(q), 16383 - 512)
                tx, ty, q = tx + step[0], ty + step[1], q * rng.uniform(.4, 1.0)
            rows.append((m, px, py, amp, level, size, int(cap.colour(px, py))))
            got += 1
            if got == want:
                break
    return B, np.array(rows, np.float32)


def run(frames_dir, jobs):
    text = '\n'.join('\t'.join(str(v) for v in j) for j in jobs) + '\n'
    r = subprocess.run([str(EXE)], input=text, capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.count('done') == len(jobs), r.stderr[-800:]


def line(files, off, gains, p, out):
    return [cap.W, cap.H, 100, *files, *[v for o in off for v in o], *gains, p['k'], p['witness'], p['alone'], p['radius'], p['floor'], p['dim'], out]


def read(path):
    L = open(path).read().split('\n')
    H = np.array([[float(v) for v in q.split()] for q in L if q and not q.startswith('#')]).reshape(-1, 7)
    t = [q for q in L if q.startswith('#')][0].split()[1:]
    return H, dict(zip(t[::2], map(int, t[1::2])))


if __name__ == '__main__':
    import json
    import os
    if os.environ.get('ARMS'):                               # only these arms
        ARMS = {k: ARMS[k] for k in os.environ['ARMS'].split(',')}
    folder = cap.CAPS.get(sys.argv[1], sys.argv[1])
    G = json.load(open(pathlib.Path(sys.argv[2]) / 'result.four-shot-groups.json', encoding='utf-8'))
    gains = {g['frame']: [1.0] + [m['gain'] for m in sorted(g['members'], key=lambda m: m['member'])] for g in G['groups']}
    OFFS = cap.offsets(sys.argv[2])
    base, _ = cap.tiers(folder)
    order = sorted(base)
    HITS, TAL, PL = [], [], []
    for i in range(*map(int, sys.argv[4:7])):
        o = OFFS[i][0]
        A = [cap.decode(folder, f) for f in base[order[i]]['files']]
        P, rows = plants(A, 100 + i)
        with tempfile.TemporaryDirectory(dir=cap.SCR / 'tmp') as t:
            t = pathlib.Path(t)
            for tag, F in (('a', A), ('p', P)):
                for m in range(4):
                    (F[m].astype(np.int32) + 512).astype('<u2').tofile(t / ('%s%d' % (tag, m)))
            fa, fp = [str(t / ('a%d' % m)) for m in range(4)], [str(t / ('p%d' % m)) for m in range(4)]
            jobs, names = [], []
            for name, kv in ARMS.items():
                f, off, g = fa, o, gains[i]
                if name == 'displaced':
                    off = [(o[k][0], o[k][1] + 400 * k) for k in range(4)]
                if name == 'shuffled':
                    f, g = fa[1:] + fa[:1], gains[i][1:] + gains[i][:1]
                jobs.append(line(f, off, g, {**BASE, **kv}, t / name))
                names.append(name)
            for name in [n for n in ('final', 'parked') if n in ARMS]:
                jobs.append(line(fp, o, gains[i], {**BASE, **ARMS[name]}, t / ('plants-' + name)))
                names.append('plants-' + name)
            run(t, jobs)
            for name in names:
                h, tal = read(t / name)
                TAL.append((i, name, tal))
                if name.startswith('plants'):
                    taken = {(int(q[0]), int(q[1]), int(q[2])) for q in h}
                    ok = np.array([(int(r[0]), int(r[1]), int(r[2])) in taken for r in rows])
                    PL.append((name, np.c_[np.full(len(rows), i), rows, ok]))
                else:
                    HITS.append((name, np.c_[np.full(len(h), i), h]))
        print(i, {n: q['hits'] for j, n, q in TAL if j == i}, flush=True)
    d = {'hits_' + n: np.concatenate([h for m, h in HITS if m == n]) for n in ARMS}
    d.update({'plants_' + n: np.concatenate([p for m, p in PL if m == 'plants-' + n]) for n in ('final', 'parked') if n in ARMS})
    np.savez(sys.argv[3], tallies=json.dumps([(int(i), n, q) for i, n, q in TAL]), **d)
