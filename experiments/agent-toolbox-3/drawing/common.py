"""What every drawing probe shares: the inputs, the reader and ONE display transform."""
import pathlib

import cv2
import numpy as np
import tifffile

cv2.setNumThreads(4)
W = pathlib.Path('G:/strehl-work/tb3-drawing')
LIB = pathlib.Path('C:/Users/chris/Pictures/Strehl')
IMPL = pathlib.Path('C:/strehl-scratch/impl')
MASTERS = {
    'cyphogastra': IMPL / 'qf-javanicafinish/runs/p1/master.tiff',
    'sternocera': IMPL / 'qf-sternocera/stage-c/out/A/master.tiff',
    'butterfly': LIB / 'strehl-1796662060204-26336-0/master.tiff',
    'dragonfly': IMPL / 'restack/dragonfly/master.tiff',
    'weevil': IMPL / 'restack/glitter-weevil/master.tiff',
    'green-scarab': IMPL / 'restack/green-scarab/master.tiff',
    'green-gold-scarab': IMPL / 'restack/green-gold-scarab/master.tiff',
    'harlequin': LIB / 'strehl-1795302244937-97304-0/master.tiff',
}
DEPTHS = {
    'cyphogastra': IMPL / 'qf-javanicafinish/runs/p1/result.depth.tif',
    'sternocera': IMPL / 'qf-sternocera/stage-c/out/A/result.depth.tif',
}


def master(name):
    """The linear master, not loaded: slice it."""
    return tifffile.memmap(str(MASTERS[name]), mode='r')


def small(name, k=8):
    """The master averaged over k x k, cached in scratch."""
    f = W / 'small' / ('%s-%d.npy' % (name, k))
    if f.exists():
        return np.load(f)
    m = master(name)
    h, w = m.shape[0] // k, m.shape[1] // k
    o = np.empty((h, w, 3), np.float32)
    for y in range(0, h, 64):
        a = np.array(m[y * k:min(h, y + 64) * k, :w * k])
        o[y:y + a.shape[0] // k] = a.reshape(-1, k, w, k, 3).mean((1, 3))
    f.parent.mkdir(exist_ok=True)
    np.save(f, o)
    return o


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - 0.055)


def show(lin, white, knee=0.7):
    """THE display transform of this topic: linear / white, a soft shoulder over `knee`, sRGB, 8 bit."""
    v = np.maximum(np.asarray(lin, np.float32), 0) / white
    over = v > knee
    v = np.where(over, knee + (1 - knee) * (1 - np.exp(-(v - knee) / (1 - knee))), v)
    return (srgb(v) * 255 + 0.5).astype(np.uint8)


def save(path, rgb8, q=93):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    a = rgb8[..., ::-1] if rgb8.ndim == 3 else rgb8
    ok, b = cv2.imencode(path.suffix, a, [cv2.IMWRITE_JPEG_QUALITY, q] if path.suffix == '.jpg' else [])
    assert ok
    path.write_bytes(b.tobytes())


AMBER = np.array([255, 170, 40], np.float32)


def marked(rgb8, share):
    """The picture as its account shows it: captured light in grey, drawn light in amber by its share. Nobody writes this
    down: `share` is what the layers' own masks add up to."""
    g = (rgb8.astype(np.float32) @ np.array([.3, .59, .11], np.float32))[..., None]
    s = np.clip(share, 0, 1)[..., None]
    return np.clip(g * .75 * (1 - s) + s * (AMBER / 255 * (60 + .9 * g)), 0, 255).astype(np.uint8)


def fit(rgb8, width):
    h = round(rgb8.shape[0] * width / rgb8.shape[1])
    return cv2.resize(rgb8, (width, h), interpolation=cv2.INTER_AREA)


def label(rgb8, text, size=1.0):
    """A caption bar above a panel."""
    bar = np.full((int(34 * size), rgb8.shape[1], 3), 24, np.uint8)
    cv2.putText(bar, text, (int(10 * size), int(23 * size)), cv2.FONT_HERSHEY_SIMPLEX, .55 * size, (225, 225, 225), max(1, round(size)), cv2.LINE_AA)
    return np.vstack([bar, rgb8])
