"""Claim 8 by another reference: how much of the SINGLE sharp shot's own fine structure each arm holds (green, roots, less a blur of 1.5 px),
by projection and by rank correlation, within 6 px and along the ridge in steps of 8 px."""
from w import *; from scipy import ndimage as nd; from scipy.stats import spearmanr
Z = np.load(G/'cols/stackcrops-dragonfly.npz'); ks = list(Z['ks']); X, Y = corner(WIN['dragonfly']); hp = lambda v: (lambda r: nd.gaussian_filter(r, .5)-nd.gaussian_filter(r, 1.8))(np.sqrt(np.clip(v[..., 1], 0, None)+2e-4))
A = {a: np.load(G/'cols/dragonfly'/f'{a}.npy') for a in ('today', 'layer-off', 'ring-8')}
for (x, y), k in (((1820, 5552), 54), ((3155, 4707), 108)):
    s = hp(Z[f'{x}-{y}'][ks.index(k)]); near = hp(Z[f'{x}-{y}'][ks.index(k+2)]); B = {a: hp(v[y-Y-40:y-Y+41, x-X-40:x-X+41]) for a, v in A.items()} | {'the shot 2 planes on': near}
    for t, m in (('within 6 px', np.s_[34:47, 34:47]), ('within 12 px', np.s_[28:53, 28:53])): print((x, y), t, {a: (round(float((v[m]*s[m]).sum()/(s[m]**2).sum()), 2), round(float(spearmanr(v[m].ravel(), s[m].ravel())[0]), 2)) for a, v in B.items()})
    if x == 3155:
        g = np.sqrt(np.clip(Z[f'{x}-{y}'][ks.index(k)][..., 1], 0, None)); print('along the ridge (rows from the place, share held by projection on the shot, 17 px wide on the ridge)')
        for dy in range(-36, 37, 6):
            c = int(np.argmax(nd.gaussian_filter1d((s**2)[40+dy-3:40+dy+4].sum(0), 3))); m = np.s_[40+dy-3:40+dy+4, max(c-8, 0):c+9]; print('   ', dy, 'column', c-40, {a: round(float((v[m]*s[m]).sum()/(s[m]**2).sum()), 2) for a, v in B.items()})
