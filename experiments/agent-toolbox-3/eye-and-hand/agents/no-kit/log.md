# Friction log (written while working)

1. MISSING. Wanted: simply to see the photograph. A float array has no picture; I wrote a prep and a crop viewer (tone shoulder, sRGB, coordinates in master px) before I could look once. Cost: two scripts, about 5 minutes.
2. UNCLEAR. README says "values under 0 occur" but not why. Looking at the crops: the interference golds and blues are far outside sRGB (red down to -4). They are colour, not faults, and a plain clip turns gold to flat lemon and blue to flat ink. Cost: first views were misleading in colour; I had to work this out.
3. WRONG. depth.tif page 0 is not a height map outside the animal and has black/white halos along every leg edge; page 1 saturates at 50 over most of the body, so it says "animal here" but not how trustworthy. Usable for the dome of the body only. Cost: gave up on relighting the legs from it.
4. MISSING. No statement of which way is up, what the animal is, or its size. I guess Chrysophora-like male (bowed hind legs with the great spur). Cost: small, but I cannot check a colour against a known animal.
5. WRONG. Wanted to wipe dust off the shell. OpenCV's inpaint accepts float pictures and returns a black-and-white checkerboard in every healed spot, silently. At preview size it looked like odd dirt; I only found it at 500 %. Wrote my own healer (fill from around plus borrowed grain). Cost: about 10 minutes and one wrong round.
6. IN THE WAY. The ground is not black: a blue veil about 1/1000 of white, brighter and greener glow zones beside the legs, orange smudges near the hind foot. Brightness could not separate dark legs from it. The way through was colour: the ground has nearly no red, the shell always has some. First mask lost both forelegs, half the head and the dark side of every claw. Cost: two rounds, 15 minutes.
7. MISSING. The two hind claws almost touch and that is the point of the picture, but the tips are out of focus and as dark as the ground. No mask finds them; traced them by hand from a 700 % enlargement by reading pixel coordinates off a picture. Cost: 10 minutes; a pen would do it in 20 seconds.
8. WRONG. Wanted deep clean blue on the claws and gold on the ridges. Isolated black pixels sat in the purest colour: the light there is so far out of gamut that Oklab gets negative cone responses and falls to black. Had to mix in a trace of grey by hand-written rule. Cost: one round, 10 minutes, and I noticed only because I looked at 140 %.
9. IN THE WAY. The gold spans eight stops inside features 5 px wide. Every ordinary tone curve (shoulder, base/detail split) turned it into flat mustard paint; I threw away two full grades. Setting the lightness by anchors (this much light shall look this light) worked at once. Cost: 25 minutes.
10. WRONG. Wanted side light on the rounded back. Normals from the depth map made clouds and stripes; had to fit a smooth 4th-order surface through it robustly and light that. Cost: 10 minutes.
11. SLOW. 42 s for one try of a grade at 2250 x 3000, mostly gamut mapping of black ground; 13 s after restricting it to the animal. Every "a little more" costs a run, two crops and three file reads. Cost: the biggest drain of all, it makes you try fewer things.

12. IN THE WAY (my own slip). To change one number in a script from the shell I typed `sc`, thinking of PowerShell's Set-Content; in this version it is the Windows service tool sc.exe. It got a nonsense command, printed its help and did nothing, but it is not a program I meant to touch. Since then I edit only through files. Cost: one round, and a fright.
13. IN THE WAY. JSON on a PowerShell command line loses its quotes. Changed my grade program to take name=number. Cost: one round.
14. IN THE WAY. The dust finder cannot tell dust from the animal's own pale parts. At close range it had wiped half of the green skin behind the shield flat and smeared the fringe; at whole-picture size I had not seen it. Fixed with a hand-drawn "keep" shape. Cost: 10 minutes, and a lesson: a cleaning step must show what it took away.
15. MISSING. Every hand-drawn shape (outline of the back, eyes, fringe, claw tips, belly edge, smears) is a list of coordinates that I read off a preview by eye and converted by hand between four scales. Cost: about 20 minutes in total, and every shape is cruder than it should be.
16. SLOW. For a second crop at higher size all blur widths and shapes had to follow the zoom; I rewrote the whole chain once (beetle.py, a Board with zoom and origin). Cost: 15 minutes.
17. MISSING. No way to see two gradings side by side or flick between them; built contact sheets by one-line scripts each time. I also cannot see on a real screen how bright the gold is, only the numbers and a reduced view. Cost: small each time, always there.

