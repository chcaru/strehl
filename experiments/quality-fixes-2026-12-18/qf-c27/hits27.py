"""What STREHL_SITE_HITS=reject changed: ring-floor against ring-floor-hits.   python -B hits27.py green-scarab|black-jewel-beetle

A changed spot is a group of touching pixels that differ by more than LEAST of linear light in any colour. Each is held against the places
where the log's repaired sites land in the picture (the alignment map), and against its own surroundings: lit animal or dark ground.
"""
import json, re, struct, sys, numpy as np, tifffile, cv2      # noqa: E401
exec(open('crops27.py').read().split("if sys.argv[1] == 'beetle':")[0])
animal, LEAST = sys.argv[1], 1e-3
D = NEW / animal
A, B = (tifffile.memmap(D / a / 'master.tiff', mode='r') for a in ('ring-floor', 'ring-floor-hits'))
H, W = A.shape[:2]
n = {0: 0, 1e-5: 0, 1e-4: 0, 1e-3: 0, 1e-2: 0}; mask = np.zeros((H, W), np.uint8); big = np.zeros((H, W), np.float32)      # noqa: E702
for y in range(0, H, 256):
    d = np.abs(np.asarray(B[y:y + 256]) - np.asarray(A[y:y + 256])).max(2); big[y:y + 256] = d; mask[y:y + 256] = d > LEAST      # noqa: E702
    for k in n: n[k] += int((d > k).sum())      # noqa: E701
print(animal, '; '.join('%s: %d px' % ('any change' if k == 0 else 'more than %g' % k, v) for k, v in n.items()), 'of', H * W)
f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]      # noqa: E731
r = json.load(open(D / 'ring-floor-hits/run.json'))
P = np.array([[f(x) for x in re.findall(r'\b([0-9a-f]{16})\b', l)[:4]] for l in open(r['map']) if re.match(r'\d+ placed', l)])
a, b, c = P[:, 0] + 1j * P[:, 1], P[:, 2] + 1j * P[:, 3], W / 2 - .5 + 1j * (H / 2 - .5)
whole = open(D / 'ring-floor-hits/render.log', encoding='utf-8', errors='replace').read()
cov = float(re.findall(r'field of view scaled to ([0-9.]+)', whole)[-1]); log = whole.split('coarse evidence : relative')[-1]      # after the preview pass      # noqa: E702
sites = [(int(m.group(1)), int(x), int(y), int(e)) for m in re.finditer(r'^site hits +: plane (\d+): \d+ repaired(.*)$', log, re.M) for x, y, e in re.findall(r'\((\d+), (\d+)\) \d+ -> \d+ \(\+(\d+) DN', m.group(2))]
Z = np.array([2 * (((x + 1j * y - c) / 2 - b[p]) / a[p]) / cov + c for p, x, y, _ in sites])
k, lab, st, cen = cv2.connectedComponentsWithStats(cv2.dilate(mask, np.ones((5, 5), np.uint8)))
spots, m = [], 48
for i in range(1, k):
    x0, y0, w, h, _ = st[i]
    s = big[y0:y0 + h, x0:x0 + w] * (lab[y0:y0 + h, x0:x0 + w] == i); q = np.unravel_index(s.argmax(), s.shape); y, x = y0 + q[0], x0 + q[1]      # noqa: E702
    p, o = np.asarray(A[y, x]), np.asarray(B[y, x]); ch = int(np.abs(o - p).argmax())      # noqa: E702
    ring = np.asarray(B[max(0, y - 10):y + 11, max(0, x - 10):x + 11]).reshape(-1, 3)
    spots.append(dict(x=int(x), y=int(y), change=float(s.max()), colour='RGB'[ch], before=[round(float(v), 4) for v in p], after=[round(float(v), 4) for v in o], round_green=round(float(np.median(ring[:, 1])), 4),
                      px=int((s > LEAST).sum()), to_site=round(float(np.abs(Z - (x + 1j * y)).min()), 1), site=sites[int(np.abs(Z - (x + 1j * y)).argmin())]))
spots.sort(key=lambda s: -s['change'])
lit = [s for s in spots if s['round_green'] > .004]
far = [s for s in spots if s['to_site'] > 12]
up = [s for s in spots if sum(s['after']) > sum(s['before']) + 1e-3]; print('BRIGHTER', up)      # noqa: E702
print('coverage', cov, '| farthest spot from its site %.1f px' % max(s['to_site'] for s in spots), '| sites named in the log', len(sites), '| changed spots', len(spots), '| on lit animal', len(lit), '| farther than 12 px from any repaired site', len(far), '| brighter after', sum(sum(s['after']) > sum(s['before']) + 1e-3 for s in spots))
for t, l in (('LARGEST', spots[:12]), ('ON LIT ANIMAL', lit[:12]), ('FAR FROM A SITE', far[:8])):
    print(t)
    for s in l: print('  ', s)      # noqa: E701
json.dump(dict(animal=animal, pixels_changed=n, sites=len(sites), spots=spots), open('hits-%s.json' % animal, 'w'), indent=0)
arms = [('ring + floor', D / 'ring-floor/master.tiff'), ('+ strike rejection', D / 'ring-floor-hits/master.tiff')]
row = lambda s, g: ('%d, %d' % (s['y'], 9503 - s['x']), s['y'], 9503 - s['x'], 100, 4, g)      # upright places      # noqa: E731
sheet([row(s, 24 if s['round_green'] < .004 else 4) for s in spots[:5]], arms, 'crops/%s-hits-largest.jpg' % animal)
if lit: sheet([row(s, 4) for s in lit[:5]], arms, 'crops/%s-hits-on-animal.jpg' % animal)      # noqa: E701
