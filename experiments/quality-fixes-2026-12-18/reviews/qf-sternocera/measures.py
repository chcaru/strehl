"""The review's measures in one turn of the lock: python locked.py measures 27 python measures.py"""
import subprocess
import sys

S = 'C:/strehl-scratch/impl/qf-review-sternocera/'
Q = 'C:/strehl-scratch/impl/qf-sternocera/stage-c/'
o = S + 'out/%s/master.tiff'
com = [o % 'Bu', Q + 'out/A/master.tiff', Q + 'out/B/result.depth.tif', Q + 'pic/plate-master.tiff.member-body.npy', '3=' + o % 'B3u']
thin = ['6=' + o % 'B6u', '12=' + o % 'B12u']
for c in (['dose.py', S + 'dose-u.json', '64', *com, *thin], ['dose.py', S + 'dose-u32.json', '32', *com, *thin], ['dose.py', S + 'dose-plant.json', '64', *com, 'plant'], ['optics.py', S + 'optics.npz'],
          ['opticsread.py', S + 'optics.npz', S + 'optics.json'],
          ['glintown.py', S + 'glintown.json', *['p%d=%sone/p%d.tiff' % (p, Q, p) for p in (98, 102, 104, 106, 108, 110, 112)], '--', 'default=' + Q + 'out/A/master.tiff', 'off=' + Q + 'out/Anolayer/master.tiff']):
    print(c[:2], subprocess.run([sys.executable, *c]).returncode, flush=True)
