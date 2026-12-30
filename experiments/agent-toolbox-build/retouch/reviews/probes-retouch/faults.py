"""Faults that the author did not plant, one after another, on made animals of the reviewer. Each prints what the call answered and what the finished FILE holds. Words after the name choose some."""
from unittest import mock
import json
import os
import pathlib
import sys

import made as M
import numpy as np
import cv2
import tifffile
from made import A, B, bench, retouch, turned

F = bench.field
only = sys.argv[1:]


def case(f):
    if not only or f.__name__ in only:
        print(f'\n== {f.__name__}: {f.__doc__}', flush=True)
        try:
            f()
        except Exception as why:                        # noqa: BLE001: one case that falls does not hide the others
            print(f'   THE PROBE ITSELF FELL: {type(why).__name__}: {why}', flush=True)


def leg(file, p=A, wide=16, edge=2, name='a', **more):
    return F(file, name, M.round_(p, wide), joints=p, edge=edge, **more)


def whole(file, order=('trunk', 'a', 'b'), edge=2):
    parts = dict(trunk=dict(points=M.egg(), edge=edge), a=dict(points=M.round_(A, 16), hangs_on='trunk', joints=A, edge=edge), b=dict(points=M.round_(B, 16), hangs_on='trunk', joints=B, edge=edge))
    return F(file, 'body', {n: parts[n] for n in order})


red = lambda v: v[..., 0].astype(int) > v[..., 1].astype(int) + 20 * 257
blue = lambda v: v[..., 2].astype(int) > v[..., 0].astype(int) + 20 * 257


@case
def order():
    """The trunk is named LAST, so it lies on top. A limb is turned 25 degrees from its root. Its light may not lie over the trunk."""
    a, what = M.picture(('a', 'trunk'))
    file, to, on = M.save(a), turned(A, 25, 25, 25), what['trunk'] > .99
    body = whole(file, ('a', 'trunk'))
    r = retouch(file, body['a'], joints=to, out=M.new(), why='trunk on top by the body')
    u = retouch(file, body['a'], joints=to, under=body['trunk'], out=M.new(), why='trunk on top by under=')
    print(f'   px of the limb over the trunk: {(red(a) & on).sum()} before; {(red(M.read(r)) & on).sum()} by the body; {(red(M.read(u)) & on).sum()} with under=')
    print(M.told(r)); print('   -- with under='); print(M.told(u))
    M.sheet('order', [M.crop(v, 330, 320) for v in (a, M.read(r), M.read(u))])


@case
def crossing():
    """Limb a crosses limb b. In turn a lies on top and b does. a is turned by 20 degrees at its first inner joint."""
    for top in ('a', 'b'):
        names = ('trunk', 'b', 'a') if top == 'a' else ('trunk', 'a', 'b')
        a, what = M.picture(names)
        file, to = M.save(a), turned(A, 0, 20, 20)
        r = retouch(file, whole(file, names)['a'], joints=to, out=M.new(), why='crossing')
        v = M.read(r)
        was, now, b, off = what['a'] > .01, M.limb(to, 17) > .01, what['b'] > .99, (what['b'] < .01) & (what['trunk'] < .01)
        beside = cv2.dilate(np.uint8(was | now), np.ones((9, 9))) > 0
        print(f'   {top} on top: px of b that changed away from a: {int((b & ~beside & (v != a).any(-1)).sum())}; of b where a lay and left, still blue: {int((blue(v) & b & was & ~now).sum())} of {int((b & was & ~now).sum())}; '
              f'blue light off b, laid with a: {int((blue(v) & now & off).sum())}; red over b where b shows before: {int((red(v) & b & blue(a)).sum())}')
        print(M.told(r))
        M.sheet(f'crossing-{top}', [M.crop(x, 185, 320, 90) for x in (a, v)])


@case
def off_the_page():
    """A limb is moved so that its tip leaves the picture; and one that the edge of the picture cuts is turned inwards."""
    a, _ = M.picture(('trunk', 'a'))
    file, lit = M.save(a), lambda v: int((v[:, :300].max(-1) > 40 * 257).sum())
    r = M.say('80 px to the left, the tip goes out', lambda: retouch(file, leg(file), joints=A - (80, 0), out=M.new(), why='out'))
    if r:
        print(f'   lit px of the limb: {lit(a)} before, {lit(M.read(r))} after'); print(M.told(r))
    M.say('all of it far outside', lambda: retouch(file, leg(file), joints=A - 2000, out=M.new(), why='out'))
    cut = np.roll(a, -100, 1)
    cut[:, -100:] = 0
    file, p = M.save(cut), (A - (100, 0))[:3]
    r = M.say('cut by the edge of the picture, turned inwards', lambda: retouch(file, F(file, 'cut', M.round_(p, 16), joints=p, edge=2), joints=turned(p, 0, -40), out=M.new(), why='in'))
    if r:
        print(M.told(r)); M.sheet('page-edge', [M.crop(v, 75, 260, 90) for v in (cut, M.read(r))])


