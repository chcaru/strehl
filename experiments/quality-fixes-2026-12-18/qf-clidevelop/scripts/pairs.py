"""qf-clidevelop: pairs of crops from HDR AVIF exports, the same region and display transform on every side.

    python -I pairs.py <out dir> <stem> <x> <y> <s> <zoom> <T,...> <label>=<export.avif> [...]

For each transform T a PNG with the sides left to right (4 px grey rule between), each an s x s crop at (x, y)
of the export's own pixels, enlarged by `zoom` with nearest neighbour (zoom 1 is native). Transforms are the
qf-restack review's (rv.py), restated: PQ -> nits / 203 (reference white 1.0), Rec.2020 -> Rec.709 linear,
times the gain (T1 x1, T2 x16 = +4 stops, T3 x1/4 = -2 stops, T4 x4 = +2 stops), identity to 0.8 then a soft
shoulder, sRGB-coded, 8 bit. Also, per side, the crop's own 10-bit PQ codes written losslessly as an AVIF tagged
BT.2020 / PQ (for an HDR screen; matrix identity so the codes survive) and as a 16-bit PNG of the T1 view.
Prints the file names and the mean nits of each side's crop.
"""
import pathlib
import sys

import imagecodecs
import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from pairs_lib import WORDS, nits, show  # noqa: E402


out, stem = pathlib.Path(sys.argv[1]), sys.argv[2]
x, y, s, zoom = (int(v) for v in sys.argv[3:7])
transforms = sys.argv[7].split(',')
sides = [a.split('=', 1) for a in sys.argv[8:]]
out.mkdir(parents=True, exist_ok=True)
crops = []
for label, path in sides:
    a = imagecodecs.avif_decode(pathlib.Path(path).read_bytes())
    assert a.max() <= 1023, 'expected 10-bit codes'
    c = np.ascontiguousarray(a[y:y + s, x:x + s, :3]).astype(np.uint16)
    assert c.shape[:2] == (s, s), ('crop leaves the picture', path, a.shape)
    crops.append((label, c))
    av = out / ('%s-%d-%d-%d-%s.avif' % (stem, x, y, s, label))
    av.write_bytes(imagecodecs.avif_encode(c, level=100, bitspersample=10, pixelformat='444', primaries=9,
                                           transfer=16, matrix=0))
    back = imagecodecs.avif_decode(av.read_bytes())
    png16 = out / ('%s-%d-%d-%d-%s-T1.png' % (stem, x, y, s, label))
    imagecodecs.imwrite(png16, (show(c, 'T1') * 65535 + 0.5).astype(np.uint16))
    print('%s mean %.4f nits; crop AVIF %s lossless %s; %s' % (
        label, float((nits(c) @ np.array([0.2627, 0.6780, 0.0593], np.float32)).mean()), av.name,
        bool(np.array_equal(back, c)), png16.name), flush=True)
for t in transforms:
    tiles = []
    for i, (label, c) in enumerate(crops):
        v = (show(c, t) * 255 + 0.5).astype(np.uint8)
        v = np.repeat(np.repeat(v, zoom, 0), zoom, 1)
        if i:
            tiles.append(np.full((v.shape[0], 4, 3), 128, np.uint8))
        tiles.append(v)
    name = out / ('%s-%d-%d-%d-z%d-%s-%s.png' % (stem, x, y, s, zoom, t, '-vs-'.join(l for l, _ in crops)))
    Image.fromarray(np.concatenate(tiles, 1)).save(name)
    print(name.name, WORDS[t], flush=True)