18. WRONG. After fixing the colour (entry 8), single black pixels were still sitting in the brightest gold. These are in the master itself: 774 of them at one-third size. Wrote a small detector that replaces them from their neighbours. Cost: one round.
19. UNCLEAR. Nothing says what white the picture was balanced to, or how the living colour looks. The gold glints come out lemon. I turned them 13 degrees towards gold and the dim gold further towards amber: that is taste, and I cannot check it against anything.
20. IN THE WAY. The grey crust in the pits of the wing cases is as bright as the animal and made the whole back look olive and dirty. It cannot be wiped (it fills hundreds of pits); I could only darken whatever has little colour. Cost: two rounds, and some grey is still there.

A note on the costs above: the minutes are my impression, not measured. The seconds for renders are measured.

## Helpers I wrote
- `canvas.py`: cuts, turns and scales any part of the master (and the depth map) onto an upright board.
- `tools.py`: Oklab, soft gamut mapping, guided filter, a blur that does not bleed in from the black ground.
- `beetle.py`: the Board, with outline, dust finder, healer, lit dome, anchor tone, colour; takes any crop and zoom.
- `look.py`, `peek.py`: crop viewers for the master and for results.
- (removed after merging into the above) a prep script for small copies, a cleaning script, a grading script with name=number settings, contact sheets.

Helped most: the anchor tone (say how light a given amount of light shall look). Next: the red-is-the-edge outline, and `peek.py`, which I used after almost every step.

## The idea
This beetle carries one spectrum in order: ember-red shell, gold net, green spurs, blue feet. The hind legs bow round until the two claws all but touch, so the colour runs out of the body and closes in a ring. The picture stands him upright like a figure with raised arms, lights the back as one round piece of metal, and lets the legs be as bright as the back, so that the eye goes round the ring.

## Tried and thrown away
- The plain exposure: lemon and olive, flat, dusty, the legs lost.
- Two grades with ordinary shoulders: the gold became mustard paint.
- Light from the raw depth map: clouds and stripes on the back. Replaced by a fitted smooth surface.
- An even, brighter grade of the whole back: more gold, no roundness. The final one lets both flanks fall dark.
- Full cleaning in the close-up: it smeared the shoulder and wiped the green skin. The close-up now keeps most of its small specks.

## The weakest place
In `final.png` the head: dark, dull and a little too clean, with crusted beige eyes, so the face does not hold the look that the body draws. After that, the grey crust still left in the pits on the left flank and the cream crumbs at the leg joints. In `final-2.png` the outer shoulders of the shield and the forelegs: soft and slightly smeared at 100 %. It is good at screen size, not at full size.

## Five things I would most want an instrument to do
1. Show me the picture at once, as it will look, with changes appearing in under a second, and let me flick between two versions of the same place.
2. Let me point and draw on the picture: shapes, brush strokes, "this is hair, keep it", "this is dirt", stored so that they follow any crop or size.
3. Know the parts of the animal (back, shield, head, each leg, hairs, ground) as ready, clean masks, with an outline that finds dark legs on a dark ground.
4. A tone and colour hand made for glittering, out-of-gamut metal: set how light a spot shall be by touching it, with purest colours never breaking to black, mustard or cream.
5. Tell dirt from animal, show me what it wants to take away before it does so, and light the form from a depth map that is good enough for that.
