"""What the packing of a painting changes, in exact geometry (shapely): no raster of anybody's. Run from the worktree's root."""
import sys,importlib.util,runpy,types
sys.path.insert(0,'scripts')
import numpy as np, shapely
from shapely.geometry import LineString,Point
from bench import painted
src=open(__file__.replace('exact-probe','painted-probe'),encoding='utf-8').read()
head=src[src.index('def walk'):src.index('def quiet')]
ns={'math':__import__('math'),'np':np}; exec(head,ns)
SIZE=(6444,8412); F=shapely.box(0,0,*SIZE)
def geo(st):
    g=shapely.Polygon()
    for rub,k,p in st:
        o=(LineString(p) if len(p)>1 else Point(p[0])).buffer(2**(k/4),quad_segs=32)
        g=g.difference(o) if rub else g.union(o)
    return g.intersection(F)
for n,st in ns['DRAWN'].items():
    b=painted.unpack(painted.pack(st,'a1b2c3d4','B',SIZE),'a1b2c3d4',SIZE)[1]
    A,B=geo(st),geo(b)
    a,c=painted.drawn(st,SIZE),painted.drawn(b,SIZE)
    print(f'{n:26s} exact geometry {A.symmetric_difference(B).area/A.area:.4f}; bench raster both sides {painted.apart(a,c):.4f}; raster area over true area {c.sum(dtype=float)/B.area:.3f}')
