"""What window and fold refuse, and in which words, on the made stack. Run in the repository folder: python refusals.py"""
import sys, time, pathlib
sys.path.insert(0, 'scripts')
from bench import *
import numpy
m = made_stack()
P = m.places['pit']
def t(name, f):
    s = time.time()
    try:
        r = f(); r = 'OK ' + (type(r).__name__ if not isinstance(r, str) else r)
    except BaseException as e:
        r = f'{type(e).__name__}: {str(e)[-420:]}'
    print(f'== {name} [{time.time()-s:.1f}s]\n   {r}')
W = lambda **k: window(m.stack, at=k.pop('at', P), size=k.pop('size', 200), store=k.pop('store', m.store), **k)
t('no store', lambda: window(m.stack, at=P, size=200))
t('right edge', lambda: W(at=(960, 600)))
t('bottom edge', lambda: W(at=(500, 1240)))
t('left edge', lambda: W(at=(40, 600)))
t('odd size', lambda: str(W(size=201).shape))
t('odd at', lambda: str((W(at=(367, 701)).where(0, 0), W(at=(367, 701)).shape)))
t('turn 0', lambda: str(W(turn=0).shape))
t('single remosaic', lambda: window(m.single, at=P, size=200, store=m.store))
w1 = None
def single():
    global w1; w1 = window(m.single, at=P, size=200, store=m.store, switches={'STREHL_PIXEL_SHIFT': 'off'})
    return str((w1.worst, w1.planes[0].shape, fold(w1).light.shape))
t('single off', single)
w = W()
for k in ('clamp', 'gate', 'haze', 'pooled', 'lift', 'noise'):
    t('without ' + k + ' card', lambda: str(float(abs(fold(w, without=k).light - fold(w).light).max())))
    t('without ' + k + ' cpu', lambda: str(float(abs(fold(w, without=k, on='processor').light - fold(w, on='processor').light).max())))
H = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
t('haze on, without haze', lambda: str(float(abs(fold(w, H, without='haze').light - fold(w).light).max())))
t('haze on vs plain', lambda: str(float(abs(fold(w, H).light - fold(w).light).max())))
t('pre-merge switch', lambda: fold(w, {'STREHL_SITE_HITS': 'reject'}))
t('post-merge switch', lambda: fold(w, {'STREHL_RESTORE_GLINTS': 'carry'}))
t('unknown switch', lambda: fold(w, {'STREHL_NONSENSE': 'x'}))
t('bad stage', lambda: fold(w, without='clmap'))
t('bad on', lambda: fold(w, on='gpu'))
t('haze= ', lambda: fold(w, haze='relative-contrast'))
t('inside= ', lambda: fold(w, inside=1))
t('strikes window', lambda: str(W(switches={'STREHL_SITE_HITS': 'reject'}).worst))
t('winner on card', lambda: str(fold(w).winner))
t('recipe says', lambda: str((w.recipe, W(switches=H).recipe)))
t('map', lambda: str(W(map=w.folder / 'map.txt').worst))
t('string stack missing', lambda: window('G:/nowhere', at=P, store=m.store))
t('fold on not a window', lambda: fold(m))
print(sorted(p.name for p in m.store.iterdir()))
print(sorted(p.name for p in m.stack.iterdir() if p.suffix != '.ARW'), sum(f.stat().st_size for f in m.store.rglob('*') if f.is_file()) / 1e6)
