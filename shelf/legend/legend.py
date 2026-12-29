"""A scale bar with its length in words, in the corner of a picture. The scale has to be told; without one nothing is drawn.

    got = legend(light, um_per_px=1.37)
    got = legend(light, um_per_px=1.37, words='wing case, seen from above')
    got['light'], got['marks'], got['bar px'], got['bar']

From compose.py of the Cyphogastra's plate. The bar is a round number of micrometres or millimetres near a fifth of the width. S.scale of the
bench, or scale(S), says how many micrometres a pixel of a photograph has; a picture that was made smaller has more. On a page,
compose(S, name).bar draws one that knows its own scale.
"""
import math

import numpy as np


def legend(light, um_per_px=None, words='', corner='lower left', share=.2, ink=.8):
    """`um_per_px`: micrometres a pixel of this very picture. `words`: a line over the bar. `corner`: 'lower left' or 'lower right'. `share`: about how
    much of the width the bar takes. `ink`: its light, as a share of the bright parts."""
    from PIL import Image, ImageDraw, ImageFont
    if not um_per_px or not um_per_px > 0:
        raise ValueError('legend asks for the scale, um_per_px=: micrometres a pixel of this picture. Without it a bar would be a guess')
    light = np.asarray(light, np.float32)
    h, w = light.shape[:2]
    want = share * w * um_per_px
    ten = 10. ** math.floor(math.log10(want))
    um = max((k * ten for k in (1, 2, 5) if k * ten <= want), default=ten)
    long = um / um_per_px
    said = f'{um / 1000:g} mm' if um >= 1000 else f'{um:g} \N{MICRO SIGN}m'
    size = max(h // 40, 12)
    face, im = ImageFont.load_default(size), Image.new('L', (w, h), 0)
    pen, m, thick = ImageDraw.Draw(im), max(h // 30, 10), max(h // 200, 2)
    x0 = m if corner == 'lower left' else w - m - int(round(long))
    x1 = x0 + int(round(long)) - 1
    pen.rectangle([x0, h - m - thick, x1, h - m - 1], fill=255)
    line = h - m - thick - 4 - size
    for text in (said, words):
        if text:
            wide = pen.textlength(text, font=face)
            pen.text((x0 if corner == 'lower left' else w - m - wide, line - size // 4), text, fill=255, font=face)
            line -= int(1.4 * size)
    marks = np.asarray(im, np.float32) / 255
    to = ink * max(float(np.percentile(light, 99)), 1e-6)
    return {'light': np.where(marks[..., None] > 0, light + (to - light) * marks[..., None], light).astype(np.float32), 'marks': marks,
            'bar px': x1 - x0 + 1, 'bar': said, 'um': um}


def small():
    """The bar is right to a pixel for each of five scales, what is outside the marks stays, and without a scale it refuses."""
    light = np.random.default_rng(2).uniform(.01, .1, (400, 600, 3)).astype(np.float32)
    for scale in (.31, 1.37, 2., 7.9, 44.):
        got = legend(light, um_per_px=scale, words='a wing')
        row = got['marks'][400 - max(400 // 30, 10) - 1] == 1
        assert abs(row.sum() - got['um'] / scale) <= 1 and row.sum() == got['bar px'] and row[np.argmax(row):][:row.sum()].all()
        assert (got['light'][got['marks'] == 0] == light[got['marks'] == 0]).all()
        assert 30 < got['bar px'] <= 121
    try:
        legend(light)
    except ValueError:
        return
    raise AssertionError('it drew a bar without a scale')


def harm():
    """A picture that was made half as large, with the scale of the large one: the bar says twice the truth, and nothing shows it."""
    light = np.full((400, 600, 3), .05, np.float32)
    assert legend(light[::2, ::2], um_per_px=1.)['um'] / legend(light[::2, ::2], um_per_px=1.)['bar px'] == 1       # and it should be 2
