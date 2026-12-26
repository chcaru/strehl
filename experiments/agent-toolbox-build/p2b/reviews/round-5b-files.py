"""The second read of round 5: again= attacked from other sides, and what a debt can shed on its way.

  BENCH_PROGRAM=<strehl> BENCH_HISTORY=<strehl-history> STREHL_EDIT_HISTORY=on
  python round-5b-files.py <fresh folder> [names of probes]        (beside round-5-files.py, whose tools it takes)
"""
from pathlib import Path
__doc_tools = Path(__file__).with_name('round-5-files.py').read_text('utf-8')
exec(compile(__doc_tools[:__doc_tools.index('@probe\ndef library_layout')], 'round-5-files.py', 'exec'))
import time                                                                                # noqa: E402
from bench import overlay, place                                                           # noqa: E402
RULE = ['a merge by a rule, bounds c0ffee', 'not timed', 'not cleared']


def in_library(name):
    S = shift(one(), OUT / name / 'library/run')
    return S, OUT / name / 'library/strehl-keeps.json'


def word(keeps, n):
    keeps.write_text(json.dumps({'format': 2, 'settings_number': n, 'said_by': 'a person'}), 'utf-8')


def on(S):
    return [r.n for r in h.Kept.history(S, everything=True) if r.state == 'on']


def level(S, box=(160, 410, 30, 30)):
    return round(float(quiet(lambda: bench.develop(S))[0].crop(box).astype(float).mean()))


def ruled(k=.8):
    def f(p):
        return p.light * k
    f.marks = list(RULE)
    return f


def by_way(k=.8):
    """As a finished place says it: only while it runs."""
    def f(p):
        p._code.marks += [m for m in RULE if m not in p._code.marks]
        return p.light * k
    return f


LAID = []


@probe
def same_photograph_again():
    """A picture of the SAME photograph with another slider, laid over it, and run again after the photograph was made lighter."""
    for strength in (1.0, .5):
        room(f'same_photograph_{strength}')
        S = one()
        its = lambda: quiet(lambda: bench.develop(S, {'contrast': .5}))[0]
        n = say(f'laid, strength {strength}', lambda: h.layer(S, its(), after='curve', inside=BOX, strength=strength, marks=['toned'], name='harder')).lines[0]
        LAID.append(S._laid)
        print('  level', level(S))
        text = json.loads(Path(S.settings_file).read_text('utf-8'))          # as a window saves it, with the layer in it
        text['global']['exposure'] = .8
        Path(S.settings_file).write_text(json.dumps(text), 'utf-8')
        S = one()
        S._laid = LAID[-1]
        n = say('again', lambda: h.layer(S, again=n)).lines[0]
        print('  level', level(S), file(S))
        n = say('once more, nothing changed', lambda: h.layer(S, again=n)).lines[0]
        print('  level', level(S), file(S))
        h.undo(S, step=n)
        say('taken off and laid afresh', lambda: h.layer(S, its(), after='curve', inside=BOX, strength=strength, marks=['toned'], name='harder'))
        print('  level', level(S), file(S))


@probe
def small_box_of_a_large_picture():
    """Over 8 million pixels only the place is made. Here that border is put at 100,000. A picture from code that says its rule while it runs."""
    for where, large in (('small photograph', overlay.LARGE), ('as a large one', 100000)):
        room(f'small_box_{int(large)}')
        S = one()
        with_ = overlay.LARGE
        overlay.LARGE = large
        try:
            for name, f in (('says it on itself', ruled()), ('says it while it runs', by_way())):
                p = quiet(lambda: bench.develop(f))[0]
                got = say(f'{where}, {name}', lambda: h.layer(S, p, after='curve', inside=(150, 400, 20, 20), marks=['toned'], name=name))
                print('   the file', file(S), '| marks_of', list(h.marks_of(S)))
                h.undo(S)
                p = quiet(lambda: bench.develop(S.passes[0] if hasattr(S, 'passes') else S))[0]
                got = say(f'{where}, {name}, straight as a function', lambda: h.layer(S, f, inside=(150, 400, 20, 20), marks=['toned'], name=name))
                print('   the file', file(S))
                h.undo(S)
        finally:
            overlay.LARGE = with_


