import sys, types, pathlib, json, shutil
import numpy as np
import bench; J = sys.modules['bench.judge']; from bench import judge
R = pathlib.Path('G:/strehl-work/tb-review-judge'); S3 = pathlib.Path('G:/strehl-work/tb3-window/store3'); MW = pathlib.Path('G:/strehl-work/qf-pitcard/whole')
P = lambda n: J._photograph(MW/n/'master.tiff')
def m(win, *ms):
    ps = [P(n) for n in ms]; w = J._window(S3/win, ps[0].size).wide
    return J._matrix([w], types.SimpleNamespace(names=['a','b'], base=types.SimpleNamespace(S=ps[0]), masters=tuple(ps)))
a, b = m('beetle','beetle-unset','beetle-cure'), m('beetle','beetle-cure','beetle-unset'); print('either order the same colours:', np.array_equal(a, b))
for w, ms in (('beetle',('scarab-unset','scarab-cure3')), ('scarab',('beetle-unset','beetle-cure')), ('scarab',('second-unset','second-cure')), ('beetle',('beetle-cure','beetle-cure'))):
    try: m(w, *ms); print(w, ms[0], 'TAKEN')
    except Exception as e: print(w, ms[0], 'refused:', str(e)[:190])
W = pathlib.Path(r'C:\strehl-scratch\impl\wt\tb-review-judge\experiments\agent-toolbox-build\judge')
for n in (1, 2):
    r = judge(W/f'reader-{n}.json'); print('old record', n, r.passed, r.before, {k: tuple(v.values()) for k, v in r.table.items() if k in ('by lot','largest')}); print('  ', [l for l in repr(r).splitlines() if 'older than' in l or 'nobody said' in l])
d = judge(R/'d/n1'); x = J.Deck(R/'d/n1')
for t in ('none', '1', '2 or more', 'some'):
    try: print(t, x._split({**{}}, None) and x._split('\n'.join([f'{k}: alike' for k in range(1, d.cards+1)] + [f'{d.cards+1}: {t}']))[1])
    except ValueError as e: print(t, 'refused', str(e)[:70])
rec = (R/'d/n1/record.json').read_text('utf-8')+(R/'d/n2/record.json').read_text('utf-8')+(R/'d/n3/record.json').read_text('utf-8')
from names import gather; import re
print('names in the new records', sum(n.lower() in rec.lower() for n in gather() if len(n) > 5 and n != 'master.tiff'), 'paths', len(re.findall(r'[A-Za-z]:[\\/]|\\\\', rec)))
for k in ('n1','n2'): s = judge(R/'d'/k).sheet(R/f'{k}.png'); print(k, s.codes.shape)
import cv2; cv2.imwrite(str(R/'n1-top.png'), cv2.imread(str(R/'n1.png'))[:900])
