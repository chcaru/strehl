"""A layered file, written by hand (Adobe's published PSD layout): a pane a layer, each holding the picture after its step only where
the step changed something. Then opened by a second program (Pillow), which lays the layers over each other: is it the chosen picture?"""
import struct, numpy as np
from PIL import Image
N = ['0-merge', '1-glints', '2-haze', '3-dust', '4-curve', '5-map', '6-pure', '7-ground']
S = [(np.load('small/%s.npy' % n) * 255 + .5).astype(np.uint8) for n in N]; H, W = S[0].shape[:2]
L = [('Merge', S[0], np.full((H, W), 255, np.uint8))] + [(n[2:].capitalize(), b, ((a != b).any(-1) * 255).astype(np.uint8)) for n, a, b in zip(N[1:], S[:-1], S[1:])]
pk = lambda s: struct.pack('>B', len(s)) + s.encode() + b'\0' * (-(1 + len(s)) % 4)
rec, dat = b'', b''
for name, rgb, a in L:
    ys, xs = np.nonzero(a); t, l, b, r = ys.min(), xs.min(), ys.max() + 1, xs.max() + 1; r += (r - l) % 2 if r < W else 0; l -= (r - l) % 2 if l else 0; b += (b - t) * (r - l) % 2 if b < H else 0; n = (b - t) * (r - l) + 2
    ex = struct.pack('>II', 0, 0) + pk(name)
    rec += struct.pack('>4iH', t, l, b, r, 4) + b''.join(struct.pack('>hI', c, n) for c in (0, 1, 2, -1)) + b'8BIMnorm' + struct.pack('>4BI', 255, 0, 0, 0, len(ex)) + ex
    dat += b''.join(b'\0\0' + c[t:b, l:r].tobytes() for c in (rgb[..., 0], rgb[..., 1], rgb[..., 2], a))
info = struct.pack('>h', len(L)) + rec + dat; info += b'\0' * (len(info) % 2)
body = struct.pack('>I', len(info)) + info + struct.pack('>I', 0)
open('layered.psd', 'wb').write(b'8BPS' + struct.pack('>H6xHIIHH', 1, 3, H, W, 8, 3) + struct.pack('>II', 0, 0) + struct.pack('>I', len(body)) + body + b'\0\0' + S[-1].transpose(2, 0, 1).tobytes())
# Pillow 12.2.0 counts a layer's bytes from the start of the layer block, not of the file; the offset is put right here
im = Image.open('layered.psd'); names = [x[0] for x in im.layers]; p0 = im._layers_position; out = np.zeros((H, W, 3), np.uint8)
for name, mode, box, tile in im.layers:
    x0, y0, x1, y1 = box; im.fp = im._fp; im._mode = mode; im.tile = [t._replace(offset=t.offset + p0) for t in tile]; im._im = None; q = np.asarray(im)[y0:y1, x0:x1]
    k = q[..., 3] > 0; out[y0:y1, x0:x1][k] = q[k][:, :3]
print((W, H), names, 'pixels that differ from the chosen picture at this size:', int((out != S[-1]).any(-1).sum()))
