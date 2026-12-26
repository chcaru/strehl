"""judge2.py: H on the reviewer's measure (share of the sharp shot's fine structure), and line H2. The measures were written before any finished arm was seen.
light: green above the ground (30th percentile within 24 px, of the layer-off picture) within 7 px, over the layer-off picture's. fold: line H's measure, within 6 px and within 25 px.
haze: pixels within 30 px, outside the glint's core (layer-off green over half its peak within 12 px, grown 4 px), that differ from the layer-off picture by more than four noises."""
from judge import *
from places import model, scale
AR = ('today', 'today+guard', 'ring-8', 'ring-8+guard', 'pits-ring-8', 'pits-ring-8+guard')
rt = lambda v: (lambda r: nd.gaussian_filter(r, .5)-nd.gaussian_filter(r, 1.8))(np.sqrt(np.clip(v[..., 1].astype(np.float64), 0, None)+2e-4))
def cut(n, a, P, r): X, Y = org(n); x, y = P[0]-X, P[1]-Y; return np.asarray(arr(n, a)[y-r:y+r+1, x-r:x+r+1])
def H_shot(n, P, a):
    s = np.load(FIN/n/f'shot-{P[0]}-{P[1]}.npy'); s = s[60-40:60+41, 60-40:60+41]; m = np.s_[34:47, 34:47]; o = rt(s)[m]; return float((rt(cut(n, a, P, 40))[m]*o).sum()/(o*o).sum())
def light(n, P, a, off='layer-off'):
    o, q = cut(n, off, P, 24)[..., 1], cut(n, a, P, 24)[..., 1]; b = np.percentile(o, 30); m = np.s_[17:32, 17:32]; return float(np.clip(q[m]-b, 0, None).sum()/np.clip(o[m]-b, 0, None).sum()), float(q[m].max()/o[m].max())
def fold(n, P, a, r):
    f = lambda k: (lambda c: c-nd.gaussian_filter(c, 1.5))(cut(n, k, P, r+20)[..., 1].astype(np.float64))[20:-20, 20:-20]; o = f('layer-off'); return float((f(a)*o).sum()/(o*o).sum())
def haze(n, P, a):
    o, q = (cut(n, k, P, 30)[..., 1].astype(np.float64) for k in ('layer-off', a)); core = nd.binary_dilation(o > .5*o[18:43, 18:43].max(), iterations=4); v0, v1 = model(n); s = scale(n, 'layer-off'); sd = np.sqrt(np.maximum(v0+v1*np.maximum(o, 0)*s, .1)*2)
    d = np.where(core, 0, np.abs(q-o)*s/sd); return int((d > 4).sum()), round(float(d.max()), 1), round(float(((q-o)*~core).max()/np.median(o)), 2)
if __name__ == '__main__':
    d = 'dragonfly'; see = lambda t, f, A=AR: print(t, ' '.join(f'{a}: {f(a)}' for a in A), flush=True); r3 = lambda v: tuple(round(x, 3) for x in v) if isinstance(v, tuple) else round(v, 3)
    for P in PLACES[d]: see(f'H by the sharp shot {P}', lambda a: r3(H_shot(d, P, a)), ('layer-off',)+AR)
    see('H2 light (share, peak) scarab 4869,4976', lambda a: r3(light('scarab', (4869, 4976), a)))
    see('H2 light (share, peak) dragonfly 3274,3108', lambda a: r3(light(d, (3274, 3108), a)))
    for r in (6, 25): see(f'H2 fold dragonfly 2794,3190 within {r} px', lambda a: r3(fold(d, (2794, 3190), a, r)))
    see('H2 haze dragonfly 2836,2718 (pixels over four noises, most noises, most over the ground)', lambda a: haze(d, (2836, 2718), a))
