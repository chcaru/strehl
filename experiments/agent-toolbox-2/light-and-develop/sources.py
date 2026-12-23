"""The light sources that coverage.py and relight.py share: unit directions from the subject to points of each source."""
import numpy as np

deg = np.degrees


def ball(n=6000):
    i = np.arange(n) + .5
    ph, z = np.pi * (1 + 5 ** .5) * i, 1 - 2 * i / n
    return np.stack([np.cos(ph) * np.sqrt(1 - z * z), np.sin(ph) * np.sqrt(1 - z * z), z], -1)


B = ball()
bz, ba = deg(np.arccos(B[:, 2])), deg(np.arctan2(-B[:, 1], B[:, 0]))


def panel(dist, up, wide, high, side):
    e = np.radians(up)
    c = np.array([side * np.cos(e), 0, np.sin(e)]) * dist
    u, v = np.array([0, 1, 0]), np.array([-side * np.sin(e), 0, np.cos(e)])
    a, b = np.meshgrid(np.linspace(-.5, .5, 40) * wide, np.linspace(-.5, .5, 30) * high)
    q = c + a.reshape(-1, 1) * u + b.reshape(-1, 1) * v
    return q / np.linalg.norm(q, axis=1, keepdims=True)


guide = lambda z, a: np.array([[np.sin(np.radians(z)) * np.cos(np.radians(a)), -np.sin(np.radians(z)) * np.sin(np.radians(a)), np.cos(np.radians(z))]])      # noqa: E731
LENS = 14      # degrees round the view axis that the lens itself hides (assumed: 45 mm radius at 180 mm)
free = bz > LENS
src = {
    'today: two spots': np.vstack([guide(61, 28), guide(38, 166)]),
    'plan: two panels 300 x 200 mm at 200 mm, 35 up': np.vstack([panel(200, 35, 300, 200, 1), panel(200, 35, 300, 200, -1)]),
    'the same panels, 55 up': np.vstack([panel(200, 55, 300, 200, 1), panel(200, 55, 300, 200, -1)]),
    'plan plus a panel behind the tail, 40 up': None, 'plan plus one before the head, 40 up': None,
    'drum: all sky from 14 to 60 off the axis': B[free & (bz < 60)],
    'drum to the bench: 14 to 90': B[free & (bz < 90)],
    'drum and a light bench: 14 to 125': B[free & (bz < 125)],
}
rot = np.array([[0, 1, 0], [-1, 0, 0], [0, 0, 1.]])
P = src['plan: two panels 300 x 200 mm at 200 mm, 35 up']
src['plan plus a panel behind the tail, 40 up'] = np.vstack([P, panel(200, 40, 300, 200, 1) @ rot])       # y down: the tail
src['plan plus one before the head, 40 up'] = np.vstack([P, panel(200, 40, 300, 200, -1) @ rot])
SHOW = ['today: two spots', 'plan: two panels 300 x 200 mm at 200 mm, 35 up', 'the same panels, 55 up', 'drum to the bench: 14 to 90']


def solid(q):
    """Share of the sphere within 4 degrees of the source, times 4 pi."""
    c = np.full(len(B), -1.0)
    for i in range(0, len(q), 500):
        c = np.maximum(c, (B @ q[i:i + 500].T).max(1))
    return max((c > np.cos(np.radians(4))).mean() * 4 * np.pi, 1e-6)
