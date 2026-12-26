"""What is seen at his Web size.   python -B web.py"""
from pics import *
v = {a: np.round(np.asarray(seen(a, 'web')) / 257).astype('i2') for a in ARMS}; f = 6336 / v['C'].shape[1]; print('web', v['C'].shape, 'one web px is %.2f px' % f)
for a, b in (('K3', 'C'), ('K3', 'K2'), ('K2', 'C')):
    d = np.abs(v[a] - v[b]).max(2); print('%s against %s: px over 2, 8, 20, 40 of 255:' % (a, b), [int((d > t).sum()) for t in (2, 8, 20, 40)], 'of', d.size)
    lab, n = nd.label(nd.binary_dilation(d > 20, iterations=2)); print('   places over 20:', n)
R = [(3395, 2164), (2038, 2813), (3563, 1997), (3869, 5334), (3052, 1772), (4030, 2182), (3787, 2437), (2658, 3344), (3512, 3254), (3337, 4389)]
rows = []
for x, y in R:
    X, Y = round(x / f), round(y / f); row = np.hstack([np.pad(v[a][Y - 30:Y + 30, X - 45:X + 45].astype('u1').repeat(4, 0).repeat(4, 1), ((0, 4), (0, 4), (0, 0))) for a in ARMS]); cv2.putText(row, '%d,%d' % (x, y), (6, 16), 0, .5, (255, 255, 0), 1, 16); rows.append(row)
cv2.imwrite(str(O / 'web-1.png'), np.vstack(rows[:5])[..., ::-1]); cv2.imwrite(str(O / 'web-2.png'), np.vstack(rows[5:])[..., ::-1])
