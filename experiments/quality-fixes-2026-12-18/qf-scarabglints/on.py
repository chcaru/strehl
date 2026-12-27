"""The one-exposure merge of the kept windows, finished with the switches of the cure's whole master: python -B on.py scarab-3 scarab-2 scarab-1
One thing differs from that master: STREHL_PYRAMID_ONE_EXPOSURE=on in place of STREHL_PYRAMID_PITS=two-reads. The glint limit stays at 3."""
from base import *
from bench import render

for name in sys.argv[1:]:
    w = arms.place(name, 256); print(name, w.where(0, 0), w.shape)
    with render.held('scarabglints ' + name, need=14):
        a = bench.fold(w, arms.HAZE | {'STREHL_PYRAMID_ONE_EXPOSURE': 'on'}, filled_by=w.build, camera=None if w.about.get('noise') else arms.CAMERA)
    f = arms.finished(name, w, a, arms.LAYER | {'STREHL_GLINT_LAYER_CONSERVE': '3'})
    np.save(G / 'out' / f'on-{name}.npy', f)
    old = OLD / 'out' / f'arm-{name}-b-one-rgb.npy'
    if old.exists():
        d = np.abs(f - np.load(old)); print('against the same without the limit of 3: values that differ', f'{np.mean(d > 0):.3%}, most {d.max():.3f}')
