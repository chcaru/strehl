"""Against the picture the owner chose: the ground, the tone on the whole, and drafts of the three sheets with his own picture as the first panel (1,390 px wide, 3:1), and one at 1:1."""
from rv import *
V = {k: np.load(R / f'out/{k}.npy', mmap_mode='r') for k in ('chosen', 'old', 'new')}; k = {n: v.max(2) for n, v in V.items()}; bl = k['chosen'] == 0
for n in ('old', 'new'):
    q = bl & (k[n] > 0); c_, l, st, c = cv2.connectedComponentsWithStats(q.astype(np.uint8), None, None, None, 8, cv2.CV_32S); print(f'black in the chosen, lit in {n}:', [(int(st[i, 4]), int(c[i][0]) - 44, int(c[i][1]) + 181, round(float(k[n][l == i].max() / 257))) for i in np.argsort(-st[1:, 4])[:9] + 1])
an = (k['chosen'] > 0) & (k['new'] > 0); m = {n: np.array([V[n][..., i][an].mean() / 257 for i in range(3)]) for n in V}; print('mean of the animal, red green blue:', {n: v.round(2).tolist() for n, v in m.items()})
D = np.abs(V['chosen'][..., 1].astype(np.int32) - V['old'][..., 1])[an]; E = np.abs(V['old'][..., 1].astype(np.int32) - V['new'][..., 1])[an]; print(f'green moves by over 8 of 255: chosen to newest {(D > 8 * 257).mean():.1%} of the animal, newest to trial {(E > 8 * 257).mean():.1%}')
def sheet(name, x, y, z, w, say):
    h = 115 if z == 3 else 230; hw = w // z // 2; X, Y = x + 44, y - 181; t = [cv2.resize((np.asarray(V[n][Y - h:Y + h, X - hw:X + hw]) / 257).round().astype(np.uint8)[..., ::-1], None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST) for n in ('chosen', 'old', 'new')]
    r = np.hstack([np.pad(v, ((36, 36), (0, 8 if i < 2 else 0), (0, 0))) for i, v in enumerate(t)]); s = t[0].shape[1] + 8
    for a, i in (('Your picture', 0), ('Newest, not chosen yet', 1), ('Trial', 2)): cv2.putText(r, a, (6 + i * s, 25), 0, .7, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(r, say, (6, r.shape[0] - 11), 0, .6, (255, 255, 255), 1, cv2.LINE_AA); cv2.imwrite(str(R / f'look/owner-{name}.jpg'), r, [1, 93]); print(name, r.shape)
sheet('1-best', 3190, 3860, 3, 456, 'Where it helps most. 3 times as large.'); sheet('2-one-to-one', 3190, 3860, 1, 456, 'The same place at full size, not enlarged.'); sheet('3-worst', 1890, 7870, 3, 456, 'Worst: a smooth dark patch in the blue band, middle. 3 times as large.')
