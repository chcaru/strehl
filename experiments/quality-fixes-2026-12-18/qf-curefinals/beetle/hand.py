"""Every number set by hand after looking, in one place. Places are upright pixels of the full picture unless a line says quarter-size.
A new master of the same capture keeps the places; the levels (T, tone) and the two fault treatments must be looked at again."""

# ---- the outline (mask2.py): quarter-size pixels, x, y
# HAND: the rim of the shield, where the shell is darker than the haze and too clean to find
ADD = [[(445, 632), (400, 680), (370, 716), (345, 755), (335, 800), (450, 800), (470, 640)],
       [(1165, 585), (1200, 612), (1240, 665), (1262, 712), (1290, 752), (1200, 760), (1140, 600)],
       [(1512, 2010), (1552, 2010), (1548, 2170), (1510, 2170)]]
# HAND: rows where a leg or a crumb hides the rim: left, right; the curve is drawn across
GAP_L = [(660, 1010), (1280, 1535), (1590, 1640), (1995, 2376)]
GAP_R = [(690, 910), (1130, 1170), (1240, 1420), (1950, 2200), (2260, 2330)]
# HAND: points of the rim inside those gaps: row, column
AT_L = [(670, 395), (725, 372), (795, 332), (830, 300), (960, 260), (2156, 124), (2276, 138), (2375, 152)]
AT_R = [(735, 1308), (840, 1358), (900, 1388)]
# HAND: haze under the left middle leg; and the end of a mouthpart, out of focus, that looks past the head (TAKEN AWAY: it is the animal's)
CUT = [[(14, 1454), (45, 1426), (80, 1425), (95, 1438), (121, 1441), (124, 1530), (60, 1530), (14, 1470)],
       [(735, 325), (800, 325), (800, 368), (772, 366), (735, 372)]]
JOIN = (225, 850, 300, 1000)                  # HAND: x, y, x, y: the notch between the left front leg and the shield

# ---- dust taken off the showpiece and the full light (clean.py)
# strokes: (points, width); fibres and flakes
S = [([(2095, 1930), (2140, 1965), (2165, 1985)], 16), ([(3300, 3098), (3398, 3068)], 24), ([(4465, 3208), (4490, 3235), (4508, 3272)], 18),
     ([(785, 4825), (810, 4780), (830, 4772), (860, 4795), (905, 4795), (970, 4825), (1000, 4832)], 20), ([(1110, 5045), (1135, 5035), (1160, 5045)], 18),
     ([(1070, 4940), (1062, 5005)], 22), ([(2595, 6830), (2655, 6808)], 20), ([(4480, 6910), (4525, 6860)], 30), ([(5045, 7560), (5115, 7740), (5126, 7764)], 22),
     ([(5080, 7937), (5130, 7937), (5155, 7942), (5185, 7975)], 32), ([(2185, 8630), (2230, 8637)], 22), ([(1935, 8555), (1970, 8590)], 20)]
S += [([(3985, 7318), (4052, 7320)], 28), ([(4060, 7328), (4110, 7298)], 28)]
# crumbs: x, y, radius x, y
C = [(2184, 2015, 32, 34), (2575, 4050, 24, 22), (2620, 4072, 22, 16), (1205, 4190, 32, 32), (1185, 4970, 20, 20), (5895, 4580, 52, 44),
     (630, 7875, 32, 32), (6125, 9255, 34, 38), (6040, 5330, 52, 26),
     (4067, 7350, 16, 24), (2720, 4842, 18, 18), (2640, 4620, 24, 32), (5738, 4680, 26, 46), (5480, 7285, 20, 20), (4930, 5430, 16, 22)]
# off the animal's rim: becomes ground
G = [([(2322, 1612), (2338, 1628), (2356, 1652), (2374, 1682)], 20), ([(2316, 1640), (2340, 1668)], 40), ([(1908, 2268), (1914, 2297), (1927, 2275)], 28), ([(1912, 2300), (1875, 2350), (1850, 2382)], 22), ([(462, 6454), (492, 6461)], 18)]
# a pale curl out of focus beside the left hind leg, off the animal: polygon, becomes ground
GP = [[(370, 8090), (462, 8090), (462, 8140), (440, 8165), (405, 8200), (365, 8255), (300, 8300), (240, 8360), (240, 8090)]]
# fields of loose red and tan grains: polygons in which grains are found by colour
F = [[(5790, 4850), (6030, 4850), (6030, 5000), (6005, 5160), (5790, 5160)], [(5330, 4900), (5800, 4900), (5820, 5950), (5330, 5950)], [(4230, 7900), (4640, 7900), (4640, 8650), (4300, 8650)], [(600, 4850), (1100, 4850), (1100, 5500), (560, 5500)]]

# ---- where the shield holds the merge's flat green patches: quarter-size pixels
SHIELD = [(560, 440), (900, 440), (915, 560), (935, 700), (930, 830), (900, 960), (820, 1010), (640, 960), (480, 950), (330, 960), (330, 800), (460, 580)]

# ---- above this row (full size) only the antennae stand before the ground: there the whole haze goes, on the body only the share `haze`
HEAD = 1430

