"""Why one rule gives 36 and 9 to the author and 26 and 17 here: it asks one px of each 8 px cell. The rule of r19 (mean colour) with the asked column moved by 4 (the file lies 44 columns off the array, 44 = 5 x 8 + 4), and the share of all px."""
import re
from base3 import *
src = (pathlib.Path(__file__).parent / 'r19-grid.py').read_text('utf-8').replace('from base import *', ''); src = src[:src.index("D = np.load(")]
for start, name in (('4::8, 4::8', 'as here'), ('4::8, 0::8', 'as in the file frame'), ('::1, ::1', 'every px, over 64')):
    s = src.replace('[4::8, 4::8]', f'[{start}]'); s = s if start != '::1, ::1' else s.replace('p = (int(n * 8 + 4), int(m * 8 + 4 + lo + Y)); got[p] = max(got.get(p, 0), float(A_[m * 8 + 4, n * 8 + 4] / max(L[m * 8 + 4, n * 8 + 4], 1e-4)) * 100)', 'p = (int(n), int(m + lo + Y)); got[p] = 1')
    if start == '4::8, 0::8': s = s.replace('n * 8 + 4', 'n * 8')
    g = dict(globals()); exec(compile(s, 'r', 'exec'), g); print(name, [(n, round(len(g['rule'](n, False)) / (64 if 'every' in name else 1), 1)) for n in ('newer', 'first', 'nogrid', 'candidate')])
P_ = ((2492, 4504), (3115, 5578), (3351, 5704), (4068, 5267), (3356, 5715)); N, C = arr(NEWER), arr(BOTH); print('edge lights: the most by which any px within 5 of them is brighter than in the newer final', [round(float((crop(C, x, y, 5) - crop(N, x, y, 5)).max()), 1) for x, y in P_])
