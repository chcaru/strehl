"""qf-specks: shots, shutter and the hits to expect over 129 DN in the whole sensor, from night 11's rate on dark ground
(0.30 in an 8 s shot), beside what the final rule took on its first look."""
import re
import sys
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import sp
D = 'D:/StrehlCaptures/stack-'
for n, t in (('night11', 'night11'), ('weevil', 'weevil'), ('scarab', 'scarab'), ('dragonfly', 'dragonfly'), ('gold-scarab', 'gold-scarab'),
             (D + '1796555766941-2293', 'ladder'), (D + '1796590004308-2293', 'nh'), (D + '1796648455445-2293', 'moth')):
    B = sp.base(sp.STACKS.get(n, n))
    s = [g['shutter'] for g in B.values()]
    q = re.search(r'took (\d+) sites, (\d+)', open('tables/judge-%s.txt' % t).read())
    print('%-12s %3d planes, base shutter %s s, light collected %6.0f s, expected %5.1f, taken on the first look %d' % (
        t, len(s), sorted(set(round(v, 4) for v in s)), 4 * sum(s), .30 / 8 * 4 * sum(s), int(q[1]) - int(q[2])))
