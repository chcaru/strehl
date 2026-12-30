"""Six places for the picture's owner, one upright PNG each.   WALK=walk-lots python -B owner.py FOLDER

The finished file and its two sharp shots, 200 px a side, each px a px, through one display; below them the same three at three times, each px a square of three. Ticks outside the pictures, nothing painted into them.
The words are what two fresh readers said, each by himself."""
import sys

from PIL import Image, ImageDraw, ImageFont

import steps as s
import try_one as one
from cards import codes8
from lots import W, X, Y, np
from steps import plane, shown, through

N, Z, GAP, INK, GREY = 200, 3, 12, (235, 235, 235), (40, 40, 40)
PLACES = [
    ('1-blocks', 'one', 4063, 4799, (143, 144), 'Both saw a square olive patch. One calls its edges sharp, the other straight. Neither shot has it.'),
    ('2-ribs', 'one', 4108, 4590, (141, 142), 'Both saw olive-yellow marks: a striped blot to one, slanting flecks to the other. Neither shot has them.'),
    ('3-strokes', 'two', 2230, 2998, None, 'Both saw slanting olive strokes on the red skin. Neither shot has them.'),
    ('4-specks', 'two', 2209, 3070, None, 'Both saw smooth olive-brown skin. The small yellow specks of both shots are gone.'),
    ('5-slab', 'two', 2317, 2384, None, 'Both saw the yellow patch between the ticks reach further to the right, and smooth there. In both shots it ends earlier.'),
    ('6-beads', 'one', 4396, 4188, None, 'Both saw smooth olive skin. The yellow beads or specks of both shots are gone.')]
NOTE = 'Look between the ticks. They stand 28 px apart; the picture is 6,698 px wide. A shot is one plane of the stack, sharp here, through the same finish but without its last sharpening and its glint layer. More grain and pink or blue dots in the shots, and a slightly more olive tone in the finished picture, are everywhere and are not meant.'
SQUARE = {'3-strokes': 4, '4-specks': 4, '5-slab': 5, '6-beads': 11}             # whose own pair of line 3e


def font(size):
    try:
        return ImageFont.truetype('arial.ttf', size)
    except OSError:
        return ImageFont.load_default(size)


def broken(d, text, f, wide):
    out = ['']
    for w in text.split():
        t = f'{out[-1]} {w}'.strip()
        out[-1:] = [t] if d.textlength(t, f) <= wide else [out[-1], w]
    return out


def main(to):
    import json
    to = W.pathlib.Path(to)
    to.mkdir(parents=True, exist_ok=True)
    pairs = {k: json.loads((W.pathlib.Path('G:/strehl-work/qf-n7/local/many.json')).read_text('utf-8'))['places'][v]['pair'] for k, v in SQUARE.items()}
    told = ['File: green-scarab-a2-no-grid-mended-r2.tif, sha256 dd0e1de181bd, 6,698 px wide and 9,143 high. x, y are px of that file. Each square is 200 px a side, once px for px and once at three times (each px a square of 3 x 3).',
            'A "shot" is one plane of the stack, sharp at the place, through the same finish as the file but for the glint layer and the restoration.', '']
    wide = 3 * N + 4 * GAP
    for name, window, x, y, pair, words in PLACES:
        pair = pair or pairs[name]
        b = one.box_of(x - X, y - Y, N)
        three = [('Finished', shown(b)), *((f'Shot {p}', through(plane(window, b, p), b)) for p in pair)]
        if any(v.shape != (N, N, 3) for _, v in three):
            sys.exit(f'{name}: a square goes over the rim of the window {[v.shape for _, v in three]}')
        f, g = font(28), font(24)
        ruled = ImageDraw.Draw(Image.new('RGB', (1, 1)))
        lines = [*broken(ruled, words, g, wide - 2 * GAP), None, *broken(ruled, NOTE, g, wide - 2 * GAP)]
        top = 58 + sum(12 if t is None else 31 for t in lines) + 46
        page = Image.new('RGB', (wide, top + N + 52 + 3 * (N * Z + 50)), GREY)
        d = ImageDraw.Draw(page)
        d.text((GAP, 10), f'Green scarab, place {name[0]}: {x}, {y}', INK, f)
        y0 = 52
        for t in lines:
            if t:
                d.text((GAP, y0), t, INK, g)
            y0 += 31 if t else 12
        for k, (t, v) in enumerate(three):
            at = GAP + k * (N + GAP)
            d.text((at, top - 32), t, INK, g)
            page.paste(Image.fromarray(codes8(v)), (at, top))
            for q in (at + N // 2 - 14, at + N // 2 + 14):
                d.line((q, top + N + 2, q, top + N + 8), INK)
            for q in (top + N // 2 - 14, top + N // 2 + 14):                    # and at the left of each, for its height
                d.line((at - 8, q, at - 2, q), INK)
        top += N + 52
        left = (wide - N * Z) // 2
        for t, v in three:
            d.text((left, top - 32), f'{t}, at three times', INK, g)
            page.paste(Image.fromarray(np.repeat(np.repeat(codes8(v), Z, 0), Z, 1)), (left, top))
            for q in (-14 * Z, 14 * Z):                                         # the thing lies between the ticks, in the middle
                m = N * Z // 2 + q
                d.line((left + m, top + N * Z + 1, left + m, top + N * Z + 8), INK, 2)
                d.line((left - 9, top + m, left - 2, top + m), INK, 2)
                d.line((left + N * Z + 1, top + m, left + N * Z + 8, top + m), INK, 2)
            top += N * Z + 50
        page.save(to / f'{name}.png')
        told.append(f'{name}.png  {page.size[0]} x {page.size[1]} px. Square from {x - N // 2}, {y - N // 2} to {x + N // 2 - 1}, {y + N // 2 - 1}; the thing at {x}, {y}; shots: planes {pair[0]} and {pair[1]} of window {window}. {words}')
        print(told[-1], flush=True)
    (to / 'origins.txt').write_text('\n'.join(told) + '\n', 'utf-8', newline='\n')


main(sys.argv[1])
