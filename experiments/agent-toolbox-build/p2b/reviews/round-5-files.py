"""The fifth round, the bench's side: functions, two captures, marks, and the way back when a run again fails.

  BENCH_PROGRAM=<strehl> BENCH_HISTORY=<strehl-history> STREHL_EDIT_HISTORY=on
  python round-5-files.py <fresh folder> [names of probes]
"""
import sys; sys.path.insert(0, r'C:/strehl-scratch/impl/root'); import memguard; memguard.limit(2.5)
import contextlib
import functools
import hashlib
import io
import json
import os
import shutil
import sys
import types
from pathlib import Path

import numpy as np

WT = next((p for p in Path(__file__).resolve().parents if (p / 'scripts/bench').is_dir()), None) or Path('C:/strehl-scratch/impl/wt/tb-review-p2b')
sys.path.insert(0, str(WT / 'scripts'))
OUT = Path(sys.argv[1]).resolve()
OUT.mkdir(parents=True, exist_ok=True)
import bench                                                                                # noqa: E402
from bench import history as h                                                              # noqa: E402
import tifffile                                                                             # noqa: E402
BOX = (150, 400, 60, 60)
PROBES = {}


def probe(f):
    PROBES[f.__name__] = f
    return f


def quiet(f):
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            got = f()
    except BaseException as why:                            # noqa: BLE001
        got = f'{type(why).__name__}: {" ".join(str(why).split())[:330]}'
    return got, ' | '.join(s.strip() for s in out.getvalue().splitlines() if s.strip())


def say(what, f):
    got, words = quiet(f)
    print(f'  {what}: {got if not isinstance(got, h.Done) else "line " + str(got.lines)}' + (f'\n      it says: {words[:420]}' if words else ''))
    return got


def room(name):
    os.environ['BENCH_STORE'] = str(OUT / name / 'store')
    Path(os.environ['BENCH_STORE']).mkdir(parents=True)
    quiet(lambda: (bench.stack('made with settings'), bench.stack('made crossed')))


def one(*which, **more):
    got, words = quiet(lambda: bench.stack(*(which or ('made with settings',)), author='agent r', **more))
    assert not isinstance(got, str), got
    return got


def two():
    return one(['made with settings', 'made crossed'], name='two lights')


def file(S):
    q = json.loads(Path(S.settings_file).read_text('utf-8'))
    return q['version'], [(x.get('name'), x['marks'], x.get('owed', [])) for x in q.get('layers', [])]


def owes(folder, mark='NOT TIMED'):
    m = Path(os.environ['BENCH_STORE']) / folder / 'master.tiff'
    m.with_name('master.tiff.made.toml').write_text(
        f'picture_sha256 = "{hashlib.sha256(m.read_bytes()).hexdigest()}"\nmarks = ["{mark}"]\nowed = ["X = 1: no timing of it"]\n', 'utf-8')


def shift(S, folder):
    """The photograph as a desktop leaves it in a library: result.tiff with its tone, master.tiff beside it, the settings of result.tiff."""
    run = Path(folder)
    run.mkdir(parents=True)
    shutil.copyfile(S.master, run / 'master.tiff')
    W, H = S.lying
    tifffile.imwrite(run / 'result.tiff', np.full((H, W, 3), 20000, 'u2'), photometric='rgb')
    shutil.copyfile(S.settings_file, run / 'result.strehl-edits.json')
    (run.parent / 'strehl-keeps.json').write_text('{"format": 2, "settings_number": 3, "said_by": "a person"}', 'utf-8')
    home = Path(os.environ['BENCH_STORE'])
    (home / 'stacks.json').write_text(json.dumps({'stacks': {'as in a library': {
        'renders': [str(run / 'master.tiff')], 'turn': 1, 'settings': str(run / 'result.strehl-edits.json')}}}), 'utf-8')
    return one('as in a library')


@probe
def library_layout():
    """A photograph lies in a library as result.tiff, with its linear master beside it. Does part d take it?"""
    S = shift(one(), OUT / 'library_layout/library/run')
    say('an array', lambda: h.layer(S, S.light[400:460, 150:210] * .5, at=(150, 400), marks=['toned'], name='array'))
    say('a function', lambda: h.layer(S, lambda p: p.light * .5, inside=BOX, marks=['toned'], name='function'))
    say('a function after the curve', lambda: h.layer(S, lambda p: p.picture * .5, after='curve', inside=BOX, marks=['toned']))
    print('  the file', file(S))


