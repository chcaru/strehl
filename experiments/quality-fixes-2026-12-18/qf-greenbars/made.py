"""made.py : a violet light that a program drew, through the look of the black jewel beetle's finish, with and without one column of other light in it.
What must be there for the finish to show a green bar? The light is in steps of the sensor, [red, green, blue]."""
import os, pathlib, sys
import numpy as np
os.environ.setdefault('REMAKE_WORK', '.'); here = pathlib.Path(__file__).resolve().parent; sys.path[:0] = [str(here.parents[2] / 'finishes/black-jewel-beetle-b-deep'), str(here)]
from bars import find
import grade; from see import enc
src = open(grade.__file__.replace('grade.py', 'look.py'), encoding='utf-8').read().split('SRGB =')[0]; ns = {}; exec(compile(src, 'look.py', 'exec'), ns); p = ns['p']
N = 96; Y, X = np.mgrid[:N, :N].astype(np.float32); t = np.exp(-((X - 48) ** 2 + (Y - 48) ** 2) / (2 * 5 ** 2))[..., None]; q = lambda v: np.full((N // 4, N // 4), v, np.float32)
F = dict(m=q(1), B=q(6.), leg=q(0), gain=q(.5), quiet=q(1), calm=q(1)); hue = np.float32([.05, .42, 1.])                        # the hue of the px beside the bar at 4658, 4214 of the merge
def show(change):
    c = t * 20000 * hue + 20; c[46:50, 49] = np.maximum(change(c[46:50, 49]), 0); grade.PAD = 0
    a = (enc(grade.pixel(c.astype(np.float32), F, p, 0, 2000)[0]) * 255 + .5).astype(np.uint8); b = find(a); plain = (enc(c / 20000) * 255 + .5).astype(np.uint8)
    return a[48, 48:51].tolist(), plain[48, 48:51].tolist(), len(b), len(find(plain))
for name, f in {'nothing': lambda v: v, 'all colours twice as light': lambda v: v * 2, 'all colours half as light': lambda v: v * .5, 'all colours a tenth as light': lambda v: v * .1, 'red gone below 0': lambda v: v * [-1, 1, 1],
                'blue at .8': lambda v: v * [1, 1, .8], 'blue at .6': lambda v: v * [1, 1, .6], 'blue at .5': lambda v: v * [1, 1, .5], 'blue at .4': lambda v: v * [1, 1, .4], 'blue at .3': lambda v: v * [1, 1, .3],
                'as at 4658, 4214: green 1.75, blue .48': lambda v: v * [1, 1.75, .48]}.items():
    a, pl, n, m = show(f); print(f'{name:40} picture {a}  bars {n} | plainly shown {pl}  bars {m}')
