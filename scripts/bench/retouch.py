"""Straighten, complete or cover a part of a finished picture, mark what was moved and what was drawn, and take any step out again."""
import json
import os
import pathlib
from typing import NamedTuple

import cv2
import numpy as np

from . import closed
from . import joints as J
from . import photograph as ph
from .cover import FAR, ROUND, STRANGE, UNLIKE, Covering
from .crumbs import Crumb
from .edges import Unjudged, new_edges
from .help import call
from .outline import disc

MARKS = ('captured', 'chosen', 'moved', 'drawn', 'drawn over pattern', 'ground')       # as the picture of the marks counts them
ROOM, GLOW, DIM = 24, 16, 40    # px round what moves that are read; how far the glow of a part is taken away with it, and how light, of 255, it may be over the ground
RULE = 'arcs 1'                 # the rule of the way back, joints.py. Whoever changes that rule gives it a new number
PATTERN = 9.                    # steps of 255: the detail round a cover, 2 to 8 px wide, from which on it lies over a pattern
NEW = .27                       # how far a patch's own detail may stand off the light that is led in from round the fault, in roots of the shown light
KEEPS = 1.                      # px: so far a typed bone may miss its length and still keep it


class By(NamedTuple):
    """Where light comes from."""
    kind: str
    part: object = None
    file: object = None
    who: str = ''
    light: object = None
    at: tuple = (0, 0)
    mark: str = 'drawn'


def twin(part):
    """The other side of the animal, mirrored, laid joint on joint."""
    return By('twin', part)


def other(file, part, animal):
    """A part of another specimen, out of its own finished picture. Its name goes into the mark."""
    if not str(animal).strip():
        raise ValueError('name the other animal: it stands in the mark')
    return By('other', part, file, str(animal))


def given(light, who, at, mark='drawn'):
    """Light that you hand in, [y, x, 3] in the codes of the picture, its first px at `at`. `who` made it stands in the mark. mark='chosen' for another plane of the same capture."""
    if not str(who).strip():
        raise ValueError('say who or what made this light: who=')
    if mark not in ('drawn', 'chosen'):
        raise ValueError(f"mark is 'drawn', or 'chosen' for another plane of the same capture, not {mark!r}")
    return By('given', None, None, str(who), np.asarray(light), tuple(int(v) for v in at), mark)


def flipped(part, line):
    """The joints of a part, turned over the animal's middle line, two places on it."""
    (ax, ay), (bx, by) = J.chain(line, 'middle line')
    p, d = J.chain(part.joints), np.array([bx - ax, by - ay]) / np.hypot(bx - ax, by - ay)
    v = p - (ax, ay)
    return [tuple(q) for q in (ax, ay) + 2 * (v @ d)[:, None] * d - v]


class Place(tuple):
    """x, y, the place in the first picture where the light of a px came from. `mark`, what the px is now; `step`, the number of the step that laid it, None where none did; `exact`, the place before it was rounded."""

    def __new__(cls, x, y, mark, step):
        out = super().__new__(cls, (int(round(x)), int(round(y))))
        out.exact, out.mark, out.step = (float(x), float(y)), mark, step
        return out


@call
def retouch(what, where, *, out, why, by=None, joints=None, strength=1.0, under=None, along=None, light='own', pattern=None, sharp=None):
    """Turns, completes or covers a part of a finished picture, and marks what was drawn.

    When: A leg lies crooked. A foot is torn off, and the other side still has its own. A fibre runs over the band. It may be mended, if it is told what was drawn.
    Changes: nothing of the picture that you give. It writes a new one, and beside it <name>.retouch.json and .npz, the steps, and <name>.marks.png, what each px is. Never over an old file, beside a
        master, into a capture, or into what Strehl's desktop keeps. Delete the four files if you do not want them: nothing else knows of them. It never asks. `.without(step, out=...)` writes the picture without one step.
    Group: Beside the calls
    Asked as: a crumb, crumbs in a pit, missing leg, broken, torn, foot, complete, repair, straighten, crooked, pose, bend a leg, turn a joint, symmetry, symmetrical, mirror a leg, a hair drawn, finish a claw,
        move a part, lay one leg over another, take a step out again, what was laid
    Arguments:
        what (a finished picture): the path of a TIFF or a PNG, or what an earlier retouch gave. A picture that retouch wrote goes on where it stood: its steps are kept.
        where (a part, a crumb, a circle or a mask): a part from field(what, 'left foot', points, joints=...), or of a body: then all that hangs on it goes along. A crumb from crumbs, a circle (x, y, radius) or a
            mask [y, x] is covered. Places are those of the FIRST picture, and go along with the steps before this one.
        out (a path): the new file, of the same kind.
        why (words): what was wrong. It stands in the record.
        by (where the light comes from): nothing, for a part with joints=, the part itself, which is *moved*; for a fault, skin from near by. retouch.twin(part), the other side, mirrored; another part;
            retouch.other(file, part, animal='...'); retouch.given(array, who='...', at=(x, y)). All these are *drawn*, but for given(mark='chosen'), another plane of the same capture.
            Light of 8 bits is brought to a picture of 16, or the other way round, and the answer says so. Given light is laid as it is: no joints=, strength= or light= goes with it.
        joints (a list of x, y): where the joints of the part shall lie, as many as it has; without it, its own. retouch.flipped(part, line) turns them over the animal's middle line.
        strength (0 to 1): how far the joints go, from as they lie to joints=. Never two legs at once.
        under (a part, or a list): what stays on top of the part that is laid. Without it the order of the body says that, in which the later named lie on top; [] lays it over all.
            Name an upper part to its own edge and no wider: what lies inside it stays when the lower part leaves.
        along (two places): a cover takes its skin along this line only, so that a band runs on. What would bring a thing of its own there is refused; without along= nobody looks for that.
        light ('own' or 'place'): 'place' brings the laid part to the light that stands round its first joint.
        pattern (yes or no): the cover lies over veins, scales or rows. Without it that is measured.
        sharp (a finished picture): the sharp shots through the same finish with nothing held, for the count of new hard edges.
    Example:
        import tempfile
        S, to = stack('made'), tempfile.mkdtemp()
        from bench.detail import picture, save_png       # develop(S, out=...) writes the true one
        whole = save_png(picture(S.light, 2), to + '/whole.png')
        leg = field(whole, 'leg', [(140, 380), (240, 380), (240, 480), (140, 480)], joints=[(190, 385), (190, 475)])
        r = retouch(whole, leg, joints=[(190, 385), (170, 473)], out=to + '/turned.png', why='it lay crooked')
        r
        r.without(1, out=to + '/back.png')               # the first picture again
    Gives: a retouched picture: .file, .record, .steps, one dict for each with its mark and px, .edges, what new_edges says of this step, which refuses to say 0 without sharp=, .cut_ends, those of them where skin was cut and ends in the open, .marks [y, x], what each px is, 0 for captured. .where(x, y) names the place in the first picture
        whose light lies there now, so window(..., at=r.where(x, y)) opens its shots; with part= the part that lies below. .carry(a) takes a mask or a map of the first picture along. .view(box) shows what was moved in blue
        and what was drawn in amber. .without(step, out=) takes one step out, or several, or 'all'. The new hard edges of the steps after it are
        not known then, and it says so. The proof that nothing else changed, with both files read in:
        numpy.array_equal(before[r.marks == 0], after[r.marks == 0])
    Costs: seconds to a minute, and the memory of the picture three times. No card.
    Cannot: bring back what no light shows: a drawn foot is a guess, and its mark says so. Turn a part out of the page: that is refused, unless only ground would leave it. Tear a wing in half so that what lies behind shines through. Know which px a finish held in the light that it takes, or whether that light brought hard edges along, without sharp=: both are told as not known.
        A part cut across skin shows its cut: cut where the animal has an edge, at a joint or under a rim. Name a leg no wider than it is where
        it leaves the body, or a chip of the body turns with it. Guess how the edge of the body ran under a leg: name both in a body, and it goes on as you named it.
        It gives a file, and no layer in Develop.
    Near: field, cover, crumbs, new_edges, develop, look
    """
    return Retouched(what, where, out, why, by, joints, strength, under, along, light, pattern, sharp)


