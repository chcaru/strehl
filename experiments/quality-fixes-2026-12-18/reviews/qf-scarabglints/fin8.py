"""As fin.py, for the two stand-ins F and N: outline and wide level of the named run."""
from rv import *
os.environ['REMAKE_WORK'] = str(R / 'out'); sys.path.insert(0, str(TREE / 'finishes/green-scarab-a2'))
import light as LI, finals as FI                                                    # noqa: E401,E402
import tifffile                                                                     # noqa: E402
import fin                                                                          # noqa: E402
RIM = 64
FRAME = fin.FRAME
def owner(v, x0, y0, x, y, w, h, k='F'):
    m = LI.Master.__new__(LI.Master); m.K, m.v, m.a, m.fields = 1., fin.Patch(v, x0, y0), np.load(R / f'out/alpha-{k}.npy', mmap_mode='r'), {90.: np.load(R / f'out/wide-90-{k}.npy')}; m.H, m.W = 9504, 6336
    return (m.window(y, y + h, x, x + w, FI.A) * 65535 + .5).astype(np.uint16)
def picture(k):
    f = R / f'final/{k}.npy'
    if not f.exists(): np.save(f, tifffile.imread(R / f'final/{k}.tif'))
    return np.load(f, mmap_mode='r')
def part(k, x, y, w, h): a, b = x - FRAME[0], y - FRAME[1]; return np.asarray(picture(k)[b:b + h, a:a + w])
def rimmed(name):
    """True 64 px or more from a cut edge."""
    w = inner(name); (x, y), (h, wd) = w.where(0, 0), w.shape; q = np.zeros((h, wd), bool); q[RIM if y else 0:h - (RIM if y + h < 9504 else 0), RIM if x else 0:wd - (RIM if x + wd < 6336 else 0)] = True; return q
