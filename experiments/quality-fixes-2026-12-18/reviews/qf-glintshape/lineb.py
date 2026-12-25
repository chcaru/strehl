"""Lines A and B on the lane's own list of glints, my form's picture and the lane's. python lineb.py"""
import json, numpy as np, cv2
for W in ('scarab', 'beetle', 'dragonfly'):
    P = json.load(open(f'G:/strehl-work/qf-glintshape/ref/{W}-glints.json')); f = lambda v: np.array([cv2.blur(np.ascontiguousarray(v[p['i'] - 7:p['i'] + 8, p['j'] - 7:p['j'] + 8, 1]).astype('f4'), (3, 3))[2:-2, 2:-2].max() for p in P]); a = lambda v: np.array([(lambda c: (c > np.percentile(c, 99) / 3).sum())(np.asarray(v[p['i'] - 16:p['i'] + 16, p['j'] - 16:p['j'] + 16, 1])) / p['area'] for p in P])
    t = f(np.load(f'G:/strehl-work/qf-pitdiscs/ref/{W}-today.npy', mmap_mode='r'))
    for n, q in (('mine', f'../out/{W}-mine.npy'), ('the lane\'s', f'G:/strehl-work/qf-glintshape/{W}/v-form.npy')):
        if W == 'dragonfly' and n == 'mine': continue
        v = np.load(q, mmap_mode='r'); r = f(v) / t; print(W, n, len(P), 'glints: tops over today, least %.3f, under 0.9: %d; areas 50 90 %%: %s' % (r.min(), (r < .9).sum(), np.quantile(a(v), (.5, .9)).round(2)))
