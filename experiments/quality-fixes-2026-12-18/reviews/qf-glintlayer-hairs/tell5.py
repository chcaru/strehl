"""What the finished masters keep of cross5.py's lines (score .15 or more), measured on the px of the 41 that stand on the core, over the line's own plane; ridge over the light there, best of 3 x 3 px, the middle value.
python tell5.py cross scarab beetle dragonfly"""
import sys, json, pathlib, numpy as np, cv2, bench; from thin_k import kernel; from orient import AT
O = pathlib.Path('G:/strehl-work/qf-review-pitfit/out'); D = dict(scarab='gs', dragonfly='dfly', beetle='sternA', cross='gs'); TH = np.arange(24) * np.pi / 24; K = [kernel(t, 1.3) for t in TH]
def prof(c, o):
    c = np.ascontiguousarray(c).astype(np.float32); t = TH[o['way']]; u = np.arange(-20, 21); r = o['sign'] * cv2.filter2D(c, -1, K[o['way']]) / np.maximum(cv2.GaussianBlur(c, (0, 0), 4), 20); r = cv2.dilate(r, np.ones((3, 3), np.uint8)); return r[np.round(40 + u * np.sin(t)).astype(int), np.round(40 + u * np.cos(t)).astype(int)]
if __name__ == '__main__':
  for W in sys.argv[1:]:
      b = 'scarab' if W == 'cross' else W; X, Y = AT[b]; w = __import__('plant').planted(W) if W == 'cross' else bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; h, wd = w.shape; V = {n: np.load(O / f'{W}-m-{n}.npy', mmap_mode='r') for n in ('off', 'on', 'ring')}
      C = np.memmap(f'G:/strehl-work/qf-glintring/dump/{D[W]}-core.f32', np.float32, 'r').reshape(3168, 4752); c = np.rot90(np.asarray(C[X // 2:(X + wd) // 2, 4752 - (Y + h) // 2:4752 - Y // 2])).repeat(2, 0).repeat(2, 1); core = cv2.dilate((c > .5).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
      T = sorted([o for o in json.load(open(O / f'{W}-x5.json')) if o['s'] >= .15 and min(o['at'][0], o['at'][1], h - 1 - o['at'][0], wd - 1 - o['at'][1]) >= 41], key=lambda o: o['plane']); last = -1
      for o in T:
          if o['plane'] != last: last = o['plane']; p = np.asarray(w.planes[last][..., 1])
          y, x = o['at']; s = np.s_[y - 40:y + 41, x - 40:x + 41]; t = TH[o['way']]; u = np.arange(-20, 21); z = core[np.round(y + u * np.sin(t)).astype(int), np.round(x + u * np.cos(t)).astype(int)]; a = {'own': prof(p[s], o)} | {n: prof(v[s][..., 1], o) for n, v in V.items()}; o['core'] = int(z.sum()); o['v'] = {n: float(np.median(q[z])) for n, q in a.items()}; o['xy'] = [int(X + x), int(Y + y)]
      json.dump(T, open(O / f'{W}-t5.json', 'w')); print(W, len(T), 'lines of .15 or more')
      for sg in (1, -1):
          for nm, f in (('in front, 6 to 15 planes', lambda d: 6 <= d < 16), ('in front, 16 or more', lambda d: d >= 16), ('behind', lambda d: d < 0)):
              U = [o for o in T if o['sign'] == sg and f(o['glint'] - o['plane'])]
              if not U: continue
              g = {n: np.array([o['v'][n] / o['v']['own'] for o in U]) for n in V}; h_ = {n: q >= .5 for n, q in g.items()}; print('  %-4s %-26s %4d | half held: off %3d, on %3d, ring %3d | cut (off holds, the other under half of off): on %2d, ring %2d | won the same way round: on %2d, ring %2d' % ('lit' if sg > 0 else 'dark', nm, len(U), *[q.sum() for q in h_.values()], (h_['off'] & (g['on'] < .5 * g['off'])).sum(), (h_['off'] & (g['ring'] < .5 * g['off'])).sum(), (h_['on'] & (g['off'] < .5 * g['on'])).sum(), (h_['ring'] & (g['off'] < .5 * g['ring'])).sum()), flush=True)
      print('   cut by on: ' + ' '.join('%d:%d,%d,p%d,g%d%s(%.2f %.2f>%.2f)' % (i, *o['xy'], o['plane'], o['glint'], 'L' if o['sign'] > 0 else 'D', o['v']['own'], o['v']['off'], o['v']['on']) for i, o in enumerate(T) if o['v']['off'] >= .5 * o['v']['own'] and o['v']['on'] < .5 * o['v']['off'])[:6000], flush=True)
