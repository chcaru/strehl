"""How often does the gate stop a limb that goes on UNDER its trunk, where the picture is as soft as a photograph? gate3.py's 24 moves of the limb under the trunk, named to its own edge, and on it, with the made picture made softer by a Gauss of 0, .7 and 1.2 px before it is stored.
Fixed before the first run. Told for each: moves with a made edge; with one at a cut; with one on the rim of the trunk where the limb now goes under it (within 3 px of the trunk's edge); with one elsewhere. A run of gate3.py at 0 px found edges at most moves under the trunk that look clean: this asks whether that is only so for edges 1 px wide."""
import pathlib
text = (pathlib.Path(__file__).parent / 'gate2.py').read_text('utf-8')
exec(text.split('\nfor k in range(24):')[0])
moves = []
for k in range(24):
    which, p = ('a', A) if k % 2 == 0 else ('b', B)
    moves.append((k, which, p, M.COLOUR if k % 4 < 2 else DARK, float(lot.uniform(8, 40) * lot.choice((-1, 1)))))
trunk = [(x + ROOM, y + ROOM) for x, y in M.egg()]
rim = np.array([(x + ROOM, y + ROOM) for x, y in M.egg()])
for soft in (0, .7, 1.2):
    for lies in ('on', 'under'):
        n = dict(made=0, cut=0, rim=0, elsewhere=0, refused=0)
        for k, which, p, colours, d in moves:
            a = wide(('trunk', which) if lies == 'on' else (which, 'trunk'), which, p, colours)
            file = M.save(M.bits(cv2.GaussianBlur(np.float32(a), (0, 0), soft) if soft else a))
            q = p.copy()
            q[0] -= (p[1] - p[0]) / np.hypot(*(p[1] - p[0])) * 16
            pieces = {'trunk': dict(points=trunk, edge=2), 'limb': dict(points=[(x + ROOM, y + ROOM) for x, y in M.round_(q, 14)], hangs_on='trunk', joints=p + ROOM, edge=2)}
            body = F(file, 'body', {m: pieces[m] for m in (('trunk', 'limb') if lies == 'on' else ('limb', 'trunk'))})
            try:
                r = retouch(file, body['limb'], joints=turned(p, *([d] * (len(p) - 1))) + ROOM, out=M.new(), why='turned')
            except ValueError as no:
                n['refused'] += 1
                print(k, str(no)[:150])
                continue
            try:
                made = [e for e in r.edges if e.kind == 'made']
            except ValueError:
                made = []
            on = [cv2.pointPolygonTest(np.float32(rim)[:, None], (float(e.x), float(e.y)), True) for e in made]
            n['made'] += bool(made)
            n['cut'] += bool(r.cut_ends)
            n['rim'] += any(abs(v) <= 3 for v in on)
            n['elsewhere'] += any(abs(v) > 3 for v in on)
            for f in (file, r.file):
                pathlib.Path(f).unlink()
        print(f'soft {soft}, {lies} the trunk, 24 moves: ' + ', '.join(f'{w} {v}' for w, v in n.items()), flush=True)
