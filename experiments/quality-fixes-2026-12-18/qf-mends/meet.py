"""The places where both changes meet, 5 times enlarged: python -B meet.py OUT.png WHICH [x,y ...]

The sharp shot of the mend through the whole finish (the newer final round it), the newer final, each candidate, the new file WHICH; below it the same with the fine step alone, 6 times."""
from touched import *                                                           # noqa: F403
MEET = [(4420, 4849), (3662, 2594)]
S_ = __import__('bench.stripes', fromlist=['without'])


def row(files, x, y, h=30, big=5, fine=False):
    c = np.s_[y + Y - h:y + Y + h, x - h:x + h]
    out = []
    for a in files:
        v = np.asarray(a[c], np.float32) / 257
        if fine:                                                                # what `without` takes off, over the light: the grid alone
            r = (v / 255) ** 1.1
            v = np.clip(128 + 6 * 255 * (r - S_.without(r)), 0, 255)
        out.append(np.pad(np.uint8(np.clip(v, 0, 255)).repeat(big, 0).repeat(big, 1), ((2, 2), (2, 2), (0, 0))))
    return np.hstack(out)


if __name__ == '__main__':
    files = [file(q) for q in ('shots-whole', 'newer', 'nogrid', 'candidate-3', sys.argv[2])]
    at = [tuple(int(v) for v in q.split(',')) for q in sys.argv[3:]] or MEET
    cv2.imwrite(sys.argv[1], np.vstack([row(files, x, y, fine=f) for x, y in at for f in (False, True)])[..., ::-1])