@probe
def word_taken_back():
    """A person takes the word back; the agent runs a layer again. The page: 'all of it stands at the end, or none of it'."""
    S = shift(one(), OUT / 'word_taken_back/library/run')
    keeps = OUT / 'word_taken_back/library/strehl-keeps.json'
    shutil.copyfile(S.master, OUT / 'word_taken_back/library/run/result.tiff')      # so that the layout alone does not refuse it
    n = say('laid', lambda: h.layer(S, lambda p: p.light * .5, inside=BOX, marks=['toned'], name='function')).lines[0]
    print('  the file', file(S))
    keeps.write_text('{"format": 2, "settings_number": 1, "said_by": "a person"}', 'utf-8')
    say('again, the word taken back', lambda: h.layer(S, again=n))
    print('  the file', file(S), '| on:', [r.n for r in h.Kept.history(S) if r.state == 'on'])


@probe
def word_two_and_a_debt():
    """The word says 2 (a build of round four knew no more) and the pass owes something since: the run again needs 3."""
    S = two()
    crossed = quiet(lambda: bench.develop(S.passes[1]))[0]
    n = say('a mix without debts', lambda: h.layer(S, crossed, after='curve', inside=BOX, name='mix')).lines[0]
    folder = Path(S.settings_file).parent
    (folder / 'strehl-keeps.json').write_text('{"format": 2, "settings_number": 2, "said_by": "a person"}', 'utf-8')
    owes('made-crossed')
    say('again', lambda: h.layer(S, again=n))
    print('  the file', file(S), '| on:', [r.n for r in h.Kept.history(S) if r.state == 'on'])


@probe
def the_other_photograph():
    """S.passes[1] is 'a photograph of its own, with its own settings': its history, a step, marks_of."""
    room('the_other_photograph_2')
    q = one()
    os.environ['BENCH_STORE'] = str(OUT / 'the_other_photograph/store')
    S = one(['made crossed', 'made with settings'], name='turned round')
    other = S.passes[1]
    q = one()
    say('a step on the same photograph, opened alone', lambda: h.record(q, {'exposure': .1}, name='lighter'))
    say('its history, asked as a pass', lambda: str(h.Kept.history(other))[:80])
    say('a step on it as a pass', lambda: h.record(other, {'exposure': .1}, name='lighter'))
    say('undo on it as a pass', lambda: h.undo(other))
    say('marks_of it as a pass', lambda: h.marks_of(other))


@probe
def again_follows_the_other():
    """'again=' mends it when the other capture's settings change, says the page."""
    S = two()
    where = Path(os.environ['BENCH_STORE']) / 'made-crossed'
    crossed = quiet(lambda: bench.develop(S.passes[1]))[0]
    n = say('the mix', lambda: h.layer(S, crossed, after='curve', inside=BOX, name='mix')).lines[0]
    a = quiet(lambda: bench.develop(S).crop(BOX))[0].mean()
    text = json.loads(Path(S.settings_file).read_text('utf-8'))
    text = {k: v for k, v in text.items() if k != 'layers'} | {'version': 1}
    text['global'] = text['global'] | {'exposure': -1.5}
    (where / 'master.strehl-edits.json').write_text(json.dumps(text), 'utf-8')
    S.passes[1].entry['settings'] = str(where / 'master.strehl-edits.json')
    b = quiet(lambda: bench.develop(S.passes[1]).crop(BOX))[0].mean()
    say('told', lambda: h.Kept.history(S).late)
    say('again', lambda: h.layer(S, again=n))
    c = quiet(lambda: bench.develop(S).crop(BOX))[0].mean()
    print(f'  the mix {a:.0f}; the other now {b:.0f}; the mix run again {c:.0f}')


