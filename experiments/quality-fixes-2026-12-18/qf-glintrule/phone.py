"""A tall sheet for a phone: places stacked, each at three displays, same framing and display across a row. The layout is the one its reader has seen.
    python -B phone.py <subject> "<x,y>=<title>" ...        writes pictures/<subject>-for-a-phone.png; ":6" after the place enlarges it 6 times in place of 3"""
sys_ = __import__('sys')
textwrap = __import__('textwrap')
asked = sys_.argv[2:]
exec(open(__import__('pathlib').Path(__file__).with_name('places.py'), encoding='utf-8').read().split("if __name__ == '__main__':")[0])
name, HERE_ = sys.argv[1], pathlib.Path(__file__).resolve().parent
COLUMNS = {'today': 'the picture/as it is today', 'today, guard': 'today,/with the guard', 'rule, guard': 'new rule, glint/patch with guard', 'rule, no layer': 'new rule,/glint patch off'}
half, gap = 34, 6
wide = 6 * half
SAID = {'as developed': 'as Strehl develops it', 'dark': '2.5 stops darker: is the glint whole?', 'bright': '2 stops brighter: is the ground clean?'}


def text(im, t, x, y, size=.5, colour=(255, 255, 255)):
    cv2.putText(im, t, (x, y), 0, size, colour, 1, cv2.LINE_AA)


L = {a: {t: seen(name, a, t) for t in TONES} for a in COLUMNS}
S = photograph(name)
X, Y = corner(name)
places = []
for q in asked:
    p, title = q.split('=')
    p, _, z = p.partition(':')
    places.append((*map(int, p.split(',')), int(z or 3), title))
with render.held('phone-' + name, 14):
    shots = shown_shots(name, S, [p[:2] for p in places], half)
rows, black = [], lambda h: np.zeros((h, 5 * wide + 4 * gap, 3), 'u1')
for n, ((x, y, z, title), (shot, plane)) in enumerate(zip(places, shots), 1):
    h = 3 * half // z
    lines = textwrap.wrap('Place %d: %s%s' % (n, title, ' (%d times)' % z if z != 3 else ''), 58)
    more = 30 * (len(lines) - 1)
    im = black(108 + more)
    for k, t in enumerate(lines):
        text(im, t, 5, 28 + 30 * k, .78, (90, 200, 240))
    for k, label in enumerate(['one single shot,/in focus here', *COLUMNS.values()]):
        for j, t in enumerate(label.split('/')):
            text(im, t, 5 + k * (wide + gap), 56 + more + 24 * j)
    rows.append(im)
    for t in TONES:
        im = black(28)
        text(im, SAID[t], 5, 20, .5, (170, 170, 170))
        c = [square(shot[t], half, half, h, z)] + [square(L[a][t], x - X, y - Y, h, z) for a in COLUMNS]
        rows += [im, np.hstack([q for p in c for q in (p, np.zeros((p.shape[0], gap, 3), 'u1'))][:-1])]
    rows.append(black(22))
im = black(32)
text(im, 'Each is a preview of this place, same framing and display across a row.', 5, 20, .5, (170, 170, 170))
to = HERE_ / 'pictures'
to.mkdir(exist_ok=True)
cv2.imwrite(str(to / (name + '-for-a-phone.png')), np.vstack([*rows, im])[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 9])
print(name, 'sheet', {tuple(p[:2]): q for p, (_, q) in zip(places, shots)})
