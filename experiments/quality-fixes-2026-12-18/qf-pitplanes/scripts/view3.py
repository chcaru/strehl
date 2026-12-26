"""Not blind: the finished, developed crops of every arm side by side at 4 times, for the seam and the added arm. python -B view3.py <out> <pits...>. And how much the mix moves the picture, in codes of 255."""
from common import *
from PIL import Image
A = ('chosen', 'cure', 'mine', 'hard', 'disc', 'shot'); Z = {a: np.load(D / f'dev-{a}.npz') for a in A}
if len(sys.argv) > 2:
    Image.fromarray(np.vstack([np.hstack([np.pad((Z[a][k][40:120, 40:120] / 257).astype('u1').repeat(4, 0).repeat(4, 1), ((3, 3), (3, 3), (0, 0)), constant_values=90) for a in A]) for k in sys.argv[2:]])).save(sys.argv[1]); sys.exit()
for k in Z['cure'].files:
    n = [q for q in ('six', 'left', 'top') if (D / f'mask-{q}-{k}.npz').exists()][-1]; s = np.load(D / f'mask-{n}-{k}.npz')['soft'][:, :]; g = np.zeros((160, 160), bool); g[16:144, 16:144] = s > .5; d = np.abs(Z['mine'][k].astype('f4') - Z['cure'][k])[..., :3].max(-1) / 257
    print(k, n, 'px in the mask %d, codes moved: middle %.1f, 1 in 10 %.1f; floor stands at %.0f' % (g.sum(), np.median(d[g]), np.percentile(d[g], 90), np.median(Z['shot'][k].max(-1)[g]) / 257))
