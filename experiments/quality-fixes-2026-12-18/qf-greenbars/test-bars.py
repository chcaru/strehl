"""The measure of bars.py on made pictures: what it must find, and what it must not call a bar. `python -B test-bars.py`"""
import sys, pathlib
import cv2, numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent)); from bars import find
R = np.random.default_rng(5)
Y, X = np.mgrid[:160, :160].astype(np.float32)
def light(hue, w=45, noise=2.):              # one broad light, its middle nearly white, its rim of the hue
    t = np.exp(-((X - 80) ** 2 + (Y - 80) ** 2) / (2 * w * w))[..., None]; a = np.array(hue, np.float32) * np.minimum(t * 1.3, 1); a = a + (np.array([205, 215, 255]) - a) * np.clip(t * 1.6 - .8, 0, 1)
    return a + R.normal(size=a.shape) * noise
def draw(a, line, step, rgb=(-1.2, .2, -.4), soft=0.):            # a line, `step` steps of greenness over what lies there
    m = np.zeros(a.shape[:2], np.float32); cv2.line(m, *line, 1); m = cv2.GaussianBlur(m, (0, 0), soft) / cv2.GaussianBlur(np.eye(1, 160, 80).repeat(160, 0).astype(np.float32), (0, 0), soft).max() if soft else m
    return a + step * np.array(rgb) * m[..., None]
def u8(a): return np.clip(a + .5, 0, 255).astype(np.uint8)
VIOLET, BLUE, PALE = (150, 90, 255), (60, 120, 255), (195, 205, 250); bad = 0        # greenness -112, -37, -18
print('MUST FIND: planted bars, one px wide. found / planted')
for hue, name, steps in ((PALE, 'pale', (30, 50, 100)), (BLUE, 'blue', (60, 100, 140)), (VIOLET, 'violet', (140, 180))):      # weaker ones are not green there
    for step in steps:
        got = {}
        for long in (3, 4, 6, 10, 20, 40):
            n = 0
            for t in range(20):
                x, y = R.integers(60, 100, 2); d = t % 2; p, q = ((x, 80 - long // 2), (x, 80 - long // 2 + long - 1)) if d else ((80 - long // 2, y), (80 - long // 2 + long - 1, y))
                f = find(u8(draw(light(hue), (tuple(map(int, p)), tuple(map(int, q))), step))); n += any(b['way'] == ('upright' if d else 'level') and abs(b['long'] - long) <= 1 for b in f)
            got[long] = n; bad += n < 20
        print(f'  {name:6} strength {step:3}:', '  '.join(f'{k} px {v}/20' for k, v in got.items()))
print('MUST NOT CALL: bars named in 20 pictures of each')
def glints(a):
    for _ in range(40):
        x, y = R.integers(20, 140, 2); s = R.uniform(1, 3); t = np.exp(-((X - x) ** 2 + (Y - y) ** 2) / (2 * s * s))[..., None]; a = a + (np.array([[255, 255, 255], [90, 160, 255], [190, 120, 255]][R.integers(3)]) - a) * t
    return a
def grains(a):
    for _ in range(40):
        x, y = R.integers(20, 140, 2); cv2.circle(a, (int(x), int(y)), int(R.integers(2, 4)), (40, 220, 150), -1)
    return a
def grid(a, colour):
    k = np.where(np.arange(160) % 2, 1., -1.)[None, :, None] * ((abs(X - 80) < 12) & (abs(Y - 80) < 20))[..., None]; return a + k * np.array(colour)
def ends(): x = R.integers(50, 100, 4); return (int(x[0]), 0), (int(x[1]), 159)
clean = {'a broad violet light': lambda: light(VIOLET), 'the same, noise of 5': lambda: light(VIOLET, noise=5.), 'glints, white, blue and violet': lambda: glints(light(VIOLET)), 'green grains 5 to 7 px wide': lambda: grains(light(BLUE)),
         'a hair 3 px wide, green': lambda: draw(light(VIOLET), ends(), 80, soft=1.2), 'a grid of two px, light and dark': lambda: grid(light(VIOLET), (20, 20, 20)), 'a grid of two px, green and violet': lambda: grid(light(VIOLET), (-30, 30, -30)),
         'a green edge': lambda: np.where((X < 80 + .2 * Y)[..., None], light(VIOLET), light((30, 220, 140)))}
for name, f in clean.items():
    n = sum(len(find(u8(f()))) for _ in range(20)); bad += n > 0; print(f'  {name:40} {n}')
print('KNOWN TO FOOL IT, and no fault here')
print('  a hair one px wide, over 40 px long:      ', sum(len(find(u8(draw(light(VIOLET, 60), ends(), 80)))) for _ in range(20)), 'called a bar')
print('  a hair one px wide, 20 px of it in light: ', sum(len(find(u8(draw(light(VIOLET, 60), ((x, 70), (x + 3, 89)), 80)))) for x in range(60, 80)), 'of 20 called a bar')
print('  a bar two px wide:                        ', sum(len(find(u8(draw(draw(light(VIOLET), ((x, 70), (x, 80)), 80), ((x + 1, 70), (x + 1, 80)), 80)))) for x in range(70, 90)), 'of 20 found')
print('  a bar beside dark skin (light under 128): ', sum(len(find(u8(draw(light(VIOLET) * .3, ((x, 70), (x, 80)), 50)))) for x in range(70, 90)), 'of 20 found')
print('WELL' if not bad else f'{bad} LINES FAIL'); sys.exit(bad > 0)
