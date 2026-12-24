"""After guards2.py was read: is the best guard possible in the fold's slots, and how low can the count of false light go?   python -B guards3.py <tag> <rect> <out npz>      under locked.py

  slots by contrast   the lane's slots fed with the fine contrast squared (times 10^4) for the evidence; the ramp still from the greatest evidence in noise units, one more map
  slots, agree        the slots as they are, with today's result where R (guards2.py) is under 0.45 to 0.6; R is summed from the slots, nothing more is kept
  oracle              at levels 2 to the base only planes within 8 of the nearest textured block's sharp plane are let in, today's weight: what the count of false light says of a fold that is told
                      the depth. The count cannot fall below it by merit."""
import torch

import guards as K
from guards import CON, P, S
from guards2 import mixed
from stageb import Q, SL

n = K.n


def slots(con, lo=0., hi=0.):
    out = []
    for q in range(2, 8):
        w = P['W%d' % q] if q < 7 else torch.stack([Q.blur5(x[None], 2)[0] for x in P['W6']])
        e = P['e0_%d' % q]
        t = ((e.amax(0) / Q.GATE - .7) / .7).clamp(0, 1)
        x = CON[q] ** 2 * 1e4 if con else e
        two = [SL.Slots(w.shape[1:], 12) for _ in range(2)]
        for j in range(n):
            two[j % 2].add(x[j], w[j], P['L%d' % q][j])
        s = two[0]
        s.join(two[1])
        r = torch.cat([SL.node(s.held(), s.npo) / s.M, torch.full((1, *s.M.shape), s.tail)])
        g = torch.exp((r / .5).clamp(1e-4, 1).double().log() * 16 * t.double()).float()
        z = g[:, None] * (s.S / s.S[:, 0].amax(0).clamp(min=1e-38))
        v = z.sum(0)
        a = torch.where(v[0] > 0, v[1:] / v[0].clamp(min=1e-38), torch.zeros(())) * 65536
        base = s.plain[1:] / s.plain[0].clamp(min=1e-38) * 65536
        ok = s.plain[0] > 0
        if hi:
            R = (z[:, 0] * r.clamp(max=1)).sum(0) / v[0].clamp(min=1e-38)
            a = base + ((R - lo) / (hi - lo)).clamp(0, 1) * (a - base)
        a = torch.where(t > 0, a, base)
        m = P['L%d' % q].mean(0)
        out.append(torch.where(ok, m + P['blend%d' % q] * (a - m), m))
    return S.finish(P, out).numpy()


def oracle():
    kb = torch.from_numpy(K.kb.astype('float32'))[None, None]
    D = dict(P)
    for q in range(2, 7):
        h, w = P['W%d' % q].shape[1:]
        # the block's plane at this level's cells
        yy, xx = (torch.arange(h) * 2 ** q // 16).clamp(max=K.J.bh - 1), (torch.arange(w) * 2 ** q // 16).clamp(max=K.J.bw - 1)
        k = kb[0, 0][yy][:, xx]
        near = (torch.arange(n).view(-1, 1, 1) - k).abs() <= 8
        D['W%d' % q] = P['W%d' % q].clamp(min=1e-37) * near
    return S.arm(D, 'default')


if __name__ == '__main__':
    K.run({'default': lambda: S.arm(P, 'default'), 'rule': lambda: S.arm(P, 'exact'), 'by contrast': lambda: mixed(None, 0, 1, True), 'slots by contrast': lambda: slots(True), 'slots, agree': lambda: slots(False, .45, .6),
           'slots by contrast, agree': lambda: slots(True, .45, .6), 'oracle': oracle}, ('default', 'rule', 'slots by contrast', 'slots, agree'))