@case
def angles():
    """No turn at all; half a turn at the root and at an inner joint; 90 and 130 degrees at an inner joint."""
    a, _ = M.picture(('trunk', 'a'))
    file = M.save(a)
    for name, to in (('0', A), ('180 at the root', turned(A, 180, 180, 180)), ('180 at a joint', turned(A, 0, 180, 180)), ('90 at a joint', turned(A, 0, 90, 90)), ('130 at a joint', turned(A, 0, -130, -130))):
        r = M.say(name, lambda: retouch(file, leg(file), joints=to, out=M.new(), why=name))
        if r:
            print(M.told(r))
            print('      in the record:', json.dumps(json.loads(pathlib.Path(r.record).read_text('utf-8'))['steps'][0]['new edges'])[:240])
            M.sheet('turn-' + name.replace(' ', '-'), [M.crop(M.read(r), 215, 250, 110)])


@case
def joints_beside():
    """Joints that lie 40 px beside the limb; joints named from the tip to the root; two joints on one place; joints off the picture."""
    a, _ = M.picture(('trunk', 'a'))
    file = M.save(a)
    for name, p, to in (('40 px beside', A + (0, -40), turned(A + (0, -40), 0, 20, 20)), ('tip first', A[::-1], turned(A[::-1], 0, 20, 20)), ('two on one place', np.array([A[0], A[1], A[1] + .5, A[3]]), A),
                        ('off the picture', A - (500, 0), turned(A - (500, 0), 0, 20, 20))):
        r = M.say(name, lambda: retouch(file, F(file, 'a', M.round_(A, 16), joints=p, edge=2), joints=to, out=M.new(), why=name))
        if r:
            print(M.told(r))


@case
def holes():
    """A trunk named as an array with a hole, through which the ground shows; a limb that lies over the hole is moved away. The hole must stay a hole."""
    a, what = M.picture(('trunk',))
    hole, p = M.oval((400., 330., 22., 22.)), np.array([(470., 300.), (400., 330.), (330., 390.)])
    over = M.limb(p, 12)[..., None]
    v = M.bits(a / 257. * (1 - hole[..., None]) * (1 - over) + M.skin(5, (150, 90, 60)) * over)
    file = M.save(v)
    body = F(file, 'body', dict(trunk=dict(points=np.minimum(what['trunk'], 1 - hole)), a=dict(points=M.round_(p, 14), hangs_on='trunk', joints=p, edge=2)))
    r = M.say('the limb goes 90 px down', lambda: retouch(file, body['a'], joints=p + (0, 90), out=M.new(), why='away'))
    if r:
        b = M.read(r)
        print(f'   px of the hole that are lit: {int((b[hole > .99].max(-1) > 2 * 257).sum())} of {int((hole > .99).sum())}'); print(M.told(r)); M.sheet('hole', [M.crop(x, 400, 340) for x in (v, b)])


@case
def small_masks():
    """A mask of one px, as a cover and as a part; a mask of nothing; masks of other kinds."""
    a, _ = M.picture(('trunk', 'a'))
    file, one = M.save(a), np.zeros(a.shape[:2], np.float32)
    one[340, 450] = 1
    for name, do in (('one px covered', lambda: retouch(file, one, out=M.new(), why='1 px')),
                     ('one px as a part that moves by 9', lambda: retouch(file, F(file, 'p', one, joints=[(450, 340)]), joints=[(459, 340)], out=M.new(), why='1 px'))):
        r = M.say(name, do)
        if r:
            print(M.told(r))
    dim = np.zeros(a.shape[:2], np.float32)
    dim[300:340, 400:440] = .01
    M.say('a part whose mask is .01 all over', lambda: retouch(file, F(file, 'p', dim, joints=[(420, 320)]), joints=[(440, 320)], out=M.new(), why='faint'))
    M.say('nothing', lambda: retouch(file, one * 0, out=M.new(), why='nothing'))
    M.say('three layers', lambda: retouch(file, np.ones((*a.shape[:2], 3)), out=M.new(), why='kind'))
    M.say('a body itself', lambda: retouch(file, whole(file, ('trunk', 'a')), out=M.new(), why='kind'))
    M.say('a mask of 0 and 255 as numbers', lambda: retouch(file, np.uint8(one * 255), out=M.new(), why='kind'))
    M.say('a mask turned on its side', lambda: retouch(file, one.T, out=M.new(), why='kind'))
    M.say('nan all over but one px', lambda: retouch(file, np.where(one > 0, 1, np.nan), out=M.new(), why='nan'))


