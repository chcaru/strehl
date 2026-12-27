import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5); sys.path.pop(0)
import io, numpy as np, tifffile
from PIL import Image
def told(f):
    try: f(); return 'reads'
    except Exception as e: return f'{type(e).__name__}: {str(e)[:110]}'
a = np.arange(64*64, dtype=np.uint8).reshape(64, 64)
for c in ('tiff_lzw', 'jpeg', 'tiff_adobe_deflate', 'packbits'):
    b = io.BytesIO()
    try: Image.fromarray(a).save(b, 'TIFF', compression=c)
    except Exception as e: print(c, 'not written', e); continue
    b.seek(0); print(c, told(lambda: tifffile.imread(b)))
b = io.BytesIO(); tifffile.imwrite(b, np.arange(4096, dtype=np.uint16).reshape(64, 64), compression='zlib', predictor=True); b.seek(0); print('deflate, predictor 2:', told(lambda: tifffile.imread(b)))
