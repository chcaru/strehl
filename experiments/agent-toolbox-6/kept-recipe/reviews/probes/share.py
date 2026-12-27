import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import ast, glob, io, tokenize, json, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
R = 'C:/strehl-scratch/impl/wt/tb-review-kept-recipe/'
for n in ('outline', 'shown'):
    a = np.asarray(Image.open(R + f'finishes/green-scarab-a2/chosen/{n}.png')); print(n, a.shape, a.dtype, 'over 0: %.2f %%' % (100 * (a > 0).mean()), int((a > 0).sum()), 'px')
o = a if False else np.asarray(Image.open(R + 'finishes/green-scarab-a2/chosen/outline.png')); o = o if o.ndim == 2 else o.max(2)
r, c = np.flatnonzero(o.any(1)), np.flatnonzero(o.any(0)); H, W = r[-1] - r[0] + 801, c[-1] - c[0] + 801
print('box', r[0], r[-1], c[0], c[-1], 'frame with 400 px', H, W, 'px', H * W, 'animal share of the frame %.1f %%' % (100 * (o > 0).sum() / (H * W)))
m = np.load('G:/strehl-work/qf-scarabglints/mixed-TRIAL-3/mask.npy', mmap_mode='r'); print('glint mask', m.shape, 'px', int((m > 0).sum()), '%.3f %% of the picture, %.2f %% of the animal' % (100 * (m > 0).mean(), 100 * (m > 0).sum() / (o > 0).sum()))
tiles = np.add.reduceat(np.add.reduceat((np.asarray(m) > 0).astype(np.int32), range(0, m.shape[0], 256), 0), range(0, m.shape[1], 256), 1); print('tiles touched', int((tiles > 0).sum()), 'of', tiles.size, 'as a layer', int((tiles > 0).sum()) * 65536 * 8 / 1e6, 'MB')
total = code = doc = com = blank = 0
for f in glob.glob(R + 'scripts/bench/*.py'):
    s = open(f, encoding='utf-8').read(); L = s.splitlines(); total += len(L); D = set()
    for n in ast.walk(ast.parse(s)):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef, ast.Module, ast.AsyncFunctionDef)) and ast.get_docstring(n, clean=False) is not None:
            d = n.body[0]; D |= set(range(d.lineno, d.end_lineno + 1))
    for i, l in enumerate(L, 1):
        if i in D: doc += 1
        elif not l.strip(): blank += 1
        elif l.lstrip().startswith('#'): com += 1
        else: code += 1
print('bench', total, 'lines: code', code, 'help text', doc, 'comments', com, 'blank', blank)
