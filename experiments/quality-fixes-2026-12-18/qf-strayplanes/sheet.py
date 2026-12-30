"""The sheet for the person whose picture it is: the chosen picture, the newer one and the sharp shots, row by row. For this photograph only.

    python -B sheet.py draw TELLING        five of the chosen file's hard places, by lot (seed 311), from the list in the order of the telling -> sheet-lot.json
    python -B sheet.py make FOLDER         every row as a file of its own, six pages for a phone, rows.json
    python -B sheet.py check FOLDER        every square read back from its row and its page, and held against the files

The rows, their order and their form are the reader's (reviews/lines-d-read.md). No row goes in or out for its looks.
The shots, by a rule that was fixed before a tile was cut: at each px the FIRST of the two that are sharp there. Which two
was found by the lead's rim.py, so the square is pieced together from several shots and is not one shot."""
import tiles as T                                                               # first: it sets the limit of memory
import ast, hashlib, json, pathlib, re, sys                                     # noqa: E401
from PIL import Image, ImageDraw, ImageFont
np = T.np
HERE = pathlib.Path(__file__).resolve().parent
FULL, TIMES = 200, 3                                                            # px of the photograph: a square, shown whole at full size and whole at TIMES
SIDE, GAP, COL, TICK = 24, 16, FULL * TIMES, 10
GROUND, INK, SOFT, EMPTY = (24, 24, 24), (238, 238, 238), (150, 150, 150), (38, 38, 38)
LABELS = {'chosen': 'chosen', 'second': 'newer', 'one': 'sharp shots, pieced together'}
WIDE = 2 * SIDE + 3 * COL + 2 * GAP
WORDS = 50, 54, 38, 64                                                         # the letters of a line, a name and a place, and the height of a line: on a phone the page is drawn small
SMALL = 980                                                                     # px: the width of the last page, whose picture is no wider
NONE, HARD = 'No difference seen, at full size or at 3 times.', 'Hard to see.'
AT_3 = 'No difference seen at full size. At 3 times both readers found the newer one nearer to the shots. '
ROWS = [                                                                        # page, name, place, the line
    (1, 'The pink blot', (5274, 3954), 'Newer: pink blot in the pit. Chosen: flat greenish patch in the same spot. Both were seen at full size.'),
    (1, 'Newer, hard place 1', (3026, 1533), 'Newer: dim brown piece with a ragged edge, seen at full size. Chosen: only a purple-brown tint there.'),
    (1, 'Newer, hard place 2', (4539, 3147), 'Newer: dim round teal piece, seen at full size. Chosen: a much larger smooth blue-grey patch in the same spot. The yellow fibre in the sharp shots was taken out of both pictures on purpose, as dust.'),
    (1, 'Newer, hard place 3', (2995, 1508), 'Newer: narrow olive piece with sharp sides. Chosen: a wider flat olive patch with an upright row of small dark points. Hard to see.'),
    (1, 'Newer, hard place 4', (3644, 3802), 'Newer: dim halo with an edge, right of the green glint, hard to see. Chosen: a wide even veil without that edge, and a flat green piece with hard edges in the ring, seen at full size.'),
    (1, 'Newer, hard place 5', (3618, 3520), 'Newer: dim halo with a round edge. Chosen: an even veil without an edge. ' + HARD),
    (2, 'By lot 1', (4801, 3186), 'At full size both readers found the newer one better. Chosen: flat dark green piece, lower left.'),
    (2, 'By lot 2', (3430, 3051), 'At full size both readers found the newer one better. Newer: the small hair at the upper left is kept, and green blotches are weaker. The yellow fibre in the sharp shots was taken out of both pictures on purpose, as dust.'),
    (2, 'By lot 3', (3683, 4251), 'No difference seen at full size. At 3 times one of the two readers found the newer one nearer to the shots. ' + HARD),
    (2, 'By lot 4', (3670, 4760), NONE),
    (2, 'By lot 5', (3530, 4676), NONE),
    (3, 'By lot 6', (3470, 4071), AT_3 + 'Chosen: flat and grey at the lower end of the stem, lower left. ' + HARD),
    (3, 'By lot 7', (4170, 4725), 'At full size both readers found the newer one better. Chosen: smooth at the lower right, where the newer one keeps fine dots and lines.'),
    (3, 'By lot 8', (4157, 3274), 'At full size one of the two readers found the newer one better, at 3 times both. Chosen: smooth in the dark left part, where the newer one keeps fine dots.'),
    (3, 'By lot 9', (3639, 4559), NONE),
    (3, 'By lot 10', (3476, 4408), AT_3 + 'Chosen: dim green patch by the brown hair, bottom left. ' + HARD),
    (4, 'Known weak place 1', (5041, 3535), 'At full size both readers found the newer one better. Chosen: flat grey-green patch with red specks on the tuft, hair end lost, dark ground right of the streak smooth. Glow beside the streak smooth on both, more on the chosen (seen at the check).'),
    (4, 'Its lower end', (4995, 3649), 'Chosen: flat grey-green patch over the orange tuft and down its right side. Both readers found the newer one better at full size.'),
    (4, 'Known weak place 2', (4294, 3641), 'At full size both readers found the newer one better. Chosen: flat smears above the bright spot and over the top of the ring. Newer: dull smooth piece at the top of the ring.'),
    (4, 'Known weak place 3', (3914, 3586), 'At full size both readers found the newer one better. Chosen: red-brown smear over the top of the ring, grains and hairs at the left lost. Newer: faint green drawing smooth at the left; a small pink spot in the ring, named by two readers, weaker on the chosen.'),
    (4, 'Known weak place 4', (4045, 3560), 'At full size both readers found the newer one better. Chosen: red-brown smear over the ring, and the hair to it fades. Green drawing smooth on both, more on the chosen (seen at the check). Newer: the same pink spot.'),
    (4, 'Known weak place 5', (4898, 3593), 'Chosen: flat grey-green patch with red specks on the orange tuft. Both readers found the newer one better at full size.'),
]
HEADS = {1: 'The blot, and the five hard-edged places of the newer picture', 2: 'Ten places picked by lot: 1 to 5', 3: 'Ten places picked by lot: 6 to 10', 4: 'Where the chosen picture was known to be weak',
         5: 'Five hard-edged places of the chosen picture, picked by lot from 41', 6: 'The whole beetle, and where we looked'}
