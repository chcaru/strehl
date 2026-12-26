"""Claim 3 and claim 6 again: other arms of the layer from the whole render's own merge against the whole renders' masters, and card against processor."""
from w import *
for name in ('scarab', 'dragonfly'):
    d = WIN[name]; h = head(d); whole = np.fromfile(d/'whole.f32', '<f4')
    for arm, sets, t in (('today', {}, MASTER), ('ring, radius 4', {'STREHL_GLINT_LAYER_RING': 'layer'}, RING4), ('layer off', LAYEROFF, OFF)):
        a, _, _ = finish(d, 'c3', sets, REC(name), whole); print(name, arm, 'against the whole render, median / 99 % / greatest, from 256 px', dn(a, target(t[name], d), 256), flush=True)
    a, _, _ = finish(d, 'c3', {}, REC(name)); b, _, _ = finish(d, 'c3', {}, REC(name), on='card'); q = (a != b).any(2); i = np.argwhere(q); H, W = q.shape
    print(name, 'folded anew, card against processor: values that differ', int((a != b).sum()), 'deepest', int(np.minimum.reduce([i[:, 0], i[:, 1], H-1-i[:, 0], W-1-i[:, 1]]).max()) if len(i) else None, flush=True)
