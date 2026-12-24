"""Runs three other designers' compositions as texts and compares them with their own output, in codes of 255.
    python compare.py tone | light | material
Their worktrees and work folders are only read; their scripts are run from a copy in scratch."""
import sys, os, shutil, importlib.util, time
sys.dont_write_bytecode = True
os.environ['NUMBA_CACHE_DIR'] = 'G:/strehl-work/tb3-language/printed/numba'
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, HERE + '/..']
import cv2, numpy as np, tifffile
from common import EXE, R, MASTERS
from look import *
SCRATCH = 'G:/strehl-work/tb3-language/printed/'
os.makedirs(SCRATCH, exist_ok=True)
WT, G_ = R + 'wt/', 'G:/strehl-work/'

def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m
text = lambda n: load(f'{HERE}/{n}.py', n.replace('-', '_'))
with tifffile.TiffFile(MASTERS['jewel']) as t: NOTE = t.pages[0].tags['ImageDescription'].value

def lay(s, name, rgb, **fields):
    """Opens an array as a picture, and fields on its own grid."""
    p = f'{SCRATCH}{name}.tiff'
    tifffile.imwrite(p, np.ascontiguousarray(rgb, np.float32), photometric='rgb', description=NOTE, metadata=None)
    s.open(name, p, levels=1); os.remove(p)
    for k, v in fields.items():
        q = SCRATCH + 'f.raw'; np.ascontiguousarray(v, np.float32).tofile(q)
        s.fields.add(f'{name}.{k}'); s.ask(cmd='field', name=f'{name}.{k}', path=q, w=rgb.shape[1], h=rgb.shape[0], level=0)
        os.remove(q)
code = lambda v: (np.clip(v, 0, 1) * 255 + .5).astype(np.uint8)
def told(what, a, b, mask=None):
    """a: the text's codes, b: the designer's."""
    d = np.abs(a.astype(int) - b.astype(int))
    if mask is not None: d = d[mask]
    print(f'{what}: {(d > 0).sum()} of {d.size} codes differ ({(d > 0).mean():.4%}), largest {d.max()}, over 1 code {(d > 1).mean():.4%}, over 3 codes {(d > 3).mean():.4%}, 99.9 % within {np.percentile(d, 99.9):.0f}', flush=True)

