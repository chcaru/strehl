"""One row of a finish, in a process of its own: `remake.py` starts it, and nobody else. `python rows.py JOB.json`

The guard comes before anything that takes memory: over it an array is refused, and the row ends; it never takes the PC's. Then the
row's program runs as it stands, and may open no file that the row does not name. That is no cage, for a program can do more than
open files; it is a check that a finish says all that it is made from. Or the row is one of the checks below."""
import json
import os
import pathlib
import re
import sys

ROUND, FAR = 14, 20                                     # the thing under a fill: px round it, px searched
NEAR = 6                                                # px round a named source that a program may have copied instead
REACH = 8                                               # px round what a fill copies that its soft edge copies too
GROWN, PIECE, SHOWN = 2, 60, 8                          # the outline: px beyond the chosen one; a piece of so many px, over so many of 255
DN = 14848.                                             # steps of the sensor from black to white


def guard(gb):
    """This process may take so much memory and no more. Before numpy is loaded, for each thread of that keeps some."""
    for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS'):
        os.environ[k] = '4'
    if os.name != 'nt':
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (int(gb * 2 ** 30),) * 2)
        return None
    import ctypes
    from ctypes import wintypes as W
    api = ctypes.WinDLL('kernel32', use_last_error=True)

    class Limits(ctypes.Structure):                     # JOBOBJECT_EXTENDED_LIMIT_INFORMATION, as in pace.py
        _fields_ = [('times', ctypes.c_int64 * 2), ('flags', W.DWORD), ('sets', ctypes.c_size_t * 2), ('programs', W.DWORD),
                    ('affinity', ctypes.c_size_t), ('priority', W.DWORD), ('scheduling', W.DWORD),
                    ('io', ctypes.c_uint64 * 6), ('memory', ctypes.c_size_t * 4)]
    api.CreateJobObjectW.restype, api.CreateJobObjectW.argtypes = W.HANDLE, [ctypes.c_void_p, W.LPCWSTR]
    api.SetInformationJobObject.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]
    api.AssignProcessToJobObject.argtypes = [W.HANDLE, W.HANDLE]
    api.GetCurrentProcess.restype = W.HANDLE
    limits = Limits(flags=0x100)                        # JOB_OBJECT_LIMIT_PROCESS_MEMORY
    limits.memory[0] = int(gb * 2 ** 30)
    job = api.CreateJobObjectW(None, None)
    if not (job and api.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits))
            and api.AssignProcessToJobObject(job, api.GetCurrentProcess())):
        raise ctypes.WinError(ctypes.get_last_error())
    return job                                          # the handle lives as long as the process


def peak():
    if os.name == 'nt':
        import psutil
        return psutil.Process().memory_info().peak_pagefile / 2 ** 30
    import resource
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2 ** 20


class Unnamed(PermissionError):
    """A file that the row does not name."""


def only(work, program, reads, outside):
    """From now on this process opens of the work folder what the row reads and what it wrote itself, and of the rest of the PC
    Python's own files, the finish's programs and what stands in `outside`."""
    real = lambda p: os.path.normcase(os.path.realpath(p))
    work, own = real(work), {real(p) for p in outside}
    named = {real(os.path.join(work, n)) for n in reads}
    roots = tuple(real(p) + os.sep for p in {sys.prefix, sys.base_prefix, sys.exec_prefix, os.path.dirname(os.__file__),
                                            *(p for p in sys.path if p and os.path.isdir(p)), str(program)})

    def ask(path, writes):
        at = real(path)
        if at in own and not writes or at in named:
            return
        if at.startswith(work + os.sep):
            if writes or not os.path.exists(at):        # over a file of an earlier row: remake.py sees it by its fingerprint
                if writes:
                    named.add(at)
                return
            raise Unnamed(f'UNNAMED: it opens {os.path.relpath(at, work)}, which its row does not read')
        if at.startswith(roots) and not writes:
            return
        raise Unnamed(f'UNNAMED: it {"writes" if writes else "opens"} {pathlib.Path(at).name}, a file outside its work folder that no row names')

    def heard(event, given):
        if event == 'open' and isinstance(given[0], (str, bytes)) and given[0] not in ('nul', 'NUL', os.devnull):
            mode, flags = given[1] or '', given[2] or 0
            ask(os.fsdecode(given[0]), bool(set(mode) & set('wax+')) if mode else bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)))
        elif event in ('os.link', 'os.rename') and isinstance(given[0], (str, bytes)):
            ask(os.fsdecode(given[0]), False)
    import cv2                                          # it opens files without a word to Python
    read, write = cv2.imread, cv2.imwrite
    cv2.imread = lambda f, *a, **k: (ask(f, False), read(f, *a, **k))[1]
    cv2.imwrite = lambda f, *a, **k: (ask(f, True), write(f, *a, **k))[1]
    sys.addaudithook(heard)


