"""The mix against the cure, blind; picked: where the mask's own edge cuts through the greatest difference (the worst seams that the mask can make)."""
from rv import *
import shutil
name = sys.argv[1]; w = inner(name); back = np.load(R / 'out' / 'back-scarab.npy'); bend = J._steady(w)
cure, on = (np.maximum(np.load(R / 'out' / f'{name}-master-{a}.npy') @ back, 0) for a in ('cure', 'on')); mix, mask = np.load(R / 'out' / f'{name}-mix.npy'), np.load(R / 'out' / f'{name}-mask.npy')
gap = blur(np.abs(bend(on[..., 1]) - bend(cure[..., 1])), 1.) * ((mask > .3) & (mask < .7)); x0, y0 = w.where(0, 0); picked = []
gap[:330] = gap[-330:] = 0; gap[:, :330] = gap[:, -330:] = 0
while len(picked) < 8:
    y, x = np.unravel_index(gap.argmax(), gap.shape); picked.append(('an edge of the mask', (int(x + x0), int(y + y0)))); gap[max(y - 130, 0):y + 130, max(x - 130, 0):x + 130] = 0
print(picked)
out = R / 'decks' / f'{name}-cure-mix'
D = bench.judge(out, {'cure': cure, 'mix': mix}, shots=w, picked=picked, many={'by lot': 10, 'largest': 6, 'flat dark': 0, 'the ground': 0}, checks=2)
shutil.copytree(out, R / 'decks' / f'{name}-cure-mix-UNREAD-for-a-fresh-reader'); print(D.cards)
c = D.files
for k in range(0, len(c), 6):
    ims = [cv2.imread(q) for q in c[k:k + 6]]; H, W = max(i.shape[0] for i in ims) + 8, max(i.shape[1] for i in ims) + 8
    ims = [np.pad(i, ((0, H - i.shape[0]), (0, W - i.shape[1]), (0, 0))) for i in ims] + [np.zeros((H, W, 3), np.uint8)] * (6 - len(ims))
    cv2.imwrite(str(R / 'tiles' / f'mix-{k // 6:02}.png'), np.vstack([np.hstack(ims[:2]), np.hstack(ims[2:4]), np.hstack(ims[4:6])]))
