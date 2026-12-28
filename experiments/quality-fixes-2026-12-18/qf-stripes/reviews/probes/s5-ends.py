"""How much points like these weigh: px, and at half size."""
from base import *
F = [T._Read(f) for f in (NEW, CAND)]
for x, y in ((2821, 4526), (4117, 5091), (2993, 2865), (3953, 5331), (2961, 2030), (3984, 5133), (2168, 4494), (3942, 5321)):
    a, b = (np.float32(f.cut(x - 12, y - 12, 24, 24)).max(2) / 257 for f in F); h = [cv2.resize(v, (12, 12), interpolation=cv2.INTER_AREA) for v in (a, b)]
    r = lambda v, k: float(v[v.shape[0] // 2 - k:v.shape[0] // 2 + k + 1, v.shape[1] // 2 - k:v.shape[1] // 2 + k + 1].max() - np.median(v))
    print((x, y), 'full', round(r(a, 1)), round(r(b, 1)), 'half', round(r(h[0], 1)), round(r(h[1], 1)))
