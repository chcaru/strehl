"""The owner's sheet, by the bench's `sheet`. The developed pictures are those of pictures.py, asked for again by name."""
from common import *
import pictures, folds
from bench import stack, develop, sheet
folds.quiet(); S = stack('cure3'); C = stack('chosen')
col = {"today's recipe": develop(C, {}, name='as-it-is'), 'the cure, glint limit 3': develop(S, {}, name='as-it-is'), 'near planes, on that cure': develop(pictures.laid('mine'), {}, name='mine', like=S), 'one sharp shot': develop(pictures.laid('shot'), {}, name='shot', like=S)}
six = [((4137, 4517), 'nearer'), ((3960, 4561), 'nearer'), ((3889, 5698), 'nearer'), ((3950, 3940), 'no difference seen'), ((4500, 4720), 'nearer'), ((4190, 5240), 'nearer')]
lot = [((3432, 5460), 'nearer'), ((4600, 1336), 'nearer'), ((2168, 3192), 'nearer'), ((2440, 5076), 'nearer'), ((3704, 4980), 'nearer'), ((4600, 3652), 'FARTHER'), ((4136, 5460), 'FARTHER'), ((3096, 3780), 'no difference seen'), ((3608, 5348), 'no difference seen')]
dark = lambda p: np.median(np.load(D / 'dev-shot.npz')[f'{p[0]}-{p[1]}'][32:128, 32:128, 1]) / 257 < 30
rows = [(f'Picked place {i}. Third column against second, blind: {v}', p, '2 stops brighter' if dark(p) else 'as it is', *(('full size',) if i in (3, 4) else ())) for i, (p, v) in enumerate(six, 1)] + [(f'Place by lot {i}. Third column against second, blind: {v}', p, '2 stops brighter' if dark(p) else 'as it is') for i, (p, v) in enumerate(lot, 1)]
foot = ('The green scarab. Pit floors folded only from the 9 to 18 planes near each floor, chosen by a rule, laid softly on the cure. The answer is NO: not worth doing over the animal. '
        'Of 40 places drawn by lot the author, judging blind at 4 times, saw 5 nearer to the sharp shot, 2 farther, 33 no different. Of 6 picked places (four picked because the cure does little there) 5 were nearer. '
        'The nine lot places here are all 7 that differed and 2 that did not, so they show more change than the lot does. Dark places stand 2 stops brighter, as they were judged. Nobody else has judged. '
        'Price: no seam seen; grain at the floors about the same as the cure. A single shot is grainier, and is sharp only at the floor. In the two full-size rows the sharp shot stands only in the middle 160 pixels; round it is the cure.')
s = sheet(sys.argv[1], col, rows, size=100, foot=foot); print(s)
from PIL import Image, ImageDraw, ImageFont
a = Image.open(sys.argv[1]).convert('RGB'); f = [ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', q) for q in (34, 23)]
T = ['The green scarab: can pit floors gain from only the shots near them?', 'No. Of 40 places drawn by lot, 5 came nearer to the sharp shot, 2 went farther, 33 looked the same.',
     'The author judged, blind, at 4 times. First stand 6 picked places, then 9 by lot: all 7 that differed, and 2 that did not.', 'Compare the third column with the second. Grain about the same, no seam seen.']
b = Image.new('RGB', (a.width, a.height + 190)); d = ImageDraw.Draw(b); b.paste(a, (0, 190))
for i, t in enumerate(T): d.text((8, 8 + (52 + 36 * (i - 1) if i else 0)), t, fill=(240, 240, 240), font=f[i > 0]); assert d.textlength(t, font=f[i > 0]) < 1210, t
b.save(sys.argv[1]); print(b.size)
