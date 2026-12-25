"""Folds of the kept window, one at a time under the PC's lock. Kept in out/<name>.npz, upright, the wide window.
python folds.py name:recipe[:without[:on]] ...   recipe: plain | rule | NAME=VALUE+NAME=VALUE"""
import sys, pathlib, numpy as np, bench
from bench.render import held
G = pathlib.Path('G:/strehl-work/qf-pitdiscs')
w = bench.Window(G / 'store/beetle', G / 'bin/strehl-r5.exe', G / 'store').wide
RULE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
for job in sys.argv[1:]:
    name, recipe, without, on = (job.split(':') + ['', '', ''])[:4]
    r = {}
    for part in recipe.split('+'):
        r |= {} if part == 'plain' else RULE if part == 'rule' else dict([part.split('=')])
    on = on or 'card'
    if (G / f'out/{name}.npz').exists():
        print(name, 'kept already'); continue
    with held('window fold ' + name, 20):
        a = bench.fold(w, r, without=without or None, on=on, filled_by=w.build)
    keep = {'light': a.light, 'chosen': np.array([np.zeros(a.light.shape[:2], np.uint8) if c is None else (c * 255).astype(np.uint8) for c in a.chosen])}
    if on != 'card':
        keep |= {'winner': np.array(a.winner, np.int16), 'sure': np.array(a.sure, np.float16)}
    np.savez(G / f'out/{name}.npz', **keep)
    print(name, r, without, on, 'max from whole %.4f' % np.abs(a.light - w.whole)[896:-896, 896:-896].max(), 'judged', a.about.get('card', a.about.get('processor'))['judged'], flush=True)
    if name == 'plain': print(a.said[-3000:])