# ---- the checks: `work` is the folder, `kept` what the finish keeps of the chosen picture --------------------------------

def _pieces(m, lab, st, mid):
    """The pieces of a map that are large enough to be seen, the largest first, each by a place of its own: a ring and
    what stands in it have one middle."""
    out, seen = [], set()
    for i in range(1, len(st)):
        if st[i, 4] < PIECE:
            continue
        x, y, w, h = (int(v) for v in st[i, :4])
        at = [int(mid[i][0]), int(mid[i][1])]
        while tuple(at) in seen:
            at[0] += 1
        seen.add(tuple(at))
        here = lab[y:y + h, x:x + w] == i
        out.append({'x': at[0], 'y': at[1], 'px': int(st[i, 4]), 'box': [x, y, w, h], 'most': int(m[y:y + h, x:x + w][here].max()), 'i': i})
    return sorted(out, key=lambda q: -q['px'])


def held(work, job):
    """The outline against the chosen one, both ways. Beyond it, grown by 2 px: cut off, but for the pieces in `free`, each with 6 px round it
    and nothing of another piece. `missing`: what the chosen picture shows (`shown`), over 8 of 255, and what is black here with 2 px round it; so dark skin
    whose edge lies a little further in is none. `whole` is the outline before somebody took a hair off. Every piece that is large
    enough to be seen is told."""
    import cv2
    import numpy as np
    from PIL import Image
    near = lambda m, d=GROWN: cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * d + 1,) * 2))
    over = lambda a, b: (a - np.minimum(a, b))
    parts = lambda m: cv2.connectedComponentsWithStats((m > SHOWN).astype(np.uint8), connectivity=8)[1:]
    a, top = np.load(work / job['file']), np.asarray(Image.open(job['chosen']))
    if a.shape != top.shape:
        raise ValueError(f'the chosen outline is {top.shape[::-1]}, and this one {a.shape[::-1]}')
    lack = np.zeros((1, 1), np.uint8)
    if job.get('shown'):
        lack = np.asarray(Image.open(job['shown'])).astype(np.uint8) * 255
        lack[near(np.load(work / job['whole'])) > SHOWN] = 0
    missing = _pieces(lack, *parts(lack))
    del lack
    top = near(top)
    more = over(a, top)
    lab, st, mid = parts(more)
    pieces = _pieces(more, lab, st, mid)
    del more
    for q in pieces:
        if [q['x'], q['y']] in job.get('free', []):
            x, y, w, h = q['box']
            at = np.s_[max(y - 6, 0):y + h + 6, max(x - 6, 0):x + w + 6]
            here = lab[at]
            others = np.isin(here, [o['i'] for o in pieces if o is not q])
            top[at][(near((here == q['i']).astype(np.uint8), 6) > 0) & ~others] = 255
    if job.get('out'):
        np.save(work / job['out'], np.minimum(a, top))
    return {'pieces': pieces, 'missing': missing, 'px held': int((a > top).sum())}


def found(work, job):
    """What the finder found, thing by thing; and those that are to be left alone taken off its map: the same as if it had not found
    them. `step`: px of the photograph under one of the map."""
    import cv2
    import numpy as np
    d, k = np.load(work / job['file']), job['step']
    n, lab, st, mid = cv2.connectedComponentsWithStats(d)
    things = [{'x': int(mid[i][0] * k), 'y': int(mid[i][1] * k), 'px': int(st[i, 4]) * k * k} for i in range(1, n)]
    for x, y in job.get('leave', []):
        i = min(range(1, n), key=lambda i: abs(mid[i][0] * k - x) + abs(mid[i][1] * k - y))
        d[lab == i] = 0
    if job.get('leave'):
        np.save(work / job['file'], d)
    return {'things': things}


def _cut(m, x, y, w, h):
    """A box of a picture; what lies beyond its edge is black."""
    import numpy as np
    out = np.zeros((h, w, *m.shape[2:]), np.float32)
    got = np.asarray(m[max(y, 0):max(y + h, 0), max(x, 0):max(x + w, 0)])
    out[max(-y, 0):max(-y, 0) + got.shape[0], max(-x, 0):max(-x, 0) + got.shape[1]] = got
    return out


