"""s2draw.py <subject> [arm] : the places of s2-rule.txt, drawn and written down; nothing is shown. s2draw.py <subject> shots: their two shots, finished without the layer."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from judge import *
from gl import cells
def spots(n, a='today', g='+guard3'):
    p, q = (np.sqrt(np.maximum(np.asarray(arr(n, k), np.float32), 0)) for k in (a, a+g)); d = nd.uniform_filter(np.abs(q-p).max(-1), 9); H_, W_ = d.shape; X, Y = org(n); d[:256] = d[-256:] = 0; d[:, :256] = d[:, -256:] = 0
    spent = json.loads((ME/'work/spent.json').read_text())[n]; m = [(0, *s) for s in spent]; out = []; pk = np.argwhere((d == nd.maximum_filter(d, 31)) & (d > 0)); pk = pk[np.argsort(-d[tuple(pk.T)])]; got = []
    for y, x in pk:
        P = (int(x)+X, int(y)+Y)
        if all(np.hypot(P[0]-u, P[1]-v) >= 60 for u, v in got+[tuple(s) for s in spent]): got.append(P); out.append(dict(x=P[0], y=P[1], change=round(float(d[y, x]), 4)))
        if len(out) >= 24: break
    return out
if __name__ == '__main__':
    n = sys.argv[1]; a = sys.argv[2] if len(sys.argv) > 2 else 'today'; L = spots(n, a); mine, his = L[0::2], L[1::2]; Z = np.load(ME/f'stack/{n}-z.npy'); w = W(n)
    for q in mine:
        i, j = map(int, w.site(q['x'], q['y'])); z = Z[:, min(max(j//8, 0), Z.shape[1]-1), min(max(i//8, 0), Z.shape[2]-1)]; k1 = int(z.argmax()); z = z.copy(); z[max(k1-2, 0):k1+3] = -1; q |= dict(line_shot=k1, layer_shot=int(z.argmax()))
    (ME/f'work/twelve-{n}-{a}3.json').write_text(json.dumps(mine)); (ME/f'work/left-{n}-{a}3.json').write_text(json.dumps(his)); print(n, a, len(mine), 'drawn, changes', mine[0]['change'], 'to', mine[-1]['change'])
