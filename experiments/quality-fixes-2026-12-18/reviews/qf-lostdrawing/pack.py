from lib import *
from PIL import Image
D = pathlib.Path(sys.argv[1])
for n in SUBJECTS:
    im = Image.open('sheets/%s.png' % n).convert('RGB'); o = D / (n + '-for-the-owner.png'); im.save(o, optimize=True); a = o.stat().st_size
    im.save('sheets/%s.jpg' % n, quality=95, subsampling=0); print(n, a // 1000, os.path.getsize('sheets/%s.jpg' % n) // 1000)
