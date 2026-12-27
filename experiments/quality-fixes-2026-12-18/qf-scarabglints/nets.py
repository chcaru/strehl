"""The net of 2 px in the px that the mask takes: python -B nets.py <window> ...      two measures, both borrowed
held   the reviewer's (../reviews/qf-glintnet/held.py): squares of the MERGES with a pattern between sites that no plane holds, over 1, 2, 4 % of the light
hunt   the hunt's (../qf-hunt2/verify/net.py) on the FINISHED light: share of lit px, less chance
Both miss most nets under about 4 % of the light. A mix of merges is measured with the mask of the finished pair, as the whole master will be mixed."""
from base import *
import mask as M
held_limit, memguard.limit = memguard.limit, lambda *a, **k: None               # the borrowed scripts set limits of their own; this lane's stands
sys.path[:0] = [str(HERE.parent / 'reviews/qf-glintnet'), str(HERE.parent / 'qf-hunt2/verify'), str(HERE.parent / 'qf-hunt2/scripts')]
import held, net                                                                # noqa: E401,E402
sys.path[:] = [p for p in sys.path if 'wt\\qf-review' not in p]
held.R = G / 'out'; held.K = {n: common.WINDOWS[n][0] for n in ('scarab-1', 'scarab-2', 'scarab-3')}; held.opened = window

for name in sys.argv[1:]:
    r = held.ranges(name); f = window(name); w = arms.place(name, 256); (X, Y), (x0, y0) = f.where(0, 0), w.where(0, 0); h, wd = w.shape
    q = np.s_[..., (y0 - Y) // 2:(y0 - Y + h) // 2, (x0 - X) // 2:(x0 - X + wd) // 2]; assert (y0 - Y) % 2 == (x0 - X) % 2 == 0; r = {k: v[q] for k, v in r.items()}
    A = {a: np.load(G / 'out' / f'merge-{name}-{a}.npy') for a in ('cure', 'on', 'both')}; F = {a: np.load(G / 'out' / f'{a}2-{name}.npy') for a in A}; F['cure'] = strip(MASTER['cure'], y0, x0, h, wd)
    print('##', name); m = {a: M.rule(F[a], F['cure']) for a in ('on', 'both')}
    for a in m:
        A['mix of ' + a], F['mix of ' + a] = M.mix(A[a], A['cure'], m[a]), M.mix(F[a], F['cure'], m[a])
    inn = (m['on'] > .5) | (m['both'] > .5); near = (cv2.dilate(inn.astype(np.uint8), M.disc(24)) > 0) & ~inn; edge = np.zeros(inn.shape, bool); edge[32:-32, 32:-32] = True
    half = lambda v: (v & edge)[::2, ::2]
    for a in A:
        e = held.mesh(A[a], r); s, o, l = net.score(net.codes(F[a], 2.), 2)
        print(f'  {a:<12}' + ' | '.join(f'{where}: held {int((e[half(z)] > 1).sum()):4d} {int((e[half(z)] > 2).sum()):4d} {int((e[half(z)] > 4).sum()):4d}, hunt {100 * (int((s & z).sum()) - int((o & z).sum())) / max(int((l & z).sum()), 1):7.3f} %'
              for where, z in (('in the mask', inn), ('24 px round it', near), ('all', edge))), flush=True)
    print(f'  squares in the mask {int(half(inn).sum())}, round it {int(half(near).sum())}, all {int(half(edge).sum())}')
    if name == sys.argv[1]:                                                     # does it see one there? columns of 4 and 8 % planted on the mix, in the mask
        col = (1 - 2. * (np.arange(wd) % 2))[None, :, None].astype(np.float32)
        for p in (.02, .04, .08):
            e = held.mesh(A['mix of both'] * (1 + p * col * inn[..., None]), r); print(f'  PLANTED {p:.0%} in the mask: held {(e[half(inn)] > 1).mean():.0%} of its squares')
