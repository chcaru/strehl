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
    Planned('stack', 'Open a photograph', 'P1 and S2',
            'Opens a photograph by its name and prints what was done to it, by whom.',
            'open, begin, start, photograph, folder, capture, history, who did what, yesterday, last night, take '
            'over, steps so far, two lights, several captures together, combine passes, scale, micrometres',
            ('`stack(name)', 'several captures', '`S.scale`')),
    Planned('look', 'See', 'P1',
            'Shows places or the whole at full size, any number of versions side by side.',
            'see, show, view, zoom, enlarge, full size, crop, compare, beside, side by side, difference, what '
            'changed, what moved, shadows, too dark to see, hunt, check, inspect finished '
            'picture, missed faults, big, bigger, close up, as large as it gets, eye', ('`look`',),
            ("an array [i, j, 3], as `w.planes[k]` or `fold(w).light`: `from PIL import Image; v = "
             "numpy.sqrt(numpy.clip(a / numpy.percentile(a, 99), 0, 1)); Image.fromarray((v * 255).astype("
             "'uint8')).save('place.png')`, then open place.png. Lay several beside each other with "
             "numpy.hstack first, so that all stand under one light. Dark skin: divide by a smaller number",)),
    Planned('renders', 'See', 'P1',
            'Lists every render of a stack, with what each was made from.',
            'file, files, best master, newest, which version, versions of the merge, how was it made, made with, '
            'switches, settings used, old render, tiff', ('`renders`',)),
    Planned('lost', 'See', 'S1',
            'Lays the sharpest shot beside the master at one place: caught, or lost later?',
            'sharp, was it sharp, never sharp, soft, blurred, blurry, out of focus, missed focus, missing detail, '
            'gone, claw, hairs vanished, in the shots, caught, catch, captured, did the camera', ('`lost`',)),
    Planned('field', 'Take and give', 'P1, S1 to S6',
            'Hands out any array of any step, and takes yours back in at the same door.',
            'array, raw numbers, depth, depth map, height, mask, outline, part, name a part, measurement, '
            'numpy, own program, external program, shots, planes, weights', ("`field(", 'a mask')),
    Planned('develop', 'Change the picture', 'P1',
            "Makes the picture from a master as Strehl's Develop does, and writes the file.",
            'export, write, file, tiff, jpeg, hdr, print, sliders, brightness, brighter, darker, contrast, tone, '
            'curve, exposure, colour, plain picture, finished, far too dark, lift the shadows', ('`develop(',)),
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
    Planned('peek', 'The stage', 'M1',
            'Reads a few single shots before the long capture: frame, light, depth, dust.',
            'test shot, first, long capture, exposure, too bright, clipped, first and last plane, how many planes, '
            'cut off, inside the frame, light on every edge, crumbs, set up, pinned, stage', (),
            ('take five single shots from the nearest point to the farthest, and look at each at full size: what '
             'touches the frame, which edge has no light on it, what is burnt, which crumb a brush can still take. '
             'The first and the last plane are the ones where nothing is sharp yet, and nothing any more',)),
    Planned('ask', 'The stage', 'M1',
            'Asks a person or the rig for something: a brush, a card, another shot.',
            'shoot again, reshoot, retake, new shot, another light, white card, brush, request, question, take off '
            'the pin, unpin, put away, still missing, mend on the stage', ('`ask`',)),
    Planned('keep', 'Keep', 'P2',
            'Gives a version a name, holds a place against later steps, or sets a limit.',
            'save, name, version, snapshot, bookmark, protect, hold, lock, leave alone, do not touch, forbid, limit',
            ('`keep`',)),
    Planned('undo', 'Keep', 'P2',
            'Takes back a step: your last, a named one, or all that one author did.',
            'take back, revert, reverse, go back, restore, wrong step, mistake, agent did yesterday, nothing of mine',
            (),
            ("a change in the desktop: Ctrl Z there, whichever pane made it, and Ctrl Shift Z brings it back. That "
             "works as long as its window is open", 'anything else, so a step of an agent, of yesterday, or after '
             'the window was closed: today there is no way back. Only what was saved under a new name beforehand '
             'is still there, so save so, and keep a text file of what you did')),
    Planned('offer', 'Keep', 'P1 and M1',
            'Puts versions before the person in one frame, and keeps the answer.',
            'choose, choice, pick, prefer, favourite, which is best, decide, vote, show him, send, telephone, blind '
            'test, versions', ('`keep`',)),
]
