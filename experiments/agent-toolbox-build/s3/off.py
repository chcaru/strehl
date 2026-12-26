"""No rule: the same bytes as another program, for a window fold, a fill, a finish and a whole render, card and processor.

    BENCH_HOME=<a folder of your own> python -B off.py <their strehl> <my strehl> [<kept windows' folder> [<window> ...]]

Prints a line for each comparison and ends with 1 if any differs. A TIFF is held by its samples and its tags, without the
name of the build that wrote it. Some comparisons are a control: the haze switch on in one of the two, which must
differ. Kept windows are read only; what is folded is removed again. It takes the PC's lock where BENCH_LOCKS names it.
With windows named, those alone and nothing of the made stack.
"""
import hashlib
import os
import pathlib
import shutil
import struct
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'scripts'))
import bench                                                          # noqa: E402
from bench import pace                                                # noqa: E402

HOME = pathlib.Path(os.environ['BENCH_HOME'])
HAZE = 'STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast'
theirs, mine, *kept = (pathlib.Path(a).resolve() for a in sys.argv[1:4])
named = sys.argv[4:]
wrong = 0


def sha(file):
    h = hashlib.sha256()
    with open(file, 'rb') as f:
        while block := f.read(1 << 24):
            h.update(block)
    return h.hexdigest()


SOFTWARE, OFFSETS, COUNTS = 305, (273, 324), (279, 325)      # tags of a TIFF: the build's name; where its samples lie


def tiff(file):
    """A TIFF's samples and all its tags but two: the build's own name, which is another for each program built, and where
    the samples lie in the file, which moves with the length of that name."""
    b = pathlib.Path(file).read_bytes()
    big = b[2] == 43
    assert b[:2] == b'II' and b[2] in (42, 43)
    at, head, long, one = (struct.unpack_from('<Q', b, 8)[0], '<Q', '<Q', 20) if big else (struct.unpack_from('<I', b, 4)[0], '<H', '<I', 12)
    h, samples = hashlib.sha256(), 0
    while at:
        n = struct.unpack_from(head, b, at)[0]
        at += struct.calcsize(head)
        tags = {}
        for k in range(n):
            tag, kind = struct.unpack_from('<HH', b, at + k * one)
            count = struct.unpack_from(long, b, at + k * one + 4)[0]
            size = {1: 1, 2: 1, 3: 2, 4: 4, 5: 8, 7: 1, 9: 4, 10: 8, 11: 4, 12: 8, 13: 4, 16: 8, 18: 8}[kind] * count
            value = at + k * one + 4 + struct.calcsize(long)
            if size > struct.calcsize(long):
                value = struct.unpack_from(long, b, value)[0]
            tags[tag] = (kind, count, b[value:value + size])
        read = lambda t: struct.unpack('<%d%s' % (tags[t][1], {3: 'H', 4: 'I', 16: 'Q'}[tags[t][0]]), tags[t][2])
        for t in sorted(tags):
            if t != SOFTWARE and t not in OFFSETS:
                h.update(repr((t, tags[t])).encode())
        for where, long_is in zip(OFFSETS, COUNTS):
            for o, c in zip(read(where), read(long_is)) if where in tags else ():
                h.update(b[o:o + c])
                samples += c
        at = struct.unpack_from(long, b, at + n * one)[0]
    assert samples, file
    return h.hexdigest()


def run(program, words, more, out):
    env = bench._environment(HOME, bench.RENDER | bench.PACE | more)
    said = ''
    try:
        pace.run([program, *words], env, out / 'log.txt')
    except RuntimeError as why:                     # what a program refuses, both must refuse in the same words
        said = str(why).strip().splitlines()[-1]
    return said, {p.name: (tiff if p.suffix == '.tiff' else sha)(p) for p in sorted(out.rglob('*')) if p.suffix in ('.f32', '.tiff', '.bin')}


def held(what, words, more=None, control=None):
    """Both programs over `words`, in which OUT is a folder of each one's own; `control` is added to mine alone."""
    global wrong
    got = []
    for program, extra in ((theirs, None), (mine, control)):
        out = pathlib.Path(tempfile.mkdtemp(prefix='off-', dir=HOME))
        # `window` takes a switch as --set, a whole render from its environment.
        by_name = dict([extra.split('=')]) if extra and words[0] == 'stack' else {}
        extra = ['--set', extra] if extra and not by_name else []
        try:
            got.append(run(program, [str(a).replace('OUT', str(out)) for a in (*words, *extra)], (more or {}) | by_name, out))
        finally:
            shutil.rmtree(out)
    (said, files), (said_too, mine_too) = got
    same = bool(files) and files == mine_too and said == said_too
    wrong += same == bool(control)
    print(f'{what:<52} {len(files)} files, {"the same" if same else "ANOTHER"}'
          f'{" (a control: it must be another)" if control else ""}  {next(iter(mine_too.values()), "")[:12]}  {said_too}',
          flush=True)
    if not same:
        for name in sorted({*files, *mine_too}):
            if files.get(name) != mine_too.get(name):
                print(f'    {name}: {str(files.get(name))[:12]} and {str(mine_too.get(name))[:12]}', flush=True)
        if said != said_too:
            print(f'    theirs said: {said or "nothing"}', flush=True)


store = HOME / 'store'
store.mkdir(exist_ok=True)


def on_the_made_stack():
    made = bench.made_stack()
    x, y = made.places['pit']
    place = f'{x - 150},{y - 150},300,300,1'
    with pace.held('s3 off bytes, made stack', 20):
        for fold in ('auto', 'off'):
            where = 'card' if fold == 'auto' else 'processor'
            whole = ('stack', made.stack, '--merge', 'pyramid', '--srgb', '--out', 'OUT/photo.tiff', '--linear-master', 'OUT/m.tiff')
            held(f'made stack, whole render and fill, {where}', (*whole, '--keep-window', place, '--window-store', 'OUT/store'),
                 {'STREHL_GPU_FOLD': fold})
        held('made stack, whole render, card', (*whole, '--keep-window', place, '--window-store', 'OUT/store'), control=HAZE)
        # A window of each one's fill, so that both read the same files.
        for whose, program in (('their', theirs), ('my', mine)):
            w = bench.window(made.stack, at=(x, y), size=300, store=store, program=program)
            for on in ('card', 'processor'):
                held(f'made window of {whose} fill, fold and finish, {on}',
                     ('window', w.folder, '--as-filled', '--on', on, '--filled-by', w.build, '--finish', '--out', 'OUT/f'))


if not named:
    on_the_made_stack()
for folder in sorted(p for p in kept[0].glob('*') if (p / 'window.json').is_file() and p.name in (named or [p.name])) if kept else []:
    build = bench.Window(folder, mine, store).build
    with pace.held(f's3 off bytes, {folder.name}', 20):
        for sets in ([], ['--set', HAZE]):
            held(f'{folder.name}, fold, {"haze switch" if sets else "defaults"}, both',
                 ('window', folder, '--on', 'both', '--filled-by', build, *sets, '--out', 'OUT/f'))
        held(f'{folder.name}, fold, card', ('window', folder, '--filled-by', build, '--out', 'OUT/f'), control=HAZE)
print('ALL AS THEY SHOULD BE' if not wrong else f'{wrong} WRONG')
sys.exit(bool(wrong))
