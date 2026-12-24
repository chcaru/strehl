"""A picture written as a table: materials named by pointing, and how light each of them shall look on the screen.

    python table-of-materials.py STACK OUT_FOLDER     (the green scarab, stood upright)

33 pointed places divide the wing cases into the gold net, the turquoise pits and the copper skin between; the same marks
and two tables give two pictures. Every place keeps its captured structure; only light and hue are moved."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kit3'))
import hand                                                                                             # noqa: E402

p, O = hand.open_stack(sys.argv[1], 270), sys.argv[2] + '/'
wings = p.shape([(3260, 2560), (3560, 2420), (4300, 2430), (4640, 2650), (4780, 3700), (4700, 4900), (4300, 5900), (3900, 6250), (3300, 6250),
                 (2700, 6250), (2150, 5700), (1800, 4900), (1740, 3700), (1850, 2650), (2250, 2430), (2900, 2470)], 20)
M = p.materials(dict(
    net=[(3020, 4110, 8), (3005, 4250, 7), (2740, 4280, 8), (2900, 4350, 8), (3010, 4370, 12), (2925, 4470, 10), (4035, 5615, 12), (4150, 5640, 8),
         (4030, 5470, 8), (4105, 5375, 8), (3700, 2680, 9), (3990, 2560, 8)],
    pit=[(2625, 4110, 14), (2780, 4170, 18), (2970, 4280, 12), (3045, 4230, 20), (2850, 4390, 14), (2700, 4410, 12), (2870, 4475, 14),
         (3170, 4245, 12), (4310, 5570, 12), (4250, 5485, 8), (4040, 2580, 9), (4400, 5445, 8)],
    skin=[(4100, 5420, 9), (4090, 5500, 12), (3700, 2430, 12), (2640, 4280, 6), (4180, 5560, 8), (4120, 2480, 10), (3560, 2470, 12),
          (2690, 4240, 6), (4020, 5430, 8)]))
net, pit, skin = (M[n] & wings for n in ('net', 'pit', 'skin'))
rest = p.body & ~wings
flat = lambda *c: hand.Field(lambda w: hand.np.ones(w.shape + (3,), 'f4') * hand.np.array(c, 'f4'))     # noqa: E731
marks = p.mix(flat(.8, .6, 0), net).mix(flat(0, .5, .6), pit).mix(flat(.35, .02, .01), skin)
base = p.develop(exposure=1.4, contrast=1.3, white=4, glints=.25, glint_colour=.85)


def table(rows):
    q = base
    for m, codes, hue in rows:
        q = q.want(m, codes, hue)
    return q


day = table([(net, {5: 45, 50: 125, 90: 190, 99: 222, 99.9: 240}, 90), (pit, {5: 10, 50: 60, 95: 150, 99.9: 210}, 180), (skin, {5: 6, 50: 27, 95: 80}, 45),
             (rest, {5: 6, 50: 34, 95: 160, 99.9: 235}, None)])
night = table([(net, {5: 8, 50: 105, 90: 190, 99: 225, 99.9: 242}, 90), (pit, {5: 2, 50: 7, 95: 45, 99.9: 150}, None), (skin, {5: 1, 50: 5, 95: 22}, None),
               (rest, {5: 2, 50: 13, 95: 150, 99.9: 235}, None)])
if __name__ == '__main__':
    hand.sheet([('as developed', base), ('the marks', marks), ('table: day', day), ('table: night', night)], O + 'table-sheet.png',
               at=[None, (2900, 4300), (4000, 5400)], zoom=1, size=(400, 400))
    day.plate(O + 'table-day.png', 3000, box=(0, 250, 6336, 8950))
    night.plate(O + 'table-night.png', 3000, box=(0, 250, 6336, 8950))
