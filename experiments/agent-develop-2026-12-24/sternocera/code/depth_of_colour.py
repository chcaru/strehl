"""What "deeper colour" is, in numbers: lightness, chroma, hue and contrast of each part. python depth_of_colour.py NAME=file.tiff ...
Each part: L* at 10, 50, 90 %; chroma C* at 50 and 90 %; mean hue (chroma-weighted); C* of the pixels between L* 15 and 35, and 40 and 60: colour at equal lightness."""
import sys, cv2, numpy as np
from see import load, dec
from where import D
import showpiece
def lab(a):
    v = dec(a.astype(np.float32) / 65535); X = v @ np.array([[.4124, .2126, .0193], [.3576, .7152, .1192], [.1805, .0722, .9505]], np.float32) / np.array([.9505, 1, 1.089], np.float32)
    f = np.where(X > .008856, np.cbrt(X), 7.787 * X + 16 / 116); return 116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])
F = dict(q=np.load(D + 'quarter.npy'), m=np.load(D + 'mask4.npy')); showpiece.limbs(F); q = F['q']; m = F['m'] > .5
mir = (cv2.GaussianBlur(q.max(-1), (0, 0), 3) > 2048) & m; leg = (F['leg'] > .9) & m
def poly(*p): z = np.zeros(m.shape, np.uint8); cv2.fillPoly(z, [np.array(p, np.int32)], 1); return (z > 0) & m & ~mir & ~leg
R = dict(shield=poly((560, 440), (1040, 440), (1290, 800), (1310, 930), (820, 1010), (330, 960), (330, 800)), green_wing=poly((250, 1200), (800, 1200), (800, 1900), (250, 1900)), blue_wing=poly((900, 1150), (1450, 1150), (1450, 1900), (1150, 1900)),
         brown_wing=poly((900, 1550), (1130, 1550), (1130, 2000), (900, 2000)), left_flank=poly((130, 1350), (230, 1350), (230, 2000), (130, 2000)), right_flank=poly((1450, 1350), (1550, 1350), (1550, 2000), (1450, 2000)), legs=leg, mirrors=mir)
if __name__ == '__main__':
    P = {}
    for a in sys.argv[1:]:
        n, f = a.split('='); im = np.asarray(load(f))[1::4, 1::4]; P[n] = lab(im[:m.shape[0], :m.shape[1]])
    for r, z in R.items():
        for n, (l, a, b) in P.items():
            l, a, b = l[z], a[z], b[z]; c = np.hypot(a, b); t = lambda lo, hi: c[(l > lo) & (l < hi)].mean() if ((l > lo) & (l < hi)).sum() > 200 else -1
            print('%-11s %-9s L %5.1f %5.1f %5.1f | C50 %5.1f C90 %5.1f | hue %4.0f | C at L15-35 %5.1f, L40-60 %5.1f, L65-85 %5.1f' % (r, n, *np.percentile(l, (10, 50, 90)), *np.percentile(c, (50, 90)), np.degrees(np.arctan2(b.sum(), a.sum())) % 360, t(15, 35), t(40, 60), t(65, 85)))
