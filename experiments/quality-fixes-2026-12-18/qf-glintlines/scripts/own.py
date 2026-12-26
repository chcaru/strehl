"""The light of each site's own sharpest shot (5 x 5 energy less its noise, over the noise or over the light), and how near the merge is to it."""
from sim import *
n = sys.argv[1]; l = Layer(n); sh = l.m.shape; st = {}
for k in range(l.K):
    room(); y = np.array(l.L[k]); v = np.array(l.V[k]); h = y-blur(y, 1.); e = np.maximum(box(h*h, 2)-1.6*KV*box(v, 2), 0); mean = np.maximum(box(y, 2), 1.); t = hat(y); d = cv2.morphologyEx(y, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8), borderType=cv2.BORDER_REPLICATE)-y
    for nm, s in (('rel', e/mean**2), ('abs', e), ('dark', np.where(d >= .3*(y+d), d-25*v/np.maximum(d, 1e-6), 0)), ('dark5', np.where(d >= .5*(y+d), d-25*v/np.maximum(d, 1e-6), 0))):
        if nm not in st: st[nm] = [np.zeros(sh, F), np.zeros(sh, F), np.zeros(sh, np.uint8)]
        b, li, kk = st[nm]; u = s > b; b[u] = s[u]; li[u] = y[u]; kk[u] = k
np.savez(ME/f'stack/{n}-own.npz', **{a+c: v for a, t in st.items() for c, v in zip(('_s', '_l', '_k'), t)}); print(n)
