"""The shots at every place that matters, all planes of the window that holds it: the 14 new discs, 2566,2980, the three places of line 4, and each fallen top of u3 that is not as in the third candidate.
Kept: cubes-NAME.npz, 49 px crops of the root of the light. Then for each: per colour the best mean of three planes over all depths (height over the ring, within 1.5 px), its depth, how it stands over its
own spread there, and the same height in the merge of the newer final. A point that stands in some depth higher than two planes to each side is `peak`. python u4-depth.py one|two|three"""
from base3 import *
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2])); import choose as ch
MORE = json.loads((O / 'more.json').read_text()) if (O / 'more.json').exists() else []
n = sys.argv[1]; w = win(n); x0, y0 = w.where(0, 0); H, W = w.shape; h = 24; P = [(x, y, 'disc') for x, y, r, _ in ch.GIVE_WAY] + [(2566, 2980, 'arm'), (3654, 2594, 'line4'), (3174, 5143, 'line4'), (3183, 2134, 'line4')] + [(r['x'], r['y'], 'top') for r in json.loads((O / 'fell-both.json').read_text()) if r['zone'] == 'grid']
if ROUND == '4': P += [(x, y, 'extra') for x, y in MORE]
P = [p for p in P if x0 + h <= p[0] < x0 + W - h - 1 and y0 + h <= p[1] < y0 + H - h - 1]; print(n, 'holds', len(P), [p for p in P if p[2] != 'top']); cube = {p[:2]: np.zeros((len(w.numbers), 2 * h + 1, 2 * h + 1, 3), np.float16) for p in P}
for k in range(len(w.numbers)):
    p = w.planes[k]
    for (x, y), c in cube.items(): c[k] = np.sqrt(np.maximum(np.asarray(p[y - y0 - h:y - y0 + h + 1, x - x0 - h:x - x0 + h + 1], np.float32), 0))
np.savez(O / f'cubes-{n}.npz', **{f'{x},{y}': c for (x, y), c in cube.items()}); b = np.load(A / f'out/base-{n}.npy', mmap_mode='r'); out = []
for x, y, kind in P:
    c = np.float32(cube[x, y]); f = np.array([ff(q) for q in c]); m = np.array([f[max(k - 1, 0):k + 2].mean(0) for k in range(len(f))]); merge = ff(np.sqrt(np.maximum(np.asarray(b[y - y0 - h:y - y0 + h + 1, x - x0 - h:x - x0 + h + 1], np.float32), 0)))[h - 1:h + 2, h - 1:h + 2].max((0, 1)); r = {'x': x, 'y': y, 'kind': kind, 'merge': merge.round(2).tolist()}
    for q in range(3):
        t = m[:, h - 1:h + 2, h - 1:h + 2, q].max((1, 2)); k = int(t.argmax()); sp = 1.4826 * float(np.median(np.abs(m[k, ..., q] - np.median(m[k, ..., q])))); r['rgb'[q]] = [round(float(t[k]), 2), k, round(float(t[k]) / (sp + 1e-6), 1), bool(t[k] > 1.3 * max(t[max(k - 6, 0)], t[min(k + 6, len(t) - 1)], 0))]
    out.append(r)
    if kind != 'top': print(r)
json.dump(out, open(O / f'depth-{n}.json', 'w'))
