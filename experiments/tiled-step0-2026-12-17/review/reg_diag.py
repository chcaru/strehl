"""Is the close -> wide mapping one similarity? Scale and rotation fitted per region, and each global model's residual on
one common set of feature matches.

    python -I reg_diag.py <close full master> <wide full master> <m0> <lane detail json> <out.txt>
"""
import json
import pathlib
import sys

import cv2
import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import review_detail as R  # noqa: E402

close, wide = R.luma_of(sys.argv[1]), R.luma_of(sys.argv[2])
m0 = float(sys.argv[3])
lane = json.loads(pathlib.Path(sys.argv[4]).read_text())
out = []


def say(s):
    out.append(s)
    print(s, flush=True)


M_own, info = R.register(close, wide, m0)
M_lane = np.asarray(lane['M_close_to_wide'])
say('own global: %s' % json.dumps(info))
say('lane global: m %.4f rotation %.3f deg' % (lane['registration']['m'], lane['registration']['rotation_deg']))
# common matches: SIFT at the lane's reduction AND AKAZE at this review's, inliers to either model within 12 px
fc, fw = 4.0, max(1.5, 4.0 / m0)
c8, w8 = R.to8(close, fc), R.to8(wide, fw)
P, Q = [], []
for det, norm in ((cv2.SIFT_create(nfeatures=20000), cv2.NORM_L2), (cv2.AKAZE_create(threshold=0.0005), cv2.NORM_HAMMING)):
    kc, dc = det.detectAndCompute(c8, None)
    kw, dw = det.detectAndCompute(w8, None)
    mm = cv2.BFMatcher(norm).knnMatch(dc, dw, k=2)
    good = [x[0] for x in mm if len(x) == 2 and x[0].distance < 0.75 * x[1].distance]
    P += [np.array(kc[g.queryIdx].pt) * fc for g in good]
    Q += [np.array(kw[g.trainIdx].pt) * fw for g in good]
P, Q = np.array(P), np.array(Q)


def resid(M):
    pr = (M[:, :2] @ P.T).T + M[:, 2]
    return np.hypot(*(pr - Q).T)


r_own, r_lane = resid(M_own), resid(M_lane)
common = (r_own < 12) | (r_lane < 12)
say('common matches (SIFT + AKAZE, inlier to either model within 12 wide px): %d' % common.sum())
for name, r in (('own', r_own), ('lane', r_lane)):
    rc = r[common]
    say('  %s model on them: median %.2f px, rms of those under 12 px %.2f px, share under 3 px %.2f' % (
        name, np.median(rc), np.sqrt(np.mean(rc[rc < 12] ** 2)), np.mean(rc < 3)))
# per region: similarity fitted by least squares on the common matches inside each third of the close-up
H, W = close.shape
Pc, Qc = P[common], Q[common]
say('per region (close-up thirds; x across, y down): matches, m, rotation, rms')
for iy in range(3):
    for ix in range(3):
        sel = ((Pc[:, 0] >= ix * W / 3) & (Pc[:, 0] < (ix + 1) * W / 3) & (Pc[:, 1] >= iy * H / 3)
               & (Pc[:, 1] < (iy + 1) * H / 3))
        if sel.sum() < 15:
            say('  region (%d, %d): %d matches, too few' % (ix, iy, sel.sum()))
            continue
        p, q = Pc[sel], Qc[sel]
        keep = np.ones(len(p), bool)
        for _ in range(5):
            a, t = R.sim_lsq(p[keep], q[keep])
            r = np.abs(a * (p[:, 0] + 1j * p[:, 1]) + t - (q[:, 0] + 1j * q[:, 1]))
            keep = r < max(3 * np.median(r[keep]), 1.0)
        say('  region (%d, %d): %4d matches (%d kept), m %.4f, rotation %.2f deg, rms %.2f px' % (
            ix, iy, sel.sum(), keep.sum(), 1 / abs(a), np.degrees(np.angle(a)), np.sqrt(np.mean(r[keep] ** 2))))
# the lane's pair area
pl = np.array([(cx, cy) for cy, cx, _, _ in lane['pair_list']], float)
say('the lane\'s pairs span close x %d..%d, y %d..%d' % (pl[:, 0].min(), pl[:, 0].max(), pl[:, 1].min(), pl[:, 1].max()))
near = np.zeros(len(Pc), bool)
for x, y in pl:
    near |= np.hypot(Pc[:, 0] - x, Pc[:, 1] - y) < 700
if near.sum() >= 15:
    p, q = Pc[near], Qc[near]
    keep = np.ones(len(p), bool)
    for _ in range(5):
        a, t = R.sim_lsq(p[keep], q[keep])
        r = np.abs(a * (p[:, 0] + 1j * p[:, 1]) + t - (q[:, 0] + 1j * q[:, 1]))
        keep = r < max(3 * np.median(r[keep]), 1.0)
    say('matches within 700 px of a pair: %d (%d kept): m %.4f, rotation %.2f deg, rms %.2f px' % (
        near.sum(), keep.sum(), 1 / abs(a), np.degrees(np.angle(a)), np.sqrt(np.mean(r[keep] ** 2))))
pathlib.Path(sys.argv[5]).write_text('\n'.join(out) + '\n', encoding='utf-8')
