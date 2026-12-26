"""Does each pool of light lie where the straight line from the sun through its own pit meets the floor?
The widest pits are followed by hand (plain arithmetic, no renderer) to the floor; the light found there is
compared with the light at the places a sun two degrees away would have given (the control). Same arguments as make.py."""

import argparse
from make import *

p = argparse.ArgumentParser()
for w in ("master", "depth", "outline"):
    p.add_argument("--" + w, required=True)
p.add_argument("--turn", type=int, default=0)
a = p.parse_args()
h = Hall(a.master, a.depth, a.outline, a.turn)
stand(h)
dress(h)
n, lab, st, cen = cv2.connectedComponentsWithStats(h.M)
pick = np.argsort(-st[1:, 4])[:400] + 1
Z = h.h[0, 0].cpu().numpy()
N = h.n[0].cpu().numpy()


def pools(H, sun):
    """Where the pits' light must fall for this sun, for pits that face it."""
    d = np.array(sunpath(H)) if sun is None else sun
    o = []
    for i in pick:
        cx, cy = cen[i]
        z = Z[int(cy), int(cx)]
        x, y = (cx - h.cx) * h.S, (h.y0 - cy) * h.S
        o.append(
            (
                x - d[0] / d[2] * z,
                y - d[1] / d[2] * z,
                (N[:, int(cy), int(cx)] * np.array(sunpath(H))).sum(),
            )
        )
    o = np.array(o)
    return o


for H in (-30, 0, 25):
    h.sun(sunpath(H))
    t = pools(H, None)
    face = t[:, 2] > 0.75
    res = []
    for q in (t, pools(H, np.array(sunpath(H + 2)))):
        q = torch.tensor(q[face][:, :2].astype(np.float32), device=D)
        v = h.light(q[:, 0], q[:, 1], torch.zeros_like(q[:, 0]), 4).sum(0).cpu().numpy()
        res.append(v)
    lit = np.median(res[0]) * 0.25
    print(
        "sun %+d: %d pits; light at the foretold places %.3f, share lit %.2f; control %.3f, share lit %.2f"
        % (
            H,
            face.sum(),
            np.median(res[0]),
            (res[0] > lit).mean(),
            np.median(res[1]),
            (res[1] > lit).mean(),
        )
    )
