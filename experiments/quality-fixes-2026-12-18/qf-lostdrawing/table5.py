"""The table of question 5 as Markdown, from the kept figures.   python -B table5.py"""
import json
from common import *
from folds import folder
LETTER = {'haze': 'H', 'haze-from-1': '1', 'pits': 'P', 'one-exposure': 'E', 'per-level': 'L', 'bound': 'B'}
print('| Subject, place | Drawn from | Slope | Least | Why | Back by |\n| --- | --- | --- | --- | --- | --- |')
for n in ('dragonfly', 'beetle', 'scarab'):
    m, l = np.load(folder(n) / 'arms.npz'), np.load(folder(n) / 'least.npz')
    share = l['share'] if 'share' in l.files else l['low']
    for g in json.loads((folder(n) / 'places.json').read_text()):
        i, j = g['i'], g['j']
        s = m['today-slope'][i, j]
        back = ' '.join(c for a, c in LETTER.items() if a + '-share' in m.files and m[a + '-share'][i, j] >= .8 and m[a + '-like'][i, j] >= .8)
        print('| %s %d,%d | %s | %.2f | %.2f | %s | %s |' % (n, g['x'], g['y'], g['pool'], s, share[i, j], l['kind'][i, j] if s < .5 else 'not lost', (back or 'none') if s < .5 else ''))
