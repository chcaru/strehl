import pathlib, numpy as np
from PIL import Image
D = pathlib.Path('G:/strehl-work/tb-review-history-on/tmp/off1-1798461816322876100'); r = lambda k, n: (D / k / 'run' / n)
a, b = (np.asarray(Image.open(r(k, 'source-result-Web.jpg'))) for k in ('main', 'head')); print('Web.jpg pixels the same', (a == b).all())
for n in ('source-result-Web.jpg', 'source-result-HDR.avif'):
    x, y = (np.frombuffer(r(k, n).read_bytes(), 'u1') for k in ('main', 'head')); w = np.flatnonzero(x != y); print(n, 'bytes that differ', len(w), 'from', w.min(), 'to', w.max(), bytes(x[w.min()-12:w.max()+6])[:70])
p = [sorted(q.read_bytes() for q in (D / k / 'state/photo-history').glob('*.preview')) for k in ('main', 'head')]
for x, y in zip(*[sorted(v, key=lambda t: t[2000:]) for v in p]): x, y = np.frombuffer(x, 'u1'), np.frombuffer(y, 'u1'); print('preview', len(x) == len(y) and (x != y).sum(), end='; ')
