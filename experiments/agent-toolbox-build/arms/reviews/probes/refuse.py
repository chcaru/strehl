"""Point 2, the refusals: each on a REAL kept window by the newest program. Nothing may be merged, no turn taken, no folder made."""
from rev import *
import bench, re
from bench import arms
A = sys.modules['bench.arms']; from bench import closed
import time
w = opened('scarab-1')
print('window', w, 'store', w.store.name, 'recipe', w.recipe, 'camera?', {k: v for k, v in w.about.items() if k in ('white', 'black', 'form')})
H, P, L, O = 'STREHL_PYRAMID_COARSE_EVIDENCE', 'STREHL_PYRAMID_PITS', 'STREHL_SITE_LIFT_DETAIL', 'STREHL_PYRAMID_ONE_EXPOSURE'
haze = {H: 'relative-contrast'}
folds = []; real = A._pace.held
for name, sets, more in (
        ('no filled_by', {'today': {}}, {}),
        ('unknown', {'today': {}, 'x': {'STREHL_PYRAMID_PITSS': 'two-reads'}}, dict(filled_by=w.build)),
        ('unknown, nothing near', {'x': {'STREHL_BLAH': 'on'}}, dict(filled_by=w.build)),
        ('wrong value', {'x': {L: 'wohle'}}, dict(filled_by=w.build)),
        ('empty value', {'x': {L: ''}}, dict(filled_by=w.build)),
        ('capital value', {'x': {L: 'Whole'}}, dict(filled_by=w.build)),
        ('wrong value of pits', {'x': haze | {P: 'three'}}, dict(filled_by=w.build)),
        ('refused pair', {'x': haze | {P: 'two-reads', L: 'whole'}}, dict(filled_by=w.build)),
        ('lift off and whole', {'x': {'STREHL_SITE_LIFT': 'off', L: 'whole'}}, dict(filled_by=w.build)),
        ('pits without haze', {'x': {H: None, P: 'two-reads'}}, dict(filled_by=w.build)),
        ('before', {'x': {'STREHL_ALIGN': 'off'}}, dict(filled_by=w.build)),
        ('after', {'x': {'STREHL_GLINT_LAYER': 'off'}}, dict(filled_by=w.build)),
        ('restoration switch, finished on a window without numbers', {'x': {}}, dict(filled_by=w.build, finished=True)),
        ('number of a switch as an int', {'x': {O: 1}}, dict(filled_by=w.build)),
        ('without unknown', {'x': {'without': 'soup'}}, dict(filled_by=w.build)),
        ('without and rule', {'x': {'without': 'restoration'}}, dict(filled_by=w.build)),
        ('planes not there', {'x': {'planes': [9999]}}, dict(filled_by=w.build)),
        ('one plane', {'x': {'planes': [w.numbers[3]]}}, dict(filled_by=w.build)),
        ('lower-case name', {'x': {'strehl_align': 'off'}}, dict(filled_by=w.build)),
        ('wrong camera', {'x': {}}, dict(filled_by=w.build, camera='soup')),
        ('one bad of three', {'today': {}, 'good': haze, 'x': haze | {P: 'two-reads', L: 'whole'}}, dict(filled_by=w.build))):
    A._pace.held = lambda *a, **k: (_ for _ in ()).throw(SystemError('IT WENT ON TO THE MERGE'))
    t = time.time()
    try:
        arms(w, sets, **more); print('##', name, '-> NOTHING SAID')
    except Exception as e:
        print('##', name, f'({time.time()-t:.1f} s) ->', type(e).__name__, str(e).replace(w.build, '<build>')[:700])
print('store holds', sorted(p.name for p in w.store.iterdir()))
