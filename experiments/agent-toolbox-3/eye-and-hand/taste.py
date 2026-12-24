"""Does an agent's preference between two versions of a picture survive swapping them? Blind.

    python taste.py make STACK OUT_FOLDER       24 trials, six sheets; the key goes to OUT_FOLDER/key.json, unread until the answers are written
    python taste.py score OUT_FOLDER "LRS..."   24 letters: L left is better, R right, S no difference seen

Ten pairs (five handles, a small and a large step from one base), each shown twice with the sides swapped, and four pairs that are
equal. The order is random."""
import json
import os
import random
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kit1'))


def make(stack, out):
    import hand
    p = hand.open_stack(stack)
    b = p.detail(60, 1.2).develop(exposure=1.4)
    H = {'exposure .25': b.develop(exposure=1.65), 'exposure 1': b.develop(exposure=2.4),
         'contrast .1': b.develop(contrast=1.2), 'contrast .4': b.develop(contrast=1.5),
         'detail60 x1.15': b.detail(60, 1.15), 'detail60 x1.8': b.detail(60, 1.8),
         'colour x1.08': b.colour(1.08), 'colour x1.35': b.colour(1.35),
         'lamp .3': b.lamp(135, 45, .3), 'lamp 1.2': b.lamp(135, 45, 1.2)}
    im = lambda q: q._view((1800, 300, 6700, 4900), None, (700, 512))[0].rotate(90, expand=True)       # noqa: E731
    base, V = im(b), {n: im(q) for n, q in H.items()}
    T = [(n, s) for n in V for s in (0, 1)] + [('equal', 0)] * 4
    random.SystemRandom().shuffle(T)
    os.makedirs(out, exist_ok=True)
    w, h = base.size
    for i in range(0, len(T), 4):
        S = Image.new('RGB', (4 * (2 * w + 6) // 2 + 40, 2 * (h + 24)), (60, 60, 60))
        d = ImageDraw.Draw(S)
        for j, (n, s) in enumerate(T[i:i + 4]):
            x, y = (j % 2) * (2 * w + 30), (j // 2) * (h + 24)
            a, c = base, V.get(n, base)
            S.paste(c if s else a, (x, y + 20))
            S.paste(a if s else c, (x + w + 4, y + 20))
            d.text((x + 4, y + 4), 'trial %d: L | R' % (i + j + 1), (255, 255, 255))
        S.save(os.path.join(out, 'sheet%d.png' % (i // 4 + 1)))
    json.dump(T, open(os.path.join(out, 'key.json'), 'w'))
    print('six sheets written, sides of one picture %d x %d' % (w, h))


def score(out, a):
    T = json.load(open(os.path.join(out, 'key.json')))
    a = [c for c in a.upper() if c in 'LRS']
    assert len(a) == len(T)
    r = {}
    for (n, s), c in zip(T, a):
        r.setdefault(n, []).append('same' if c == 'S' else ('changed' if (c == 'R') != bool(s) else 'base') if n != 'equal' else c)
    for n in sorted(r):
        print('%-16s %-24s %s' % (n, ' / '.join(r[n]), '' if n == 'equal' else 'agrees' if r[n][0] == r[n][1] else 'DISAGREES'))
    json.dump(dict(key=T, answers=''.join(a), result=r), open(os.path.join(out, 'result.json'), 'w'), indent=1)


if __name__ == '__main__':
    (make if sys.argv[1] == 'make' else score)(*sys.argv[2:])