for _f in (twin, other, given, flipped):
    setattr(retouch, _f.__name__, _f)


# ---- a step: numbers and small arrays, from which it can be done again ---------------------------

def _crop(part, size, soft=True):
    """A mask of a part as (array, (x, y)): only the box that holds it."""
    W, H = size
    if part.S is not None and tuple(part.S.size) != (W, H):
        raise ValueError(f'the part {part.name!r} was named on a picture of {part.S.size[0]} x {part.S.size[1]} px, and this one has {W} x {H}: name it on this file, field(file, name, points)')
    on = np.argwhere(np.asarray(part) > 0)
    (i0, j0), (i1, j1) = on.min(0), on.max(0) + 1
    s = part.step
    x0, y0, x1, y1 = max(int(j0 * s) - 3, 0), max(int(i0 * s) - 3, 0), min(int(j1 * s) + 4, W), min(int(i1 * s) + 4, H)
    from .field import cut
    m = np.asarray(cut(part, (x0, y0, x1 - x0, y1 - y0)), np.float32)
    return np.where(m < 1 / 64, 0, np.clip(m, 0, 1)).astype(np.float32), (x0, y0)


def _grid(box):
    x, y, w, h = box
    return np.meshgrid(np.arange(x, x + w, dtype=np.float64), np.arange(y, y + h, dtype=np.float64))


def _at(a, at, X, Y, how, outside=0.):
    """The array `a`, whose first px stands at `at`, read at places."""
    edge = dict(borderMode=cv2.BORDER_REPLICATE) if outside is None else dict(borderMode=cv2.BORDER_CONSTANT, borderValue=outside)
    return cv2.remap(a, np.float32(X - at[0]), np.float32(Y - at[1]), how, **edge)


def _back(piece, X, Y):
    p, q = np.asarray(piece['p'], np.float64), np.asarray(piece['q'], np.float64)
    x, y = J.Bend(p, q, piece['half']).back(X, Y) if piece['bone'] is None else J.Bend(q, p).stiff(piece['bone'])(X, Y)
    return (-x if piece['mirror'] else x), y


def _there(piece, x, y):
    p, q = np.asarray(piece['p'], np.float64), np.asarray(piece['q'], np.float64)
    x = -np.asarray(x, np.float64) if piece['mirror'] else x
    return J.Bend(p, q, piece['half']).there(x, y) if piece['bone'] is None else J.Bend(p, q).stiff(piece['bone'])(x, y)


def _masks(step, X, Y):
    """([how much of each piece lies at each place], the share that shows of them all)."""
    each = [_at(p['mask'], p['at'], *_back(p, X, Y), cv2.INTER_LINEAR) for p in step['pieces']]
    seen = list(each)
    for m, at, over, _ in step['under']:                                        # what lies on top hides those pieces that it lies over, and no others
        free = 1 - _at(m, at, X, Y, cv2.INTER_NEAREST)
        seen = [v * free if over is None or k in over else v for k, v in enumerate(seen)]
    show = np.minimum(np.sum(seen, 0), 1)
    if step.get('lets'):                                                        # the ground that a part has beside it is not laid over skin
        show = show * _at(*step['lets'], X, Y, cv2.INTER_LINEAR, 1.)
    return each, show


def _cleared(step, X, Y):
    out = np.zeros(X.shape, np.float32)
    for m, at in step['clear']:
        out += _at(m, at, X, Y, cv2.INTER_NEAREST)
    return np.minimum(out, 1)


def _box(step, size):
    """The box of all that a step may change, and room round it."""
    W, H = size
    if step['kind'] == 'cover':
        x, y, w, h = step['box']
        return x, y, w, h
    xs, ys = [], []
    for m, (x, y) in step['clear']:
        xs += [x, x + m.shape[1]]
        ys += [y, y + m.shape[0]]
    for p in step['pieces']:
        i, j = np.nonzero(p['mask'])
        x, y = _there(p, j + p['at'][0], i + p['at'][1])
        xs += [x.min(), x.max()]
        ys += [y.min(), y.max()]
    x0, y0, x1, y1 = max(int(min(xs)) - ROOM, 0), max(int(min(ys)) - ROOM, 0), min(int(max(xs)) + ROOM + 1, W), min(int(max(ys)) + ROOM + 1, H)
    if x1 <= x0 or y1 <= y0:
        raise ValueError('the part would lie outside the picture')
    return x0, y0, x1 - x0, y1 - y0