def alike(work, job):
    """The thing under each fill, this merge against the chosen one: does it lie where it lay? The light of its box and 14 px round
    it, in stops, blurred by a pixel: how far it moved, by the best likeness, and the likeness where it stands."""
    import cv2
    import numpy as np
    light, kept, out = np.load(work / job['file'], mmap_mode='r'), np.load(job['chosen']), []
    q = lambda m: cv2.GaussianBlur(np.log2(np.maximum(m.astype(np.float32) * DN, 0) + 4), (0, 0), 1)
    for name, (x, y) in job['things'].items():
        was = kept[name]
        h, w = was.shape
        dx = job.get('off', 0)                          # the control: the same things, looked for so many px beside
        is_ = _cut(light, x + dx, y, w, h).mean(-1)
        t = cv2.matchTemplate(q(was), q(is_)[FAR:-FAR, FAR:-FAR], cv2.TM_CCOEFF_NORMED)
        best = np.unravel_index(int(t.argmax()), t.shape)
        out.append({'name': name, 'moved': [FAR - int(best[1]), FAR - int(best[0])], 'like': round(float(t[FAR, FAR]), 3)})
    return {'things': out}


def copied(work, job):
    """What each fill copies, this merge against the chosen one. The grain comes whole from one place, so what is new there is drawn a second
    time. In stops, blurred by a pixel, each colour by itself: the likeness of what is left without its mean, in form and in strength.
    Only of the px that it copies, by its mask, and REACH px round them."""
    import cv2
    import numpy as np
    light, kept, out = np.load(work / job['file'], mmap_mode='r'), np.load(job['chosen']), []
    mask, near = np.load(work / job['mask'], mmap_mode='r'), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * REACH + 1,) * 2)
    q = lambda m: cv2.GaussianBlur(np.log2(np.maximum(m.astype(np.float32) * DN, 0) + 4), (0, 0), 1)
    for name, (x, y, dx, dy) in job['things'].items():
        was = kept[f'{name} source']
        h, w = was.shape[:2]
        on = cv2.dilate((_cut(mask, x, y, w, h) > 0).astype(np.uint8), near) > 0
        a, b = (q(m)[on] for m in (was, _cut(light, x + dx, y + dy, w, h)))
        a, b = a - a.mean(0), b - b.mean(0)
        like = 2 * (a * b).sum(0) / ((a * a).sum(0) + (b * b).sum(0) + 1e-9)
        out.append({'name': name, 'like': round(float(like.min()), 3)})
    return {'things': out}


def truly(work, job):
    """Did each fill copy the place that its list names? The fine drawing that a row laid, against that of the source: the likeness of the two in
    form, grey, in stops, without what is wider than some 4 px, over the px of the fill but its soft edge. The same is asked of every
    place up to 6 px beside the source, and `best` is the way from the named source to the likeliest: 0, 0 for a program that tells the truth."""
    import cv2
    import numpy as np
    was, now, mask = (np.load(work / job[k], mmap_mode='r') for k in ('was', 'now', 'mask'))
    things, out = _boxed(np.asarray(mask), job['things']), []

    def fine(m, on):
        """Of the px of the fill alone: what lies round them is another thing here than there."""
        m, w = np.log2(np.maximum(m.mean(-1) * DN, 0) + 4), on.astype(np.float32)
        near, wide = (cv2.GaussianBlur(m * w, (0, 0), s)[on] / cv2.GaussianBlur(w, (0, 0), s)[on] for s in (.7, 4))
        return near - wide
    for name, t in things.items():
        (x, y, w, h), (dx, dy) = t['box'], t['source']
        on = (_cut(mask, x, y, w, h) > 0).astype(np.uint8)
        on = (cv2.erode(np.pad(on, 1), np.ones((3, 3), np.uint8), iterations=3)[1:-1, 1:-1] if on.sum() > 400 else on) > 0
        laid, there = fine(_cut(now, x, y, w, h), on), _cut(was, x + dx - NEAR, y + dy - NEAR, w + 2 * NEAR, h + 2 * NEAR)
        like = {}
        for a in range(-NEAR, NEAR + 1):
            for b in range(-NEAR, NEAR + 1):
                one = fine(there[NEAR + b:NEAR + b + h, NEAR + a:NEAR + a + w], on)
                like[a, b] = float(np.corrcoef(laid, one)[0, 1]) if min(laid.std(), one.std()) > 1e-6 else 0.
        best = max(like, key=lambda q: (like[q], -abs(q[0]) - abs(q[1])))
        out.append({'name': name, 'x': t['x'], 'y': t['y'], 'like': round(like[0, 0], 3), 'best': list(best), 'there': round(like[best], 3)})
    return {'things': out}