# ---- the looks. dodge: quarter-size x, y, radius x, y, stops. sink: from this row to that the body sinks by so many stops. leg: stops.
# T: level of a part -> level shown (stops). tone: stops -> L*. The rest: grade.py says what each does.
TONE_ONLY = dict(
    T=[(0, 1.2), (3, 3.9), (5, 5.7), (7, 7.1), (9, 8.2), (11, 9.3), (14, 10.9), (18, 12.4)],
    tone=[(1.5, 0), (2.6, 1.), (3.8, 6), (5.2, 19), (6.7, 39), (8.2, 58), (9.8, 75), (11.4, 86), (13, 92.5), (15, 97), (19, 99.5)],
    num=dict(haze=.3, eps=3., part=48, edge=1.2, grain=3, mirror=(8.5, 11.), spark=.75, deep=.6, form=1.1, relief=1.1, csoft=2.5, cnoise=60., sat=1.3, satlow=.5, white=(86, 98, .7), void=.5))
SHOWPIECE = dict(
    dodge=[(790, 700, 380, 300, .5),                                       # the shield, all of it
           (1240, 1700, 260, 520, .6), (1010, 1650, 120, 330, .5),         # the right wing case, dimmer than the left; its brown middle
           (190, 1650, 60, 420, .6), (1490, 1650, 60, 420, .6)],           # violet flank, copper flank
    sink=(1700, 2400, 2.6), quiet=.75, leg=-.6, cure=.5,                    # quiet: how much of the small bright grains goes with the sink
    T=[(0, .6), (3, 3.2), (5, 5.1), (7, 6.7), (9, 8.1), (11, 9.4), (14, 11.1), (18, 12.7)],
    tone=[(1.5, 0), (2.6, 1.), (3.8, 5), (5.2, 17), (6.7, 38), (8.2, 58), (9.8, 75), (11.4, 86), (13, 92.5), (15, 97), (19, 99.5)],
    num=dict(haze=.3, eps=3., part=48, edge=1.2, grain=3, mirror=(8.5, 11.), spark=.5, deep=.45, form=1.25, relief=1.3, csoft=2.5, cnoise=50., sat=1.6, satlow=.5, white=(84, 98, .75), void=.5))
FULL_LIGHT = dict(
    dodge=[(1240, 1700, 260, 520, .5), (1010, 1650, 120, 330, .5), (640, 560, 330, 200, .5),
           (190, 2330, 330, 330, -1.1), (1420, 2330, 330, 330, -1.1)],     # the lower corners, where the skin was a veil
    sink=(2150, 2376, 1.2), quiet=.3, leg=-.5, cure=0.,
    T=[(0, 2.4), (3, 4.9), (5, 6.5), (7, 7.6), (9, 8.5), (11, 9.4), (14, 10.8), (18, 12.2)],
    tone=[(1.5, 0), (2.6, 2.), (3.8, 7), (5.2, 20), (6.7, 39), (8.2, 57), (9.8, 74), (11.4, 85.5), (13, 92), (15, 97), (19, 99.5)],
    num=dict(haze=.3, eps=3., part=48, edge=1.2, grain=3, mirror=(8.5, 11.), spark=.5, deep=.5, form=1.1, relief=1.1, csoft=3., cnoise=70., sat=1.6, satlow=.55, white=(86, 98, .7), void=.5))

# B with the bar's depth of colour (deep.py). calm: how much of the larger bright shapes goes with the sink. rim: stops, and how far in, quarter-size.
SHOWPIECE_DEEP = dict(
    dodge=SHOWPIECE['dodge'] + [(800, 2080, 760, 260, .8), (134, 2084, 8, 14, -1.6)],   # the lower end's skin goes last; the leg's glow on the wing goes down
    sink=(1850, 2440, 1.5), quiet=.9, calm=.75, rim=(.8, 14), leg=-.75, cure=0.,
    T=[(0, -.6), (3, 1.8), (5, 3.7), (7, 5.45), (9, 7.0), (11, 8.55), (14, 10.55), (18, 12.5)], tone=SHOWPIECE['tone'],
    num=dict(SHOWPIECE['num'], cnoise=20., satlow=.75, sat=1.75))
# its own mending, on top of the dust above (mend.py): patches are looked for on all of the shield; shell is borrowed from so near, quarter-size
SHIELD_ALL = [(560, 440), (1040, 440), (1180, 600), (1290, 800), (1310, 930), (960, 960), (820, 1010), (640, 960), (480, 950), (330, 960), (330, 800), (460, 580)]
SHELL_NEAR = (8, 16, 32)
DEEP_S = [([(5757, 4630), (5750, 4665), (5752, 4706)], 20)]
DEEP_C = [(5730, 4672, 20, 40)]
import os
if os.environ.get('CURE') == 'new': DEEP_C = DEEP_C + [(2590, 4091, 8, 9)]      # a ragged green patch that only the new merge has, between two crumbs
DEEP_G = []
# orange glow of the merge beside the left front leg, off the animal: becomes ground
DEEP_GP = [[(392, 3222), (545, 3225), (545, 3335), (486, 3335), (470, 3312), (430, 3268)], [(205, 3425), (228, 3428), (290, 3484), (305, 3515), (235, 3515)],
    [(2188, 1176), (2250, 1138), (2312, 1138), (2312, 1200), (2280, 1242), (2238, 1240), (2214, 1212), (2196, 1188)]]                 # a blurred scrap beside the left antenna

# ---- qf-refinish: the strokes G above, by their place in the list. What is dust goes as a whole; the last one (462, 6454) is a pale flake or hair: it stays, whole
# with it, for a thing that lies against light skin: its own box, x, y, x, y; True where it lies against light skin
GONE = (((0, 1), (2316, 1609, 2404, 1674), True), ((2, 3), (1850, 2240, 1975, 2380), False))
