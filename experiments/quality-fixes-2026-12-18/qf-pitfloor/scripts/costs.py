"""What the forms cost at the places that made an earlier review refuse the contrast floor.    python -B costs.py       on the card, under render.py cmd

Places, stacks and the figure are that review's (reviews/qf-finewinners: crops/captions.txt, scripts/places.txt): green light over 6 x 6 picture px at the place, here also as a share of
the haze rule's alone. Its own replay gave 'today' and 'rule + floor'; they are printed again as a check of this one. Its rule is without the contrast floor ('exact')."""
import sys

import numpy as np

import choice
import fold
import stage

E, F, F5 = dict(rule='exact'), (.03, 2, 4), (.03, 2, (2, 3, 4))
ARMS = {'today': {}, 'rule': E, 'rule cf': dict(rule='cf'), 'rule + floor': E | dict(floor=F), 'cf + floor': dict(rule='cf', floor=F), 'cf + F5': dict(rule='cf', floor=F5),
        'cf + floor far 8': dict(rule='cf', floor=F, far=('depth', 8)), 'cf + F5 far 8': dict(rule='cf', floor=F5, far=('depth', 8)),
        'cf, held': dict(rule='cf', hold=('depth', 0, 4)), 'cf, least held': dict(rule='cf', hold=('depth', 0, 4), floorheld=1),
        'cf, lead, after': dict(rule='cf', hold=('lead', 2, 2), floorheld=1),
        'cf, near 8': dict(rule='cf', near={k: ('depth', 0, 8) for k in (0, 1)}), 'cf from 0': dict(rule='cf', low=0)}
# name: rectangle, picture px, the review's own today, rule, rule + floor; R a real thing, S spread light
PLACES = {'116 hair': ('jav1', 2653, 669, 127, 124, 53, 'R'), '35 hair': ('jav1', 2652, 650, 181, 234, 206, 'R'), '3 hair foot': ('jav1', 2994, 554, 135, 133, 121, 'R'),
          '11 streak': ('jav1', 2704, 665, 120, 120, 87, 'R'), '102 streak': ('jav1', 3141, 555, 275, 274, 245, 'R'), '66 streak': ('jav1', 3049, 581, 203, 204, 179, 'R'),
          '94 wing patch': ('dfly0', 7481, 2835, 394, 388, 259, 'R'), '47 wing spark': ('dfly0', 7238, 2818, 425, 424, 318, 'R'), '127 mark': ('dfly0', 6423, 2867, 272, 1180, 1024, 'R'),
          '91 mark': ('dfly0', 6298, 2893, 211, 671, 590, 'R'), 'unseen 9 scale': ('weevil1', 6280, 1064, 295, 294, 101, 'R'), 'unseen 8 scale': ('weevil1', 6108, 1118, 245, 248, 141, 'R'),
          'D1 disc': ('dfly0', 6772, 1247, 1831, 3875, 311, 'S'), 'D2 disc': ('dfly0', 7819, 1412, 2533, 4249, 297, 'S')}
if 'next' in sys.argv:
    ARMS = {'rule': E} | choice.SETS['three']
print('%-16s %s   the review: today, rule, rule + floor' % ('light, DN', ' '.join('%16s' % n for n in ARMS)))
for tag in [t for t in sys.argv[1:] if t != 'next'] or ('jav1', 'weevil1', 'dfly0'):
    S = fold.opened(tag)
    out, _ = fold.fold(S, ARMS, stage.depth(S) | {'lead': stage.lead(S)})
    g = {n: fold.picture(v, 1) for n, v in out.items()}
    np.savez('G:/strehl-work/qf-pitfloor/stage/cost-%s.npz' % tag, x=S.x, y=S.y, **g)
    for p, (t, x, y, a, b, c, kind) in PLACES.items():
        if t == tag:
            q = np.s_[y - 2 * S.y - 3:y - 2 * S.y + 3, x - 2 * S.x - 3:x - 2 * S.x + 3]
            v = {n: float(u[q].mean()) for n, u in g.items()}
            print('%s %-14s %s   %d %d %d' % (kind, p, ' '.join('%8.0f (%.2f)' % (w, w / v['rule cf']) for w in v.values()), a, b, c), flush=True)
            # the thing against its surround: the light above says nothing if the surround is lifted with it
            f = np.s_[y - 2 * S.y - 10:y - 2 * S.y + 10, x - 2 * S.x - 10:x - 2 * S.x + 10]
            v = {n: float(u[q].mean() / np.percentile(u[f], 20)) - 1 for n, u in g.items()}
            print('%s %-14s %s   (over the surround: its 20 %% point in 20 x 20 px, less 1)' % (kind, '', ' '.join('%8.2f (%.2f)' % (w, w / v['rule cf']) for w in v.values())), flush=True)
