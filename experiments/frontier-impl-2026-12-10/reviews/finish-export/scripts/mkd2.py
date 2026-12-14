import json, copy
base = json.load(open('recipes/scarab.json'))
crop = {"min": [5800/9504, 2800/6336], "max": [6580/9504, 3580/6336]}
arms = {
  'owner': {},
  'glints025': {'glints': 0.25},
  'glints0': {'glints': 0.0},
  'hlwh-100': {'global': {'highlights': -100.0, 'whites': -100.0}},
  'exp-2': {'global': {'exposure': -2.0}},
}
for name, ch in arms.items():
    for ev, tag in ((0.0, 'e0'), (0.125, 'ep'), (-0.125, 'em')):
        r = copy.deepcopy(base)
        r['crop'] = crop
        if 'glints' in ch:
            r['glints'] = ch['glints']
        g = ch.get('global', {})
        for k, v in g.items():
            r['global'][k] = v
        r['global']['exposure'] = g.get('exposure', 0.0) + ev
        json.dump(r, open(f'd2/{name}-{tag}.json', 'w'))
json.dump([{"name": "crop", "settings": {"format": "png", "color_space": "srgb", "hdr": False, "quality": 100, "speed": 10}}], open('jobs/d2.json', 'w'))