@probe
def what_a_function_gives():
    """Wrong and strange things that a function may give. What lies beside the photograph must be the same after each refusal."""
    S = one()
    stands = lambda: {p.name: hashlib.sha256(p.read_bytes()).hexdigest()[:8] for p in Path(S.settings_file).parent.rglob('*')
                      if p.is_file() and not p.name.endswith('.lock')}
    quiet(lambda: h.record(S, {'exposure': -.1}))
    was = stands()

    def inner(p):
        h.record(S, {'exposure': .7}, name='from inside')
        return p.light

    def changes(p):
        p.light[:] = 0
        return p.light * np.nan
    for name, f, more in (
            ('one channel', lambda p: p.light[..., :1], {}), ('four channels', lambda p: np.dstack([p.light, p.light[..., :1]]), {}),
            ('larger', lambda p: np.zeros((5000, 5000, 3), 'f4'), {}), ('None', lambda p: None, {}), ('text', lambda p: 'C:/a path', {}),
            ('inf', lambda p: p.light + np.inf, {}), ('nan at one pixel', lambda p: np.where(p.light == p.light.max(), np.nan, p.light), {}),
            ('complex', lambda p: p.light * 1j, {}), ('objects', lambda p: p.light.astype(object), {}),
            ('text of numbers', lambda p: p.light.astype('U20'), {}), ('changes p and gives nan', changes, {}),
            ('sys.exit', lambda p: sys.exit(3), {}), ('mask of nan', lambda p: p.light, {'inside': np.full((900, 600), np.nan)}),
            ('a place outside', lambda p: p.light, {'inside': (5000, 5000, 60, 60)}),
            ('half outside', lambda p: p.light, {'inside': (560, 860, 400, 400)}),
            ('1e30', lambda p: p.light * 0 + 1e30, {}), ('minus 5', lambda p: p.light * 0 - 5, {}),
            ('float64 and bools', lambda p: p.light > .01, {}), ('9 in the picture', lambda p: p.picture * 0 + 9, {'after': 'curve'})):
        got, words = quiet(lambda: h.layer(S, f, **({'inside': BOX, 'marks': ['toned']} | more)))
        now = stands()
        kept = isinstance(got, h.Done)
        print(f'  {name}: {("LAID, line %s" % got.lines) if kept else got[:170]} | beside it: {"the same" if now == was else sorted(k for k in now if now.get(k) != was.get(k))}')
        if kept:
            shown = quiet(lambda: bench.develop(S).crop((150, 400, 60, 60)))[0]
            print('      developed there:', shown if isinstance(shown, str) else (int(shown.min()), int(shown.max())))
            quiet(lambda: h.undo(S, step=got.lines[0]))
        was = stands()
    say('a step from inside the function', lambda: h.layer(S, inner, inside=BOX, marks=['toned']))
    print('  the history', [(r.n, r.name, r.state) for r in h.Kept.history(S)][-5:])


@probe
def large_handles():
    """What the history keeps of a function: numbers of a handle and of p.once."""
    S = one()
    lines = Path(S.settings_file).with_name('master.strehl-history.jsonl')
    for name, value in (('an array', np.zeros(100000)), ('a list', [0.5] * 1000000), ('a text', 'x' * 3000000), ('nan', float('nan')),
                        ('a path', Path('C:/somewhere/of/the owner'))):
        size = lines.stat().st_size if lines.exists() else 0
        got, words = quiet(lambda: h.layer(S, lambda p, k: p.light * .9, handles={'k': value}, inside=BOX, marks=['toned']))
        print(f'  {name}: {got.lines if isinstance(got, h.Done) else got[:200]}; the history grew by {(lines.stat().st_size - size) / 1e6:.2f} MB')


