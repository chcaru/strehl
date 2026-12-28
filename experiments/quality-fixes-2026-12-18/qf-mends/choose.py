"""What the author's eye chose of the places that `lost` named, before any finished picture was measured. x, y are px of the upright merge.

Looked at: every place at 3 times, the sharp shot, the merge of the newer final and the mended merge beside each other."""
KEPT = {
    'one': [
        (4092, 4920), (4104, 4880), (4116, 4724), (4116, 5016), (4132, 4520), (4136, 5288),
        (4144, 4908), (4148, 5080), (4148, 5232), (4168, 5008), (4172, 4592), (4184, 5368),
        (4188, 4508), (4188, 4736), (4220, 4632), (4228, 4728), (4236, 4444), (4244, 5032),
        (4260, 4788), (4260, 5352), (4268, 4908), (4268, 5204), (4276, 4712), (4276, 5000),
        (4276, 5252), (4276, 5312), (4300, 4864), (4304, 5176), (4308, 4536), (4308, 5404),
        (4312, 5096), (4316, 5048), (4332, 4600), (4340, 5196), (4340, 5312), (4344, 4912),
        (4360, 4820), (4420, 4852), (4424, 4600), (4500, 4712)],
    'two': [
        (1844, 3440), (1876, 3468), (1900, 3760), (1916, 3428), (1932, 3180), (1976, 3420),
        (1984, 3060), (1984, 3644), (1984, 3728), (2004, 3804), (2036, 2808), (2044, 3396),
        (2052, 2956), (2060, 3140), (2076, 3604), (2076, 3816), (2108, 3028), (2112, 3196),
        (2124, 3692), (2124, 3852), (2132, 3456), (2136, 3408), (2140, 3292), (2144, 2844),
        (2148, 3516), (2156, 2612), (2156, 3780), (2176, 3348), (2180, 3220), (2204, 2804),
        (2208, 2684), (2216, 3300), (2216, 3596), (2224, 2620), (2228, 3216), (2240, 3132),
        (2252, 2568), (2252, 3432), (2268, 2780), (2276, 2900), (2276, 3872), (2280, 3044),
        (2280, 3724), (2284, 2736), (2284, 3668), (2308, 3252), (2308, 3552), (2312, 3436),
        (2316, 2572), (2316, 2812), (2324, 3152), (2332, 2864), (2340, 3860), (2344, 2644),
        (2356, 3260), (2360, 2712), (2380, 3508), (2380, 3576), (2388, 2752), (2396, 2804),
        (2400, 3204), (2404, 3028), (2408, 2880), (2408, 3876), (2424, 2500), (2428, 2832),
        (2432, 2992), (2440, 3268), (2448, 2656), (2456, 3620), (2464, 3432), (2468, 3568),
        (2476, 2256), (2484, 3748), (2492, 2180), (2492, 2900), (2492, 3676), (2496, 2484)],
    'three': [
        (3080, 1896), (3104, 2084), (3128, 2560), (3148, 2484), (3156, 2124), (3168, 1992),
        (3172, 1824), (3176, 1508), (3192, 2496), (3204, 1636), (3204, 2124), (3212, 1904),
        (3228, 2056), (3280, 2608), (3284, 1840), (3284, 2148), (3296, 2292), (3304, 1996),
        (3304, 2236), (3304, 2544), (3316, 1888), (3324, 2444), (3340, 1852), (3340, 2596),
        (3388, 2524), (3392, 2068), (3396, 2136), (3396, 2192), (3436, 2676), (3464, 2000),
        (3492, 2660), (3500, 2080), (3500, 2768), (3512, 2552), (3516, 2256), (3524, 1976),
        (3552, 2564), (3568, 1992), (3568, 2072), (3580, 2228), (3592, 2760), (3596, 2812),
        (3608, 2172), (3636, 2204), (3640, 2528), (3652, 2680), (3660, 2796), (3668, 2076),
        (3668, 2592), (3692, 2660), (3700, 2052), (3724, 2116), (3732, 1772), (3732, 2004),
        (3740, 2580), (3740, 2696), (3748, 2192), (3764, 1852), (3788, 2516), (3796, 2436),
        (3808, 2780), (3812, 2640), (3836, 2560), (3840, 2128), (3884, 2124), (3884, 2632),
        (3892, 2740), (3912, 2452), (3944, 2520), (3948, 2680), (3992, 1976), (4012, 2228),
        (4012, 2484), (4028, 2180), (4056, 2588), (4060, 2484), (4180, 2636)],
}
# The roots of two hairs at the flank, found by eye beside hairs.py: x, y, px to each side, the shot
HAIRS = {'one': [], 'two': [(1767, 3143, 6, 87), (1734, 3495, 6, 87)], 'three': []}
REFUSED = {
    'one': {
        (4616, 4544): 'asked as a line; the plane that `lost` names is a blurred disc, and the mend lays it over a sharp glint',
        (4632, 4816): 'asked as a line; the plane that `lost` names is a blurred disc, and the mend lays it over a sharp glint',
        (4520, 4812): 'asked as a line; the plane that `lost` names is a blurred disc, and the mend lays it over a sharp glint',
        (4560, 4644): 'asked as a line; the plane that `lost` names is a blurred disc, and the mend lays it over a sharp glint',
        (4576, 5012): 'asked as a line; the plane that `lost` names is a blurred disc, and the mend lays it over a sharp glint',
        (4304, 4972): 'asked as a line; the plane that `lost` names is a blurred disc, and the mend lays it over a sharp glint',
        (4528, 4508): 'asked as a line; the plane that `lost` names is a blurred disc, and the mend lays it over a sharp glint',
        (4252, 4668): 'asked as a line; the plane that `lost` names is a blurred disc, and the mend lays it over a sharp glint',
        (4104, 4532): 'asked as a line; the plane that `lost` names is a blurred disc, and the mend lays it over a sharp glint',
    },
    'two': {
        (2208, 3728): 'next to no difference is seen: the glint beside it is lost, not this',
        (2208, 3408): 'next to no difference is seen, and the mend is cut in pieces by what stands beside it',
    },
    'three': {
        (3980, 1864): 'two depths: the glint is mended and the skin behind it is laid under a blur',
        (3064, 2224): 'no gain over the grain: 1.5 times it, and 2 is asked',
        (4224, 2400): 'asked as a line; the plane that `lost` names is a blurred disc, and the mend lays it over a sharp glint',
        (3184, 1588): 'next to no difference is seen',
    },
}
# Small discs that were taken out of a mend by hand, x, y, px: each because of a line that failed or of the review, which README.md tells
HOLD = {'one': [(4242, 5374, 5)], 'two': [(1855, 3476, 9), (1952, 3434, 7)], 'three': [(3176, 1489, 7), (3792, 2660, 7), (3184, 1486, 5), (3166, 1486, 5), (3642, 2225, 5), (3518, 2762, 4), (3424, 2183, 4), (3183, 2134, 4), (3100, 1875, 5), (3759, 2569, 4)]}
# Those of them that the author held back in the first round, for line 4 of it; the other nine are of the review and of the search after it
OWN = [(1855, 3476, 9), (1952, 3434, 7), (3176, 1489, 7), (3792, 2660, 7)]
# The tenth, by the last look of the review and the root's own line. disc.py lays it into the finished picture, so that no px outside it moves
LAST = (4261, 4881, 5)
# For the control with mends on purpose: places whose figures were seen before, so that none of them is drawn by lot
SEEN = {'one': [(4616, 4544), (4632, 4816), (4520, 4812), (4560, 4644), (4576, 5012), (4304, 4972), (4528, 4508), (4252, 4668), (4104, 4532)], 'two': [], 'three': [(4224, 2400)]}
# Mended on purpose, four a window by lot of those that `lost` calls soft: what the author's eye saw on the sheets, written before any figure was read.
# True: a blurred light is laid over sharp drawing. False: it is not, and the word says what is there.
SOFT_SEEN = {
    'one': {(4352, 4692): True, (4204, 4748): 'a good mend', (4112, 5028): 'a good mend', (4472, 4436): 'a good mend'},
    'two': {(2264, 3048): True, (1608, 2684): True, (2444, 2636): 'a good mend', (1696, 3808): 'a glow over black ground, no drawing under it'},
    'three': {(3528, 1884): True, (3424, 1536): True, (4024, 2492): 'a good mend', (3912, 2560): 'two discs over plain dark skin, next to no drawing under them'},
}
# The four on the sheet for the owner: window, x, y, the shot, what is seen; and the words under them. The last two by lot:
# numpy.random.default_rng(2).choice(195, 2, replace=False) over the mends in their order, without the two shown above them
SHOWN = [
    ('three', 3184, 1486, 78, '1. A small green speck above the orange edge was dimmed at first. It has its light back.'),
    ('two', 2087, 3180, 122, '2. Only half of the red patch in the middle was mended at first. Now all of it is.'),
    ('two', 2440, 3268, 132, '3. Drawn by lot: the mend lies beside the glint in the middle.'),
    ('three', 3836, 2560, 124, '4. Drawn by lot: the mend lies beside the glint in the middle.'),
], [
    'The single shot is sharp only at the mend. What lies nearer or farther is blurred in it.',
    'A reader who was not told which was which compared 28 pairs of the first candidate: 19 nearer to the shot, 9 alike, 0 farther.',
    'On a whole screen nothing is seen of it. At full size there is a little less yellow haze. From 3 times on rings and smears are gone.',
    'The dull yellow patch at the right of 1 was not mended. The black ground is unchanged. For this photograph only.',
]
# The five borders at which the review saw a mend stop inside what it mends, and the mend that each belongs to
CUT = {'two': {(2289, 2763): (2284, 2736), (2087, 3180): (2112, 3196)}, 'three': {(3413, 2201): (3396, 2192), (3411, 2519): (3388, 2524), (3839, 2653): (3812, 2640)}}
# How far each of the five is carried on: the corners of the added part, px from that border to the right and down, by the author's eye beside the planes
CARRY = {
    (2289, 2763): [(-4, -6), (4, -14), (14, -20), (22, -18), (20, -8), (13, 0), (11, 14), (11, 24), (5, 28), (2, 20), (4, 6)],
    (2087, 3180): [(-19, -14), (-13, -24), (-2, -31), (6, -30), (9, -20), (14, -8), (12, 4), (0, 8), (-6, 4), (-16, 0)],
    (3413, 2201): [(-5, 8), (-4, 20), (6, 24), (18, 26), (32, 27), (42, 24), (47, 13), (45, 4), (32, 3), (26, -6), (16, -14), (10, -20), (6, -12), (8, 0)],
    (3411, 2519): [(0, -7), (10, -8), (18, -6), (19, 2), (15, 10), (8, 14), (2, 10)],
    (3839, 2653): [(-26, 20), (-26, 14), (-14, 6), (-3, -2), (2, -9), (12, -9), (19, -5), (20, 6), (12, 16), (4, 16), (-6, 18), (-16, 22)],
}
# For the file with both changes: small discs at which the change without the grid gives way to the newer final, x, y, px, and why. Found by the search colour by colour,
# which that change had never been asked with; sorted by the author's eye. The first group stands in a sharp shot. No shot is kept of the second: what cannot be shown to be false stays
GIVE_WAY = [(2915, 2203, 5, 'an orange point a fifth dimmer'), (4204, 4238, 7, 'a pale stroke on orange goes'), (3922, 5321, 5, 'a fine lilac line goes'), (3918, 5328, 5, 'the same line, its lower half'),
            (4063, 5279, 6, 'a pale stroke a half dimmer'), (2574, 2991, 6, 'a pale body loses a quarter of its blue'), (2572, 2959, 4, 'the foot of an orange scale loses a quarter of its blue'),
            (2478, 4496, 5, 'a pale point a third dimmer'), (3129, 5588, 4, 'a green point a third dimmer'), (3159, 5134, 5, 'two points a quarter dimmer'), (3165, 5138, 5, 'a pale blot goes'),
            (2760, 5260, 4, 'an orange point four tenths dimmer'), (2503, 4828, 5, 'two points a quarter dimmer'), (1916, 4362, 5, 'a pale streak four tenths dimmer')]
