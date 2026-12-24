"""The alibi map against the maps of doubt.py, on the same blocks and the same truth.   python -B alibi-against-doubt.py        Sternocera, pass A, rectangles 0 and 1

Truth: the sharp plane, on textured blocks, for the default's replay (E > 0.5 or light over 10 % off). The alibi can never exceed the misfit to the sharp plane, since that plane is among those it
tries; so good blocks are low by construction, and what is tested is whether wrong blocks stay high. For that reason also: `strict`, where the sharp plane and its three neighbours to each side are
taken away before the alibi is looked for. Then a good block can only be saved by a plane four or more away, and nothing is built in."""
import pathlib

import cv2
import numpy as np

import panel as N

src = pathlib.Path('doubt.py').read_text().split('L = lambda n: np.load(')[0]
D = {}
exec(src, D)
S = N.S
band, H, W, G = D['band'], D['H'], D['W'], D['G']


def auc(f, b):
    r = np.argsort(np.argsort(f, kind='stable'), kind='stable') + 1.
    n1, n0 = b.sum(), (~b).sum()
    return (r[b].sum() - n1 * (n1 + 1) / 2) / max(n1 * n0, 1)


full = {n: np.load(G / 'tb2-lab/half' / (n + '.npy')) for n in ('A', 'Arel', 'Anolayer', 'Anofuse', 'Agated')}
noise = np.full((H // 16, W // 16), 3 / 15872, np.float64)
maps = {'family: rules before the haze lane': D['doubt']([full[n] for n in ('A', 'Anolayer', 'Anofuse', 'Agated')], noise), 'family: default and haze rule': D['doubt']([full[n] for n in ('A', 'Arel')], noise)}
maps['question: bright within 6 blocks'] = cv2.dilate(D['blk'](full['A']).max(-1).astype(np.float32), np.ones((13, 13), np.uint8))
for t in ('st0', 'st1'):
    Z, V = np.load(N.O + 'arms-%s.npz' % t), np.load(N.O + 'votes-%s.npz' % t)
    names = [str(q) for q in V['names']]
    k, tex, inner, capm, cb = Z['k'], Z['tex'], Z['inner'], Z['capm'], Z['cb']
    bh, bw = k.shape
    x, y, _, _ = S.RECTS['st'][int(t[2])]
    i, at = names.index('default'), (np.arange(bh)[:, None], np.arange(bw)[None])
    cp = np.sqrt(cb.reshape(bh, 16, bw, 16).astype(np.float64) ** 2).mean((1, 3)) * 0 + np.sqrt((cb.reshape(bh, 16, bw, 16).astype(np.float64) ** 2).mean((1, 3)))
    bad = (np.sqrt(V['ssd'][i][k, at[0], at[1]]) / np.maximum(cp, 1e-9) > .5) | (np.abs(np.log(np.maximum(V['la'][i], .5) / np.maximum(capm, .5))) > .1)
    use = tex & inner
    W2 = {q: V[q].copy() for q in ('ssd', 'ev', 'lv', 'nv', 'ea', 'la')}
    far = np.abs(np.arange(len(V['ev']))[:, None, None] - k) > 3
    W2['ssd'] = np.where(far, W2['ssd'][i], 1e12)[None]
    W2['ea'], W2['la'] = W2['ea'][i][None], W2['la'][i][None]
    M = {n: m[y // 16:y // 16 + bh, x // 16:x // 16 + bw] for n, m in maps.items()}
    M['alibi'], M['alibi, strict'] = N.alibi(V, i)[0], N.alibi(W2, 0)[0]
    print('%s: %d textured blocks, %d wrong' % (t, use.sum(), (bad & use).sum()))
    for n, m in M.items():
        f = m[use]
        top = np.sort(f)[::-1][int(.1 * len(f))]
        print('   %-38s AUC %.3f | of the most doubted tenth, wrong: %3.0f %% | wrong blocks it is calm about (under the middle): %4.1f %%' % (n, auc(f, bad[use]), 100 * bad[use][f >= top].mean(), 100 * (f[bad[use]] < np.median(f)).mean()))
