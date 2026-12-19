"""Review qf-review-veil-surface: the close-up audit's regions, classified. Ranks 0-39 by looking at each native crop
pair (sheets in the review's scratch); ranks 40 and up (13 level-1 px or less) by the cluster they sit in, which the
looked-at ranks define. python -I classify_cu.py <regions.tsv> <out.tsv>"""
import sys
V = {0: 'veil target', 2: 'eye area', 35: 'eye area', 22: 'seta glow', 34: 'seta glow'}
GL = [9, 10, 12, 13, 16, 19, 23, 25, 27, 29, 33, 36, 37, 39]
for r in GL:
    V[r] = 'glint (void)' if r in (9, 12, 16, 19, 25, 27, 29, 33, 36, 37, 39) else 'glint (subtle)'
for r in range(40):
    V.setdefault(r, 'defocused foreground')
rows = [l.rstrip('\n').split('\t') for l in open(sys.argv[1])][1:]
out = open(sys.argv[2], 'w')
out.write('rank\tarea_l1\tbox\tmax|rel|\tmean_rel\tclass\tby\n')
tot = {}
for r in rows:
    k = int(r[0]); area = int(r[2]); x0, y0, x1, y1 = map(int, r[3].split(','))
    if k in V:
        c, by = V[k], 'looked'
    else:
        by = 'cluster'
        if x0 > 4000 and y0 > 5500: c = 'glint (cluster)'
        elif x1 < 1000 and y0 > 4700: c = 'defocused foreground'
        elif x1 < 1000: c = 'eye area'
        else: c = 'other'
    out.write('%s\t%s\t%s\t%s\t%s\t%s\t%s\n' % (r[0], r[2], r[3], r[5], r[6], c, by))
    n, a = tot.get(c, (0, 0)); tot[c] = (n + 1, a + area)
for c, (n, a) in sorted(tot.items()):
    print('%-22s regions %3d  level-1 px %6d' % (c, n, a))
