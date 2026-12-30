"""Sixteen cards in four hands: does a fold show the faults that were seen in the finished file? Lines: pass-lines-3c.md. For this photograph only.

    python -B cards.py make      hand-1 to hand-4, four cards and a page each -> blind-b/set-27; the key -> this lane's scratch
    python -B cards.py check     each square read back from its card, and nothing in the folders that tells a source
    python -B cards.py apart     within 30 px of each row, how far each source parts from the finished second-read file; and the ground of each card against its shots
    python -B cards.py count FILE1 FILE2 FILE3 FILE4 [again N FILE]    the readers' lines against the key; N is the hand that a further person read"""
import sys

import floor as F                                                               # first: the guard of memory, the scratch folders and the look for a flag
import hashlib
import json
import pathlib

import numpy as np

sys.path.insert(0, 'G:/strehl-work/qf-k1/tools')
import deck as K                                                                # noqa: E402

FILES = {'second': 'G:/strehl-work/finals-2026-12-26-second-read/sternocera-b-deep.tiff', 'chosen': 'G:/strehl-work/finals-2026-12-26/sternocera-b-deep.tiff'}
OUT, KEY = pathlib.Path('G:/strehl-work/blind-b/set-27'), F.MINE / 'keys/set-27'
SHOTS = 'G:/strehl-work/qf-mends2/edges-whole-2/rim-shot-one.npy'
ROWS = {1: (5274, 3954, 'a pink blot in the pit, some 14 by 20 px'), 3: (4539, 3147, 'a dim round teal piece, some 24 px'),
        5: (3644, 3802, 'a dim halo with an edge, right of the green glint, some 16 by 60 px'), 6: (3618, 3520, 'a dim halo with a round edge, some 60 to 70 px')}
SOURCES = 'second', 'chosen', 'arm 3', 'arm 1'
ARM = {'arm 3': F.MINE / 'p3/free-3.npy', 'arm 1': 'G:/strehl-work/qf-strayplanes/d1/free-1.npy'}
SIZE, HALF = 200, 100
PAGE = """# A blind read, four cards

The cards show four places of one photograph of a beetle. On each card stand one **picture** of a place and, beside it, the
**sharp shots pieced together**: single shots of the same place, joined where each is sharp. The shots have more grain than a
picture, may have another tint, and may show a seam where they are joined. That is no fault of the picture. Dust and loose
fibres may be in one and not in the other. That is no matter here. The numbers at the borders count px, across and down. The
longer ticks mark the middle, and the thing that is asked for would lie near the middle.

Judge each card by itself, in the order of the numbers. Run no program on them, and open no other folder. For each number there
are two files. **Open `N-1x.png` first**, where a px of the photograph is a px of the file, and then `N-3x.png`, where it is a
square of 3 by 3. Take your time with dark ones.

For each card there are the words that somebody once used for a thing. The thing may be there on all cards, on some or on none.
Give one of three answers for the **picture**:

- `the thing`: it is there, as described;
- `something else`: at that spot is something else that is wrong with the picture. Say in a few words what;
- `nothing`.

If you see something, say whether you see it at full size (`1x`) or only at 3 times (`3x`).

| Card | The words |
| --- | --- |
{rows}

One line for each card, in this form, and nothing left out:

    1 | the thing | 1x | a few words
    2 | something else | 3x | what it is
    3 | nothing | - | a few words
"""


def part(v, x, y, corner=(0, 0)):
    x, y = x - corner[0], y - corner[1]
    return np.asarray(v[y - HALF:y + HALF, x - HALF:x + HALF, :3])


def sources():
    import tifffile
    out = {}
    for n, f in FILES.items():
        with tifffile.TiffFile(f) as t:
            p = t.pages[0]
            assert p.is_memmappable
            v = np.memmap(f, p.dtype.newbyteorder(t.byteorder), 'r', p.dataoffsets[0], p.shape)
        out[n] = {r: part(v, x, y).astype(np.uint16) for r, (x, y, _) in ROWS.items()}
    for n, f in (*ARM.items(), ('shots', SHOTS)):
        v = np.load(f, mmap_mode='r')
        assert v.dtype == np.uint16
        out[n] = {r: part(v, x, y, F.AT) for r, (x, y, _) in ROWS.items()}
    return out


