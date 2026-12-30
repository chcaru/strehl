"""Told beside the last look, with no bar, and written after the count: which squares overlap, how much darker the places are in steps, which checks each reader missed. No fold.

    python -B eye-after.py ONE TWO      the two readers' lines"""
import eye as E                                                                 # first: the guard of memory, the scratch folders and the look for a flag
import sys

import numpy as np

k = E.key_(); P = k['places']
c = [(t['x']-t['shift'][0], t['y']-t['shift'][1]) for t in P]
part = lambda a, b: max(0, 200-abs(c[a][0]-c[b][0]))*max(0, 200-abs(c[a][1]-c[b][1]))/40000
L = [i for i, t in enumerate(P) if t['role']=='lot']
def groups(some, least):
    some = list(some); left, n = set(some), 0
    while left:
        n += 1; todo = [left.pop()]
        while todo:
            a = todo.pop(); more = [b for b in left if part(a, b) > least]; left -= set(more); todo += more
    return n
print('pairs of squares that share px: of all 34', sum(part(a,b)>0 for a in range(34) for b in range(a)), '; of the 20', [(round(part(a,b),2)) for a in L for b in L if b<a and part(a,b)>0])
print('groups of squares that touch: of the 20', groups(L, 0), '; of the 34', groups(range(34), 0))
for hand in (1, 2):
    n = {x['place']: x['card'] for x in k['cards'][hand]}
    print('hand', hand, 'pairs of cards', sorted((min(n[a],n[b]), max(n[a],n[b]), round(part(a,b),2), P[a]['role']+' / '+P[b]['role']) for a in range(34) for b in range(a) if part(a,b)>0))
print('least distance between the things of the 20', round(min(np.hypot(P[a]['x']-P[b]['x'], P[a]['y']-P[b]['y']) for a in L for b in L if b<a)))
print('of the 20, master lacks over a fifth', sum(P[i]['lacks']['master'][1]>.2 for i in L), '; one depth', sum(P[i]['one depth'] for i in L))
s = lambda t, m: np.array(t['steps, middle of the thing'][m])
for m in ('second', 'chosen'):
    d = [float((np.minimum(s(P[i],'shot 1'), s(P[i],'shot 2')) - s(P[i], m))[1]) for i in L]
    print(m, 'green darker than the darker shot, steps of 255', sorted(round(v,1) for v in d), 'middle', round(float(np.median(d)),1), '; over 10 steps', sum(v>10 for v in d))
for h, f in enumerate(sys.argv[1:3], 1):
    said = E.read(f)
    out = {True: [0,0], False: [0,0]}
    for x in k['cards'][h]:
        t = P[x['place']]
        for side in 'AB':
            some = said[x['card'], side]; new = side == x['newer']
            out[new][0] += sum(q[2] for q in some); out[new][1] += sum(not q[2] for q in some)
        if t['role'] == 'must be caught': print('reader', h, t['kind'], t['x'], 'named at full size', E.hit(t, said[x['card'], x['newer']]), 'at all', E.hit(t, said[x['card'], x['newer']], False))
        if t['role'] == 'lot':
            for side in 'AB':
                if E.hit(t, said[x['card'], side], False): print('   reader', h, 'lot', t['x'], t['y'], 'newer' if side == x['newer'] else 'chosen', [q[2:] for q in said[x['card'], side] if E.hit(t, [q], False)])
    print('reader', h, 'named at full size and at 3 times only: newer', out[True], 'chosen', out[False], '; cards of the ten with any naming in the newer', sum(bool(said[x['card'], x['newer']]) for x in k['cards'][h] if P[x['place']]['role']=='nothing lacks'))
