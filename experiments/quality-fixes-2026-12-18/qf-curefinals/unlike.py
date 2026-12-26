"""python unlike.py base|new : the covers that the FIRST clean.py lays wrong on this merge, as its own picture shows them (the hunters' measure, qf-refinish/checks.py pieces). clean.py reads the mask."""
from common import *
import importlib.util
os.environ['CURE'] = sys.argv[1]; sys.path.insert(0, str(Z / 'code/beetle'))
src = (Z.parent / 'qf-refinish/new/checks.py').read_text('utf-8').split('def fill():')[0].replace('memguard.limit(6)', 'memguard.limit(2.5)'); ns = {}; exec(compile(src, 'checks', 'exec'), ns)
def wrong(pic, mask, lims=None):
    K = []; r = ns['pieces'](pic, mask, K); lim, off = lims or (np.nanquantile(r[:, 6], .95), np.nanquantile(r[:, 7], .95)); B = np.zeros((H, W), bool); bad = (r[:, 3] > lim) & (r[:, 4] > off) & (r[:, 5] > 35)
    for b, (y, x, M) in zip(bad, K):
        if b: B[y:y + M.shape[0], x:x + M.shape[1]] |= M
    return B, r, bad, (lim, off)
if __name__ == '__main__':
    D = Z / 'data' / ('beetle-first-' + sys.argv[1]); pic = tifffile.memmap(D / 'deep.tiff', mode='r'); mask = (cv2.imread(str(D / 'fill.png'), 0) > 0).astype(np.uint8)
    B, r, bad, l = wrong(pic, mask); cv2.imwrite(str(Z / 'data' / ('beetle-' + sys.argv[1]) / 'unlike.png'), B.astype(np.uint8) * 255); print('covers', len(r), 'wrong', bad.sum(), 'px', B.sum(), 'limits', l)
