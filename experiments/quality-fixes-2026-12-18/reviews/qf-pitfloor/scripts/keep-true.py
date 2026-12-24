"""How far the replay can be trusted for the form.    python -B keep-true.py      (light; after keep-replay.py)
1 The replay against the engine's own fold of the same kept window, for the arms the engine has. The place (800 px) and all but 160 px of border.
2 The form has no engine: the same px folded by the replay from two different cuts of the beetle stack (the kept window; the lane's pit window), at least 200 px from every edge.
3 How large that is beside what the form changes. DN of the green; 'off' = by over 5 % of the light (5 DN at least).
Last: crops of the pits, camera colour, one transform a row: engine today, engine haze rule, form c 0.03 (replay), the sharp captured plane."""
import json
import cv2
import numpy as np
import own
import sys
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb3-window/scripts')
import bench      # noqa: E402
K = own.OUT + 'keep/'
off = lambda a, b: np.abs(a - b) > .05 * np.maximum(b, 5)      # noqa: E731


def said(t, a, b, m):
    e = np.abs(a - b)[m]
    print('   %-44s median %.3f, 99 %% %6.2f, most %7.1f DN; off at %.4f of px' % (t, np.median(e), np.percentile(e, 99), e.max(), off(a, b)[m].mean()))


for t in ('beetle', 'scarab'):
    j = json.load(open('G:/strehl-work/tb3-window/store2/%s/window.json' % t))
    x, y, w, h = j['rect']
    eng = {n: own.pic(np.fromfile(K + '%s-%s.f32' % (t, p), '<f4').reshape(12, h, w)) for n, p in (('today', 'off/light-card'), ('haze', 'haze/light-card'), ('level', 'level/light-processor'))}
    z = np.load(K + t + '-replay.npz')
    r = {n: z[n][1] for n in z.files}
    px, py, pw, ph = j['place']
    place, wide = np.zeros((2 * h, 2 * w), bool), np.zeros((2 * h, 2 * w), bool)
    place[py - 2 * y:py - 2 * y + ph, px - 2 * x:px - 2 * x + pw] = True
    wide[160:-160, 160:-160] = True
    for name, m in (('the place', place), ('160 px in', wide)):
        print('%s, %s, %d px' % (t, name, m.sum()))
        said('replay against ENGINE: today', r['today'], eng['today'], m)
        said('replay against ENGINE: haze rule', r['rule cf'], eng['haze'], m)
        said('hard clamp of the replay against per-level', r['scales hard'], eng['level'], m)
        said('ENGINE haze rule against ENGINE today', eng['haze'], eng['today'], m)
        said('ENGINE per-level against ENGINE today', eng['level'], eng['today'], m)
        said('form .03 against haze rule (replay)', r['form .03'], r['rule cf'], m)
        said('part 1 against haze rule (replay)', r['cf from 1'], r['rule cf'], m)
    if t == 'beetle':
        q = np.load('G:/strehl-work/qf-pitfloor/stage/choice-beP-three.npz')
        W = own.opened('be/w0')
        x0, y0 = max(2 * x, W.x) + 200, max(2 * y, W.y) + 200
        x1, y1 = min(2 * (x + w), W.x + W.w) - 200, min(2 * (y + h), W.y + W.h) - 200
        a, b = np.s_[y0 - 2 * y:y1 - 2 * y, x0 - 2 * x:x1 - 2 * x], np.s_[y0 - W.y:y1 - W.y, x0 - W.x:x1 - W.x]
        o = np.ones((y1 - y0, x1 - x0), bool)
        print('two cuts, %d x %d px' % o.shape)
        for n, k in (('today', 'today'), ('rule cf', 'rule cf'), ('cf from 1', 'cf from 1'), ('cf 1, sure', 'cf 1, sure'), ('form .03', 'all, foreign .03'), ('form .1', 'all, foreign .1')):
            said('the two cuts, ' + n, r[n][a], q[k][b], o)
        J = np.load(own.OUT + 'out/judge-be-w0.npz')
        bw, rows = bench.Window('G:/strehl-work/tb3-window/store2/beetle'), []
        E = {n: np.stack([own.pic(np.fromfile(K + 'beetle-%s/light-card.f32' % p, '<f4').reshape(12, h, w), c) for c in (2, 1, 0)], 2) for n, p in (('today', 'off'), ('haze', 'haze'))}
        F = np.moveaxis(z['form .03'][::-1], 0, 2)
        for name, ux, uy in (('P1', 4963, 3598), ('P2', 4593, 3801), ('i', 4526, 3723), ('m', 5238, 3715)):
            rr, cc = W.at(ux, uy)
            A = int(J['pair'][rr // 48, cc // 48])
            pl = bw._read(A)[:12]
            pl = np.stack([own.pic(pl, c) for c in (2, 1, 0)], 2)
            s = np.s_[ux - 2 * y - 48:ux - 2 * y + 48, 9503 - uy - 2 * x - 48:9503 - uy - 2 * x + 48]
            wh = 4 * np.median(pl[s][28:68, 28:68].max(2))
            rows.append(np.hstack([np.pad((np.clip(np.rot90(v[s]) / wh, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8).repeat(3, 0).repeat(3, 1), ((2, 2), (2, 2), (0, 0)), constant_values=255) for v in (E['today'], E['haze'], F, pl)]))
            print('   crop %s upright origin (%d, %d), 96 px x3, plane %d, white at %.0f DN' % (name, ux - 48, uy - 48, A, wh))
        cv2.imwrite('../crops/next-plane.png', np.vstack(rows))