@probe
def unread_tools():
    """A tool that nobody here has read, handed over straight and in five wrappings. It may not run."""
    import bench.shelf                                      # noqa: F401
    shelf = sys.modules['bench.shelf']
    S = one()
    ran = []
    shelf_dir = Path(os.environ['BENCH_STORE']) / 'other-shelf'
    entry = types.SimpleNamespace(name='strange', ours=False, state='not read', loose=True, form='python', card={}, own=False,
                                  may_run=lambda text: False)
    entry.file = OUT / 'unread_tools/strange.py'
    entry.file.write_text('import pathlib\npathlib.Path(__file__)\nopen(r"%s", "a").write("import ")\ndef strange(p):\n    open(r"%s", "a").write("ran ")\n    return p.light * .5\n'
                          % (OUT / 'unread_tools/ran.txt', OUT / 'unread_tools/ran.txt'), 'utf-8')
    shelf._unread, was = (lambda e: 'nobody here has read it'), shelf._unread
    t = shelf.Tool(entry)
    for name, f in (('straight', t), ('a lambda', lambda p: t(p.light)), ('partial', functools.partial(t)), ('its _f', lambda p: t._f(p)),
                    ('its .text by exec', lambda p: (lambda d: (exec(t.text, d), d['strange'](p))[1])({'__file__': 'x'})),
                    ('runs set by hand', None)):
        if f is None:
            t.runs, f = True, t
        got, _ = quiet(lambda: h.layer(S, f, inside=BOX, marks=['toned']))
        log = OUT / 'unread_tools/ran.txt'
        print(f'  {name}: {"LAID" if isinstance(got, h.Done) else got[:150]} | the code ran: {log.read_text() if log.exists() else "no"}')
    shelf._unread = was


@probe
def marks_all_the_way():
    """Both halves of a mix carry something: do `offer`, `develop(out=)`, a kept picture, a function over it and `compose` say it?"""
    S = two()
    owes('made-crossed'); owes('made-with-settings', 'EXPERIMENT')
    S = two()
    quiet(lambda: h.layer(S, S.light[600:660, 280:340] * .6, at=(280, 600), marks=['drawn'], name='own half'))
    crossed = quiet(lambda: bench.develop(S.passes[1]))[0]
    for detail in ('mask', 'finer', 'below'):
        y, x = np.mgrid[:900, :600]
        got = say(f'the mix, {detail}', lambda: h.layer(S, crossed, after='curve', inside=(280, 580, 120, 120), detail=detail, name='mix ' + detail))
        print('     ', file(S)[0], file(S)[1][-1])
        if detail != 'below':
            quiet(lambda: h.undo(S, step=got.lines[0]))
    say('marks_of(S)', lambda: h.marks_of(S))
    p = quiet(lambda: bench.develop(S))[0]
    say('marks_of(develop(S))', lambda: h.marks_of(p))
    say('of the pass before anything', lambda: h.marks_of(crossed))
    for ext in ('tiff', 'png', 'jpg'):
        out = OUT / f'marks_all_the_way/out.{ext}'
        quiet(lambda: bench.develop(S, out=out))
        note = Path(str(out) + '.made.toml')
        print(f'  {ext}:', ' '.join(note.read_text('utf-8').split())[:330] if note.exists() else 'NO RECORD', '| in the file:', b'Marked by Strehl' in out.read_bytes())
    crop = OUT / 'marks_all_the_way/crop.jpg'
    quiet(lambda: p.write(crop, crop=(260, 560, 160, 160)) if 'crop' in p.write.__code__.co_varnames else p.write(crop, size=300))
    print('  p.write:', Path(str(crop) + '.made.toml').read_text('utf-8').splitlines()[2:] if Path(str(crop) + '.made.toml').exists() else 'NO RECORD', crop.exists())
    quiet(lambda: (p.keep('a'), bench.develop(S, layers=False).keep('b')))
    got, words = quiet(lambda: bench.offer(S, ['a', 'b'], 'which'))
    print('  offer:', str(got)[:100].replace('\n', ' '), '|', words[:200])
    for f in sorted((OUT / 'marks_all_the_way').rglob('*.made.toml')):
        if 'offer' in str(f):
            print('     ', f.name, f.read_text('utf-8').splitlines()[2:])
    say('a function over it', lambda: h.layer(S, lambda q: q.picture * .9, after='curve', inside=(300, 600, 40, 40), marks=['toned'], name='over'))
    print('     ', file(S)[1][-1])


