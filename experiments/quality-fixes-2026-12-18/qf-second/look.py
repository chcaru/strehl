"""Places with their sides known: the shot, then every arm.   python -B look.py <harsh|crossed> <name> <places.json> [arm ...]      places: [[x, y, "word"], ...]; without a kept shot the first tile is grey"""
from lay import *
c, name, f = sys.argv[1:4]; arms = sys.argv[4:] or have(c); P = [tuple(p) for p in json.loads(pathlib.Path(f).read_text())]; x_ = lambda v, n: min(max(int(v), R_), n - R_)
P = [(x_(p[0], W), x_(p[1], H), p[2] if len(p) > 2 else '') for p in P]; S = sharpest(c, sorted({p[:2] for p in P if inside(*p[:2])})); L = lay(c, name, {(*k, v[0], v[1]) for k, v in S.items()}); up = lambda v: np.pad(v.repeat(3, 0).repeat(3, 1), ((0, 4), (0, 6), (0, 0)), constant_values=90); C = []
for x, y, w in P:
    s = S.get((x, y)); l = L[x, y, s[0], s[1]] if s else None; im = np.vstack([np.hstack([up(cut(l, x, y, stops=t)) if s else np.full((274, 276, 3), 60, 'u1')] + [up(cut(f'{c}-{a}', x, y, stops=t)) for a in arms]) for t in (0, 2)])
    hd = np.zeros((24, im.shape[1], 3), 'u1'); [cv2.putText(hd, t, (6 + 276 * j, 17), 0, .5, (255, 255, 0), 1, 16) for j, t in enumerate([f'{x},{y} shot {s[1] if s else "none kept"}'] + list(arms))]; cv2.putText(im, w[:60], (8, 266), 0, .5, (0, 255, 255), 1, 16); C.append(np.pad(np.vstack([hd, im]), ((0, 8), (0, 0), (0, 0)), constant_values=90))
for i in range(0, len(C), 2): cv2.imwrite(str(ME / 'sheets' / f'{name}-{i // 2 + 1:02d}.png'), np.vstack(C[i:i + 2])[..., ::-1])
print(name, len(C), 'places')
