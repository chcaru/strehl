"""qf-fringes stage 2: my raw decode against the engine's, sample for sample. python -I decode.py <raw .straw> <engine sensor master .tiff>
The engine's side is a stack of that one frame, written as merged sensor planes before white balance and demosaic."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np, tifffile, raws
a = raws.raw(sys.argv[1])[8:-8, 8:-8]; b = tifffile.imread(sys.argv[2]); d = b - np.maximum(a, 0); print('shape', a.shape, b.shape, 'black out', a.min(), a.max(), b.min(), b.max())
for y in (0, 1):
    for x in (0, 1):
        e = d[y::2, x::2]; m = a[y::2, x::2]; print('site (%d,%d): |difference| median %.4f, 99.9 %% %.4f, largest %.1f DN; over 0.5 DN: %d of %d, of which raw above 13,000: %d' % (x, y, np.median(abs(e)), np.percentile(abs(e), 99.9), abs(e).max(), (abs(e) > .5).sum(), e.size, ((abs(e) > .5) & (m > 13000)).sum()))
print('shifted one photosite the median difference is %.1f DN (the check can fail)' % np.median(abs(b[:, 1:] - np.maximum(a[:, :-1], 0))[a[:, :-1] > 200]))
