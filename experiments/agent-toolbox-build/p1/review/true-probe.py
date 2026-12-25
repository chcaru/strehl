"""Where does a look say `true` and is not? On the made shell; no lock needed.

    BENCH_PROGRAM=<strehl> BENCH_STORE=<an empty folder of your own> PYTHONUTF8=1 python true-probe.py
"""
import contextlib, io, json, os, pathlib, shutil, subprocess, sys
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
import cv2
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'scripts'))
from bench import photograph as ph, small
from bench.picture import develop, field, look, renders, stack

WORK = ph.home() / 'work'
WORK.mkdir(exist_ok=True)


def quiet(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = f(*a, **k)
    return r, out.getvalue()


def typed(S, name, *extra):
    r = WORK / 'r.json'
    r.write_text('{"version": 1}')
    out = WORK / name
    out.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | {'LOCALAPPDATA': str(WORK)}
    subprocess.run([os.environ['BENCH_PROGRAM'], 'develop', str(S.master), '--recipe', str(r), '--seed-ground-key', '--out', str(out), *extra],
                   check=True, env=env, capture_output=True)
    return out


S, _ = quiet(stack, 'made')

# 1. code that leans on its whole surroundings, inside a mask that the three trial places do not meet
corner = quiet(field, S, 'corner', [(0, 700), (56, 700), (56, 899), (0, 899)], edge=0)[0]
level = lambda p: p.light + p.light.mean() * .2                     # no margin is enough for a mean
place = (30, 800)
one, a = quiet(look, level, at=place, size=100, inside=corner)
three, b = quiet(look, level, at=[place, (300, 100), (300, 500)], size=100, inside=corner)
print('1. the same code, the same place. Alone:', one.kinds[0][:9], '| as one of three places:', three.kinds[0][:9],
      '| values that differ between the two looks:', int((one.arrays[0][0] != three.arrays[0][0]).sum()), 'of', one.arrays[0][0].size)
out, said = quiet(develop, level, inside=corner, out=WORK / f'one-{os.getpid()}.tiff')
print('   the file written from it warns of seams:', 'may have seams' in said, '| each place of the three:', [l.split(': ')[1].split('.')[0] for l in b.splitlines() if l.startswith('  x ')])

# 2. .kinds after two places, the first of them not true
half = lambda p: p.light * (1 + (np.add.outer(np.arange(p.at[1], p.at[1] + p.light.shape[0]), np.zeros(p.light.shape[1])) < 450)[..., None]
                            * p.light.mean())
two, said = quiet(look, half, at=[(300, 200), (300, 800)], size=100)
print('2. two places:', [l.split(': ')[1][:30] for l in said.splitlines() if l.startswith('  x ')], '| .kinds:', two.kinds)

# 3. a file of the desktop's preset Print (Display P3)
p3 = typed(S, 'print-p3.tiff', '--color-space', 'display-p3')
turned = WORK / 'print-p3-upright.tiff'
import tifffile
with tifffile.TiffFile(p3) as t:
    tifffile.imwrite(turned, np.rot90(t.asarray(), 1), photometric='rgb', iccprofile=t.pages[0].tags['InterColorProfile'].value)
plain = develop(S)
h, said = quiet(look, [plain, turned], at=(380, 420), size=100)
u, v = (np.asarray(q, np.float32) / 257 for q in h.arrays[0])
print('3. a Display P3 file beside the plain picture, on the violet mirror:', h.kinds, '| differs by', round(float(np.median(np.abs(u - v).max(2))), 1),
      'of 255 at the middle | profile spoken of:', 'P3' in said or 'profile' in said)

# 4. the whole, reduced: whose pixels?
h, said = quiet(look, S, at='whole', size=300)
w = h.arrays[0][0]
f = np.rot90(cv2.imdecode(np.fromfile(typed(S, 'small.tiff', '--long-edge', '300'), np.uint8), cv2.IMREAD_UNCHANGED)[..., ::-1], 1)
print('4. the whole at 300 px is called', h.kinds, '| values that differ from the export at 300 px:', int((w != f).sum()), 'of', w.size,
      '| by', round(float(np.abs(w.astype(int) - f).max() / 257), 1), 'of 255 at most')

# 5. a merge that was made again under the same name
old = plain.crop((300, 200, 60, 60)).copy()
folder = WORK / 'again'
shutil.rmtree(folder, ignore_errors=True)
m = small.write(folder / 'master.tiff', small.light())
T, _ = quiet(stack, m)
x = quiet(look, T, at=(300, 250), size=100)[0].arrays[0][0]
small.write(m, small.light(soft=True))
y = quiet(look, T, at=(300, 250), size=100)[0].arrays[0][0]
print('5. a new master at the old path gives a new picture:', not np.array_equal(x, y))

# 6. renders: is the count a judgement of the picture?
bad = WORK / 'renders'
shutil.rmtree(bad, ignore_errors=True)
good = small.light()
CURES = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_SITE_HITS': 'reject'}
soft = cv2.GaussianBlur(good, (0, 0), 6)
soft[300:500, 200:400] = 0
for name, light, switches in (('sharp', good, {}), ('blurred-with-a-hole', soft, CURES)):
    f = small.write(bad / name / 'master.tiff', light)
    (f.parent / 'run.json').write_text(json.dumps({'set': switches, 'master_sha256': ph.fingerprint(f), 'exe_sha256': 'x'}))
r, said = quiet(renders, quiet(stack, bad)[0])
print('6. two masters, one sharp with no switch, one blurred by 6 px with a black square of 200 px, its note with three cures:')
print('   ', next(l.strip() for l in said.splitlines() if 'TAKE' in l or 'No master' in l), '| anything said of the hole:', 'BLACK' in said)

# 7. a pale ground: skin that turns to paper
def paper(p):
    a = p.picture
    m = np.clip((a.max(2) - .25) / .05, 0, 1)[..., None]
    return a * m + np.float32([.93, .92, .88]) * (1 - m)
h, said = quiet(look, paper, after='curve', at='whole')
base = plain.whole()[::1].max(2) / 257
gone = ((base > 32) & (base < .25 * 255))
print(f'7. skin laid under paper: {int(gone.sum())} px that show 32 to 63 of 255 in the plain picture are paper now; the look:',
      'speaks of it' if 'WHERE THERE IS LIGHT' in said else 'says nothing', '|', h.kinds)
