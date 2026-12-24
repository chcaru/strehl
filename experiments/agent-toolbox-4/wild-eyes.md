# Views from inside the lens, and a pour of focus

**Summary.** One focus stack holds what the left side of the lens saw and what the right side saw. Both views
were rebuilt from the 182 placed planes of one window of the green scarab, with no second capture. The relief is
real: 54 px of 1,800 between the eyes. **The glints truly differ:** 719 were measured, and the light of the right
eye over the left spreads by 0.65 stops. The same beetle made matte by calculation gives 0.09. An earlier note called
such glints a failure for want of a small lamp; that is corrected here. Out of it came a pair for crossed eyes, a
red-cyan picture and a swing film. **The pour of focus** is a film in which sharpness runs down the wing case and
reaches the leg by its joint. Every blur in it is the lens's own. Weak: detail in the finished pair is moved by a
depth map, the black jewel beetle's broad mirrors tear, and no person has yet looked with two eyes. The design needs
one field name, `eye`, and one sentence for the pour.

Pictures: [pair for crossed eyes](wild-eyes/pair-crossed-2400.jpg), [red-cyan](wild-eyes/red-cyan-2400.jpg),
[straight from the planes](wild-eyes/straight-from-planes-2400.jpg), [eight glints, each
eye](wild-eyes/each-eye.jpg), [three places at full size](wild-eyes/full-size.jpg), frames of the
[swing](wild-eyes/swing-frames.jpg) and the [pour](wild-eyes/pour-frames.jpg). Films in
`G:\strehl-work\tb4-wild-eyes\out\`: `scar-swing.mp4` (2.1 MB), `scar-pour.mp4` (3.2 MB). Every figure below is in
[checks.txt](wild-eyes/checks.txt), printed by the programs in `wild-eyes/code/`.

## 1. Two eyes in one lens

**The physics.** A point out of focus is a disc, and the disc is a picture of the lens: light that crossed the
left of the lens lands on one side of it. The disc grows by 0.42 px a plane here (half size; 0.93 on the black
jewel beetle; MEASURED, `r.py`). Move plane `k` by `0.42 x u x k` and all light that crossed the lens at `u` falls
in one place, at every depth at once. The sum of the moved planes is the view through `u` under one known blur, and
one filter takes that off. No depth map, no merge. The method is Levin and Durand's (2010, abstract read).

**What it can know, and what it cannot.** Each fineness and direction of detail sees the light on a line across
the lens, at right angles to that direction (DERIVED). So upright edges carry left and right truly. Level edges
carry none: they get the mean of both. A lone glint read whole should show half of its true difference. Read only
in directions within 40 degrees of sideways it shows most of it.

**The two products.**
- *Straight from the planes:* true parallax, hairs and hidden edges included. A glint with one-sided light grows
  rays, like a star. That is the missing knowledge made visible, and it is no fault of the lens.
- *The finished pair:* the engine's own master, moved by the plane of focus of each place, each shining place
  scaled by its own light as measured in the first product. Eyes stand at 0.6 of the lens's radius, left and right.
  A glint sits at the depth where it focuses, which is the lamp's image and not the skin, as it would for two eyes.

| Test with a known answer | Result (MEASURED) |
| --- | --- |
| Made scene, known aperture, bent shell and a nearer bar, noise added: parallax -15 to +11 px | rms error 0.15 px on 109 of 128 patches; the other 19 found no match, most likely where one sheet hides the other |
| Its left view against the true left view, and against the centre view | r = 0.86, and 0.34 |
| Its glints read whole: the law says half | slope 0.44, r = 0.98 |
| Read near sideways | slope 0.83, r = 0.97; another glint 0.01 |
| Its even glints, which must not differ | 0.01 stops |
| **The scarab made matte:** its own merge and depth, photographed by calculation through the lens, with noise | 0.09 stops between the eyes, where 0 is true |
| The same with known one-sided light planted on 176 glints | slope 0.83, r = 0.98; another glint -0.02 |

| Real planes | Result (MEASURED) |
| --- | --- |
| The same 176 glints of the real scarab | 0.61 stops, seven times the matte one |
| Read up and down, where left and right cannot be seen | 0.20 stops |
| Odd planes against even planes, 719 glints | r = 0.996; another glint -0.01 |
| The black jewel beetle, 929 glints | 0.83 stops; odd against even r = 0.997 |
| The finished pair, after making good the 0.79 that its own steps keep (from the planted scarab) | 0.85 stops, where 0.65 / 0.83 = 0.78 was to be expected; one glint in four differs by more than one stop |
| Colour: red light less green light, right over left | 0.25 stops, no null run |

**So the glints truly differ.** The earlier lens (`invent-physics.md`, section 3) saw evenly filled discs and
expected little twinkle. Its own figure, a walk of 0.09 of the lens's radius, already means about 1.5 times the light
in one eye (DERIVED, for light that falls off evenly across the lens). The discs *look* even; the eyes would not.

**How small is it?** The two eyes stand inside one lens, 1.2 of its radii apart. The angle is unknown, since the
height of a plane is not known for this stack; a few degrees, against about ten for a person holding the beetle
(ARGUED). It is enough on the screen: 3 % of the picture's width. More would need a second pose.

**Where it is weak, at full size.**
- *Finished pair:* skin between glints shows faint patches with hard rims. They are in the master, and the move
  slides them. What one eye should see behind an edge is stretched from beside it. Only what shines is scaled, and
  within a cluster of facets the light is shared out over about 3 px, so facets do not light one by one.
- *Straight from the planes:* rays, soft ghosts beside the leg (the stack ends too soon for broad blur), and a fine
  line pattern in the dark.
- *A trend across the frame:* glints at the left favour the right eye by 0.43 stops, those at the right the left
  eye by 0.23. The shell's curve would do that, and so would a lens that is cut off away from its axis. Not
  separated. The spread is far larger than the trend.
- *The black jewel beetle fails as a finished pair.* Its shell is a broad mirror whose image lies far from the
  skin, two depths at one place, and the depth map tears it round the pits. Straight from the planes it holds.
- *A trap:* reading a glint's disc in planes before focus alone, then behind focus alone, gave r = -0.52. In a crowded
  shell that is the neighbours' light. Take both sides, or the depth-free way.

## 2. A pour of focus

A film of 11 seconds. A front runs out from a point on the wing case. Before it the animal lies 60 planes out of
focus; behind it, sharp. Then the front runs again and lets go. The way is measured along the surface, so a step in
depth is a long way round, and the leg is reached by its joint. **Each pixel of each frame is one captured plane, or a
mix of two neighbours. No merge, no made blur** (VERIFIED in `pour.py`: planes are read, mixed and toned, nothing
else). The round discs on the scarab are its glints, as the lens drew them.

*A check against the merge* (MEASURED, `pourcheck.py`): at rest the film holds 1.18 times the merge's fine detail, some
of that its grain; ten planes off 0.67, sixty planes off 0.10. *Honest limits:* the surface of focus is one that no lens could make. Where the wanted plane
changes fast across a disc, the disc breaks; so far from focus the surface is smoothed over 18 px. For 16 % of the
places, mostly dark skin between glints, the plane was taken from round them. A place in focus has one plane's grain.

## 3. Ten that go further, ranked

*Prior art* is what one search's extracts said, not whole papers.

| | Invention | What it needs | Prior art | Smallest trial, or how it fails |
| --- | --- | --- | --- | --- |
| 1 | **The animal in the hand:** the picture follows the tilt of the telephone, and glints go out and light up as in the fingers | 25 views on a grid inside the lens, a small web page | UNVERIFIED for one stack; one search found none | A page with the 13 views made here. Up and down is not made yet |
| 2 | **A print whose metal shines:** views under a sheet of lenses, each eye its own glints | The 13 views; a lenticular sheet (price not looked up) | Lenticular prints are old (s1); from one stack: not found | One 10 cm print. The sheet has fewer lines than the picture |
| 3 | **Two poses, joined:** a second stack with the pin turned by five degrees; views inside each lens bridge the gap | A hand that turns the pin, or a turntable | UNVERIFIED | Does a glint handed from one stack to the next keep its light? |
| 4 | **Look past a hair:** the light that went round it, taken from the side of the lens that saw behind | Views at the rim of the lens | See-through with large apertures is known (s2) | Only hairs thinner than the disc is wide |
| 5 | **Any iris, afterwards:** blur in the shape of a star, a ring, a beetle, from real planes | The same sum over many `u` | Known: Kodama, Mo and Kubota, 2006 (s3) | Glints get the mean where the law is blind |
| 6 | **An atlas of glints:** each lone glint's disc cut out and set in a ruled sheet: 700 portraits of one lamp by 700 mirrors | Kept planes | UNVERIFIED | Crowded glints overlap |
| 7 | **Two eyes above paper white:** the pair as a spatial photo whose glints pass white, a gain map for each eye | A headset; a writer for the file | Each half exists (s4); both in one file: not found | No agent can see it |
| 8 | **Lustre as a dial:** the measured difference between the eyes, times 0 to 3, marked as made | Nothing; the exponent is in `pair.py` | Glint disparity by hand for rendered pictures: Templin and others (s5) | Past 2 it may look like flicker |
| 9 | **Touch the water:** on a web page focus runs out from the finger over the real planes | 60 planes at 1,000 px | Free surfaces of focus from a stack: Jacobs, Baek and Levoy, 2012 (s6); the run along a body: not found | 20 MB or more a window |
| 10 | **Colour from two sides:** a map of how hue changes across the lens | The colour figure above, with its null | Colour by angle on jewel beetles is known (s7) | May be the lens's own colour error |

**Search words.** s1 lenticular print, focus stack, insect; s2 occluder, focal stack, synthetic aperture; s3 arbitrary aperture,
bokeh, focal stack, without depth; s4 stereo HDR, gain map, spatial photo; s5 binocular lustre, highlight disparity;
s6 spatially varying focus, focal stack, video; s7 telephone tilt, iridescent beetle. A stereo pair from one stack is
**not new**: Zerene Stacker shifts frames and merges them. Its page, as extracted, says nothing of glints. That lustre
comes from light that differs between the eyes goes back to Dove (1851, as cited in s5); a later paper there holds
that a difference of brightness is not the whole cause.

## 4. What the design needs

**Today's calls nearly do it.** `w.planes` gives the planes; the rest is a shelf tool of 40 lines. Missing: one name.

1. **Section 6, the table,** a row after `outline`, `depth`: "| `eye` | the view through one point of the lens:
   `field(S, 'eye', at=(-0.6, 0))`, in lens radii | a pair, a swing, a print under lenses | S1 | not handed in |".
2. **Section 5, after "`along=` cuts the planes open",** one line: "**Between two planes lies a surface:**
   `look(w.planes, through=depth + 12)` shows, at each place, the plane that a map names. A list of maps is a film: focus
   pours along the animal, and no blur in it is made."
3. **`inventions.md`, "Tried, and it failed: glints that twinkle":** strike it. Put: "Glints that twinkle are real: 0.65
   stops between two eyes inside the lens, 0.09 on a matte control (`wild-eyes.md`). A small bare lamp would
   give more."
4. **Section 11, `light`:** a rebuilt view is *moved*; say in its caption that it was reckoned from one stack.

**The change to fight for: `eye`.** One word, and a stack stops being a flat picture with a depth map.

## 5. Doubts

- **Nobody has seen it with two eyes.** That lustre makes the shell look like metal is ARGUED until the owner looks. The
  same pair with equal glints is on G: (`scar-pair-crossed-same-glints-2400.jpg`), for a blind choice between them.
- The best proof was not made: cover half the lens with a card, take one plane, then the other half. Two shots with the
  rig, and a true pair to lay beside this one. It belongs before any building.
- The matte control has the errors of the depth map it was made from; it cannot show faults in placement. All glints
  were taken as sharp in one plane, and pits are bent mirrors with two.
- One window, at half size. A whole animal needs all its planes placed, about the cost of one render and much disk.
