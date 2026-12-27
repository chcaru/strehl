"""More refusals: two faults in one set, a `without` that is none, a switch asked for with finished=True that finish does not take; a wrong camera."""
from rev import *
from bench import arms, fold, render
w = opened('scarab-1'); k = dict(filled_by=w.build, camera='ILCE-7CR:100')
def ask(what, f):
    try: f(); print('##', what, '-> taken')
    except Exception as e: print('##', what, '->', str(e).replace(w.build, '<build>').split('cannot be:')[-1].strip()[:420])
ask('two unknown switches in one set', lambda: arms(w, {'x': {'STREHL_ONE': '1', 'STREHL_TWO': '2'}}, **k))
ask('one unknown, one before the merge, one wrong value', lambda: arms(w, {'x': {'STREHL_ONE': '1', 'STREHL_ALIGN': 'off', 'STREHL_SITE_LIFT_DETAIL': 'x'}}, **k))
ask('without=soup, arms', lambda: arms(w, {'x': {'without': 'soup'}}, **k))
with render.held('review: refusals', need=14):
    ask('without=soup, fold', lambda: fold(w, without='soup', **k))
    ask('camera=soup, one exposure, arms', lambda: arms(w, {'x': {'STREHL_PYRAMID_ONE_EXPOSURE': 'on'}}, filled_by=w.build, camera='soup'))
ask('one exposure, no camera', lambda: arms(w, {'x': {'STREHL_PYRAMID_ONE_EXPOSURE': 'on'}}, filled_by=w.build))
v = opened('scarab-2'); ask('finished=True, a switch that finish does not take', lambda: arms(v, {'x': {'STREHL_TONE_BODY': 'on'}}, finished=True, filled_by=v.build))
