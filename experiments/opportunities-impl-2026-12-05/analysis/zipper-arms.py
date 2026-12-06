"""Run render arms of the ladder scarab one after another (restoration off), keep each master, drop
result.tiff, and print the period-2 amplitudes (period2.py) of the zipper's boxes for each.
  python zipper-arms.py <tag>:<K=V,K=V,...> [...]
A tag whose folder already holds a master fails at once (exit 1): delete the folder first."""
import pathlib
import subprocess
import sys
import time

import period2 as p2

R = str(pathlib.Path(__file__).with_name('render.py'))
C = 'D:/StrehlCaptures/stack-1796555766941-2293'
O = pathlib.Path('C:/strehl-scratch/impl-2026-12-05/out')
BOXES = {'site 3 dark side': (4955, 4590, 4995, 4670), 'site 3 near edge': (4944, 4590, 4966, 4670),
         'line site': (4836, 2174, 4852, 2186), 'glint A (worse)': (3856, 1168, 3872, 1184),
         'glint B (worse)': (6000, 3312, 6016, 3328), 'dark C': (1872, 3488, 1888, 3520), 'dark D': (5552, 1248, 5568, 1280)}
for spec in sys.argv[1:]:
    tag, _, env = spec.partition(':')
    kv = [e for e in env.split(',') if e]
    t = time.time()
    r = subprocess.run([sys.executable, R, tag, C, 'STREHL_OPTICAL_RESTORE=off', *kv, '--keep'],
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    print(tag, kv, 'exit', r.returncode, '%.0f s' % (time.time() - t), flush=True)
    (O / tag / 'result.tiff').unlink(missing_ok=True)
    if not (O / tag / 'master.tiff').exists():
        print(r.stdout[-600:])
        continue
    for name, box in BOXES.items():
        rows = p2.box_line(tag, box)
        print('   %-18s ' % name + '  '.join('%s %.4f col %+.4f row %+.4f chk %+.4f' % (n, r_[0], r_[1], r_[2], r_[3])
                                              for n, r_ in zip('RGB', rows)), flush=True)