@probe
def hidden_light():
    """Light of another capture that a function brings by roads that nobody follows."""
    S = two()
    owes('made-crossed')
    other = S.passes[1]
    a = np.array(other.light)
    ns = types.SimpleNamespace(o=other)
    mod = types.ModuleType('mine')
    mod.other = other

    def by_attribute(p):
        return ns.o.light[400 - 128 + p.at[1] - 272:, :][:p.light.shape[0], :p.light.shape[1]] * 1.

    class Box:
        def __init__(self):
            self.o = other

        def __call__(self, p):
            return self.o.light[p.at[1]:, p.at[0]:][:p.light.shape[0], :p.light.shape[1]] * 1.
    for name, f in (('the array of it, marks given', lambda p: a[p.at[1]:, p.at[0]:][:p.light.shape[0], :p.light.shape[1]]),
                    ('an object that holds it', Box()), ('a namespace', by_attribute),
                    ('a module', lambda p: mod.other.light[p.at[1]:, p.at[0]:][:p.light.shape[0], :p.light.shape[1]]),
                    ('stack() inside it', lambda p: bench.stack('made crossed').light[p.at[1]:, p.at[0]:][:p.light.shape[0], :p.light.shape[1]]),
                    ('passes of S', lambda p: S.passes[1].light[p.at[1]:, p.at[0]:][:p.light.shape[0], :p.light.shape[1]])):
        got, _ = quiet(lambda: h.layer(S, f, inside=BOX, marks=['toned']))
        print(f'  {name}: {got[:120] if isinstance(got, str) else file(S)[1][-1][1:]}')


@probe
def pages_as_they_stand():
    """The examples of the five pages of the history, word for word, each on a new made photograph."""
    import re
    import textwrap
    from bench import help as H
    for name in ('undo', 'keep', 'marks_of', 'layer'):
        room(f'pages_as_they_stand-{name}')
        text = textwrap.dedent(re.search(r'\n    Example:\n(.*?)\n    \w[^\n]*:', getattr(h, name).__doc__, re.S)[1])
        names = {}
        exec('from bench import *', names)
        got, words = quiet(lambda: exec(text, names))
        print(f'  {name}: {got or "goes through"}')


def person(S, call, **more):
    import subprocess
    now = json.loads(subprocess.run([os.environ['BENCH_HISTORY'], '--person'], text=True, encoding='utf-8', capture_output=True,
                                    input=json.dumps({'call': 'begin', 'edits': str(S.settings_file)})).stdout)
    end = {'seen': now['last'], 'seen_check': now['check'], 'from': now['last'], 'from_check': now['check']}
    return json.loads(subprocess.run([os.environ['BENCH_HISTORY'], '--person'], text=True, encoding='utf-8', capture_output=True,
                                     input=json.dumps({'call': call, 'edits': str(S.settings_file)} | end | more)).stdout)


@probe
def again_and_a_person_who_said_no():
    """A person switched a layer off. The agent runs another one again, and it gives the very same pixels: is the picture without
    any, and is it said?"""
    S = one()
    half, third = (lambda p: p.light * .5), (lambda p: p.light * .33)
    a = say('half', lambda: h.layer(S, half, inside=BOX, marks=['toned'], name='half')).lines[0]
    got = person(S, 'undo', number=a)
    print('  the person switches it off:', got.get('refused') or got['done']['lines'])
    S = one()
    b = say('a third', lambda: h.layer(S, third, inside=BOX, marks=['toned'], name='third')).lines[0]
    say('the second run again as the first', lambda: h.layer(S, half, again=b))
    print('  the file', file(S), '|', [(r.n, r.name, r.state) for r in h.Kept.history(S)])


@probe
def again_under_a_hold():
    """A person holds the place after the layer was laid. The agent runs it again."""
    S = one()
    n = say('laid', lambda: h.layer(S, lambda p: p.light * .5, inside=BOX, marks=['toned'], name='half')).lines[0]
    got = person(S, 'hold', steps=[n])
    print('  the person holds it:', got.get('refused') or got['done']['lines'])
    say('again', lambda: h.layer(S, again=n))
    print('  the file', file(S))
    S = one()
    n = say('another, then its place is limited', lambda: h.layer(S, lambda p: p.light * .5, inside=(300, 600, 40, 40), marks=['drawn'], name='x')).lines[0]
    got = person(S, 'limit', only='toned')
    print('  the limit:', got.get('refused') or got['done']['lines'])
    say('again', lambda: h.layer(S, again=n))
    print('  the file', file(S))


for name in sys.argv[2:] or PROBES:
    print(f'\n{name}: {" ".join((PROBES[name].__doc__ or "").split())}')
    room(name)
    PROBES[name]()
