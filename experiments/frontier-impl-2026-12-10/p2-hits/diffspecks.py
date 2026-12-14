"""Lane p2-hits: specks of two arms' exports, matched by place (within 2 px): per class, before, after, gone, new.

    python -I diffspecks.py <arm off> <arm on> [D=8]
"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import specks  # noqa: E402

a_arm, b_arm = sys.argv[1], sys.argv[2]
kv = dict(s.split('=', 1) for s in sys.argv[3:] if '=' in s)
D = float(kv.get('D', 8))
A = specks.find(specks.load(a_arm), D)
B = specks.find(specks.load(b_arm), D)


def near(s, L):
    return any(abs(t[0] - s[0]) <= 2 and abs(t[1] - s[1]) <= 2 for t in L)


for cls in ('ground', 'dark', 'lit'):
    a = [s for s in A if s[5] == cls]
    b = [s for s in B if s[5] == cls]
    gone = [s for s in a if not near(s, B)]
    new = [s for s in b if not near(s, A)]
    print('%s -> %s %-6s: %d -> %d, gone %d, new %d' % (a_arm, b_arm, cls, len(a), len(b), len(gone), len(new)))
    if cls != 'lit':
        for s in sorted(gone, key=lambda s: -s[4])[:12]:
            print('    gone (%d, %d) %s +%.1f codes' % (s[1], s[0], s[3], s[4]))
        for s in sorted(new, key=lambda s: -s[4])[:6]:
            print('    new  (%d, %d) %s +%.1f codes' % (s[1], s[0], s[3], s[4]))
print('ground specks kept in %s:' % b_arm, ', '.join('(%d, %d) %s +%.1f' % (s[1], s[0], s[3], s[4]) for s in B if s[5] == 'ground'))
