"""final-2.png, 'The spur': the same light and colour as final.png, cut to the right hind leg; the gold steps back for it."""
import final, prog
P, p = final.P, final.p
g = final.g.expose(-.7, P['trunk'].blur(10)).expose(.3, p.ellipse(4900, 6200, 1300, 2300, .6) & P['legs'])
g = g.expose(-6, p.shape([(5250, 3600), (6330, 3600), (6330, 5050), (5650, 5050)], 10))   # the middle foot would hang in from the edge
g = g.expose(-2.2, (P['tail'] | p.shape([(2200, 6100), (4500, 6100), (4500, 7000), (2200, 7000)], 20)) & P['tail'].blur(6))   # the tail is not what this one is about
if __name__ == '__main__':
    g.develop(**prog.TONE).plate('final-2.png', 3000, turn=1.6, box=(2920, 4080, 2720, 4000))
