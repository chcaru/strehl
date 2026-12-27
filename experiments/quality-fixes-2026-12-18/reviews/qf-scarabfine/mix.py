"""Both by a mask: the rule's finished light where a glint stands and the two part much, the cure's elsewhere. python -B mix.py <window>
The mask knows only the two renders. Said: how much it covers, the seams (the bench's `seam`, its reference the rule everywhere), what the mix draws, and,
as a control, the same mask moved by 200 px, which must gain nothing. The mix is kept for a deck."""
from rv import *
from numpy import lib
name = sys.argv[1]; w, g = inner(name), Grid(name); d = np.load(R / 'out' / f'pairs-{name}.npz'); bend = J._steady(w); back = np.load(R / 'out' / 'back-scarab.npy')
A = {a: np.maximum(np.load(R / 'out' / f'{name}-master-{a}.npy') @ back, 0) for a in ('today', 'cure', 'on')}; on, cure = A['on'], A['cure']
s_on, s_cure = bend(on[..., 1]), bend(cure[..., 1])
h, wd = s_on.shape; b = 32; m = np.median(on[:h // b * b, :wd // b * b, 1].reshape(h // b, b, wd // b, b).swapaxes(1, 2).reshape(h // b, wd // b, -1), -1).astype(np.float32)
body = cv2.resize(cv2.dilate(m, np.ones((3, 3), np.uint8)), (wd, h), interpolation=cv2.INTER_LINEAR)
glint = np.maximum(on[..., 1], cure[..., 1]) > 4 * np.maximum(body, 2)
part = blur(np.abs(s_on - s_cure), 1.5)
seed = ((part > 8) & (cv2.dilate(glint.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 0)).astype(np.uint8)
seed = cv2.morphologyEx(seed, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)); hard = cv2.dilate(seed, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (17, 17))).astype(np.float32)
mask = np.clip(blur(hard, 1.2), 0, 1)
mix = lambda q: cure * (1 - q[..., None]) + on * q[..., None]
moved = np.roll(mask, (200, 200), (0, 1)); out = {'today': A['today'], 'cure': cure, 'on': on, 'mix': mix(mask), 'mask moved 200 px': mix(moved)}
print(f'## {name}: the mask covers {mask.mean():.2%} of the place, in {cv2.connectedComponents(hard.astype(np.uint8))[0] - 1} pieces')
np.save(R / 'out' / f'{name}-mix.npy', out['mix']); np.save(R / 'out' / f'{name}-mask.npy', mask)
real = (d['best'] > .5) & (d['alike'] > .9) & (d['rim'] < .25); i = np.arange(g.n); filled = np.maximum(d['clip'][d['pair'], i], d['clip'][d['pair'] + 1, i]) > 0
SA, SB = spectra(d['p_a']), spectra(d['p_b']); s = np.s_[:, 12:52, 12:52]; mean = ((d['p_a'] + d['p_b']) / 2)[s]
for a, q in out.items():
    sq = g.cut(np.nan_to_num(over(name, bend(q[..., 1]), w))); P = spectra(sq); e = np.sqrt(((sq[s] - mean) ** 2).mean((1, 2)))
    print(f'{a:<18}', ' | '.join(f'{l}: together ' + ' '.join(f'{x:5.2f}' for x in strength(P, SA, SB, u)[1][2:7]) + f', off the shots, middle {np.median(e[u]):.2f}, mean {e[u].mean():.2f}' for l, u in (('clipped', real & filled), ('no clip', real & ~filled))), flush=True)
for a, ref in (('mix', on), ('mix', cure)):
    z = bench.seam(mix(mask), mask, ref); print('seam, held against', 'the rule' if ref is on else 'the cure', ':', z)
