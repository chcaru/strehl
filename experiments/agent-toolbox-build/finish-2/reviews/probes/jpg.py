import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# jpg.py TIFF JPG: is the JPG that TIFF, by the finish's own way to 8 bits and its own quality?
import io, numpy as np, tifffile; from PIL import Image; Image.MAX_IMAGE_PIXELS = None
O = tifffile.TiffFile(sys.argv[1]).asarray(out='memmap'); b = np.concatenate([((O[y:y+528].astype(np.uint32) * 255 + 32767) // 65535).astype(np.uint8) for y in range(0, len(O), 528)]); f = io.BytesIO(); Image.fromarray(b).save(f, 'JPEG', quality=92, subsampling=0)
j = np.asarray(Image.open(sys.argv[2])); print('against the TIFF, most', int(np.abs(j.astype(np.int16) - b).max()), 'of 255'); del b; k = np.asarray(Image.open(f)); print('px that differ from that TIFF laid down the same way', int((j != k).any(-1).sum()))
