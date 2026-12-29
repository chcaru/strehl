"""Is the closest call judged by the rule that condemned the specks of the first look? Heights over the ring (green, and all colours) in the newer, the first candidate, the second, and the shot through the
finish as the FIRST round had it, with no disc at the new places. The last figure: the grain of that height in the newer, a robust spread of the kernel over the 60 px round it."""
from base import *
yy, xx = np.mgrid[-6:7, -6:7]; rr = np.hypot(yy, xx); K = ((rr < 1.3) / (rr < 1.3).sum() - ((rr > 2.8) & (rr < 5.6)) / ((rr > 2.8) & (rr < 5.6)).sum()).astype(np.float32); P = [np.load(A / 'round-1/finished-shots-whole.npy', mmap_mode='r')]; P = [pic('newer'), pic('first'), pic('candidate')] + P
for x, y in ((3184, 1486), (3166, 1486), (3642, 2225), (3518, 2762), (3424, 2183), (3183, 2134), (4242, 5374), (3100, 1875), (3759, 2569), (0, 0), (4261, 4881), (2396, 2892), (4123, 4511), (3931, 2677), (4294, 4882)):
    if not x: print('--- not held'); continue
    f = [cv2.filter2D(np.float32(p[y - Y - 30:y - Y + 31, x - 30:x + 31]) / 257, cv2.CV_32F, K) for p in P]; q = [v[29:32, 29:32].max((0, 1)) for v in f]; print((x, y), *[v.round().astype(int).tolist() for v in q], '| second of newer', (q[2] / q[0]).round(2).tolist(), '| second of shot', (q[2] / q[3]).round(2).tolist(), '| grain', (1.4826 * np.median(np.abs(f[0] - np.median(f[0], (0, 1))), (0, 1))).round(1).tolist())
