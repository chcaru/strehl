"""lost: one place in the sharpest shots, or in the planes of a window, and in the master, side by side."""
import json
import pathlib
import shutil
import tempfile

import numpy as np

from . import RENDER, Window, _environment, _program, _run, _upright, closed
from .detail import band, blur, expected, green, noise_left, picture, sample, save_png, steady, white_left
from .help import call

ANSWERS = ('in both', 'in the shots only', 'in neither', 'in the master only', 'not still')
SEEN = 5.0                      # detail stands this many spreads of its own noise over the noise
SHARE = 0.15                    # and is at least this share of it
PLACED = 0.3                    # the same for a placed plane, which has less noise that is known less well
KEPT = 0.5                      # the master holds the detail when it has half its strength
ALIKE = 0.3                     # and shows something else when it agrees less than this
HOLE = 0.3                      # a spot inside the place is lost where the master has less than this of it
STILL = 0.7                     # shots beside the sharpest agree this well where nothing moved
RIM = 48                        # pixels read round the place, for the blurs and a finished master's brightness


@call
def lost(where, at, *, size=None, most=20, plane=None, shots=None, stack=None, master=None, map=None, switches=None, turn=None,
         program=None):
    """Lays the sharpest shot beside the master, or names all places that lost detail.

    When: This claw is soft in the picture. Was it ever sharp, or must I shoot it again? Or: where does the merge lack what the shots hold?
    Changes: nothing of the photograph. The shots are read, never written. at='grid' keeps what the planes draw in BENCH_STORE, folder readings: delete it when you like, and the next
        call reads the planes again. `.save('file.png')` and `.sheet('file.png')` write a file, and refuse a name that is taken. It never asks.
    Group: See
    Asked as: sharp, was it sharp, never sharp, soft, blurred, blurry, out of focus, missed focus, missing
        detail, gone, claw, hairs vanished, in the shots, caught, catch, captured, did the camera,
        shoot it again, torn glint, broken glint, a hole in a glint, a piece missing, not in the picture, loses most, where
        are hairs missing, where are hairs of the shots missing, a sheet of the lost places before and after, which places lost detail, all places, many places at once, a grid, list of lost places
    Arguments:
        where (a window or a stack's folder): with a window, the master is the merge that it kept.
            A window of single shots needs master= and the shots.
        at (x, y in pixels of the upright, full-size picture, or 'grid'): the middle of the place. 'grid' asks all of an opened window: it takes size= and
            master= and most= only, reads the placed planes, and gives places.
        most (a number, or None): with 'grid', how many places are named, the worst first, 20 without it. None names all.
        size (pixels a side): the place that is compared, 200 without it. Small enough to hold one surface. With 'grid' the side of a cell, 16 without it.
        plane (a plane of the stack): reckons the answer from this one, as a window's .numbers count them. Without it from the
            plane with the most fine detail, which beside something bright may be the blurred rim of a glint: go through
            w.planes, or along(...), find the plane that shows the skin, and name it. A blurred plane that you name
            reads IN THE SHOTS ONLY as well: that a plane is the sharp one, your eye must say.
        shots (yes or no): yes without it, and no for a stack from arrays, which has none. False asks the window alone, where the shots are not at hand: its placed planes
            stand in for them, and no engine runs. It takes at, size, plane= and master= only.
        stack (a folder): the shots, for a window that was opened by its folder.
        master (a float TIFF as it lies on disk): needed for a folder. With a window it takes the
            place of the merge, so that the restoration is judged too. With 'grid' it is a merge instead: what fold gave, or light over the place.
        map (the warp map of that render): needed for a folder, and for a window that kept none.
        switches (engine switches, {name: value}): added to the window's, or to what the desktop renders with, and
            refused where window refuses them.
            A folder of one shot a plane needs {'STREHL_PIXEL_SHIFT': 'off'}.
        turn (quarter turns to the left): that stand the file upright. A window knows its own; else 1.
        program (a built strehl): reads the shots. A window has one; else BENCH_PROGRAM.
    Example:
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['mirror'], size=128, store=m.store)
        found = lost(w, m.places['mirror'], size=96)
        print(found)
        many = lost(w, at='grid')                        # the whole window: its worst twenty places
        print(many)                                      # look at each. fold(w, inside=many.only(0, 3)) mends those two
        found.light                                      # shot before, sharpest shot, shot after, master
    Gives: an answer that prints itself. `.answer` is one of: in both, in the shots only, in neither,
        in the master only, not still. `.kept` is how much of the shot's fine detail the master has, 1
        for all; `.agree` how alike the two are, 1 for the same; `.control` the same for a blurred
        shot. `.sharp` lists every plane where its detail has a hill: two may be two surfaces, or one is the
        blurred rim of a glint. `.read` says what was looked at, the shots or the placed planes.
        `.unplaced` lists planes that could not be placed and were not looked at, None where only the window was asked.
        `.holes` lists the spots of 24 pixels that the master may have lost, (x, y, plane, share it has), the
        worst first: a large place can read "in both" and still hold one.
        `.arrays` holds the shot, its neighbours and the master; `.save('file.png')` draws them.
        With at='grid': the worst twenty places, `.places`, each with .x, .y, .r (pixels to each side), .plane (the sharp one there), .kept (how much of its drawing the
        merge holds, under a half) and .strength (how strongly the lost part is drawn, in spreads of the noise). The strongest come first, crisp drawing
        before soft, none within 40 px of a worse one. `.all` has every place, the soft ones last. fold(w, inside=it.only(0, 3)) mends the ones that you looked
        at and chose. .doubt is "a disc's rim" where a place has next to no finest detail, else '': it is named only with most=None, and to mend it is mostly wrong. .cut says
        at which sides something goes on past the edge that the mend would have, 'left 21 %' of the light there: the worst places of a smear say it nearly all. `.cells` has each lost cell, `.map` and `.save('file.png')` show them.
        .sheet('file.png', after=fold(w, inside=these)) draws the named places: the sharp plane, the merge, the mend, and the edge of the part on it; without after= what there is to mend.
        The measure is that of drawing, in small cells that lie four times over: what two planes that follow each other share, over 3 times the
        noise, and gone 10 planes before and behind.
    Costs: one shot of every plane is decoded, four at a time; with shots=False every plane of the window is read
        once. No card. at='grid' reads the planes the first time that a window is asked, and keeps some 50 bytes for each pixel: every other merge of it, also in
        a later program, is asked without them.
    Cannot: be sure of the plane beside a glint, nor of the answer, which is reckoned from that plane: a false
        "in the shots only" can turn to "in both" with the right planes. Draw it and look. Nor see a blur of
        a plane or two (look at the neighbours), nor tell a mirror's blurred rim from detail: a spot of `.holes`
        beside something bright wants your eye. Planes that could not be placed it does not look at, and says
        so; with shots=False it cannot, for a window does not know them. A flat surface has no detail to lose
        and reads "in neither". With shots=False it cannot see what was lost before the merge, where the shots
        were put together and laid on each other: the answers then speak of the placed planes, and print says
        so. Why the merge lost it, w.why(x, y) tells.
        With at='grid' it names what is no loss too, and TO MEND THAT DOES HARM: at 19 of 30 places that it had named falsely the mend laid a blurred disc over a sharp
        glint, and the picture was worse. Of 50 places by lot of its whole list 38 were real. In the order of the first form only 2 of the worst twenty were; now a
        disc, which has next to no detail of a pixel or two, stands last and is called doubtful. A soft wide hair stands there with it, in `.all`: of twelve such places that were
        mended on purpose, six were good mends by eye. Of ten discs that a hand refused on one beetle it calls nine so; the tenth had detail in it. It asks for drawing in green
        alone, so a thing that only red or blue shows is not found: fallen asks each colour by itself, between two pictures.
        A lost hair is weaker than a torn glint and stands far down in `.all`, so ask near it, x and y its place: [p for p in it.all if (p.x - x)**2 + (p.y - y)**2 < 150**2][:20]
        held 20 of 22 lines that were wiped on a wing, and the worst twenty held 2.
        It cannot tell a fault from the edge of a wing over a body, where two depths stand in one cell and the merge rightly shows one; nor from the rim of a
        glint, which sweeps through a cell and passes for drawing. So look at each before you mend it. It judges nothing within 500 px of a cut edge, and
        sees no hair so faint that a cell of it stands under 3 times the noise. Of two depths in one cell it asks after the one that is drawn more strongly. Search the whole picture: it asks one window, and a folder it refuses.
    Not yet:
        stops: `.save('file.png', stops=5)` lifts the four sides alike.
    Near: window, why, along, fold, look, drawing, texture
    """
    w = where if isinstance(where, Window) else None
    if isinstance(at, str):
        named = [n for n, v in dict(plane=plane, stack=stack, map=map, switches=switches, turn=turn, program=program).items() if v is not None]
        if at != 'grid' or w is None or named:
            raise ValueError(f'at={at!r}: at is one place, x, y, or \'grid\', which asks all of an opened window' + (
                f' and takes no {", ".join(n + "=" for n in named)}' if named else ''))
        if most is not None and (isinstance(most, bool) or not isinstance(most, (int, np.integer)) or most < 1):
            raise ValueError(f'most={most!r} is how many places are named, from 1 on, or None for all')
        if shots is not None and not shots:
            raise ValueError('at=\'grid\' reads the placed planes and never the shots: leave shots= out')
        from .grid import CELL, Grid
        cell = CELL if size is None else int(size)
        if cell < 12 or cell % 2:
            raise ValueError(f'size={size}: with at=\'grid\' it is the side of a cell, an even number of pixels from 12 on')
        return Grid(w, w.whole if master is None else master, cell, most, keep=True)
    if most != 20:
        raise ValueError('most= is how many places at=\'grid\' names, and this asks one place')
    if master is not None and not isinstance(master, (str, pathlib.PurePath)):
        raise ValueError('master= is a file, a float TIFF, for one place; a merge is taken with at=\'grid\' alone')
    size = 200 if size is None else size
    if w is None and (master is None or map is None):
        raise ValueError('lost needs master= and map= for a folder, or a window: window(stack, at=...)')
    if shots is None:
        shots = not (w is not None and getattr(w, 'marks', ()) and stack is None)
    if not shots:
        named = [n for n, v in dict(stack=stack, map=map, switches=switches, turn=turn, program=program).items()
                 if v is not None]
        if w is None or named:
            raise ValueError('shots=False asks an opened window and nothing else'
                             + (', not a folder' if w is None else f': leave out {", ".join(n + "=" for n in named)}'))
    else:
        if w is not None and getattr(w, 'marks', ()):
            raise ValueError(f'this stack has no shots: {w.marks[0]}. Leave shots= and stack= out, and its planes are asked')
        stack = pathlib.Path(stack or (w.stack if w else where) or 'none given')
        if not stack.is_dir():
            raise FileNotFoundError(f'{stack}: name the folder of the shots, stack=...'
                                    + (', or ask the window alone, shots=False' if w else ''))
    closed.switches(switches)
    turn = (w.turn if w else 1) if turn is None else turn % 4
    x, y = (int(round(v)) for v in at)
    size = 2 * (int(size) // 2)
    whole = None if master is None else _opened(master)
    full = w._size if w else whole.shape[1::-1]         # as the file lies
    full = full[::-1] if turn % 2 else full
    corner = [x - size // 2, y - size // 2]
    if size < 16 or min(corner) < 0 or corner[0] + size > full[0] or corner[1] + size > full[1]:
        raise ValueError(f'a place of {size} pixels round {x}, {y} is not inside the picture, {full[0]} x {full[1]}, '
                         'or is smaller than 16')
    # The place and its rim, as far as the picture goes; `inner` is the place in it.
    least = [max(c - RIM, 0) for c in corner]
    most = [min(c + size + RIM, n) for c, n in zip(corner, full)]
    place = (*least, most[0] - least[0], most[1] - least[1])
    inner = np.s_[corner[1] - least[1]:corner[1] - least[1] + size, corner[0] - least[0]:corner[0] - least[0] + size]
    if master is None or not shots:
        wide = w.wide
        i, j = (int(v) for v in (least[1] - wide.where(0, 0)[1], least[0] - wide.where(0, 0)[0]))
        if i < 0 or j < 0 or i + place[3] > wide.shape[0] or j + place[2] > wide.shape[1]:
            raise ValueError(f'the place reaches outside the window, which was opened round '
                             f'{w.where(w.shape[0] // 2, w.shape[1] // 2)}: open one there, or take size=')
        cut = np.s_[i:i + place[3], j:j + place[2]]
        if len(w.about['sites']) == 4:                  # one shot a plane: planes and merge are mosaics
            raise ValueError('this window holds one colour a pixel: give the finished master, master=...'
                             + (', and the shots' if not shots else ''))
    if not shots:
        light = wide.whole[cut] if master is None else _of_file(
            whole, {'place': _upright(place, full, -turn), 'grid': w.about['grid']}, turn)
        planes, left = _of_window(wide, cut, inner)
        found = _judge([p[..., 1] for p in planes], light[..., 1], inner=inner, same_unit=master is None, left=left,
                       named=_named(plane, w.numbers))
        about = {'shots': [], 'wb': None, 'refused': None}
        return Lost(found, w.numbers, [p[inner] for p in planes], light[inner], about, (x, y), master is None)
    work = pathlib.Path(tempfile.mkdtemp(prefix='shots-', dir=w.store if w else None))
    try:
        env = _environment(work, RENDER | (w.about['switches'] if w else {}) | (switches or {}))
        env.pop('STREHL_WARPMAP', None)
        env['STREHL_CACHE_DIR'] = str(work / 'cache')
        _run([_program(program or (w and w.program)), 'shots', stack, '--at',
              ','.join(str(v) for v in place + (turn,)),
              '--map', map or w.folder / 'map.txt', '--out', work / 'cut'], env, work / 'log.txt')
        about = json.loads((work / 'cut/shots.json').read_text())
        data = np.fromfile(work / 'cut/shots.u16', '<u2')
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if master is not None:
        light = _of_file(whole, about, turn)
    else:
        light = wide.whole[cut]
    shots = [_laid(s, data, about, turn) for s in about['shots']]
    noise = np.mean(np.array(about['noise'])[[1, 3]], 0)
    found = _judge([s[..., 1] for s in shots], light[..., 1], *noise, inner, master is None,
                   named=_named(plane, [s['plane'] for s in about['shots']]))
    return Lost(found, [s['plane'] for s in about['shots']], [s[inner] for s in shots], light[inner], about, (x, y),
                master is None)


def _named(plane, numbers):
    if plane is None:
        return None
    if plane not in numbers:
        raise ValueError(f'plane {plane} was not looked at: there are {min(numbers)} to {max(numbers)}')
    return numbers.index(plane)


def _opened(master):
    import tifffile                                     # as the repository's own scripts read a master
    return tifffile.memmap(master, mode='r')


def _of_window(wide, cut, inner):
    """The place in every plane that a window kept, and the noise that is left in `band` of each. The window knows the
    variance of a pixel's noise, and `noise` how far that is from white at the finest size."""
    planes, left, fine = [], [], wide.noise[:, 0]
    for k in range(len(wide.planes)):
        p, variance = (a[cut].copy() for a in wide._both(k))
        planes.append(p)
        times = float(np.median(variance[inner] / expected(p[inner][..., 1])))
        left.append(white_left() * times * (fine[k] if np.isfinite(fine[k]) else 1))
    return planes, np.array(left)


def _of_file(whole, about, turn):
    """The place out of a master file, upright."""
    x, y, w, h = about['place']
    gw, gh = about['grid']
    if whole.shape[:2] != (2 * gh, 2 * gw):
        raise ValueError(f'the master is {whole.shape[1]} x {whole.shape[0]}, not the full-size master, '
                         f'{2 * gw} x {2 * gh}, as it lies on disk')
    return np.rot90(np.array(whole[y:y + h, x:x + w, :3], np.float32), turn)


def _laid(shot, data, about, turn):
    """One shot's place on the master's grid, upright: its light in three colours, counts above black."""
    x, y, w, h = about['place']
    sx, sy, sw, sh = shot['rect']
    raw = data[shot['at']:shot['at'] + sw * sh].reshape(sh, sw) - about['black']
    a, b = complex(*shot['a']), 2 * complex(*shot['b'])
    centre = complex(*about['grid'])
    i, j = np.indices((h, w))
    on = a * ((x + j) + 1j * (y + i) - centre) + b + centre
    row, col = on.imag - sy, on.real - sx
    r, c = np.indices(raw.shape)
    g = green(raw)
    out = [sample(_spread(raw, r, c, 0, 0), row, col), sample(g, row, col), sample(_spread(raw, r, c, 1, 1), row, col)]
    return np.rot90(np.stack(out, 2), turn).astype(np.float32)


def _spread(raw, r, c, i, j):
    """Red or blue at every pixel, from its sites at rows 2k + i, columns 2k + j."""
    own = ((r % 2 == i) & (c % 2 == j)).astype(float)
    return _tent(raw * own) / _tent(own)


def _tent(a):
    for axis in (0, 1):
        p = np.moveaxis(np.pad(a, 1), axis, 0)[:, 1:-1]
        a = np.moveaxis(p[:-2] / 2 + p[1:-1] + p[2:] / 2, 0, axis)
    return a


def _judge(shots, master, dark=1.8, slope=0.4, inner=np.s_[:, :], same_unit=True, left=None,
           named=None):
    """The answer from arrays alone. `shots`: green of each plane's shot on the master's grid; `master`:
    its green; `dark` and `slope`: the noise variance of a green site at black, and for each count more;
    `inner`: the place in these arrays, whose rim serves the blurs. `left`: the noise in `band` of each, where they
    are placed planes and went through no mosaic; without it they are shots. `named`: the one to reckon from."""
    fine = lambda a: band(steady(a, dark, slope))[inner]
    d = np.array([fine(s) for s in shots])
    d -= d.mean(axis=(1, 2), keepdims=True)
    placed, share = left is not None, SHARE if left is None else PLACED
    left = np.array(left if placed else [noise_left()] * len(d))        # `steady` light has a noise variance of 1
    detail = d.var(axis=(1, 2)) - left                  # of each shot, its own noise taken off
    m = np.asarray(master, np.float64)
    if not placed:                                      # it went through no mosaic; put its green through the same loss
        m = green(np.where(np.indices(m.shape).sum(0) % 2 == 1, m, 0))
    most = int(np.argmax(detail))
    best = most if named is None else named
    if not same_unit:                                   # a finished master has a brightness of its own
        m = m * float(np.median(blur(np.asarray(shots[best], np.float64), 4.0) / np.maximum(blur(m, 4.0), 1e-9)))
    m = fine(m)
    m -= m.mean()
    spots = d[0].size / (4 * np.pi * 1.0)               # independent places under a blur of 1 px
    seen = lambda k: detail[k] > left[k] * max(SEEN * np.sqrt(2 / spots), share)
    like = lambda a, b, va, vb: float((a * b).mean() / np.sqrt(max(va, 1e-12) * max(vb, 1e-12)))
    power = float(m.var())
    agree = [like(d[k], m, max(detail[k], left[k] * share), power) for k in range(len(d))]
    far = [k for k in range(len(d)) if abs(k - best) >= min(24, max(1, len(d) // 3))] or [best]
    control = min(far, key=lambda k: detail[k])
    kept = float((d[best] * m).mean() / max(detail[best], 1e-12))
    beside = {k: like(d[best], d[k], detail[best], detail[k]) for k in (best - 1, best + 1)
              if 0 <= k < len(d) and detail[k] > 0.5 * detail[best] > 0}
    if not seen(best):
        # The master's own noise is at most that of one shot: detail beyond it was made.
        answer = 'in the master only' if power > 3 * left[best] else 'in neither'
    elif beside and min(beside.values()) < STILL:
        answer = 'not still'
    elif kept >= KEPT and agree[best] >= ALIKE:
        answer = 'in both'
    elif named is not None and best != most and agree[best] < ALIKE <= agree[most]:
        answer = 'in the shots only'                    # what the master shows there is the other plane's
    elif agree[best] < ALIKE and power > 0.5 * detail[best]:
        answer = 'in the master only'
    else:
        answer = 'in the shots only'
    return dict(answer=answer, holes=_holes(d, m, left, named=named), best=best, most=most, kept=kept, agree=agree[best],
                control=agree[control], blurred=control, beside=beside, detail=detail, sharp=_peaks(detail, seen))


def _holes(d, m, left, side=24, named=None):
    """The spots of `side` pixels whose detail a shot has and the master has not: (row, column, shot,
    the share that the master has), the worst first, none beside another. Only the shot `named` is asked, if one is."""
    found = []
    for i in range(0, m.shape[0] - side + 1, side // 4):
        for j in range(0, m.shape[1] - side + 1, side // 4):
            spot = np.s_[i:i + side, j:j + side]
            here = d[(slice(None), *spot)]
            detail = (here ** 2).mean(axis=(1, 2)) - left
            k = int(np.argmax(detail)) if named is None else named
            kept = float((here[k] * m[spot]).mean() / max(detail[k], 1e-12))
            # Clear detail only, well over the noise.
            if detail[k] > 2 * left[k] and kept < HOLE:
                found.append((kept, i + side // 2, j + side // 2, k))
    out = []
    for kept, i, j, k in sorted(found):
        if all(np.hypot(i - p, j - q) > side for p, q, _, _ in out):
            out.append((i, j, k, kept))
    return out


def _peaks(detail, seen):
    """Every plane at which the place is sharp: a hill with a valley on both sides."""
    out, top = [], detail.max()
    for k in np.argsort(-detail):
        if detail[k] < 0.4 * top or not seen(k):
            break
        apart = lambda q: detail[min(k, q):max(k, q) + 1].min() < 0.6 * detail[k]
        if all(apart(q) for q in out):
            out.append(int(k))
    return sorted(out)


class Lost:
    """What `lost` found. Print it. `answer` is one of five: in both, in the shots only, in neither, in the
    master only, not still. `read` is what was looked at, the shots or the placed planes. `sharpest` is the
    plane with the most fine detail at the place, or the one that you named, `most` the one with the most, `sharp` lists
    every plane where its detail has a hill: two
    may be two surfaces, or one is the blurred rim of a glint. `detail[plane]` is how much each has, its own
    noise taken off, and `beside[plane]` how alike the planes beside the sharpest are to it, where they are
    sharp too. `kept` is how much of the sharpest shot's fine detail the master has, 1 for all; `agree` how
    alike the two are, 1 for the same; `control` the same for `blurred`, a plane that is out of focus there.
    `holes` lists the spots of 24 pixels that the master may have lost, (x, y, plane, share it has).
    `unplaced` lists the planes that could not be placed and were not looked at, None where only the window
    was asked. `at` is the middle of the place, `files[plane]` the shot that was read, none for placed
    planes. `arrays` has 'before', 'shot', 'after' and 'master', upright, on the master's grid."""

    def __init__(self, found, planes, shots, master, about, at, camera):
        self.answer, self.kept, self.agree, self.control = (found[k] for k in ('answer', 'kept', 'agree', 'control'))
        self.sharpest, self.blurred = planes[found['best']], planes[found['blurred']]
        self.sharp = [planes[k] for k in found['sharp']]
        self.most = planes[found['most']]
        self.detail = dict(zip(planes, np.sqrt(np.maximum(found['detail'], 0)).tolist()))
        self.beside = {planes[k]: v for k, v in found['beside'].items()}
        size = master.shape[0]
        self.holes = [(at[0] - size // 2 + j, at[1] - size // 2 + i, planes[k], v) for i, j, k, v in found['holes']]
        self.at, self.files = at, {s['plane']: s['file'] for s in about['shots']}
        self.read = 'the shots' if about['shots'] else 'the placed planes'
        # Planes that nobody could lay on the others: a window does not know them.
        self.unplaced = None if about['refused'] is None else list(about['refused'])
        last = len(shots) - 1
        k = found['best']
        white = np.array(about['wb'] or (1, 1, 1), np.float32)
        self.arrays = {'before': shots[max(k - 1, 0)] * white, 'shot': shots[k] * white,
                       'after': shots[min(k + 1, last)] * white,
                       'master': master * white if camera else master}

    @property
    def light(self):
        """The shot before, the sharpest, the one after, and the master, side by side, each lifted to its own brightest
        light."""
        size = self.arrays['shot'].shape[0]
        level = lambda a: max(float(np.percentile(a, 99)), 1e-9)
        line = np.ones((size, 4, 3), np.float32)
        return np.concatenate([v for a in self.arrays.values() for v in (a / level(a), line)][:-1], 1)

    def save(self, file, stops=0.0):
        """Draw the four as a PNG under a new name, `stops` brighter."""
        return save_png(picture(self.light, stops, 1.0), file)

    def __str__(self):
        named = self.sharpest != self.most
        n = {'in both': f'The master has the strongest detail of plane {self.sharpest}. A bare patch can hide beside that: if you see '
                        'one, ask about it alone, with a smaller size=' + ('' if named else ', and name the plane that shows its skin, '
                        'plane=, for this one may be a blurred glint') + '. Else what you miss was not in the light: a new light, or the curve.',
             'in the shots only': 'The detail was caught and the merge or a later step lost it: w.why(x, y), '
                                  'then fold.' if not named else f'The master does not show the detail of plane {self.sharpest}. If that '
                                  'plane is the sharp one there, the merge or a later step lost it: w.why(x, y), then fold. If it '
                                  'is a blurred one, this says nothing.',
             'in neither': 'No shot shows detail over its noise here: a flat surface, too little light, or no '
                           'plane in focus. A new shot, if there should be any.' if not named else
                           'The plane that you named shows no detail over its noise here.',
             'in the master only': 'The master shows detail that no shot has: the merge made it. Another render, '
                                   'or fold.' if not named else 'The master shows detail that the plane which you named has not.',
             'not still': 'Shots beside each other differ though both are sharp: something moved, or was laid '
                          'wrongly. Take one plane.' if not named else f'Plane {self.sharpest} and one beside it differ. If '
                          'both are sharp, something moved, or was laid wrongly. If they are blurred, this says nothing.'}[self.answer]
        if self.answer == 'in both' and self.holes:
            n = 'Most of the detail was caught, and the master has it. Look at the spots below: there it may not.'
        if not self.sharp:
            told = f'  no plane has detail over its noise; plane {self.most} has the most\n'
        else:
            told = (f'  the most fine detail is in plane {self.sharpest}, and the answer is reckoned from it\n' if self.sharpest == self.most
                    else f'  the answer is reckoned from plane {self.sharpest}, which you named; the most fine detail is in plane {self.most}\n')
            other = [str(k) for k in self.sharp if k != self.sharpest]
            many = len(other) > 1
            if other:
                told += (f'  plane{"s" * many} {" and ".join(other)} {"have" if many else "has"} a hill '
                         'of detail too: another surface, or the blurred rim of something bright, and so may be plane '
                         f'{self.sharpest}. Draw them and look\n')
            told += (f'  the master has {self.kept:.2f} of its fine detail, and agrees with it at {self.agree:.2f}; a '
                     f'blurred plane, {self.blurred}, agrees at {self.control:.2f}\n')
        if self.read != 'the shots':
            told += '  read from the placed planes of the window: what was lost before the merge does not show here\n'
        gone = self.unplaced
        gone = '' if not gone else (f'\n  {len(gone)} plane{"s" * (len(gone) > 1)} could not be placed and '
                                    f'{"were" if len(gone) > 1 else "was"} not looked at: ' + ', '.join(map(str, gone)))
        return (f'{self.answer.upper()} at {self.at[0]}, {self.at[1]}. {n}\n{told}'
                + ''.join(f'  the shot beside it, plane {k}, agrees at {v:.2f}\n' for k, v in self.beside.items())
                + ''.join(f'  look round {x}, {y}: the master has {max(v, 0):.2f} of the detail of plane {k}\n'
                          for x, y, k, v in self.holes[:3])
                + (f'  and at {len(self.holes) - 3} more spots, in .holes\n' if len(self.holes) > 3 else '')).rstrip() + gone

    __repr__ = __str__
