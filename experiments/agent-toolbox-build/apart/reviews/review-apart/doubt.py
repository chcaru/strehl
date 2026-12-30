"""One held-out question, asked of three searches: a tree's own, the same without some calls, and the same with calls more whose words nobody asks.
    doubt.py SCRIPTS [CALL-TO-LEAVE-OUT ...]"""
import sys
sys.path.insert(0, sys.argv[1])
import bench.asked                                                              # noqa: E402
import bench.help                                                               # noqa: E402
A, H = sys.modules['bench.asked'], sys.modules['bench.help']
Q = "there's a piece of fluff on the eye, get rid of it"
cards = [(name, f'{sentence}, {said}', little) for kind, name, sentence, said, little in H._cards() if kind != 'word']


def ask(what, cards, asked=None):
    found = A.Asked(cards, asked).ask(Q)
    how, _, best = A.read(found)
    print(f'{what}: {how}', [(round(p, 5), n) for p, n in best[:3]])


ask('as it is', cards)
text, out, keep = (A.HERE / 'asked.txt').read_text('utf-8'), [], True
for line in text.splitlines(True):
    keep = line.strip()[1:-1] not in sys.argv[2:] if line.startswith('[') else keep
    out += [line] if keep else []
if sys.argv[2:]:
    ask(f'without {" and ".join(sys.argv[2:])}', [c for c in cards if c[0] not in sys.argv[2:]], ''.join(out))
for n in (1, 2, 4, 8):
    ask(f'with {n} more, of words that nobody asks', [*cards, *((f'zz{k}', f'qq{k}a qq{k}b, qq{k}c qq{k}d', '') for k in range(n))])