def _boxed(mask, things):
    """Each thing with its box: its own, or that of the piece of the mask that lies nearest."""
    if not all('box' in t for t in things.values()):
        import cv2
        n, lab, st, mid = cv2.connectedComponentsWithStats(mask)
        for i in range(1, n):
            things[min(things, key=lambda t: abs(things[t]['x'] - mid[i][0]) + abs(things[t]['y'] - mid[i][1]))]['box'] = [int(v) for v in st[i, :4]]
    return things


def print_of(work, job):
    """The light round each fill, for `alike` on another merge, and the light that it copied, for `copied`: {name: [x, y]}, the corner of
    each piece, and the pieces in a file. `parts`: for each row of fills its light, its mask and its things, {name: {x, y, source, box}}:
    the way to what it copied, none for a place that is cut; and its box, or it is the piece of the mask that lies nearest."""
    import numpy as np
    at, keep, P = {}, {}, ROUND + FAR
    fine = lambda m: np.float16(2.) ** np.float16(np.round(np.log2(np.maximum(m, 1e-6)) * 32) / 32)       # to a fiftieth of its light: smaller
    for part in job['parts']:
        light, things = np.load(work / part['file'], mmap_mode='r'), part['things']
        if part.get('mask'):
            things = _boxed(np.load(work / part['mask']), things)
        for name, t in things.items():
            x, y, w, h = t['box']
            at[name] = [x - P, y - P]
            keep[name] = fine(_cut(light, x - P, y - P, w + 2 * P, h + 2 * P).mean(-1))
            if t.get('source'):
                dx, dy = t['source']
                keep[f'{name} source'] = fine(_cut(light, x + dx - REACH, y + dy - REACH, w + 2 * REACH, h + 2 * REACH))
    np.savez_compressed(job['out'], **keep)
    return {'things': at}


def lit(work, job):
    """Where the finished picture shows something, over 8 of 255 in one colour, as a map of the whole merge: black and white, one bit."""
    import numpy as np
    import tifffile
    from PIL import Image
    a, (x0, y0) = tifffile.imread(work / job['file']).max(-1) > SHOWN * 257, _corner(work, job)
    h, w = np.load(work / job['body'], mmap_mode='r').shape
    m = job['margin'] or 0
    out = np.zeros((h + 2 * m, w + 2 * m), bool)
    out[y0 + m:y0 + m + a.shape[0], x0 + m:x0 + m + a.shape[1]] = a
    Image.fromarray(out[m:m + h, m:m + w]).save(job['out'], optimize=True)
    return {}


def turned(work, job):
    """How many px of the upright picture are not those of the merge, bit for bit."""
    import numpy as np
    import tifffile
    m, up, off = tifffile.memmap(job['merge'], mode='r'), np.rot90(np.load(work / job['file'], mmap_mode='r'), -job['turn']), 0
    if m.shape != up.shape or m.dtype != up.dtype:
        return {'px': int(np.prod(m.shape[:2]))}
    for y in range(0, len(m), 256):
        a, b = (np.ascontiguousarray(v[y:y + 256]).view(np.uint32) for v in (m, up))
        off += int((a != b).any(-1).sum())
    return {'px': off}


def changed(work, job):
    """Whether the light that a row gives differs from the light it took only where its mask says so, and how many px that is. `bits`: so
    many of the last steps of a number are no difference: a program that counts in DN and back changes the last one. `moved`: the px whose
    light went by over a hundredth and over a tenth of a DN, for a mask may name more than it lights."""
    import numpy as np
    a, b, m = (np.load(work / job[k], mmap_mode='r') for k in ('was', 'now', 'mask'))
    outside = inside = moved = 0
    for y in range(0, len(a), 512):
        u, v = np.asarray(a[y:y + 512]), np.asarray(b[y:y + 512])
        d = (np.abs(u - v) > job.get('bits', 0) * np.spacing(np.abs(u))).any(-1)
        outside += int((d & (np.asarray(m[y:y + 512]) == 0)).sum())
        inside += int((np.asarray(m[y:y + 512]) != 0).sum())
        moved += int((np.abs(u - v) > .01 * np.abs(u) + .1 / DN).any(-1).sum())
    return {'outside': outside, 'px': inside, 'moved': moved}


