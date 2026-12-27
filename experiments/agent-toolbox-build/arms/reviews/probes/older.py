"""Bar 2, inputs of the reviewer's: the refusals at a real kept window, by the newest program and by an older one that lacks the site switch."""
from rev import *
import bench, contextlib, io
from bench import arms
w = opened('scarab-1'); more = dict(filled_by=w.build, camera='ILCE-7CR:100')
S = {'fusion': {'STREHL_FUSION': 'depth'}, 'estimator': {'STREHL_WINDOW_RADIUS': '9'}, 'weights': {'STREHL_WEIGHT_MATH': 'platform'}, 'quantiles': {'STREHL_PYRAMID_ENSEMBLE_Q': '.2,.4'},
     'tone': {'STREHL_TONE_GROUND': 'off'}, 'measures': {'STREHL_DETAIL': 'high'}, 'glints': {'STREHL_GLINT_LAYER': 'off'}, 'two wrong': {'STREHL_FUSION': 'depth', 'STREHL_TONE_GROUND': 'off', 'STREHL_PYRAMID_PITS': 'nonsense'},
     'unknown': {'STREHL_SITE_LIFT_DETIAL': 'whole'}, 'before': {'STREHL_PIXEL_SHIFT': 'off'}}
for finished in (False, True):
    print('######## finished', finished)
    try: arms(w, {'today': {}} | S, finished=finished, **more); print('NOT REFUSED')
    except ValueError as e: print(e)
print('######## the older program')
old = pathlib.Path('G:/strehl-work/help-run/bin/strehl-main-016109183.exe')
w.program = old
try: arms(w, {'today': {}, 'site': {'STREHL_SITE_LIFT_DETAIL': 'whole'}}, **more); print('NOT REFUSED')
except (ValueError, TypeError, FileNotFoundError) as e: print(e)
for q in ('STREHL_FUSION', 'STREHL_WINDOW_RADIUS', 'STREHL_DETAIL', 'STREHL_SITE_LIFT', 'STREHL_TONE_GROUND', 'STREHL_PIXEL_SHIFT', 'STREHL_GLINT_LAYER_WHICH' ):
    o = io.StringIO()
    with contextlib.redirect_stdout(o): bench.help(q)
    print('----', q, '\n', o.getvalue()[:900])
