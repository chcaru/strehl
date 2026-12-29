"""Lines 7, 8 and 9 of lines.md: the mark on every road, what is written where, and a writing that is cut off. BENCH_STORE (a new empty folder) and
BENCH_PROGRAM set:

    python roads.py [OTHER SCRIPTS, the bench of the commit before this one]"""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

import cv2
import numpy as np

HERE = pathlib.Path(__file__).resolve()
SCRIPTS = str(HERE.parents[3] / 'scripts')
sys.path[:0] = [SCRIPTS, str(HERE.parent)]
SAYS = 'arrays, not a camera'
STORE = pathlib.Path(os.environ.get('BENCH_STORE', '.'))


RULE = '''fn bounds(h: Here) -> vec2f {
    return vec2f(1.0, 1.0);
}'''


TRIAL = 'the mark is looked for; nothing beside the mask can be compared in these'


def on_black(b):
    """Nine planes of a disc with glints on black: the study wants a dark ground."""
    lot = np.random.default_rng(3)
    y, x = np.mgrid[:800, :1000]
    body = ((x - 500) / 330) ** 2 + ((y - 400) / 230) ** 2 < 1
    light = np.zeros((800, 1000, 3), np.float32)
    skin = cv2.GaussianBlur(lot.standard_normal(body.shape).astype(np.float32), (0, 0), 1.5)
    light[body] = (2500 * (1 + .15 * skin / skin.std()))[body][:, None] * np.float32([.8, 1, .7])
    for px, py in zip(lot.integers(250, 750, 300), lot.integers(250, 550, 300)):
        if body[py, px]:
            cv2.circle(light, (int(px), int(py)), 2, (13000, 14000, 12500), -1)
    planes = [np.clip(cv2.GaussianBlur(light, (0, 0), .1 + abs(k - 4)) + lot.standard_normal(light.shape, np.float32) * np.sqrt(.4 * light + 2), 0, None) for k in range(9)]
    return b.stack_from(planes, white=14848, noise=(.4, 1.4), what='a disc on black')


def small(n=8, seed=5, high=400, wide=480):
    """A few textures on even ground, each sharp in a plane of its own."""
    import scene as S
    lot = np.random.default_rng(seed)
    out = []
    for k in range(n):
        light = np.ones((high, wide, 3), np.float32)
        for t, (x, y, sharp) in enumerate([(20, 20, 2), (200, 20, 4), (20, 200, 5), (200, 200, 3)]):
            light[y:y + 160, x:x + 160] += S.soft(S._texture(seed * 100 + t), 1.2 * abs(k - sharp))[..., None]
        out.append(S.noisy(light * np.float32(S.GROUND), lot))
    return out


def has(text):
    return SAYS in ' '.join(str(text).split()).lower()


