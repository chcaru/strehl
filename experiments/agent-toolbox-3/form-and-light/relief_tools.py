"""The curve of focus of small cells, from the placed planes of the dump."""
import numpy as np
from scipy import ndimage as nd

D = 'G:/strehl-work/qf-review-hazerule/dump-sternocera/'


def curve(*sizes):
    """Fine light (between 0.8 and 2 merge px) squared, for each of 131 planes, on cells of the given sizes."""
    C = {s: [] for s in sizes}
    for i in range(131):
        a = np.memmap(f'{D}p2-f{i:03d}-r1.f32', np.float32, 'r', shape=(13, 1024, 1024))
        g = (a[1] + a[2] + a[4] + a[11]) / 4
        e = nd.gaussian_filter(g, .8) - nd.gaussian_filter(g, 2.0)
        for s in sizes:
            C[s].append(nd.gaussian_filter(e * e, s / 2)[s // 2::s, s // 2::s])
    return np.array(C[sizes[0]]) if len(sizes) == 1 else {s: np.array(v) for s, v in C.items()}


def depth(c, at):
    k = nd.gaussian_filter1d(c, 1.0, axis=0)
    p = k.argmax(0)
    w = np.where(np.abs(np.arange(len(at))[:, None, None] - p) <= 5, np.maximum(k - np.median(k, 0), 0), 0) ** 2
    return (w * at[:, None, None]).sum(0) / np.maximum(w.sum(0), 1e-30), k.max(0) / np.maximum(np.median(k, 0), 1e-30)
