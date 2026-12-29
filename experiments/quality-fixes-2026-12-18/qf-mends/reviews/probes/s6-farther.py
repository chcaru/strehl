"""Line 5, own sums: for every mend the distance (root mean square over the three colours, steps of 255) from its shot through the finish, over the px of its part AS IT WAS BEFORE the round (discs and
all), for the newer, the first and the second candidate. Who is farther than the newer; who is farther than in the first, and whether that is left when the px within 3 px of the round's discs are out.
Inside a disc the lane's `shots-whole` holds the newer final and not the shot (printed first), so there the shot is taken from the first round's `shots-whole`, which had no disc at these places."""
from base import *
who, mends, new, ch = parts_two(True); N, B, C, S = (pic(q) for q in ('newer', 'first', 'candidate', 'shots-whole')); S1 = np.load(A / 'round-1/finished-shots-whole.npy', mmap_mode='r'); full = who.copy(); disc = np.zeros(who.shape, np.uint8); base = 0
for n in WINDOWS:
    q = np.load(A / f'out/mends-{n}-chosen.npz'); w = q['who'].copy(); w[q['laid'] <= 0] = -1; x0, y0 = CORNER[n]; s = full[y0 - Y:y0 - Y + w.shape[0], x0:x0 + w.shape[1]]; k = (w >= 0) & (s < 0); s[k] = w[k] + base; base += len(json.loads((A / f'out/mends-{n}-chosen.json').read_text())['rows'])
    for x, y, r in ch.HOLD[n]: cv2.circle(disc, (x, y - Y), r + 3, 1, -1)
rows = []
q = disc > 0; print('px in and by the discs: shots-whole of the round less the newer', round(float(np.abs(np.float32(S[q]) - N[q]).mean() / 257), 2), ', the first round\'s less the newer', round(float(np.abs(np.float32(S1[q]) - N[q]).mean() / 257), 2))
for i, m in enumerate(mends):
    j, k = np.nonzero(full == i); s = np.s_[j.min():j.max() + 1, k.min():k.max() + 1]; on = full[s] == i; v = [np.float32(q[s]) / 257 for q in (N, B, C, S)]; v[3] = np.where(disc[s][..., None] > 0, np.float32(S1[s]) / 257, v[3]); off = on & (disc[s] == 0); d = lambda q, m_: float(np.sqrt(((q - v[3])[m_] ** 2).mean())); moved = np.abs(v[1] - v[2]).max(2)[on]; rows.append((m['x'], m['y'], *[round(d(q, on), 2) for q in v[:3]], *[round(d(q, off), 2) for q in v[:3]], int((moved > .5).sum()), int((on & (disc[s] > 0)).sum())))
r = np.array(rows); print(len(r), 'mends; farther than the newer: first', int((r[:, 3] >= r[:, 2]).sum()), 'second', int((r[:, 4] >= r[:, 2]).sum()), '| nearest thing to it, second over newer:', sorted([(round(q[4] / q[2], 2), int(q[0]), int(q[1])) for q in rows], reverse=True)[:6]); print('median newer, first, second', np.median(r[:, 2:5], 0))
print('farther than in the first (x y | newer first second | the same without the discs | px moved, px in discs):')
for q in sorted(rows, key=lambda q: q[3] - q[4]):
    if q[4] > q[3] + .02: print(q)
worse = [q for q in rows if q[4] > q[3] + .005]; print('farther at all:', len(worse)); print('and off the discs farther than in the first by over .02:', [q[:2] for q in rows if q[7] > q[6] + .02], '| nearer than in the first by over .3:', [q[:5] for q in rows if q[4] < q[3] - .3])
a = np.zeros(0)
for x, y in ((1767, 3143), (1734, 3495)): s = np.s_[y - Y - 40:y - Y + 41, x - 40:x + 41]; print('hair root', (x, y), 'px that differ from the first candidate', int((np.asarray(B[s]) != np.asarray(C[s])).any(2).sum()))
