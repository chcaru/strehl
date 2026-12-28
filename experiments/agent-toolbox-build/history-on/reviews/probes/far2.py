"""As far.py: a cleared dust dot, and an area of the ground key set to black, with Relief on."""
t = open(r'G:\strehl-work\tb-review-history-on\probes\far.py').read(); exec(t[:t.index("for bare in (False, True):")])
DOT = {'format': 1, 'ground_spots': [{'frame': [900, 600], 'origin': [350, 260], 'lit': [[y, 0, 20] for y in range(20)]}]}
AREA = {'format': 1, 'areas': [{'region': 'r', 'choice': 'black', 'outline': ''}]}
B = {'key': 'ground', 'enabled': True, 'threshold': 0.0005, 'softness': 0.0005}; G2 = G | {'shape': {'kind': 'ellipse', 'center': C, 'radius': [.05, .05]}, 'adjustments': {}}
import inspect
for bare in (False, True):
    for n, side, body, more in (('a cleared dot', 'ground-spots', DOT, {'backdrop': B}), ('an area of the key made black', 'key-areas', AREA, {'backdrop': B, 'regions': [G2]})):
        f = run / f'result.strehl-{side}.json'; f.unlink(missing_ok=True)
        try: a = pic(bare, **more); f.write_text(json.dumps(body)); b = pic(bare, **more)
        except AssertionError as no: say(n, str(no)[-300:]); f.unlink(missing_ok=True); continue
        f.unlink(); d = np.abs(a - b).max(-1); y, x = np.nonzero(d); far = np.hypot((x + .5) / 900 - C[0], ((y + .5) / 600 - C[1]) * 600 / 900) > .09
        say(f'{"on the subject" if bare else "the old way   "}, {n}', f'{len(x)} moved, {far.sum()} far')