def tone(s):
    T = text('still-black'); K = load(WT + 'tb3-tone-and-colour/experiments/agent-toolbox-3/tone-and-colour/kit.py', 'tone_kit')
    import json
    W = G_ + 'tb3-tone-and-colour/'
    h = json.load(open(WT + 'tb3-tone-and-colour/experiments/agent-toolbox-3/tone-and-colour/sternocera-solved.json'))
    up = lambda n: np.rot90(np.load(W + f'prep/{n}.npy')).copy()
    rgb, animal = up('stern-4'), up('stern-seen4')
    t = time.time(); p = K.parts(rgb, animal); print(f'their parts, whole animal at a quarter: {time.time() - t:.1f} s')
    for r in (3, 10):
        y, x = np.nonzero(K._disc(r)); T.DISCS[r] = [(int(a) - r, int(b) - r) for a, b in zip(x, y)]
    lay(s, 'black', rgb, animal=animal, fine=p['fine'], small=p['small'], body=p['body'], level=p['B'])
    theirs = code(K.enc(K.develop(p, h, K.WEB)))
    given = T.given
    fed = lambda w, **k: T.coded(T.developed(w, *[given(w, n) for n in ('fine', 'small', 'body', 'level')], p['mid'], given(w, 'animal'), **{**h, **k}))
    told('developing only, their parts handed in, whole picture', code(s.run(fed, 'black')), theirs); print('   ', s.last['steps'], 'steps,', round(s.last['run_ms']), 'ms, word', s.last['word'])
    r = [250, 900, 1050, 1500]; cut = np.s_[r[1]:r[3], r[0]:r[2]]
    for steps in ((8, 8), (24, 60), (60, 200)):
        whole = lambda w: T.coded(T.still_black(w, p['mid'], steps, **h))
        t = time.time(); v = code(s.run(whole, 'black', rect=r)); print(f'    {s.last["steps"]} steps, {time.time() - t:.1f} s')
        told(f'the whole text, regrowing {steps} times, 800 x 600 places at 250, 900', v, theirs[cut])
        if steps == (24, 60): save_row('tone', theirs[cut], v)
    for rr in ([0, 0, 1584, 2376],):
        t = time.time(); v = s.run(lambda w: T.parts(w, (24, 60))[3], 'black', rect=rr)[..., 0]
        w = animal > .5; mid = float(np.median(v[w])); print(f'    usual level measured by the text {mid:.4f}, theirs {p["mid"]:.4f}, {time.time() - t:.1f} s')
    # The aim: one handle, the others as the designer's solver left them.
    q = K.sample(p); wanted = K.read(q, h, K.WEB, [('skin', 'q50')])['skin', 'q50']; m = K.masks(p)['skin'] & (p['w'] > 0)
    others = {k: v for k, v in h.items() if k != 'lift'}
    def read(lift):
        v = s.run(lambda w: T.lightness(T.developed(w, *[given(w, n) for n in ('fine', 'small', 'body', 'level')], p['mid'], given(w, 'animal'), lift=0., **others)), 'black', lift=lift)
        return float(np.median(v[..., 0][m]))
    t = time.time(); found = T.aim(read, 'lift', wanted, -4, 14)
    print(f'aim, skin median at {wanted:.2f}: lift {found:.4f}, their solver {h["lift"]:.4f}; {time.time() - t:.1f} s; the text reads {read(found):.2f}')
    # Native: their four fields read between the places by the door.
    o = np.load(W + 'full-solved.npy', mmap_mode='r'); m = tifffile.memmap(MASTERS['jewel'], mode='r')
    for n, (x, y) in {'green-mirror': (1700, 5500), 'leg': (5500, 2950), 'pits': (3700, 2600)}.items():
        v = np.maximum(np.array(np.rot90(m)[y:y + 380, x:x + 380]), 0)
        X, Y = np.meshgrid(np.arange(x, x + 380, dtype=np.float32), np.arange(y, y + 380, dtype=np.float32))
        read4 = lambda g: cv2.remap(g, (X + .5) / 4 - .5, (Y + .5) / 4 - .5, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        lay(s, 'piece', v, animal=read4(p['alpha']), body=read4(p['body']), both=read4(p['small'] - p['fine'] + p['body']), level=read4(p['B']))
        def native(w):
            n = greatest(w.light); body = low(given(w, 'body'), n)
            return T.coded(T.developed(w, clip(n - given(w, 'both'), 0.0, n - body), n - body, body, given(w, 'level'), p['mid'], given(w, 'animal'), **h))
        told(f'native, 380 x 380 at {x}, {y} ({n}), against their full-size file', code(s.run(native, 'piece')), np.rot90(o)[y:y + 380, x:x + 380])

def light(s):
    T = text('even-light'); D = G_ + 'tb3-form-and-light/'
    a = np.load(D + 'data/ggs-m4.npy'); F = np.load(D + 'data/ggs-form-8-1.6-.npz'); m = F['m']; H, W = m.shape
    lum4 = a @ np.array([.2126, .7152, .0722], np.float32)
    box = cv2.resize(np.log2(np.maximum(lum4, 1e-5)).astype(np.float32), (W, H), interpolation=cv2.INTER_AREA)
    pad = 40; P = lambda v: np.pad(v, pad)
    lay(s, 'cells', np.stack([P(box), P(m * 1.), P(box) * 0], -1))
    t = time.time(); f = s.run(T.cells, 'cells')[pad:-pad, pad:-pad]; print(f'cells: {s.last["steps"]} steps, {time.time() - t:.1f} s, usual level {list(s.pins.values())}')
    cubic = lambda q, x0, y0, w, h, lev: cv2.remap(np.ascontiguousarray(q, np.float32), *[((g + .5) * lev + o) / 16 - .5 for g, o in zip(np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32)), (x0, y0))], cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    lay(s, 'quarter', a); v = s.run(T.ground, 'quarter')[..., 0]
    black = max(float(np.percentile(v[cubic(m * 1., 0, 0, a.shape[1], a.shape[0], 4) < .01], 99)) * 1.3, 1e-5)
    M = tifffile.memmap(R + 'qf-hazerule/runs/u-ggs/master.tiff', mode='r')
    for x, y in ((4900, 4100), (2150, 4850), (4450, 700)):
        x0, y0, n = x - 160, y - 160, 720
        lay(s, 'piece', np.array(M[y0:y0 + n, x0:x0 + n]), **{k: cubic(f[..., i], x0, y0, n, n, 1) for i, k in enumerate(('gain', 'beside', 'inside', 'near', 'far'))})
        t = time.time(); v = s.run(lambda w: T.seen(T.even(w, black), 2.1), 'piece', rect=[160, 160, 560, 560]); dt = time.time() - t
        sheet = cv2.imread(f'{D}out/moved-ggs-{x}-{y}.png')[..., ::-1]
        told(f'even light, native 400 x 400 at {x}, {y}, against their sheet', code(v), sheet[:, 408:808]); print(f'    {s.last["steps"]} steps, {dt:.2f} s, word {s.last["word"]}')
        if x == 4900: save_row('light', sheet[:, 408:808], code(v))

