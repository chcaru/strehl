"""The checks of step P1 on real masters: the lines of checks.md, one function each.

    BENCH_PROGRAM=<strehl from this source> BENCH_STORE=<folder> BENCH_LOCKS=<locks> python checks.py 1a 1b 1c 1d 1e 2 3b 4bc 5

BENCH_STORE/stacks.json names the photographs; `subjects` in it lists the five of check 2, and `scarab` the one of the
others. *The file* is written by a command that this script types, and read by a reader (OpenCV) that is not the look's.
Results go to BENCH_STORE/checks.jsonl, a line each. What is named in one call runs under one ticket of the PC's lock.
"""
import contextlib
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys

os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
os.environ['OPENCV_IO_MAX_IMAGE_PIXELS'] = str(2 ** 31)
import cv2                                                              # noqa: E402
import numpy as np                                                      # noqa: E402
import tifffile                                                         # noqa: E402

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
from bench import hunt as hunting, pace, small                          # noqa: E402
from bench.photograph import home                                       # noqa: E402
from bench.picture import asks, develop, look, offer, renders, stack    # noqa: E402

KNOWN = json.loads((home() / 'stacks.json').read_text('utf-8'))
WORK = home() / 'checks'
WORK.mkdir(exist_ok=True)
EDGE = 400


def report(check, passed, words):
    line = {'check': check, 'passed': bool(passed), 'words': words}
    with open(home() / 'checks.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps(line, ensure_ascii=False) + '\n')
    print(f'{"PASS" if passed else "FAIL"}  {check}: {words}', flush=True)


def quiet(f, *given, **named):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        got = f(*given, **named)
    return got, out.getvalue()


def opened(name):
    S, _ = quiet(stack, name)
    S.frame = None
    return S


def read(path):
    return cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_UNCHANGED)[..., ::-1]


def bare(S, name, recipe=None, master=None, limit=None, seed=True):
    """The export, typed here. `recipe` a dict; without one its person's own file as it is."""
    out = WORK / f'{name}.tiff'
    out.unlink(missing_ok=True)
    file = WORK / f'{name}.json'
    file.write_text(json.dumps(recipe) if recipe is not None else
                    S.settings_file.read_text('utf-8') if S.settings_file else '{"version": 1}', 'utf-8')
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | {'LOCALAPPDATA': str(WORK)}
    if limit:
        env['STREHL_COLOUR_LIMIT'] = ','.join(f'{k}={v}' for k, v in limit.items())
    pace.run([os.environ['BENCH_PROGRAM'], 'develop', master or S.master, '--recipe', file,
              *(['--seed-ground-key'] if seed else []), '--out', out], env, WORK / f'{name}.log', heavy=f'check {name}')
    return np.rot90(read(out), S.turn)


