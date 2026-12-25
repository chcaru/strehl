"""The whole frame, picture against picture: lines of one master that are gone in the other, inside the engine's glint mask.  python frame.py <subject> ...
A line: a crest of thin.py's ridge (green, 10 % of the light or more) of 25 px or longer, of which 8 px or more lie outside the mask, where both masters are the same to the last bit. A piece of it is cut
when 5 px or more, joined, hold less than half of the ridge in the other master (3 x 3 px looked at). Cut: line of `off`, lost in `on`. Won: line of `on`, not in `off` - the same count turned round."""
import sys, json, pathlib, numpy as np, cv2, tifffile, thin_k as t; from scipy import ndimage as nd
G = 'G:/strehl-work/qf-glintring/'; S = json.load(open('C:/strehl-scratch/impl/qf-review-glintring/subjects.json')); O = pathlib.Path('G:/strehl-work/qf-review-pitfit/out'); U = dict(gs=G + 'out/unset-gs/master.tiff', dfly=G + 'out/unset-dfly/master.tiff')
def bank(v): return np.stack([cv2.filter2D(v, -1, k) for k in t.K])
def ridges(b): return (b.max(0), b.argmax(0).astype(np.uint8)), (-b.min(0), b.argmin(0).astype(np.uint8))
def at(b, way, sg):                                            # the other picture's ridge with the same kernel, the best of 3 x 3
    r = np.zeros(way.shape, np.float32)
    for j in range(len(b)): a = cv2.dilate(sg * b[j], np.ones((3, 3), np.uint8)); g = way == j; r[g] = a[g]
    return r
if __name__ == '__main__':
    for s in sys.argv[1:]:
        P = None if s == 'cross' else dict(off=S[s]['off'], on=U.get(s, S[s]['default']), ring=S[s]['ring']); M = {n: np.load(O / f'cross-m-{n}.npy', mmap_mode='r') for n in ('off', 'on', 'ring')} if s == 'cross' else {n: tifffile.memmap(f.replace('\\', '/'), mode='r') for n, f in P.items()}; H, Wd = M['off'].shape[:2]; mk = np.load(O / 'cross-mask.npy')[::2, ::2] if s == 'cross' else np.memmap(G + f'dump/{s}-mask.f32', np.float32, 'r').reshape(H // 2, Wd // 2); out = {}; same = []
        for y0 in range(0, H, 600):
            a, b = max(y0 - 100, 0), min(y0 + 700, H); m = np.asarray(mk[a // 2:b // 2]).repeat(2, 0).repeat(2, 1)
            if not (m > .5).any(): continue
            V = {n: np.ascontiguousarray(x[a:b, :, 1]).astype(np.float32) for n, x in M.items()}; sc = 1 / max(np.median(V['off']), 1e-9); same += [[(np.abs(V[n] - V['off'])[m == 0] > 1e-3 * np.abs(V['off'])[m == 0]).mean() for n in ('on', 'ring')]]
            Bk = {n: bank(x) for n, x in V.items()}
            for A, B in (('off', 'on'), ('on', 'off'), ('off', 'ring'), ('ring', 'off')):
                v = V[A]; L = cv2.GaussianBlur(v, (0, 0), 4); flo = np.quantile(L[::9, ::9], .2)
                for sg, (r, w) in zip((1, -1), ridges(Bk[A])):
                    on = (r > .1 * L) & (L > flo); crest = on & (r >= cv2.dilate(r, np.ones((3, 3), np.uint8)) * .8); lab, k = nd.label(crest, np.ones((3, 3))); near = np.unique(lab[(m > .5) & crest]); near = near[near > 0]; o = at(Bk[B], w, sg); lost = crest & (o < .5 * r) & (m > .3); box = nd.find_objects(lab)
                    for j in near:
                        c = box[j - 1]
                        if max(c[0].stop - c[0].start, c[1].stop - c[1].start) < 25: continue
                        g = lab[c] == j
                        if (g & (m[c] == 0)).sum() < 8 or (g & lost[c]).sum() < 5: continue
                        q, z = nd.label(g & lost[c], np.ones((3, 3))); e = nd.find_objects(q); ln = [max(x[0].stop - x[0].start, x[1].stop - x[1].start) for x in e]; i = int(np.argmax(ln))
                        cy = a + c[0].start + (e[i][0].start + e[i][0].stop) / 2; cx = c[1].start + (e[i][1].start + e[i][1].stop) / 2
                        if ln[i] < 5 or not (y0 <= cy < y0 + 600): continue
                        h = (q == i + 1); out.setdefault(A + '>' + B, []).append((float((r[c][h] / L[c][h]).mean() * ln[i]), int(ln[i]), sg, int(cx), int(cy), int(max(g.shape)), round(float((o[c][h] / r[c][h]).mean()), 2)))
        print(s, 'px outside the mask that differ by over 0.1 %% from off: on %.5f ring %.5f' % tuple(np.mean(same, 0)), '| mask over a half %.3f' % (np.asarray(mk[::4, ::4]) > .5).mean())
        for k in ('off>on', 'on>off', 'off>ring', 'ring>off'): x = out.get(k, []); print('   lines of %-4s with a piece gone in %-4s: %4d (lit %d, dark %d); pieces of 10 px or more %d' % (*k.split('>'), len(x), sum(q[2] > 0 for q in x), sum(q[2] < 0 for q in x), sum(q[1] >= 10 for q in x)), flush=True)
        json.dump(out, open(O / f'frame-{s}.json', 'w'))
