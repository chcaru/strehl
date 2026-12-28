"""Pass line 3b: 40 found cells by lot from the finished pictures, six times as large, for an eye.   python forty.py <seed> <out.png>"""
from common import *
got = json.loads((O / 'out/survey.json').read_text())
all_ = [(n, c) for n in FINISHED for c in got[n]['cells']]
some = [all_[i] for i in np.random.default_rng(int(sys.argv[1])).permutation(len(all_))[:40]]
tiles = {}
for n in FINISHED:
    if any(m == n for m, _ in some):
        read = light(FINISHED[n][0])
        for i, (m, c) in enumerate(some):
            if m == n:
                v = read.root(read.cut(c['x'] - 16, c['y'] - 16, 32, 32))
                t = np.uint8(np.clip(v / max(float(np.quantile(v[8:24, 8:24], .97)), .02), 0, 1) * 255)
                t = np.pad(cv2.resize(t, None, fx=6, fy=6, interpolation=cv2.INTER_NEAREST), ((16, 2), (1, 1), (0, 0)))
                cv2.putText(t, f'{i + 1} {n[:6]} {c["kind"]}', (2, 12), cv2.FONT_HERSHEY_SIMPLEX, .38, (255, 255, 255), 1)
                tiles[i] = t
        del read
cv2.imwrite(sys.argv[2], np.vstack([np.hstack([tiles[i] for i in range(j, j + 10)]) for j in range(0, 40, 10)])[..., ::-1])
print({n: sum(m == n for m, _ in some) for n in FINISHED})
