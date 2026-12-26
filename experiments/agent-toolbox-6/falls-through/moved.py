"""How much of the light on the table moves when one part of the invented lens is left out.

  python moved.py --master P --outline M --depth D [--turn N] [--height 700]

The light is worked out twice by make.py, whole and with one part left out. "Moved" is half the sum over
the table of the absolute difference, over the whole light: 0 % is the same picture, 100 % is no light in
the same place. It is given at the pixel and after a blur of 3 pixels, at two stands of the lamp. The
control leaves out nothing and only sends another number of rays. White light is not used: these are the
colours of the piece, added up. The animal is `--height` pixels high; the numbers depend on that.
"""

import argparse, copy

import make as M  # sets the number of threads before numpy starts
import numpy as np


def moved(a, b, blur=0):
    if blur:
        a, b = (M.blur(x.astype(np.float32), blur) for x in (a, b))
    return 50 * float(np.abs(a - b).sum() / a.sum())


if __name__ == "__main__":
    P = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    P.add_argument("--master", required=True)
    P.add_argument("--outline")
    P.add_argument("--depth", required=True)
    P.add_argument("--turn", type=int, default=0)
    P.add_argument("--height", type=int, default=700)
    o = P.parse_args()
    A = M.Animal(o.master, o.outline, o.depth, o.turn, o.height)
    G = M.Glass(A)
    bare = copy.copy(A)
    bare.d = None  # the dome then comes from the outline, as in a run without a depth map
    plain = copy.copy(G)
    plain.gx, plain.gy = G.gx - G.fx, G.gy - G.fy
    st = M.Stage(G)
    f, _, up, high = st.eye
    g = np.maximum((np.arange(st.h) - up) / high, 1e-3)
    area = (f / (high * g**3))[:, None]  # the table inside one pixel
    one = np.ones(len(G.m), np.float32)
    for az, el in ((0.0, M.LOW), M.lamp(5.0)[1:]):
        light = lambda X, rays=20: M.table(X, st, az, el, one, rays)[0].sum(2) * area
        whole = light(G)
        print(f"lamp {az:.1f} degrees to the side, {el:.1f} high")
        for name, X, rays in (
            ("without the depth map", M.Glass(bare), 20),
            ("without the relief from brightness", plain, 20),
            ("CONTROL nothing left out, other rays", G, 17),
        ):
            b = light(X, rays)
            print(
                f"  {name:38s} {moved(whole, b):5.1f} %   after a blur of 3 px {moved(whole, b, 3):5.1f} %"
            )
