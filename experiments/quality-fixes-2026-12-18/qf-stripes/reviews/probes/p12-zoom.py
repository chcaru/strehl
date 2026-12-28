"""Four of the worst places at sizes between full and half: a viewer that smooths before it makes smaller, and one that does not."""
from base import *
from PIL import Image
a = pic(CH); rows = []
for x, y in ((2132, 5308), (3388, 2732), (4364, 5132), (3788, 2956)):
    v = np.uint8(np.asarray(a[y - 90:y + 90, x - 90:x + 90]) / 257 + .5); row = [cv2.resize(v, (360, 360), interpolation=cv2.INTER_NEAREST)]
    for k in (.8, .67, .5): 
        n = round(180 * k)
        for q in (np.asarray(Image.fromarray(v).resize((n, n), Image.LANCZOS)), cv2.resize(v, (n, n), interpolation=cv2.INTER_LINEAR)): row.append(cv2.resize(q, (240, 240), interpolation=cv2.INTER_NEAREST))
    rows.append(np.hstack([cv2.copyMakeBorder(r, 0, 360 - len(r), 0, 4, cv2.BORDER_CONSTANT) for r in row]))
cv2.imwrite(str(R / 'out/zoom.png'), np.vstack(rows)[..., ::-1]); print(np.vstack(rows).shape)
def left(v, w): return float(np.sqrt(((v - w) ** 2).mean()))
c = json.load(open(R / 'out/counts.json'))['chosen']['places'][:60]
for k in (1., .8, .67, .5):
    out = {'smooths': [], 'does not': []}
    for p in c:
        x, y = p['x'], p['y']; v = np.asarray(a[y - 40:y + 40, x - 40:x + 40], np.float32) / 65535
        if v.shape != (80, 80, 3): continue
        w = T.without(v ** 1.1) ; w = np.clip(w, 0, 1) ** (1 / 1.1); d = (v - w).max(2); n = round(80 * k)
        for l, f in (('smooths', Image.LANCZOS), ('does not', None)): q = np.asarray(Image.fromarray(d).resize((n, n), f)) if f is not None and k < 1 else cv2.resize(d, (n, n), interpolation=cv2.INTER_LINEAR); s = np.s_[n // 2 - n // 8:n // 2 + n // 8, n // 2 - n // 8:n // 2 + n // 8]; out[l].append(np.sqrt((q[s] ** 2).mean()) * 255)
    print(k, {l: round(float(np.median(o)), 2) for l, o in out.items()}, 'of 255, the grid that is left, middle of 60 places')
