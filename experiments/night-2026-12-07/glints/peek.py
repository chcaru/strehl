# python peek.py <capture> <index.json> <plane> <out.png> [tier] [shutter] [member]
"""Quick look: one RAW of a plane, 2x2-binned luma, downsampled 4x more, sRGB of the linear value scaled so
the 99.5th percentile is white; prints the clipped-site count and the share of sites above half scale."""
import importlib.util, json, pathlib, sys, tempfile
import numpy as np, rawpy
from PIL import Image
sys.path.insert(0, str(pathlib.Path(__file__).parents[2] / 'improvement-opportunities-2026-12-05' / 'analysis'))
import raws
cap, idx, plane, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
tier = sys.argv[5] if len(sys.argv) > 5 else 'base'
shutter = int(sys.argv[6]) if len(sys.argv) > 6 and sys.argv[6] != '-' else None
member = int(sys.argv[7]) if len(sys.argv) > 7 else 1
rows = [r for r in json.loads(pathlib.Path(idx).read_text()) if r['plane'] == plane and r['tier'] == tier
        and r['member'] == member and (shutter is None or r['shutter'] == shutter)]
r = sorted(rows, key=lambda r: r['unix_ms'])[-1]
with tempfile.TemporaryDirectory(dir='C:/strehl-scratch/night/glints') as t:
    arw = raws.restore(pathlib.Path(cap) / (r['name'] + '.straw'), t)
    with rawpy.imread(str(arw)) as raw:
        img = raw.raw_image_visible.copy()
        black = float(raw.black_level_per_channel[0])
    arw.unlink()
print(r['name'], 'focus', r['focus'], 'shutter', r['shutter'], 'clipped', int((img >= 16383 - 64).sum()),
      'max', int(img.max()), 'share > half', float(((img - black) > 8000).mean()))
h, w = img.shape
lum = (img[:h // 8 * 8, :w // 8 * 8].astype(np.float32) - black).reshape(h // 8, 8, w // 8, 8).mean((1, 3))
lum = np.clip(lum / np.percentile(lum, 99.5), 0, 1)
v = np.where(lum <= 0.0031308, lum * 12.92, 1.055 * lum ** (1 / 2.4) - 0.055)
Image.fromarray((v * 255).astype(np.uint8)).save(out)
