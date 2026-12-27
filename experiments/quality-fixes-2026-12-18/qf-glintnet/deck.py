"""A deck for a blind read of the merge before and after, over one kept window.     python deck.py <window> <before> <after> <new folder> x,y ...
Whoever makes it must not read it. The key stays sealed until d.read."""
from common import *
import bench
from report import got

if __name__ == '__main__':
    name, before, after, to = sys.argv[1:5]; w = opened(name)
    d = bench.judge(to, {'today': np.array(got(name, before)), 'whole differences': np.array(got(name, after))}, shots=w, picked=[('beside a glint', tuple(int(q) for q in s.split(','))) for s in sys.argv[5:]])
    print(d); print(d.cards, 'cards;', d.page)