def line_7(other):
    import bench as b
    from bench.renders import Row
    rows = []

    def road(name, f, want=True):
        """Walk one road. f gives words, or a list of words of which each must have the mark; or a refusal, which counts where want is 'refused'."""
        try:
            got = f()
            texts = got if isinstance(got, list) else [got]
            bad = [t for t in texts if has(t) != (want is True)]
            good = want in (True, False) and not bad and bool(texts)
            told = '' if good else ' | '.join(' '.join(str(t).split())[:200] for t in bad)
        except Exception as e:
            good, told = want == 'refused', f'{type(e).__name__}: {" ".join(str(e).split())[:230]}'
            if want != 'refused':
                told += ' ' + ' / '.join(traceback.format_exc().splitlines()[-6:-1])
        rows.append(good)
        print(f'  {"passed" if good else "NOT MET"}  {name}' + (f': {told}' if told else ''), flush=True)

    lasting = pathlib.Path(tempfile.mkdtemp(prefix='roads-', dir=STORE))
    planes = small()
    w = b.stack_from(planes, white=14848, noise=(.404, 1.334), what='textures that a program drew')
    v = b.stack_from(small(seed=6), white=14848, noise=(.404, 1.334), what='other textures that a program drew')
    six = b.stack_from(planes[:6], white=14848, noise=(.404, 1.334), what='six of the planes')
    m = b.made_stack()
    camera = b.window(m.stack, at=m.places['pit'], size=200, store=m.store)
    print('LINE 7. The mark on every road')
    new = 'import sys; sys.path.insert(0, sys.argv[1]); import bench; w = bench.window(sys.argv[2], **eval(sys.argv[3])); print(w); print(w.marks)'

    def anew(where, **k):
        done = subprocess.run([sys.executable, '-c', new, SCRIPTS, str(where), repr(k)], capture_output=True, text=True, encoding='utf-8')
        return done.stdout or done.stderr[-300:]
    fold = b.fold(w)
    for name, of in {'the stack': w, 'the stack of six planes': six}.items():
        road(f'{name}: its print', lambda: repr(of))
        road(f'{name}: its head, under its fingerprint', lambda: json.loads((of.folder / 'window.json').read_text())['not_a_cameras']['says'])
        road(f'{name}: opened in a new process, whole and as a piece', lambda: [anew(of.folder), anew(of.folder, at=(100, 100), size=128)])
        road(f'{name}: wide, inner', lambda: [repr(of.wide), repr(of.inner), str(of.wide.marks), str(of.inner.marks)])
        road(f'{name}: fold, of some planes, under a switch, without the clamp', lambda: [repr(b.fold(of)), repr(b.fold(of, planes=[2, 3, 4])), repr(b.fold(of, {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'})), repr(b.fold(of, without='clamp'))])
        road(f'{name}: fold with inside=, with a rule', lambda: [repr(b.fold(of, inside=(100, 100, 40))), repr(b.fold(of, rule=RULE))])
        road(f'{name}: arms, replay, by_size', lambda: [repr(b.arms(of, {'today': {}, 'three': {'planes': [2, 3, 4]}})['three']), b.arms(of, {'today': {}, 'three': {'planes': [2, 3, 4]}})['three']._source, b.replay(of)._source])
        copy = lasting / f'copy-{len(of.frames)}' / 'elsewhere'
        shutil.copytree(of.folder, copy)
        road(f'{name}: a copy in another place', lambda: anew(copy, store=str(lasting)))
    road('six planes: finish, finish with a light, stack: refused', lambda: b.finish(six), 'refused')
    road('six planes: finish(w, light=)', lambda: b.finish(six, light=six.whole), 'refused')
    road('six planes: stack', lambda: b.stack(six.folder), 'refused')
    road('a: finish(w), with its own light, with an array: the mark first', lambda: [b.finish(w).marks[0], b.finish(w, light=w.whole).marks[0], b.finish(w, light=np.array(w.whole)).marks[0]])
    road('finish: of a fold, and its print', lambda: [str(b.finish(w, light=fold).marks), repr(b.finish(w))])
    S = b.stack(w.folder)
    road('the photograph: its print, the row of its master', lambda: [repr(S), str(Row(S.master, S).marks)])
    note = lambda p: [q.read_text('utf-8') for q in pathlib.Path(p).parent.glob(pathlib.Path(p).name + '*') if q.suffix in ('.json', '.toml', '.txt')]
    wrote = {}

    def written(name, **k):
        wrote[name] = b.develop(S, {'exposure': .3}, out=lasting / f'{name}.tiff', **k)
        return note(wrote[name].file) or ['nothing lies beside it']
    road('develop: the record beside the file', lambda: written('whole'))
    road('develop: made smaller', lambda: written('smaller', size=300))
    road('look: what it says of its sides', lambda: str(b.look(S, at=(100, 100), size=128).said) + repr(b.look(S, at=(100, 100), size=128)))
    road('sheet: its foot', lambda: repr(b.sheet(lasting / 'sheet.png', {'one plane': 'sharp', 'the merge': fold}, [('a place', (100, 100))], w=w)) + str(b.sheet(lasting / 'sheet-2.png', {'the merge': fold}, [('a place', (100, 100))], w=w).said))

    def page():
        with b.compose(S, 'plate', page=(80, 80)) as c:
            c.pane('beetle', S, box=(10, 10, 60, 60))
        return note(c.write(lasting / 'plate.png')) + [repr(c)]
    road('compose: a page', page)

    def offered():
        b.develop(S, {'exposure': .5}, name='bright')
        row = b.offer(S, ['plain', 'bright'], ask='Which?')
        return [repr(row)]
    road('offer: its row', offered)
    def studied():
        made = b.studies('silver-under-ink', on=b.stack(on_black(b).folder))
        return [repr(made), (made.folder / 'made.json').read_text('utf-8')]
    road('a study: what has to stand under it, and its note', studied)
    bare = lasting / 'moved.tiff'
    shutil.copyfile(w.folder / 'not-a-cameras.tiff', bare)
    road('its master alone, without its record: what the picture itself says', lambda: [b.stack(bare).description, repr(b.stack(bare))])
    import tifffile
    nobodys = lasting / 'nobodys.tiff'                                    # stands for a camera's master of the same picture: it says nothing of arrays
    shutil.copyfile(S.master, nobodys)
    with tifffile.TiffFile(nobodys, mode='r+b') as t:
        tag = t.pages[0].tags['ImageDescription']
        tag.overwrite(tag.value.replace(" Planes from arrays, not a camera's.", ''))
    note_ = pathlib.Path(f'{S.master}.made.toml').read_text('utf-8')
    note_ = re.sub('^marks = .*$', 'marks = []', note_, flags=re.M).replace(hashlib.sha256(S.master.read_bytes()).hexdigest(), hashlib.sha256(nobodys.read_bytes()).hexdigest())
    pathlib.Path(f'{nobodys}.made.toml').write_text(note_.replace('not-a-cameras.tiff', 'nobodys.tiff'), 'utf-8')
    b.stack(nobodys).turn = 0                                              # it stands as the other does
    road('the master that stands for a camera\'s has no mark', lambda: repr(b.stack(nobodys)), False)
    half = np.zeros((400, 480), np.float32)
    half[100:300, 100:300] = 1
    road('mix with it, both ways round', lambda: [' '.join(note(b.mix(nobodys, S.master, half, lasting / 'mix', trial=TRIAL).file)), ' '.join(note(b.mix(S.master, nobodys, half, lasting / 'mix-2', trial=TRIAL).file))])
    def read():
        deck = b.judge(lasting / 'deck', {'a': fold, 'b': b.fold(w, planes=[2, 3, 4])}, shots=w)
        return [repr(deck.read({n: 'alike' for n in range(1, deck.cards + 1)}, by='nobody: the mark is looked for'))]
    road("the blind judge's key, by what it says once it is read", read)
    road('a row of the shelf', lambda: ['it names a kind of subject in the words of a person, and no photograph: nothing in it can say this'])
    road('keep_recipe: refused, and nothing is written into the stack', lambda: b.keep_recipe(w.folder, 'a-try', what='a try'), 'refused')
    road('d: the merge of one as the light of another', lambda: b.finish(v, light=fold), 'refused')
    for name, call in {'peek': lambda: b.peek(w.folder), 'lost, shots=True': lambda: b.lost(w, (100, 100), size=96, shots=True), 'sharpest': lambda: b.sharpest(w, at=(100, 100), into=fold), 'remake': lambda: b.remake(w.folder),
                       'price': lambda: b.price(w, fold, {'three': b.fold(w, planes=[2, 3, 4])}), 'nearer': lambda: b.nearer(fold, fold, fold, shots=w),
                       'fallen': lambda: b.fallen(fold, fold, shots=w), 'windows': lambda: b.windows(S), 'first_look': lambda: b.first_look(S.master), 'lies_on': lambda: b.lies_on(S.master, S.master), 'drawing': lambda: b.drawing(w, {'a': fold}),
                       'texture': lambda: b.texture(w, (100, 100)), 'foreign': lambda: b.foreign(w, (100, 100)), 'refused': lambda: b.refused(w)}.items():
        try:
            said = ' '.join(repr(call()).split())
            print(f'  told    {name}: answers{", with the mark" if has(said) else ""}: {said[:160]}', flush=True)
        except Exception as e:
            print(f'  told    {name}: {type(e).__name__}: {" ".join(str(e).split())[:230]}' + ('' if 'None' not in str(e) else '   <- PYTHON SPEAKS OF None'), flush=True)
    road('must fail: the mark on a camera\'s window, its merge and its finish', lambda: [repr(camera), repr(b.fold(camera)), str(b.finish(camera).marks), repr(b.window(camera.folder))], False)

    def altered(change, seal=True):
        to = pathlib.Path(tempfile.mkdtemp(dir=lasting)) / 'altered'
        shutil.copytree(w.folder, to)
        about = json.loads((to / 'window.json').read_text())
        change(about)
        (to / 'window.json').write_text(json.dumps(about))
        if seal:
            (to / 'window.sha256').write_text(hashlib.sha256((to / 'window.json').read_bytes()).hexdigest())
        return to
    out = altered(lambda a: a.pop('not_a_cameras'))
    road('b: the words taken out, the hash right again: window', lambda: b.window(out), 'refused')
    road('b: the words taken out, the hash left: window', lambda: b.window(altered(lambda a: a.pop('not_a_cameras'), False)), 'refused')
    road('b: the words taken out: finish, fold, stack by its folder', lambda: b.finish(b.window(out)), 'refused')
    try:
        print(f'  told    b: the words taken out, its master opened by its path: {" ".join(repr(b.stack(out / "not-a-cameras.tiff")).split())[:300]}')
    except Exception as e:
        print(f'  told    b: the words taken out, its master opened by its path: {type(e).__name__}: {str(e)[:200]}')
    if other:
        for name, folder in {'as it was made': w.folder, 'with the words taken out and the hash right again': out}.items():
            done = subprocess.run([sys.executable, '-c', 'import sys; sys.path.insert(0, sys.argv[1]); import bench; w = bench.window(sys.argv[2], turn=0); print(w)', other, str(folder)], capture_output=True, text=True, encoding='utf-8')
            print(f'  told    c: the bench of the other commit on a stack {name}: ' + ' '.join((done.stdout or done.stderr[-250:]).split())[:400])
    print(f'LINE 7: {sum(rows)} of {len(rows)} roads')


def listed(folders):
    return {str(p): (p.stat().st_size, p.stat().st_mtime_ns) for f in folders for p in pathlib.Path(f).rglob('*') if p.is_file()}


def line_8():
    import bench as b
    beside = pathlib.Path(tempfile.mkdtemp(prefix='beside-', dir=STORE.parent))
    (beside / 'a.txt').write_text('mine')
    np.save(beside / 'planes.npy', np.array(small()))
    mapped = np.load(beside / 'planes.npy', mmap_mode='r+')
    watched = [beside, *(os.environ[n] for n in ('TEMP', 'LOCALAPPDATA') if os.environ.get(n))]
    first, here, wrote = listed(watched), set(os.listdir('.')), []

    def ear(event, a):
        if event == 'open' and isinstance(a[0], (str, bytes, os.PathLike)) and (a[1] and set(str(a[1])) & set('wax+') or (a[2] or 0) & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)):
            wrote.append(os.fsdecode(a[0]))
        elif event in ('os.mkdir', 'os.rename', 'os.remove', 'os.rmdir', 'shutil.rmtree', 'os.link', 'os.symlink'):
            wrote.extend(os.fsdecode(p) for p in a[:2] if isinstance(p, (str, bytes, os.PathLike)))
    sys.addaudithook(ear)
    w = b.stack_from(mapped, white=14848, noise=(.404, 1.334))
    a = b.fold(w)
    b.lost(w, (100, 100), size=96), b.why(w, 100, 100), b.along(w.planes, ((60, 100), (140, 100))), b.by_size(w), b.replay(w), b.finish(w), b.window(w.folder), repr(a)
    S = b.stack(w.folder)
    b.look(S, at=(100, 100), size=128)
    inside = [os.path.realpath(str(p)) for p in (STORE, os.environ.get('BENCH_HOME', STORE), os.environ.get('BENCH_LOCKS', STORE))]
    outside = sorted({p for p in wrote if not any(os.path.realpath(p).lower().startswith(i.lower()) for i in inside) and os.path.basename(p).lower() != 'nul'})
    after = listed(watched)
    changed = sorted(k for k in {*first, *after} if first.get(k) != after.get(k))
    from bench import closed
    shots = [p for p in wrote if closed._shot(os.path.basename(p))]
    print(f'LINE 8. The listener heard {len(wrote)} names; outside of the store, the home and the locks: {outside}\n'
          f'    the list, before and after, differs in: {changed}; new in the working folder: {sorted(set(os.listdir(".")) - here)}; names of shots: {shots}')
    print('    ' + ('passed' if not outside and not changed and not shots else 'NOT MET'))
    count = len(wrote)
    (beside / 'planted.txt').write_text('x')
    subprocess.run([sys.executable, '-c', f'open({str(beside / "child.txt")!r}, "w").write("x")'])
    print(f'    must fail: a planted write is heard ({len(wrote) - count}), and the list finds it and that of a child: {sorted(pathlib.Path(k).name for k in listed(watched) if k not in after)}')
    del mapped
    shutil.rmtree(beside, ignore_errors=True)


def child(at):
    """Makes the stack of line 9 and stops dead at a moment, with a file that says so."""
    import bench as b
    A, sign = sys.modules['bench.arrays'], STORE / f'at-{at}'

    def die(*_, **__):
        sign.write_text('')
        time.sleep(600)

    def planes():
        for k, p in enumerate(small(seed=9)):
            if at == 'planes' and k == 4:
                die()
            yield p
    if at == 'head':
        A._merged = die
    elif at == 'hash':
        plain = pathlib.Path.write_text
        pathlib.Path.write_text = lambda s, *a, **k: die() if s.name == 'window.sha256' else plain(s, *a, **k)
    elif at == 'engine':
        b._run = die
    b.stack_from(list(small(seed=9)) if at == 'whole' else planes(), white=14848, noise=(.404, 1.334))
    print('made', flush=True)


def line_9():
    import bench as b
    print('LINE 9. Cut off at four moments, then asked again')
    before = {p.name for p in STORE.iterdir()}
    for at in 'planes', 'head', 'hash', 'engine':
        its = subprocess.Popen([sys.executable, str(HERE), '--child', at], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        end = time.time() + 120
        while not (STORE / f'at-{at}').exists() and its.poll() is None and time.time() < end:
            time.sleep(.2)
        reached = (STORE / f'at-{at}').exists()
        its.kill()                                                      # the child of this very line
        its.wait()
        (STORE / f'at-{at}').unlink(missing_ok=True)
        left = sorted(p for p in STORE.iterdir() if p.name not in before and p.name.startswith('arrays-'))
        said = []
        for p in left:
            try:
                b.window(p)
                said.append('OPENED')
            except Exception as e:
                said.append(f'{type(e).__name__}: {str(e)[:90]}')
        print(f'  among or after the {at}: reached {reached}; left {[re.sub("[0-9a-z_]{6,}", "..", p.name) for p in left]}; {said} {"passed" if reached and "OPENED" not in said else "NOT MET"}')
        before |= {p.name for p in left}
    two = [subprocess.Popen([sys.executable, str(HERE), '--child', 'whole'], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True) for _ in 'ab']
    said = [p.communicate()[0].strip().splitlines()[-1][:200] for p in two]
    done = [p for p in STORE.iterdir() if p.name not in before and p.name.startswith('arrays-')]
    w = b.window(done[0])
    good = len(done) == 1 and said == ['made', 'made'] and np.array_equal(b.fold(w).light, w.whole)
    print(f'  two at once after that: {said}; {len(done)} stack in the store, whole {"passed" if good else "NOT MET"}')


if __name__ == '__main__':
    if sys.argv[1:2] == ['--child']:
        child(sys.argv[2])
    else:
        line_7(sys.argv[1] if sys.argv[1:] else None)
        line_8()
        line_9()