def material(s):
    T = text('without-losing-the-sparkle'); C = SCRATCH + 'material/'; os.makedirs(C, exist_ok=True)
    for f in ('tree.py', 'kit.py'): shutil.copy(WT + 'tb3-material/experiments/agent-toolbox-3/material/' + f, C + f)
    tree, kit = load(C + 'tree.py', 'tree'), load(C + 'kit.py', 'material_kit')
    q = np.rot90(np.load(G_ + 'tb3-material/q/stern-2.npy', mmap_mode='r')); k = np.load(G_ + 'tb3-material/q/stern-keep.npy', mmap_mode='r')
    h, w = k.shape[0] // 2, k.shape[1] // 2
    k = np.rot90(np.asarray(k[:h * 2, :w * 2], np.float32).reshape(h, 2, w, 2).mean((1, 3)) / 255)
    for x, y in ((1300, 1150), (700, 1900), (1500, 2700)):
        cut = np.s_[y - 300:y + 700, x - 300:x + 700]; raw, keep = np.array(q[cut]), np.array(k[cut])
        # Their form.py, line for line, on this piece.
        g = np.maximum(raw - 2.9e-4, 0); l = kit.lum(g); UM = 2 * kit.PITCH / kit.LIFE['stern']
        t = tree.Tree(l, shots=8); dia, wide = 2 * np.sqrt(t.area / np.pi) * UM, t.width * UM
        hi = t.top.astype(np.int32) - t.base.astype(np.int32); ratio = tree.unlevel(t.top.astype(np.float32), 8) / np.maximum(tree.unlevel(t.base.astype(np.float32), 8), 1e-6)
        th, rows = t.pick((dia < 220) & (wide < 60) & (hi > 6) & (ratio > 1.25))
        form = np.maximum(t.regain(t.spread(th, (rows, np.zeros(len(rows), np.float32)))), 0)
        B = lambda a, z: cv2.GaussianBlur(a, (0, 0), z)
        col, body = g / np.maximum(l, 1e-9)[..., None], (keep > .5).astype(np.float32)
        fc = B(g * (form / np.maximum(l, 1e-9))[..., None] * body[..., None], 5) / np.maximum(B(form * body, 5), 1e-9)[..., None]
        both = fc * B(.3 * np.power(np.maximum(form, 0) / .3, .62), 1.)[..., None] + col * (l - form)[..., None] * 3
        c = np.s_[300:700, 300:700]; theirs = kit.show(both, .3, keep)[c]
        lay(s, 'piece', raw, keep=keep, form=form); r = [300, 300, 700, 700]
        a = code(s.run(lambda w: T.seen(T.together(w, T.handed(w)), given_(w, 'keep')), 'piece', rect=r)); steps = s.last['steps']; word = s.last['word']
        told(f'form handed in, half size 400 x 400 at {x}, {y}', a, theirs); print(f'    {steps} steps, word {word}, {len(rows)} things')
        b = code(s.run(lambda w: T.seen(T.together(w, T.by_opening(w)), given_(w, 'keep')), 'piece', rect=r))
        told('  form by an opening of 11 places, said wholly in the calculus', b, theirs)
        if x == 1300: save_row('material', theirs, a, b)

def save_row(name, *a):
    from PIL import Image
    Image.fromarray(np.concatenate([np.concatenate([v, np.full_like(v[:, :8], 255)], 1) for v in a], 1)[:, :-8]).save(f'{HERE}/{name}.png')

s = Session(EXE)
given_ = lambda w, n: w.field(f'{w.name}.{n}', w.g.zoom)
for k in sys.argv[1:]: print('==', k); globals()[k](s)
s.close()
