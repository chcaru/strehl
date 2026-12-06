# python e14-hl-clip.py <scratch with hl/ and base/ cubes>
# Clipped photosites in every cached frame, and in two fixed 400 px crops of the green-and-gold scarab.
import json, pathlib, sys
import numpy as np
E = pathlib.Path(sys.argv[1])
PIN = 16383 - 64
for tier in ('hl', 'base'):
    m = json.loads((E / tier / 'meta.json').read_text())
    c = np.load(E / tier / 'cube.npy', mmap_mode='r')
    tot, reg, worst = [], [], (0, None)
    for i in range(len(m['frames'])):
        f = np.asarray(c[i])
        n = int((f >= PIN).sum())
        r = int((f[2651:3051, 4042:4442] >= PIN).sum()) + int((f[3941:4341, 4701:5101] >= PIN).sum())
        tot.append(n); reg.append(r)
        if n > worst[0]:
            worst = (n, m['frames'][i]['plane'])
    tot, reg = np.array(tot), np.array(reg)
    print(tier, 'frames', len(tot), 'frames with any clipped site', int((tot > 0).sum()),
          'clipped sites per frame median', int(np.median(tot)), 'max', int(tot.max()), 'at plane', worst[1],
          '| in the two stripe crops: frames with clipping', int((reg > 0).sum()), 'max sites', int(reg.max()))
