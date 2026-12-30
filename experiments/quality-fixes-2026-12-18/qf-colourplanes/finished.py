"""One sheet of the FINISHED scarab beside the two sharp shots of each place, as the reader's fourteenth section, D, asks. It judges the finished picture and not the haze rule. Nothing is folded.

Run: python -B finished.py <the finished file, tif> <terms.json, as for tight.py> <key of the tight pages> <new folder> <new folder for the list> <lights file of place 1> <of place 2> <of place 3>

FIXED BEFORE any page was drawn:
PLACES. The 16 small lights of the tight pages; every light that the rule halves whose height without the rule was half of the shot's or more and with it under a quarter; the scarab's pages 43 and 45. A light that is there twice
is drawn once. Pages 08 and 25 are among the 16 and are asked for the whole square, as 43 and 45 are.
TESTS, mine. Four more lights that came back, by lot, none within 100 px of another place: in the finished tile the light is painted over from its surroundings.
CHANGED after a first sheet that nobody read: painted by a disc of 5 px, one of its four tests had no light to lose (31 steps before, 32 after) and three kept .4 to .65 of it. Now the light must stand 50 steps or more over the
ring at 7 to 11 px in the finished file, the disc is 7 px, a quarter at most may be left, and both shots must have it at 40 or more; a place that fails is not used and the next is drawn. A reader who calls such a light "there" is not looking
hard enough: at 3 of the 4 he must say dimmer or gone, or "there" on the other pages carries nothing.
TILES. 120 px a side: the finished file as it is, then the two shots by lot; above at native size, below at 4 times. The shots go through the same finish (green-scarab-a2, without the glint layer and the restoration, which a
single shot cannot have). Ticks at the edge mark the square: 16 px round a light, 32 px for the four that are asked whole. x of the file is 44 more and y 181 less than in the picture; it is asked whether the file lies there.
ASKED. In the square: is there a small light, a thread or a ridge that BOTH shots have? In the finished picture: there, dimmer, or gone; its colour kept or not; plain or faint at native size. Is there a light, a bar or a glow in the
finished picture that NO shot has? Seed 59."""
import hashlib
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
import cost
import tight

SIDE, OFFSET, SEED = 120, (44, -181), 59
ASK = """One finished picture beside single sharp shots of the same place

Each file is one place: the finished picture on the LEFT, two single shots in the middle and on the right. Above at native
size, below the same at 4 times. The ticks at the edges mark a square in the middle. Judge the square alone.

For each file, in this order, one line:
  1. Is there in the square a small light, a thread or a ridge that BOTH shots have? Name it in a few words, or "nothing".
  2. In the finished picture it is: there, dimmer, or gone. How sure at native size: plain, faint, not seen.
  3. Has it kept its colour? yes, no (which instead), cannot tell.
  4. Is there in the square of the finished picture a light, a bar, a glow or a blob that NO shot has? no, or what, and plain
     or faint at native size.
If the square holds more than one thing, tell of the one nearest the middle first and add the others in words.
A single shot is noisier than a finished picture and other parts of it are out of focus: that is no difference to report.
A few files are tests with a known answer. Open the files one at a time and write the line before you open the next.
"""


def high(v, c):
    """The brightest px within 3 of the middle over the middle one of the ring at 7 to 11 px, 8 bits."""
    y, x = np.mgrid[:SIDE, :SIDE] - SIDE // 2
    far, v = np.hypot(y, x), v[..., c].astype(float)
    return float(v[far <= 3].max() - np.median(v[(far >= 7) & (far <= 11)]))


