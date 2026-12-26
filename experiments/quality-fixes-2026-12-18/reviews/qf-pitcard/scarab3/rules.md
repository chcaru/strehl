# The scarab at limit 3, whole: rules, written before any picture of this round was looked at

(The author's sheet was seen, as the task names it. Its fourteen places are kept out of every draw below, 60 px round.)
Pictures: C chosen recipe (`scarab-unset`), K2 cure (`scarab-cure`), K3 cure with the limit at 3 (`scarab-cure3`).
Shots: three kept windows, 182 shots each (`scarab`, `ground`, `faults`). A place in none of them has no shot and says so.

1. COUNTS
 a. Glints by the old rule of `glints.py`: patch over a quarter of white in green, 9 to 2,000 px, light = its own px;
    WEAK under half. K2 and K3 over C, K3 over K2, and each the other way round.
 b. TORN, new, as the old rule for it failed its must-fail. In the same patches, grown by 2 px: a px is a HOLE if it is
    under 0.35 of the median of its 5 x 5 px. TORN: 3 holes or more. Must fail: every tenth patch gets 3 px set to 0.
    In the windows the same count on the shot sharpest at the patch: what a real glint of this beetle has.
 c. `extent.py` and `cost.py` as they were, on all THREE windows, with the light of the whole masters in camera colours.
2. THE FIVE: 3162,3633 3560,5666 3786,2437 2658,3344 3512,3254. Real glint: some kept shot within 12 of the locally sharpest
    one has a peak there of over half of C's, joined to nothing brighter. False edge: none has it.
3. WHAT 3 ADDS. A changed px: K3 less K2 over 1 DN and over 2 % of K2, in green; joined within 6 px, 8 px or more = a place.
    Every place inside a window is judged by number as in `limit.py`: rms of the steadied green from the shot sharpest at the
    place, and from the shot chosen by the ring 24 to 38 px off; FARTHER by a tenth in BOTH = suspect; also K3's mean over 1.5
    times both shots. Must fail: K3 with the changed px doubled.
    Looked at: all suspects; the 12 with the largest gain of light over K2; 6 with the largest gain over their sharp shot;
    18 by lot from the rest (seed 1226); of places outside every window the 8 largest and 6 by lot, by eye alone.
    A second list: K3 less C, 12 places in the windows with the largest gain over the sharp shot.
4. GROUND AND LEGS. Ground: green of C blurred by 12 px under 2 DN; dark: under 16 DN. Count px that K3 moves over 1 and 2 DN
    against K2 and against C, brighter and darker. Legs: outside the body's box, y under 1500 or over 6700, every place of 8 px.
    Seen: the same px through the owner's Develop, 2 stops up, over 2 of 255.
5. BLIND. Owner's own Develop settings, at his exposure and 2 stops up, native 90 px at 3x, sharpest shot beside.
    First set, 28 places, K2 against K3: 8 with the largest change, 20 by lot from the places of 3 inside the windows, 60 px
    inside the edge, 90 px apart. Second set, 28 places, C against K3: 8 with the largest change, 12 by lot from places that
    differ as shown by 20 of 255 over 25 px, 8 by lot from anywhere lit. Six checks: 4 repeated with sides swapped, 2 of one
    picture twice. Sides by lot, both sets mixed, no word on a cell of its set. Answers hashed before the key is opened.
    NEARER / FARTHER / ALIKE is asked of the shot: which side is more like it in form, light and colour.
VERDICT "may go": no place found where K3 shows a false light or a torn glint that C has not, that is seen at the owner's
    settings at full size or at his Web size (2,546 px); blind second set: farther at 2 places or fewer, and nearer more often.

Changed after the first run of `gains.py`, before any picture: rule 4's ground of under 2 DN holds no px at all (this capture's black
stands at about 7 DN), so ground is "under 10 DN". The first output is kept as `gains-first.txt`.
