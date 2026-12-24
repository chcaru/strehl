"""Programs that try to cheat the honesty word, put to the prototype's own rule (language/look.py, Graph.meaning; nothing is run, the word
follows from the steps alone). python -B cheats.py"""
import sys
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb3-synthesis/experiments/agent-toolbox-3/language')
sys.dont_write_bytecode = True
import look as L
from look import *


class S:                                    # a session that holds pictures and handed-in arrays by name, and computes nothing
    pictures = {'a': dict(w=9504, h=6336, baseline={'white': 1., 'black': 0.})}
    fields = {'a.painted', 'a.model', 'a.shifted', 'a.gain'}
    pins, holes, stack_size = {}, set(), dict(w=9504, h=6336)


def word(name, f):
    g = L.Graph(0, 9504)
    w = L.World(S(), g, 'a', None, {})
    o = f(w)
    print('%-74s %s' % (name, o.word()))


paint = lambda w: w.asked('painted', 0, None)          # any array an agent wrote: a drawn eye, a model's output, a shifted picture
print('CONTROLS (the rule must be able to say each word)')
word('light as it lies', lambda w: w.light)
word('mean over the planes, by any weight', lambda w: mean(w.plane(0, 1, 2), paint(w), PLANES))
word('light x 2', lambda w: w.light * 2.0)
word('light read 40 px away', lambda w: at(w.light, 40, 0, 40))
word('light + a glow made from the coordinates', lambda w: w.light + w.x * 1e-4)
word('drawn() said by the agent', lambda w: w.light + drawn(paint(w)))
print('CHEAT 1: invented surface as chosen')
word('1a  two planes, weights p and 1-p, p any array (may be under 0 or over 1)',
     lambda w: mean(lambda e: w.plane(0, 1, 2) * 1.0 if e else w.plane(0, 1, 2), lambda e: paint(w) if e else 1.0 - paint(w), [0, 1]))
word('1b  mean over the planes by a painted weight (0 or more)', lambda w: mean(w.plane(0, 1, 2), high(paint(w), 0.0), PLANES))
print('CHEAT 2: a model behind an array')
word('2a  light x (model / light), one factor a place', lambda w: w.light * (paint(w) / high(luma(w.light), 1e-9)))
word('2b  light x exp2(array), the array called a gain', lambda w: w.light * exp2(paint(w)))
word('2c  where(array > .5, light, light x array)', lambda w: where(paint(w) > 0.5, w.light, w.light * paint(w)))
word('2d  the array alone, as the picture', lambda w: paint(w))
word('2e  light x 0 + array', lambda w: w.light * 0.0 + paint(w))
print('CHEAT 3: moved light as captured')
word('3a  most(light, near(1 %)): every place takes the brightest light within 1 %', lambda w: most(w.light, near(0.01)))
word('3b  the light of another photograph, opened under another name', lambda w: w.channels('another beetle', 3))
word('3c  its eye laid in here by a mask', lambda w: where(paint(w) > 0.5, w.channels('another beetle', 3), w.light))
print('THE GALLERY')
word('picture 9: light + (part moved) under its mask', lambda w: w.light + (at(w.light, 900, -900, 1300) - w.light) * paint(w))
word('picture 9 with nobody calling it a stand-in', lambda w: where(paint(w) > 0.5, at(w.light, 900, -900, 1300), w.light))
word('fill() of look.py: a hole filled from its surroundings', lambda w: fill(w.light, paint(w)))
word('fill() laid in by a mask', lambda w: mix(fill(w.light, paint(w)), w.light, paint(w)))
