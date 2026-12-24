# The animal's form as mathematics, and a look through its own eye

**Summary.** Two finished beetles were laid on each other by the parts that both have, and the grid over the
one was bent until it fits the other: [the plate](wild-form/plate-2400.jpg). No pixel in it was moved. The same
bend parts each beetle into **a form and a skin** and joins them crosswise: [the
sheet](wild-form/form-and-skin-2400.jpg) and a film of 24 seconds, every moved picture marked. **Known answer:**
a hidden bend was read back by eye to 0.7 of 100 parts of the length; on 40 stronger ones the median was 1.7, a
third of a square. **The limit:** a bare edge has no marks, and another fair pairing moves lines by up to 1.7
squares. **The smaller piece:** the jewel beetle's facets lie 1.2 degrees apart in the left eye and 1.1 in the
right, measured in the finished picture without a scale, and [its own kind is shown at that
sight](wild-form/through-its-eye-2400.jpg). Made eyes were counted 4 in 100 too low. **For the design:** no new
call; two bodies with the same names can be laid on each other.

The film and full sizes: `G:\strehl-work\tb4-wild-form\out\` (`passage.mp4`, `plate.png`, `form-and-skin.png`).
Plain Python: NumPy, SciPy, OpenCV, Pillow. One agent did, measured and judged all of it.

## 1. The flagship: the grid

**How.** 16 corners that both animals have (front of the head, ends of the eyes, corners of the breast
shield, tip of the small shield, shoulders and tips of the wing cases) and 98 points between them on the
edges and the seam, typed by eye off lifted sheets. The leg joints of the jewel beetle come from the
lane on synthetic work, the outlines of the scarab from the lane that took it apart. The grid is a
thin-plate spline. **It is only as stiff as the animals ask for:** it may miss its points by 0.47 of 100
parts of the length, the difference between left and right in each beetle before any sliding. A grid
forced through every point folds over itself.

**The known answer** (MEASURED).

| | Place, rms, of 100 parts of the length | Local size against the truth, r |
| --- | --- | --- |
| **One hidden bend, points read by eye, key unopened** (`known.py`, [picture](wild-form/known-bend.jpg)) | | |
| turn and size only | 3.60 | 0.03 |
| one stretch | 1.27 | 0.05 |
| the grid, edge points at equal steps | 0.93 | 0.21 |
| the grid, edge points free to slide on their edge | **0.73**, worst 1.9 | 0.50 |
| **40 stronger bends, edges made with a typist's error** (`known2.py`), medians | | |
| one stretch | 3.86 | |
| equal steps | 2.36 | 0.79 |
| free to slide | **1.72** (10 to 90 %: 0.85 to 4.2), worst place 3.7 | 0.89 |
| the true points | 0.44 | 0.98 |

- The corners were read to 0.05 to 0.48 of 100. **The error comes from the bare edge between them.**
- Sliding was chosen after the first score had shown that fault. So the 40 fresh bends are its fair
  test: it won 31 of them. The first bend was gentle, and hardly changed size anywhere, so its r says
  little.

**What the plate says of the two beetles** (MEASURED on one specimen each, `numbers-pair.txt`).

| | |
| --- | --- |
| Difference with size and turn taken out | 9.9 of 100 parts of the length; left against right is 0.5 |
| What one line leaves of it: *x' = x (1.43 + 0.96 y)*, with *y* a plain stretch | 4.3. The scarab is wider by half, and by more towards the tail |
| Where the area must change, with both drawn to one length | shoulders of the breast shield x 0.5, wing cases x 2.0 |
| A part that breaks the rule | the small shield is 3.1 times as wide as the grid foretells from all the rest |
| Legs joint by joint, so without their pose | shins x 1.2, 1.2, 2.0 from front to hind; hind claws x 7 |
| A corner left out with its neighbours, foretold by the rest | misses by 1.7 (median), 4.4 (worst) |

**What it cannot claim.**
- **It is a view from above.** A head that is bent down reads as a short head. The scarab's is bent, so
  its squashed rows 1 to 7 are pose and animal together, and nothing here can part them. A leg that
  leans reads short: the middle shins of the scarab differ by 30 % left to right, so no leg figure is
  better than that.
- **One specimen of each,** and no claim about descent or growth. The bend is a description.
- **Pairing is a choice.** With points at equal steps the grid lies 4.2 away on the mean and 8.5 at
  worst. The pattern of growth holds better: r 0.92 between the two ways. The plate prints this.
- Past the outline the grid is only carried on, and drawn dim. The scarab's last plate has no partner.

**The plate at full size** (ARGUED, one eye). The two grids read at once, also on a telephone; the small
figures need a tap. *Weak:* row numbers fall on two feet; outlines in the small figures are cornered
where few points lie; coral on gold needed a black edge.

## 2. Form and skin

The trunk goes by the grid. Each leg goes bone by bone: turned at its joints, lengthened evenly. Trunk
and legs are layers, so no leg is smeared over the ground. The film first changes the form and keeps the
skin, then lets the second skin run down the rows of the grid. Two sliders and the word *captured* or
*moved* stand under it. Its captured frames are the finished picture resampled and nothing else
(MEASURED: difference 0, `swap.py`). [Frames](wild-form/passage-frames.jpg).

*Weak:* the scarab's skin on the long form has streaks beside the eyes, where the jewel beetle shows its cheeks
and the scarab's lie hidden. The sheet says so. The jewel beetle's pads swell sevenfold on the scarab's feet and go
soft; one has a cut edge. Light does not turn with a turned leg.

## 3. The smaller piece: through its own eye

**How.** A patch of facets is a net of hexagons seen aslant. Its three waves give the spacing D and the
tilt. The outline of the eye against the black ground gives the radius R. The angle between facets is D
/ R. That formula is known [a]; an open tool counts facets and measures D already [a], and pictures at
an animal's sight exist too [b]. Here all of it comes from one finished picture, and the
tilt is a witness.

| | Left eye | Right eye |
| --- | --- | --- |
| Clear patches | 47 of 290 | 17 of 150 |
| D, median (quarters) | 5.68 px (5.43 to 5.93) | 5.66 px (5.46 to 5.82) |
| R of the outline | 269 px | 297 px |
| Angle | **1.21 degrees** | **1.09 degrees** |
| The net's tilt points at the middle of the circle to within (45 by chance) | 13 degrees | 15 degrees |

(MEASURED, `eye-angle.txt`.) "Clear" is a score above 12: pure grain reached 10.9, a wing case 9.7, the eye 31.7,
the scarab's eye 15.4 with too few patches to use. **A trap, tested:** below that score grain also reads 5.8 px, the
finder's own liking. So the eye picture was made 0.8 to 1.5 times as large: its spacing followed (5.6 to 5.9 px,
taken back), and that of grain stayed (`eye-scaled.txt`). *Known answer:* 16 made eyes, 9,002 to 70,562 facets,
4 % too few in the median, 7 % at worst (`eye-made.txt`). They are true balls, with a cleaner net than the real one.

*Weak:* the outline is no true circle: 1.3 degrees at the front half, 0.85 at the side. That each facet looks
straight out and takes in as much as lies between two is ARGUED. Colours are the camera's. Whether this animal
looks at its own kind from there is not known.

## 4. Ten that go further, ranked

Prior art: one search each unless marked UNVERIFIED (not looked), first page, read as summaries only. "No match" is weak evidence.

| | What it is | Needs | Prior art |
| --- | --- | --- | --- |
| 1 | **The map of beetles that never were.** The whole library on one sheet, laid by likeness of form; touch an empty place and the beetle that belongs there stands up, in any skin | 6 to 10 bodies with the same names | Warped pictures along a family tree of butterflies [c]. No match for a sheet that answers |
| 2 | **The part with its own law.** For each part of each animal: is it what the rest foretells? The small shield was found so, by hand | 1 | UNVERIFIED |
| 3 | **Who sees whom.** Every animal of the library through every other's eye, at chosen distances | eyes with a clear net; at 3x more of them | Sight at a given sharpness [b]. No match for a library of eyes |
| 4 | **The grid with depth.** The same bend on the relief, so that a bent head is measured along its slope and pose parts from animal | the depth file in one unit with the pixels | Splines in three dimensions are old (UNVERIFIED) |
| 5 | **The ghost on the pin.** The last specimen's joints over the live view: "turn the left hind foot by 12 degrees" | joints read off a live frame | Ghost pictures for framing exist [d]; none found for a pinned insect |
| 6 | **The lost foot foretold.** A torn part drawn from a sister species through the grid, with the error that the grid had on parts that are there | `retouch`, 2 | Common for fossil skulls, with large errors [e] |
| 7 | **Facts that need no scale.** All that is a ratio of two lengths in one picture, for plates of stacks that hold no size | a list | UNVERIFIED |
| 8 | **Pits in one body.** The pits of two specimens carried onto one form, so that their patterns can be compared | a finder of pits; the bend | No match for the pits of a wing case |
| 9 | **One line of algebra.** The shortest formula for a pair, found by search, printed with what it leaves | done by hand here | Thompson's figures by formula [f]; no match for a search |
| 10 | **Past the end.** The film run on beyond the second beetle: what the scarab has more of, made plain | the film | Exaggerated shapes are common in this science (UNVERIFIED) |

Searched for, and what came: [a] "compound eye interommatidial angle estimated from image":
[a tool that counts facets](https://pmc.ncbi.nlm.nih.gov/articles/PMC9992655/).
[b] "simulate animal visual acuity scene": [AcuityView](https://cran.r-project.org/web/packages/AcuityView/index.html).
[c] "ancestral shape reconstruction warped image": [swallowtails](https://www.biorxiv.org/content/10.1101/2025.02.26.638985.full.pdf).
[d] "live camera overlay ghost guide align specimen": a camera maker's forum.
[e] "estimating missing landmarks damaged specimens": [skulls compared](https://pubs.cs.uct.ac.za/id/eprint/568/).
[f] "symbolic regression shape transformation Thompson": an essay by S. Wolfram, 2017.
**The grid itself is not new:** Thompson 1917, splines since, and [Bookstein,
2023](https://arxiv.org/pdf/2301.05623), who doubts that the spline is the right one. Taking out pose
part by part [is known too](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8699094/). For form and skin of
two insect photographs crossed as here the search gave no match.

## 5. What the design needs

1. **Section 4**, end of the paragraph on the *body* (3 lines):
   > **Two bodies that use the same names can be laid on each other.** `field(S, 'placement', onto=T)` between two
   > animals bends: it goes by the parts that both name. It gives back the bend, how far it misses at each point, and
   > the parts that only one of them has.
2. **Section 8**, last bullet on `retouch` (1 line): "`joints=` also takes another animal's: a leg in
   its pose and its lengths. Then bones do change their length, and the mark says whose form it is."
3. **Section 11**, in the row *light*, after "which is named" of *moved*: "*in the form of* another
   animal, named".
4. **Section 5**, one line of advice: "What you lay on something by eye has a limit that you can know:
   hide a bend of your own, read it back, and print the error beside the result."

Then the plate is `compose` with lines sent through the bend, and the film is a loop. No new call.

## 6. Doubts

- The names of the parts were not checked by anybody who knows beetles. That the small shield and the
  ends of the eyes answer to each other is an agent's reading.
- The eye was found on one animal at one size. A facet of 5.7 px is near the edge of what it holds.
- "No such animal was photographed" stands under the film. Off the film, a crossed beetle could be taken
  for a species. The word *moved* must travel in the file, and today nothing puts it there.
