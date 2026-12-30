"""What gate3.py's gate names on cards where the eye found nothing at the root (grade 0): the cards only show 45 px round the root, and an edge may lie elsewhere on the limb. Each made edge of those cards, the truth on the left and the result on the right, 30 px round the edge, 5 times. The numbers of the cards come from the file of grades and key put side by side."""
import os
import pathlib
import sys
text = (pathlib.Path(__file__).parent / 'gate3.py').read_text('utf-8')
text = text.replace("cards.append(((k, lies", "KEEP.append([(e, any((e.x, e.y) == (c_.x, c_.y) for c_ in cut), np.hypot(*(goal + ROOM - (e.x, e.y)).T), M.crop(M.bits(truth), int(e.x), int(e.y), 22, 6), M.crop(got, int(e.x), int(e.y), 22, 6)) for e in made]); cards.append(((k, lies").split('for s in range(0, len(order)')[0]
KEEP = []
exec(text)
grades = {}
for line in open(pathlib.Path(os.environ['REVIEW_OUT']) / 'eye-both.txt', encoding='utf-8'):
    g, n, *_ = line.split()
    grades[int(n)] = int(g)
rows = []
for n, j in enumerate(order):
    made = KEEP[j]
    if grades[n] or not made:
        continue
    for e, at_cut, far, was, now in made:
        print(n, '/'.join(map(str, cards[j][0])), "edge at", (int(e.x), int(e.y)), 'sides', e.sides, 'step %.0f' % e.step, 'cut end' if at_cut else "",
              'px from the joints:', far.round().astype(int).tolist())
        rows.append(np.concatenate([was, np.full((264, 6, 3), 255, np.uint8), now, np.full((264, 18, 3), 90, np.uint8)], 1))
for s in range(0, len(rows), 12):
    some = rows[s:s + 12]
    some += [np.zeros_like(some[0])] * (12 - len(some))
    M.sheet(f'named-{s // 12}', [np.concatenate([v for i in range(0, 12, 3) for v in (np.concatenate(some[i:i + 3], 1), np.full((14, 3 * some[0].shape[1], 3), 90, np.uint8))])])
print(len(rows), 'edges')
