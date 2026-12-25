"""The review's count of foreign light (reviews/qf-pitfloor.md, section (c), and its hold.py), written again for the upright wide window.
In each cell of 48 px the pair of neighbouring planes with the most common grain; foreign is a px whose light (Gauss 1.5) is over the brightest of the 17 planes round it by 20 % and 3 DN."""
import numpy as np, cv2, replay as r
G = lambda v, s: cv2.GaussianBlur(v, (0, 0), s, borderType=cv2.BORDER_REPLICATE)
band = lambda v: G(v, .8) - G(v, 3)
C = 48
cut = lambda v: v.reshape(54, C, 54, C).mean((1, 3), dtype=np.float64)
def prepare():
    w = r.window(); N = 2592; best, pair, last = np.full((54, 54), -1e9), np.zeros((54, 54), int), None; far = np.zeros((N, N), np.float32)
    for k in range(131):
        v = w.planes[k][..., 1].copy(); d = band(v); far = np.maximum(far, G(v, 1.5))
        if last is not None:
            c = cut(d * last) - cut(d) * cut(last); m = c > best; best[m], pair[m] = c[m], k - 1
        last = d
    P = np.kron(pair, np.ones((C, C), int)); top = np.zeros((N, N), np.float32); A, B = top.copy(), top.copy()
    for k in range(131):
        near = np.abs(P - k) <= 8
        if near.any():
            v = w.planes[k][..., 1].copy(); A[P == k], B[P == k - 1] = v[P == k], v[P == k - 1]; g = G(v, 1.5); top[near] = np.maximum(top[near], g[near])
    a, b = band(A), band(B); cv = lambda p, q: cut(p * q) - cut(p) * cut(q); rr = cv(a, b) / np.sqrt(np.maximum(cv(a, a) * cv(b, b), 1e-12))
    ok = (rr >= .5) & (cut(A) > 5) & (pair > 1) & (pair < 128); ok[:4], ok[-4:], ok[:, :4], ok[:, -4:] = [False] * 4
    skin = (~np.load(r.G / 'out/ground.npy')) & (far > 5); skin[:32], skin[-32:], skin[:, :32], skin[:, -32:] = [False] * 4
    np.savez(r.G / 'out/foreign.npz', top=top, pair=pair, ok=ok, skin=skin)
def count(v):
    z = np.load(r.G / 'out/foreign.npz'); f = G(v[..., 1].astype(np.float32), 1.5) > np.maximum(1.2 * z['top'], z['top'] + 3)
    return 100 * f[z['skin']].mean(), 100 * f[np.kron(z['ok'], np.ones((C, C), bool))].mean()
if __name__ == '__main__':
    prepare()
    for n in ('plain', 'rule'): print(n, 'foreign light, all skin %.3f %%, judged cells %.3f %%' % count(np.load(r.G / f'out/my-{n}.npy')))
    v = np.load(r.G / 'out/my-rule.npy'); print('the rule and 2 %% haze: %.3f %%, %.3f %%' % count(v + .02 * cv2.GaussianBlur(v, (0, 0), 15)))
