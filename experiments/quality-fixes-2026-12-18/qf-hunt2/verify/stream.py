"""One pass over every placed plane of a window: what each step 2 test needs, kept on the scratch disk.   python stream.py <subject>

lo, hi        the least and the greatest value of all planes, by px and colour (camera colours, before any finish)
near          the plane that is sharp here, by cell of 16 px (fine structure over noise, 3 x 3 cells; the nearest sure cell where there is none)
nlo6, nhi6    the least and greatest light, blurred by 6 px, of the planes within one depth of field of `near` (half size)
rg, rb        the greatest red over green and red over blue, blurred by 1.2 px, of those same planes
"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat
import numpy as np
import cv2
from scipy.ndimage import distance_transform_edt, uniform_filter

OUT = pathlib.Path('G:/strehl-work/qf-hunt2/verify')
DOF = {'beetle': 4, 'scarab': 9, 'dragonfly': 7}


def near_map(s):
    E = np.array(mat.energy(s))
    E = np.stack([uniform_filter(e, 3) for e in E])
    k, top = E.argmax(0), E.max(0)
    sure = top > 3 * np.median(E, 0) + 2
    i = distance_transform_edt(~sure, return_distances=False, return_indices=True)
    return k[tuple(i)], sure


if __name__ == '__main__':
    mat.guard(2.4)
    s = sys.argv[1]
    H, W = mat.shape(s)
    k0, sure = near_map(s)
    print(s, 'sure cells %.2f' % sure.mean(), flush=True)
    K = np.minimum(np.arange(H) // 16, k0.shape[0] - 1)[:, None], np.minimum(np.arange(W) // 16, k0.shape[1] - 1)[None]
    K = k0[K]
    Kh = K[::2, ::2][:H // 2, :W // 2]
    lo = np.full((H, W, 3), 1e9, 'f4'); hi = np.full((H, W, 3), -1e9, 'f4')
    nlo = np.full((H // 2, W // 2, 3), 1e9, 'f4'); nhi = np.full((H // 2, W // 2, 3), -1e9, 'f4')
    rg = np.zeros((H, W), 'f4'); rb = np.zeros((H, W), 'f4')
    for k in range(mat.count(s)):
        P = np.array(mat.plane(s, k))
        np.minimum(lo, P, out=lo); np.maximum(hi, P, out=hi)
        m = np.abs(K - k) <= DOF[s]
        if m.any():
            h = cv2.GaussianBlur(cv2.resize(P, (W // 2, H // 2), interpolation=cv2.INTER_AREA), (0, 0), 3)
            mh = np.abs(Kh - k) <= DOF[s]
            nlo[mh] = np.minimum(nlo[mh], h[mh]); nhi[mh] = np.maximum(nhi[mh], h[mh])
            B = np.maximum(cv2.GaussianBlur(P, (0, 0), 1.2), 1)
            r = B[..., 0] / B[..., 1]; rg[m] = np.maximum(rg[m], r[m])
            r = B[..., 0] / B[..., 2]; rb[m] = np.maximum(rb[m], r[m])
        if k % 40 == 0:
            print(k, flush=True)
    np.savez(OUT / f'{s}-stream.npz', lo=lo, hi=hi, near=k0, sure=sure, nlo6=nlo, nhi6=nhi, rg=rg, rb=rb)
