from rv import *
from pathlib import Path
c = bench.judge(R / 'decks' / 'scarab-2-cure-on').files
print(len(c))
for k in range(0, len(c), 6):
    ims = [cv2.imread(str(q)) for q in c[k:k + 6]]; H, W = max(i.shape[0] for i in ims) + 8, max(i.shape[1] for i in ims) + 8
    ims = [np.pad(i, ((0, H - i.shape[0]), (0, W - i.shape[1]), (0, 0))) for i in ims] + [np.zeros((H, W, 3), np.uint8)] * (6 - len(ims))
    cv2.imwrite(str(R / 'tiles' / f's2-{k // 6:02}.png'), np.vstack([np.hstack(ims[:2]), np.hstack(ims[2:4]), np.hstack(ims[4:6])]))
