"""One colour of a whole plane from the lane's strips."""
from mine import *


def strips(name, plane):
    H, W = 792, 4752
    sites = json.load(open(OUT / ('w%s-off-0/shots.json' % name)))['joined']['sites']

    def full(arm, what, c, kind='<f4'):
        out = np.zeros((8 * H, 2 * W), kind)
        size = np.dtype(kind).itemsize * H * W
        for p, (dx, dy, q) in enumerate(sites):
            if q == c:
                out[dy::2, dx::2] = np.concatenate([np.fromfile(OUT / ('w%s-%s-%d' % (name, arm, k)) / ('%s-%d.%s' % (what, plane, 'u8' if kind == 'u1' else 'f32')), kind, H * W, offset=p * size).reshape(H, W) for k in range(4)])
        return out
    return full
