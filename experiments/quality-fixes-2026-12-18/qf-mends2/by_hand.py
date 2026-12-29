"""`nearer` checked once by hand, on the first turn of a run of mends.py: python -B by_hand.py WINDOW OUT

The same places are asked three ways. By the call in the finished picture; by the call in the light of the merge; and by hand, as the first lane did it: at each place the one sharp shot is taken through
the same finish, and the root mean square distance to it over the px that moved is taken from the chosen file and from the mended one. Two controls by hand: the chosen file blurred by 2 px, and a
shot twelve planes away in the shot's place, which tells how far a wrong shot moves the answer."""
from mends import *                                                             # noqa: F403

k = Work(*sys.argv[1:3])
w, t, (x0, y0) = k.w, k.t, k.w.where(0, 0)
base, a = k.merged('base')['light'], pickle.loads(min(k.out.glob('fold-mended-*.pkl'), key=os.path.getmtime).read_bytes())
places = [n[:3] for n in a['near']]
soft = np.clip(1 - cv2.distanceTransform((a['laid'] <= 0).astype(np.uint8), cv2.DIST_L2, 5) / SOFT, 0, 1).astype(np.float32)
t1 = t.lay((w, k.finished(a['light']), soft))
merge = nearer(base, a['light'], places, shots=w)
print('in the light of the merge:', merge.count, merge.controls, flush=True)
done = json.load(open(G + '/tmp/nearer0.json'))['places'] if os.path.exists(G + '/tmp/nearer0.json') else nearer(t, t1, places, shots=w).places
i, j = np.ogrid[:w.shape[0], :w.shape[1]]
depth = np.full(w.shape, np.inf, np.float32)
who = np.full(w.shape, -1, np.int16)
for q, (x, y, r) in enumerate(places):                                          # which place each px belongs to: the one that it lies deepest in
    d = np.float32(np.hypot(i + y0 - y, j + x0 - x) - r)
    who[(d < depth) & (d < 40)], depth = q, np.minimum(d, depth)
shots, asked = {}, {}
for which, off in (('sharp', 0), ('twelve away', 12)):
    light = base.copy()
    for q, one in enumerate(merge.places):
        if 'plane' in one:
            p = w.numbers.index(one['plane']) + off
            asked.setdefault((which, p if p < len(w.numbers) else p - 2 * off), []).append(q)
    for (name, p), some in asked.items():
        if name == which:
            m = np.isin(who, some)
            light[m] = w.planes[p][m]
    shots[which] = t.lay((w, k.finished(light), np.float32(who >= 0)))
at = np.s_[y0:y0 + w.shape[0], x0:x0 + w.shape[1]]
get = lambda v: np.asarray(v.codes[at], np.float32) / 257
old, new, sharp, away = get(t), get(t1), get(shots['sharp']), get(shots['twelve away'])
blur = cv2.GaussianBlur(old, (0, 0), 2)
glint = cv2.dilate((base.max(-1) > .8 * 14848).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
rows = []
for q in range(len(places)):
    m = (who == q) & (a['laid'] > .5)
    if m.sum() < 100 or 'plane' not in merge.places[q]:
        rows.append(None)
        continue
    rms = lambda u, v, on: float(np.sqrt(((u - v)[on] ** 2).mean()))
    n = m & ~glint
    rows.append({'q': rms(new, sharp, m) / rms(old, sharp, m), 'q off the glints': rms(new, sharp, n) / rms(old, sharp, n) if n.sum() > 100 else None, 'blurred': rms(blur, sharp, m) / rms(old, sharp, m),
                 'twelve away': rms(new, away, m) / rms(old, away, m), 'before, steps': rms(old, sharp, m), 'after, steps': rms(new, sharp, m)})
told = [r for r in rows if r]
print('by hand, the shot through the finish:', {f: sum((r['q'] < .9) if f == 'nearer' else (r['q'] > 1.1) if f == 'farther' else .9 <= r['q'] <= 1.1 for r in told) for f in ('nearer', 'alike', 'farther')},
      'middle q', round(float(np.median([r['q'] for r in told])), 3), 'blurred passes at', sum(r['blurred'] < .9 for r in told), 'held against a shot twelve away, nearer at', sum(r['twelve away'] < .9 for r in told), 'of', len(told))
say = lambda v: 'nearer' if v < .9 else 'farther' if v > 1.1 else 'alike'
cross = {}
for q, r in enumerate(rows):
    if r:
        cross[done[q]['answer'], merge.places[q]['answer'], say(r['q'])] = cross.get((done[q]['answer'], merge.places[q]['answer'], say(r['q'])), 0) + 1
print('the call in the finished picture | the call in the merge | by hand')
for a_, n in sorted(cross.items(), key=lambda v: -v[1]):
    print(' ', a_, n)
json.dump({'finished': done, 'merge': merge.places, 'hand': rows}, open(k.out / 'by-hand.json', 'w'), indent=1, default=float)

f = fallen(t, t1, shots=w)
s = specks(w, a['near'], base, a['light'], a['laid'])
pickle.dump({'against': [(v.x, v.y, v.colour, v.before, v.after, v.says) for v in f.against], 'counts': f.counts, 'floor': f.floor, 'specks': s, 'fields': str(f)[:3000]}, open(k.out / 'judges.pkl', 'wb'))
print('the narrow specks, no other colour rises by a quarter of it:', sum(v[-1] < .25 for v in s), 'of', len(s), flush=True)
tally = {}
for v in f.against:                                                             # each light that the call speaks against, held against the shot that went through the same finish
    c = ['red', 'green', 'blue'].index(v.colour)
    d = np.s_[max(v.y - y0 - 2, 0):v.y - y0 + 3, max(v.x - x0 - 2, 0):v.x - x0 + 3]
    was, now, true, far_ = (float(u[d][..., c].max()) for u in (old, new, sharp, away))
    kind = v.says, 'the shot is nearer the ' + ('mend' if abs(true - now) < abs(true - was) else 'chosen file')
    tally[kind] = tally.get(kind, 0) + 1
    print(' ', v.x, v.y, v.colour, v.says, 'before, after, the shot finished:', round(was), round(now), round(true))
print(tally)
