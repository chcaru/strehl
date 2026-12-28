"""Twenty mends by lot (seed 20261228), not the author's three nor the nine by lot of the deck by choice: newer | candidate | shot through the finish, 60 px at 5 times."""
from base import *
N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); who, mends = parts(); no = {(4168, 5008), (4340, 5312), (2060, 3140)}; L = [i for i in np.random.default_rng(20261228).permutation(len(mends)) if (mends[i]['x'], mends[i]['y']) not in no][:20]; t = []
for i in L:
    x, y = mends[i]['x'], mends[i]['y']; g = np.hstack([np.pad((np.asarray(v[y - Y - 27:y - Y + 27, x - 27:x + 27]) // 257).astype(np.uint8).repeat(5, 0).repeat(5, 1), ((16, 2), (1, 1), (0, 0))) for v in (N, C, S)]); cv2.putText(g, f'{x},{y} newer | candidate | shot', (3, 12), 0, .42, (255,) * 3, 1); t.append(g); print((x, y), end=' ')
for k in range(0, 20, 10): cv2.imwrite(str(O / f'r17-{k // 10}.png'), np.vstack([np.hstack(t[i:i + 2]) for i in range(k, k + 10, 2)])[..., ::-1])
