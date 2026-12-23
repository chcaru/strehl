"""The measures of Stage 0b that the review did not have. Imported, not run.

Lines: the node form is out by an amount that repeats from node to node, so its error would show as lines along the contours of M. `phase` is where M
stands between its two nodes, 0 to 1. `span` is the light of the node form over the exact rule's, taken in eight bins of that phase, greatest less least.
Fooled by: lines that go up at some nodes and down at others (they cancel; the difference picture shows them), and few px in a bin.
"""
import numpy as np

LINES = .005        # half a per cent of light
BINS = 8


def phase(m, npo):
    x = np.maximum(np.asarray(m, np.float32), 2. ** -4)
    sh = {1: 23, 2: 22, 4: 21}[npo]
    i = np.ascontiguousarray(x).view(np.int32) >> sh
    a, b = ((i + j) << sh for j in (0, 1))
    a, b = (np.ascontiguousarray(v.astype(np.int32)).view(np.float32) for v in (a, b))
    return (x - a) / (b - a)


def span(v, ref, m, where, npo, least=2000):
    p = np.minimum((phase(m, npo) * BINS).astype(int), BINS - 1)[where]
    n = np.bincount(p, minlength=BINS)
    q = np.bincount(p, v[where].astype(np.float64), BINS) / np.maximum(np.bincount(p, ref[where].astype(np.float64), BINS), 1e-9)
    q = q[n >= least]
    return float(q.max() - q.min()) if len(q) > 1 else float('nan')
