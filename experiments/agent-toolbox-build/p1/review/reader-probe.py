"""Sentences of the eight pages that the code may not keep, each tried on the made shell.

    python reader-probe.py <an empty folder of your own>        (BENCH_PROGRAM set, BENCH_LOCKS not)
"""
import contextlib, io, os, pathlib, shutil, sys
HERE = pathlib.Path(__file__).resolve()
room = pathlib.Path(sys.argv[1])
shutil.rmtree(room, ignore_errors=True)
room.mkdir(parents=True)
os.environ['BENCH_STORE'] = str(room / 'store')
(room / 'store').mkdir()
sys.path.insert(0, str(HERE.parents[4] / 'scripts'))
import numpy as np
import tifffile
from bench import *


def quiet(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = f(*a, **k)
    return r, out.getvalue()


def tried(what, f):
    try:
        r, said = quiet(f)
        print(f'{what}: went through. {str(r)[:110]!r}')
        return r, said
    except Exception as e:
        print(f'{what}: REFUSED, {type(e).__name__}: {str(e)[:150]}')
        return None, ''


S, _ = quiet(stack, 'made')
W, H = S.size

# 1. *true* under a frame that is turned
at = (180, 430)
plain = develop(S)
S.frame = dict(turn=1.5)
seen, said = quiet(look, S, at=at)
f, _ = quiet(develop, S, out=room / 'out' / 'turned.tiff')
file = tifffile.imread(f.file).astype(int)
whole = np.asarray(plain.whole()).astype(int)
rng = np.random.default_rng(1)
far = []
for _ in range(4000):
    x, y = int(rng.integers(100, file.shape[1] - 100)), int(rng.integers(100, file.shape[0] - 100))
    mx, my = S.where(f.file, x, y)
    if 1 <= mx < W - 1 and 1 <= my < H - 1:
        far.append(np.abs(whole[my - 1:my + 2, mx - 1:mx + 2] - file[y, x]).max(2).min())
print(f'1. frame turned by 1.5 degrees: look calls its place {seen.kinds}, and says the word frame: {"rame" in said}. Of {len(far)} pixels of '
      f'the exported TIFF {100 * np.mean(np.array(far) > 0):.0f} % are equal to none of the nine pixels round their address')
S.frame = None

# 2. stops
seen, said = quiet(look, S, at=at, stops=2)
print(f'2. stops=2: the sheet is lifted, its kind reads {seen.kinds}; arrays unlifted: {np.array_equal(seen.arrays[0][0], plain.crop((0, 80, 600, 700))) or "other cut"}')

# 3. what develop refuses to write
master = pathlib.Path(S.master)
tried('3a. out= beside the master in use', lambda: develop(S, out=master.parent / 'x.tiff').file)
tried('3b. out= in a folder under it', lambda: develop(S, out=master.parent / 'mine' / 'x.tiff').file)
other = room / 'other-beetle'
other.mkdir()
shutil.copyfile(master, other / 'final.tiff')
tried("3c. out= beside another photograph's master", lambda: develop(S, out=other / 'x.jpg').file)
tried('3d. out= a file that is there', lambda: develop(S, out=other / 'final.tiff').file)
big, _ = quiet(develop, S, out=room / 'out' / 'big.jpg', size=5000)
import cv2
print('3e. size=5000 of a picture of', S.size, 'gives', cv2.imdecode(np.fromfile(big.file, np.uint8), 1).shape[1::-1])

# 4. two photographs whose files are called alike
third = room / 'third-beetle'
third.mkdir()
shutil.copyfile(master.parents[1] / 'layer-off' / 'master.tiff', third / 'final.tiff')
A, _ = quiet(stack, other / 'final.tiff')
A.turn = 1
A.frame = dict(crop=(60, 60, 200, 200))
quiet(field, A, 'claw', [(150, 400), (210, 400), (210, 460)])
B, said = quiet(stack, third / 'final.tiff')
print(f'4. two masters called final.tiff in two folders: same notes folder {A.folder == B.folder}; the second one opens with frame {B.frame and B.frame.crop}, '
      f'masks {list(B.state.get("masks", {}))}')

# 5. offers
S, _ = quiet(stack, 'made')
one, two = develop(S, {'exposure': .3}), develop(S, {'exposure': .6})
row, _ = quiet(offer, S, ['plain', one, two], ask='Which?', size=300)
quiet(row.read, 'C')
print(f'5a. two pictures without names: letters {[p["name"] for p in row._all["pictures"]]}, .chosen after "C" is {row.chosen!r}')
quiet(develop, S, {'exposure': .7}, name='bright')
row, said = quiet(offer, S, ['plain', 'bright'], ask='Which?', blind=True, size=300)
print('5b. blind, before any answer the names show:', 'bright' in repr(row))
_, said = quiet(row.read, 'The left one is nice, but darker')
print(f'    after an answer that chose nothing: chosen {row.chosen}, the names show: {"bright" in repr(row)}')
tried('5c. nine pictures', lambda: offer(S, ['plain', *[develop(S, {'exposure': i / 10}) for i in range(1, 9)]], ask='Which?', size=100))
_, _ = quiet(row.read, 'A')
print('5d. read() without by= is signed:', row.answers[-1]['by'])

# 6. a mask's edge
m, _ = quiet(field, S, 'half', [(-900, -900), (300, -900), (300, 1900), (-900, 1900)], edge=20)
row_ = np.asarray(m)[450]
print('6. edge=20: the mask 20, 10, 0 px outside its edge:', [round(float(row_[300 + d]), 3) for d in (20, 10, 0)], 'and 20 inside:', round(float(row_[280]), 3))
hard = np.zeros((H, W), np.float32)
hard[:, :300] = 1
n, _ = quiet(field, S, 'array', hard, edge=20)
print('   the same as an array: values between 0 and 1:', int(((np.asarray(n) > 0) & (np.asarray(n) < 1)).sum()))

# 7. the count of dim skin on the made shell: what is the animal?
from bench.look import _animal
from bench.small import light
a = np.asarray(_animal(S)) > .5
up = np.asarray(S.light).max(2)
print(f'7. made shell: the animal is {100 * a.mean():.0f} % of the frame; light of the upright master at its corners {[round(float(up[j, i]), 4) for j, i in ((5, 5), (5, W - 6), (H - 6, 5))]}, '
      f'at x 288, y 32 {up[32, 288]:.4f}, at x 288, y 450 {up[450, 288]:.4f}')
b, said = quiet(develop, S, {'exposure': .7}, out=room / 'out' / 'b.tiff')
print('   ' + said.strip()[-700:])

# 8. grid and hunt
g, said = quiet(look, S, at='grid')
print('8. grid:', said.split('places of')[0].split('\n')[-1].strip(), 'places;', len(g.arrays), 'shown')
h, said = quiet(look, S, at='all', stops=3)
print('   hunt with stops=3 taken in silence; it says:', repr(str(h).split('\n')[0]))
e = room / 'empty'
e.mkdir()
os.environ['BENCH_STORE'] = str(e)
print('9. stacks() in a fresh store:', stacks())
