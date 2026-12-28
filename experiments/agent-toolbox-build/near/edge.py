"""Line B: how far the two merges differ along the edge of the mended glint, against plain circles by lot; and line 1's a and b under the recipe of the finished picture.

    python -B edge.py both"""
from setup import *                                                             # noqa: F403
import cv2

X, Y, R, PLANE, LOT = 4137, 4517, 40, 140, 200
w = window(KEPT / SCARAB[0], at=(X, Y), size=400)
theirs = window(KEPT / SCARAB[2]).recipe                                        # this one was filled as the finished picture's merge was made
print('the window of the glint was filled under', w.recipe or 'an empty recipe', '; the finished picture\'s merge under', theirs)
print('its rejecting of site hits acts before a merge, and its ring after it: a fold can take the haze rule alone')
haze = {k: v for k, v in theirs.items() if k == 'STREHL_PYRAMID_COARSE_EVIDENCE'}
shot = w.planes[w.numbers.index(PLANE)]
i, j = np.indices(w.shape)
x0, y0 = w.where(0, 0)
i, j = i + y0 - Y, j + x0 - X
for name, recipe in (('as the window was filled', dict(w.recipe)), ('with the haze rule', w.recipe | haze)):
    with card('the edge'):
        today = fold(w, recipe, filled_by=w.build)
        a = fold(w, recipe, inside=(X, Y, R), into=today, filled_by=w.build)
        few = fold(w, recipe, planes=a.near[0].planes, filled_by=w.build).light
    was, part = today.light, a.laid > .5
    jump = np.abs(few - was)[..., 1] / np.maximum(cv2.GaussianBlur((few + was)[..., 1] / 2, (0, 0), 3), 5)

    def along(m):
        """The middle jump along the edge of a mask."""
        m = (m > .5).astype(np.uint8)
        return float(np.median(jump[(m ^ cv2.erode(m, np.ones((3, 3), np.uint8))) > 0]))
    circle = lambda y, x: np.hypot(i - y, j - x) < R
    lot = [along(circle(*v)) for v in np.random.default_rng(7).integers(-90, 91, (LOT, 2))]
    mine, plain, middle = along(a.laid), along(circle(0, 0)), float(np.median(lot))
    print(f'{name}: planes {a.near[0].planes}')
    for what, v in (('today', today), ('mended', a)):
        q, green = drawing(w, v, cell=20).at(X, Y, size=60, plane=PLANE), float((v.light[..., 1] * part).sum() / (shot[..., 1] * part).sum())
        print(f'  {what}: light {green:.3f}, kept {q["kept"]}, alike {q["alike"]}')
    print(f'  must fail: the plain circle at the glint {plain:.1%} {"holds" if plain <= middle else "FAILS"}')
    print(f'  the edge of the call {mine:.1%} {"holds" if mine <= middle else "FAILS"}; {LOT} circles by lot: the middle one {middle:.1%}, '
          f'eight in ten {np.quantile(lot, .1):.1%} to {np.quantile(lot, .9):.1%}')
