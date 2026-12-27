"""Holds the engine's pictures against the one of Python's mix, by pass-lines.md: python -B hold.py [own | given]"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import pathlib                                                                  # noqa: E402
import numpy as np, tifffile                                                    # noqa: E401,E402
G = pathlib.Path('G:/strehl-work/tb-review-kept-recipe/probe'); D = G / (sys.argv[1] if len(sys.argv) > 1 else 'own')
read = lambda n: tifffile.imread(D / f'{n}.tif').astype(np.int32)
was, inside = read('python'), np.load(G / 'mask.npy') > 0
for n in ('kept', 'no-layer', 'kept-moved', 'kept-brighter'):
    d = np.abs(read(n) - was).max(2)
    print(f'{n:14} under the mask: most {d[inside].max():6}, 99 % {np.quantile(d[inside], .99):8.1f}, px over 16: {int((d[inside] > 16).sum()):6} of {int(inside.sum())}'
          f'; outside: most {d[~inside].max():5}, px that differ {int((d[~inside] > 0).sum())}   -> line 1 {"HOLDS" if d.max() <= 16 else "fails"}, line 2 {"HOLDS" if not d[~inside].any() else "fails"}')
for n in ('kept-one-byte', 'kept-missing', 'kept-other-size'):
    print(f'{n:16} {"A PICTURE WAS WRITTEN" if (D / f"{n}.tif").exists() else "refused, no picture"}')
