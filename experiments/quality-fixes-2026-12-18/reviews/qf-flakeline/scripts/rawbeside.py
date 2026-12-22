"""A plane from the raws beside the masters at one place: python rawbeside.py OUT.png <scan> <x>,<y> <white> <plane>[,<plane>] <label>=<master> ...
The raw panel is the reviewer's own half-size reading (refscan.py's cube), doubled in size, put into the master's colours by
the fitted matrix; the masters are native. 340 px windows round x, y."""
import re, sys
import cv2, numpy as np, tifffile
from PIL import Image, ImageDraw, ImageFont
out, scan, xy, white, pl = sys.argv[1:6]
x, y = map(int, xy.split(',')); white = float(white)
A = np.array(eval('[' + re.sub(r'\s+', ' ', re.search(r'rows R G B\n\[(.*?\])\]', open('logs/cmp3-%s.log' % scan).read() if __import__('os').path.exists('logs/cmp3-%s.log' % scan) else open('logs/cmp2-%s.log' % scan).read(), re.S)[1]).replace('] [', '],[').replace('[ ', '[').replace(' ', ',').replace(',,', ',') + ']'))
P = list(np.load('scans/%s/planes.npy' % scan)); C = np.load('scans/%s/cube-%d-%d.npy' % (scan, x, y))
n = 340; T = []
for p in pl.split(','):
    q = np.tensordot(np.linalg.inv(A), C[P.index(int(p))], 1).transpose(1, 2, 0)
    q = cv2.resize(q.astype(np.float32), None, fx=2, fy=2, interpolation=cv2.INTER_LINEAR)
    T.append(('raws, plane %s' % p, q[10:10 + n, 10:10 + n]))
for a in sys.argv[6:]:
    l, f = a.split('=', 1); T.append((l, np.asarray(tifffile.memmap(f, mode='r')[y - 170:y + 170, x - 170:x + 170])))
s = Image.new('RGB', (len(T) * (n + 4) - 4, n + 20), (40, 40, 40)); d = ImageDraw.Draw(s)
for i, (l, v) in enumerate(T):
    v = np.clip(v.astype(float) / white, 0, 1); v = np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055); v = (v * 255 + .5).astype(np.uint8)
    v = np.pad(v, ((0, n - v.shape[0]), (0, n - v.shape[1]), (0, 0))); s.paste(Image.fromarray(v), (i * (n + 4), 20)); d.text((i * (n + 4) + 3, 3), l, (230, 230, 230), font=ImageFont.load_default(12))
s.save(out)
