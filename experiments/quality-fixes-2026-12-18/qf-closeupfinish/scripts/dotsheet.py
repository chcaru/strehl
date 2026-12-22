"""Contact sheet of places: each 60 px square shown four times larger, as displayed and 20 times brighter.
python dotsheet.py <avif> <out png> <gain> <half> <x,y> ..."""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupfinish/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import pairs as P
from PIL import Image, ImageDraw
a = P.load(sys.argv[1]); g = float(sys.argv[3]); h = int(sys.argv[4]); pts = [tuple(int(float(v)) for v in p.split(',')) for p in sys.argv[5:]]
C = 180; cols = 5; rows = -(-len(pts) // cols)
s = Image.new('RGB', (cols * (2 * C + 10), rows * (C + 18))); d = ImageDraw.Draw(s)
for i, (x, y) in enumerate(pts):
    x0, y0 = min(max(x - h, 0), 9504 - 2 * h), min(max(y - h, 0), 6336 - 2 * h); q = a[y0:y0 + 2 * h, x0:x0 + 2 * h]
    X, Y = i % cols * (2 * C + 10), i // cols * (C + 18)
    s.paste(P.show(q).resize((C, C), 0), (X, Y + 15)); s.paste(P.show(q * g).resize((C, C), 0), (X + C + 2, Y + 15))
    d.text((X, Y + 2), '%d,%d  peak %.1f nits' % (x, y, q.max()), fill=(255, 255, 255))
s.save(sys.argv[2])
