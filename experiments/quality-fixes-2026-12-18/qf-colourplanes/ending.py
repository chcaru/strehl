"""Three last questions to the finished scarab, by numbers alone: how high the marked lights stand, what lies under one fill, and whether the glint layer brings the lights back. Nothing is folded, no picture is changed.

Run: python -B ending.py heights <about.json of finished.py> <folder of its files>
     python -B ending.py fill <window folder> <the merge under the finish, tif> <up-clean.npy of the finish> <x,y of the crumb> <plane> <other plane> <cost.py's reading> <the finished file>
     python -B ending.py steps <about.json> <folder of the folds scarab-1-off.pkl and so on> <window of place 1> <of 2> <of 3> <name=master> [...]
     python -B ending.py stages <about.json> <folder of finished.py's files> <name=folder of a prepared finish> [...]

HEIGHTS. The brightest px within 3 of the middle over the middle one of the ring at 7 to 11 px, in the light's own colour, 8 bits after the finish's tone; the share is of the lower of the two shots. THE BAR. I had seen the heights
of the 24 lights before the reader asked for a bar, so none can be called said beforehand. I take the two that other rules of this lane had fixed earlier and choose none: "the same height" is within a fifth (tight.py), so under
.8 is DIMMER; "halved" is under half (line 5). A harmed place has no marked light: its middle is measured in green and judges nothing.
FILL. The filled px are those where the light that the finish reads is not the merge's. The lights: points of both shots that stand by cost.points, twice their ring and over 8 times the noise, within 2 px of each other, in or
within 6 px of the fill. Of each: is it under filled px, how high in both shots, and in the finished
file how high the same place stands over its ring in codes of 255.
STEPS. SAID BEFOREHAND: the glint layer brings the lights back if, of the lights that stand under half of the lower shot in the merge with the layer off, more than half stand at .8 or more in the merge with it, by the same program
and the same map. If fewer do, it is something else. Heights in linear light, in the camera's colours, into which each
master is led by one matrix, fitted at place 2 for all: a fit in each window failed at place 1, where one master read .24 and then .85. In each place it is told how each master's light then stands to the window's own. (First asked in the masters' colours: there the matrix takes green from red and blue, and the shares ran to 22. The line said the same: none of 9.) The two merges have the restoration and have not the haze rule, so this asks
the layer alone. Beside them stand the two folds of the window, without the haze rule and with it, and any other master that is named.
STAGES, asked because STEPS found that the layer brings nothing back: the same heights as in HEIGHTS, in earlier forms of the finished picture. All went through one finish, so what differs is the merge under it."""
import json
import pathlib
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / 'scripts')]
import finished

COLOURS = 'red green blue'.split()


def heights(about, folder):
    n = finished.SIDE
    print('| Place in the file | What the numbers had said | Colour | Finished | Shots | Share | By the bar |\n| --- | --- | --- | --- | --- | --- | --- |')
    words = {}
    for p in sorted(json.loads(pathlib.Path(about).read_text('utf-8'))['places'], key=lambda p: p['file']):
        if p['why'][0].startswith('TEST'):
            continue
        v = cv2.imread(str(pathlib.Path(folder) / p['file']))[..., ::-1]
        a, b, c = (finished.high(v[10:10 + n, 10 + i * (n + 20):10 + i * (n + 20) + n], p['colour']) for i in range(3))
        harmed = 'harmed place' in p['why'][0]
        share = a / max(min(b, c), 1)
        word = 'no marked light' if harmed else 'halved' if share < .5 else 'dimmer' if share < .8 else 'the same or higher'
        words[word] = words.get(word, 0) + 1
        why = 'harmed place' if harmed else '; '.join({'a light that falls from half to under a quarter': 'falls to under a quarter'}.get(w, w.split('a light ')[-1]) for w in p['why'])
        print(f'| {p["file"][:4]},{p["file"][5:9]} | {why} | {COLOURS[p["colour"]]} | {a:.0f} | {b:.0f}, {c:.0f} | {share:.2f} | {word} |')
    print('\n' + '; '.join(f'{k}: {v}' for k, v in sorted(words.items())))


