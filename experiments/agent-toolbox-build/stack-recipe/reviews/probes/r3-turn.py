"""What the second run of the rows costs for one merge as large as a real one: 9504 x 6336 px, three 32-bit values. The PC is not quiet."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(4)
import time; from pathlib import Path; import shutil, tempfile
sys.path.insert(0, r'G:\strehl-work\tb-review-stackrecipe\lanecopy\scripts')
import numpy as np, tifffile
from bench import withstack_make as make
at = Path(tempfile.mkdtemp()); (at / 'a').mkdir(); (at / 'b').mkdir()
a = np.random.default_rng(1).random((6336, 9504, 3), 'f4'); tifffile.imwrite(at / 'a/m.tiff', a, photometric='rgb'); del a
make.recipe = lambda f: {'merge': [{'name': 'm'}]}
t = time.perf_counter(); make.turn(at, at / 'a', at / 'b'); print(f"turn: {time.perf_counter() - t:.1f} s, {(at / 'b/m.tiff').stat().st_size / 1e6:.0f} MB more")
shutil.copyfile(at / 'a/m.tiff', at / 'a/final.tiff'); shutil.copyfile(at / 'b/m.tiff', at / 'b/final.tiff')
t = time.perf_counter(); r = make.alike(make.pixels(at / 'a/final.tiff'), make.pixels(at / 'b/final.tiff')); print(f'compare one picture of that size: {time.perf_counter() - t:.1f} s, {r}')
shutil.rmtree(at)
