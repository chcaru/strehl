"""Shared by the reviewer's probes: a guard of 2.5 GB, the pictures (read only) and the kept windows (read only). x, y are px of the upright merge; the finished
arrays begin at its row 181, the files besides 44 px to the left."""
import sys; sys.path[:0] = [r'C:\strehl-scratch\impl\root', r'C:\strehl-scratch\impl\wt\qf-review-mends\scripts']
import memguard; memguard.limit(2.5)
import json, os, pathlib, numpy as np, cv2
sys.dont_write_bytecode = True
A = pathlib.Path('G:/strehl-work/qf-mends'); R = pathlib.Path('G:/strehl-work/qf-review-mends'); ROUND = os.environ.get('ROUND', '1'); O = R / {'1': 'out', '2': 'out2', '3': 'out3', '4': 'out4'}[ROUND]; F = pathlib.Path('G:/strehl-work/finals-2026-12-27')
Y = 181; WINDOWS = {'one': 'scarab', 'two': '300be2a2eb35247acef07706', 'three': '0d51e8906c6fe35784abf9c0'}
TWO = ROUND != '1'                                         # the second candidate; without it all is the first one, as it was reviewed
def pic(n):                                                                  # ROUND=3: 'candidate' is the file with both changes, 'first' the third candidate, 'nogrid' the one without the grid
    if ROUND in '34': n = {'candidate': 'both' if ROUND == '3' else 'both-2', 'first': 'candidate-3'}.get(n, n); return np.load(A / f'out/finished-{n}.npy', mmap_mode='r')
    return old_pic(n)
def old_pic(n):                                                                  # 16 bits, [row - 181, column]; 'first' is the first candidate
    return np.load(A / ('round-1/finished-candidate.npy' if n == 'first' or n == 'candidate' and not TWO else 'round-1/finished-shots-whole.npy' if n == 'shots-whole' and not TWO else f'out/finished-{n}.npy'), mmap_mode='r')
def win(name, off=256):
    """A kept window, less `off` px at a cut edge, as the lane has it."""
    from bench import window
    w = window(pathlib.Path('G:/strehl-work/tb3-window/store3') / WINDOWS[name]).wide; x, y, a, b = w._rect; W, H = w._size
    l, t, r, u = (off if x else 0), (off if y else 0), (off if x + a < W else 0), (off if y + b < H else 0); w._place = [x + l, y + t, a - l - r, b - t - u]; return w
def parts():
    """Which mend each px belongs to over the finished array (-1 none), and the mends with their window, from the lane's own files."""
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); from choose import HOLD
    if TWO: return parts_two()
    who, rows = np.full((9143, 6336), -1, np.int16), []; z = np.load(O / 'corners.npz') if (O / 'corners.npz').exists() else None
    for n in WINDOWS:
        q = np.load(A / f'out/mends-{n}-chosen.npz'); w = q['who'].copy(); m = q['laid']; x0, y0 = CORNER[n]; i, j = np.indices(w.shape, sparse=True)
        for x, y, r in HOLD[n]: w[np.hypot(i + y0 - y, j + x0 - x) <= r - 1] = -1
        w[m <= 0] = -1; s = who[y0 - Y:y0 - Y + w.shape[0], x0:x0 + w.shape[1]]; s[w >= 0] = w[w >= 0] + len(rows)
        rows += [r | {'window': n} for r in json.loads((A / f'out/mends-{n}-chosen.json').read_text())['rows']]
    return who, rows
def parts_two(added=False):
    """The same for the second candidate, written anew and not taken from the lane's `every_part`: its own files, the five carried polygons, less its discs."""
    spec = __import__('importlib.util', fromlist=['util']).spec_from_file_location('choose_two', r'C:\strehl-scratch\impl\wt\qf-mends\experiments\quality-fixes-2026-12-18\qf-mends\choose.py'); ch = __import__('importlib.util', fromlist=['util']).module_from_spec(spec); spec.loader.exec_module(ch)
    who, rows, new = np.full((9143, 6336), -1, np.int16), [], np.zeros((9143, 6336), np.uint8)
    for n in WINDOWS:
        q = np.load(A / f'out/mends-{n}-chosen.npz'); w = q['who'].copy(); m = q['laid']; x0, y0 = CORNER[n]; w[m <= 0] = -1; more = json.loads((A / f'out/mends-{n}-chosen.json').read_text())['rows']; was = w >= 0
        for (x, y), mend in ch.CUT.get(n, {}).items():
            k = next(i for i, r in enumerate(more) if (r['x'], r['y']) == mend); p = cv2.fillPoly(np.zeros(w.shape, np.float32), [np.int32(ch.CARRY[x, y]) + [x - x0, y - y0]], 1.); on = cv2.GaussianBlur(p, (0, 0), 1.5) >= .02; w[on & (w < 0)] = more[k]['n']
        i, j = np.indices(w.shape, sparse=True)
        for x, y, r in ch.HOLD[n]: w[np.hypot(i + y0 - y, j + x0 - x) <= r - 1] = -1
        s = who[y0 - Y:y0 - Y + w.shape[0], x0:x0 + w.shape[1]]; s[w >= 0] = w[w >= 0] + len(rows); g = new[y0 - Y:y0 - Y + w.shape[0], x0:x0 + w.shape[1]]; g[(w >= 0) & ~was] = 1; rows += [r | {'window': n} for r in more]
    return (who, rows, new, ch) if added else (who, rows)
try: CORNER = json.loads((O / 'corners.json').read_text())
except FileNotFoundError: CORNER = {}
