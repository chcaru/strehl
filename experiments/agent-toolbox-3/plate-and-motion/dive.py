"""From the whole beetle into its scales, across two stacks, with a scale bar that stays true:
python dive.py <out.mp4> [crf] | python dive.py join <out.png>

One number moves (how much of the beetle a film pixel holds). The view, the bar, its label and the change from
the one stack to the other are all functions of it."""
import json
import sys

sys.path.insert(0, 'C:/strehl-scratch/impl/tb3-plate-and-motion/pylib')
import cv2
import numpy as np

from reel import G, ease, encode8, mul, write
from sheet import Sheet, decode
from weevil import C2P, S, UM, UM_CLOSE

W, H, FPS = 1080, 1350, 30
main, close = np.load(G + 'plain.npy'), np.load(G + 'close.npy')
AT = np.array([4150., 3080.])                       # the place dived to, in the close stack


def local_join(at, reach=900):
    """The join made again from the picture itself near one place: gradient descent on brightness (ECC), affine."""
    s = 3                                            # close px a step: the whole stack's own step, about
    n = 2 * reach // s
    grid = np.array([[s, 0, at[0] - reach], [0, s, at[1] - reach]], float)
    a = cv2.warpAffine(cv2.GaussianBlur(close, (0, 0), 1.3), grid, (n, n), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    T = mul(C2P, grid)
    b = cv2.warpAffine(main, T, (n, n), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
    f = lambda v: cv2.GaussianBlur(np.log(np.maximum(v[..., 1], 0) + .02).astype(np.float32), (0, 0), 1.5)
    E = np.eye(2, 3, dtype=np.float32)
    cc0 = cv2.computeECC(f(a), f(b))
    cc, E = cv2.findTransformECC(f(a), f(b), E, cv2.MOTION_AFFINE, (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 400, 1e-7), None, 5)
    print('join near the place: agreement %.3f -> %.3f, moved' % (cc0, cc), np.round(E - np.eye(2, 3), 4).tolist())
    return mul(mul(T, E.astype(float)), cv2.invertAffineTransform(grid))


J = local_join(AT)                                   # close px -> plate px
JI = cv2.invertAffineTransform(J)
P = J[:, :2] @ AT + J[:, 2]


def mips(v):
    out = [v]
    while min(out[-1].shape[:2]) > 1200:
        out.append(cv2.pyrDown(out[-1]))
    return out


MM, MC = mips(main), mips(close)


def sample(m, T):
    """T: film px -> level-0 px. Between two levels, a mixture, so that nothing pops."""
    s = np.sqrt(abs(np.linalg.det(T[:, :2])))
    l = np.clip(np.log2(max(s, 1e-6)), 0, len(m) - 1)
    out = 0
    for k, w in ((int(l), 1 - l % 1), (min(int(l) + 1, len(m) - 1), l % 1)):
        if w > 1e-3:
            q = T.copy()
            q[:, 2] = q[:, 2]
            q = q / 2 ** k
            out = out + w * cv2.warpAffine(m[k], q, (W, H), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP, borderValue=0)
    return np.maximum(out, 0)


S0, S1 = 9900 / H, .27                               # plate px a film px: the whole beetle, then 1.1 mm of it
C0 = np.array([3680., 5470.])


def picture(s):
    c = P + (C0 - P) * (s - S1) / (S0 - S1)
    F = np.array([[s, 0, c[0] - s * (W - 1) / 2], [0, s, c[1] - s * (H - 1) / 2]])
    a = 1 - ease((np.log(s) - np.log(.62)) / (np.log(1.25) - np.log(.62)))
    v = sample(MM, F)
    if a > 0:
        # The close stack is sharp over the crown of the pronotum only; past it the whole beetle's stack stays.
        T = mul(JI, F)
        xx, yy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
        far = np.hypot(T[0, 0] * xx + T[0, 1] * yy + T[0, 2] - 4250, T[1, 0] * xx + T[1, 1] * yy + T[1, 2] - 3300)
        a = (a * (1 - ease((far - 1350) / 350)))[..., None].astype(np.float32)
        v = v * (1 - a) + sample(MC, T) * a
    return v


SH = Sheet(W / 4, H / 4, 25.4 * 4)                   # a sheet whose millimetre is 4 film px: same type, same rules
INK = (.92, .90, .86)


LENGTHS = [(10000, 5), (5000, 5), (2000, 2), (1000, 5), (500, 5), (200, 2)]      # um, parts


def bar(img, s):
    """The bar is asked of the ruler at every frame. When it grows past 430 film px the next shorter round
    length takes over; one is gone before the other comes, so that two numbers never stand on each other."""
    SH.px, SH.ops = img, []
    for i, (L, n) in enumerate(LENGTHS):
        w = L / (s * UM)
        first = 0 if i == 0 else 430 * L / LENGTHS[i - 1][0]
        a = 1 - ease((w - 400) / 30) if i < len(LENGTHS) - 1 else 1
        a = a * ease((w / first - 1) / .08) if first else a
        if (first and w < first) or a < .01:
            continue
        x, y = 16., H / 4 - 20.
        SH.line((x, y), (x + w / 4, y), INK, .55, a)
        for k in range(n + 1):
            xx = x + w / 4 * k / n
            SH.line((xx, y + .27), (xx, y - (4 if k in (0, n) else 2.4)), INK, .4, a)
        SH.type((x, y + 10), f'{L / 1000:g} mm', 'barlowcondensed-BarlowCondensed-Medium.ttf', 22, INK, track=30, alpha=a)
    return SH.px


def film():
    n = 300
    for i in range(30):
        yield bar(picture(S0), S0)
    for i in range(n):
        s = np.exp(np.log(S0) + (np.log(S1) - np.log(S0)) * ease(i / (n - 1)))
        yield bar(picture(s), s)
    for i in range(45):
        yield bar(picture(S1), S1)


if __name__ == '__main__':
    if sys.argv[1] == 'join':
        from PIL import Image
        Image.fromarray(np.concatenate([encode8(sample(MM, F)) if k == 0 else encode8(sample(MC, mul(JI, F))) for k in (0, 1)
                                        for F in [np.array([[.7, 0, P[0] - .7 * W / 2], [0, .7, P[1] - .7 * H / 2]])]], 1)[:900]).save(sys.argv[2])
        print('film px at the end: %.2f um; the view is %.2f mm wide' % (S1 * UM, S1 * UM * W / 1000))
    else:
        write(sys.argv[1], film(), FPS, (W, H), crf=float(sys.argv[2]) if len(sys.argv) > 2 else 22)