@probe
def small_box_seen_before():
    """The same small box of a large picture, whose place an earlier session has made: its code does not run now."""
    with_, overlay.LARGE = overlay.LARGE, 100000
    try:
        S = one()
        quiet(lambda: bench.develop(by_way()).crop((150, 400, 20, 20)))
        p = quiet(lambda: bench.develop(by_way()))[0]
        quiet(lambda: p.crop((150, 400, 20, 20)))
        print('  after its place was read, the picture says', p.code.marks)
        say('laid', lambda: h.layer(S, p, after='curve', inside=(150, 400, 20, 20), marks=['toned'], name='seen before'))
        print('  the file', file(S))
        out = OUT / 'small_box_seen_before/export.png'
        quiet(lambda: bench.develop(S, out=out))
        print('  its export says', list(h.marks_of(out)), h.marks_of(out).unknown)
    finally:
        overlay.LARGE = with_


@probe
def a_function_reads_a_debt():
    """A function that takes its light from a picture: one of a merge by a rule, and one with an owing layer in it."""
    S = one()
    crop = lambda pic: lambda p: np.float32(pic.crop((*p.at, *p.picture.shape[1::-1]))) / 65535
    pic = quiet(lambda: bench.develop(ruled(.5)))[0]
    say('of a picture made by a rule', lambda: h.layer(S, crop(pic), after='curve', inside=BOX, marks=['toned'], name='reads a rule'))
    print('  the file', file(S), '| marks_of', list(h.marks_of(S)))
    out = OUT / 'a_function_reads_a_debt/rule.png'
    quiet(lambda: bench.develop(S, out=out))
    print('  its export says', list(h.marks_of(out)))
    n = quiet(lambda: h.layer(S, ruled(.5), inside=BOX, marks=['drawn'], name='owing'))[0].lines[0]
    pic = quiet(lambda: (lambda q: (q.whole(), q)[1])(bench.develop(S)))[0]
    kept = quiet(lambda: bench.develop(S, name='with the owing layer'))[0]
    h.undo(S, step=n)
    say('of a picture with an owing layer in it', lambda: h.layer(S, crop(pic), after='curve', inside=BOX, marks=['toned'], name='reads a debt'))
    print('  the file', file(S), '| marks_of', list(h.marks_of(S)))
    h.undo(S)
    say('the same picture laid straight', lambda: h.layer(S, pic, after='curve', inside=BOX, marks=['toned'], name='laid'))
    print('  the file', file(S), '| marks_of', list(h.marks_of(S)))
    h.undo(S)
    quiet(lambda: bench.develop(lambda p: p.picture * .9, after='curve', name='plain code'))


@probe
def kept_and_offered():
    """Code over a layer with a debt, kept, opened by another session: every file that comes of it."""
    S = one()
    say('an owing layer', lambda: h.layer(S, ruled(.5), inside=BOX, marks=['drawn'], name='owing'))
    quiet(lambda: bench.develop(lambda p: p.picture * .9, after='curve', name='after'))
    quiet(lambda: bench.develop(lambda p: p.light * .9, name='before'))
    quiet(lambda: bench.develop(ruled(.7), name='by a rule'))
    S = one()
    here = OUT / 'kept_and_offered'
    for name in ('after', 'before', 'by a rule'):
        kept = quiet(lambda: bench.develop(S, version=name))[0]
        print(f'  {name}: {type(kept).__name__}', list(h.marks_of(kept)))
        for more in ({'out': here / f'{name}.tiff'}, {'out': here / f'{name}.jpg', 'size': 300}, {'out': here / f'{name}.png', 'frame': (100, 350, 200, 200)}):
            got, words = quiet(lambda: bench.develop(kept, **more))
            f = more['out']
            print(f'    {f.name} {sorted(set(more) - {"out"})}:', list(h.marks_of(f)) if f.is_file() else got, '| owed', len(h.marks_of(f).owed) if f.is_file() else '')
    S.frame = {'crop': (100, 350, 200, 200), 'turn': 3}
    for blind in (False, True):
        row, words = quiet(lambda: bench.offer(S, ['plain', 'after', 'before', 'by a rule'], 'Which?', blind=blind))
        if isinstance(row, str):
            print('  offer', row)
            continue
        for f in row.files:
            print(f'    offer, blind {blind}, turned frame: {Path(f).name}:', sorted(h.marks_of(f)))
    row, words = quiet(lambda: bench.offer(S, ['plain', 'after'], 'Which?', out=here / 'page.html'))
    print('  the page', row if isinstance(row, str) else 'names not timed: %s' % ('not timed' in (here / 'page.html').read_text('utf-8').lower()))


