"""Where the cure costs, and where the loss lies on each animal: lists for the eye and a map.   python -B places_cost.py <subject>"""
from lib import *
n = sys.argv[1]; z, c = np.load(OUT / n / 'extent.npz'), np.load(OUT / n / 'cost.npz'); x0, y0, WW, HH = frame(n); S = z['strong'] & z['inside']; R = z['real'] & z['inside']
rise = np.where(S, c['pits_o'] - c['today_o'], 0); o = np.argsort(-rise.ravel())[:25]; print(n, 'new light, most first:', ' '.join('%d,%d:%.2f' % (z['x'].flat[k], z['y'].flat[k], rise.flat[k]) for k in o if rise.flat[k] > .05))
o = np.argsort(-np.where(S, c['pits_o'], 0).ravel())[:15]; print('  most too light left:', ' '.join('%d,%d:%.2f(%.2f)' % (z['x'].flat[k], z['y'].flat[k], c['pits_o'].flat[k], c['today_o'].flat[k]) for k in o))
rise = np.where(S, c['pits_d'] - c['today_d'], 0); o = np.argsort(-rise.ravel())[:6]; print('  new dark:', ' '.join('%d,%d:%.2f' % (z['x'].flat[k], z['y'].flat[k], rise.flat[k]) for k in o if rise.flat[k] > .05))
g = np.where(R & (z['today'] < .5), z['pits'] - z['today'], -9); o = np.argsort(-g.ravel())[:20]; print('  most given back:', ' '.join('%d,%d:%.2f' % (z['x'].flat[k], z['y'].flat[k], g.flat[k]) for k in o))
w = np.where(R, z['pits'] - z['today'], 9); o = np.argsort(w.ravel())[:12]; print('  most taken from today:', ' '.join('%d,%d:%.2f(%.2f)' % (z['x'].flat[k], z['y'].flat[k], w.flat[k], z['today'].flat[k]) for k in o))
lost = R & (z['today'] < .5); still = R & (z['pits'] < .5); print('  lost now, by plane tens:', dict(zip(*[v.tolist() for v in np.unique(z['q'][lost] // 10 * 10, return_counts=True)])), 'still lost:', ' '.join('%d,%d' % (z['x'][i, j], z['y'][i, j]) for i, j in np.argwhere(still)[:12]))
im = cv2.resize(cv2.cvtColor(np.pad(np.asarray(seen(n, 'today', 'n')), ((OFF, OFF), (OFF, OFF), (0, 0))), cv2.COLOR_RGB2BGR), (WW // 4, HH // 4), interpolation=cv2.INTER_AREA)
for m, col, r in ((lost, (0, 0, 255), 5), (still, (0, 255, 255), 2)):
    for i, j in np.argwhere(m): cv2.circle(im, (int(z['x'][i, j] - x0) // 4, int(z['y'][i, j] - y0) // 4), r, col, -1 if r == 2 else 1)
cv2.rectangle(im, (125, 125), (WW // 4 - 125, HH // 4 - 125), (120, 120, 120), 1); cv2.imwrite(str(OUT / n / 'where.png'), im)
