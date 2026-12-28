from base import *
c, n, m0, m1 = mm(CH), mm(NEW), up(M0), up(M1)
for name, P in (('g2a', [(4058+190,4935+180),(4058+240,4935+120),(4058+60,4935+60)]), ('g2b', [(2847+110,2542+260),(2847+60,2542+110),(2847+180,2542+240)])):
    rows = []
    for x, y in P:
        r = 100; s = lambda a, dx=0, dy=0: a[y+dy:y+dy+r, x+dx:x+dx+r]
        rows.append(np.hstack([big(v, 4) for v in (soft(s(m0,-44,181), 12), soft(s(m1,-44,181), 12), eight(s(c)), eight(s(n)))]))
    cv2.imwrite(O + f'probes/{name}.png', np.vstack(rows)[..., ::-1])
