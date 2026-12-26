from sim import *
S = {}
for n in ('dragonfly', 'beetle', 'scarab'): l = Layer(n); l.hm, l.hg = hat(l.m), hat(l.g); S[n] = (l, np.load(ME/f'stack/{n}-hat.npz'), Arm(l, 'lowpass', 4), Arm(l, 'layer', 8))
d21 = np.ones((5, 5), np.uint8); d21[::4, ::4] = 0; c13 = np.array([[abs(i)+abs(j) <= 2 for i in range(-2, 3)] for j in range(-2, 3)], np.uint8)
near = {'5x5': lambda q: big(q, 2), 'd21': lambda q: cv2.dilate(q, d21), 'c13': lambda q: cv2.dilate(q, c13), '3x3': lambda q: big(q, 1)}
def g_(l, z, key, nf, ab, gr=2):
    t = l.hm if key == 'none' else np.minimum(l.hm, z[key]); h = near[nf](l.hg)
    s = np.where(t > 1e-3, np.clip(((t-h)/np.maximum(t, 1e-3)-ab[0])/(ab[1]-ab[0]), 0, 1), 0).astype(F); return box(big(s, gr), 1)
if __name__ == '__main__':
    for key in ('none', 'm2_0', 'm2_3', 'm2_5', 'm2_6'):
        for nf, ab, gr in (('5x5', (0, .2), 2), ('5x5', (0, .2), 3), ('5x5', (.1, .3), 2), ('5x5', (.1, .3), 3), ('d21', (0, .2), 2), ('d21', (0, .2), 3), ('c13', (0, .2), 3), ('3x3', (.1, .3), 2)):
            out = []
            for n, (l, z, *arms) in S.items():
                g = g_(l, z, key, nf, ab, gr)
                for A in arms:
                    q = A.draw(g); p = A.draw(); v = []
                    for P in PLACES[n]:
                        i, j = map(int, l.w.site(*P)); c = np.s_[max(j-6, 0):j+7, i-6:i+7]
                        v.append(share(q, l.m, i, j) if n != 'scarab' else q[c].sum()/p[c].sum())
                    out.append(' '.join('%.2f' % x for x in v) if n != 'scarab' else 'low %.3f high %.3f' % (min(v), max(v)))
                out.append('area %.3f' % float((arms[1].mask*g).sum()/arms[1].mask.sum()))
            print(key, nf, ab, gr, '|', ' | '.join(out), flush=True)
