"""Question 3: when does the strongest site of pass B switch on?   python hotonset.py X Y  (first shot of every plane; excess over the mean of the four nearest greens or reds/blues)"""
import sys

sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-c25/experiments/quality-fixes-2026-12-18/qf-hotsites/scripts')
sys.dont_write_bytecode = True
import hs  # noqa: E402

hs.ROOT = __import__('pathlib').Path('C:/strehl-scratch/impl/qf-review-sternocera')
hs.TOOL = 'C:/strehl-scratch/impl/qf-hotsites/bin/strehl-raw-archive.exe'
CAP = 'C:/strehl-scratch/impl/rig/caps/sternocera/stack-1798032169768-651'
x, y = map(int, sys.argv[1:3])
g = [q for q in hs.groups(CAP) if q['tier'] == 'base'][:60]
o = [(1, 1), (1, -1), (-1, 1), (-1, -1)] if (x + y) % 2 else [(2, 0), (-2, 0), (0, 2), (0, -2)]
v = [int(a[y, x]) - round(sum(int(a[y + p, x + q]) for p, q in o) / 4) for a in hs.frames(CAP, [q['files'][0] for q in g])]
print('excess by plane, 0 to 59:', v)
