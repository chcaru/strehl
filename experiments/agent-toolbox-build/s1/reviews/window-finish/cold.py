"""Point G: the page followed word for word, cold; then what it says it refuses, and finishes that ought to agree with the whole render."""
import os, sys, pathlib, json, traceback
G = pathlib.Path('G:/strehl-work/tb-review-window-finish'); H = G/'cold'; H.mkdir(exist_ok=True)
os.environ.update(BENCH_STORE=str(H), BENCH_PROGRAM=str(G/'bin/strehl.exe'), TEMP=str(G/'temp'), TMP=str(G/'temp'), LOCALAPPDATA=str(G/'local'))
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-window-finish/scripts')
import numpy; from bench import *
m = made_stack()
w = window(m.stack, at=m.places['pit'], size=200, store=m.store)
a = finish(w)
b = finish(w, w.recipe | {'STREHL_GLINT_LAYER_RADIUS': '8'})
print('EXAMPLE', abs(b.light - a.light).max() * 65535, numpy.hstack([a.light, b.light]).shape, 'edge', a.edge); print(repr(a)); print(a.measured); print(json.dumps(a.about, indent=0)[:900]); print('said:', a.said[-700:])
print('refused:', w.refused, '| finish.json there', sorted(p.name for p in w.folder.iterdir()))
def t(what, f):
    try: r = f(); print('--', what, '->', repr(r)[:300])
    except Exception as e: print('--', what, '->', type(e).__name__, str(e)[:700].replace('\n', ' '))
t('a photograph of another size', lambda: a)
t('switch of the measurement without alone', lambda: finish(w, {'STREHL_DETAIL': 'crisp'}))
t('the same with alone', lambda: finish(w, {'STREHL_DETAIL': 'crisp'}, alone=True))
t('alone', lambda: finish(w, alone=True))
t('my own merge, the shape of the place', lambda: abs(finish(w, light=w.whole).light-a.light).max()*65535)
t('my own merge, the shape of w.wide', lambda: abs(finish(w, light=w.wide.whole).light-a.light).max()*65535)
t('my own merge and a switch of the merge', lambda: finish(w, {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}, light=w.whole))
t('replay', lambda: finish(w, light=replay(w).light))
t('processor', lambda: abs(finish(w, on='processor').light-a.light).max())
t('camera on a window that names its noise', lambda: finish(w, camera='ILCE-7CR:100'))
t('tone switch', lambda: finish(w, {'STREHL_TONE_GROUND': 'key'}))
t('develop(a, name=)', lambda: develop(a))
t('w.wide', lambda: finish(w.wide))
def one():
    s = window(m.single, at=m.places['pit'], size=200, store=m.store, switches={'STREHL_PIXEL_SHIFT': 'off'}); f = finish(s); print('   single:', f.about['layer'], f.about['restored'], f.light.shape); return f
t('a stack of single shots', one)
f = w.folder/'finish.json'; keep = f.read_bytes(); s = w.folder/'finish.sha256'; ks = s.read_bytes()
f.write_bytes(keep[:len(keep)//2]); t('finish.json cut short', lambda: finish(w)); print('   the window is still known:', w.folder.is_dir(), list((H).rglob('asked/*.json'))[:1] != [])
f.write_bytes(keep); s.unlink(); t('its SHA gone', lambda: finish(w)); s.write_bytes(ks)
f.unlink(); t('no finish.json', lambda: finish(w)); f.write_bytes(keep)
w2 = window(m.stack, at=m.places['pit'], size=200, store=m.store); t('again', lambda: finish(w2))
r = json.loads(keep)
for gone in ('gains', 'matrix', 'subject', 'noise', 'restoration', 'stops'):
    q = {k: v for k, v in r.items() if k != gone}; p = H/'less.json'; p.write_text(json.dumps(q)); t(f'measured= a file without {gone}', lambda: abs(finish(w, measured=p).light-a.light).max()*65535)
