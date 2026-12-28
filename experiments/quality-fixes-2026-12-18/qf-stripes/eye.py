"""Every place that the candidate changes, five times as large: newer, candidate, and where a window is kept the sharp shot beside the newer merge.   python eye.py <out.png>"""
from candidate import *
import shots as SH
if __name__ == '__main__':
    N, C, M = light(FINISHED['scarab newer'][0]), light(TIF), light(MERGES['scarab merge, newer'])
    W = [SH.Shots(w) for w in ('scarab-1', 'scarab-2', 'scarab-3')]
    big = lambda a: cv2.resize(np.uint8(np.clip(a, 0, 255)), None, fx=5, fy=5, interpolation=cv2.INTER_NEAREST)
    root = lambda a: np.sqrt(np.maximum(np.float32(a), 0))
    tiles, done, sharp = [], [], {}
    for X, Y, _ in json.loads(PLACES.read_text()):
        if not any(abs(X - a) < 14 and abs(Y - b) < 14 for a, b in done):
            done.append((X, Y))
    for s in W:
        here = [p for p in done if s.holds(*p, 30)]
        sharp.update({p: (s, q) for p, q in zip(here, s.sharp(here) if here else []) if q is not None})
    for X, Y in done:
        x, y = X + 44, Y - 181
        row = [big(np.float32(r.cut(x - 22, y - 22, 44, 44)) / 257) for r in (N, C)]
        k = sharp.get((X, Y))
        shot = root(k[0].cut(int(k[1]), X - 22, Y - 22, 44, 44)) if k else np.zeros((44, 44, 3))
        row.append(big(shot * (170 / max(float(np.quantile(shot, .9)), 1e-6)) if k else shot))
        t = np.hstack([np.pad(r, ((18, 2), (1, 1), (0, 0))) for r in row])
        cv2.putText(t, f'{x},{y}', (4, 13), cv2.FONT_HERSHEY_SIMPLEX, .42, (255, 255, 255), 1)
        tiles.append(np.pad(t, ((0, 0), (0, 10), (0, 0))))
    tiles += [np.zeros_like(tiles[0])] * (-len(tiles) % 3)
    half = (len(tiles) // 3 + 1) // 2 * 3
    for i, some in enumerate((tiles[:half], tiles[half:])):
        cv2.imwrite(sys.argv[1].replace('.png', f'-{i + 1}.png'), np.vstack([np.hstack(some[j:j + 3]) for j in range(0, len(some), 3)])[..., ::-1])
    print(len(done), 'places')
