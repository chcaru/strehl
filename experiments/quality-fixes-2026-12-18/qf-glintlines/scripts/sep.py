"""What the guard saw at the faults and at the lines: at the site of the greatest mask x guard within 8 sites: thin(merge), best, layer's, light, merge; and how sharp the vouching shot is about there beside the layer's shot (energy of the band in 9x9, relative to light)."""
from sim import *
P = {'dragonfly': [('line', 1820, 5552), ('line', 3155, 4707), ('glint', 3274, 3108), ('glint', 1626, 1919), ('kept', 2778, 3551), ('kept', 1642, 1888), ('FAULT', 2398, 4743), ('FAULT', 2712, 2972)], 'scarab': [('glint', 4869, 4976), ('FAULT', 3587, 5579), ('?', 4407, 4013), ('?', 3905, 5821)], 'beetle': [('line', 5294, 3247), ('FAULT', 5021, 3558), ('FAULT', 4504, 4830), ('FAULT', 4347, 4102), ('kept', 4431, 4603), ('?', 4300, 3266), ('?', 4253, 3622)]}
for n, L in P.items():
    l = Layer(n); A = Arm(l, 'layer', 8); g = np.load(ME/f'stack/{n}-guard.npy'); hm = hat(l.m); hg = big(hat(l.g), 2); h, w = l.m.shape
    for t, x, y in L:
        i, j = map(int, l.w.site(x, y)); s = np.s_[max(j-8, 0):j+9, max(i-8, 0):i+9]; q = (np.abs(l.g-l.m)*A.mask*g)[s]; b, a = np.unravel_index(q.argmax(), q.shape); jj, ii = b+max(j-8, 0), a+max(i-8, 0)
        # the vouching site: greatest hat of the merge within the growth of 3
        c = np.s_[max(jj-3, 0):jj+4, max(ii-3, 0):ii+4]; b2, a2 = np.unravel_index((hm[c]*(g[c] > .5)).argmax(), hm[c].shape); y0, x0 = b2+max(jj-3, 0), a2+max(ii-3, 0)
        S = [hat(np.array(l.L[k][max(y0-8, 0):y0+9, max(x0-8, 0):x0+9]))[min(y0, 8), min(x0, 8)] for k in range(l.K)]; k = int(np.argmax(S)); r = np.s_[max(y0-6, 0):y0+7, max(x0-6, 0):x0+7]
        def sharp(k): v = np.array(l.L[k][r]); e = v-blur(v, 1.); return float(np.sqrt(np.maximum((e*e).mean()-KV*np.array(l.V[k][r]).mean(), 0))/v.mean())
        kl = int(np.argmax([float((np.minimum(l.Z[q][y0//8, x0//8]**4, 1e30))) for q in range(l.K)])); allk = [sharp(q) for q in range(l.K)]; best = int(np.argmax(allk))
        print(f'{n:9s} {t:5s} {x},{y} mask {A.mask[jj, ii]:.2f} guard {g[jj, ii]:.2f} merge {l.m[y0, x0]:.0f} hat {hm[y0, x0]:.0f} best {S[k]:.0f} shot {k} light {float(l.L[k][y0, x0]):.0f} | layer {l.g[y0, x0]:.0f} hat {hg[y0, x0]:.0f} shot {kl} | sharpness about it: own {allk[k]:.3f} layer {allk[kl]:.3f} best {allk[best]:.3f} (shot {best})', flush=True)
