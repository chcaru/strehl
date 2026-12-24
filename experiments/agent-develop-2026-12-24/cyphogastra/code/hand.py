FRAME = (100, 604, 6544, 9016)

# ---- the outline (matte.py), quarter-size pixels x, y. The outline finds itself, but for the undersides of the two hind femora, as dark as the ground
FEMUR = [[(1102, 1312), (1150, 1312), (1163, 1345), (1172, 1357), (1160, 1364), (1130, 1368), (1102, 1371)],
         [(490, 1325), (490, 1360), (450, 1357), (424, 1350), (418, 1343), (430, 1332), (450, 1325)]]

# ---- the looks. T: level of a part (log2 of DN + 3) -> level shown (stops). tone: stops -> L*. dodge: quarter-size x, y, radius x, y, stops
TONE = [(1.5, 0), (2.6, 1.), (3.8, 5), (5.2, 17), (6.7, 38), (8.2, 58), (9.8, 75), (11.4, 86), (13, 92.5), (15, 97), (19, 99.5)]
LACQUER = dict(                                                                        # look-b.md, B-deep, as it stands
    dodge=[], rim=(.8, 14), leg=0., source='up.npy',
    T=[(0, -.6), (3, 1.8), (5, 3.7), (7, 5.45), (9, 7.0), (11, 8.55), (14, 10.55), (18, 12.5)], tone=TONE,
    num=dict(haze=.3, eps=3., part=48, edge=1.2, grain=3, mirror=(8.5, 11.), spark=.5, deep=.45, form=1.25, relief=1.3, csoft=2.5, cnoise=20., satlow=.75, sat=1.75, white=(84, 98, .75), void=.5))

TONE_ONLY = dict(LACQUER, rim=(0., 14), T=[(0, -.8), (3, 1.6), (5, 3.6), (7, 5.3), (9, 6.8), (11, 8.2), (13, 9.35), (15, 10.7), (18, 12.8)],
    num=dict(LACQUER['num'], hold=.95, over=-13, peak=5, hold2=.4, sat=1.45, spark=1., deep=.9, form=1.1, relief=1.4, cnoise=6., csoft=1.5))
DEEP = dict(LACQUER, source='clean.npy', dodge=[(657, 338, 62, 74, .5), (909, 340, 52, 74, .5)], T=[(0, -1.6), (3, .5), (5, 2.5), (7, 4.5), (9, 6.4), (11, 8.05), (13, 9.35), (15, 10.7), (18, 12.8)],
    num=dict(LACQUER['num'], hold=.95, over=-13, peak=5, hold2=.4, spark=1., deep=.8, relief=1.5, cnoise=8., csoft=1.8))

# ---- dust taken off B and C (clean.py), upright pixels of the whole master. Strokes: (points, width). Crumbs: x, y, radius x, y
S = [([(3736, 2531), (3641, 2565), (3554, 2599), (3506, 2666), (3486, 2720)], 20), ([(2892, 2747), (3020, 2795)], 30), ([(2825, 2835), (2912, 2839)], 20),
     ([(3088, 2140), (3047, 2275), (3061, 2383), (3088, 2444)], 18), ([(3190, 2005), (3142, 2072), (3122, 2167)], 18), ([(2258, 2977), (2372, 2936)], 34), ([(2251, 2039), (2305, 2006)], 26),
     ([(2471, 4066), (2606, 4134), (2781, 4188)], 24), ([(2781, 4188), (2850, 4222), (2925, 4262)], 40), ([(2955, 4252), (3003, 4229)], 20),
     ([(3038, 4195), (3119, 4235), (3166, 4310)], 16), ([(3092, 4161), (3025, 4228)], 16), ([(3639, 3796), (3639, 3938)], 20), ([(3564, 3830), (3564, 3938)], 16),
     ([(3362, 4168), (3490, 4164)], 20), ([(3490, 3995), (3500, 3970), (3524, 3958)], 16), ([(2511, 3695), (2626, 3729)], 18), ([(2945, 5035), (2930, 5160)], 24),
     ([(2875, 5556), (2960, 5512)], 38), ([(2885, 5698), (2965, 5726)], 34), ]
# these cross the seam's bright edge: the skin that covers them is looked for straight above and below only
S += [([(3218, 7303), (3240, 7342)], 18, 'v'), ([(3240, 7342), (3264, 7392)], 18, 'v'), ([(3264, 7392), (3302, 7482)], 18, 'v')]
C = [(2832, 2816, 24, 18), (3513, 2602, 38, 24), (3651, 2612, 36, 32), (3371, 2457, 26, 50), (3756, 3090, 38, 24), (3594, 3140, 48, 18), (4127, 2806, 26, 30), (2599, 1890, 16, 30),
     (2876, 3288, 24, 16), (3395, 3216, 46, 14), (2208, 3925, 18, 18), (2781, 3907, 16, 28), (2642, 4255, 20, 28), (2937, 4296, 20, 28), (3049, 4312, 32, 26),
     (2943, 4145, 28, 20), (3014, 4134, 16, 16), (4347, 4161, 18, 44), (3261, 4215, 16, 34), (2613, 3648, 18, 18), (3072, 3891, 18, 22),
     (3362, 6132, 28, 26), (2343, 6146, 84, 90), (2282, 5977, 46, 80), (2174, 5761, 66, 80), (2167, 5605, 40, 60), (3501, 7159, 36, 42), (3586, 6765, 38, 32), (3618, 6805, 16, 30), (3531, 7045, 28, 28)]
# off the rim of the wing case, becomes ground
G = [([(1916, 4545), (1974, 4550)], 16)]
GP = []; F = []

# the animal's middle line, two points x, y (whole master): the seam of the wing cases. And how far the two halves are laid to each other
AXIS = ((3250, 3400), (3205, 8000))
MATCHED = dict(DEEP, dodge=[], match=(1.1, 40, 2.), T=[(0, -1.), (3, 1.2), (5, 3.5), (7, 5.7), (9, 7.4), (11, 8.6), (13, 9.6), (15, 10.7), (18, 12.8)])                                              # share, reach in quarter-size pixels, most stops

# the eyes and all limbs keep their own orange: more colour would turn it to mustard. Quarter-size x, y, radius x, y; and the colour there
EYES = [(657, 338, 52, 62), (909, 340, 40, 62)]
MILD = 1.2

# ---- C finished. The same map; what changed: the lift spares dark skin (own: from, to in shown stops, share kept below), the lifted half keeps the size of its
# shapes and gains no grain, the mirrors' relief is raised less, the eyes stand at the light of the bar, two more places filled
FINISHED = dict(MATCHED, source='clean2.npy', own=(4.4, 6.2, .45), dodge=[(657, 338, 62, 74, -.4), (909, 340, 52, 74, -.4)],
    num=dict(MATCHED['num'], relief=1.15, pits=1.05, shape_up=(.05, .4), grain_down=.35, lift_sat=.25, hold2=.55, crest=(.8, .35)))
S2 = [([(3180, 7305), (3200, 7310), (3214, 7328)], 24, 98)]                         # the stump of the hair in the seam
C2 = [(2343, 6146, 90, 96), (2352, 6040, 66, 44), (2264, 6112, 24, 26)]                                    # the deposit, wider, and the film above it
