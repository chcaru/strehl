"""Point 4, the net: flat, a shot against all others, the merge drawn more strongly, a mesh at dark plain places. Both thresholds."""
from rev import *
import bench, cv2
from bench import arms
N = sys.modules['bench.nets']
for n in sys.argv[1:]:
    w = opened(n).wide; more = dict(filled_by=w.build, camera=None if w.about.get('noise') else 'ILCE-7CR:100')
    a = arms(w, {'today': {}}, **more)['today'].light
    lot = np.random.default_rng(2)
    K = len(w.numbers); ask = list(range(20, K, max(K // 8, 1)))
    held = N.Held(w.shape); less = {k: N.Held(w.shape) for k in ask}
    for k in range(K):
        light, var = w._both(k); held.see(light, var)
        for q in ask:
            if q != k: less[q].see(light, var)
    say = lambda what, v: print(f'{n} {what:<50}', 'over 1, 1.25, 4 %:', [int((v > t).sum()) for t in (1, 1.25, 4)], 'of', v.size, flush=True)
    say('today', held.net(a))
    flat = np.full_like(a, 900.); say('flat, no noise', held.net(flat))
    e = np.zeros_like(held.high); h2 = N.Held(w.shape); h2.noise[:] = 200
    say('flat 900 with 14 DN, planes with no pattern', h2.net(flat + lot.standard_normal(flat.shape).astype('f4') * 14.1))
    h2.noise[:] = 200 * .25; say('the same, the noise told at half', h2.net(flat + lot.standard_normal(flat.shape).astype('f4') * 14.1))
    for q in ask: say(f'shot {w.numbers[q]} against all others', less[q].net(np.asarray(w.planes[q])))
    b = cv2.GaussianBlur(a, (0, 0), .8)
    for s in (.3, 1.): say(f'today, drawn stronger by {s:g} of its finest', held.net(a + s * (a - b)))
    s = np.asarray(w.planes[w.numbers.index(w.numbers[K // 2])]); say('one middle shot, drawn stronger by 1', held.net(s + (s - cv2.GaussianBlur(s, (0, 0), .8))))
    say('today moved by one px across', held.net(np.roll(a, 1, 1)))