def deal():
    """A square by lot: hand by row, each source once in each hand and once at each row. Then each hand's own order."""
    lot = np.random.default_rng(315)
    square = (np.arange(4)[:, None] + np.arange(4)[None]) % 4
    square = square[lot.permutation(4)][:, lot.permutation(4)]
    names = [SOURCES[k] for k in lot.permutation(4)]
    rows = list(ROWS)
    return {h + 1: [(rows[r], names[square[h, r]]) for r in lot.permutation(4)] for h in range(4)}


def make():
    assert not list(OUT.glob('hand-*')), 'the cards stand'
    px, key = sources(), []
    for hand, some in deal().items():
        d = OUT / f'hand-{hand}'
        d.mkdir(parents=True)
        for n, (r, s) in enumerate(some, 1):
            for times in (1, 3):
                v = K.card([[('picture', px[s][r]), ('sharp shots, pieced together', px['shots'][r])]], times)
                K.cv2.imwrite(str(d / f'{n}-{times}x.png'), v[..., ::-1])
            key.append({'hand': hand, 'card': n, 'row': r, 'source': s, 'at': ROWS[r][:2]})
        (d / 'READ-ME.md').write_text(PAGE.format(rows='\n'.join(f'| {n} | {ROWS[r][2]} |' for n, (r, s) in enumerate(some, 1))), 'utf-8', newline='\n')
    instead = {1: 'a flat greenish patch', 3: 'a much larger smooth blue-grey patch', 5: 'a wide even veil without that edge', 6: 'an even veil without an edge'}
    KEY.mkdir(parents=True, exist_ok=True)
    files = {f'{p.parent.name}/{p.name}': hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(OUT.glob('hand-*/*'))}
    (KEY / 'key.json').write_text(json.dumps({'cards': key, 'the chosen file has instead': instead, 'sha-256': files}, indent=1), 'utf-8')
    print('cut: 16 cards in four hands; which is which stands in the key alone')


def check():
    px, key = sources(), json.loads((KEY / 'key.json').read_text('utf-8'))
    right = other = 0
    for c in key['cards']:
        for times in (1, 3):
            v = K.cv2.imread(str(OUT / f'hand-{c["hand"]}/{c["card"]}-{times}x.png'))[..., ::-1]
            e, w = K.EDGE, SIZE * times
            a, b = v[e:e + w, e:e + w][::times, ::times], v[e:e + w, 2 * e + w + K.GAP:2 * e + 2 * w + K.GAP][::times, ::times]
            right += (a == K.small(px[c['source']][c['row']])).all() and (b == K.small(px['shots'][c['row']])).all()
            other += sum((a == K.small(px[s][c['row']])).all() for s in SOURCES if s != c['source'])
    each = {(c['hand'], c['row']) for c in key['cards']}, {(c['hand'], c['source']) for c in key['cards']}, {(c['row'], c['source']) for c in key['cards']}
    print('squares that are what the key says', int(right), 'of 32; that are another source as well', int(other), '; hand by row, hand by source, row by source', *map(len, each))
    for d in sorted(OUT.glob('hand-*')):
        names, text = sorted(p.name for p in d.iterdir()), (d / 'READ-ME.md').read_text('utf-8').lower()
        size = [sorted({K.cv2.imread(str(d / n)).shape for n in names if n.endswith(f'{t}x.png')}) for t in (1, 3)]
        parts = {bytes(q) for n in names if n.endswith('png') for q in chunks((d / n).read_bytes())}
        print(d.name, names, 'words that tell', [w for w in ('second', 'chosen', 'fold', 'merge', 'finish', 'arm ', 'others', 'source') if w in text.replace('open no other folder', '')], 'sizes', size, 'parts of the files', parts)


