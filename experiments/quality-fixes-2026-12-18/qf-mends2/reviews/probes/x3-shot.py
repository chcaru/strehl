"""How many separate places the pairs show, and the author's finished shot kept as an array."""
from base import *
import pickle
c = [r for r in json.load(open(O / 'cards.json')).values() if r['kind'] == 'pair']
for reach in (90, 45):
    left, n = list(range(len(c))), 0
    while left: todo, n = [left.pop(0)], n + 1; 
    # groups joined by overlap
    g = list(range(len(c)))
    for i in range(len(c)):
        for j in range(i): 
            if max(abs(c[i]['x'] - c[j]['x']), abs(c[i]['y'] - c[j]['y'])) < reach: a, b = g[i], g[j]; g = [b if v == a else v for v in g]
    print('squares joined when centres lie under', reach, 'px apart: groups', len(set(g)))
s, who = pickle.loads((A / 'shot-4a46526f.pkl').read_bytes()); print(s.shape, s.dtype, who.shape); np.save(O / 'shot.npy', s); np.save(O / 'who.npy', who)
