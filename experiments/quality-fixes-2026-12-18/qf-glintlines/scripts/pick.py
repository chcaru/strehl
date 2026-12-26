"""For each of line S's twelve places: the shot in which its lit thing stands highest, and the shot the layer draws. pick.py <subject> <arm>"""
from sim import *
n, a = sys.argv[1:]; l = Layer(n); f = ME/f'work/places-{n}-{a}.json'; L = json.loads(f.read_text())[:12]
for q in L:
    i, j = (int(v) for v in l.w.site(q['x'], q['y'])); h, w = l.m.shape; s = np.s_[max(j-9, 0):j+10, max(i-9, 0):i+10]; b = []
    c = (min(j, 9), min(i, 9)); m = np.s_[max(c[0]-3, 0):c[0]+4, max(c[1]-3, 0):c[1]+4]
    for k in range(l.K): y = np.array(l.L[k][s]); t = hat(y)[m]; b.append(float((t-25*np.array(l.V[k][s])[m]/np.maximum(t, 1e-3)).max()))
    J, I = max(j//8-1, 0), max(i//8-1, 0); g = [grow(np.minimum(l.Z[k][J:j//8+3, I:i//8+3]**4, 1e30), 40, 40)[j-J*8, i-I*8] for k in range(l.K)]
    q['line_shot'], q['layer_shot'] = int(np.argmax(b)), int(np.argmax(g))
f.with_name(f'twelve-{n}-{a}.json').write_text(json.dumps(L, indent=1)); print(n, a, [(q['x'], q['y'], q['line_shot'], q['layer_shot']) for q in L])
