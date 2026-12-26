from sim import *
out, H, Zm = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); rows = []; C = {}
for a in sys.argv[4:]:
    n, p = a.split(':'); P = tuple(map(int, p.split(',')))
    if n not in C: C[n] = (Layer(n), np.load(ME/f'stack/{n}-own.npz'), np.load(ME/f'stack/{n}-guard.npy'))
    l, z, g = C[n]; i, j = map(int, l.w.site(*P)); s = np.s_[max(j-H, 0):j+H, max(i-H, 0):i+H]; ref = np.percentile(l.m[s], 60); t = lambda q: np.uint8(255*np.clip(q/(q+3*ref)*1.2, 0, 1)**(1/1.8)); u = lambda q: np.uint8(255*np.clip(q, 0, 1)); A = Arm(l, 'layer', 8); ag = lambda q: u(1-np.abs(l.m[s]-q[s])/np.maximum(q[s], 1)/.4)
    T = [(p, t(l.m[s])), ('layer', t(l.g[s])), ('mask', u(A.mask[s])), ('guard now', u(g[s])), ('own abs', t(z['abs_l'][s])), ('holds it', ag(z['abs_l'])), ('own rel', t(z['rel_l'][s])), ('holds it', ag(z['rel_l'])), ('rel plane', u(z['rel_k'][s]/l.K)), ('dark .3', u(np.log10(np.maximum(z['dark_s'][s], 1))/4)), ('holds it', ag(z['dark_l'])), ('dark .5', u(np.log10(np.maximum(z['dark5_s'][s], 1))/4))]
    R = []
    for a_, q in T: q = np.pad(q, ((0, 2*H-q.shape[0]), (0, 2*H-q.shape[1]))); q = np.rot90(q, 1).repeat(Zm, 0).repeat(Zm, 1); q = np.pad(q, ((14, 2), (0, 3))); cv2.putText(q, a_, (2, 11), 0, .38, 255, 1); R.append(q)
    rows.append(np.hstack(R))
cv2.imwrite(out, np.vstack(rows))
