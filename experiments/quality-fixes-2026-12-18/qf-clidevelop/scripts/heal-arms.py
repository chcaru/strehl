"""qf-clidevelop, Part 2A: scratch recipes that add one Develop heal over the green-gold scarab's violet place.

    python -I heal-arms.py <saved edits copy> <out dir>

The heal is the recipe's `heals` entry as Develop writes it (qf-restack's dragonfly heal is the model):
`center`, `radius` per axis and `source_offset`, each normalised to the master's width and height (9504 x
6336); a positive offset is to the right or down. The violet place: 91 px in the HDR export, box x 4314..4326,
y 4676..4690; in the master the violet counter finds 33 px at x 4315..4324, y 4678..4689. The specular stripe
there runs up and down, so the sources lie along it, above (below is a bright glint).
Writes one recipe per arm (the saved edits plus the heal, nothing else) and heals.json.
"""
import json
import pathlib
import sys

W, H = 9504, 6336
CENTER = (4319.5, 4683.5)
ARMS = {
    'a-up20-r8x9': ((8, 9), (0, -20)),
    'b-up28-r8x9': ((8, 9), (0, -28)),
    'c-upleft-r8x9': ((8, 9), (-5, -20)),
    'd-up20-r7x8': ((7, 8), (0, -20)),
}
saved = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
out = pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
heals = {}
for name, ((rx, ry), (dx, dy)) in ARMS.items():
    heal = {'center': [CENTER[0] / W, CENTER[1] / H], 'radius': [rx / W, ry / H],
            'source_offset': [dx / W, dy / H]}
    recipe = dict(saved)
    assert not recipe.get('heals'), 'the saved edits already hold heals'
    recipe['heals'] = [heal]
    (out / ('ggs-heal-%s.strehl-edits.json' % name)).write_text(json.dumps(recipe, indent=1), encoding='utf-8')
    heals[name] = {'pixels': {'center': CENTER, 'radius': [rx, ry], 'source_offset': [dx, dy]}, 'heal': heal}
(out / 'heals.json').write_text(json.dumps(heals, indent=1), encoding='utf-8')
print(json.dumps(heals, indent=1))
