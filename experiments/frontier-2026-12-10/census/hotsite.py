"""Census lane: is a speck on the ground a fixed photosite? For a master position, the sensor position through
the render's map in several planes, and the brightest raw photosite within 12 px of it in member 0 and member 2
of each plane's base group (raw DN above black, its sensor coordinates, the median of the neighbourhood).
A hot site reads the same sensor coordinates in every frame, in both members, whatever the plane.

  python hotsite.py <tag> <stack> <X> <Y> planes=40,90,140
"""
import pathlib, sys
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import frames
pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
tag, stack, X, Y = pos[0], pos[1], float(pos[2]), float(pos[3])
P = frames.Placer(tag, stack)
for k in [int(v) for v in kv['planes'].split(',')]:
    sx, sy = P.to_sensor(k, np.array([X]), np.array([Y]))
    cx, cy = int(round(sx[0])), int(round(sy[0]))
    files = P.groups[k + 1]['files'] if (k + 1) in P.groups else None
    if files is None:
        print('plane', k, 'no group'); continue
    for mi in (0, 2):
        cfa, cl, colour, wb = frames.decode(stack, files[mi], frames.SCR / 'tmp' / 'hot')
        w = cfa[cy - 12:cy + 13, cx - 12:cx + 13]
        j = np.unravel_index(np.argmax(w), w.shape)
        print('plane %3d member %d: predicted sensor (%.1f, %.1f); brightest site (%d, %d) %s = %.0f DN, neighbourhood median %.1f, second brightest %.0f' % (
            k, mi, sx[0], sy[0], cx - 12 + j[1], cy - 12 + j[0], colour[(cy - 12 + j[0]) % 2, (cx - 12 + j[1]) % 2], w[j], np.median(w), np.sort(w.ravel())[-2]))