@probe
def the_masters_own_debt():
    """The photograph's own render owes a check. Code before and after the curve, kept, exported."""
    owes('made-with-settings')
    S = one()
    print('  the plain picture', list(h.marks_of(quiet(lambda: bench.develop(S))[0])))
    here = OUT / 'the_masters_own_debt'
    for name, f, more in (('no code', None, {}), ('before', lambda p: p.light * .9, {}), ('after', lambda p: p.picture * .9, {'after': 'curve'})):
        p = quiet(lambda: bench.develop(f, name=name, **more) if f else bench.develop(S))[0]
        quiet(lambda: bench.develop(p, out=here / f'{name}.tiff'))
        print(f'  {name}: the picture {list(h.marks_of(p))}, its file {list(h.marks_of(here / f"{name}.tiff"))} {h.marks_of(here / f"{name}.tiff").unknown}')
        if f:
            kept = bench.develop(one(), version=name)
            quiet(lambda: bench.develop(kept, out=here / f'{name}-kept.tiff'))
            print(f'  {name}, kept: {list(h.marks_of(kept))}, its file {list(h.marks_of(here / f"{name}-kept.tiff"))} {h.marks_of(here / f"{name}-kept.tiff").unknown}')


def SAID(f):
    try:
        f()
        return 'no error'
    except Exception as why:                                # noqa: BLE001
        return f'{type(why).__name__}: {why}'


def between(when, does):
    """`does` runs just before the undo of number `when` that again= makes."""
    real, count = h.undo, [0]

    def undo(S, **more):
        count[0] += 1
        if count[0] == when:
            does()
        return real(S, **more)
    h.undo = undo
    return lambda: setattr(h, 'undo', real)


@probe
def again_and_the_word_goes_between():
    """The word is taken back after the library was asked, before the old layer goes off; then between two of them."""
    for when in (1, 2):
        room(f'again_between_{when}')
        S, keeps = in_library(f'again_between_{when}')
        a = h_layer(S, .5, 'below')
        b = h_layer(S, .9, 'above')
        back = between(when, lambda: word(keeps, 1))
        try:
            print(f'  word gone before undo {when}:', ' '.join(SAID(lambda: h.layer(S, again=a)).split())[-900:])
        finally:
            back()
        print('  the file', file(S), '| on', on(S))
        word(keeps, 3)
        got, _ = quiet(lambda: h.Kept.history(S, everything=True))
        for r in [r for r in got if r.act == 'undo' and r.state == 'on'][::-1]:
            quiet(lambda: h.undo(S, step=r.n))
        print('  the word given again, the undos undone:', file(S), '| on', on(S))


def h_layer(S, k, name, box=BOX, **more):
    return quiet(lambda: h.layer(S, lambda p: p.light * k, inside=box, marks=['toned'], name=name, **more))[0].lines[0]


@probe
def again_and_a_second_writer():
    """Another agent writes between the question and the undo, or between the undo and the new layer."""
    for what in ('takes the same layer off', 'lays one over it', 'moves a slider', 'a person holds it'):
        for when in ('before the undo', 'after the undo'):
            home = f'writer_{abs(hash((what, when))) % 10 ** 6}'
            room(home)
            S, keeps = in_library(home)
            n = h_layer(S, .5, 'mine')

            def other():
                T = one('as in a library')
                if what.startswith('takes'):
                    print('     the other:', quiet(lambda: h.undo(T, step=n))[0])
                elif what.startswith('lays'):
                    print('     the other: laid', quiet(lambda: h.layer(T, lambda p: p.light * .7, inside=BOX, marks=['drawn'], name='theirs'))[0])
                elif what.startswith('moves'):
                    print('     the other:', quiet(lambda: h.record(T, {'exposure': .2}))[0])
                else:
                    ask = {'call': 'hold', 'edits': str(S.settings_file), 'steps': [n]}
                    print('     the person:', person(T, 'hold', steps=[n]).get('refused') or 'holds')
            real_undo, real_lay = h.undo, h._lay
            busy = [False]

            def undo(S_, **more):
                if when.startswith('before') and not busy[0]:
                    busy[0] = True
                    h.undo, h._lay = real_undo, real_lay
                    other()
                return real_undo(S_, **more)

            def lay(*given):
                if when.startswith('after') and not busy[0]:
                    busy[0] = True
                    h.undo, h._lay = real_undo, real_lay
                    other()
                return real_lay(*given)
            h.undo, h._lay = undo, lay
            print(f'  {what}, {when}')
            quietly = quiet(lambda: h.layer(S, again=n))
            h.undo, h._lay = real_undo, real_lay
            print('     ', str(quietly[0])[:300].replace('\n', ' '), '|', quietly[1][:330])
            print('      the file', file(S), '| on', on(S))


