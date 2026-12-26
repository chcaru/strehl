"""A tall sheet for a phone: two places stacked, each at three displays, the same framing and display across a row. The layout is the reviewer's (agent-toolbox-build/s1/reviews/window-finish).
    python -B phone.py <scarab|dragonfly> [<x,y>=<title> ...]        writes ../pictures3/<subject>-for-a-phone.png"""
asked = __import__('sys').argv[2:]
__import__('sys').argv[2:] = []
__import__('sys').argv.insert(1, 'none')
exec(open(__import__('pathlib').Path(__file__).with_name('pictures.py'), encoding='utf-8').read())

PLACE = {'scarab': {(4137, 4517): 'two gold glints', (4595, 4212): 'one gold glint in its pit'}, 'dragonfly': {(1820, 5552): 'a lit hair over a glint', (3155, 4707): 'a ridge'}}[name]
for t in asked:
    if t == asked[0]:
        PLACE = {}
    p, title = t.split('=')
    PLACE[tuple(map(int, p.split(',')))] = title
COLUMNS = {'scarab': {'today': 'the picture/as it is today', 'best': 'mended pits,/wider glint patch', 'round 2': 'glint cores/kept', 'best with round 2': 'both/together'},
           'dragonfly': {'today': 'the picture/as it is today', 'today, layer off': 'without the/glint patch', 'round 2': 'glint cores kept,/with the patch', 'round 2, layer off': 'glint cores kept,/without the patch'}}[name]
half = {'scarab': 34, 'dragonfly': 45}[name]
S = photograph()
wide, gap = 6 * half, 6
rows, black = [], lambda h: np.zeros((h, 5 * wide + 4 * gap, 3), 'u1')


def text(im, t, x, y, size=.55, colour=(255, 255, 255)):
    cv2.putText(im, t, (x, y), 0, size, colour, 1, cv2.LINE_AA)


with render.held('phone-' + name, 14):
    for n, ((x, y), title) in enumerate(PLACE.items(), 1):
        if name == 'scarab':
            a = np.load(B / ('fin/first/scarab/shot-%d-%d.npy' % (x, y)))
            light, focus = laid([(max(x - 75, X), max(y - 75, Y), a)]), 'in focus here'
        else:
            word = next(k for k, v in LINES.items() if v == (x, y))
            f = next(f for f in (OUT / name / 'part').glob('*.npz') if 'line ' + word in np.load(f).files)
            light, focus = laid([(x - 75, y - 75, np.rot90(np.load(f)['line ' + word]))]), 'in focus: plane %s' % f.stem
            print(word, 'plane', f.stem)
        im = black(112)
        text(im, 'Place %d: %s' % (n, title), 5, 30, .85, (90, 200, 240))
        for k, label in enumerate(['one single shot,/' + focus, *COLUMNS.values()]):
            for j, t in enumerate(label.split('/')):
                text(im, t, 5 + k * (wide + gap), 55 + 26 * j, .5)
        rows.append(im)
        for t, said in (('as developed', 'as Strehl develops it'), ('dark', '2.5 stops darker: is the glint whole?'), ('bright', '2 stops brighter: is the ground clean?')):
            im = black(30)
            text(im, said, 5, 20, .55, (170, 170, 170))
            cells = [drawn(S, light, (x - half, y - half, 2 * half, 2 * half), TONES[t]).repeat(3, 0).repeat(3, 1)]
            cells += [cutout(np.load(file(a, t)), x - X, y - Y, half) for a in COLUMNS]
            rows += [im, np.hstack([q for c in cells for q in (c, np.zeros((wide, gap, 3), 'u1'))][:-1])]
        rows.append(black(24))
im = black(34)
text(im, 'Each is a preview of this place, at the same framing and display.', 5, 22, .55, (170, 170, 170))
to = HERE.parents[1] / 'pictures3'
to.mkdir(exist_ok=True)
cv2.imwrite(str(to / (name + '-for-a-phone.png')), np.vstack([*rows, im])[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 9])
