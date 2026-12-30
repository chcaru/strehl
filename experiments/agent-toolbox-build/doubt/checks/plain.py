"""Two kinds of calls that share nothing with a question: nonsense from end to end, and plain sentences about something that nobody asks for,
which have the small words that every true call has. How far does each move the answers? On the first half of the ways of asking.

    python plain.py         1, 5, 10, 20 and 40 calls laid into each form
"""
import numpy as np

import weigh as G
from common import A, nonsense

one = np.flatnonzero(G.half == 0)[::6]
whole, _ = G.ready(G.FORMS, G.base, np.flatnonzero(G.half == 0))
word = nonsense(G.search('today', 0, G.base), [w for w, _ in G.ways], 5)


def laid(many, plain):
    small = 'how do I {} the {}|what is the {} of my {}|where can I see a {} and its {}|is there a {} in this {}|show me the {} without {}|why does the {} look {}'.split('|')
    line = lambda k: small[k % len(small)].format(word(), word()) if plain else ' '.join(word() for _ in range(6))
    return [(f'zz{k}q', ', '.join(line(n) for n in range(12)), ' '.join(word() for _ in range(20))) for k in range(many)]


more = {plain: laid(40, plain) for plain in (False, True)}
print(f'{len(one)} ways asked. Form: for 1, 5, 10, 20, 40 calls: mean move of the chance / furthest / voices changed')
for name, (kind, number, _, by) in G.FORMS.items():
    if name not in ('today', '82', '1000', 'spoken'):
        continue
    w, lead = whole[name]
    said = {}
    for plain in (False, True):
        for many in (0, 1, 5, 10, 20, 40):
            asker = G.search(kind, number, G.base + more[plain][:many])
            got = G.answers(asker, G.signs(asker, one), w)
            said[plain, many] = got[1], G.voice(got, by, lead)
        was = said[plain, 0]
        print(f'{name:15} {"plain   " if plain else "nonsense"} ' + ' | '.join(
            f'{np.abs(said[plain, m][0] - was[0]).mean():.4f} {np.abs(said[plain, m][0] - was[0]).max():.3f} {(said[plain, m][1] != was[1]).sum():3}' for m in (1, 5, 10, 20, 40)), flush=True)