def person(S, call, **more):
    import subprocess
    env = os.environ | {'STREHL_EDIT_HISTORY': 'on'}
    ask = {'call': 'begin', 'edits': str(S.settings_file)}
    run = lambda q: json.loads(subprocess.run([os.environ['BENCH_HISTORY'], '--person'], input=json.dumps(q), text=True, encoding='utf-8', env=env, capture_output=True).stdout)
    now = run(ask)
    return run({'call': call, 'edits': str(S.settings_file), 'seen': now.get('last'), 'seen_check': now.get('check'), **more})


@probe
def again_with_an_older_program():
    """BENCH_HISTORY of a build that has no question `may lay`."""
    S = one()
    n = h_layer(S, .5, 'mine')
    now = os.environ['BENCH_HISTORY']
    os.environ['BENCH_HISTORY'] = 'G:/strehl-work/tb-review-p2b/prog5/strehl-history.exe'
    try:
        say('again', lambda: h.layer(S, again=n))
    finally:
        os.environ['BENCH_HISTORY'] = now
    print('  the file', file(S), '| on', on(S))


@probe
def again_is_stopped_by_hand():
    """Ctrl-C just after the undo was written, before its number was taken down."""
    S = one()
    n = h_layer(S, .5, 'mine')
    real = h.undo
    first = [True]

    def undo(S_, **more):
        got = real(S_, **more)
        if first[0]:
            first[0] = False
            raise KeyboardInterrupt('by hand')
        return got
    h.undo = undo
    try:
        say('again', lambda: h.layer(S, again=n))
    finally:
        h.undo = real
    print('  the file', file(S), '| on', on(S))


@probe
def history_with_the_setting_off():
    """S.history() where nothing is kept."""
    del os.environ['STREHL_EDIT_HISTORY']
    try:
        S = one()
        folder = Path(S.settings_file).parent
        before = sorted(p.name for p in folder.rglob('*'))
        say('S.history()', lambda: str(S.history())[:200])
        print('  new beside it:', sorted(set(p.name for p in folder.rglob('*')) - set(before)))
    finally:
        os.environ['STREHL_EDIT_HISTORY'] = 'on'


@probe
def what_objects_hold():
    """R6: objects that hold much, a module, the whole photograph, slots, a class's own attribute."""
    S = two()
    owes('made-crossed')
    other = S.passes[1]

    class Slots:
        __slots__ = ('o',)

    class OnTheClass:
        o = other
    s = Slots()
    s.o = other
    big = types.SimpleNamespace(np=np, d={i: types.SimpleNamespace(v=i) for i in range(100000)})
    deep = types.SimpleNamespace(a=types.SimpleNamespace(b=types.SimpleNamespace(c=types.SimpleNamespace(d=other))))
    ring = types.SimpleNamespace()
    ring.me, ring.o = ring, other
    take = lambda o, p: o.light[p.at[1]:p.at[1] + p.light.shape[0], p.at[0]:p.at[0] + p.light.shape[1]] * 1.0
    for name, f in (('slots', lambda p: take(s.o, p)), ('on the class', lambda p: take(OnTheClass.o, p)), ('four deep', lambda p: take(deep.a.b.c.d, p)),
                    ('a ring', lambda p: take(ring.o, p)), ('large, holds nothing of the kind', lambda p: p.light * len(big.d) / 100000)):
        t = time.time()
        say(name, lambda: h.layer(S, f, inside=BOX, marks=['toned']))
        print('     ', file(S)[1][-1][1:] if file(S)[1] else None, 'long' if time.time() - t > 20 else '')
        quiet(lambda: h.undo(S))


@probe
def functions_inside():
    """Two functions that differ only inside an inner one, or in what it takes from around it, are two."""
    def make(k):
        def outer(p):
            return p * sum((lambda q: q * k)(1) for _ in range(1))
        return outer

    def one_(p):
        return p * (lambda: 2)()

    def two_(p):
        return p * (lambda: 3)()
    two_.__name__ = 'one_'
    print('  a constant inside:', place.identity(one_) != place.identity(two_), '| a value from around:', place.identity(make(1)) != place.identity(make(2)),
          '| the same twice:', place.identity(make(1)) == place.identity(make(1)))


for name in sys.argv[2:] or PROBES:
    print(f'\n{name}: {" ".join((PROBES[name].__doc__ or "").split())}')
    room(name)
    try:
        PROBES[name]()
    except BaseException as why:                            # noqa: BLE001
        import traceback
        print('  THE PROBE ENDED:', type(why).__name__, str(why)[:400], traceback.format_exc()[-500:])
