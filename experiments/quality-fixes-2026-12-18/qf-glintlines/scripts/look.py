"""The added places as they are finished: layer off, today, today+guard, ring-8, ring-8+guard; 4x, dark and bright. look.py <out> <subject:x,y> ..."""
from judge import *
rows = []
for s in sys.argv[2:]:
    n, p = s.split(':'); x, y = map(int, p.split(',')); X, Y = org(n); R = []
    o = np.asarray(arr(n, 'layer-off')[y-Y-32:y-Y+32, x-X-32:x-X+32]); ref = np.percentile(o[..., 1], 60)
    for k in (.35, 3.):
        for a in ('layer-off', 'today', 'today+guard', 'ring-8', 'ring-8+guard'):
            v = np.maximum(np.asarray(arr(n, a)[y-Y-32:y-Y+32, x-X-32:x-X+32]), 0)*k/(4*ref); v = np.uint8(255*np.clip(v/(1+.6*v), 0, 1)**(1/2.2)).repeat(3, 0).repeat(3, 1); v = np.pad(v, ((14, 2), (0, 3), (0, 0))).copy(); cv2.putText(v, f'{p} {a}', (2, 11), 0, .36, (255,)*3, 1); R.append(v)
    rows.append(np.hstack(R))
cv2.imwrite(sys.argv[1], np.vstack(rows)[..., ::-1])
