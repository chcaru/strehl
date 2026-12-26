"""One sheet of the harms that no column of the author's shows: a real shot, then layer off, today's layer, ring and radius 8."""
from w import *; import cv2
im = lambda n: cv2.imread(str(G/n)); D, S, H, K = im('harm-dragonfly-today.png'), im('harm-scarab-cure.png'), im('harm-shots.png'), im('harm-shots-dragonfly.png')
row = lambda a, r, c: a[260*r:260*r+260, 260*c:260*c+260]
rows = [np.hstack([row(H, 0, 3), *(row(S, 0, c) for c in range(3))]), np.hstack([row(K, 0, 3), *(row(D, 1, c) for c in (3, 4, 5))]), np.hstack([row(K, 1, 3), *(row(D, 3, c) for c in range(3))])]
top = np.zeros((26, 1040, 3), np.uint8)
for i, t in enumerate(('one real shot', 'layer off', "today's layer", 'ring, radius 8')): cv2.putText(top, t, (260*i+6, 18), 0, .5, (255, 255, 255), 1, cv2.LINE_AA)
o = np.vstack([top, *rows]); out = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-window-finish/experiments/agent-toolbox-build/s1/reviews/window-finish/harms-not-listed.png'); cv2.imwrite(str(out), o); print(o.shape, out.stat().st_size)
