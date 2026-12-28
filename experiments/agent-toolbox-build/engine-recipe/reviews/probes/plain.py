"""Own restoration against one for both, whole window, in a plain display curve (no finish, no tiles): python -B plain.py"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(3)
import numpy as np, tifffile, pathlib, cv2
CURE = pathlib.Path('G:/strehl-work/qf-pitcard/whole/scarab-cure3/master.tiff'); NEW = next(pathlib.Path('G:/strehl-work/qf-scarabglints/whole/green-scarab').glob('hand-*')) / 'master.tiff'
RECT = {'scarab-3': (6144, 2560, 2816, 2650), 'scarab-2': (5120, 256, 2720, 2740)}
def cut(f, y, x, h, w):
    m = tifffile.memmap(f, mode='r'); W = m.shape[1]; return np.rot90(np.array(m[x:x + w, W - y - h:W - y]), 1).astype(np.float32)
for n, (lx, ly, lw, lh) in RECT.items():
    one = np.load(f'G:/strehl-work/tb-review-engine-recipe/arr/{n}-one.npy'); h, w = one.shape[:2]; W = tifffile.memmap(CURE, mode='r').shape[1]
    x0, y0 = ly + (256 if ly else 0), W - (lx + lw) + 256; own = cut(NEW, y0, x0, h, w); cure = cut(CURE, y0, x0, h, w)
    s = np.s_[640:-640, 640:-640]; own, one, cure = own[s], one[s], cure[s]                       # inside, where a merge folded anew is the whole render's
    for white in (float(np.quantile(cure.max(2), .995)), float(np.quantile(cure.max(2), .90))):
        q = [np.round(255 * np.clip(v / white, 0, 1) ** (1 / 2.2)) for v in (own, one, cure)]; d = np.abs(q[0] - q[1]).max(2); e = np.abs(q[0] - q[2]).max(2); lit = q[0].max(2) > 8
        print(f'{n} white at {white:.4f}: own against one, lit px: 99 % {np.quantile(d[lit], .99):.0f}, 99.9 % {np.quantile(d[lit], .999):.0f}, most {d.max():.0f}, over 8 {(d[lit] > 8).mean():.4%} | against the cure 99 % {np.quantile(e[lit], .99):.0f}')
    r = own[..., 1].mean() / one[..., 1].mean(); hp = lambda v: v[..., 1] - cv2.GaussianBlur(v[..., 1], (0, 0), 1.0)
    print(f'   mean green own over one {r:.5f}; fine detail (std of what a blur of 1 px takes away) own over one {hp(own).std() / hp(one).std():.4f}')
z = np.load('G:/strehl-work/tb-review-engine-recipe/crops/scarab-3-all.npz'); x0, y0 = z['at']; print('scarab-3 corner', x0, y0, 'tile edges x', [int(x0 + (-x0 % 8) + 288 + 448 * k) for k in range(4)], 'y', [int(y0 + (-y0 % 8) + 288 + 448 * k) for k in range(4)])
