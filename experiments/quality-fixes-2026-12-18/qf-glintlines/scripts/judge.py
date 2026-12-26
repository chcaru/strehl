"""judge.py: lines H and G on the finished windows. judge.py s <subject> <arm>: line S's places, counted and the twelve largest kept."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from gl import *
from scipy import ndimage as nd
FIN = ME/'fin'
def arr(n, a): return np.load(FIN/n/f'{a}.npy', mmap_mode='r')
def org(n): return json.loads((FIN/n/'origin.json').read_text())
def hp(q, i, j): c = np.asarray(q[j-30:j+31, i-30:i+31, 1], np.float64); return (c-nd.gaussian_filter(c, 1.5))[24:37, 24:37]
def H(n, P, a): X, Y = org(n); o = hp(arr(n, 'layer-off'), P[0]-X, P[1]-Y); return float((hp(arr(n, a), P[0]-X, P[1]-Y)*o).sum()/(o*o).sum())
def shot(n, x, y): return np.load(f'G:/strehl-work/tb3-window/fin/first/{n}/shot-{x}-{y}.npy')
def G(n, P, a):
    X, Y = org(n); x, y = P; s = shot(n, x, y); cy, cx = min(75, y-Y), min(75, x-X); q = s[cy-12:cy+13, cx-12:cx+13, 1]; p = arr(n, a)[y-Y-12:y-Y+13, x-X-12:x-X+13, 1]; r = lambda v: np.sqrt(np.clip(v, 0, None))
    return float(p.sum()/q.sum()), float(np.sqrt(np.mean((r(p)-r(q))**2)/np.mean(r(q)**2)))
def noise(n, a, l):
    """One shot's noise of green at the light of the finished picture, by the injected model (the kept variance of the shot nearest in light is linear in it)."""
    m = np.asarray(arr(n, a+'.merge')[..., 1], np.float64) if (FIN/n/f'{a}.merge.npy').exists() else None
    return m
if __name__ == '__main__' and len(sys.argv) == 1:
    for n in ('dragonfly', 'beetle'):
        for P in PLACES[n]: print('H', n, P, {a: round(H(n, P, a), 3) for a in ('today', 'today+guard', 'ring-8', 'ring-8+guard', 'pits-ring-8', 'pits-ring-8+guard')})
    print('G scarab: light over one shot (its distance)'); A = ('today', 'today+guard', 'ring-8', 'ring-8+guard', 'pits-ring-8', 'pits-ring-8+guard'); print(A)
    for P in PLACES['scarab']:
        v = {a: G('scarab', P, a) for a in A}; print(P, ' '.join('%.3f/%.2f' % v[a] for a in A), '| with / without:', ' '.join('%+.1f%%' % (100*(v[a+'+guard'][0]/v[a][0]-1)) for a in ('today', 'ring-8', 'pits-ring-8')))