def painted(v):
    mask = np.zeros(v.shape[:2], np.uint8)
    cv2.circle(mask, (SIDE // 2, SIDE // 2), 7, 1, -1)
    return cv2.inpaint(np.ascontiguousarray(v), mask, 5, cv2.INPAINT_TELEA)


def main(file, terms, key, folder, aside, *lists):
    from bench import Window
    folder, aside, some = pathlib.Path(folder), pathlib.Path(aside), []
    assert not folder.exists() and not aside.exists(), 'a folder is there already'
    files = {n: json.loads(pathlib.Path(f).read_text('utf-8')) for n, f in enumerate(lists, 1)}
    terms = json.loads(pathlib.Path(terms).read_text('utf-8'))['scarab']
    folders = {n: pathlib.Path(f['folder']) for n, f in files.items()}
    old = json.loads(pathlib.Path(key).read_text('utf-8'))['pages']

    def add(n, s, why, wide=False):
        for t in some:
            if t['window'] == n and max(abs(a - b) for a, b in zip(t['at'], s['at'])) <= 4:
                t['why'].append(why)
                t['wide'] |= wide
                return
        some.append(dict(window=n, at=s['at'], planes=s['planes'], colour=s.get('colour', 1), why=[why], wide=wide, heights=s.get('heights'), move=s.get('move')))
    for p in old:                                                               # the windows of the tight pages' key: 4, 5, 6 for the lights, 1, 2, 3 for the places
        if p['animal'].startswith('small'):
            add(p['window'] - 3, p, f'tight page {p["page"]:02d}, a light {"halved" if p["kind"] == "harmed" else "brought back"}', p['page'] in (8, 25))
        elif p['page'] in (43, 45):
            add(p['window'], p, f'tight page {p["page"]:02d}, a harmed place', True)
    for n, f in files.items():
        for s in f['harmed']:
            if s['heights'][0] >= s['move'] / 2 and s['heights'][1] < s['move'] / 4:
                add(n, s, 'a light that falls from half to under a quarter')
    lot, pool = np.random.default_rng(SEED), [(n, s) for n, f in files.items() for s in f['partner']]
    shape = {n: Window(f).wide.shape for n, f in folders.items()}
    far = lambda n, s: all(t['window'] != n or max(abs(a - b) for a, b in zip(t['at'], s['at'])) >= 100 for t in some)
    inside = lambda n, s: all(cost.CUT + 70 <= v < m - cost.CUT - 70 for v, m in zip(s['at'], shape[n][::-1]))
    whole = cv2.imread(str(file), cv2.IMREAD_UNCHANGED)
    assert whole.dtype == np.uint16 and whole.shape[2] == 3, (whole.dtype, whole.shape)
    corner, r, tests, no = {n: Window(f).wide.where(0, 0) for n, f in folders.items()}, SIDE // 2, 0, 0

    def fit(n, s):
        x, y = (int(a + b + c) for a, b, c in zip(corner[n], s['at'], OFFSET))
        v = np.uint8(whole[y - r:y + r, x - r:x + r, ::-1] // 257)
        return high(v, s['colour']) >= 50 and high(painted(v), s['colour']) <= high(v, s['colour']) / 4
    for q in lot.permutation(len(pool)).tolist():
        n, s = pool[q]
        if tests < 4 and far(n, s) and inside(n, s):
            if not fit(n, s):
                no += 1
                continue
            add(n, s, 'TEST: the light is painted over in the finished tile')
            tests += 1
    print(f'{len(some)} places, {tests} of them tests ({no} were passed over for want of a light to take out); {sum("falls" in w for t in some for w in t["why"])} fall from half to under a quarter')
    assert tests == 4
    for n in files:
        w, its = Window(folders[n]).wide, [t for t in some if t['window'] == n]
        t, (h, wide), (x0, y0) = tight.finished(terms), w.shape, w.where(0, 0)
        light, runs = cost.folds(w, files[n]['folds'])[1], []
        part = lambda q: np.array(q.codes[y0 - q.corner[1]:y0 - q.corner[1] + h, x0 - q.corner[0]:x0 - q.corner[0] + wide])
        mine = whole[y0 + OFFSET[1]:y0 + OFFSET[1] + h, x0 + OFFSET[0]:x0 + OFFSET[0] + wide, ::-1]
        a, b = (np.float32(v[..., 1]) for v in (mine, part(t.bare)))
        g = [v - cv2.GaussianBlur(v, (0, 0), 6) for v in (a, b)]
        alike = [round(float(np.corrcoef(g[0][40:-40, 40:-40].ravel(), np.roll(g[1], q, (0, 1))[40:-40, 40:-40].ravel())[0, 1]), 3) for q in ((0, 0), (0, 1), (1, 0), (0, -1), (-1, 0))]
        level = float(np.median(a[b > 257 * 8] / b[b > 257 * 8]))
        print(f'place {n}: the file against the finish there: fine detail alike {alike} (no shift, then one px to each side), light {level:.3f}', flush=True)
        assert alike[0] == max(alike) and abs(level - 1) < .05, 'the file does not lie there'
        cut = lambda s, by=0: np.s_[s['at'][1] - r - by:s['at'][1] + r + by, s['at'][0] - r - by:s['at'][0] + r + by]
        for s in its:
            assert cut(s)[0].start >= 0 and cut(s)[1].start >= 0 and cut(s)[0].stop <= h and cut(s)[1].stop <= wide, s
            s['picture'], s['tiles'] = [int(x0 + s['at'][0]), int(y0 + s['at'][1])], [np.uint8(mine[cut(s)] // 257)]
            for run in runs:
                if all(max(abs(s['at'][q] - v['at'][q]) for q in (0, 1)) >= SIDE + 100 for v in run):
                    run.append(s)
                    break
            else:
                runs.append([s])
        for run in runs:
            for which in (0, 1):
                u = light.copy()
                for s in run:
                    y, x = (slice(max(q.start, 0), q.stop) for q in cut(s, 50))
                    u[y, x] = np.asarray(w.planes[s['planes'][which]], np.float32)[y, x]
                v = part(t.lay((w, u), bare=True))
                for s in run:
                    s['tiles'].append(np.uint8(v[cut(s)] // 257))
    folder.mkdir(parents=True)
    aside.mkdir(parents=True)
    names, said = [], []

    def tile(v, zoom, half):
        v, rim = np.repeat(np.repeat(v, zoom, 0), zoom, 1), 10
        out = np.full((v.shape[0] + 2 * rim, v.shape[1] + 2 * rim, 3), 40, np.uint8)
        out[rim:-rim, rim:-rim] = v
        for q in ((r - half) * zoom + rim, (r + half) * zoom + rim - 1):
            for a in (np.s_[:rim - 3, q], np.s_[3 - rim:, q], np.s_[q, :rim - 3], np.s_[q, 3 - rim:]):
                out[a] = 220
        return out
    for n, q in enumerate(lot.permutation(len(some)).tolist(), 1):
        s = some[q]
        done, one, two = s.pop('tiles')
        if s['why'][0].startswith('TEST'):
            was, done = high(done, s['colour']), painted(done)
            s['painted'] = [was, high(done, s['colour']), high(one, s['colour']), high(two, s['colour'])]
            assert s['painted'][1] <= was / 4 and min(s['painted'][2:]) >= 40, s
        s['turned'] = bool(lot.integers(2))
        its, half = (done, two, one) if s['turned'] else (done, one, two), 16 if s['wide'] else 8
        top, under = (np.hstack([tile(v, zoom, half) for v in its]) for zoom in (1, 4))
        page = np.full((top.shape[0] + under.shape[0], under.shape[1], 3), 40, np.uint8)
        page[:top.shape[0], :top.shape[1]], page[top.shape[0]:] = top, under
        assert max(page.shape) <= 1900, page.shape
        f = folder / f'{s["picture"][0] + OFFSET[0]:04d}-{s["picture"][1] + OFFSET[1]:04d}.png'
        f.write_bytes(cv2.imencode('.png', page[..., ::-1])[1].tobytes())
        names.append(f'{hashlib.sha256(f.read_bytes()).hexdigest()}  {f.name}')
        said.append(dict(file=f.name, **s))
    (folder / 'READ-ME.txt').write_text(ASK, 'utf-8', newline='\n')
    names.append(f'{hashlib.sha256((folder / "READ-ME.txt").read_bytes()).hexdigest()}  READ-ME.txt')
    (folder / 'files.sha256').write_text('\n'.join(sorted(names, key=lambda v: v[66:])) + '\n', 'utf-8', newline='\n')
    (aside / 'about.json').write_text(json.dumps(dict(words='turned: the sharper shot is the right one of the two, else the middle one; painted: how high the light stands in the finished file, after painting, in the sharper shot and in the other, 8 bits', places=said), indent=1) + '\n', 'utf-8', newline='\n')
    print('painted over:', [s['painted'] for s in said if 'painted' in s])
    for f in (folder / 'files.sha256', aside / 'about.json'):
        print(f, hashlib.sha256(f.read_bytes()).hexdigest())


if __name__ == '__main__':
    main(*sys.argv[1:])
