"""The calls of the accepted design that are not built. The one screen names them in one line, the
search finds them, and each has a page that says how it goes by hand. Whoever builds one takes its line
out: its own page is then the only text. What to type until then is read from
docs/proposals/agent-toolbox-4/tonight.md, the rows that begin as given.
"""
from typing import NamedTuple


class Planned(NamedTuple):
    name: str
    group: str
    step: str           # of section 15 of the design
    sentence: str
    asked: str          # what people type who do not know the call
    tonight: tuple = ()
    hand: tuple = ()    # the way by hand, where that page has none


PLANNED = [
    Planned('layer', 'Change the picture', 'P2',
            'Puts your own light, mask or code into Develop as one step that can be switched off.',
            'effect, own code, deeper, darker skin, mirrors, metal, shiny, pale, burnt, highlights, glow, black '
            'ground, background, dodge, burn, brush, even light, only this part, two lights mixed, blend',
            ('`layer`', '`ground`', 'several captures')),
    Planned('retouch', 'Change the picture', 'P4',
            'Covers a crumb, completes or straightens a part, and marks what was drawn or moved.',
            'crumb, dust, speck, fibre, dirt, clean, cover, remove, heal, clone, spot, blemish, missing leg, broken, '
            'torn, foot, complete, repair, straighten, crooked, pose, bend, symmetry, symmetrical, mirror a leg, '
            'fluff, lint, thread, a hair lying across, get rid of, antenna, take off, prove nothing else changed',
            ('a part',),
            ("a crumb: Develop's healing brush in the desktop. Or in numpy: skin copied from beside it, laid in "
             'with a soft mask, with the grain of the place. Keep the mask, write a new file, and prove the rest: '
             'numpy.array_equal(after[mask == 0], before[mask == 0])',
             'lay.py, that the next row names, lies on main too: experiments/agent-toolbox-4/synthetic/lay.py')),
    Planned('compose', 'Change the picture', 'P5 to P7',
            'Lays pictures, words, lines and drawings on a page: a plate, a separation, a film.',
            'plate, label, labels, name the parts, legend, scale bar, size, how big, how large, millimetres, '
            'pointer, arrow, text, title, caption, write on it, draw, outline, poster, book, pdf, page, exploded, animation, a film through the focus, film, movie, video, turn, '
            'rotate, spin, interactive, telephone, web', ('`compose`', '`S.scale`'),
            ('the scripts that the next row names lie on main too: experiments/agent-toolbox-4/compose/',)),
    Planned('keep', 'Keep', 'P2',
            'Gives a version a name, holds a place against later steps, or sets a limit.',
            'save, name, version, snapshot, bookmark, protect, hold, lock, leave alone, do not touch, forbid, limit',
            ('`keep`',)),
    Planned('undo', 'Keep', 'P2',
            'Takes back a step: your last, a named one, or all that one author did.',
            'take back, revert, reverse, go back, restore, wrong step, mistake, agent did yesterday, nothing of mine, '
            'who changed what, since yesterday, changed my mind, how it was, log, history, record of what was done',
            (),
            ("a change in the desktop: Ctrl Z there, whichever pane made it, and Ctrl Shift Z brings it back. That "
             "works as long as its window is open", 'anything else, so a step of an agent, of yesterday, or after '
             'the window was closed: today there is no way back. Only what was saved under a new name beforehand '
             'is still there, so save so, and keep a text file of what you did')),
]
