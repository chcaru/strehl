"""The weevil's films: python films.py pull|rise|rock|toofar|still <out.mp4>"""
import sys
sys.path.insert(0, 'C:/strehl-scratch/impl/tb3-plate-and-motion/pylib')
from reel import *
from weevil import UM, UM_PLANE

W, H, FPS = 1080, 1350, 30
FILM = 9900 / H                                     # master px a film px
STEP = UM_PLANE / (UM * FILM)                       # one plane's depth in film px
CONE = np.degrees(np.arctan(1 / (2 * 8.62)))        # half angle of the light the lens takes in
r = Reel.__new__(Reel)
r.planes, r.n, r.size = np.load(G + 'gwreel.npy', mmap_mode='r'), 199, (W, H)
q = np.load(G + 'gwlook.npz')
L = Look(q['f'], q['want'])


def pull():
    """Single planes only, as the camera took them: through the beetle and back; the last frame meets the first."""
    n = 330
    for i in range(n):
        yield L(r.plane(36 + 126 * (.5 - .5 * np.cos(2 * np.pi * i / n))))


def rise():
    """The front of focus passes once and what it has passed stays sharp."""
    f, last = Fold(), None
    for i in range(20):
        last = L(r.plane(26))
        yield last
    for i in range(26, 172):
        f.add(r.planes[i].astype(np.float32))
        last = L(f.look())
        yield last
    for _ in range(50):
        yield last


def rock(deg=CONE, n=120, keep=None):
    """The same planes, each moved sideways by its own depth: a view from the side, inside the cone of the lens."""
    half = []
    for i in range(n // 2 + 1):
        a = deg * np.cos(2 * np.pi * i / n)
        half.append(L(fold(r, (STEP * np.tan(np.radians(a)), 0), about=105, planes=range(26, 172))))
    for i in range(n):
        yield half[i if i <= n // 2 else n - i]


if __name__ == '__main__':
    what, out = sys.argv[1:3]
    stills = write(out, globals()[what](), FPS, (W, H), crf=float(sys.argv[3]) if len(sys.argv) > 3 else 20)
    np.save(out.replace('.mp4', '-stills.npy'), np.array(stills[::max(1, len(stills) // 60)]))
    print(what, len(stills), 'frames; cone half angle %.2f deg; a plane is %.3f film px' % (CONE, STEP))
