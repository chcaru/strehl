"""Stage 2: the program's own output with the rule on, judged on the jewel beetle's pass 1.

    python -B stage2.py crops <dump root> <out json> [off on on24 ...]     the device's last finish of each dump, on the three crops; about 8 GB, under the lock
    python -B stage2.py whole <off master> <out json> <name=master> [...]  the finished masters, whole picture; about 6 GB, under the lock

crops: E and light against the captured sharp plane by the review's judge (rule.py), the blocks and figures of run0b.py; and the distance of the device's finish
from this lane's replay of the same rule (slots.py, 2 nodes an octave), all twelve planes, 192 level-0 px inside the crop. The replay leaves out the site lift and starts its pyramid at the
crop's edge, so the default's distance from its own replay is printed beside it: only what goes beyond that belongs to the rule.
whole: ground (off the animal by two blocks of 32 px), the ring within 12 px of the outline, px of the animal at or under zero, light where the default is bright,
parts of deep blue or magenta (colour.py's rule on the master, 4 px or more; no captured plane here, so `new` only says that the default has none within 2 px),
and the yellow patch the review found at (2134, 1046).
Fooled by: the light of bright places cannot tell true light from glow; a true colour the default had lost counts as new.
"""
import json
import pathlib
import re
import sys

import cv2
import numpy as np

sys.dont_write_bytecode = True


