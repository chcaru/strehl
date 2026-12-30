"""Would a refusal at a cut end stop what a person finds good? The moves of gate2.py again, with the same lot, by the order of the body alone.

gate2.py's count of wrong px cannot tell: its floor, on moves that turn nothing at the root, was 90, for its truth has sharp elbows and the call bends in an arc. So here the eye judges, and before it knows what the call named.
Fixed before the first run: 96 places, 24 moves in four kinds (the limb on the trunk or under it; named to its own edge, or 2 px wider), and 24 where only the inner joints turn. In an order by lot, seed 79. Each pair is the truth on the left and the result on the right, 90 px round the root, 3 times.
The reader writes for each: 0, nothing that the truth has not; 1, a small thing one finds by looking; 2, a horn, a gap, a stump or a step that one sees at once. The key, with what `.cut_ends` and `.edges` name, goes to a file of its own that is opened afterwards.
Told in the key too: the wrong px within 40 px of the root, where no elbow lies, and the sides and the step of the largest edge named at a cut."""
import pathlib
text = (pathlib.Path(__file__).parent / 'gate2.py').read_text('utf-8')
exec(text.split('\nfor k in range(24):')[0])            # its animals, its lot and its reckoning, word for word

cards, ROW = [], 4
for k in range(24):
    which, p = ('a', A) if k % 2 == 0 else ('b', B)
    colours, d = M.COLOUR if k % 4 < 2 else DARK, float(lot.uniform(8, 40) * lot.choice((-1, 1)))
    to = turned(p, *([d] * (len(p) - 1)))
    for lies in ('on', 'under'):
        order = ('trunk', which) if lies == 'on' else (which, 'trunk')
        a = M.bits(wide(order, which, p, colours))
        file = M.save(a)
        for named in ('exact', 'whole') + (('inner',) if lies == ('on', 'under')[k // 2 % 2] else ()):
            goal = turned(p, *([0] + [d] * (len(p) - 2))) if named == 'inner' else to
            truth, q = wide(order, which, goal, colours), p.copy()
            q[0] -= (p[1] - p[0]) / np.hypot(*(p[1] - p[0])) * 16
            pieces = {'trunk': dict(points=[(x + ROOM, y + ROOM) for x, y in M.egg()], edge=2),
                      'limb': dict(points=[(x + ROOM, y + ROOM) for x, y in M.round_(q, 14 if named == 'exact' else 16)], hangs_on='trunk', joints=p + ROOM, edge=2)}
            body = F(file, 'body', {n: pieces[n] for n in (('trunk', 'limb') if lies == 'on' else ('limb', 'trunk'))})
            r = retouch(file, body['limb'], joints=goal + ROOM, out=M.new(), why='turned')
            try:
                made = [e for e in r.edges if e.kind == 'made']
            except ValueError:
                made = []
            got, (x, y) = M.read(r), (p[0] + ROOM).astype(int)
            c = np.s_[y - 40:y + 40, x - 40:x + 40]
            cut = r.cut_ends or []
            cards.append(((k, lies, named, round(d)), len(made), len(cut), max((e.sides for e in cut), default=0), max((e.step for e in cut), default=0), wrong(got[c][..., :3] / 257., truth[c], colours, which),
                          np.concatenate([M.crop(M.bits(truth), x, y, 45), np.full((270, 6, 3), 255, np.uint8), M.crop(got, x, y, 45), np.full((270, 18, 3), 90, np.uint8)], 1)))
order = np.random.default_rng(79).permutation(len(cards))
for s in range(0, len(order), 3 * ROW):
    some = [cards[j][-1] for j in order[s:s + 3 * ROW]]
    some += [np.zeros_like(some[0])] * (3 * ROW - len(some))
    rows = [np.concatenate(some[i:i + 3], 1) for i in range(0, 3 * ROW, 3)]
    rows = [v for r in rows for v in (r, np.full((14, r.shape[1], 3), 90, np.uint8))]
    M.sheet(f'eye-{s // (3 * ROW)}', [np.concatenate(rows)])
with open(M.OUT.parent / 'eye-key.txt', 'w', encoding='utf-8') as f:
    for n, j in enumerate(order):
        f.write('%d %s made %d cut %d sides %d step %.0f wrong %d\n' % (n, '/'.join(map(str, cards[j][0])), *cards[j][1:-1]))
print(len(cards), 'cards; the key is in eye-key.txt')
