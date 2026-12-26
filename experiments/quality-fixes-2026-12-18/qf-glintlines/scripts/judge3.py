"""judge3.py: round 2's lines H, G, D and B on the finished windows, by the measures of judge.py, judge2.py and blob-measure.txt."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from judge2 import *
A = [a for a in ('today', 'today+guard', 'today+guard3', 'ring-8', 'ring-8+guard', 'ring-8+guard3', 'rule', 'rule+guard3')]
has = lambda n: [a for a in A if (FIN/n/f'{a}.npy').exists()]
for n, P in (('dragonfly', (1820, 5552)), ('dragonfly', (3155, 4707)), ('beetle', (5294, 3247))): print('H', n, P, *(f'{a} {H(n, P, a):.2f}' for a in has(n)))
X, Y = org('beetle'); on = lambda a: np.asarray(arr('beetle', a)[3714-Y-20:3714-Y+21, 4925-X-20:4925-X+21], np.float64)
def D(a):   # the share of the layer-off picture's fine structure along the doubled line, over the three colours
    f = lambda v: (lambda r: nd.gaussian_filter(r, (.5, .5, 0))-nd.gaussian_filter(r, (2, 2, 0)))(np.sqrt(np.clip(v, 0, None))); o = f(on('layer-off'))[12:29, 12:29]; return float((f(on(a))[12:29, 12:29]*o).sum()/(o*o).sum())
print('D beetle 4925,3714', *(f'{a} {D(a):.2f} (green, as H: {H("beetle", (4925, 3714), a):.2f})' for a in has('beetle')))
X, Y = org('dragonfly'); c = np.s_[4743-Y-7:4743-Y+7, 2398-X-7:2398-X+7, 1]; g = lambda a: np.asarray(arr('dragonfly', a)[c], np.float64); base = float(np.maximum(g('today+guard')-g('today'), 0).mean()); print('B dragonfly 2398,4743, light over today, of guard 1:', *(f'{a} {float(np.maximum(g(a)-g("today"), 0).mean())/base:.2f}' for a in has('dragonfly')))
for a in ('today', 'ring-8', 'rule'):
    if a+'+guard3' in has('scarab'): print('G scarab', a, 'with / without, light of the ten glints:', *(f'{100*(G("scarab", P, a+"+guard3")[0]/G("scarab", P, a)[0]-1):+.1f}%' for P in PLACES['scarab']), '| brightest px:', *(f'{100*(float(cut("scarab", a+"+guard3", P, 12)[..., 1].max())/float(cut("scarab", a, P, 12)[..., 1].max())-1):+.1f}%' for P in PLACES['scarab']))
for P, n in (((4869, 4976), 'scarab'), ((3274, 3108), 'dragonfly')): print('H2 glint', n, P, *(f'{a} {light(n, P, a)[0]:.2f}' for a in has(n)))
