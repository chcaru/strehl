"""Lane site-sdr: shared picture measures.

- `light`: mean display-linear luminance (sRGB decoded, Rec.709 weights) over every pixel.
- `chroma`: median OKLab chroma of lit pixels (luminance above 0.01), every 2nd pixel each way.
- `clip`: per cent of pixels with any channel at the top code.
- `ground`: over a ground mask, the per cent of pixels exactly black in all three channels and the
  largest channel value there, in 8-bit codes.

Inputs are float arrays in 0..1 (sRGB coded), shape (h, w, 3).
"""
import numpy as np
from PIL import Image
import pillow_avif  # noqa: F401
import imagecodecs
import tifffile

W709 = np.array([0.2126, 0.7152, 0.0722])


def srgb_decode(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def srgb_encode(y):
    y = np.clip(y, 0.0, 1.0)
    return np.where(y <= 0.0031308, y * 12.92, 1.055 * y ** (1 / 2.4) - 0.055)


def oklab(lin):
    m1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929],
                   [0.2119034982, 0.6806995451, 0.1073969566],
                   [0.0883024619, 0.2817188376, 0.6299787005]])
    m2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468],
                   [1.9779984951, -2.4285922050, 0.4505937099],
                   [0.0259040371, 0.7827717662, -0.8086757660]])
    lms = np.cbrt(np.maximum(lin @ m1.T, 0))
    return lms @ m2.T


def read_8bit(path):
    """What the site's build sees: Pillow's decode, 8-bit RGB."""
    with Image.open(path) as im:
        return np.asarray(im.convert('RGB'), dtype=np.float64) / 255.0


def read_exact(path):
    """Full precision: libavif (imagecodecs) for AVIF, tifffile for 16-bit TIFF."""
    path = str(path)
    if path.lower().endswith('.avif'):
        a = imagecodecs.avif_decode(open(path, 'rb').read())
        top = 1023.0 if a.dtype == np.uint16 and a.max() > 255 else (255.0 if a.dtype == np.uint8 else 1023.0)
        return a[..., :3].astype(np.float64) / top, int(top)
    a = tifffile.imread(path)
    top = 65535.0 if a.dtype == np.uint16 else 255.0
    return a[..., :3].astype(np.float64) / top, int(top)


def stats(img):
    lin = srgb_decode(img)
    y = lin @ W709
    sub = lin[::2, ::2]
    lit = (sub @ W709) > 0.01
    lab = oklab(sub)
    chroma = np.hypot(lab[..., 1], lab[..., 2])[lit]
    return {
        'light': float(y.mean()),
        'chroma': float(np.median(chroma)) if chroma.size else 0.0,
        'clip': float(100 * (img >= 1.0 - 1e-9).any(-1).mean()),
    }


def ground(img, mask):
    codes = np.round(img * 255.0)
    g = codes[mask]
    return {
        'ground_px': int(mask.sum()),
        'ground_black_pct': float(100 * (g.max(-1) == 0).mean()) if g.size else float('nan'),
        'ground_max_code': int(g.max()) if g.size else -1,
    }


def ground_mask(ref, shape, erode_frac=0.004):
    """Ground: pixels exactly black in Strehl's own SDR export, eroded so edges of the subject are
    left out, then taken to `shape` by nearest neighbour."""
    import scipy.ndimage as ndi
    black = ref.max(-1) == 0
    r = max(1, int(round(erode_frac * max(ref.shape[:2]))))
    black = ndi.binary_erosion(black, iterations=r)
    ys = (np.arange(shape[0]) + 0.5) * ref.shape[0] / shape[0]
    xs = (np.arange(shape[1]) + 0.5) * ref.shape[1] / shape[1]
    return black[ys.astype(int)[:, None], xs.astype(int)[None, :]]