@case
def other_depths():
    """Light of another depth of bits. The limb must come back as light as it is there: about 150 of 255 in one colour."""
    a, what = M.picture(('trunk', 'a'))
    gone, _ = M.picture(('trunk',))
    core = (M.limb(A, 9) > .99) & (what['trunk'] < .01)
    steps = lambda v: np.median(v[core].max(-1)) / (257 if v.dtype == np.uint16 else 1)
    said = lambda r: f'the limb in the file: {steps(M.read(r)):.1f} of 255; the truth is {steps(a):.1f}'
    eight, sixteen = M.save(np.uint8(a // 257), '.png'), M.save(a)
    for name, home, lender in (('16 bits from 16', M.save(gone), sixteen), ('16 bits from 8', M.save(gone), eight), ('8 bits from 16', M.save(np.uint8(gone // 257), '.png'), sixteen)):
        r = M.say('other: ' + name, lambda: retouch(home, leg(home), by=retouch.other(lender, leg(lender), animal='a twin'), out=M.new(home.suffix), why='missing'))
        if r:
            print('  ', said(r))
    home, x, y = M.save(gone), 60, 230
    for name, light in (('codes of 16 bits', a), ('codes of 8 bits', np.uint8(a // 257)), ('0 to 1', a / 65535.), ('nan', np.full(a.shape, np.nan))):
        r = M.say('given: ' + name, lambda: retouch(home, leg(home), by=retouch.given(light[y:480, x:360], 'the reviewer', at=(x, y)), out=M.new(), why='missing'))
        if r:
            print('  ', said(r))
    r = M.say('given= with joints= and strength=', lambda: retouch(home, leg(home), by=retouch.given(a[y:480, x:360], 'the reviewer', at=(x, y)), joints=turned(A, 0, 40, 40), strength=.5, out=M.new(), why='missing'))
    if r:
        lit = lambda m: (M.read(r)[m].max(-1) > 40 * 257).mean()
        print(f'   lit where joints= and strength= say: {lit((M.limb(turned(A, 0, 20, 20), 8) > .99) & (M.limb(A, 16) < .01)):.2f}; lit where it would lie without them: {lit(core):.2f}')
        print(M.told(r))
    r = M.say('given light smaller than the part', lambda: retouch(home, leg(home), by=retouch.given(a[300:340, 110:140], 'the reviewer', at=(110, 300)), out=M.new(), why='missing'))
    if r:
        print('  ', said(r)); print(M.told(r)); M.sheet('given-small', [M.crop(M.read(r), 150, 330, 110)])


@case
def other_pictures():
    """Pictures of another size, of one colour, with a fourth layer."""
    a, _ = M.picture(('trunk', 'a'))
    file, less = M.save(a), M.save(a[:, :-10])
    M.say('a part of a picture of another size', lambda: retouch(file, leg(less), joints=turned(A, 0, 9, 9), out=M.new(), why='size'))
    M.say('sharp= of another size', lambda: retouch(file, leg(file), joints=turned(A, 0, 9, 9), sharp=less, out=M.new(), why='size'))
    M.say('one colour', lambda: retouch(M.save(a[..., 0]), (450, 340, 7), out=M.new(), why='grey'))
    four, f = np.dstack([a, np.where(a.max(-1) > 0, 65535, 0).astype(np.uint16)]), M.new()
    tifffile.imwrite(f, four, photometric='rgb', extrasamples=['unassalpha'])
    r = M.say('a fourth layer that says where the picture is clear', lambda: retouch(f, leg(f), joints=turned(A, 0, 25, 25), out=M.new(), why='alpha'))
    if r:
        v, lies = tifffile.imread(r.file), M.limb(turned(A, 0, 25, 25), 9) > .99
        print(f'   of the limb where it lies now, {100 * (v[lies][:, 3] == 0).mean():.0f} % of px are clear, so nobody sees them')


@case
def skin_all_over():
    """A close picture without any ground: skin fills it to its edges. A piece is turned. What is laid bare is drawn skin, and must be marked so."""
    a = M.bits(M.skin(3, (120, 90, 60)))
    file, p = M.save(a), np.array([(250., 300.), (400., 300.), (550., 320.)])
    r = M.say('a piece of skin turned by 15 degrees', lambda: retouch(file, F(file, 'vein', M.round_(p, 14), joints=p, edge=2), joints=turned(p, 15, 15), out=M.new(), why='skin'))
    if r:
        v = M.read(r)
        fill = r.marks == M.RT.MARKS.index('ground')
        fine = lambda q: float((q - cv2.GaussianBlur(q, (0, 0), 1))[fill].std()) if fill.any() else 0
        print('   marks:', r.shares, f'; detail finer than 2 px in what is marked ground: {fine(v[..., 1] / 257.):.1f} steps, and {fine(a[..., 1] / 257.):.1f} before'); print(M.told(r)); M.sheet('skin', [M.crop(x, 500, 340) for x in (a, v)])
    r = M.say('a cover there', lambda: retouch(file, (400, 300, 12), out=M.new(), why='a cover there'))
    if r:
        print('   is marked:', r.shares)


@case
def glow():
    """R11's added clause, and R7's soft rim: an animal with a glow of 25 steps. The limb goes; nothing over 2 steps above the ground may stay, and the answer names how far it wiped."""
    for ground in (0, 9):
        a, what = M.picture(('trunk', 'a'), glow=25, ground=ground)
        if ground:
            a = np.clip(a + np.random.default_rng(1).normal(0, 257., a.shape), 0, 65535).astype(np.uint16)
        file, to = M.save(a), A + (0, 120)
        r = M.say(f'ground {ground}', lambda: retouch(file, leg(file), joints=to, out=M.new(), why='down'))
        if not r:
            continue
        v = cv2.GaussianBlur((M.read(r) / 257.).max(-1), (0, 0), 1.5)
        far = cv2.distanceTransform(np.uint8(M.limb(A[1:], 14) < .5), cv2.DIST_L2, 5)
        away = cv2.distanceTransform(np.uint8(np.maximum(what['trunk'], M.limb(to, 14)) < .5), cv2.DIST_L2, 5) > 45
        for lo, hi in ((-1, 0), (0, 10), (10, 17), (17, 26)):
            m = away & (far > lo) & (far <= hi)
            print(f'   {lo} to {hi} px from where the limb lay: {(v[m] - np.median(v[:20])).max():.1f} steps over the ground at the most, {int(m.sum())} px')
        room = cv2.dilate(np.uint8(np.maximum(M.limb(A, 16), M.limb(to, 16)) > 0), np.ones((9, 9))) > 0
        print(f'   px marked farther than 4 px from both places: {int(((r.marks > 0) & ~room).sum())}; the answer speaks of it: {"glow" in repr(r)}')
        M.sheet(f'glow-{ground}', [np.uint8(np.minimum(M.crop(x, 110, 390, 90).astype(int) * 4, 255)) for x in (a, M.read(r))])


@case
def along():
    """A cover along a line may only bring what a cover without one may bring. Plain skin, with red drops on the row that the line names and nowhere else."""
    v = M.skin(3, (90, 90, 90), deep=4)
    for x in range(100, 760, 24):
        if abs(x - 400) > 30:
            v[316:325, x:x + 9] = (170, 60, 60)
    file = M.save(M.bits(v))
    for name, more in (('without a line', {}), ('along the row', dict(along=[(300, 320), (500, 320)]))):
        r = M.say(name, lambda: retouch(file, (400, 320, 9), out=M.new(), why='crumb', **more))
        if r:
            said = r.steps[0]['said']
            print('   it stands off by', said.get('new'), 'and .27 is let through elsewhere; from', said['source'], '; red px laid:', int((red(M.read(r)) & (r.marks > 0)).sum()))


@case
def taken_out():
    """After .without the answer must say what it says of edges, and the record may not carry a count that was made on another picture."""
    a, _ = M.picture(('trunk', 'a'))
    file = M.save(a)
    r = retouch(file, leg(file), joints=turned(A, 25, 25, 25), out=M.new(), why='from the root')
    s = retouch(r.file, (450, 300, 9), out=M.new(), why='a cover')
    note = lambda q: [(n['n'], n['new edges']['said'][:110], n['new edges']['made']) for n in json.loads(pathlib.Path(q.record).read_text('utf-8'))['steps']]
    print('   the first answer:', repr(r.edges).splitlines()[0][:200])
    for k in (2, 1):
        less = s.without(k, out=M.new())
        print(f'   after .without({k}): .edges is {less.edges}; the answer speaks of edges: {"edge" in repr(less)}; its record: {note(less)}')
    b = M.read(r)
    b[5, 5] = 9
    bare = M.new()
    bare.write_bytes(pathlib.Path(r.file).read_bytes())
    for end in ('.retouch.json', '.retouch.npz'):
        bare.with_name(bare.stem + end).write_bytes(pathlib.Path(r.file).with_name(pathlib.Path(r.file).stem + end).read_bytes())
    tifffile.imwrite(bare, b, photometric='rgb')
    t = retouch(bare, (450, 300, 9), out=M.new(), why='after a hand changed the file')
    print(f'   a hand changed the file beside its record: {len(t.steps)} step is kept of 2; the answer says so: {"changed" in repr(t) or "bare" in repr(t)}')


@case
def places():
    """Where it writes: beside a master, into a capture, beside its journal, into the desktop's folder, where a side file has its name, over its own first picture."""
    from bench import photograph as ph
    a, _ = M.picture(('trunk', 'a'))
    file, pid = M.save(a), os.getpid()
    room = M.OUT / f'rooms-{pid}'
    go = lambda out: retouch(file, (450, 340, 7), out=out, why='where')
    for n in ('master', 'capture/x/y', 'journal', 'side'):
        (room / n).mkdir(parents=True)
    m = room / 'master/merge.tiff'
    tifffile.imwrite(m, a.astype(np.float32) / 65535, photometric='rgb', description=ph.MASTER + ' made by the reviewer')
    print('   it is a master to the bench:', ph.is_master(m))
    M.say('beside a master', lambda: go(room / 'master/new.tiff'))
    M.say('the master itself, retouched', lambda: retouch(m, (450, 340, 7), out=M.new(), why='where'))
    (room / 'capture/one.arw').write_bytes(b'x')
    (room / 'journal/events.jsonl').write_bytes(b'{}')
    M.say('in a capture', lambda: go(room / 'capture/new.tiff'))
    M.say('two folders below a capture', lambda: go(room / 'capture/x/y/new.tiff'))
    M.say('beside the journal of a capture', lambda: go(room / 'journal/new.tiff'))
    desk = pathlib.Path(os.environ['LOCALAPPDATA']) / 'strehl'
    desk.mkdir(exist_ok=True)
    M.say("in the desktop's folder", lambda: go(desk / f'{pid}.tiff'))
    M.say('over the first picture', lambda: go(file))
    for end in ('.retouch.json', '.retouch.npz', '.marks.png'):
        mine = room / f'side/new{end}'
        mine.write_bytes(b'mine')
        M.say(f'a file {end} is there', lambda: go(room / 'side/new.tiff'))
        print('   it is still mine:', mine.read_bytes() == b'mine')
        mine.unlink()
    M.say('a folder that is not there', lambda: go(room / 'none/a.tiff'))
    M.say('another kind of file', lambda: go(room / 'side/a.png'))
    before = set(M.OUT.rglob('*'))
    with mock.patch.object(np, 'savez_compressed', side_effect=OSError('the disk is full')):
        M.say('the disk is full half way', lambda: go(room / 'side/full.tiff'))
    print('   files that it left:', [p.name for p in set(M.OUT.rglob('*')) - before])
    r = go(room / 'side/good.tiff')
    print('   files that a sound call writes:', sorted(p.name for p in (room / 'side').iterdir()))
    M.say('without, over the file', lambda: r.without(1, out=r.file))
    M.say('without, beside a master', lambda: r.without(1, out=room / 'master/less.tiff'))


@case
def place_light():
    """light='place' and light='own': the twin of a limb that stands in half the light. No test names 'place'."""
    p, q = np.array([(330., 300.), (220., 300.), (120., 300.)]), np.array([(570., 300.), (680., 300.), (780., 300.)])
    a, _ = M.picture(('trunk',), colours=dict(M.COLOUR, trunk=(120, 90, 60)))
    lit = M.limb(q, 14)[..., None]
    v = (a / 257. * (1 - lit) + M.skin(9, (150, 110, 70)) * lit) * np.where(np.arange(M.W) < 450, .5, 1)[None, :, None]
    file, core = M.save(M.bits(v)), M.limb(p[1:], 9) > .99
    for light in ('own', 'place'):
        r = M.say(light, lambda: retouch(file, F(file, 'left', M.round_(p, 16), joints=p, edge=2), by=retouch.twin(F(file, 'right', M.round_(q, 16), joints=q, edge=2)), light=light, out=M.new(), why='missing'))
        if r:
            print(f'   the drawn limb: {np.median(M.read(r)[core].max(-1)) / 257:.0f} of 255; half of 150 is right')