def _ground(a):
    """(the light of the ground, how far a px of it may lie off), in the codes of the picture: what the outermost px of the picture have."""
    n = max(min(a.shape[:2]) // 100, 2)
    rim = np.concatenate([np.asarray(v[..., :3], np.float32).reshape(-1, 3) for v in (a[:n, ::3], a[-n:, ::3], a[::3, :n], a[::3, -n:])])
    mid = np.median(rim, 0)
    top = np.iinfo(a.dtype).max
    return mid, max(2 * top / 255, 4 * 1.4826 * float(np.median(np.abs(rim - mid))))


def _filled(v, hole, ground, top, named=None):
    """What stands where a part was taken away: the ground, or skin led in from round it. (light, where it is skin, where it was filled: the hole, and the glow of the part).
    `named` [y, x]: how much of each px the parts of the body cover that stay. It says how the skin goes on under the part; without it each px takes after what lies nearest to it."""
    mid, off = ground
    bare = np.abs(v - mid).max(-1) <= off
    far, lab = cv2.distanceTransformWithLabels((~hole).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    own = np.zeros((lab.max() + 1, 2), np.int32)                                # the nearest px of the hole, for each px round it
    i, j = np.nonzero(hole)
    own[lab[i, j]] = np.stack([i, j], 1)
    dim = (v - mid).max(-1) < DIM * top / 255
    stays = cv2.dilate((~hole & ~dim).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0       # skin that stays keeps the soft rim of its own edge
    i, j = np.nonzero(~hole & ~bare & dim & ~stays & (far <= GLOW))
    if len(i):                                                                  # glow: dim light beside the part, with bare ground straight out from it
        n, k = own[lab[i, j]], (GLOW + 3) / np.maximum(far[i, j], 1)
        oi, oj = (np.round(n[:, q] + (z - n[:, q]) * k).astype(int) for q, z in enumerate((i, j)))
        ok = (oi >= 0) & (oj >= 0) & (oi < hole.shape[0]) & (oj < hole.shape[1])
        ok[ok] &= bare[oi[ok], oj[ok]] & ~hole[oi[ok], oj[ok]]
        hole = hole.copy()
        hole[i[ok], j[ok]] = True
    out = v.copy()
    if not hole.any() or hole.all():
        return out, np.zeros_like(hole), hole
    _, lab = cv2.distanceTransformWithLabels(hole.astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    flag = np.zeros(lab.max() + 1, bool)
    flag[lab[~hole]] = (bare if named is None else bare | (named > .5))[~hole]  # a named part goes no further than it was named; skin that nobody named still goes on
    skin = hole & ~flag[lab]
    if named is not None:
        skin |= hole & (named > 0)
    if (mid == 0).all() and not v[bare].any():
        out[hole] = 0
    else:                                                                       # a ground that nobody cut has its own light and its own grain
        smooth = Covering._led(v, bare & ~hole)
        grain = (v - cv2.GaussianBlur(v, (0, 0), 2))[bare & ~hole]
        lot = np.random.default_rng(20261229)
        out[hole] = smooth[hole] + (grain[lot.integers(0, len(grain), int(hole.sum()))] if len(grain) else 0)
    if skin.any():
        x, y, w, h = cv2.boundingRect(skin.astype(np.uint8))
        r = ROUND + 4
        c = np.s_[max(y - r, 0):y + h + r, max(x - r, 0):x + w + r]
        rim = ~hole[c] & ~bare[c]
        got = Covering._led(v[c] / top, rim & (cv2.dilate(skin[c].astype(np.uint8), np.ones((2 * ROUND + 1,) * 2, np.uint8)) > 0))
        try:                                                                    # real skin beside it, where some fits
            tool = Covering.__new__(Covering)
            codes = np.rint(np.clip(v, 0, top)).astype(np.uint16 if top > 255 else np.uint8)
            blocked = (hole | bare).astype(np.uint8)
            got = min(tool._patches(codes, c, skin[c].astype(np.float32), rim, blocked, None, top), key=lambda t: t[2])[0]
        except ValueError:
            pass
        rim = np.where(named[c] > 0, np.minimum(named[c], 1), 1)[skin[c]][:, None] if named is not None else 1      # the soft rim of a named part, over the ground
        out[c][skin[c]] = got[skin[c]] * top * rim + out[c][skin[c]] * (1 - rim)
    return out, skin, hole


def _crisp(m):
    """A mask with an edge 2 px wide where its own soft one is half: so sharp is the edge of an animal, however softly it was named."""
    on = (m > .5).astype(np.uint8)
    return np.clip(.5 + (cv2.distanceTransform(on, cv2.DIST_L2, 5) - cv2.distanceTransform(1 - on, cv2.DIST_L2, 5) + .5 - on) / 2, 0, 1).astype(np.float32)


def _off_ground(light, mask, ground):
    """How much of the light of a part is the part itself, and not the ground beside it: 0 on ground that reaches the edge of its mask and on the half lit px beside it, 1 from 3 px on. Dark places inside the part stay."""
    mid, off = ground
    n, lab = cv2.connectedComponents((np.abs(light - mid).max(-1) <= off).astype(np.uint8), connectivity=4)
    out = np.zeros(n, bool)
    out[np.unique(lab[mask <= 0])] = True
    out[0] = False
    if not out.any():
        return np.ones(mask.shape, np.float32)
    return np.clip(cv2.distanceTransform((~out[lab]).astype(np.uint8), cv2.DIST_L2, 5) / 2 - .5, 0, 1).astype(np.float32)


def _do(a, step, ground):
    """One step on the codes `a`, in place. What it tells: box, before, giver, mark, all of the box alone."""
    H, W = a.shape[:2]
    top = np.iinfo(a.dtype).max
    if step['kind'] == 'cover':
        return _covered(a, step, top)
    x, y, w, h = box = _box(step, (W, H))
    c = np.s_[y:y + h, x:x + w]
    before = a[c].copy()
    v = before[..., :3].astype(np.float32)
    if step['by'] == 'itself' and all(np.abs(np.subtract(p['p'], p['q'])).max() < 1e-9 for p in step['pieces']):      # it goes nowhere: then its rim is not blended anew either
        return dict(box=box, before=before, giver=None, mark=np.zeros((h, w), np.uint8), show=np.zeros((h, w), np.float32))
    _stays_on_the_page(a, step, ground)
    X, Y = _grid(box)
    named = _crisp(_at(step['stays'][0], step['stays'][1], X, Y, cv2.INTER_LINEAR)) if step['stays'] else None
    base, skin, gone = _filled(v, _cleared(step, X, Y) > 0, ground, top, named)
    lies = [_crisp(_at(m, at, X, Y, cv2.INTER_LINEAR)) for m, at, _, _ in step['under']]
    step['under'] = [(m * _off_ground(base, m, ground), (x, y), *u[2:]) for m, u in zip(lies, step['under'])]        # the ground that was named with an upper part hides nothing
    each, show = _masks(step, X, Y)
    for m, _, over, name in step['under']:
        if any(((e > .5) & (m > .5)).any() for k, e in enumerate(each) if over is None or k in over):
            step['told'].append(f'it lies under {name}, ' + ('as under= says' if over is None else 'as the body names them'))
    lights, part, cuts, still = [], [], [], np.zeros((h, w), bool)
    for p, m in zip(step['pieces'], each):
        bx, by = _back(p, X, Y)
        if step['by'] == 'itself':                                              # a bone that does not turn keeps its px, its soft rim too
            still |= (m > 0) & (np.sum(each, 0) == m) & (np.hypot(bx - X, by - Y) < 1e-6)
        if step['giver'] is not None:
            src, at = step['giver']
        else:
            near = np.argwhere(_at(p['mask'], p['at'], bx, by, cv2.INTER_LINEAR) > 0)
            if not len(near):
                lights.append(v)
                part.append(np.ones((h, w), np.float32))
                continue
            i, j = near.T
            l, t = max(int(bx[i, j].min()) - ROOM, 0), max(int(by[i, j].min()) - ROOM, 0)
            src, at = a[t:int(by[i, j].max()) + ROOM, l:int(bx[i, j].max()) + ROOM, :3], (l, t)
        lights.append(_at(np.ascontiguousarray(src, np.float32), at, bx, by, cv2.INTER_LANCZOS4, None))
        J_, I_ = _grid((*at, src.shape[1], src.shape[0]))
        own = _off_ground(np.asarray(src, np.float32), _at(p['mask'], p['at'], J_, I_, cv2.INTER_NEAREST), ground)
        part.append(_at(own, at, bx, by, cv2.INTER_LINEAR))
        cuts.append(_cuts(p, np.asarray(src, np.float32), at, ground))
    who = np.argmax(each, 0)
    giver = np.take_along_axis(np.stack(lights), who[None, ..., None], 0)[0]    # as it was where it came from, unmasked
    total = np.maximum(np.sum(each, 0), 1e-6)[..., None]
    laid = np.sum([m[..., None] * g for m, g in zip(each, lights)], 0) / total
    if step['light'] == 'place':
        gain = _gain(v, giver, show, ground, step)
        laid, giver = laid * gain, giver * gain
    lets = np.where((np.abs(base - ground[0]).max(-1) > ground[1]) & (show > 0), np.take_along_axis(np.stack(part), who[None], 0)[0], 1).astype(np.float32)
    if (lets < 1).any():
        step['lets'] = lets, (x, y)
        show = show * lets
    new = np.clip(np.rint(base * (1 - show[..., None]) + laid * show[..., None]), 0, top).astype(a.dtype)
    new = np.where(((gone | (show > 0)) & ~still)[..., None], new, before[..., :3])
    a[c][..., :3] = new
    differs = (new != before[..., :3]).any(-1) & (gone | (show > 0))
    fill = np.where(skin, MARKS.index('drawn'), MARKS.index('ground'))
    mark = np.where(differs, np.where((show >= .5) | ~gone, MARKS.index(step['mark']), fill), 0).astype(np.uint8)
    return dict(box=box, before=before, giver=giver, mark=mark, show=show, cuts=np.concatenate(cuts) if cuts else np.zeros((0, 2)))


def _cuts(piece, src, at, ground):
    """Where the rim of a part was cut through skin, and not along an edge of the animal: [n, x y], as these places lie now. The rim has skin on both its sides there."""
    m, (x, y) = np.pad(piece['mask'], 4) > .5, np.subtract(piece['at'], 4)
    i, j = np.mgrid[:m.shape[0], :m.shape[1]] + np.array([y - at[1], x - at[0]])[:, None, None]
    ok = (i >= 0) & (j >= 0) & (i < src.shape[0]) & (j < src.shape[1])
    lit = np.zeros(m.shape, bool)
    lit[ok] = np.abs(src[i[ok], j[ok]] - ground[0]).max(-1) > ground[1]
    near = lambda b, n: cv2.dilate(b.astype(np.uint8), np.ones((n, n), np.uint8)) > 0
    i, j = np.nonzero(m & lit & near(~m, 3) & near(~m & lit & ~near(m, 3), 7))         # skin a full px and more beyond the rim: the half lit px beside a leg are none
    return np.stack(_there(piece, j + x, i + y), 1).reshape(-1, 2)


def _at_a_cut(found, cuts):
    """The made edges that lie at a cut end; None where nobody could look."""
    try:
        made = [e for e in found if e.kind == 'made'] if found.asked else []
    except Unjudged:
        return None
    beside = lambda b: ((cuts >= (b[0] - 3, b[1] - 3)) & (cuts <= (b[0] + b[2] + 2, b[1] + b[3] + 2))).all(1).any()
    return [e for e in made if beside(e.box)]


def _stays_on_the_page(a, step, ground):
    """Refuses a part of which some would lie outside the picture. The ground that was named with it may."""
    H, W = a.shape[:2]
    for p, name in zip(step['pieces'], step['names']):
        i, j = np.nonzero(p['mask'] > .5)
        i, j = i + p['at'][1], j + p['at'][0]
        x, y = _there(p, j, i)
        out = (x < -.5) | (y < -.5) | (x > W - .5) | (y > H - .5)
        if not out.any():
            continue
        src, (l, t) = step['giver'] if step['giver'] is not None else (a[..., :3], (0, 0))
        light = np.asarray(src[np.clip(i[out] - t, 0, src.shape[0] - 1), np.clip(j[out] - l, 0, src.shape[1] - 1)], np.float32)
        if n := int((np.abs(light - ground[0]).max(-1) > ground[1]).sum()):
            raise ValueError(f'{n} px of {name!r} would lie outside the picture, and be lost. Nothing was written. Turn it less, or take a picture with more ground round the animal')


def _gain(v, giver, show, ground, step):
    """How much lighter, in each colour, the place is than the light that is laid, by what stands round the first joint of each."""
    mid, off = ground
    q = np.asarray(step['pieces'][0]['q'], np.float64)[0]
    x, y = q - (step['_box'][0], step['_box'][1])
    i, j = np.ogrid[:v.shape[0], :v.shape[1]]
    near = (np.hypot(i - y, j - x) < 3 * ROOM) & (show < .02)
    a, b = (near & (np.abs(z - mid).max(-1) > 2 * off) for z in (v, giver))
    if min(a.sum(), b.sum()) < 50:
        raise ValueError("light='place' needs skin of the animal round the first joint, here and where the light comes from, and there is none: use light='own'")
    return np.clip(np.median(v[a], 0) / np.maximum(np.median(giver[b], 0), 1), .5, 2).astype(np.float32)


def _brings(tool, a, near, hole, all_, to, top):
    """How far the detail of a patch stands off the light that is led in from round the fault: the 98th hundredth, in roots of the shown light. A thing that nothing round the fault leads to is far off."""
    rim = (cv2.dilate((hole > 0).astype(np.uint8), disc(ROUND)) > 0) & (all_[near] == 0)
    fill, _, _ = next(tool._patches(a, near, hole, rim, all_, to, top))
    led = tool._led(a[near][..., :3].astype(np.float32) / top, rim)
    on = hole > .5
    return float(np.percentile(np.sqrt(((np.sqrt(fill[..., :3][on]) - np.sqrt(np.clip(led[on], 0, 1))) ** 2).sum(1)), 98))


def _covered(a, step, top):
    x, y, w, h = step['box']
    m, tool, H, W = step['mask'], Covering.__new__(Covering), *a.shape[:2]
    r = ROUND
    box = max(x - r, 0), max(y - r, 0), min(x + w + r, W) - max(x - r, 0), min(y + h + r, H) - max(y - r, 0)
    c = np.s_[box[1]:box[1] + box[3], box[0]:box[0] + box[2]]
    before, all_ = a[c].copy(), np.zeros((H, W), np.uint8)
    all_[y:y + h, x:x + w] = m > 0
    hole = np.zeros((box[3], box[2]), np.float32)
    hole[y - box[1]:y - box[1] + h, x - box[0]:x - box[0] + w] = m
    if step['along'] is None:
        said = tool._lay(a, step['box'], m, all_, None, None, step['why'])
    else:
        (ax, ay), (bx, by) = step['along']
        d = np.array([bx - ax, by - ay]) / np.hypot(bx - ax, by - ay)
        best, off = None, []
        for t in range(int(abs(d) @ (w, h)) + 4, max(FAR, 3 * max(w, h)), 3):
            for s in (t, -t):
                to = tuple(int(v) for v in np.round(d * s))
                try:
                    new = _brings(tool, a, c, hole, all_, to, top)
                    said = tool._lay(a, step['box'], m, all_, 'skin', to, step['why'])
                    if said['strange'] <= STRANGE and said['unlike'] <= UNLIKE:
                        off.append(new)
                        if new <= NEW and (best is None or new < best[0]):
                            best = new, said | dict(new=round(new, 3)), a[c].copy()
                except ValueError:                                              # this place leads out of the picture
                    pass
                a[c] = before
        if best is None:
            bad = f'the best of it would bring a thing of its own that nothing round the fault leads to (it stands off by {min(off):.2f}, and {NEW} is let through)' if off else 'none of it is like what lies round the fault'
            raise ValueError(f'no skin along that line fits the fault at ({step["box"][0] + w // 2}, {step["box"][1] + h // 2}): {bad}. Nothing was written. Name a line that lies on the band itself, or leave the fault and say so')
        said, a[c] = best[1], best[2]
    step['said'] = {k: v for k, v in said.items() if k not in ('box',)}
    giver = None
    if said['source']:
        dx, dy = said['source']
        gx, gy = _grid((box[0] + dx, box[1] + dy, box[2], box[3]))
        src = np.array(a[max(box[1] + dy, 0):box[1] + dy + box[3], max(box[0] + dx, 0):box[0] + dx + box[2], :3], np.float32)
        giver = _at(src, (max(box[0] + dx, 0), max(box[1] + dy, 0)), gx, gy, cv2.INTER_NEAREST, None)
    if step['pattern'] is None:
        v = before[..., :3].astype(np.float32).max(-1) * 255 / top
        band = (cv2.GaussianBlur(v, (0, 0), 1) - cv2.GaussianBlur(v, (0, 0), 4))[(hole == 0)]
        step['said']['pattern'] = bool(said['kind'] == 'skin' and band.std() > PATTERN)
    else:
        step['said']['pattern'] = bool(step['pattern'])
    word = 'ground' if said['kind'] == 'ground' else 'drawn over pattern' if step['said']['pattern'] else 'drawn'
    step['mark'] = word
    mark = np.where((a[c] != before).any(-1) & (hole > 0), MARKS.index(word), 0).astype(np.uint8)
    return dict(box=box, before=before[..., :3], giver=giver, mark=mark, show=hole)


# ---- maps and places through the steps ----------------------------------------------------------

def _along(step, a, at):
    """A map (its first px at `at`) taken along by one step. Whole numbers stay numbers that it held."""
    if step['kind'] == 'cover' or step['by'] != 'itself':
        return a
    x, y, w, h = step['_box']
    l, t, r, b = max(x, at[0]), max(y, at[1]), min(x + w, at[0] + a.shape[1]), min(y + h, at[1] + a.shape[0])
    if l >= r or t >= b:
        return a
    X, Y = _grid((l, t, r - l, b - t))
    each, show = _masks(step, X, Y)
    c = np.s_[t - at[1]:b - at[1], l - at[0]:r - at[0]]
    out, gone = a.copy(), _cleared(step, X, Y) > .5
    if gone.any() and not gone.all():                                           # what was left behind takes after what lies nearest
        _, lab = cv2.distanceTransformWithLabels(gone.astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        first = np.zeros(lab.max() + 1, np.int64)
        flat = np.flatnonzero(~gone)
        first[lab.ravel()[flat]] = flat
        part = out[c]
        out[c] = part.reshape(-1, *part.shape[2:])[first[lab]]
    who = np.argmax(each, 0)
    for k, p in enumerate(step['pieces']):
        on = (show > .5) & (who == k)
        if not on.any():
            continue
        bx, by = _back(p, X[on], Y[on])
        if a.dtype.kind == 'f':
            out[c][on] = _at(a.astype(np.float32), at, bx[None], by[None], cv2.INTER_LINEAR, None)[0].astype(a.dtype)
        else:
            i, j = np.clip(np.rint(by - at[1]).astype(int), 0, a.shape[0] - 1), np.clip(np.rint(bx - at[0]).astype(int), 0, a.shape[1] - 1)
            out[c][on] = a[i, j]
    return out


def _on(steps, m, at, size):
    """A small mask of the first picture, taken along through the steps, with room for where it went."""
    for s in steps:
        if s['kind'] == 'cover' or s['by'] != 'itself':
            continue
        x, y, w, h = s['_box']
        l, t, r, b = min(x, at[0]), min(y, at[1]), max(x + w, at[0] + m.shape[1]), max(y + h, at[1] + m.shape[0])
        if min(x + w, at[0] + m.shape[1]) <= max(x, at[0]) or min(y + h, at[1] + m.shape[0]) <= max(y, at[1]):
            continue
        big = np.zeros((b - t, r - l), np.float32)
        big[at[1] - t:at[1] - t + m.shape[0], at[0] - l:at[0] - l + m.shape[1]] = m
        got = _along(s, big, (l, t))
        if not got.any():
            raise ValueError('nothing is left of that part after the steps before this one')
        i, j = np.nonzero(got)
        m, at = got[i.min():i.max() + 1, j.min():j.max() + 1], (l + int(j.min()), t + int(i.min()))
    return m, at


def _points(steps, p):
    """Places of the first picture, taken along."""
    p = np.array(p, np.float64)
    for s in steps:
        if s['kind'] == 'cover' or s['by'] != 'itself':
            continue
        on = np.array([[float(_at(q['mask'], q['at'], np.array([[x]]), np.array([[y]]), cv2.INTER_LINEAR)[0, 0]) for q in s['pieces']] for x, y in p])
        for k, (row, xy) in enumerate(zip(on, p)):
            if row.max() > .25:
                p[k] = [float(v[0]) for v in _there(s['pieces'][int(row.argmax())], np.array([xy[0]]), np.array([xy[1]]))]
    return p


# ---- the call -----------------------------------------------------------------------------------

UNTOUCHED = 'no px changed, so none was asked about'
STALE = 'not counted again'


def _told(found, shot):
    """The count of new edges as the record keeps it: 'not known' in words where nobody could look, and never a 0, an empty list or nothing in its place."""
    first = repr(found).splitlines()[0]
    if not found.asked:                                                         # a step that changed nothing: nobody looked, and there was nothing to look at
        return dict(made=UNTOUCHED, carried=UNTOUCHED, at=UNTOUCHED, said=first)
    try:
        some = [[e.x, e.y, e.sides, e.kind, e.by] for e in found]
    except Unjudged:
        return dict(made='not known', carried='not known', at='not known', said=first)
    made = sum(e[3] == 'made' for e in some)
    return dict(made=made if shot else f'at least {made}', carried=len(some) - made if shot else 'not known', at=some or 'none, against the sharp shot', said=first)


class Retouched:
    """A finished picture with steps that can be taken out. `file`, `record`, `steps`, one dict each with name, mark, why, px and what it is made of; `edges`, the new hard edges of the last step; `cut_ends`, those of them where skin was cut and ends in the open, None where that is not known; `marks`
    [y, x], what each px is, by its place in captured, chosen, moved, drawn, drawn over pattern, ground; `shares`, px of each of these words. `where(x, y)`, `carry(a)`, `view(box)`, `without(step, out=)`."""

    _called = 'retouched picture'

    def __init__(self, what, where, out, why, by, joints, strength, under, along, light, pattern, sharp):
        if not str(why).strip():
            raise ValueError('say what was wrong: why="the foot is torn off"')
        if light not in ('own', 'place'):
            raise ValueError(f"light is 'own' or 'place', not {light!r}")
        if not 0 < strength <= 1:
            raise ValueError(f'strength goes from 0, as it lies, to 1, as joints= says; not {strength!r}')
        base, asked = _opened(what)
        a = _read(base)
        ask = _asked(where, by, joints, strength, under, along, light, pattern, str(why), max((s['n'] for s in asked), default=0) + 1, (a.shape[1], a.shape[0]), a.dtype)
        self._write(base, a, [*asked, ask], out, sharp, True)

    @classmethod
    def _again(cls, base, asked, out):
        """The picture made once more from the first one and what is left of the steps."""
        self = cls.__new__(cls)
        self._write(base, _read(base), asked, out, None, False)
        return self

    def _write(self, base, a, asked, out, sharp, counted):
        out, first, ground = _target(base, out), _read(base), _ground(a)
        size = a.shape[1], a.shape[0]
        self.edges, self.cut_ends, self.marks, self.steps = None, None, np.zeros(size[::-1], np.uint8), []
        shot = None if sharp is None else _picture(sharp, size)
        for ask in asked:
            s = _made(ask, self.steps, size)
            s['_box'] = _box(s, size)
            got = _do(a, s, ground)
            x, y, w, h = got['box']
            c, on = np.s_[y:y + h, x:x + w], got['mark'] > 0
            self.marks[c][on] = got['mark'][on]                                 # the last step that changed a px names it
            s['px'] = {word: int((got['mark'] == k).sum()) for k, word in enumerate(MARKS) if k and (got['mark'] == k).any()}
            if ask is asked[-1] and counted:
                giver = None if got['giver'] is None else np.clip(np.rint(got['giver']), 0, np.iinfo(a.dtype).max).astype(a.dtype)
                self.edges = new_edges(got['before'][..., :3], a[c][..., :3], None if shot is None else _laid_shot(shot, s, got, c), giver=giver, inside=on, corner=(x, y))
                self.cut_ends = _at_a_cut(self.edges, got.get('cuts', np.zeros((0, 2))))
                ask['new edges'] = _told(self.edges, shot is not None) | {'at a cut end': 'not known' if self.cut_ends is None else [[e.x, e.y, e.sides] for e in self.cut_ends] or ('none' if shot is not None else 'none named')}
                ask['held by the finish'] = 'not known'
            elif shot is not None:
                shot = _along(s, shot, (0, 0))
            self.steps.append(s)
        self._asked, self._size, self._base = asked, size, base
        differs = np.zeros(size[::-1], bool)
        for y in range(0, size[1], 512):
            differs[y:y + 512] = (a[y:y + 512] != first[y:y + 512]).any(-1)
        if stray := int((differs & (self.marks == 0)).sum()):
            raise RuntimeError(f'{stray} px that no step names came out changed, so nothing was written')
        self.marks[~differs] = 0
        self.shares = {w_: int((self.marks == k).sum()) for k, w_ in enumerate(MARKS) if k and (self.marks == k).any()}
        tiff = out.suffix.lower() != '.png'
        with closed.new(out) as part:
            part = pathlib.Path(part)
            Covering._write(base['path'], part, a, tiff)
            if (np.asarray(Covering._read(part, tiff)) != a).any():
                raise RuntimeError('the file does not hold what was made, so nothing was written')
            sha = ph.fingerprint(part)
            cv2.imencode('.png', self.marks)[1].tofile(part.with_name(out.stem + '.marks.png'))
            arrays = {}
            said = _packed([{**ask, **{k: s[k] for k in ('px', 'told', 'mark')}} for ask, s in zip(asked, self.steps)], arrays)
            with open(part.with_name(out.stem + '.retouch.npz'), 'wb') as f:
                np.savez_compressed(f, **arrays)
            part.with_name(out.stem + '.retouch.json').write_text(json.dumps(dict(
                file=out.name, sha256=sha, first=dict(file=_seen_from(base['path'], out.parent), sha256=base['sha256']), rule=RULE, px=self.shares, steps=said), indent=1), 'utf-8')
        self.file, self.record = str(out), str(out.with_name(out.stem + '.retouch.json'))

    # ---- asked afterwards

    def where(self, x, y=None, part=None):
        """The place in the first picture whose light lies at x, y now. `part`: the name of a part that lies there below another. Of a part itself: its middle."""
        if y is None:
            m, at = _crop(x, self._size)
            i, j = np.unravel_index(cv2.distanceTransform(np.pad(np.uint8(m > .5), 1), cv2.DIST_L2, 5).argmax(), np.add(m.shape, 2))
            return Place(at[0] + j - 1, at[1] + i - 1, 'captured', None)
        px, py, mark, by = float(x), float(y), 'captured', None
        for s in reversed(self.steps):
            X, Y = np.array([[px]]), np.array([[py]])
            if s['kind'] == 'cover':
                bx, by_, w, h = s['box']
                i, j = int(round(py)) - by_, int(round(px)) - bx
                if 0 <= i < h and 0 <= j < w and s['mask'][i, j] > .5:
                    dx, dy = s['said'].get('source') or (0, 0)
                    px, py, mark, by = px + dx, py + dy, s['mark'] if mark == 'captured' else mark, by or s['n']
                continue
            each, show = _masks(s, X, Y)
            k = int(np.argmax([m[0, 0] for m in each]))
            on = show[0, 0] > .5 and part is None or part is not None and part in s['names'] and each[s['names'].index(part)][0, 0] > .5
            if on:
                k = k if part is None else s['names'].index(part)
                px, py = (float(v[0, 0]) for v in _back(s['pieces'][k], X, Y))
                mark, by, part = s['mark'] if mark == 'captured' else mark, by or s['n'], None
                if s['by'] in ('other', 'given'):
                    break
            elif _cleared(s, X, Y)[0, 0] > .5 and part is None:
                mark, by = 'drawn' if mark == 'captured' else mark, by or s['n']
        if part is not None:
            raise LookupError(f'no part {part!r} lies at ({x}, {y}) by any step')
        return Place(px, py, mark, by)

    def carry(self, a):
        """A mask or a map of the first picture, [y, x] or [y, x, n], as it lies now. It goes with what was moved; what was drawn takes nothing along."""
        a = np.array(a)
        if a.shape[:2] != self._size[::-1]:
            raise ValueError(f'the map is {a.shape[1]} x {a.shape[0]}, and the picture {self._size[0]} x {self._size[1]}')
        for s in self.steps:
            a = _along(s, a, (0, 0))
        return a

    def view(self, box):
        """The picture at (x, y, width, height) in 8 bits: blue over what was moved, amber over what was drawn, green over another plane."""
        x, y, w, h = box
        a = np.asarray(Covering._read(pathlib.Path(self.file), self.file.lower().endswith(('.tif', '.tiff')))[y:y + h, x:x + w, :3])
        out, m = a.astype(np.float32) * (255 / np.iinfo(a.dtype).max), self.marks[y:y + h, x:x + w]
        for word, colour in (('moved', (70, 130, 255)), ('drawn', (255, 176, 40)), ('drawn over pattern', (255, 110, 30)), ('chosen', (60, 210, 120))):
            out[m == MARKS.index(word)] = out[m == MARKS.index(word)] * .55 + .45 * np.float32(colour)
        return np.uint8(out + .5)

    def without(self, step, *, out):
        """The picture made once more without a step, by its number, a list of numbers, or 'all'. A new file. The counts of new hard edges of the steps that came after it are not known then."""
        have = [s['n'] for s in self.steps]
        gone = have if isinstance(step, str) and step == 'all' else list(step) if isinstance(step, (list, tuple, set)) else [step]
        if wrong := [n for n in gone if n not in have]:
            raise ValueError(f'there is no step {wrong[0]!r}. The steps are {have}')
        first = min(gone, default=np.inf)                                       # a step before it stands on the same picture as ever, and keeps its count
        said = f'{STALE}: it was counted on a picture that still held step {first}'
        stale = {'new edges': dict(made='not known', carried='not known', at='not known', said=said, **{'at a cut end': 'not known'})}
        return Retouched._again(self._base, [s if s['n'] < first else s | stale for s in self._asked if s['n'] not in gone], out)

    def __repr__(self):
        W, H = self._size
        out = [f'{pathlib.Path(self.file).name}: {len(self.steps)} step{"s" * (len(self.steps) != 1)}; ' + (', '.join(f'{n} px {w} ({100 * n / W / H:.2f} %)' for w, n in self.shares.items()) or 'nothing differs from the first picture')]
        for s in self.steps:
            told = f'  {s["n"]}. {s["name"]}: {s["mark"]}' + (f', {s["from"]}' if s.get('from') else '') + f'. {s["why"]}'
            for more in s.get('told', []):
                told += f'\n     {more}'
            out.append(told)
        if self.edges is not None:
            out.append('  ' + repr(self.edges).replace('\n', '\n  '))
            if self.cut_ends:
                out.append('  At a cut end, where skin was cut and now ends in the open: ' + ', '.join(f'({e.x}, {e.y}), {e.sides} sides' for e in self.cut_ends))
            out.append('  Which px a finish held in this light is not known.')
        elif self._asked:
            old = [str(s['n']) for s in self._asked if s['new edges']['said'].startswith(STALE)]
            out.append(f'  New hard edges: not known for step {", ".join(old)}, {STALE} since a step before was taken out. new_edges(first picture, this one, sharp=...) counts them' if old else
                       '  New hard edges: what was counted at each step stands, for nothing before it was taken out')
        else:
            out.append('  No step is left: this is the first picture again')
        return '\n'.join([*out, f'the record: {self.record}'])


def _asked(where, by, joints, strength, under, along, light, pattern, why, n, size, dtype):
    """What the call was asked, in numbers and small arrays, every place that of the FIRST picture but for joints=, which are where the part shall lie. A step is built from this each time the picture is made."""
    named = hasattr(where, 'step') and bool(getattr(where, 'name', None))
    ask = dict(n=n, why=why, strength=float(strength), light=light, pattern=pattern, along=None if along is None else J.chain(along, 'line').tolist())
    if not named or by is None and joints is None and where.joints is None:
        if by is not None or joints is not None:
            raise ValueError("a part is turned or drawn by its name and its joints: field(file, 'left foot', points, joints=[(x, y), ...])")
        _idle('a cover takes its skin and its light from near by', **{'strength=': strength != 1, 'under=': under is not None, 'light=': light != 'own'})
        if named:
            m, at = _crop(where, size)
        else:
            (x, y, _, _), m = Covering._mask(where, *size)
            at = x, y
        return ask | dict(kind='cover', name=where.name if named else 'a crumb' if isinstance(where, Crumb) else 'a fault', mask=m, at=_ints(at))
    if along is not None:
        raise ValueError('along= is for a cover: name the fault alone, without by= and joints=')
    _idle('a part that is laid is no cover', **{'pattern=': pattern is not None})
    if where.joints is None and joints is None:
        raise ValueError(f'{where.name!r} has no joints: field(..., joints=[(x, y), ...]) names them, from the end where it hangs on to its tip')
    if by is None and joints is None:
        raise ValueError(f'say where {where.name!r} shall go, joints=, or what shall lie there, by=retouch.twin(part). To cover it with skin from near by, hand in its mask without joints')
    part = lambda p: dict(name=p.name, joints=None if p.joints is None else J.chain(p.joints).tolist(), **dict(zip(('mask', 'at'), _small(p, size))))
    itself = by is None or by is where
    goes = [where.name, *(where.body.held(where.name) if itself and where.body is not None else [])]     # what hangs on a part goes along when it turns, and stays when another is laid in its place
    ask |= dict(kind='lay', name=where.name, where=part(where), to=None if joints is None else J.chain(joints).tolist(), held=[], giver=None,
                under=_on_top(where, goes, part) if under is None else [part(p) | dict(over=None) for p in (under if isinstance(under, (list, tuple)) else [under])], stays=_stays(where, goes, size))
    ask['where']['hidden'] = _hidden(where, goes, ask['where'], size)
    if itself:
        if where.joints is None:
            raise ValueError(f'{where.name!r} has no joints, so nothing says how it turns: field(..., joints=[(x, y), ...])')
        if joints is None:
            raise ValueError(f'say where the joints of {where.name!r} shall lie: joints=[(x, y), ...]')
        if len(where.joints) != len(joints):
            raise ValueError(f'{where.name!r} has {len(where.joints)} joints, and joints= names {len(joints)}')
        return ask | dict(by='itself', who='', mark='moved', held=[(p := part(where.body[name])) | dict(hidden=_hidden(where.body[name], goes, p, size)) for name in goes[1:]])
    by = by if isinstance(by, By) else By('part', by)
    ask |= dict(by=by.kind, who=by.who, mark=by.mark)
    if by.kind == 'given':
        if by.light.ndim != 3 or by.light.shape[2] != 3:
            raise ValueError(f'given light is [y, x, 3], not {by.light.shape}')
        _idle('given light is laid as you hand it in, at the place that at= names', **{'joints=': joints is not None, 'strength=': strength != 1, 'light=': light != 'own'})
        codes, depth = _codes(by.light, dtype, 'the light that you give')
        return ask | dict(giver=[codes, _ints(by.at)], depth=depth)
    lender = by.part
    if getattr(lender, 'joints', None) is None:
        raise ValueError('the part that lends its light has no joints: field(..., joints=[...]) names them, the same ones as here and in the same order')
    if len(lender.joints) != len(joints if joints is not None else where.joints):
        raise ValueError(f'{lender.name!r} has {len(lender.joints)} joints, and they are laid onto {len(joints if joints is not None else where.joints)}: name the same stretch on both')
    if where.joints is None or joints is not None and len(joints) != len(where.joints):
        _idle(f'{where.name!r} itself has not as many joints as joints= names, so there is no way from as it lies to there', **{'strength=': strength != 1})
    if by.kind != 'other':
        return ask | dict(lender=part(lender))
    src = _read(dict(path=pathlib.Path(by.file)))
    m, at = _crop(lender, (src.shape[1], src.shape[0]))
    l, t = max(at[0] - ROOM, 0), max(at[1] - ROOM, 0)
    src, depth = _codes(src[t:at[1] + m.shape[0] + ROOM, l:at[0] + m.shape[1] + ROOM, :3], dtype, pathlib.Path(by.file).name)
    return ask | dict(lender=dict(name=lender.name, joints=J.chain(lender.joints).tolist(), mask=m, at=_ints(at)), giver=[np.array(src), [l, t]], depth=depth)


def _idle(because, **asked):
    """Refuses what a step would do nothing with: dropped in silence it would seem to be done."""
    if some := [k for k, on in asked.items() if on]:
        raise ValueError(f'{because}: {" and ".join(some)} would do nothing here. Leave {"it" if len(some) == 1 else "them"} out')


def _codes(light, dtype, whose):
    """(light in the codes of the picture, what is told of it). 8 bits and 16 show the same light at 257 times the code; other numbers say not what they mean, and are refused."""
    if light.dtype == dtype:
        return light, None
    if light.dtype not in (np.uint8, np.uint16):
        raise ValueError(f'{whose}: {light.dtype}. Light comes as the codes of a finished picture, in uint8 or uint16')
    bits = [8 * np.dtype(d).itemsize for d in (light.dtype, dtype)]
    out = light.astype(np.uint16) * 257 if bits[1] == 16 else np.rint(light / 257)
    return out.astype(dtype), f'{whose}: {bits[0]} bits, brought to the {bits[1]} of this picture' + ', so a smooth place may show steps' * (bits[1] > bits[0])


def _on_top(part, goes, cut):
    """What stays and lies on top of a part or of what goes along, by the order that the body names: each with the pieces that it lies over, 0 for the part itself. Nothing for a part of no body."""
    if part.body is None:
        return []
    names = list(part.body)
    over = {n: [k for k, g in enumerate(goes) if names.index(g) < names.index(n)] for n in names if n not in goes}
    return [cut(part.body[n]) | dict(over=k) for n, k in over.items() if k]


def _hidden(part, goes, small, size):
    """Which px of a part's own mask show another part, one that stays and lies on top of it: they are not the part's, and stay as they are when it leaves. None for none."""
    from .field import cut
    x, y = small['at']
    h, w = small['mask'].shape
    out = np.zeros((h, w), bool)
    names = [] if part.body is None else list(part.body)
    for n in [n for n in names[names.index(part.name) + 1:] if n not in goes] if names else []:
        out |= np.asarray(cut(part.body[n], (x, y, w, h))) > .5
    return out if out.any() else None


def _stays(part, goes, size):
    """What the other parts of its body cover, round a part and all that goes along with it: a mask and where it stands. None for a part of no body."""
    if part.body is None:
        return None
    from .field import cut
    boxes = [(at, np.add(at, m.shape[::-1])) for m, at in (_small(part.body[n], size) for n in goes)]
    x, y = (max(int(min(a[k] for a, _ in boxes)) - ROOM, 0) for k in (0, 1))
    w, h = min(int(max(b[0] for _, b in boxes)) + ROOM, size[0]) - x, min(int(max(b[1] for _, b in boxes)) + ROOM, size[1]) - y
    out = np.zeros((h, w), np.float32)
    for n in part.body:
        if n not in goes:
            out = np.maximum(out, np.asarray(cut(part.body[n], (x, y, w, h)), np.float32))
    return dict(mask=out, at=[x, y])


def _ints(at):
    return [int(v) for v in at]


def _small(part, size):
    m, at = _crop(part, size)
    return m, _ints(at)


def _made(ask, steps, size):
    """The step that was asked, on the picture as the steps before it left it."""
    out = {k: ask[k] for k in ('n', 'kind', 'name', 'why', 'light', 'pattern', 'along')}
    if ask['kind'] == 'cover':
        m, at = _on(steps, ask['mask'], ask['at'], size)
        return out | dict(by='near', mark='drawn', box=[*_ints(at), m.shape[1], m.shape[0]], mask=m, told=[])
    lies = lambda p: _on(steps, p['mask'], p['at'], size)
    where, told, names = ask['where'], [ask['depth']] if ask.get('depth') else [], [ask['name']]
    here = _points(steps, where['joints']) if where['joints'] else None
    to = np.array(ask['to'], np.float64) if ask['to'] else here
    own, clear, said = lies(where), [], ''

    def leaves(p, m):
        """Where a part is taken away: not where another one hides it."""
        if p.get('hidden') is not None:
            left = np.where(p['hidden'], 0, p['mask']).astype(np.float32)
            if not left.any():
                return
            m = _on(steps, left, p['at'], size)
        clear.append(m)
    leaves(where, own)
    if ask['by'] == 'itself':
        miss = np.abs(J.lengths(to) - J.lengths(here)) if len(to) > 1 else np.zeros(1)
        stretch = bool(miss.max() > KEEPS)
        if stretch:
            k = int(miss.argmax())
            told.append(f'joints= makes bone {k + 1} {J.lengths(to)[k]:.0f} px long, and it was {J.lengths(here)[k]:.0f}: so it is stretched')
        to = J.posed(here, to, ask['strength'], stretch)
        pieces, bend = [_piece(own, here, to)], J.Bend(here, to)
        for p in ask['held']:                                                   # what hangs on it turns as one stiff piece with the bone where it hangs
            m = lies(p)
            root = _points(steps, p['joints'][:1])[0] if p['joints'] else here[-1]
            pieces.append(_piece(m, here, to, bone=bend.bone(*root)))
            leaves(p, m)
            names.append(p['name'])
        if len(names) > 1:
            told.append('with it went ' + ', '.join(names[1:]))
        if len(to) > 1:
            told.append('turned by ' + ', '.join(f'{v:+.0f}' for v in J.turns(here, to)) + ' degrees')
        if tight := J.Bend(here, to, pieces[0]['half']).tight:
            told.append('at joint ' + ', '.join(str(k + 1) for k in tight) + ' the part is too wide for its bend, so its inner side folds over: look there')
    elif ask['by'] == 'given':
        said, pieces = f'light by {ask["who"]}', [_piece(own, np.zeros((1, 2)), np.zeros((1, 2)))]
    else:
        lender = ask['lender']
        own = ask['by'] == 'other'                                              # another animal's picture has no steps of this one
        m, p = ((lender['mask'], lender['at']), np.array(lender['joints'])) if own else (lies(lender), _points(steps, lender['joints']))
        said = f'from {lender["name"]}' + {'twin': ', mirrored', 'part': '', 'other': f' of another animal, {ask["who"]}'}[ask['by']]
        if here is not None and len(here) == len(to):
            to = J.posed(here, to, ask['strength'], True)
        pieces = [_piece(m, p, to, mirror=ask['by'] == 'twin')]
    under = []
    for p in ask['under']:
        try:
            under.append((*lies(p), p.get('over'), p['name']))
        except ValueError:                                                      # an upper part of which the steps before left nothing hides nothing
            if p.get('over') is None:
                raise
    return out | dict(by=ask['by'], mark=ask['mark'], names=names, clear=clear, pieces=pieces, giver=ask['giver'], under=under, stays=lies(ask['stays']) if ask['stays'] else None, told=told, **{'from': said})


def _piece(m, p, q, bone=None, mirror=False):
    p = np.array(p, np.float64)
    half = J.widths(m[0], m[1], p)
    if mirror:
        p[:, 0] *= -1
    return dict(mask=m[0], at=[int(v) for v in m[1]], p=p.tolist(), q=np.asarray(q, np.float64).tolist(), bone=bone, mirror=mirror, half=half)


# ---- files --------------------------------------------------------------------------------------

def _kind(path):
    if path.suffix.lower() not in ('.tif', '.tiff', '.png'):
        raise ValueError(f'{path.name}: a TIFF or a PNG can be retouched. A JPEG would change everywhere when it is written again')
    return path.suffix.lower() != '.png'


def _read(base):
    a = np.array(Covering._read(base['path'], _kind(base['path'])))
    if a.dtype not in (np.uint8, np.uint16) or a.ndim != 3:
        raise ValueError(f'{base["path"].name} holds {a.dtype} {a.shape}. Three colours in 8 or 16 bits can be retouched')
    return a


def _picture(what, size):
    a = what.codes if hasattr(what, 'codes') else what if isinstance(what, np.ndarray) else _read(dict(path=pathlib.Path(what)))
    if a.shape[1::-1] != size:
        raise ValueError(f'sharp= is a picture of {a.shape[1]} x {a.shape[0]}, and this one has {size[0]} x {size[1]}')
    return a[..., :3]


def _laid_shot(shot, step, got, c):
    """The sharp shot, taken along as the light was."""
    here = np.asarray(shot[c])
    if got['giver'] is None or step['kind'] == 'lay' and step['by'] in ('other', 'given'):
        return here
    out = np.array(shot[c])
    if step['kind'] == 'cover':
        dx, dy = step['said']['source']
        y, x = c[0].start + dy, c[1].start + dx
        got_ = np.asarray(shot[max(y, 0):y + here.shape[0], max(x, 0):x + here.shape[1]])
        return np.where((got['show'] > 0)[..., None], got_, here) if got_.shape == here.shape else here
    X, Y = _grid(got['box'])
    each, _ = _masks(step, X, Y)
    who = np.argmax(each, 0)
    for k, p in enumerate(step['pieces']):
        bx, by = _back(p, X, Y)
        l, t = max(int(bx.min()) - 8, 0), max(int(by.min()) - 8, 0)
        v = _at(np.array(shot[t:int(by.max()) + 9, l:int(bx.max()) + 9], np.float32), (l, t), bx, by, cv2.INTER_LANCZOS4, None)
        on = (who == k) & (got['show'] > 0)
        out[on] = np.clip(np.rint(v[on]), 0, np.iinfo(out.dtype).max)
    return out


def _opened(what):
    """(the first picture, the steps that made this one of it)."""
    if isinstance(what, Retouched):
        what = what.file
    if isinstance(what, ph.Stack):
        raise ValueError('a finished picture is retouched, and no photograph: develop(S, out=...) writes one')
    path = pathlib.Path(what)
    if not path.is_file():
        raise FileNotFoundError(f'{path} is no file')
    if _kind(path) and ph.is_master(path):
        raise ValueError('a retouch belongs on the finished picture, and not into the master: develop(S, out=...) writes one')
    note, sha = ph.read(path.with_name(path.stem + '.retouch.json'), {}), ph.fingerprint(path)
    if not note or note.get('sha256') != sha:                                   # a bare picture, or one that somebody changed since: it is a first picture itself
        return dict(path=path, sha256=sha), []
    if note.get('rule') != RULE:
        raise ValueError(f'{path.name} was made by another rule of the bones, {note.get("rule")!r}, and this bench has {RULE!r}: take the file as a bare picture, under another name')
    first = pathlib.Path(os.path.normpath(path.parent / note['first']['file']))
    if not first.is_file() or ph.fingerprint(first) != note['first']['sha256']:
        raise FileNotFoundError(f'the first picture of {path.name}, {first.name}, is not where it lay, or was changed. Without it no step can be done again. Put it back, or take a copy of {path.name} under another name as a bare picture')
    with np.load(path.with_name(path.stem + '.retouch.npz')) as z:
        steps = _unpacked(note['steps'], z)
    return dict(path=first, sha256=note['first']['sha256']), steps


def _target(base, out):
    out = pathlib.Path(out)
    if _kind(out) != _kind(base['path']):
        raise ValueError(f'the new file is of the same kind as the old one, {base["path"].suffix}, not {out.suffix}')
    closed.refuse(out)
    if out.parent.is_dir() and any(p.suffix.lower() in ('.tif', '.tiff') and ph.is_master(p) for p in out.parent.iterdir()):
        raise ValueError(f'{out.parent} holds a master. Nothing is written beside a master; name a folder of your own.')
    for p in (out, *(out.with_name(out.stem + e) for e in ('.retouch.json', '.retouch.npz', '.marks.png'))):
        if p.exists():
            raise FileExistsError(f'{p} is there already. Name a new file')
    return out


def _seen_from(path, folder):
    try:
        return pathlib.Path(os.path.relpath(path, folder)).as_posix()
    except ValueError:                                                          # on another drive
        return str(path)


def _packed(what, arrays):
    if isinstance(what, np.ndarray):
        arrays[f'a{len(arrays)}'] = what
        return {'array': f'a{len(arrays) - 1}'}
    if isinstance(what, dict):
        return {k: _packed(v, arrays) for k, v in what.items()}
    if isinstance(what, (list, tuple)):
        return [_packed(v, arrays) for v in what]
    return what.item() if isinstance(what, np.generic) else what


def _unpacked(what, arrays):
    if isinstance(what, dict):
        return arrays[what['array']] if set(what) == {'array'} else {k: _unpacked(v, arrays) for k, v in what.items()}
    return [_unpacked(v, arrays) for v in what] if isinstance(what, list) else what
