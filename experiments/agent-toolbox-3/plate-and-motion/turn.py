"""The beetle turned about its long axis, from one picture and its heights:
python turn.py film <out.mp4> [degrees] [crf] | python turn.py look <out-dir>

Every place of the merged picture is carried to where its own height puts it when the beetle is turned: light
that was captured, moved. A nearer place hides a farther one. What the lens never saw stays black."""
import sys
sys.path.insert(0, 'C:/strehl-scratch/impl/tb3-plate-and-motion/pylib')
import cv2
import numba
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

from reel import G, P3_709, encode8, write
from weevil import UM, UM_PLANE

numba.set_num_threads(6)
W, H, FPS = 1080, 1350, 30
FILM = 9900 / H
O = 3                                                # three times finer across than the film, so edges stay clean
main = np.load(G + 'plain.npy', mmap_mode='r')
s = FILM / O
F = np.array([[s, 0, 3680 - s * (W * O - 1) / 2], [0, FILM, 5470 - FILM * (H - 1) / 2]])
src = cv2.warpAffine(cv2.GaussianBlur(np.array(main), (0, 0), sigmaX=.42 * np.sqrt(s * s - 1), sigmaY=.42 * np.sqrt(FILM ** 2 - 1)),
                     F, (W * O, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP).clip(0)
r = np.load(G + 'relief.npz')
at = distance_transform_edt(~(r['m'] & np.isfinite(r['zs'])), return_distances=False, return_indices=True)
z = np.nan_to_num(r['zs'])[tuple(at)]                # hairs past the outline take the height of the nearest place
Z = np.array([[s / 8, 0, (F[0, 2] + .5) / 8 - .5], [0, FILM / 8, (F[1, 2] + .5) / 8 - .5]])
z = cv2.warpAffine(z.astype(np.float32), Z, (W * O, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REPLICATE)
z = (z - 105) * UM_PLANE / (UM * FILM) * O           # in steps across the film
a = cv2.warpAffine(np.load(G + 'alpha.npy').astype(np.float32), F, (W * O, H), flags=cv2.INTER_AREA | cv2.WARP_INVERSE_MAP)


@numba.njit(parallel=True, fastmath=True)
def carry(src, z, a, c, si, mid, jump):
    H, W = z.shape
    out = np.zeros((H, W, 3), np.float32)
    for y in numba.prange(H):
        depth = np.full(W, -1e9, np.float32)
        solid = np.zeros(W, np.float32)
        for x in range(W - 1):
            p, q = (x - mid) * c + z[y, x] * si + mid, (x + 1 - mid) * c + z[y, x + 1] * si + mid
            if abs(z[y, x + 1] - z[y, x]) > jump or q <= p or max(a[y, x], a[y, x + 1]) < .004:
                continue
            for t in range(max(0, int(np.ceil(p))), min(W - 1, int(np.floor(q))) + 1):
                f = (t - p) / (q - p)
                zz, al = z[y, x] * (1 - f) + z[y, x + 1] * f, a[y, x] * (1 - f) + a[y, x + 1] * f
                if zz > depth[t]:                    # nearer: over what is there
                    for k in range(3):
                        out[y, t, k] = src[y, x, k] * (1 - f) + src[y, x + 1, k] * f + out[y, t, k] * (1 - al)
                    if al > .5:
                        depth[t] = zz
                    solid[t] = max(solid[t], al)
                elif solid[t] < 1:                   # farther: behind what is there
                    for k in range(3):
                        out[y, t, k] += (src[y, x, k] * (1 - f) + src[y, x + 1, k] * f) * (1 - solid[t])
    return out


def turned(deg):
    t = np.radians(deg)
    v = carry(src, z, a, np.cos(t), np.sin(t), W * O / 2, 12. * O / 3)
    return v.reshape(H, W, O, 3).mean(2)


if __name__ == '__main__':
    if sys.argv[1] == 'look':
        v = [encode8(np.maximum(turned(d) @ P3_709.T, 0)) for d in (-14, 0, 14)]
        Image.fromarray(np.concatenate(v, 1)).save(sys.argv[2] + '/turn.png')
    else:
        deg = float(sys.argv[3]) if len(sys.argv) > 3 else 14
        n = 180
        write(sys.argv[2], (turned(deg * np.sin(2 * np.pi * i / n)) for i in range(n)), FPS, (W, H),
              crf=float(sys.argv[4]) if len(sys.argv) > 4 else 22)