def last(d):
    f = [(int(m[1]), int(m[2]), int(m[3]), p) for p in d.glob('finish*.f32') if (m := re.fullmatch(r'finish(\d+)-(\d+)x(\d+)\.f32', p.name))]
    n, w, h, p = max(f)
    a = np.memmap(p, np.float32, 'r')
    return n, a.reshape(a.size // (w * h), h, w)


def crops(root, out, names):
    import rule as U
    import slots as S
    res, pooled = {}, {}
    fin = {n: last(root / n) for n in names}
    for n, (i, a) in fin.items():
        print('%-6s finish %d, planes %s' % (n, i, a.shape), flush=True)
    for r, (x, y, w, h) in enumerate(U.F.RECTS):
        P = U.load(r)
        J, J0 = U.Judge(r, 96), U.Judge(r, 192)
        R = J.R
        his = U.green(np.fromfile(U.A / ('r%d-default.f32' % r), np.float32).reshape(12, h, w))
        sig = J.rms(U.green(np.fromfile(U.A / ('n%d-default.f32' % r), np.float32).reshape(12, h, w)) - his)
        on = U.B.K.animal(U.B.z['L'])[R.s]
        inner = np.zeros(on.shape, bool)
        inner[(12 if y else 0):(None if y + h >= 3168 else -12), 12:-12] = 1
        px = lambda b: np.repeat(np.repeat(b, 16, 0), 16, 1)  # noqa: E731
        body, gr = px(on & inner), px(~cv2.dilate(on.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & inner)
        sets = dict(lost=J0.R.lost, other=R.use & (R.kd < .6) & ~J0.R.lost, held=R.use & (R.kd > .8) & (R.L < 60))
        rep = {'off': U.arm(P), 'on': S.arm(P, {}, npo=2)}
        if 'on24' in names:
            rep['on24'] = S.arm(P, {}, npo=2, levels='234')
        rep = {k: np.asarray(v) for k, v in rep.items()}
        cut = np.s_[:, (192 if y else 0):(None if y + h >= 3168 else -192), 192:-192]
        base = None
        for n in names:
            v = np.array(fin[n][1][:12, y:y + h, x:x + w])
            for tag, q in ((n, v), ('replay ' + n, rep.get(n))):
                if q is None:
                    continue
                g = U.green(q)
                k, e, f = J(g)
                base = (g, k, e, f) if base is None else base
                mv = J.rms(g - base[0])
                bad = (mv > sig) & ((np.abs(f) - np.abs(base[3]) > .02) | (e - base[2] > .05))
                o = res.setdefault(tag, {}).setdefault('r%d' % r, {})
                o.update(black=int(((q <= 0).any(0) & body).sum()), ground=float(np.median(g[gr])) if gr.any() else None, ground999=float(np.percentile(g[gr], 99.9)) if gr.any() else None)
                for s, m in sets.items():
                    o[s] = dict(blocks=int(m.sum()), kept=float(np.median(k[m])), E=float(np.median(e[m])), light=float(np.median(np.abs(f[m]))))
                    pooled.setdefault((tag, s), []).append((e[m], np.abs(f[m]), bad[m]))
            if n in rep:
                d = np.abs(v - rep[n])[cut]
                body3 = np.broadcast_to(body[cut[1:]], d.shape)
                q = [float(t) for t in np.percentile(d[body3], (50, 90, 99, 99.9, 100))]
                res[n]['r%d' % r]['from replay, DN: 50 90 99 99.9 % most'] = q
                rel = d[body3] / np.maximum(np.abs(rep[n][cut][body3]), 5)
                res[n]['r%d' % r]['the same over the light'] = [float(t) for t in np.percentile(rel, (50, 90, 99, 99.9))]
                print('r%d %-5s from its replay, DN: median %.4f, 90 %% %.3f, 99 %% %.3f, 99.9 %% %.2f, most %.0f; over the light 99 %% %.4f' % (r, n, *q, np.percentile(rel, 99)), flush=True)
        del P, rep
    for tag in res:
        c = {s: [np.concatenate(t) for t in zip(*pooled[tag, s])] for s in ('lost', 'other', 'held')}
        res[tag]['all'] = {s: dict(blocks=len(t[0]), E=float(np.median(t[0])), light=float(np.median(t[1])), further=float(t[2].mean())) for s, t in c.items()}
        a = res[tag]['all']
        print('%-12s lost: E %.3f light %.3f (%d) | unjudged: E %.3f light %.3f (%d) | held: E %.3f light %.3f, further off %.2f %% | black %s | ground r2 %.3f, 99.9 %% %.3f' % (
            tag, a['lost']['E'], a['lost']['light'], a['lost']['blocks'], a['other']['E'], a['other']['light'], a['other']['blocks'], a['held']['E'], a['held']['light'], 100 * a['held']['further'],
            [res[tag]['r%d' % r]['black'] for r in range(3)], res[tag]['r2']['ground'], res[tag]['r2']['ground999']))
    json.dump(res, open(out, 'w'), indent=1)


def whole(off, out, arms):
    import tifffile

    import rule as U
    load = lambda p: np.asarray(tifffile.memmap(p, mode='r')[..., :3], np.float32)  # noqa: E731
    lum = np.array([.2627, .678, .0593], np.float32)
    d = load(off)
    H, W = d.shape[:2]
    y0 = d @ lum
    on = U.B.K.animal(U.B.z['L'])
    px = lambda b: np.pad(np.repeat(np.repeat(b, 32, 0), 32, 1), ((0, max(0, H - 32 * b.shape[0])), (0, max(0, W - 32 * b.shape[1]))))[:H, :W]  # noqa: E731
    body = px(on)
    edge = np.zeros(on.shape, bool)
    edge[2:-2, 2:-2] = 1
    gr = px(~cv2.dilate(on.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool) & edge)
    # the outline to the pixel: ten times the ground's median, the parts that touch the block mask
    _, lab = cv2.connectedComponents((cv2.GaussianBlur(y0, (0, 0), 2) > max(10 * np.median(y0[gr]), 1e-6)).astype(np.uint8))
    hit = np.zeros(lab.max() + 1, bool)
    hit[np.unique(lab[body])] = 1
    hit[0] = 0
    an = hit[lab]
    # holes in it (dark skin) belong to it: whatever does not reach the picture's border
    _, lab = cv2.connectedComponents((~an).astype(np.uint8))
    rim = np.zeros(lab.max() + 1, bool)
    rim[np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))] = 1
    an |= ~rim[lab]
    del lab
    dist = cv2.distanceTransform((~an).astype(np.uint8), cv2.DIST_L2, 5)
    ring = (dist >= 1) & (dist <= 12)
    wide = (dist > 12) & (dist <= 60)
    # the glow lies inside that outline: the same bands from a second one, at a hundredth of white, kept to what lies outside the block mask
    _, lab = cv2.connectedComponents((cv2.GaussianBlur(y0, (0, 0), 2) > .01).astype(np.uint8))
    hit = np.zeros(lab.max() + 1, bool)
    hit[np.unique(lab[body])] = 1
    hit[0] = 0
    d2 = cv2.distanceTransform((~hit[lab]).astype(np.uint8), cv2.DIST_L2, 5)
    del lab
    glow = {'%d to %d' % q: (d2 >= q[0]) & (d2 < q[1]) & ~body for q in ((1, 12), (12, 30), (30, 60))}
    del d2
    del dist
    hot = (d[..., 1] > 2000 * U.B.K.PER) & body
    grow = lambda k: cv2.dilate(k.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0  # noqa: E731

    def flags(v):
        r, g, b = v[..., 0], v[..., 1], v[..., 2]
        return {'blue': (b > .01) & (b > 2.5 * r) & (b > 2.5 * g), 'magenta': (r > .01) & (b > .01) & (r > 2 * g) & (b > 2 * g)}

    def parts(k):
        n, _, st, ce = cv2.connectedComponentsWithStats(k.astype(np.uint8), connectivity=8)
        a = st[1:, 4]
        i = np.argsort(-a)[:5]
        return int((a >= 4).sum()), [(int(a[j]), int(ce[1 + j][0]), int(ce[1 + j][1])) for j in i if a[j] >= 4]

    f0 = {k: grow(v) for k, v in flags(d).items()}
    res = {}
    ref = None
    for n, p in [('off', off)] + [a.split('=', 1) for a in arms]:
        v = d if n == 'off' else load(p)
        y = v @ lum
        o = res[n] = dict(ground=[float(np.median(v[gr][:, c])) for c in range(3)], ground999=[float(np.percentile(v[gr][:, c], 99.9)) for c in range(3)], ground_zero=float((y[gr] <= 0).mean()),
                          ring=float(y[ring].mean()), wide=float(y[wide].mean()), black_any=int(((v <= 0).any(-1) & an).sum()), black_all=int(((v <= 0).all(-1) & an).sum()),
                          bright=float(y[hot].sum()), animal=float(y[an].mean()), body_median=float(np.median(y[an])),
                          glow={k: float(y[m].mean()) for k, m in glow.items()},
                          patch=[float(v[1046 - 12:1046 + 12, 2134 - 12:2134 + 12, c].mean()) for c in range(3)])
        for k, fl in flags(v).items():
            o[k], o[k + ' new'] = parts(fl)[0], parts(fl & ~f0[k])
        if ref is None:
            ref = o
            o['px'] = dict(animal=int(an.sum()), ground=int(gr.sum()), ring=int(ring.sum()), bright=int(hot.sum()))
            print(o['px'])
        q = lambda a, b: a / b if b else float('nan')  # noqa: E731
        print('%-6s ground %s (x %.3f), 99.9 %% x %.3f | ring to 12 px x %.4f, 12 to 60 x %.4f | animal at or under 0: a colour %d, all three %d | bright x %.4f, animal x %.4f' % (
            n, ' '.join('%.3g' % t for t in o['ground']), q(o['ground'][1], ref['ground'][1]), q(o['ground999'][1], ref['ground999'][1]), q(o['ring'], ref['ring']), q(o['wide'], ref['wide']),
            o['black_any'], o['black_all'], q(o['bright'], ref['bright']), q(o['animal'], ref['animal'])))
        print('       outside the bright outline: %s' % ', '.join('%s px x %.3f' % (k, q(t, ref['glow'][k])) for k, t in o['glow'].items()))
        print('       blue %d, new %s | magenta %d, new %s | patch (2134,1046) RGB in DN of green %s' % (o['blue'], o['blue new'], o['magenta'], o['magenta new'], ' '.join('%.1f' % (t / U.B.K.PER) for t in o['patch'])), flush=True)
        if n != 'off':
            m = np.abs(y - y0)
            s = cv2.resize(m, (W // 32, H // 32), interpolation=cv2.INTER_AREA)
            l0 = cv2.resize(y0, (W // 32, H // 32), interpolation=cv2.INTER_AREA)
            i = np.argsort(-s, axis=None)[:12]
            o['moved most'] = [(int(j % s.shape[1]) * 32, int(j // s.shape[1]) * 32, float(s.flat[j] / max(l0.flat[j], 1e-9))) for j in i]
            print('       moved most, blocks of 32 px (x, y, over the light): %s' % ' '.join('%d,%d %.2f' % t for t in o['moved most']))
    json.dump(res, open(out, 'w'), indent=1)


if __name__ == '__main__':
    if sys.argv[1] == 'crops':
        crops(pathlib.Path(sys.argv[2]), sys.argv[3], sys.argv[4:] or ['off', 'on'])
    else:
        whole(sys.argv[2], sys.argv[3], sys.argv[4:])