def back(work, job):
    """Some of the hairs that were given back are taken off the outline again: what the row changed, piece by piece, goes with the
    hair that lies nearest."""
    import cv2
    import numpy as np
    a, was = np.load(work / job['file']), np.load(work / job['was'])
    n, lab, st, mid = cv2.connectedComponentsWithStats((a != was).astype(np.uint8), connectivity=8)
    gone = 0
    for i in range(1, n):
        x, y = min(job['all'], key=lambda t: (t[0] - mid[i][0]) ** 2 + (t[1] - mid[i][1]) ** 2)
        if [x, y] in job['off']:
            a[lab == i] = np.minimum(a, was)[lab == i]
            gone += int(st[i, 4])
    np.save(work / job['file'], a)
    return {'px': gone}


def _map(file):
    import cv2
    import numpy as np
    m = cv2.imread(str(file), 0) if str(file).endswith('.png') else np.load(file)
    return m / 255. if str(file).endswith('.png') else m['arr_0'] if str(file).endswith('.npz') else m


def mapped(work, job):
    """A map that the look reads, held to the one of the chosen picture, but for the pieces in `free`, each with 24 px round it. Every piece
    where the two differ by over a half and that is large enough to be seen is told. `step`: px of the photograph under one of the map."""
    import cv2
    import numpy as np
    a, was, k = _map(work / job['file']), _map(job['chosen']), job['step']
    if a.shape != was.shape:
        raise ValueError(f'the chosen map is {was.shape[::-1]}, and this one {a.shape[::-1]}')
    n, lab, st, mid = cv2.connectedComponentsWithStats((np.abs(a - was) > .5).astype(np.uint8), connectivity=8)
    out, some = was.copy(), []
    for i in np.argsort(-st[1:, 4]) + 1:
        x, y, w, h, px = (int(v) * f for v, f in zip(st[i], (k, k, k, k, k * k)))
        at = [int(mid[i][0] * k), int(mid[i][1] * k)]
        if px < PIECE or at in [[q['x'], q['y']] for q in some]:
            continue
        some.append({'x': at[0], 'y': at[1], 'px': px, 'box': [x, y, w, h], 'more': bool((a - was)[lab == i].mean() > 0)})
        if at in job.get('free', []):
            on = cv2.dilate((lab == i).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * (24 // k) + 1,) * 2)) > 0
            out[on] = a[on]
    if job.get('out'):
        np.savez_compressed(work / job['out'], out)
    return {'pieces': some}


def counted(work, job):
    """How many px the animal has, and the first column and row of it."""
    import numpy as np
    a = np.load(work / job['file'], mmap_mode='r')
    return {'animal': [int(np.count_nonzero(a)), [int(np.flatnonzero(a.any(0))[0]), int(np.flatnonzero(a.any(1))[0])]]}


def _corner(work, job):
    """The place of the merge that the first px of the finished picture shows: `margin` px of ground beside the animal; none: the whole frame."""
    return (0, 0) if job['margin'] is None else [v - job['margin'] for v in counted(work, {'file': job['body']})['animal'][1]]


def pixels(work, job):
    """The fingerprint of the pixels of each picture, and its size. Not of the file: a colour profile holds a date."""
    import hashlib
    import tifffile
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    out = {}
    for f in job['files']:
        a = tifffile.imread(work / f) if f.endswith(('.tif', '.tiff')) else __import__('numpy').asarray(Image.open(work / f))
        out[f] = [hashlib.sha256(memoryview(a).cast('B')).hexdigest(), a.shape[1], a.shape[0]]
        del a
    return {'pictures': out}


TILE, LARGE, SHEET = 80, 3, 6                           # px round a place, on the pictures of what is asked; how much larger; places on one


def _wide(q):
    """A part that is missing says nothing from near by, and a large piece does not fit: those stand at their own size, and so three times as wide."""
    return q.get('wide') or max(q['box'][2:]) > 1.5 * TILE


def pieces(work, job):
    """The finished picture round each place of the merge, kept for `sheet`."""
    import numpy as np
    import tifffile
    a, (x0, y0) = tifffile.imread(work / job['file']), _corner(work, job)
    out = np.zeros((len(job['places']), *[2 * TILE * LARGE] * 2, 3), np.uint8)
    for t, q in zip(out, job['places']):
        half, n = (TILE * LARGE, 1) if _wide(q) else (TILE, LARGE)
        t[:] = _cut(a, q['x'] - x0 - half, q['y'] - y0 - half, 2 * half, 2 * half).__floordiv__(256).astype(np.uint8).repeat(n, 0).repeat(n, 1)
    np.save(work / job['out'], out)
    return {}


def sheet(work, job):
    """What each place changes in the finished picture between `let` and `take`, in its own box; the places in that order, the most first,
    and before them those that nothing can be taken from. And pictures of them, six on each, three times as large as they are, or wide."""
    import cv2
    import numpy as np
    from PIL import Image
    let, take = (np.load(work / f) for f in job['files'])
    top = np.asarray(Image.open(job['chosen']))
    size = lambda q: (TILE * LARGE, 1) if _wide(q) else (TILE, LARGE)
    near, some = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * GROWN + 1,) * 2), []
    for q, a, b in zip(job['places'], let, take):
        (x, y, w, h), (half, n) = q['box'], size(q)
        at = np.s_[max(y - q['y'] + half, 0):max(y + h - q['y'] + half, 0), max(x - q['x'] + half, 0):max(x + w - q['x'] + half, 0)]
        d = np.abs(a[::n, ::n][at].astype(int) - b[::n, ::n][at]).max(-1)
        some.append(q | {'most': int(d.max(initial=0)), 'over': int((d > SHOWN).sum()), 'all': int(d.sum()), 'tiles': (a, b)})
    some.sort(key=lambda q: (q['goes'], -q['all'] if q['goes'] else -q['px']))
    files = []
    for k in range(0, len(some), SHEET):
        tiles = []
        for n, q in enumerate(some[k:k + SHEET], k + 1):
            half, times = size(q)
            line = cv2.dilate(_cut(top, q['x'] - half, q['y'] - half, 2 * half, 2 * half), near) > SHOWN
            found, _ = cv2.findContours(line.astype(np.uint8).repeat(times, 0).repeat(times, 1), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
            two = np.hstack(q['tiles'])
            cv2.drawContours(two, found, -1, (230, 60, 60), 1, offset=(two.shape[1] // 2, 0))        # not on the left: it would cover what is asked about
            cv2.putText(two, f"{n}. {q['name']}" + ' (1:1)' * (times == 1), (8, 20), cv2.FONT_HERSHEY_SIMPLEX, .6, (255, 255, 120), 1, cv2.LINE_AA)
            tiles.append(np.pad(two, ((4, 4), (4, 4), (0, 0)), constant_values=90))
        tiles += [np.zeros_like(tiles[0])] * (len(tiles) % 2)
        files.append(f"{job['out']}-{k // SHEET + 1}.png")
        Image.fromarray(np.vstack([np.hstack(tiles[i:i + 2]) for i in range(0, len(tiles), 2)])).save(files[-1])
    return {'order': [{k: v for k, v in q.items() if k != 'tiles'} for q in some], 'files': files}


CHECKS = {f.__name__: f for f in (held, found, alike, copied, truly, print_of, lit, turned, changed, mapped, back, counted, pixels, pieces, sheet)}


def main(file):
    job = json.loads(pathlib.Path(file).read_text('utf-8'))
    handle = guard(job['guard'])                        # first: before numpy, cv2 and the program
    import cv2
    cv2.setNumThreads(4)
    work = pathlib.Path(job['work'])
    if job.get('check'):
        got = CHECKS[job['check']](work, job)
    else:
        import runpy
        program = pathlib.Path(job['program'])
        os.environ['REMAKE_WORK'] = str(work)
        sys.argv, sys.path[0] = [str(program), *job['args']], str(program.parent)
        import PIL.Image, psutil, scipy.ndimage, tifffile      # noqa: E401, F401 - loaded before the row's files are counted
        answer = open(job['answer'], 'w', encoding='utf-8')
        only(work, program.parent, job['reads'], job['outside'])
        try:
            runpy.run_path(str(program), run_name='__main__')
        except SystemExit as end:                       # some programs end so when all is well
            if end.code:
                raise
        json.dump({'peak': round(peak(), 2)}, answer)
        answer.close()
        return handle
    pathlib.Path(job['answer']).write_text(json.dumps(got | {'peak': round(peak(), 2)}), 'utf-8')
    return handle


if __name__ == '__main__':
    try:
        main(sys.argv[1])
    except MemoryError as why:
        sys.exit(f'GUARD: {re.sub(chr(10), " ", str(why)) or "no memory within its limit"}')
    except Exception as why:                            # noqa: BLE001
        if 'Insufficient memory' in str(why) or 'bad allocation' in str(why):       # OpenCV's own words for it
            sys.exit(f'GUARD: {" ".join(str(why).split())}')
        raise
