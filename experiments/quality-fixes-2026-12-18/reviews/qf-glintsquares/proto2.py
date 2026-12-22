"""Prototype 2, outside the engine: python proto2.py <picture> <rule> -> runs/<picture>-<rule>/master.tiff

The cut is found from the master: a sample of any camera channel over 4 x its own local body level (32 px medians, the largest of
3 x 3, between block centres, as optical-restore.rs body_at) among the pixels the fix changes. d = distance to it. Checked: the
pixels at d < 6 against the pixels the fix changes. The fix keeps the measured red and blue wholly to d = 3 and not at all from d = 6.
  mid     wholly to d = 2, not at all from d = 4
  narrow  wholly to d = 1, not at all from d = 3
  nodip   as the fix at the cut and 1 px round it; further out as the fix, but never over the smoothed value (no purple line)
  narrownodip  both"""
import shutil, sys
import numpy as np, tifffile
from scipy import ndimage as ndi
from rl import CAM_FROM_OUT, MASTERS, OUT_FROM_CAM, S, master


def cut_mask(a, changed):
    """a: base master (memmap). Returns the bool cut mask."""
    H, W = changed.shape
    C = CAM_FROM_OUT.astype(np.float32)
    cam = np.empty((H, W), np.float32); out = np.zeros((H, W), bool)
    for c in range(3):
        for y in range(0, H, 512):
            cam[y:y + 512] = np.nan_to_num(np.asarray(a[y:y + 512], np.float32)) @ C[c]
        bh, bw = H // 32, W // 32
        m = np.median(cam[:bh * 32, :bw * 32].reshape(bh, 32, bw, 32).swapaxes(1, 2).reshape(bh, bw, -1), -1)
        m = ndi.maximum_filter(m, 3, mode='constant', cval=-np.inf)
        fx = np.clip((np.arange(W) - 15.5) / 32, 0, bw - 1); x0 = fx.astype(int); x1 = np.minimum(x0 + 1, bw - 1); tx = (fx - x0).astype(np.float32)
        for y in range(H):
            fy = min(max((y - 15.5) / 32, 0), bh - 1); y0 = int(fy); y1 = min(y0 + 1, bh - 1); ty = fy - y0
            r = m[y0] * (1 - ty) + m[y1] * ty
            out[y] |= cam[y] > 4 * np.maximum(r[x0] * (1 - tx) + r[x1] * tx, .0017)
    return out & changed


def changed_mask(a, b):
    out = np.zeros(a.shape[:2], bool)
    for y in range(0, a.shape[0], 512):
        out[y:y + 512] = (np.asarray(a[y:y + 512]) != np.asarray(b[y:y + 512])).any(2)
    return out


if __name__ == '__main__':
    pic, rules = sys.argv[1], sys.argv[2:]
    base, fix = MASTERS[pic]
    a, b = master(base), master(fix)
    ch = changed_mask(a, b)
    cut = cut_mask(a, ch)
    d = ndi.distance_transform_edt(~cut).astype(np.float32)
    z = d < 6
    print(pic, 'changed %d, cut %d, d < 6 %d; both %d (%.1f %% of the changed)' % (ch.sum(), cut.sum(), z.sum(), (z & ch).sum(), 100 * (z & ch).sum() / ch.sum()))
    np.save(S / 'work' / ('cutdist-%s.npy' % pic), np.minimum(d, 60).astype(np.float16))
    C, D = CAM_FROM_OUT, OUT_FROM_CAM
    for rule in rules:
        out = S / 'runs' / ('%s-%s' % (pic, rule)); out.mkdir(exist_ok=True)
        shutil.copyfile(base, out / 'master.tiff')
        o = tifffile.memmap(out / 'master.tiff', mode='r+')
        for y in range(0, a.shape[0], 512):
            s = slice(y, min(y + 512, a.shape[0])); hit = ch[s]
            if not hit.any():
                continue
            A = np.asarray(a[s], np.float64)[hit] @ C.T; B = np.asarray(b[s], np.float64)[hit] @ C.T; dd = np.asarray(d[s], np.float64)[hit]
            k = np.clip((6 - dd) / 3, 1e-3, 1)
            want = np.clip((4 - dd) / 2, 0, 1) if rule == 'mid' else np.clip((3 - dd) / 2, 0, 1) if 'narrow' in rule else k
            R = A + np.minimum(want / k, 1)[:, None] * (B - A)
            if 'nodip' in rule:
                far = dd > 1.5
                R[far] = np.minimum(R[far], A[far])
            row = np.asarray(o[s]); row[hit] = (R @ D.T).astype(np.float32); o[s] = row
        o.flush(); print(rule, 'written')
