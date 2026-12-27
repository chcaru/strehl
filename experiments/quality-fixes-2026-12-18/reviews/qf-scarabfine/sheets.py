"""The bench's own sheet: the sharp shot, today, the cure, the rule, at the places where `on` leaves or lays light or dark (veils.py), by the numbers, worst first."""
from rv import *
back = np.load(R / 'out' / 'back-scarab.npy')
P = {'scarab-3': [(4267, 2700), (3471, 2563), (3972, 2460), (3371, 2663), (4151, 2616), (3416, 2207), (3188, 2318), (3168, 1471)], 'scarab-2': [(2162, 3120), (2316, 3395), (2056, 2482), (2463, 2216), (2410, 3369), (1957, 3761), (2358, 2541)]}
P['scarab-1'] = [(4354, 5120), (4522, 4861), (4328, 5297), (4520, 4609), (4525, 4816), (4364, 4942), (4196, 5188), (4355, 4634)]
for name, places in P.items():
    if len(sys.argv) > 1 and name != sys.argv[1]: continue
    w = inner(name); d = np.load(R / 'out' / f'pairs-{name}.npz'); near = [int(np.argmin(np.hypot(d['X'] - x, d['Y'] - y))) for x, y in places]
    cols = {'the sharp shot': [np.array(w.planes[int(d['pair'][k])]) for k in near]} | {a: np.maximum(np.load(R / 'out' / f'{name}-master-{a}.npy') @ back, 0) for a in ('today', 'cure', 'on')}
    f = R / 'tiles' / f'faults-{name}.png'
    if f.exists(): f.unlink()
    bench.sheet(str(f), cols, [(f'{x}, {y}', (x, y), '2 stops brighter') for x, y in places], w=w, size=100, wide=1224)
    im = cv2.imread(str(f)); print(im.shape)