def spots(S, n=24):
    """Corners, edges, bright places, and the rest thrown: half on the subject, half anywhere."""
    W, H = S.size
    out = [(0, 0), (W - 1, 0), (0, H - 1), (W - 1, H - 1), (W // 2, 0), (0, H // 2), (W - 1, H // 2), (W // 2, H - 1)]
    from bench.look import _grid_places
    from bench.renders import _glints
    out += quiet(_glints, S, 3)[0]
    r = np.random.default_rng(20261224)
    on = quiet(_grid_places, S)[0]
    out += [on[i] for i in r.choice(len(on), (n - len(out)) // 2 + 1, replace=False)]
    while len(out) < n:
        out.append((int(r.integers(W)), int(r.integers(H))))
    return out[:n]


def eye(what, places, edge=EDGE, **more):
    """One look after another at single places: none may lean on a whole picture that lies there."""
    got = [quiet(look, what, at=p, size=edge, **more)[0] for p in places]
    return [g.arrays[0][0] for g in got], {k for g in got for k in g.kinds}


def there(file, place, a, dx=0):
    H, W = file.shape[:2]
    h, w = a.shape[:2]
    x, y = min(max(place[0] - w // 2, 0), W - w), min(max(place[1] - h // 2, 0), H - h)
    x = x + dx if x + dx + w <= W else x - dx
    return file[y:y + h, x:x + w]


def compare(file, places, crops, dx=0):
    """Places that differ, and values that differ."""
    d = [int((there(file, p, a, dx) != a).sum()) for p, a in zip(places, crops)]
    return sum(v > 0 for v in d), sum(d)


def no_whole(p):
    """The crop must come from a crop."""
    shutil.rmtree(p.folder, ignore_errors=True)
    return p


# ---- 1: a crop of a look equals the file ----

def crop_is_file(check, S, settings, recipe, tag):
    places = spots(S)
    p = no_whole(develop(S, settings))
    crops, kinds = eye(p, places)
    file = bare(S, f'{tag}-file', recipe)
    n, v = compare(file, places, crops)
    whole = develop(S, settings).whole()
    w = int((np.asarray(whole) != file).sum())
    report(f'{check} {tag}', n == 0 and w == 0 and kinds == {'true'},
           f'{len(places)} places of {crops[0].shape[1]} x {crops[0].shape[0]} px: {n} places, {v} values of {sum(a.size for a in crops)} '
           f'differ from the file; the whole differs in {w} values')
    aside, _ = compare(file, places, crops, dx=1)
    darker, _ = eye(develop(S, (settings or {}) | {'exposure': S.settings.get('global', {}).get('exposure', 0) - .1}), places)
    off, _ = compare(file, places, darker)
    lit = sum(there(file, p, a).max() > 0 for p, a in zip(places, crops))
    report(f'{check} {tag}, inputs that must fail', aside >= lit - 1 and off >= lit - 1,
           f'one pixel aside {aside} places differ, exposure 0.1 lower {off}, of {lit} that are not wholly black')
    return file


def check_1a():
    S = opened(KNOWN['scarab'])
    crop_is_file('1a', S, None, None, 'scarab')
    q, _ = quiet(look, lambda p: p.light, at='whole', quick=True)
    report('1a quick, must not be called true', 'true' not in q.kinds, q.kinds[0])


def check_1b():
    S = opened(KNOWN['scarab'])
    recipe = dict(S.settings) | {'ground_key_seeded': True}
    recipe.pop('backdrop', None)
    file = crop_is_file('1b', S, {'ground': 'as shot'}, recipe, 'ground-as-shot')
    W, H = S.size
    corners = [int(np.median(file[y:y + 300, x:x + 300])) for x, y in ((0, 0), (W - 300, 0), (0, H - 300), (W - 300, H - 300))]
    report('1b the scarab\'s ground is not black there', min(corners) > 0, f'median codes of its corners {corners} of 65535')
    pale = small.write(WORK / 'pale' / 'master.tiff', small.light('pale'))
    crop_is_file('1b', opened(pale), None, None, 'made-pale-ground')


def deeper(p):
    usual = p.once('usual', np.median)
    return p.light * np.clip(p.light / usual, .25, 1) ** .5


def warmer(p):
    g = p.light.mean(2, keepdims=True)
    return (g + (p.light - g) * 1.25) * np.array([1.15, 1, .8], np.float32)


def glow(p):                                        # looks round itself, within its margin
    soft = cv2.GaussianBlur(p.light, (61, 61), 10, borderType=cv2.BORDER_REPLICATE)
    return p.light + .15 * soft


def even(p):                                        # leans on whatever it is given: no margin is enough
    return p.light * (.02 / max(1e-6, float(p.light.mean())))


def check_1c():
    S = opened(KNOWN['scarab'])
    places = spots(S)
    plain = develop(S)
    settled, limit = {k: v for k, v in plain.recipe().items() if k != 'relief'}, plain._known()['limit']
    for f in (deeper, warmer, glow):
        crops, kinds = eye(no_whole(develop(f)), places)
        changed = WORK / f'{f.__name__}-master.tiff'
        shutil.copyfile(S.master, changed)
        code = develop(f).code

        class P:                                    # the function once over the whole, by this script
            light = np.array(np.rot90(tifffile.memmap(S.master, mode='r'), S.turn))
            once = staticmethod(code.once)
        with pace.held(f'check {f.__name__}'):
            a = tifffile.memmap(changed, mode='r+')
            a[:] = np.rot90(f(P), -S.turn)
            a.flush()
            del a
        for words, given in (('as Strehl measures it on the changed master', None), ('of the untouched master', limit)):
            file = bare(S, f'code-{f.__name__}', settled, master=changed, limit=given, seed=False)
            n, v = compare(file, places, crops)
            far = max(int(np.abs(there(file, p, a).astype(int) - a).max()) for p, a in zip(places, crops))
            report(f'1c {f.__name__}, the edge of pure colour {words}', n == 0 and kinds == {'true'},
                   f'{n} of {len(places)} places and {v} values differ, by {far / 257:.2f} of 255 at most')
        aside, _ = compare(file, places, crops, dx=1)
        lit = sum(there(file, p, a).max() > 0 for p, a in zip(places, crops))
        report(f'1c {f.__name__}, one pixel aside must differ', aside >= lit - 1, f'{aside} places, of {lit} that are not wholly black')
        changed.unlink()
    _, kinds = eye(even, places[8:11])
    report('1c code that reaches further than its margin', 'true' not in kinds, '; '.join(kinds))


def check_1d():
    S = opened(KNOWN['scarab'])
    file = bare(S, 'scarab-file')
    wrong = lighter = 0
    places = spots(S)
    for p in places:
        sheet = read(quiet(look, S, at=p, size=EDGE)[0].files[0])[26:26 + EDGE, 26:26 + EDGE]
        want = np.round(there(file, p, np.empty((EDGE, EDGE, 3))) / 257).astype(np.uint8)
        wrong += int((sheet != want).sum())
        lighter += not np.array_equal(cv2.add(sheet, (1, 1, 1, 0)), want)
    report('1d', wrong == 0, f'{len(places)} sheets on disk: {wrong} values differ from the file rounded to 8 bits')
    report('1d a sheet 1/255 lighter must fail', lighter == len(places), f'{lighter} of {len(places)} differ')


def check_1e():
    S = opened(KNOWN['scarab'])
    whole = bare(S, 'scarab-file')
    pad = 200
    wide = np.pad(whole, ((pad, pad), (pad, pad), (0, 0)))
    for tag, frame in (('inside', dict(crop=(1200, 1500, 4000, 6001), margin=100, turn=90)),
                       ('over the edge', dict(crop=(10, 2000, 5001, 7400), margin=137, turn=-90)),
                       ('no turn', dict(crop=(901, 700, 3333, 5000), margin=0, turn=0))):
        S.frame = frame
        out = WORK / f'frame-{tag.replace(" ", "-")}.tiff'
        out.unlink(missing_ok=True)
        got = read(quiet(develop, S, out=out)[0].file)
        (x, y, w, h), m = frame['crop'], frame['margin']
        want = [np.rot90(wide[y - m + pad:y + h + m + pad, x - m + pad + d:x + w + m + pad + d], -frame['turn'] // 90)
                for d in (0, 1)]
        same = got.shape == want[0].shape and int((got != want[0]).sum())
        points, right = 0, 0
        r = np.random.default_rng(1)
        while points < 200:
            i, j = int(r.integers(got.shape[1])), int(r.integers(got.shape[0]))
            u, v = S.where(out, i, j)
            if 0 <= u < S.size[0] and 0 <= v < S.size[1] and whole[v, u].any():
                points += 1
                right += np.array_equal(got[j, i], whole[v, u])
        report(f'1e {tag}', same == 0 and same is not False and right == points,
               f'{got.shape[1]} x {got.shape[0]}: {same} values differ; S.where is right at {right} of {points} places')
        report(f'1e {tag}, a frame one pixel aside must fail', not np.array_equal(got, want[1]), 'it differs')
    S.frame = None


# ---- 2: nothing bright is black ----

def blocks(v):
    h, w = (n // 16 * 16 for n in v.shape[:2])
    return np.concatenate([v[y:y + 1024][:h - y, :w].max(2).reshape(-1, 16, w // 16, 16).mean((1, 3)) for y in range(0, h, 1024)]) / 257


def check_2():
    for name in KNOWN['subjects']:
        S = opened(name)
        got, said = quiet(look, S, at='whole')
        recipe = dict(S.settings) | {'ground_key_seeded': True}
        recipe.pop('backdrop', None)
        shot = blocks(bare(S, f'shot-{name}', recipe))
        shown = blocks(develop(S).whole())
        lost = (shown <= 2) & (shot >= 32)
        report(f'2 {name}', not lost.any(),
               f'{int(lost.sum())} blocks of {int((shot >= 32).sum())} lit ones are black; the look '
               + ('says so' if 'BLACK WHERE' in said else 'says nothing'))
        if lost.any():
            np.save(WORK / f'lost-{name}.npy', lost)
        report(f'2 {name}, the look counts as this check does', ('BLACK WHERE' in said) == bool(lost.any()) and
               (not lost.any() or f' {int(lost.sum())} blocks' in said), said.strip().splitlines()[-2].strip()[:140])
    S = opened(KNOWN['scarab'])
    key = dict(develop(S).recipe()['backdrop'])
    key['threshold'] *= 8

    def square(p):
        a, (x, y) = p.light.copy(), p.at
        a[max(0, 4000 - y):max(0, 4160 - y), max(0, 3000 - x):max(0, 3160 - x)] = 0
        return a
    for tag, what in (('the threshold eight times higher', develop(S, {'backdrop': key, 'ground_key_seeded': True})), ('a square set to 0', square)):
        _, said = quiet(look, what, at='whole')
        line = next((s.strip() for s in said.splitlines() if 'BLACK WHERE' in s), 'nothing')
        report(f'2 {tag}: must be said', line != 'nothing', line)


# ---- 3 ----

def check_3b():
    S = opened(KNOWN['scarab'])
    folder = WORK / 'copies' / 'a-copy'
    folder.mkdir(parents=True, exist_ok=True)
    others = [m for m in S.renders if (m.parent / 'run.json').is_file()]
    one, two = (next(m for m in others if m.parent.name == n) for n in ('ring-floor', 'unset'))
    if not (folder / 'master.tiff').is_file():
        shutil.copyfile(one, folder / 'master.tiff')
    shutil.copyfile(two.parent / 'run.json', folder / 'run.json')
    S.entry['renders'] = [*S.entry['renders'], str(folder)]
    S.__init__(S.name, S.entry, S.author)
    r, said = quiet(renders, S)
    told = {q.name: q for q in r.rows}
    right = sum(q.made_with == json.loads((q.file.parent / 'run.json').read_text('utf-8'))['set'] for q in r.rows
                if q.file in others)
    unknown = [q.name for q in r.rows if q.made_with is None]
    bare_ones = [m for m in S.renders if not (m.parent / 'run.json').is_file()]
    report('3b', len(r.rows) == len(S.renders) and right == len(others) and len(unknown) == len(bare_ones) + 1
           and said.count('MADE HOW: UNKNOWN') == len(unknown),
           f'{len(r.rows)} of {len(S.renders)} masters listed; {right} of {len(others)} with a note have their switches; UNKNOWN: '
           + ', '.join(unknown))
    c = told['a-copy']
    report('3b a copy with the note of other pixels', c.made_with is None and c.same_as is told['ring-floor'],
           f'made with {c.made_with}; the same pixels as {c.same_as and c.same_as.name}')
    report('3b what it would take', r.best.name == 'ring-floor-hits', r.best.name)
    print(said)


# ---- 4 ----

def check_4bc():
    S = opened(KNOWN['scarab'])
    first = bare(S, 'before-hunt')
    before = WORK / 'hunt-before.tiff'
    before.unlink(missing_ok=True)
    quiet(develop, S, out=before)
    h, _ = quiet(look, S, at='all', plant=24)
    s, said = quiet(h.score, [])
    report('4b an empty list', (s.found, s.planted, len(s.missed)) == (0, 24, 24), said.splitlines()[0])
    faults = hunting.key_for_checks(h)['faults']
    true = [(f['x'], f['y']) for f in faults]
    report('4b the true places', quiet(h.score, true)[0].found == 24, f'{quiet(h.score, true)[0].found} of 24')
    many = [(x + dx, y) for x, y in true[:1] for dx in (-40, -20, 0, 20, 40)]
    report('4b five calls at one fault', quiet(h.score, many)[0].found == 1, f'{quiet(h.score, many)[0].found} found')
    W, H = S.size
    r = np.random.default_rng(7)
    on = [quiet(h.score, [(int(r.integers(W)), int(r.integers(H))) for _ in range(24)]) for _ in range(20)]
    worst = max(q.found for q, _ in on)
    chance = float(on[0][1].split('have hit ')[1].split('.\n')[0])
    report('4b random places, twenty times', worst <= chance + 3, f'at most {worst} found, chance {chance}')
    after = WORK / 'hunt-after.tiff'
    after.unlink(missing_ok=True)
    quiet(develop, S, out=after)
    b, a = read(before), read(after)
    box = [np.s_[max(0, y - 60):y + 60, max(0, x - 60):x + 60] for x, y in true]
    differ = sum(int((a[q] != first[q]).any()) for q in box)
    report('4c the file after a hunt', before.read_bytes() == after.read_bytes() and differ == 0 and np.array_equal(b, first),
           f'the same bytes: {before.read_bytes() == after.read_bytes()}; {differ} of 24 places differ from the file before')
    copy = np.array(a)
    key = hunting.plant(copy, 24, seed=11)
    hits = sum(int((copy[max(0, f['y'] - 60):f['y'] + 60, max(0, f['x'] - 60):f['x'] + 60] != a[
        max(0, f['y'] - 60):f['y'] + 60, max(0, f['x'] - 60):f['x'] + 60]).any()) for f in key)
    report('4c a planted copy in its place must differ', hits == 24, f'at {hits} of 24 places')
    print('hunt', h.folder.name, h._views, 'views')


# ---- 5 ----

def check_5():
    S = opened(KNOWN['scarab'])
    row, _ = quiet(offer, S, [develop(S, {'shadows': 25}, name='open shadows'), deeper], ask='Which would you keep?', size=1600)
    words = 'C. The skin is deep, but the "face"\nis a little too dark — ändern?'
    quiet(row.read, words, by='Ada')
    code = ('import json, sys; sys.path.insert(0, sys.argv[1])\nfrom bench.photograph import home\nfrom bench.offer import rows\n'
            'from bench.photograph import Stack, read\n'
            'S = Stack(sys.argv[2], read(home() / "stacks.json")["stacks"][sys.argv[2]])\n'
            'q = rows(S)[-1]; print(json.dumps([q.answers, q.chosen]))')

    def elsewhere():
        p = subprocess.run([sys.executable, '-c', code, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'), S.name],
                           capture_output=True, check=True)
        return json.loads(p.stdout.decode().strip().splitlines()[-1])
    answers, chosen = elsewhere()
    report('5', (answers[0]['words'], answers[0]['by'], chosen) == (words, 'Ada', 'deeper'),
           f'another process reads {len(words)} characters word for word: {answers[0]["words"] == words}; by {answers[0]["by"]}; '
           f'it names {chosen}')
    quiet(row.read, 'none of them yet')
    answers, chosen = elsewhere()
    report('5 a second answer that names none', len(answers) == 2 and answers[0]['words'] == words and chosen is None,
           f'{len(answers)} answers kept, the first unchanged; chosen: {chosen}')
    sizes = {read(f).shape for f in row.files}
    report('5 one frame for all', len(sizes) == 1, str(sizes))
    quiet(asks, S)


if __name__ == '__main__':
    with pace.held('checks ' + ' '.join(sys.argv[1:])):         # one ticket for all that is named, not one a develop
        for name in sys.argv[1:]:
            globals()[f'check_{name}']()