def fill(folder, master, clean, at, one, two, read, file):
    import cost
    from bench import Window, photograph as ph
    w, (x, y) = Window(folder).wide, (int(v) for v in at.split(','))
    (x0, y0), r = w.where(0, 0), 110
    cut = np.s_[y - r:y + r, x - r:x + r]
    merge = np.array(np.rot90(ph.opened(pathlib.Path(master)), w.turn)[cut], np.float32)
    after = np.array(np.load(clean, mmap_mode='r')[cut], np.float32)
    k = float(np.median(after[merge > 0] / merge[merge > 0]))
    filled = (np.abs(after - k * merge).max(2) > 1e-3 * k * np.maximum(merge.max(2), 1e-6) + 1e-7)
    n, which, stat, _ = cv2.connectedComponentsWithStats(np.uint8(filled), connectivity=8)
    q = 1 + int(stat[1:, 4].argmax())
    filled = which == q
    print(f'the fill round {x},{y}: {int(filled.sum())} px, {stat[q, 2]} x {stat[q, 3]} px, at {x - r + stat[q, 0]}..{x - r + stat[q, 0] + stat[q, 2]}, {y - r + stat[q, 1]}..{y - r + stat[q, 1] + stat[q, 3]} of the upright picture; other px that differ in the square {int((which > 0).sum() - filled.sum())}')
    noise = tuple(float(v) for v in np.load(read)['noise'])
    here = np.s_[y - y0 - r:y - y0 + r, x - x0 - r:x - x0 + r]
    shots = [np.array(np.asarray(w.planes[int(p)], np.float32)[here], np.float32, order='C') for p in (one, two)]
    stands, highs = zip(*((lambda s: (s[0], s[2]))(cost.points(v, noise)) for v in shots))
    both = stands[0] & (cv2.dilate(np.uint8(stands[1]), np.ones((5, 5), np.uint8)) > 0)
    n, which = cv2.connectedComponents(cv2.dilate(np.uint8(both.any(2)), np.ones((3, 3), np.uint8)), connectivity=8)
    near = cv2.dilate(np.uint8(filled), np.ones((13, 13), np.uint8)) > 0
    done = np.uint8(cv2.imread(file, cv2.IMREAD_UNCHANGED)[y - r + finished.OFFSET[1]:y + r + finished.OFFSET[1], x - r + finished.OFFSET[0]:x + r + finished.OFFSET[0], ::-1] // 257)
    h = finished.SIDE // 2
    rows = []
    for q in range(1, n):
        i, j, c = max(np.argwhere(both & (which == q)[..., None]).tolist(), key=lambda s: highs[0][tuple(s)])
        if near[i, j]:
            rows.append((float(highs[0][i, j, c]), f'   light at {x - r + j},{y - r + i} ({x - r + j + 44},{y - r + i - 181} of the file), {COLOURS[c]}: {highs[0][i, j, c]:.0f} and {highs[1][max(i - 2, 0):i + 3, max(j - 2, 0):j + 3, c].max():.0f} steps over its ring in the two shots; in the finished file {finished.high(np.pad(done, ((h, h), (h, h), (0, 0)), mode="edge")[i:i + 2 * h, j:j + 2 * h], c):.0f} of 255; {"UNDER the fill" if filled[i, j] else "beside it"}; of its 7 x 7 px {int(filled[i - 3:i + 4, j - 3:j + 4].sum())} are filled'))
    print(f'{len(rows)} lights that stand in both shots, under the fill or within 6 px of it')
    for _, line in sorted(rows, reverse=True):
        print(line)
    wide = [float(np.mean(v[filled].mean(0))) for v in shots]
    print(f'   the light of the shots over the filled px {wide[0]:.0f} and {wide[1]:.0f} steps, in the ring of 6 px round them {float(shots[0][near & ~filled].mean()):.0f} and {float(shots[1][near & ~filled].mean()):.0f}')


def steps(about, folds, *rest):
    import cost
    import dragonfly
    from bench import Window, photograph as ph
    folders, masters = rest[:3], dict(v.split('=', 1) for v in rest[3:])
    places = [p for p in json.loads(pathlib.Path(about).read_text('utf-8'))['places'] if p.get('heights') and not p['why'][0].startswith('TEST')]
    table, r = {}, finished.SIDE // 2
    back = None
    for n, folder in sorted(enumerate(folders, 1), key=lambda q: q[0] != 2):
        w = Window(folder).wide
        (x0, y0), (h, wide) = w.where(0, 0), w.shape
        light = cost.folds(w, [f'{folds}/scarab-{n}-{k}.pkl' for k in ('off', 'on')])
        for name, f in masters.items():
            v = np.rot90(ph.opened(pathlib.Path(f)), w.turn)
            assert v.shape[0] >= y0 + h and v.shape[1] >= x0 + wide, 'another size'
            if back is None:
                back = np.linalg.inv(dragonfly.fitted(np.asarray(w.whole, np.float32)[::7, ::7].reshape(-1, 3), np.asarray(v[y0:y0 + h:7, x0:x0 + wide:7], np.float32).reshape(-1, 3))).astype(np.float32)
            a, b = (np.asarray(q[600:1624, 600:1624, 1], np.float32) for q in (v[y0:y0 + h, x0:x0 + wide], w.whole))
            (dx, dy), sure = cv2.phaseCorrelate(np.float64(np.sqrt(np.maximum(b, 0))), np.float64(np.sqrt(np.maximum(a, 0))), cv2.createHanningWindow((1024, 1024), cv2.CV_64F))
            print(f'place {n}, {name}: lies {dx:.2f},{dy:.2f} px from the window, sure {sure:.2f}; light {np.round(np.median((np.asarray(v[y0:y0 + h:9, x0:x0 + wide:9], np.float32) @ back / np.maximum(np.asarray(w.whole[::9, ::9], np.float32), 1)).reshape(-1, 3), 0), 3).tolist()} of the window\'s own', flush=True)
            for p in places:
                if p['window'] == n:
                    x, y = p['picture']
                    table.setdefault(p['file'][:-4], dict(why=p['why']))[name] = finished.high(np.asarray(v[y - r:y + r, x - r:x + r], np.float32) @ back, p['colour'])
        for p in places:
            if p['window'] == n:
                x, y = p['at']
                one = lambda q: finished.high(np.asarray(q[y - r:y + r, x - r:x + r], np.float32), p['colour'])
                table[p['file'][:-4]] |= dict(shot=min(one(w.planes[k]) for k in p['planes']), **{'fold without the rule': one(light[0]), 'fold with it': one(light[1])})
    names = ['fold without the rule', 'fold with it', *masters]
    print('share of the lower shot: ' + ', '.join(names))
    for k, v in sorted(table.items()):
        print(f'   {k}: ' + ', '.join(f'{v[q] / v["shot"]:.2f}' for q in names) + f'   {"; ".join(v["why"])}')
    s = {q: np.array([v[q] / v['shot'] for v in table.values()]) for q in names}
    print('middle: ' + ', '.join(f'{q} {np.median(v):.2f}' for q, v in s.items()) + '; under half: ' + ', '.join(f'{q} {(v < .5).sum()}' for q, v in s.items()) + f' of {len(table)}')
    off, on = names[2], names[3]
    low = s[off] < .5
    print(f'THE LINE: of {low.sum()} lights under half with "{off}", {(s[on][low] >= .8).sum()} stand at .8 or more with "{on}": {"so it brings them back" if (s[on][low] >= .8).sum() > low.sum() / 2 else "it is something else"}')


def stages(about, folder, *some):
    n, r = finished.SIDE, finished.SIDE // 2
    pictures = {}
    for v in some:
        name, f = v.split('=', 1)
        pictures[name] = np.load(pathlib.Path(f) / 'picture.npy', mmap_mode='r'), json.loads((pathlib.Path(f) / 'told.json').read_text('utf-8'))['corner']
    rows = []
    for p in sorted(json.loads(pathlib.Path(about).read_text('utf-8'))['places'], key=lambda p: p['file']):
        if 'harmed place' in p['why'][0] or p['why'][0].startswith('TEST'):
            continue
        v = cv2.imread(str(pathlib.Path(folder) / p['file']))[..., ::-1]
        last, b, c = (finished.high(v[10:10 + n, 10 + i * (n + 20):10 + i * (n + 20) + n], p['colour']) for i in range(3))
        x, y = p['picture']
        rows.append((p['file'][:-4], *(finished.high(np.uint8(q[y - at[1] - r:y - at[1] + r, x - at[0] - r:x - at[0] + r] // 257), p['colour']) / min(b, c) for q, at in pictures.values()), last / min(b, c)))
    names = [*pictures, 'the finished file']
    print('share of the lower shot, after the tone: ' + ', '.join(names))
    for q in rows:
        print(f'   {q[0]}: ' + ', '.join(f'{s:.2f}' for s in q[1:]))
    s = np.array([q[1:] for q in rows])
    for k, name in enumerate(names):
        print(f'{name}: middle {np.median(s[:, k]):.2f}; under half {(s[:, k] < .5).sum()}, under .8 {(s[:, k] < .8).sum()} of {len(s)}')


if __name__ == '__main__':
    dict(stages=stages, heights=heights, fill=fill, steps=steps)[sys.argv[1]](*sys.argv[2:])
