"""AFTER the run, not a pass line: where do the last steps between the two pictures come from?   python -B why.py make | hold
The rounding of the layer's file (16 bits along the root of each tile's range of light, 16 bits for the mask) is put into Python's
mix, one part at a time, and each such mix is developed as a plain master. If the rounding is the cause, the mix with both parts
gives the engine's picture."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard                                                                 # noqa: E402
memguard.limit(2.5)
import json, pathlib                                                            # noqa: E401,E402
import numpy as np, tifffile                                                    # noqa: E401,E402
G = pathlib.Path('G:/strehl-work/tb-review-kept-recipe/probe')


def coded():
    """The light and the mask as the file holds them."""
    raw = next((G / 'kept/data').iterdir()).read_bytes()
    a = raw.index(b'\n') + 1; b = raw.index(b'\n', a) + 1; head = json.loads(raw[a:b]); W, H = head['size']
    light, mask, top = np.zeros((H, W, 3), np.float32), np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for tx, ty, low, high, masked in head['tiles']:
        s = np.s_[ty * 256:ty * 256 + 256, tx * 256:tx * 256 + 256]
        q = np.frombuffer(raw, '<u2', 3 * 65536, b).reshape(256, 256, 3); b += 6 * 65536
        light[s] = low + (high - low) * (q / 65535.) ** 2; top[s] = high; mask[s] = 1
        if masked:
            mask[s] = np.frombuffer(raw, '<u2', 65536, b).reshape(256, 256) / 65535.; b += 2 * 65536
    assert b == len(raw)
    return light, mask, top


light, mask, top = coded()
cure, trial, m = tifffile.imread(G / 'cure.tiff'), tifffile.imread(G / 'trial.tiff'), np.load(G / 'mask.npy')
on = np.where((m > 0)[..., None], cure + (trial - cure) / np.maximum(m, 1e-6)[..., None], 0)
if sys.argv[1] == 'make':
    words = tifffile.TiffFile(G / 'cure.tiff').pages[0].tags['ImageDescription'].value
    lay = lambda v, k: np.where((k > 0)[..., None], cure + (v - cure) * k[..., None], cure).astype(np.float32)
    for name, v in {'coded-both': lay(light, mask), 'coded-light': lay(light, m), 'coded-mask': lay(on, mask)}.items():
        (G / f'{name}.tiff').unlink(missing_ok=True)
        tifffile.imwrite(G / f'{name}.tiff', v, photometric='rgb', description=words, metadata=None, rowsperstrip=256)
else:
    read = lambda n: tifffile.imread(G / 'given' / f'{n}.tif').astype(np.int32)
    was, kept, inside = read('python'), read('kept'), m > 0
    for n in ('coded-both', 'coded-light', 'coded-mask'):
        a, b = np.abs(read(n) - kept).max(2)[inside], np.abs(read(n) - was).max(2)[inside]
        print(f'{n:12} from the engine\'s layer: most {a.max():3}, 99 % {np.quantile(a, .99):5.1f}; from Python\'s mix: most {b.max():3}, 99 % {np.quantile(b, .99):5.1f}, px over 16: {int((b > 16).sum())}')
    d = np.abs(kept - was).max(2); far = d > 16
    print(f'the {int(far.sum())} px over the line: light in the picture {np.quantile(trial[far].min(1), [0, .5, 1])} (darkest colour: least, middle, most), the brightest light in their tiles {np.unique(top[far]).round(2)}')
    e = np.abs(np.rint(kept / 257.) - np.rint(was / 257.)).max(2)
    print(f'as 8 bits: px that differ {int((e > 0).sum())} of {int(inside.sum())}, the most {int(e.max())}')
