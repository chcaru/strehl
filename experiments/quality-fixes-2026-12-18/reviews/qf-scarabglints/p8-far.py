"""The mask outside the three windows, by eye: cure, new master, what the mix would be, the edge. Engine light, white = the cure's brightest 1.5 %. No shot is kept there. No mix is written."""
from rv import *
NEW = next((HIS.parent / 'whole/green-scarab').glob('hand-*')) / 'master.tiff'; mask = np.load(R / 'out/mask-whole.npy', mmap_mode='r'); W = mask.shape[1]; pk = [v for v in json.loads((R / 'out/pieces-whole.json').read_text()) if not v[3]]
curve8 = lambda v, white: (np.clip(curve(np.clip(v / white, 0, 1)), 0, 1) * 255).round().astype(np.uint8)[..., ::-1]
def sheet(tag, some, p, z):
    rows = []
    for X, Y, px, *_ in some:
        X, Y = min(max(X, p), 6336 - p), min(max(Y, p), 9504 - p); c, n = cut(MASTER['cure'], Y - p, X - p, 2 * p, 2 * p), cut(NEW, Y - p, X - p, 2 * p, 2 * p); m = np.rot90(np.asarray(mask[X - p:X + p, W - Y - p:W - Y + p]), 1).astype(np.float32) / 255; white = min(max(float(np.quantile(c.max(2), .985)), .01), 1.5)
        t = [cv2.resize(curve8(v, white), None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST) for v in (c, n, M.mix(n, c, m))]; e = t[2].copy(); cv2.drawContours(e, cv2.findContours(cv2.resize((m > .5).astype(np.uint8), None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 60, 255), 1); t.append(e)
        row = np.hstack([np.pad(v, ((0, 4), (0, 4), (0, 0))) for v in t]); bar = np.zeros((16, row.shape[1], 3), np.uint8)
        for i, l in enumerate((f'{X},{Y} {px} px, cure', 'new master', 'mix', 'mask edge')): cv2.putText(bar, l, (4 + i * (2 * p * z + 4), 12), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
        rows += [bar, row]
    cv2.imwrite(str(R / f'look/far-{tag}.png'), np.vstack(rows))
sheet('a', pk[:4], 110, 2); sheet('b', pk[4:8], 110, 2); r = np.random.default_rng(2714); sheet('lot', [pk[k] for k in r.permutation(np.arange(20, len(pk)))[:5]], 60, 4)