def chunks(data):
    at = 8
    while at < len(data):
        n = int.from_bytes(data[at:at + 4], 'big')
        yield data[at + 4:at + 8]
        at += n + 12


def apart():
    px = sources()
    i, j = np.mgrid[-HALF:HALF, -HALF:HALF]
    on = np.hypot(i, j) <= 30
    for r in ROWS:
        for s in SOURCES[1:]:
            d = (K.real(px[s][r]) - K.real(px['second'][r]))[on]
            print('row', r, s, 'less the second-read file within 30 px, steps: middle by colour', np.median(d, 0).round(2).tolist(), '| px off by over 2 steps', round(float((np.abs(d).max(1) > 2).mean()), 3), 'over 10', round(float((np.abs(d).max(1) > 10).mean()), 3))
    print('The ground of the whole card over its shots, middle by colour (logarithm):')
    for r in ROWS:
        for s in SOURCES:
            print('row', r, s, np.median(np.log((K.real(px[s][r]) + 12) / (K.real(px['shots'][r]) + 12)), (0, 1)).round(3).tolist())


def lines(file):
    said = {}
    for line in pathlib.Path(file).read_text('utf-8').splitlines():
        q = [t.strip().strip('`') for t in line.split('|')]
        if len(q) >= 3 and q[0].isdigit():
            assert q[1].lower() in ('the thing', 'something else', 'nothing') and int(q[0]) not in said, line
            said[int(q[0])] = q[1].lower(), q[2], q[3] if len(q) > 3 else ''
    assert sorted(said) == [1, 2, 3, 4], file
    return said


def count(*files):
    """What one person's lines give for each hand, and the verdict. A hand that a further person read comes as `again N FILE`."""
    key = json.loads((KEY / 'key.json').read_text('utf-8'))
    reads = {h: [lines(f)] for h, f in enumerate(files[:4], 1)}
    more = files[4:]
    assert len(files[:4]) == 4 and len(more) % 3 == 0
    for k in range(0, len(more), 3):
        assert more[k] == 'again'
        reads[int(more[k + 1])].append(lines(more[k + 2]))
    card = {(c['hand'], c['source']): c for c in key['cards']}
    good, ask = {}, []
    for h, some in reads.items():
        yes = lambda one, s: one[card[h, s]['card']][0] == 'the thing'
        for n, one in enumerate(some):
            void = not yes(one, 'second') or yes(one, 'chosen')
            print('hand', h, 'person', n + 1, 'VOID' if void else 'sound', {s: (card[h, s]['row'], *one[card[h, s]['card']]) for s in SOURCES})
        good[h] = [one for one in some if yes(one, 'second') and not yes(one, 'chosen')]
        if not good[h] and len(some) == 1:
            ask.append((h, 'void'))
    said = {}
    for r in ROWS:
        for s in ('arm 3', 'arm 1'):
            h = next(c['hand'] for c in key['cards'] if c['row'] == r and c['source'] == s)
            some = [one[card[h, s]['card']][0] == 'the thing' for one in good[h]]
            said[r, s] = None if not some or len(set(some)) > 1 else some[0]
            if s == 'arm 3' and r in (1, 3) and some == [False]:
                said[r, s] = None
                ask.append((h, f'a no at row {r} with one sound person'))
    print('hands that a further person must read', ask)
    shown = {r: 'cannot tell' if said[r, 'arm 3'] is None else 'no' if not said[r, 'arm 3'] else {None: 'cannot tell', True: 'in the fold without the second read as well', False: 'shown'}[said[r, 'arm 1']] for r in ROWS}
    print(shown)
    if shown[1] == 'shown' or shown[3] == 'shown' or shown[5] == shown[6] == 'shown':
        print('SHOWN')
    else:
        print('NOT SHOWN' if shown[1] == shown[3] == 'no' else 'CANNOT TELL, and the part waits')


if __name__ == '__main__':
    {'make': make, 'check': check, 'apart': apart, 'count': count}[sys.argv[1]](*sys.argv[2:])
