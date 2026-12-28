from shots import *
c, n, m0, m1 = mm(CH), mm(NEW), up(M0), up(M1); S = Shots('scarab', M0); print(S.x0, S.y0, S.H, S.W, S.w.numbers[:3])
P = [(4526,5154),(4584,4708),(4357,5115),(4253,4734),(4239,4056),(4159,3985),(4132,4354),(4323,5000)]; r = 40
P = [p for p in P if S.holds(p[0]-44, p[1]+181, r)]; q = S.sharp([(x-44, y+181) for x, y in P]); rows = []
for (x, y), pl in zip(P, q):
    s = lambda a, dx=0, dy=0: a[y+dy-r:y+dy+r, x+dx-r:x+dx+r]; B = eight(s(c)); A = np.asarray(s(m0,-44,181), np.float32); g = .25 / np.percentile(A, 90)
    sh = [S.cut(pl[0] + k, x-44, y+181, r) if pl and pl[0] is not None else A * 0 for k in (0,)]; print(x, y, 'plane', pl, 'gain', g)
    rows.append(np.hstack([big(v, 5) for v in (soft(A, g*8), B, eight(s(n)), soft(sh[0], g*8))]))
for i in range(0, len(rows), 4): cv2.imwrite(O + f'probes/g7-{i//4}.png', np.vstack(rows[i:i+4])[..., ::-1])
