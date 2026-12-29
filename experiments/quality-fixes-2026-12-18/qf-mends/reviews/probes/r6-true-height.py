"""Which fallen lights are lower than a sharp shot has them, through the same finish? Heights (r2's top hat) in the newer final, the candidate and the lane's shots taken through the whole finish."""
from base import *
from bench import stripes; T = sys.modules['bench.stripes']; E = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9)); hat = lambda a: cv2.morphologyEx(cv2.GaussianBlur(a.max(2), (0, 0), .5), cv2.MORPH_TOPHAT, E)
f = lambda v, x, y: hat(np.clip(T.without((np.float32(v[y - Y - 24:y - Y + 25, x - 24:x + 25]) / 65535) ** 1.1), 0, 1) ** (1 / 1.1) * 255)
N, C, S = pic('newer'), pic('candidate'), pic('shots-whole'); who, mends = parts(); out = []
for r in json.loads((O / 'match.json').read_text()):
    x, y = r['x'], r['y']; a, b, s = (f(v, x, y) for v in (N, C, S)); m = int(who[y - Y, x]); t = lambda q: float(q[23:26, 23:26].max()); r |= {'hat': [round(float(a[24, 24])), round(t(b)), round(t(s))], 'mend': m, 'its shot': mends[m]['shot'] if m >= 0 else None}; out.append(r)
json.dump(out, open(O / 'match.json', 'w'), indent=0); inn = [r for r in out if r['mend'] >= 0]; print(len(out), 'lights,', len(inn), 'inside a mend'); low = [r for r in inn if r['hat'][1] < .8 * min(r['hat'][0], r['hat'][2])]
print('the candidate under four fifths of the newer AND of the shot through the finish:', len(low))
for r in sorted(low, key=lambda r: r['hat'][1] - min(r['hat'][0], r['hat'][2])): print((r['x'], r['y']), 'newer, candidate, shot', r['hat'], 'shot', r['its shot'], '| most like the newer: plane', r['shot of the newer'], r['like'], 'rise', r['its rise -2..2'], '| the candidate:', r['shot of the candidate'], r['like candidate'])
print('not in a mend:', [((r['x'], r['y']), r['hat'], r['like']) for r in out if r['mend'] < 0])
