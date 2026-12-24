"""Finished pictures of one subject side by side: whole, and native crops at the same places of the animal.

    python compare.py STACK TURN OUT_PREFIX NAME=PICTURE [NAME=PICTURE ...] [at=x,y,label ...] [side=360] [high=1100]

Every picture is found in the upright master by matching features (a similarity: turn, scale, shift), so differently turned
and cut plates can be compared. No picture's values are touched: whole pictures are only made smaller (area mean), crops are
cut at each picture's own pixels. Places are px of the upright master. Prints origins, scales and the match."""
import os
import sys

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kit2'))
import hand                                                                                             # noqa: E402


def grey(a):
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    return cv2.createCLAHE(4, (16, 16)).apply(g)


def locate(master, k, pic):
    """2 x 3 matrix from px of the upright master to px of the picture."""
    s = min(1., 1600 / max(pic.shape[:2]))
    q = cv2.resize(pic, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    S = cv2.SIFT_create(12000)
    (a, da), (b, db) = S.detectAndCompute(grey(master), None), S.detectAndCompute(grey(q), None)
    m = [x for x, y in cv2.BFMatcher().knnMatch(da, db, k=2) if x.distance < .75 * y.distance]
    M, ok = cv2.estimateAffinePartial2D(np.float32([a[x.queryIdx].pt for x in m]), np.float32([b[x.trainIdx].pt for x in m]),
                                        ransacReprojThreshold=2.5)
    M = M / s
    M[:, :2] /= k
    return M, int(ok.sum())


def main(stack, turn, out, *args):
    pics = [a.split('=', 1) for a in args if '=' in a and a.split('=')[0] not in ('at', 'side', 'high')]
    ats = [a[3:].split(',') for a in args if a.startswith('at=')]
    opt = {a.split('=')[0]: int(a.split('=')[1]) for a in args if a.split('=')[0] in ('side', 'high')}
    side, high = opt.get('side', 360), opt.get('high', 1100)
    p = hand.open_stack(stack, int(turn))
    k = 8
    ref = p.develop(exposure=2.).shown.at(hand.Win(0, 0, *p.stack.size, k)).astype(np.uint8)
    f, ims, Ms = hand._font(22), [], []
    for n, path in pics:
        a = np.asarray(Image.open(path).convert('RGB'))
        M, c = locate(ref, k, a)
        z, r = np.hypot(M[0, 0], M[1, 0]), np.degrees(np.arctan2(M[1, 0], M[0, 0]))
        print('%-14s %s  %d x %d, scale %.4f of the master, turned %.2f degrees, %d matches' % (n, path, a.shape[1], a.shape[0], z, r, c))
        ims.append(a), Ms.append(M)
    small = [Image.fromarray(a).resize((round(a.shape[1] * high / a.shape[0]), high), Image.BOX if high * 3 < a.shape[0] else Image.LANCZOS) for a in ims]
    S = Image.new('RGB', (sum(i.width + 8 for i in small) - 8, high + 34), (40, 40, 40))
    x, d = 0, hand.ImageDraw.Draw(S)
    for (n, _), i in zip(pics, small):
        S.paste(i, (x, 34))
        d.text((x + 6, 5), n, (255, 255, 255), f)
        x += i.width + 8
    S.save(out + '-whole.png')
    if ats:
        S = Image.new('RGB', ((side + 8) * len(pics) - 8, (side + 8) * len(ats) + 26), (40, 40, 40))
        d = hand.ImageDraw.Draw(S)
        for j, ((n, _), a, M) in enumerate(zip(pics, ims, Ms)):
            d.text((j * (side + 8) + 6, 2), n, (255, 255, 255), f)
            for i, (x, y, *lab) in enumerate(ats):
                u, v = (M @ [float(x), float(y), 1]).round().astype(int) - side // 2
                c = np.zeros((side, side, 3), np.uint8)
                ya, yb, xa, xb = max(v, 0), min(v + side, a.shape[0]), max(u, 0), min(u + side, a.shape[1])
                if yb > ya and xb > xa:
                    c[ya - v:yb - v, xa - u:xb - u] = a[ya:yb, xa:xb]
                S.paste(Image.fromarray(c), (j * (side + 8), 32 + i * (side + 8)))
                print('  %s, %s: origin %d, %d of the picture' % (n, ' '.join(lab) or '%s,%s' % (x, y), u, v))
        S.save(out + '-crops.png')


if __name__ == '__main__':
    main(*sys.argv[1:])