LINES = {'lot': (255, 255, 255), 'weak': (255, 150, 40), 'form': (120, 170, 255)}


def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/arial.ttf', size)


small = lambda v: np.uint8((np.asarray(v, np.uint32) + 128) // 257)
box = lambda at, size: (at[0] - size // 2, at[1] - size // 2, at[0] + size // 2, at[1] + size // 2)


def draw(telling):
    """The list as the telling has it, names that touch being one place; then five by lot."""
    import count as C
    line = re.search(r'of the chosen: hard (\[.*?\]) other', pathlib.Path(telling).read_text('utf-8').split('WITHOUT HAND 3')[0])
    names = ast.literal_eval(line[1])
    note = {(r['file'], r['kind'], tuple(r['at'])): r for r in json.loads((T.MINE / 'keys/set-21/key-7.json').read_text('utf-8')) if not r['why']}
    rows = [note['chosen', kind, tuple(at)] for _, kind, at in names]
    left, places = [{'x': r['at'][0], 'y': r['at'][1], 'w': r['size'][0], 'h': r['size'][1], 'row': r} for r in rows], []
    while left:
        one = [left.pop(0)]
        for f in one:
            near = [g for g in left if C.touch(f, g)]
            left = [g for g in left if not any(g is n for n in near)]
            one += near
        places.append(one[0]['row'])
    got = [places[int(p)] for p in np.random.default_rng(311).permutation(len(places))[:5]]
    out = {'names': len(names), 'places': len(places), 'seed': 311, 'drawn': [{'at': r['at'], 'kind': r['kind'], 'size': r['size'], 'words': r['words']} for r in got]}
    (HERE / 'sheet-lot.json').write_text(json.dumps(out, indent=1) + '\n', 'utf-8', newline='\n')
    print(json.dumps(out, indent=1))


def wrapped(text, f, wide):
    out = ['']
    for word in text.split():
        longer = (out[-1] + ' ' + word).strip()
        if f.getlength(longer) > wide:
            out.append(word)
        else:
            out[-1] = longer
    return out


def rows():
    drawn = json.loads((HERE / 'sheet-lot.json').read_text('utf-8'))['drawn']
    words = json.loads((HERE / 'sheet-words.json').read_text('utf-8'))
    return ROWS + [(5, f'Chosen, hard place {n}', tuple(d['at']), words[f"{d['at'][0]}, {d['at'][1]}"]) for n, d in enumerate(drawn, 1)]


def one_row(name, at, line, px):
    """The row's picture, and where each square stands in it."""
    text, big, tiny, deep = *(font(v) for v in WORDS[:3]), WORDS[3]
    says = wrapped(line, text, WIDE - 2 * SIDE)
    top = 14 + 2 * deep + 10
    high = top + TICK + FULL + 2 * TICK + 14 + COL + TICK + 12 + deep * len(says) + 16
    im = Image.new('RGB', (WIDE, high), GROUND)
    d = ImageDraw.Draw(im)
    d.line((SIDE, 6, WIDE - SIDE, 6), fill=SOFT)
    d.text((SIDE, 14), name, font=big, fill=INK)
    where = f'{at[0]}, {at[1]}'
    d.text((WIDE - SIDE - tiny.getlength(where), 26), where, font=tiny, fill=SOFT)
    cells = []
    for n, k in enumerate(LABELS):
        x = SIDE + n * (COL + GAP)
        big_ = next(font(v) for v in range(WORDS[0], 9, -1) if font(v).getlength(LABELS[k]) <= COL)
        d.text((x, 14 + deep + WORDS[0]), LABELS[k], font=big_, fill=INK, anchor='ls')
        for size, times, a, b in ((FULL, 1, x + (COL - FULL) // 2, top + TICK), (FULL, TIMES, x, top + TICK + FULL + 2 * TICK + 14)):
            wide = size * times
            if k in px:
                im.paste(Image.fromarray(small(px[k]).repeat(times, 0).repeat(times, 1)), (a, b))
                cells.append({'picture': LABELS[k], 'from px': list(box(at, size)), 'at': [a, b], 'times': times})
                d.line((a + wide // 2, b - TICK + 2, a + wide // 2, b - 3), fill=INK)
                d.line((a + wide // 2, b + wide + 2, a + wide // 2, b + wide + TICK - 3), fill=INK)
                d.line((a - TICK + 2, b + wide // 2, a - 3, b + wide // 2), fill=INK)
                d.line((a + wide + 2, b + wide // 2, a + wide + TICK - 3, b + wide // 2), fill=INK)
            else:
                d.rectangle((a, b, a + wide - 1, b + wide - 1), fill=EMPTY)
                its = font(26) if times == 1 else text
                for i, t in enumerate(('no single', 'shot here')):
                    d.text((a + (wide - its.getlength(t)) / 2, b + wide / 2 + (i - 1) * its.size * 1.2), t, font=its, fill=SOFT)
    for i, t in enumerate(says):
        d.text((SIDE, high - 16 - deep * (len(says) - i)), t, font=text, fill=INK)
    return im, cells


def saved(im, file, icc):
    """With the pictures' own colour profile and no text field."""
    if max(im.size[0], im.size[1] / (1 if file.name.startswith('row') else 7500 / 1900)) > 1900:
        raise SystemExit(f'{file.name} is {im.size}')
    im.save(file, icc_profile=icc)


def make(folder):
    out, some = pathlib.Path(folder), rows()
    if out.exists():
        raise SystemExit('a sheet stands there already')
    out.mkdir(parents=True)
    px, whole, about = [{} for _ in some], None, {}
    for k in T.FILES:                                                           # one file at a time, and by rows
        a, icc = T.opened(k)
        h = hashlib.sha256()
        with open(T.FILES[k], 'rb') as f:
            while part := f.read(1 << 24):
                h.update(part)
        about[LABELS[k]] = {'sha-256': h.hexdigest(), 'size': [a.shape[1], a.shape[0]]}
        for n, (_, _, at, _) in enumerate(some):
            b = box(at, FULL)
            px[n][k] = np.array(a[b[1]:b[3], b[0]:b[2]])
            assert px[n][k].shape == (FULL, FULL, 3), at
        if k == 'chosen':
            step = -(-max(a.shape[1] // 1, a.shape[0]) // 1500)
            hh, ww = a.shape[0] // step, a.shape[1] // step
            whole = np.zeros((hh, ww, 3), np.uint8)
            for i in range(hh):
                whole[i] = small(np.rint(np.asarray(a[i * step:(i + 1) * step, :ww * step], np.float32).reshape(step, ww, step, 3).mean((0, 2))))
            profile = icc
        del a
    shot, first = np.load(T.KEPT / 'rim-shot-one.npy', mmap_mode='r'), np.load(T.KEPT / 'rim-depth.npy', mmap_mode='r')
    planes = np.load(T.KEPT / 'rim-planes.npz')['numbers']
    pages, note = {p: [] for p in HEADS}, []
    for n, ((page, name, at, line), v) in enumerate(zip(some, px, strict=True), 1):
        b, plane = box(at, FULL), None
        if T.held(b):
            s = np.s_[b[1] - T.PART[1]:b[3] - T.PART[1], b[0] - T.PART[0]:b[2] - T.PART[0]]
            v['one'], d = np.array(shot[s]), np.asarray(first[s])
            plane = {'in the middle, from 0': int(d[FULL // 2, FULL // 2]), 'its number': int(planes[d[FULL // 2, FULL // 2]]), 'over the square, from 0': [int(d.min()), int(d.max())]}
        im, cells = one_row(name, at, line, v)
        file = f'row-{n:02d}.png'
        saved(im, out / file, profile)
        pages[page].append((file, im))
        note.append({'row': n, 'name': name, 'place': list(at), 'size': FULL, 'file': file, 'page': f'page-{page}.png', 'cells': cells, "the shots' planes": plane, 'line': line})
    im, more = beetle(whole, step)
    file = f'row-{len(some) + 1:02d}.png'
    saved(im, out / file, profile)
    pages[6].append((file, im))
    note.append({'row': len(some) + 1, 'name': HEADS[6], 'file': file, 'page': 'page-6.png'} | more)
    for p, its in pages.items():
        wide = max(im.size[0] for _, im in its)
        head = 120 if wide > SMALL else 70
        sheet = Image.new('RGB', (wide, head + sum(im.size[1] for _, im in its)), GROUND)
        ImageDraw.Draw(sheet).text((SIDE, 20), HEADS[p], font=font(54 if wide > SMALL else 30), fill=INK)
        y = head
        for f, im in its:
            sheet.paste(im, (0, y))
            next(r for r in note if r['file'] == f)['down the page'] = y
            y += im.size[1]
        saved(sheet, out / f'page-{p}.png', profile)
        print('page', p, sheet.size, len(its), 'rows')
    (out / 'rows.json').write_text(json.dumps({'pictures': about, 'the sharp shots': {'file': 'qf-mends2/edges-whole-2/rim-shot-one.npy', 'sha-256': hashlib.sha256((T.KEPT / 'rim-shot-one.npy').read_bytes()).hexdigest(), 'its first px': list(T.PART[:2]), 'planes from': 'qf-mends2/edges-whole-2/rim-depth.npy',
        'what': 'at each px the first of the two shots that are sharp there, in the finish of the chosen picture with nothing filled, covered or toned by hand'}, 'rows': note}, indent=1), 'utf-8')
    (out / 'READ-ME.md').write_text(PAGE, 'utf-8', newline='\n')
    (out / 'numbers.txt').write_bytes((T.MINE / 'out/numbers.txt').read_bytes())
    (HERE / 'set-26.sha256').write_text(''.join(f'{hashlib.sha256(p.read_bytes()).hexdigest()}  {out.name}/{p.name}\n' for p in sorted(out.iterdir())), 'utf-8', newline='\n')


PAGE = """# The sheet

Each row is one place: the chosen picture, the newer one and the sharp shots, in this order and with the same framing.
Above at full size, one px of the picture on one px of the sheet, 200 px a side. Below it the same whole square at 3 times.
The ticks at the rims mark the middle. All squares have one display: the px of the finished files, brought from 16 to 8
bits, with the files' own colour profile.

**The sharp shots, pieced together.** The third square is not one shot. For each px the two shots that follow each other and
are sharp there were found before; the square takes the FIRST of the two at each px. This was fixed before a square was cut.
Most squares take 2 to 10 shots; `rows.json` gives the plane in the middle and the range, and names the file. The shots have
more grain than a picture, and nothing in them is filled, covered or toned by hand.

**Dust taken out.** At rows 3 and 8 the shots show a yellow fibre that neither picture has. Both merges have it. The finish of
the picture took it out by hand as dust, and the square is filled there from the ground beside it.

**Who said what.** A line tells what a blind reader named. "Seen at the check" is what the person saw who checked this sheet.

**Which places:** the blot; all five hard-edged places of the newer picture; all ten places by lot; the places where the
chosen picture was known to be weak; five of its 41 hard-edged places by lot. None was put in or taken out for its looks.
**The ten by lot do not stand for the whole picture:** they were drawn in the middle part alone, where there are shots. That is
2,080 x 2,080 of 6,336 x 9,504 px, 7 in 100 of the frame. They also lie 150 px or more from every known place.

`rows.json` has, for each square, the px it was cut from (left, top, right, low), where it stands in the row's file, and
how many times it is enlarged. A page is made of the row files, px for px, each `down the page` by so many px.

**The numbers** in the message that goes with the sheet, and where each is held:

- three, one and six of ten by lot; nearer at every known weak place; 41 and 5 hard-edged places; 11 others on the newer
  picture: `told-all-2.txt` (`count.py told`). An older telling said 13: it had counted two pieces twice.
- **37 of the 41 and 2 of the 5 seen at full size; 2 and 0 at the ten by lot:** `numbers.txt` beside this page. It is what the
  probe of the reader of the lines prints, `reviews/probes/confirmed-by-kind-of-tile.py` at 9371fcbbf, run with `python -B`.
  Look for "at 1 time" in the lines "chosen hard" and "second hard". The 37 that `told-all-2.txt` has is another number: the
  places that are left without hand 3. The probe's 13 others are the 11 and the two halos.
"""


def beetle(whole, step):
    im = Image.new('RGB', (max(whole.shape[1] + 2 * SIDE, SMALL), whole.shape[0] + 14 + 4 * 34 + 30), GROUND)
    x0 = (im.size[0] - whole.shape[1]) // 2
    im.paste(Image.fromarray(whole), (x0, 6))
    d, tiles = ImageDraw.Draw(im), []
    kinds = {'lot': 'lot', 'form': 'form', 'outline': 'form', 'price': 'weak', 'five': 'weak', 'sheet': 'weak'}
    for t in sorted((t for t in json.loads((T.WORK / 'places.json').read_text('utf-8')) if t['kind'] in kinds), key=lambda t: kinds[t['kind']] == 'lot'):      # the white ones last, on top
        b = T.box(t['at'])
        d.rectangle([x0 + b[0] // step, 6 + b[1] // step, x0 + b[2] // step, 6 + b[3] // step], outline=LINES[kinds[t['kind']]], width=2)
        tiles.append({'px': list(b), 'why': kinds[t['kind']]})
    count = {k: sum(t['why'] == k for t in tiles) for k in LINES}
    says = [('lot', f"white: the {count['lot']} places picked by lot"), ('weak', f"orange: {count['weak']} places where a picture was known or thought to be weak"), ('form', f"blue: {count['form']} more by lot, where no single shot was at hand"), (None, 'Outside the outlines nobody compared the two. Shown here: the chosen one.')]
    for i, (k, t) in enumerate(says):
        d.text((SIDE, whole.shape[0] + 20 + 34 * i), t, font=font(26), fill=LINES.get(k, INK))
    return im, {'cells': [{'picture': 'chosen', 'from px': [0, 0, whole.shape[1] * step, whole.shape[0] * step], 'at': [x0, 6], 'mean of so many px each way': step}], 'tiles': tiles, 'line': ' | '.join(t for _, t in says)}


def check(folder):
    """Every square of every row and page against the files; the same with the sides changed over and with one px off must be none."""
    out = pathlib.Path(folder)
    note = json.loads((out / 'rows.json').read_text('utf-8'))['rows']
    read = lambda f: np.asarray(Image.open(out / f))
    right, off, over, many = 0, 0, 0, 0
    files = {'chosen': (T.opened('chosen')[0], 0, 0), 'newer': (T.opened('second')[0], 0, 0), 'sharp shots, pieced together': (np.load(T.KEPT / 'rim-shot-one.npy', mmap_mode='r'), *T.PART[:2])}
    for r in note[:-1]:
        row, page = read(r['file']), read(r['page'])
        same = np.array_equal(page[r['down the page']:r['down the page'] + len(row), :row.shape[1]], row)
        for c in r['cells']:
            cut = lambda k, by=0: small(np.array(files[k][0][c['from px'][1] - files[k][2]:c['from px'][3] - files[k][2], c['from px'][0] - files[k][1] + by:c['from px'][2] - files[k][1] + by])).repeat(c['times'], 0).repeat(c['times'], 1)
            x, y = c['at']
            v = row[y:y + (c['from px'][3] - c['from px'][1]) * c['times'], x:x + (c['from px'][2] - c['from px'][0]) * c['times']]
            many += 1
            right += np.array_equal(v, cut(c['picture'])) and same
            off += np.array_equal(v, cut(c['picture'], 1))
            over += np.array_equal(v, cut({'chosen': 'newer', 'newer': 'chosen'}.get(c['picture'], 'chosen')))
    texts = {p.name: sorted(set(Image.open(p).info) - {'icc_profile'}) for p in out.glob('*.png')}
    print('squares', many, 'right', right, '; one px off', off, '; sides changed over', over, '; text fields', {k: v for k, v in texts.items() if v})
    for p in sorted(out.glob('*.png')):
        print(p.name, Image.open(p).size, end=' ')


if __name__ == '__main__':
    {'draw': draw, 'make': make, 'check': check}[sys.argv[1]](*sys.argv[2:])
