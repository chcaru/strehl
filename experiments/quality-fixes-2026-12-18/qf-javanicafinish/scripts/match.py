"""The exposure at which a second master develops as bright as the first, and its recipe with Adaptive measured on it.

    python match.py <first master> <its recipe> <second master> <out recipe>

Light: the ratio of the two masters' luminance at the quantiles 0.4 to 0.95 (the same animal in nearly the same frame), its median.
Develop divides by each master's own white level, so exposure = the first's + log2(white2 / white1 / light ratio).
"""
import json
import pathlib
import re
import subprocess
import sys

import numpy as np
import tifffile

import adaptive as A

m1, r1, m2, out = sys.argv[1:]
q = [np.quantile((np.asarray(tifffile.memmap(m)[::5, ::5]) @ A.LUM), np.linspace(.4, .95, 12)) for m in (m1, m2)]
ratio = q[1] / q[0]
print('light of the second over the first by quantile', np.round(ratio, 3))
wm = [json.loads(re.search(r'DisplayBaseline: (\{.*?\})', tifffile.TiffFile(m).pages[0].tags['ImageDescription'].value)[1])['white'] for m in (m1, m2)]
ev = json.load(open(r1))['global']['exposure'] + float(np.log2(wm[1] / wm[0] / np.median(ratio)))
print('white levels', wm, 'exposure', round(ev, 4), flush=True)
subprocess.run([sys.executable, '-B', str(pathlib.Path(__file__).with_name('adaptive.py')), 'make', m2, r1, '%.4f' % ev, out], check=True)
