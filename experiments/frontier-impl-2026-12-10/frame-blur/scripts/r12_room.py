"""Lane frame-blur, round 12: the short band's room if night 2's N-stack (and the other furnace stack, and g) count as
still: per window length 8 to 15, the still side's most flagged members and the shaken side's fewest, and the room a
line at one in five, two in nine or one in four of the members would leave.

  python r12_room.py <members.json from r11_members.py>
"""
import json
import math
import sys

F = json.load(open(sys.argv[1]))
SHAKEN = ('F-on 1', 'F-on 2', 'n2', 'n3', 'n4')
for share, name in ((1 / 5, 'one in five'), (2 / 9, 'two in nine'), (1 / 4, 'one in four')):
    print('line: %s of the members' % name)
    for k in range(8, 16):
        st = max((sum(f[i:i + k]), t, i + 1) for t, f in F.items() if t not in SHAKEN for i in range(len(f) - k + 1))
        sh = min((sum(f[i:i + k]), t, i + 1) for t, f in F.items() if t in SHAKEN for i in range(len(f) - k + 1))
        line = math.ceil(share * 4 * k - 1e-9)
        print('  %2d planes: line %2d of %2d; still most %2d (%s from %d); shaken fewest %2d (%s from %d); '
              'room below %d, above %d' % (k, line, 4 * k, st[0], st[1], st[2], sh[0], sh[1], sh[2],
                                           line - st[0] - 1, sh[0] - line))
