"""The owner's finish (A2) of any window of light, by the finish's own arithmetic, with the outline and the wide level of the run of `remake` on the stand-in."""
from rv import *
os.environ['REMAKE_WORK'] = str(R / 'out'); sys.path.insert(0, str(TREE / 'finishes/green-scarab-a2'))
import light as LI, finals as FI                                                    # noqa: E401,E402
import tifffile, tomllib                                                            # noqa: E401,E402
FRAME = tomllib.loads((R / 'final/stand.tif.made.toml').read_text('utf-8'))['frame']


class Patch:
    """The upright master as far as one window of light reaches."""
    def __init__(s, v, x, y): s.v, s.x, s.y, s.shape = v, x, y, (9504, 6336, 3)
    def __getitem__(s, q):
        a, b = q; return np.asarray(s.v[a.start - s.y:a.stop - s.y, b.start - s.x:b.stop - s.x], np.float32)


def owner(v, x0, y0, x, y, w, h):
    """Codes 0..65535 of the finished picture, h x w px at x, y of the upright master; v is light whose corner is x0, y0."""
    m = LI.Master.__new__(LI.Master); m.K, m.v, m.a, m.fields = 1., Patch(v, x0, y0), np.load(R / 'out/alpha.npy', mmap_mode='r'), {90.: np.load(R / 'out/wide-90.npy')}; m.H, m.W = 9504, 6336
    return (m.window(y, y + h, x, x + w, FI.A) * 65535 + .5).astype(np.uint16)


def picture(k):
    f = R / f'final/{k}.npy'
    if not f.exists(): np.save(f, tifffile.imread(R / f'final/{k}.tif'))
    return np.load(f, mmap_mode='r')


def part(k, x, y, w, h): a, b = x - FRAME[0], y - FRAME[1]; return np.asarray(picture(k)[b:b + h, a:a + w])
