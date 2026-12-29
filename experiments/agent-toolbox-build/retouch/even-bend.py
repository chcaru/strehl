"""The reference of line R1 at the joints: light bent forth and back along ONE arc, evenly. It shares no code with the bench and imports nothing of it.

    python -B experiments/agent-toolbox-build/retouch/even-bend.py

A stiff arm comes along the x axis to the joint at 0, 0, bends there by an angle, and goes on stiffly. The bend is an arc of the middle line, `long` px of it, half before the joint and half past it. A px is told by where
the middle line passes it, s, and how far beside that line it lies, d. Straight: x = s, y = d. Bent: the point of the line at s, and d along its normal. So the middle line keeps its length, the inner side is squeezed
evenly along the arc and the outer side is stretched evenly, and nothing is creased. Both ways are exact: the way back is the same rule read the other way.

The arc lies so that its two straight ends, drawn on, meet at the joint: a bone of the arm turns about the joint, as in the call. The figures that it prints are for the 12 made cases of the lane: rms and 99th hundredth of
what differs after the way forth and back, within 1.5 half widths of the joint and 3 px in from the edge, beside a stiff turn by the same angle at the same px. Both read between px by Lanczos with 4 lobes, and both are
rounded to whole codes of 16 bits between the two ways, as a file is."""
import sys

sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                         # noqa: E402
memguard.limit(2.5)
import cv2                                              # noqa: E402
import numpy as np                                      # noqa: E402


class Arc:
    """An even bend by `angle` radians over `long` px of the middle line. `straight(x, y)`: where a place of the bent arm stood in the straight one. `bent(x, y)`: the other way."""

    def __init__(self, angle, long):
        self.a, self.r = angle, long / angle            # the radius, with the sign of the angle
        self.t = self.r * np.tan(angle / 2)             # from the joint back to where the arc begins: the two ends drawn on meet at the joint
        self.long = long

    def bent(self, x, y):
        """The straight arm: s runs along x, and the arc begins at x = -long / 2."""
        s = x + self.long / 2
        a = np.clip(s, 0, self.long) / self.r
        past = np.where(s < 0, s, np.where(s > self.long, s - self.long, 0.))
        cx, cy = -self.t + self.r * np.sin(a), self.r * (1 - np.cos(a))
        return cx + past * np.cos(a) - y * np.sin(a), cy + past * np.sin(a) + y * np.cos(a)

    def straight(self, x, y):
        u, v = x + self.t, y - self.r                   # from the middle of the arc
        sign = np.sign(self.r)
        a = np.arctan2(u * sign, -v * sign)             # the angle passed, 0 where the arc begins, with the sign of the bend
        on = np.clip(a * sign, 0, abs(self.a)) * sign
        s, d = on * self.r, self.r - sign * np.hypot(u, v)
        # before the arc: x and y as they are; past it: turned back
        ex, ey = -self.t + self.r * np.sin(self.a), self.r * (1 - np.cos(self.a))
        c, z = np.cos(self.a), np.sin(self.a)
        p, q = (x - ex) * c + (y - ey) * z, -(x - ex) * z + (y - ey) * c
        first, last = u < 0, p > 0
        s = np.where(first, u, np.where(last, self.long + p, s))
        d = np.where(first, y, np.where(last, q, d))
        return s - self.long / 2, d


def read(a, x, y):
    return np.rint(np.clip(cv2.remap(a, np.float32(x), np.float32(y), cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT), 0, 65535)).astype(np.float32)


def differs(a, straight, bent, frame):
    """What differs after forth and back: `frame` lays a px of the picture in the frame of the joint, and back."""
    (to, fro), h, w = frame, *a.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float64)
    forth = read(a, *fro(*straight(*to(x, y))))
    return np.abs(read(forth, *fro(*bent(*to(x, y)))) - a) / 257


def turn(angle):
    c, s = np.cos(angle), np.sin(angle)
    return (lambda x, y: (c * x + s * y, -s * x + c * y)), (lambda x, y: (c * x - s * y, s * x + c * y))


def figures(a, joint, along, angle, half, inside):
    """((rms, 99th) of the even bend, (rms, 99th) of the stiff turn) at the px `inside` [y, x]. `along`: the way the first bone runs, in radians; `half`: the half width of the arm there."""
    c, s = np.cos(along), np.sin(along)
    to = lambda x, y: (c * (x - joint[0]) + s * (y - joint[1]), -s * (x - joint[0]) + c * (y - joint[1]))
    fro = lambda x, y: (joint[0] + c * x - s * y, joint[1] + s * x + c * y)
    arc = Arc(angle, 3. * half)
    out = []
    for straight, bent in ((arc.straight, arc.bent), turn(angle)):
        d = differs(a, straight, bent, (to, fro))[inside]
        out.append((float(np.sqrt((d ** 2).mean())), float(np.percentile(d, 99))))
    return out


def skin(lot, fine, size=700):
    """The made skin of the 12 cases: fine grain of a chosen size, a slow light, and noise."""
    soft = lambda s: cv2.GaussianBlur(lot.normal(0, 1, (size, size)).astype(np.float32), (0, 0), s)
    t, u = soft(fine), soft(6)
    return np.rint(np.clip(100 + 25 * t / t.std() + 20 * u / u.std() + lot.normal(0, 2.5, (size, size)), 5, 250) * 257).astype(np.float32)


def main():
    lot = np.random.default_rng(4)
    x, y = lot.uniform(-60, 60, (2, 4000))              # first that it is exact: there and back, and nothing creased
    for angle in np.radians((-25, 5, 15, 25)):
        arc = Arc(angle, 105.)
        gone = np.abs(np.array(arc.straight(*arc.bent(x, y))) - (x, y)).max()
        far = np.array(arc.bent(np.float64(200), np.float64(0)))
        print(f'{np.degrees(angle):4.0f} degrees: the way back is exact to {gone:.1e} px; the far end lies {np.degrees(np.arctan2(far[1], far[0])):.2f} degrees round the joint')
    print('fine, degrees, half width | even bend rms, 99th | stiff turn rms, 99th | even bend over stiff turn')
    for fine in (.8, 1.5):
        a = skin(lot, fine)
        for degrees in (5, 15, 25):
            for half in (18, 35):
                joint, along = (350., 350.), np.radians(30)
                Y, X = np.mgrid[0:700, 0:700].astype(np.float64)
                d = -np.sin(along) * (X - joint[0]) + np.cos(along) * (Y - joint[1])
                inside = (np.hypot(X - joint[0], Y - joint[1]) < 1.5 * half) & (np.abs(d) < half - 3)
                (r, q), (u, v) = figures(a, joint, along, np.radians(degrees), half, inside)
                print(f'{fine:4} {degrees:4} {half:4} | {r:6.2f} {q:6.2f} | {u:6.2f} {v:6.2f} | {r / u:.2f} {q / v:.2f}', flush=True)


if __name__ == '__main__':
    main()