# The four on the sheet for the owner of the file with both changes; the last by lot: numpy.random.default_rng(3).choice(223, 4, replace=False)[0] over the 197 mends and the 26 places of the grid
BOTH_SHOWN = [
    ('two', 2576, 2977, 132, '1. Fine upright lines stood left of the yellow scale in the middle. They are gone.'),
    ('two', 2087, 3180, 122, '2. A mend: a yellow smear lay over the red patch in the middle.'),
    ('one', 4420, 4849, 132, '3. Both changes meet here: the fine line above the glint is seen again.'),
    ('two', 2204, 2804, 120, '4. Drawn by lot: the mend lies beside the glint in the middle.'),
], [
    'The single shot is sharp only at the middle. What lies nearer or farther is blurred in it.',
    'On a whole screen nothing is seen of it. From 3 times on the fine lines, rings and smears are gone.',
    'The black ground is unchanged. For this photograph only.',
]
# The small round after the review of the file with both changes: the newer final's light goes back in these, x, y, px. The first four are the reviewer's, with the reviewer's radius
AGAIN = [(2565, 2978, 6, 'the green arm of a scale'), (3919, 5506, 4, 'a fringe under a glint'), (4068, 5270, 3, 'a small faint point'), (2606, 2824, 6, 'a pale half ring, false'),
         (2496, 4511, 8, 'the pale skirt of a green glint'), (2368, 4507, 6, 'the edge of a pale body'), (3348, 5711, 8, 'a pale blot'), (3110, 5583, 7, 'a green mark that the file adds')]
AGAIN_SHOWN = [('two', 2576, 2977, 132, '1. The fine upright lines in the middle are gone. The green arm left of them is whole.')] + BOTH_SHOWN[0][1:], [
    'The single shot is sharp only at the middle. What lies nearer or farther is blurred in it.',
    'A reviewer compared 29 pairs without being told which was which: 26 nearer to the shot, 3 alike, 0 farther.',
    'That was the file before its last eight small corrections. The green arm in row 1 is one of them.',
    'On a whole screen nothing is seen of it. From 3 times on the lines, rings and smears at such places are gone.',
    'The black ground is unchanged. For this photograph only.',
]
# The last disc, the reviewer's with the reviewer's radius, on top of the eight
TOOTH = [(3926, 5507, 3, 'the second tooth of the fringe under a glint')]
TOOTH_SHOWN = AGAIN_SHOWN[:-1] + [[s.replace('last eight small', 'last nine small') for s in AGAIN_SHOWN[-1]]]
