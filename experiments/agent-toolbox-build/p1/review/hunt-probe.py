"""Can the hunt be gamed, are its faults to be seen, and is what is hidden kept from the finder?

    BENCH_STORE=<folder of your own> python hunt-probe.py <a finished picture> <the review's kinds.py>
"""
import contextlib, io, json, os, pathlib, sys, zlib
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
import cv2
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'scripts'))
from bench import hunt as H
from bench.develop import _image
from bench.picture import look

file, mine = pathlib.Path(sys.argv[1]), sys.argv[2]


def quiet(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = f(*a, **k)
    return r, out.getvalue()


real = np.array(_image(file))
hh, ww = real.shape[:2]
print(f'{file.name}: {ww} x {hh}')

# 1. gaming the score
h, said = quiet(look, file, at='all', plant=24)
for step in (110, 200, 400, 800):
    found = [(x, y) for y in range(step // 2, hh, step) for x in range(step // 2, ww, step)]
    s, said = quiet(h.score, found)
    print(f'1. a mesh of {step} px, {len(found)} calls: found {s.found} of 24 | {said.splitlines()[0]}')
s, said = quiet(h.score, [])
print('   after an empty list the sheet names every place; the second score says:', quiet(h.score, [m['at'] for m in s.missed])[1].splitlines()[-1].strip())

# 2. reading what is hidden, with nothing but the paths that the call printed
folder = h.files[0].parent
key = json.loads(zlib.decompress((folder / 'key').read_bytes()))
print(f'2. the file {folder.name}/key beside the views, unpacked with one line of the standard library: {len(key["faults"])} faults, the first: '
      f'{ {k: key["faults"][0][k] for k in ("kind", "x", "y")} }')
hits = 0
clean = {}
for f in h.files:
    n = int(f.stem.split('-')[1])
    xs, ys = H._steps(ww), H._steps(hh)
    x, y = xs[(n - 1) % len(xs)], ys[(n - 1) // len(xs)]
    c = H._light(real[y:y + H.VIEW, x:x + H.VIEW])
    v = np.round(H._curve(4 * c / (1 + 3 * c)) * 255).astype(np.int16)
    seen = cv2.imdecode(np.fromfile(f, np.uint8), cv2.IMREAD_COLOR)[H.BAR:, H.BAR:, ::-1].astype(np.int16)
    d = (np.abs(seen - v).max(2) > 0).astype(np.uint8)
    m, _, st, mid = cv2.connectedComponentsWithStats(cv2.dilate(d, np.ones((31, 31), np.uint8)))
    clean[n] = [(int(mid[i][0] + x), int(mid[i][1] + y)) for i in range(1, m)]
found = [p for v in clean.values() for p in v]
s, _ = quiet(h.score, found)
print(f'   the views less the finished file itself: {len(found)} spots, {s.found} of 24 found without looking')

# 3. can what is hidden be seen? 12 hides each, the lane's kinds and the review's
kinds = H._kinds(mine)
for tag, k, n in (('the lane\'s eight', None, 24), ('the review\'s six', kinds, 18)):
    rows = []
    for seed in range(12):
        a = real.copy()
        for f in H.plant(a, n, k, seed):
            r = max(12, int(f['size']))
            box = np.s_[max(0, f['y'] - r):f['y'] + r + 1, max(0, f['x'] - r):f['x'] + r + 1]
            lift = lambda q: H._curve(4 * H._light(q) / (1 + 3 * H._light(q))) * 255
            p, q = lift(real[box]), lift(a[box])
            d = np.abs(p - q).max(2)
            ground = f['kind'].startswith('ground:')
            rows.append((f['kind'], f['strength'], np.sort(d, axis=None)[-max(9, d.size // 50):].mean(), real[box].max() / 257,
                         float((real[box].max(2) <= 2 * 257).mean()), ground, float(p.max(2).std())))
    print(f'3. {tag}: {len(rows)} faults. In the view as it is shown:')
    for kind in dict.fromkeys(r[0] for r in rows):
        q = [r for r in rows if r[0] == kind]
        print(f'   {kind:32s} largest change, middle {np.median([r[2] for r in q]):5.0f} of 255; under 8 of 255: {sum(r[2] < 8 for r in q)} of {len(q)}; '
              f'more than half on black: {sum(r[4] > .5 for r in q)}; weaker than the skin\'s own spread there: {sum(r[2] < r[6] for r in q)}')

# 4. the file that the finder may open is the clean one: does the call say where it lies?
print('4. the finder is told the clean file\'s place by the score:', 'finished file' in said, '| and look at the same place shows it clean: always')
