"""final.png: the whole beetle, 'gold cools to blue'. From the untouched stack; about a minute."""
import sys, numpy as np, hand, prog
p = prog.open_(); P = prog.parts(p)
q, small, crumbs = prog.cleaned(p, P)
q = q.own(prog.mend, 6)
g = prog.grade(q, p, P, gold=92, dome=2.2)
g = prog.heart(g, p, P)
# the right hind foot and left spur lie in the lamp's lee: up, so that the ring of blue closes
g = g.expose(.75, p.ellipse(3900, 8350, 1000, 900, .7) & P['legs'])
g = g.expose(.45, p.ellipse(1800, 6350, 520, 450, .7) & P['legs'])
# the form turns away into the black over its last px instead of being cut out
g = g.expose(p.body.blur(30).point(lambda a: -2.2 * (1 - hand.step(a, .45, .95))), P['legs'])
# front of the head, eyes and tail: just enough to be there
g = g.expose(.55, p.ellipse(3200, 1500, 950, 500, .6) & P['trunk']).expose(.5, P['tail'])
# old earth in the joints and at the end of the wing cases: quieter, not gone
earth = q.chroma(4).point(lambda a: 1 - hand.step(a, .07, .13)) & q.light(-6.2, 5, size=3) & ~(small | crumbs).grow(12) & ~P['elytra'] & ~P['eyes']
band = p.shape([(2200, 6020), (4500, 6020), (4400, 6330), (2300, 6330)], 25)
shins = p.shape([(900, 4000), (1900, 4000), (1900, 5800), (1700, 6230), (1000, 6330)], 20) | p.shape([(4600, 4200), (5600, 4200), (5500, 6720), (3900, 7300), (3900, 6900), (4800, 6300)], 20)
g = g.expose(-1.3, earth & ((P['legs'] & ~shins) | P['tail'] | band))
g = g.expose(-.5, p.chroma(5).point(lambda a: 1 - hand.step(a, .05, .12)) & P['elytra'])
blue = p.hue(262, 45) & P['legs']
g = g.colour(1.15, 0, blue).glow(40, .10, -2.0, P['legs'])
# emerald pits against the gold, their grey floors down again, and the back as one dome of light
em = p.hue(168, 40).blur(3) & P['elytra']
g = g.expose(.55, em).colour(1.3, 0, em)
g = g.expose(-.5, p.chroma(5).point(lambda a: 1 - hand.step(a, .05, .12)) & P['elytra'])
g = g.expose(p.ellipse(3150, 3200, 1750, 3600, 1).point(lambda a: -.7 * (1 - a) + .2 * a), P['trunk'].blur(15))
f = g.develop(**prog.TONE)
if __name__ == '__main__':
    out, side = (sys.argv[1:] + ['final.png', '3000'])[:2] if len(sys.argv) > 2 else ('final.png', 3000)
    f.plate(out, int(side), turn=1.6, box=(180, 280, 6150, 8900))
