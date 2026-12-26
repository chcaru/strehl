"""Lines L, H2, P of round 4, from the finished arrays and the single sharp shots (shots.py of `qf-glintrule`).
    python -B run.py shots places <file.json>    first, for the cuts
    python -B lines.py"""
from run import *                                                                 # noqa: F403
import cv2
from scipy import ndimage as nd

exec(edited('places.py').split("if __name__ == '__main__':")[0])
hp = lambda c: (lambda q: q - nd.gaussian_filter(q, 1.5))(c[..., 1].astype(float))[24:37, 24:37]
full = lambda a: cv2.GaussianBlur(np.asarray(a, 'f4'), (0, 0), 2)


def cut(v, name, x, y, r):
    X, Y = corner(name)
    return up(v)[y - Y - r:y - Y + r + 1, x - X - r:x - X + r + 1]


LAYER = {a: 'today, no layer' if 'no layer' in a else 'today' for a in ARMS['dragonfly']}
for word, x, y in (('lost hair', 1844, 5569), ('beads', 2727, 2656), ('seam', 2745, 2831), ('hair', 1820, 5552), ('ridge', 3155, 4707)):
    z = np.load(OUT / 'dragonfly/cuts' / ('%d-%d.npz' % (x, y)))
    s = hp(z['cut'][45:106, 45:106])
    say = []
    for a in ARMS['dragonfly']:
        o, v = hp(cut(arm('dragonfly', LAYER[a]), 'dragonfly', x, y, 30)), hp(cut(arm('dragonfly', a), 'dragonfly', x, y, 30))
        say.append('%s %.2f %.2f' % (a, (v * o).sum() / (o * o).sum(), (v * s).sum() / (s * s).sum()))
    print('L %s %d,%d plane %d; share of today\'s with the same layer, of the sharp shot: ' % (word, x, y, z['plane']), ' | '.join(say), flush=True)
x, y = 2392, 4741
z = np.load(OUT / 'dragonfly/cuts' / ('%d-%d.npz' % (x, y)))
say = lambda c: '/'.join('%.0f' % (14848 * v) for v in np.median(c[c.shape[0] // 2 - 6:c.shape[0] // 2 + 7, c.shape[1] // 2 - 6:c.shape[1] // 2 + 7].reshape(-1, 3), 0))
print('P %d,%d plane %d, middle of 13 x 13 px, DN: shot %s | ' % (x, y, z['plane'], say(z['cut'])), ' | '.join('%s %s' % (a, say(cut(arm('dragonfly', a), 'dragonfly', x, y, 6))) for a in ARMS['dragonfly']))
S = photograph('beetle')
with render.held('lines-beetle', 14):
    for x, y in ((5062, 3605), (4345, 4118), (4042, 3826)):
        z = np.load(OUT / 'beetle/cuts' / ('%d-%d.npz' % (x, y)))
        t = full(drawn('beetle', S, laid([(x - 75, y - 75, z['cut'])]), (x - 40, y - 40, 80, 80), 'as developed'))
        X, Y = corner('beetle')
        disc = np.hypot(*np.mgrid[-40:40, -40:40]) <= 12
        far = {}
        for a in ARMS['beetle']:
            v = full(seen('beetle', a, 'as developed')[y - Y - 40:y - Y + 40, x - X - 40:x - X + 40])
            far[a] = '%s %.0f (%+.0f)' % (a, np.median(np.abs(v - t).max(2)[disc]), np.median(v.mean(2)[disc]) - np.median(t.mean(2)[disc]))
        print('H2 %d,%d plane %d; off the shot, lighter than it: ' % (x, y, z['plane']), ' | '.join(far.values()), flush=True)
