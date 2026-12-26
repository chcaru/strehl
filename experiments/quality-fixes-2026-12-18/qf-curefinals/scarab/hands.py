"""hands.py: every number and outline that a hand set for this animal, in one place.

Places are (row, column) in full-size px of the upright master. They were read off one view of the whole (look/body.jpg) and
hang on the animal's shape alone; another master of the same stack, with the same placement, needs no new ones. The DUST_
numbers hang on the master's light and must be looked at again.
"""
V = lambda x, y: (500 + y * 4.024, 300 + x * 4.024)          # that view's px -> upright px
O = lambda pts: [V(x, y) for x, y in pts]

WINGS = O([(380, 520), (470, 478), (655, 478), (665, 520), (725, 555), (780, 520), (795, 478), (960, 470), (1060, 515), (1100, 640), (1118, 850),
           (1110, 1030), (1060, 1200), (960, 1340), (860, 1410), (740, 1410), (620, 1400), (500, 1345), (410, 1210), (360, 1040), (352, 850), (365, 660)])
# where the crumb finder may not go: the wing cases' pits, the eyes with their brushes, the fringe and green skin behind the shield
NO_DUST = dict(wings=WINGS,
               left_eye=O([(545, 215), (598, 208), (604, 250), (582, 300), (548, 322)]),
               right_eye=O([(840, 215), (875, 225), (895, 315), (868, 290), (846, 250)]),
               fringe=O([(440, 452), (540, 436), (740, 430), (900, 436), (1040, 462), (1034, 500), (960, 482), (840, 474), (640, 482), (520, 482), (420, 496)]))
DUST_OVER, DUST_PALE, DUST_WIDE, DUST_LONG = 1.2, .40, 12, 130   # stops over its surroundings; weakest colour over strongest; px; px

DUST_PLAIN = .75, .16                                        # a crumb is covered only where the skin round it varies less: stops; share of colour

# light laid by hand, for the showpiece only
LAMP = (-.30, -.38, 1.)                                      # from the upper left, over the fitted back (right, down, up)
DOME_FLOOR, DOME_TOP, DOME_POWER = .06, 2.1, 6
REST = .25                                                   # stops for all that is not the wing cases
SPOTS = dict(head=(V(735, 215), (300, 700), .45), shield=(V(735, 360), (420, 900), .2), tail=(V(745, 1490), (260, 620), -.7),
             )                                                # (row, column), radii (rows, columns), stops


# the portrait: its frame (rows, columns of the upright master) and one fall of light towards its lower edge, so that the gold does not outshine the head
PORTRAIT = (330, 3180, 1373, 5173)
FALL = (2450, 3250, -1.7)                                    # from row, to row, stops

MARGIN = 400                                                 # px of ground round the whole animal, on all four sides
# crumbs named by hand, over and above the found ones: (row, column), radii. None: the one tried left a grey patch on the head's edge
DUST_ALSO = []
# found by the crumb finder, but on a look at each one the animal's own: lights in its punctures, one spine, one scar. (row, column)
DUST_LEAVE = [(1298, 3233), (1367, 2722), (1389, 2934), (1458, 2837), (1719, 2978), (1822, 1872), (2061, 2280), (2114, 4207), (2117, 2251), (2166, 2177),
              (2193, 4223), (2219, 4318), (2332, 4428), (2929, 1403), (6744, 5073), (4568, 1667)]
# for A3 only: stops for all that is not the wing cases, and a soft spot more on the head (place, radii, stops)
DODGE = .5, (V(735, 215), (330, 800), .5)
