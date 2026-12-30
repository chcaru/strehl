"""The two tests that the author changed after a red, in their old form and their new one, on the code as it stands.

The test on the edge under a leg that left: each of its four changes by itself. The old form is the one that the author's workshop kept: the leg named 22 px wide to each side, only the old place asked, light from 20 steps on, no px of slack.
The test of R1: each bone held to 20 degrees (old) and to its own angle (new); and, as the line asks, the joints by themselves and the whole leg with no part left out."""
import importlib
import itertools

import made as M                                        # noqa: F401: sets the paths
import cv2
import numpy as np

T = importlib.import_module('test-bench-retouch')
T.Moves.setUpClass()
m, J = T.Moves('test_where_light_came_from'), T.JO
Y, X = (v.astype(float) for v in np.mgrid[0:560, 0:720])
r = np.hypot(X - 360, (Y - 260) / 1.6)
t = np.linspace(0, 2 * np.pi, 90, endpoint=False)
to = m.turned(35, 35, 35)
old_place, both = m.inside(m.left, 22) & ~m.inside(to, 24), (m.inside(m.left, 22) | m.inside(to, 24)) & ~m.inside(to, 18)


def wrong(b, light, slack):
    lit = b > light * 257
    return (lit & (r > 91) | ~lit & (r < 89)) if slack else lit != (r < 89.67)


first, plain = m.a.max(-1), (X > 360) & (Y > 400)
print('the picture before any move, on a stretch of outline with no leg:', {(q, s): int((wrong(first, q, s) & plain).sum()) for q in (20, 50) for s in (0, 1)}, 'px wrong by (light from, slack)')
for wide in (22, 17):
    parts = {'trunk': dict(points=[(360 + 90 * np.cos(v), 260 + 144 * np.sin(v)) for v in t]), 'leg': dict(points=T.round_(m.left, wide), hangs_on='trunk', joints=m.left)}
    b = m.read(T.retouch(m.file, T.bench.field(m.file, 'body', parts)['leg'], joints=to, out=m.out(), why='from the root')).max(-1)
    for (where, asked), light, slack in itertools.product((('old place', old_place), ('both places', both)), (20, 50), (0, 1)):
        print(f'named {wide}, {where}, light from {light}, slack {slack}: {int((wrong(b, light, slack) & asked).sum())} px wrong; under 10 is asked', flush=True)

to = m.turned(0, 20, -5)
forth = T.retouch(m.file, m.leg(), joints=to, out=m.out(), why='forth')
bare = m.to / 'bare.tiff'
bare.write_bytes(open(forth.file, 'rb').read())
back = T.retouch(bare, T.bench.field(bare, 'left leg', T.round_(to), joints=to, edge=2), joints=m.left, out=m.out(), why='back')
off = np.abs(m.read(back).astype(float) - m.a).max(-1) / 257


def stiff(d):
    c, z = np.cos(np.radians(d)), np.sin(np.radians(d))
    go = lambda a, z: np.rint(np.clip(cv2.remap(np.float32(a), np.float32(200 + c * (X - 200) + z * (Y - 300)), np.float32(300 - z * (X - 200) + c * (Y - 300)), cv2.INTER_LANCZOS4), 0, 65535))
    return np.abs(go(go(m.a, z), -z) - m.a).max(-1) / 257


on, B = m.inside(m.left), J.Bend(m.left, to)
bone = np.zeros(on.shape, int)
bone[on] = [B.bone(x, y) for x, y in zip(X[on], Y[on])]
near = lambda k: on & (np.hypot(X - m.left[k][0], Y - m.left[k][1]) < 1.5 * 16.5)
root = np.hypot(X - m.left[0][0], Y - m.left[0][1]) > 50
ref = {d: stiff(d) for d in (0, 5, 20, 25)}
own = np.choose(bone, [ref[0], ref[20], ref[5]])
for name, px in (('whole leg, off the shoulder as the test has it', on & root), ('whole leg, by the line', on), ('bone 2', on & (bone == 1) & ~near(1) & ~near(2)), ('bone 3', on & (bone == 2) & ~near(2)), ('joint 2, bends by 20', near(1)), ('joint 3, bends by 25', near(2))):
    for how, z in (('its own angle', own), ('20 degrees', ref[20]), ('25 degrees', ref[25])):
        rms, most = (lambda e: np.sqrt((e[px] ** 2).mean())), (lambda e: np.percentile(e[px], 99))
        print(f'{name}: rms {rms(off) / rms(z):.2f}, 99th {most(off) / most(z):.2f} of the stiff turn by {how}; 1.25 is asked', flush=True)
T.Moves.tearDownClass()
