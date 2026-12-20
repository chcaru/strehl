"""qf-veilseam: extract luma (BT.709) crops of the reviewer's masters into this lane's scratch (read-only memmap of
the sources; nothing written beside them).

    python -I extract.py

Region: master rows Y0..Y1, columns X0..X1 of today's frame (Coff's), each master read at its registration
shift (out[y, x] = M[y + dy, x + dx], the reviewer's convention in veilblend.py). Shifts are the reviewer's:
P41to52 (+10, -4) so its eye edge meets P10to20's, P10to20 (+54, -13) registered on the pronotum, P47 (+25, -6).
Writes data/<name>.npy (float32 luma) and a 4x-reduced PNG per crop for orientation only (look/).
"""
import numpy as np
import tifffile
from PIL import Image

W = 'C:/strehl-scratch/impl/qf-review-depthwin/work'
OUT = 'C:/strehl-scratch/impl/qf-veilseam'
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
Y0, Y1, X0, X1 = 2900, 5460, 0, 2560
SRC = {
    'today': ('Coff', 0, 0),
    'win': ('Cwin', 0, 0),
    'eye': ('P41to52', 10, -4),
    'bright': ('P10to20', 54, -13),
    'p47': ('P47', 25, -6),
}


def crop(name, dx, dy):
    m = tifffile.memmap('%s/%s/master.tiff' % (W, name), mode='r')
    h, w = m.shape[:2]
    ys = np.clip(np.arange(Y0, Y1) + dy, 0, h - 1)
    xs = np.clip(np.arange(X0, X1) + dx, 0, w - 1)
    a = np.asarray(m[ys[0]:ys[-1] + 1, xs[0]:xs[-1] + 1, :3], dtype=np.float32)
    # replicate where a shift ran past the frame (none for these shifts and this region; asserted)
    assert a.shape[:2] == (Y1 - Y0, X1 - X0), a.shape
    return a @ LUMA, (h, w)


for key, (name, dx, dy) in SRC.items():
    a, shape = crop(name, dx, dy)
    np.save('%s/data/%s.npy' % (OUT, key), a.astype(np.float32))
    v = a.reshape(a.shape[0] // 4, 4, a.shape[1] // 4, 4).mean(axis=(1, 3))
    v = np.clip(v / 0.25, 0, 1) ** (1 / 2.2)
    Image.fromarray((v * 255).astype(np.uint8)).save('%s/look/%s-overview-4x.png' % (OUT, key))
    print(key, name, 'frame', shape, 'crop', a.shape, 'mean %.5f p1 %.5f p99 %.5f' % (
        a.mean(), np.percentile(a, 1), np.percentile(a, 99)))
