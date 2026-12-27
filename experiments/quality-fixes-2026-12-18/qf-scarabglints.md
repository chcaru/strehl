# The green scarab's dense glints, laid over the pit cure

Lane `qf-scarabglints`. A recipe for this one photograph. No engine change, no default. Part 1, on
kept windows only. No whole stack was rendered. An independent review of round 2 says: may go on to
the whole picture. This page is mended after it; parts 5 and 6 are new and author-run.

## The answer so far

- On three kept windows the mix has the worst smeared half of the dense glints as the one-exposure
  merge draws them. Outside the mask it has the bits of the pit cure. MEASURED.
- It misses many smaller smears: on scarab-2, 33 of the 62 worst pieces. They stay as dull as in the
  cure. It still keeps 87 to 96 % of the gain in distance from the shots. *Review*, MEASURED.
- At Web size the gain is slight by eye. It is a gain for large prints and for zooming in. *Review*.
- The mask touches 1.4 to 2.1 % of a window. The violet hair and the flat false patches stay outside.
  MEASURED.
- By the bench's `price` the mix brings nothing new that is bad: figures below. MEASURED.
- The whole picture is rendered, and `mix-whole.py` refuses it on its line of 0.0005 (part 8). A test
  with one small kernel failed and settles nothing (part 9). The four checks that the root then set
  in its place do not all hold either (part 10).
- By the independent reader's ruling the mix was then written as a TRIAL, judged piece by piece and
  finished (parts 11 and 12). A blind reader found the new picture drawn better at 18 of 18 places
  where the two differ, and alike at all 12 by lot. It adds a few violet px. All of that is against
  a newer finished file that the owner had not chosen.
- The independent reader then read the trial, and the root took it for the owner, who had left the
  choice to the root. Two faults were mended first. **The final is made: part 13.** The two mends are
  author-run until the independent reader has seen them.

## 1. How the newest whole master was made

VERIFIED from the record beside it.

| | |
| --- | --- |
| Master | `G:\strehl-work\qf-pitcard\whole\scarab-cure3\master.tiff`, sha256 `b0a11048…f3b6` |
| Program | sha256 `3b821beb…`, built from 17516c6b4 with changes not committed. The file is gone |
| Switches | the five below |
| Placement | that of the chosen master, sha256 `99f1f078…` |

`STREHL_GLINT_LAYER_RING=layer`, `STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`,
`STREHL_SITE_HITS=reject`, `STREHL_PYRAMID_PITS=two-reads`, `STREHL_GLINT_LAYER_CONSERVE=3`.

## 2. The one render

`G:\strehl-work\qf-scarabglints\whole-on.py`, the same file as `qf-scarabglints/whole-on.py` here. It
calls the bench's `render.fold`. It takes the cure's switches out of the cure's own record. In place
of `STREHL_PYRAMID_PITS=two-reads` it sets two others:

- `STREHL_PYRAMID_ONE_EXPOSURE=on`, for the dense glints;
- `STREHL_SITE_LIFT_DETAIL=whole`, against the net of 2 px beside glints (`qf-glintnet.md`). It came
  with round 2. The program refuses it beside `two-reads`, so the cure's own part of the mix cannot
  have it.

What it needs:

- Program: main's, `strehl-main-6fb285dc6.exe`, sha256 `5ab563de…`. The script refuses another.
- Placement: the same map. The script refuses another.
- To set: `BENCH_LOCKS` to the lock folder. Not to set: `BENCH_NEED_GB`. No lock held round it. The
  script sets `BENCH_HOME`, `BENCH_STORE` and `BENCH_LANE` itself.
- It lands under `G:\strehl-work\qf-scarabglints\whole\green-scarab\hand-…\master.tiff`. The script
  prints the place.
- Checked: `--dry` on the real capture (renders nothing), and `--trial`, the same call on the bench's
  small drawn stack, exit 0. The trial proves the call, not the picture.

**What is not alike and moves no pixel, as far as is known.** The driver sets three things otherwise
than the script that made the cure's master:

- `STREHL_GPU_FOLD` is `auto`; the cure had `on`. With `auto` the program may fall back to the
  processor and go on. The log says which fold it was. Both give the same bits on one window
  (`qf-glintnet.md`).
- `STREHL_READ_AHEAD_MB` is 2,048, not 512. It moves no pixel (ARGUED).
- The script does not set `TEMP` and `TMP`. The root's waiter sets them, and `LOCALAPPDATA`, to
  scratch round the call.

**Two programs.** The cure's master came from a program that is gone, and the new one comes from
main's. So the pair could differ by the program too. The new program folded and finished the cure on
all three kept windows, and that was held against the cure's whole master (`both.py`). 1.0 is where
the long exposure clips. MEASURED:

| Window | middle | 99 % | most | control, 99 %: today's master |
| --- | --- | --- | --- | --- |
| scarab-3 | 0.000000 | 0.000008 | 0.0012 | 0.0119 |
| scarab-2 | 0.000000 | 0.000003 | 0.0031 | 0.0164 |
| scarab-1 | 0.000000 | 0.000028 | 0.0010 | 0.0119 |

With `on` alone the new program gives every value of the old one. On scarab-3 the fold is not moved
against the whole master (0.000 px; the control, moved by 1 px, reads 1.19; `pair.py`, by the old
program). So the two masters will lie on each other, and the change of program does not show in the
windows. The rest of the picture was not checked. Therefore `mix-whole.py` asks again (part 4).

### What `whole` does to the glints

`both.py`, `check.py`, `nets.py`, `apart.py`, `costs.py`. MEASURED:

- **The dense glints stay.** Over the mask's cells the distance from the shots is 12.0, 9.2 and 8.9
  noises, as with `on` alone. The strengths are the same to 0.01.
- **The mask is the same** but for 0.005 % of the px. All its checks, the seam check and `price` read
  as in part 3.
- **In the mask `whole` changes little:** 1.1 % of the px (4.6 % on scarab-1) by over 0.02 in the root
  of the light, 0.1 % (1.0 %) by over 0.05. By eye I see no difference (`crops/whole-3.png`,
  `whole-1.png`).

The net, by the glint-net reviewer's measure: squares with a net over 1 % of the light.

| | scarab-3 | scarab-2 | scarab-1 |
| --- | --- | --- | --- |
| whole window: the pit cure | 0 | 0 | 0 |
| whole window: `on` alone | 680 | 40 | 4 |
| whole window: `on` with `whole` | 87 | 39 | 3 |
| in the mask: `on` alone | 3 of 6,839 | 1 | 0 of 1,217 |
| in the mask: `on` with `whole` | 3 | 1 | 0 |
| whole window: the mix of `on` alone | 1 | 1 | 0 |
| whole window: the mix of `on` with `whole` | 1 | 1 | 0 |

So the net of `on` lies outside the mask, and the mix would hardly have had it. `whole` is kept as a
safeguard for the parts of the animal that no window holds. **The measure is weak here:** of nets
planted in the mask it finds 0 % at 2 % of the light, 6 % at 4 % and 21 % at 8 %. The hunt's measure
on the finished light agrees in direction only: in the mask it reads between -0.15 and 0.33 % for
every mix, against 0.18 to 1.12 % for the cure. So "none" means "no strong net", and the whole picture
must be looked at.

The one red px that the glint-net review found in a glint's core, at 2154,3780 on scarab-2, lies
outside the mask. The mix has the cure's px there.

## 3. The mask

`mask.py`, `rule(on, cure)`. It sees only the two masters.

1. A glint is a px of `on` whose red, green or blue photosite holds over 0.6 of what clips the long
   exposure.
2. It counts as smeared where, within 5 px of it, the two merges part by over 0.25 in the root of the
   light.
3. From there the mask grows, by 24 px at the most, through px that are lit (over 0.06) in one of the
   two and where the two part. So it takes the whole disc that the cure draws in place of a glint.
4. It takes 3 px of margin and a soft edge of 1.2 px.

The numbers were chosen by eye and by `reach.py` on these same windows. A first reach (lit over 0.25,
margin 2 px) left a faint arc of the cure's disc round single glints.

The tables below are of `on` alone, round 1. With `whole` beside it the figures are the same but for
the last digit.

**What must fail, and does** (`check.py`, MEASURED on scarab-3, scarab-2, scarab-1):

| Input | Must give | Gave |
| --- | --- | --- |
| each merge laid on itself | nothing | 0 |
| two places of 256 px without a glint, each window | nothing | 0 |
| all light over 0.4 cut off | nothing | 0 |
| the hair that `on` turns violet, 3185,2315 | outside | hair outside; a single glint beside it fills 2 % of the 60 px square |
| false patch at 3832,2517 | outside | 0 % |
| six flat patches of the review, on three windows | outside | 0 % each |
| control: a mask of all that differs | takes some of them in | 35 % at the hair, 13 % at 3832,2517, up to 24 % at the others |
| the mask moved by 200 px | no gain | no gain (table below) |
| `on` made 25 % brighter before the mix | the seam check sees it | step .19 to .20, against .03 to .05 |
| `on` made 8 % brighter | the same | hardly: .06 to .07. **A step under a tenth would pass this check** |

**Against the two sharp shots.** Cells of 40 px with drawing in them that the mask touches. Distance
from the shots in noises; strength of the drawing of 1 to 2 px and of 2 to 4 px, 1 is all. MEASURED:

| | scarab-3, 27 cells | scarab-2, 53 cells | scarab-1, 2 cells |
| --- | --- | --- | --- |
| the pit cure | 26.9; .64, .77 | 20.6; .75, .85 | 30.1; .58, .72 |
| `on` | 11.3; .96, .98 | 9.1; .94, .97 | 8.6; .98, .97 |
| **the mix** | **12.0; .95, .97** | **9.2; .93, .97** | **8.9; .97, .96** |
| the mask moved by 200 px | 26.9; .64, .77 | 20.6; .75, .85 | 30.1; .58, .72 |

In the 1,028, 771 and 318 cells that it leaves, the mix is the cure. scarab-1 has only two such cells
and says little.

**What it costs**, by the bench's `price` against the cure (`costs.py`). Green is exact there, red and
blue nearly. MEASURED:

| Against the cure | scarab-3 | scarab-2 | scarab-1 |
| --- | --- | --- | --- |
| lost drawing cells: before, back, newly lost | 10, 6, 0 | 23, 22, 0 | 1, 1, 0 |
| the same for `on` everywhere | 10, 6, 4 | 23, 22, 4 | 1, 1, 6 |
| the mix: new light, new dark, wider rims, dimmed glints | 0, 0, 0, 0 | 0, 0, 0, 0 | 0, 0, 0, 0 |
| `on`: new light, new dark, wider rims, dimmed glints | 0, 4, 17, 17 | 1, 4, 17, 25 | 0, 10, 22, 14 |
| the mix: black ground, most in any colour | 0.00 DN | 0.00 DN | 0.00 DN |
| `on`: black ground | 0.02 DN | 0.06 DN | 0.10 DN in blue |

`price` cannot say which picture is better, and it does not judge 500 px along a window's cut edge.

**By eye** (`crops/`): one framing and one brightness a row; single sharp shot, cure, `on`, mix,
mask's edge.

- `glints.png`: the smeared discs are gone, single glints stand as in the shot, no ring is left. The
  violet hair and the false patch are not taken over.
- `edges.png`: the places where the two merges part most on the mask's edge, 2 stops brighter. No seam
  was seen there. The last row is one of the review's flat patches, left out.
- `more.png`: scarab-2.

One fault of both merges stays: a flat yellow patch at 2380,4050 stands in the cure too. The mask does
not touch it.

## 4. The mix as a step

`python -B mix-whole.py <the new master.tiff>` writes `G:\strehl-work\qf-scarabglints\mixed\`:
`master.tiff`, its record `master.tiff.made.toml` for `remake`, the cure's depth map, and `mask.npy`.
It works in strips of 512 rows, each read with 48 px more on both sides. Two strips are in memory,
never a master. Round 3 mended it after the review.

It asks, and refuses at the first that is wrong. `test-mix.py` gives each question an input that must
fail, MEASURED:

| Question | Input that must fail | Before | Now |
| --- | --- | --- | --- |
| Is the record of this very file? | one px changed; a record of another file | taken | refused, with the fingerprints |
| Does it name the switches asked for, and no others? | `PITS` named too; `sizes` for `whole`; a further switch that only `run.json` names; `on` missing there | the first was taken | refused, each named |
| The same program and placement, a render that ended well? | another placement; a render that was stopped | not asked | refused |
| Is every px a number? | 40 px "not a number" in the new master; one infinite px in the cure | 1 px went into the mix in silence | refused, with the count |
| The same of the mix | one such px that the first look is made to miss | not asked | refused |
| Do the two lie on each other? | today's whole master | refused | refused, with the figures below |

What must pass, passes: the real record of the bench's drawn stack, rendered with these switches; and
a stand-in, the cure's whole master with the windows' own folds laid in. The stand-in went the whole
way: the mix is the window's own mix to 0.0000005 on all three windows.

**A crash.** The mix is written as `master.part.tiff` and gets its name last, after its record. A
child process was ended in its third strip: only the `.part` was left, no `master.tiff`. The next run
wrote over it and was whole, 0 px off. Nothing is written over a `master.tiff` that is there.

**Strips and turns** (round 2): in strips against in one piece 0 px differ; px outside the mask that
changed 0; strips that reach only 4 px differ, as they must. The mask had to get a true disc: OpenCV's
own round shape is another one when it is turned.

### If it says that the two do not lie on each other

The line is 0.0005 at 99 % of a window. **The right master may be refused.** The windows were finished
with the numbers of an older render, and a whole render measures its own. If its target moves by one
step of 0.01 px, the figure is 0.0005 to 0.0008 (*review*). `on` without `whole` gives 0.0004 to
0.0007, so the line cannot tell the two apart, and the record must. **Do not loosen the line.** The
refusal prints all three windows (99 %, middle, most, light over light), and the restoration's lines
out of both logs: the fold, the target sigma, the cutoff of each colour, the rise. Then:

1. Hold the two lists against each other.
2. Another sigma, the same cutoffs: move the windows' kernels to that sigma, finish the windows again
   with them, and ask again. A whole render leaves no file of its kernels, and no call makes one.
   `step` in the reviewer's `p1-kernels.py` moves the old ones (tried there on made steps only). Other
   cutoffs: nobody has tried that; stop and tell the root.
3. The same numbers in both: it is another merge. It must not be mixed.

The line is blind to a fault that covers less than 1 % of a window (*review*).

`compose` was asked first. It lays pictures on a page and changes no pixel of them, so it is not the
call.

## 5. The pink spot at 3240,2706

The review found about 10 px of pink on an ivory fold under the green rim, after the finish A2.
`pink.py`, `floor.py`, `a2.py`, MEASURED on scarab-3:

| Light of the middle, 5 x 5 px | red over green | green, DN |
| --- | --- | --- |
| the sharp shot, plane 130 | 0.58 | 1916 |
| the pit cure, merged | 0.42 | 2541 |
| `on`, merged, before any finish | 0.70 | 1136 |
| `on` with `whole`, merged | 0.71 | 1136 |
| the same, finished; also without the glint layer | 0.70 | 1164, 1149 |

- **It is the colour of the one-exposure merge.** The mask only lets it in, as it grows
  over the rim. Neither the glint layer nor A2 makes it, and `whole` does not touch it.
- **The cause:** the merge falls too low beside the bright green rim, and the last clamp catches green
  alone. In 69 % of the spot's px green stands at the least of all planes; red in none, blue in 2 %.
  The light is 0.77 of the shot's in green and 0.86 in red. Pale less green is pink. That is one of
  the dark rims that the review of `qf-scarabfine` names.
- **No rule that sees only the two masters can find it** (ARGUED). A darker and redder px in `on` is
  just what a mended green smear looks like. It takes the shots.
- **Taking the place out whole is worse:** the cure's green smear comes back. Red less green after A2,
  codes of 255: the shot +3, the cure -60, taken out -55, the pink +18.
- **So it is held back by hand** (`hand.py`): within 6 px, with a soft edge of 4, 0.7 of `on` and 0.3
  of the cure. That gives -12. By eye the spot is ivory with a trace of pink left at 4:1. The share was
  chosen so that red over green comes near the shot's. 193 px change, all within 8 px. The record
  beside the master names the place.

`crops/pink.png`, 4:1 through A2: single shot, cure, the mix by the rule, the mix held by hand, the
mask's edge. The way to A2 is the finish's own code on a cut of 1,600 px. For the cure it lies within
1.8 codes of 255 (middle) of the reviewer's `remake`, a JPG.

Such spots can stand elsewhere on the animal. They are looked for in Part 2.

## 6. Every piece of the mask, on sheets

**What the rule may take that is no glint** (*review*, made inputs): a pale scale at 0.9 that is 0.4
in the cure, lit skin at 0.9 that is 0.45, a violet hair whose tip is lit. The rule asks "bright, and
the two part". The windows hold no such case. **The rule is not tuned again:** the windows that chose
its numbers also judged it. Every piece is looked at instead.

`python -B pieces.py <folder of the mix>` lays every piece on sheets at native size, largest first:
the cure, the mix, the mix with the mask's edge. It prints the mask's share of the frame and of the
animal and the largest piece. It marks a piece that touches the outline, one that is pale, and one
that lies in a kept window. It stops if a piece is missing.

Tried on the stand-in, MEASURED: 156 pieces on 2 sheets, 0.53 % of the animal, the largest 8,558 px at
3215,2667, 7 over 2,000 px. Three pieces planted outside the windows (on the outline, on pale light,
one of 3,000 px) came out with the right words. In the windows I saw no piece on a scale or a hair
without a glint.

## 7. What to look for in Part 2

The list of the brief: ringed glints, violet hairs, flat patches about 2 stops brighter, blue veils in
gaps, faint skin lost, the outline's ground in blue, wider dark rims at glints; the ground pure black.
And the review's:

1. The log: which fold it was, the restoration's target and rise against the cure's.
2. The record's fingerprint and switches. `mix-whole.py` asks.
3. Px that are no number: 0 in the master and in the mix. `mix-whole.py` asks.
4. The mask's share. The windows have 0.65 to 0.98 % (1.4 to 2.1 % touched). Much more, or a piece
   over 2,000 px, is looked at.
5. Every piece outside the windows, largest first: pale scales, lit skin, lit hair tips.
6. Colour at the mask's margin: pink, violet and red px on pale things. Held back by hand or left
   knowingly.
7. The legs, the head's rim, the eyes, the outline. Pieces that touch the ground.
8. The two merges against each other far from the windows: a shift, a flat patch, a tile's border.
9. The net of 2 px in the pieces, 1.5 stops brighter.
10. `remake`'s questions, each answered anew by its name. The ground pure black.
11. Some of the missed glints: is a mix that mends about half enough?

## 8. The whole master came, and the mixer refuses it

The root ran the render: master sha256 `5841a434f4752d4a…`, exit 0, on the card. `ask.py`, MEASURED:

- The record is of this file. It names the program, the placement and exactly the six switches.
- Px that are no number: 0 in the new master, 0 in the cure's.
- **It is over the line of 0.0005 on all three windows. Nothing was mixed.**

| Window | 99 % | middle | most | its light over the window's |
| --- | --- | --- | --- | --- |
| scarab-1 | **0.000629** | 0.000005 | 0.0149 | 0.99993 |
| scarab-2 | **0.000948** | 0.000000 | 0.0149 | 0.99996 |
| scarab-3 | **0.000663** | 0.000002 | 0.0169 | 0.99985 |

The restoration's lines in the two logs:

| | The new master | The cure's |
| --- | --- | --- |
| target sigma, px | 0.53 | 0.53 |
| cutoff red, green, blue | 0.685, 0.768, 0.884 | the same |
| blend transfer red, green, blue | 1.08, 1.11, 1.06 | 1.10, 1.09, 1.05 |
| restored at 0.3 cycles/px red, green, blue | 0.60, 0.60, 0.59 | 0.58, 0.59, 0.59 |
| designed rise | 1.67 | 1.64 |

So part 4 did not foresee this case: sigma and cutoffs are the same, and the kernels are not. The new
render measured another blend and another noise, for it is another merge than the cure. The windows
were finished with the kernels of an older one. The size of the misfit is like that of one step of
the target in the review (0.0005 to 0.0008), and scarab-2 is above it. That the kernels are the whole
cause is ARGUED, not shown. The log gives their figures to two places only, and no file holds them.

**What would show it** (not run; it needs the root's word): fit one small kernel for each colour
between the window's fold and the new master on one window, and test it on the other two. If what is
left there falls under 0.0005, the merge is the right one and only the restoration differs. If not, it
is another merge. A master moved by 0.1 px and one with `on` alone must fail that test, or it proves
nothing. The line stays as it is.

## 9. The one test with a small kernel

The question: is the new master the windows' merge with another restoration? `kernel.py` was
committed (b805dd7be) before it was run once, and was not changed after.

- **The kernel**: 7 by 7, one for each colour of the camera, the same left and right and up and
  down. So 16 free numbers a colour, no shift, and a free sum. It works in the root of the light.
- **The fit**: on scarab-3 alone. Px within 8 px of light over 0.6 were left out of the fit, not of
  the test.
- **The test**: scarab-2 and scarab-1, on the px and by the measure of `lie`. The line: 99 % within
  0.0005 on both.

MEASURED. **It fails, and the kernel makes the fit worse than no kernel at all.**

| Candidate, each with its own fit | scarab-2: 99 %, middle, most | scarab-1: 99 %, middle, most | 99 % without a kernel |
| --- | --- | --- | --- |
| **the new master** | **0.000961**, 0.000002, 0.0672 | **0.001400**, 0.000008, 0.0503 | 0.000948, 0.000629 |
| (a) the new master moved by 0.1 px | 0.016680, 0.000082, 1.6234 | 0.027689, 0.000196, 0.8850 | 0.016436, 0.026903 |
| (b) `on` alone as the candidate | 0.001084, 0.000003, 0.0596 | 0.001024, 0.000009, 0.0468 | 0.000717, **0.000362** |
| (b2) `on` alone for the window's fold | 0.001483, 0.000005, 0.0691 | 0.001622, 0.000016, 0.0605 | 0.001308, 0.000745 |
| (c) the cure's master | 0.025341, 0.000052, 4.0540 | 0.027462, 0.000392, 0.8048 | 0.015279, 0.012147 |

The sums of the new master's kernel: red 1.00048, green 0.99999, blue 0.99978.

All controls stay over the line, (a) and (c) far over it. **But (b) is over it on scarab-1 only
because the kernel adds an error of its own.** The candidate that was to pass is over it by about as
much. So this test does not tell the new master from `on` alone. It proves nothing for the new
master or against it.

**Where the rest lies.** On glints (over 0.6) and within 8 px of them: 90 to 97 % of all px over the
line. On lit skin away from glints 99 % is within 0.00042 (scarab-3), 0.00052 (scarab-2) and 0.00030
(scarab-1). In the dark it is within 0.00005.

**Why there.** The sheet shows the place where most is left, 3366,2244 on scarab-3. Without a kernel
the two differ there by 0.0003, with it by 0.0804, at a light of up to 20. The engine carries such
light round its restoration; one kernel for all light does not. That this explains the whole failure
is ARGUED. A kernel that spares the glints would be a second test, chosen after the figures, so it
was not run.

![Fold, new master, difference x 50, left after the kernel x 50](qf-scarabglints/crops/kernel.png)

### Why the two restorations differ (by reading only)

VERIFIED in the source and in the records:

- A whole render designs its own kernels, from the half-stacks of its own merge (`restore` in
  `optical-restore.rs`). Four things go in: the cutoffs, the target, the blend transfer, and the
  spectra of signal and noise.
- A kept window measures nothing. It takes the kernels in the `finish.json` it is given
  (`Outcome::Kernels`). Here those come from the render that filled scarab-3: an older merge,
  neither the cure nor the new one. So there are three sets of kernels. Their radii are 11, 4, 6 in
  the windows, 11, 4, 6 in the cure and 5, 4, 5 in the new master.
- **No setting gives a whole render finished kernels.** `STREHL_RESTORE_BLEND_PIN=1.10,1.09,1.05`
  pins the blend transfer to the cure's as its log rounds it, and
  `STREHL_OPTICAL_RESTORE_SIGMA=0.53` pins the target. `render.fold` takes both among `switches`;
  `ASKED` in `mix-whole.py` would have to name them.
- The spectra would still be the new merge's own. So the kernels would come nearer to the cure's and
  not be the same. `lie` would still hold the master against the windows' third set.

**What would settle it instead** (DERIVED, not run): one `bench.window(...)` fill of one of the
three places under the new master's switches and placement. A fill is a whole render, and it leaves
that render's own kernels in `finish.json`. The merges of the three windows are kept. Finished with
those numbers, they can be held against the master that is there, by `lie` and its line as they
stand.

## 10. The gate was changed after the refusal, and the new gate says no as well

What came before, in order:

1. The first gate, `lie` with its line of 0.0005, refused the new master (part 8).
2. Each render designs its own restoration. The designed rise is 1.67 in the new master and 1.64 in
   the cure (part 9).
3. The test with a small kernel settled nothing (part 9).
4. One fill was to bring the new master's own kernels (`fill-on.py`). The root started it once. The
   PC ran short of memory for another job, and the bench ended the fill by its own rule. No window
   was kept.

**Then the root set four other checks in place of that gate. They were set after the refusal, and
before any of them was measured. An independent reader has yet to judge that change.** The figure of
`lie` stands with its refusal, and its line is not moved. `gate.py` holds A to C, committed
(19be74af9) before the new master was asked. MEASURED:

| Check | Line | Gave | |
| --- | --- | --- | --- |
| A. No shift against the cure | 0.03 px at each place | 3 windows and 11 places by lot: 0.0108 px at the most, 0.0068 at the places by lot | holds |
| A, control: moved by 0.1 px | reads .07 to .13 | .110 to .127, none dropped | as it must |
| B. The windows' merge, over 24 px from the mask | 99 % within 0.0005 on each | scarab-1 **0.000629**, scarab-2 **0.000748**, scarab-3 **0.000527** | **fails on all three** |
| B, control: moved by 0.1 px | over the line | 0.0269, 0.0129, 0.0144 | as it must |
| B, control: the cure's master | over the line | 0.0122, 0.0095, 0.0066 | as it must |
| C. Squares with a net, three windows together | at most 2 x `whole`, at most a third of `on` alone | the new master 326, `whole` 304, `on` alone 284 | **proves nothing** |
| D. The record; px that are no number | its own; none | its own; 0 and 0 | holds |

**Nothing was mixed.** `mix-whole.py` keeps its first gate.

- **A.** 97 squares qualified, 48 of them had enough drawing, and only 11 of those lie 512 px apart.
  So it is 11 places and not 12.
- **B**, 99.9 % and the most: scarab-1 0.0018 and 0.0153, scarab-2 0.0027 and 0.0198, scarab-3
  0.0019 and 0.0191. The rest is there away from the mask too. That the other
  restoration is the cause there is ARGUED.
- **C.** A whole master keeps no merge, only the finished light. On the merges the count tells the
  two folds apart (724 squares against 129, nearly all on scarab-3). On finished light it does not:
  152 against 150 on scarab-3, 116 against 129 on scarab-2, 16 against 25 on scarab-1. This was seen
  on the folds alone, before the master was asked. The windows' counts were taken together, a
  reading of the root's words; by either reading C proves nothing.

**Asked another way, for a look and no gate** (`nearer.py`, fixed before it was run). Where the
finished folds with `on` alone and with `whole` part by over 0.002, the new master lies at +1.005,
+1.012 and +1.009 of the way to `whole` (the middle; scarab-3, scarab-2, scarab-1). 91, 94 and 98 %
of these values lie nearer to `whole`. The cure's master, asked the same, gives 45 to 50 %. So
`whole` is in it.

**What is open.** That only the restoration differs is still ARGUED. Two ways are left that would
show it:

- The fill, when the PC has the memory.
- The kernel test once more, through the engine's own `finish`, which carries the glints as the
  render did. It would fit the kernels on one window and test them on the other two. It needs a
  small turn on the card and no whole render. It is a new test after a failed one, so its rule must
  be fixed first.

**A finding for the toolbox.** A change of merge switches alone moved the designed rise by about 2 %
and the blend transfer by 0.01 to 0.02 a colour. So two whole renders
of one stack may differ on lit skin where their merges do not (ARGUED), and a kept window carries
the restoration of the render that
filled it. No call gives a whole render the restoration of another.

## 11. The trial: the rule for the pieces, written before any was looked at

The independent reader ruled on the refused master: write the mix from it as a TRIAL, and judge it
piece by piece outside the windows. The root gave its word. The reader also ruled on part 10: **the
gate that the root had set in place of `lie` was not sound.** Its check B asks again what `lie` had
answered. Its check C cannot speak about finished light. The reader's direct test replaced both: at the
three windows the mix from this master and the mix from the window's own fold give the same finished
picture to 1.5 codes of 255 at 99 % of the px under the mask, and a blind reader found 20 of 20 places
alike.

It also corrects part 9: there are two sets of kernels and not three. The windows and the cure share
one.

`mix-whole.py` lets this one master pass `lie`, by its fingerprint, and prints whose ruling that is.
Every other master is still refused; so is this one with a single px changed (`test-mix.py`, MEASURED).

**The rule.** A piece is a joined region where the mask is over a half. It lies outside the windows if
its middle does. It passes or goes back to the cure:

1. Every piece over 300 px is looked at by eye at native size with the mask's edge drawn, the largest
   first, and larger where native size leaves a doubt.
2. It goes back if it shows a step at its edge; a false colour that the cure has not; or drawing lost
   that the cure has. It goes back if it is no smeared glint at all: a pale scale, lit skin or a hair's
   tip that the cure shows well. It goes back if it cuts a hair or lights the ground. A doubt that
   stays sends it back.
3. Where only a part of a large piece fails, that part goes back as a disc by hand, with its reason, and
   the rest stays.
4. A piece of 300 px or less must hold a core: at least one px where a photosite of the new master is
   at what clips the long exposure, or over it. If not, it goes back unseen.
5. Of those that hold one, 40 by lot (seed 20261228) are looked at by the same rule. If more than 4 of
   the 40 fail, the mask is at fault and nothing goes on.

## 12. The trial: what the pieces showed, and the finished picture

**Correction, after the independent reader's look.** "The newest finished picture" in this part is the
file of the second read. The owner had not chosen it. So this part says what the glints do, and not
whether his picture gets better. Part 13 compares with his chosen file. The three sheets that were
drawn for this part had the wrong left panel and are taken out. The reader also found that the darker
rim at 4966,6127 comes from the finish: it looks for its outline anew in each merge.

All author-run, but for the blind read. Files, all on G: under `qf-scarabglints`:
`mixed-TRIAL-3\master.tiff` (sha256 `39bf44c7…2a39`) and `finished-TRIAL-3\scarab-glints-TRIAL.tif`,
`.jpg` and `-2400.jpg`. Two earlier trials were mixed on the way and are deleted.

**Why the two piece counts differed.** MEASURED, `counts.py`. The stand-in was the cure's master
with the windows' folds laid in. Outside the windows both masters were the same file, so the mask
was empty there by construction. Inside the windows the counts agree: 165 pieces now, 156 then, 0.53
% of the animal both times. The windows are 39.8 % of the animal. On the whole picture there are 689
pieces. 689 is right for the picture. To call 0.53 % the animal's share was wrong.

| | before | after |
| --- | --- | --- |
| Mask over a half, share of the animal | 2.52 % | 2.49 % |
| Touched at all, share of the animal | 5.15 % | 5.13 % |
| Pieces (discs cut some in two) | 689 | 692 |

**The pieces.** 534 lie outside the windows. The 386 over 300 px were all looked at
(`judge-sheets.py`), the doubtful ones again at 3 times with 2.5 stops more light (`doubts.py`). Of
the 148 small ones one holds no core and went back unseen. 40 of the rest were looked at by lot;
none failed. No step and no half ring was found at an edge, and no piece lights the ground.

**What went back:** 1 whole piece (3234,3846) and 39 parts of pieces, as discs by hand (`hand.py`,
each with its reason; `crops/held-TRIAL.jpg`: cure, mix before, mix after). The pink spot of part 5
is a 40th, from before.

| Reason | Places |
| --- | --- |
| Red px in the blue band, which the reader had named | 1: 1932,7999 |
| The one-exposure merge is flat where the cure has drawing | 5: 3508,3706 3315,4447 3285,3884 3325,4985 5065,5845 |
| A pale scale made darker, bluer and smoother | 5: 3145,3481 3010,3195 3515,4604 2993,4754 3480,4797 |
| Violet or dark px beside a glint | 28, listed in `hand.py`; 9 of them found only in the finished light |

After the eye, `spots.py` searched the mask outside the windows for the same three faults. It found
11 of the 39 that were not on the eye's list. So the eye alone was not enough. Of its 379 places of
false colour the 82 strongest were looked at, not all.

**The largest three pieces** (`edge-step.py`, MEASURED). Rings of 3 px from 10 px inside the edge to
10 px outside show no step in colour. The drawing over the light goes 0.078 to 0.083, 0.112 to 0.165
and 0.083 to 0.102 across the edge. The new master alone does the same there (0.085, 0.170, 0.104),
so the step is the animal's and not the other restoration's.

**What the reader asked to look for.** The side bands gain texture. The outline pieces are clean.
The red px are gone. Legs, head's rim and hair tips: no fault seen. The eyes: 397 px of the mask
near the left one, none near the right; no fault seen. The pink spot at 3240,2706 is weaker but not
gone: its reddest px stands 30 of 255 over green, and in the newest finished picture none does.

**What `remake` asked:** 30 places, the same 30 with the same words on both merges that it was asked
on. None lies in a glint. Each was looked at on its sheets; the reasons are in `answers.py` and in
the record beside the picture.

- Let: the pale group 1666,4567, the crook 4472,6888, the specks 1886,2447. The last finish let the
  same three.
- Taken, 27: haze round fine hairs (10), haze round specks on the rim (7), haze in gaps over the
  ground (8), a soft spur 4681,5091 and a brown smear 2859,8840.

**The ground.** `finished.py`, MEASURED. Of the px that are pure black in the newest finished
picture none is lit more than 2 px from the animal. 10 px are lit that touch its edge, by 0.2 of 255
at most. One planted px is counted.

**The blind deck.** 36 cards, one fresh reader, first deck. The files are cut, so no single shot
could be shown: each card asks which side is drawn better.

| Places | new better | alike | new worse |
| --- | --- | --- | --- |
| by lot | 0 | 12, 10 of them by numbers and not shown | 0 |
| largest change | 8 | 0 | 0 |
| dense glints, by lot among the large pieces | 10 | 0 | 0 |
| flat dark, the ground | 0 | 7, all by numbers | 0 |

Hidden checks: 15 of 16. The reader missed one planted light. Without a shot a crisper picture can
win for being crisp, so this deck does not show that the new one is truer. The review's 20 places
and part 4 speak for that, on windows only.

**Better.** The swollen, ringed yellow and green discs become separate glints with a form. The dark
dashes at their edges go. The side bands and the green flanks get their grain back.

**Worse.**

- Violet px beside glints (`finished-faults.py`, by one measure in both): 26 px in the old picture,
  93 in the new, 13 groups of 2 px or more. The largest are 7 px, at 3450,3432 and 3011,3281. The
  blind reader saw such px too and still chose the new side.
- 1885,7867, in the blue band: a smooth, darker patch where the old picture has a paler smear. It is
  the author's worst place and is on the third sheet. The blind reader chose the new side at
  1896,7841, 28 px away, for more depth and speckle.
- Under the mask the light is lower on the whole, by 7, 11 and 2 of 255 in red, green and blue. That
  is the smear gone, not a tone.

**Not from the mix.** Three places differ from the newest finished picture outside the mask. At
4600,972 `remake` fills the crumb from the source of the chosen picture, so a faint red spot stands
there twice, as in the chosen picture. At 2785,8843 a smear is cut. Along the rim near 4966,6127 the
edge is darker by up to 20 of 255; why is not known.

**At what size it shows.** The change is over 8 of 255 on 1.9 % of the animal at full size and on
1.6 % at a sixth of the size (`shows.py`, MEASURED). By eye the wing cases at a quarter of the size
look the same in both. The gain is for zooming in and for large prints. ARGUED.

## 13. The final

`green-scarab-a2-glints.tif` (sha256 `316b0557…a96a`) and `.jpg` in `finals-2026-12-27` on G:, with a
`READ-ME.txt` in plain words. The mix is `mixed-final\master.tiff` (sha256 `af04061c…8496`). The owner's
chosen file is untouched. Everything here is author-run.

### The two mends

**The dark patch in the blue band,** near 1885,7867. The flat hollow itself lies at 1891 to 1906,
7856 to
7868. MEASURED, `mend-try.py` and `mend-view.py`: the drawing of 1 to 2 px over the light, in strips 5 px wide.

| x, at y 7861 | One-exposure merge | Cure | Final |
| --- | --- | --- | --- |
| 1893 | 0.022 | **0.037** | 0.043 |
| 1897 | 0.017 | **0.025** | 0.022 |
| 1901 | **0.023** | 0.014 | 0.020 |
| 1905 | **0.033** | 0.018 | 0.039 |

The band's own grain close by is 0.044 to 0.048. So each merge has more of it in one half. To send the
whole piece back would lose a real gain: the grain of the bright band beside the hollow. Chosen: one
disc
of 7 px at 1895,7861 goes back to the cure, and the rest of the piece stays. In the finished picture the
dark patch is gone. A small soft patch is left, paler than before and less smeared than in the chosen
picture. No shot tells what is true there.

**The faint line near 4985,6127.** The cause is the edge of the mask, and no disc and not the
finish. The
cure draws the green band too wide, with a soft glow round it. The mask took the band back and
stopped in
the middle of the glow, so what lay outside was left standing as a line. Looked at in five ways to
mend it (`mend-try.py`). To send the piece back brings the whole smeared band back. Chosen: over the
60 px
of the line the edge of the mask moves 7 px outwards, soft over 6 px (`WIDER` in `hand.py`). The line is
gone. The violet streaks of the skin, 10 px further out, stay as they were.

`crops/final-sheet-patch.jpg` and `final-sheet-seam.jpg`: chosen, trial, final, 3 times as large.

### Nothing else moved

MEASURED, `same-mix.py`, bit for bit over the whole of both masters: the final mix and `mixed-TRIAL-3`
differ at 1,868 px, in two places. 249 px lie in 1887 to 1903, 7853 to 7869, and 1,619 px in 4978 to
5021, 6079 to 6183. **Px that differ outside these two boxes: 0.** The mask holds 692 pieces and
2.50 % of
the animal.

In the finished files the finish spreads a trace of it, for it looks at the light far round a px. More
than 12 px from the mended px no px moves by over 0.35 of 255.

### `remake`

It asks the same 30 places with the same words as for the trial. All 30 answers are the trial's: 3 let,
27 taken. None differs.

### The checks on the finished file

MEASURED, `final-checks.py`, but for the last row.

| Check | Chosen picture | Trial | Final |
| --- | --- | --- | --- |
| Ground, over 24 px from what is lit in the chosen: px lit | 122 | 122 | 122 |
| The brightest of them, of 255 | 0.95 | 0.98 | 0.98 |
| Black in the chosen picture and lit here | | 8,410 | 8,410 |
| Of these over 1 of 255; more than 24 px off | | 2,602; 0 | 2,602; 0 |
| Violet px under the mask | 70 | 93 | 93 |
| Dark holes under the mask, px | 27 | 8 | 8 |
| Nearer the sharp shot than the chosen picture | | 102 of 109 cells | the same px |

- One px planted on the ground is counted.
- The 122 px are in all three pictures alike, under 1 of 255. The 8,410 px lie at the edge of the
  animal.
  They came with the second read: fine hairs and a pale crook. The reader says the same.
- **The three windows:** at every px of all three the final is the trial, bit for bit. So the reader's
  figures for the trial hold for the final: 102 of 109 cells nearer the shot. DERIVED, not measured
  again.
- Against the chosen picture 17 % of the px far from the mask also move by over 8 of 255. That is the
  newer merge and not the glints.
- Form: same size, depth and packing as the chosen pair. The colour profile is the same but for the time
  at which it was made.

### How to make the file again

From this folder, with the two masters of parts 1 and 8 in their places. Each step refuses what is not
as it should be.

1. `python -B mix-whole.py <one-exposure master.tiff> mixed-TRIAL-1`, the first mix, for its pieces.
2. `pieces.py`, then `judge-sheets.py <mix> <out> small`: which small pieces hold no core.
3. `judged.py mixed-TRIAL-1 mixed-TRIAL-1/judged`: one piece goes back, 3234,3846. Kept as `gone.npy`,
   sha256 `80506ca6…`.
4. `python -B mix-whole.py <one-exposure master.tiff> mixed-final mixed-TRIAL-1/judged final`. It takes
   the 41 discs and the one moved edge from `hand.py`.
5. `finish-trial.py mixed-final <out.tif>`: what does `remake` ask? Look at its sheets.
6. `answers.py answers.json`, then `finish-trial.py mixed-final <out.tif> answers.json`.
7. `same-mix.py` and `final-checks.py`.

Steps 1 to 3 may be left out while `mixed-TRIAL-1/judged` is there. Today's `hand.py` gives step 1 the
discs too; the piece that goes back does not touch them. ARGUED, for that way was not run again.

### What stays open

- The independent reader has not seen the two mends.
- A second line of the same kind, 28 px long, at 5071,5506. The reader found it. It was left, for
  nothing
  else was to change.
- The reader's two small marks, a pale violet edge at 2655,4417 and a violet spot at 3299,3819, stay.
- The long side bands and the blue band have no single shot. Whether they are truer is not shown.
- 7 of the 109 cells are farther from the shot than the chosen picture. The reader cleared 4 of the 12
  that are farther than the cure, and not the others.
- The switches of both merges are neither cleared nor timed. This is one photograph's recipe.

## Not shown

- Whether the new picture is truer outside the windows. No single shot was laid beside it there.
- 107 of the small pieces were not looked at.
- Three windows chose the numbers and were then used to judge them.
- Two blind readers so far: the review's, on a stand-in and chosen places, and that of part 12. No
  timing.
- The owner's look.

## Written by hand that a call should have done

1. Mixing two masters by a mask, in strips, with a record of both (`mix-whole.py`). No call does it.
2. The mask itself: "where is a glint smeared in one merge and whole in the other" (`mask.py`).
3. Holding a whole master against a window's own fold: same light, same place (`pair.py`, `lie`).
4. The way from a master's colours to photosites, 1 = clipped (`CAMERA` in `mask.py`).
5. Crops of one shot and several merges in one framing, with a mask's edge drawn (`view.py`).
6. `seam` with glints let in: it had to be fed `glint=1e9`, or it drops over half of such an edge.
7. `stacks.json` for `render.fold` out of another lane's list.
8. The net of 2 px within a mask, by two borrowed scripts (`nets.py`).
9. The record beside a master held against the file and against the switches that were asked for
   (`named`).
10. Which colour of a merge stands at the least of all planes, in one spot (`floor.py`). `drawing`
    says it for a cell, not by colour.
11. A cut of a master or a single shot through a kept finish (`a2.py`).
12. Every piece of a mask on sheets, with its edge (`pieces.py`).
13. A stand-in whole master out of windows (`test-mix.py`).
14. A first look at a new whole master against its record, its windows and the cure's log (`ask.py`).
15. One small kernel between two pictures, fitted here and tested there (`kernel.py`).
16. The kernels of a whole render: its log rounds them and no file keeps them. A render that keeps no
    window should leave them beside its master.
17. "Give a whole render the restoration of another." No switch and no call does it (part 9).
18. Two whole masters held against each other for a shift, at places by lot with a control at each
    (`gate.py`).
19. Which of two folds a master holds, from their difference alone (`nearer.py`).
20. The pieces of a mask judged one by one: sheets, doubts at 3 times, a list of what goes back
    (`judge-sheets.py`, `doubts.py`, `judged.py`, `held-sheet.py`).
21. A search for what one picture has and the other has not: violet px, flat patches, dulled pale scales
    (`spots.py`, `finished-faults.py`).
22. A step at a mask's edge, ring by ring (`edge-step.py`).
23. Two finished files of one frame held against each other: ground, places off the mask, size at
    which it
    shows (`finished.py`, `shows.py`), and crops of both by the merge's address (`finished-view.py`).
24. `judge` with single shots beside finished files that were cut or moved. It refuses a cut file.
25. `remake` asked again on a merge that differs in 9 small discs: the same 30 questions, to be answered
    again. A call could say "the same as on that merge".
26. The edge of a mask moved outwards along a line (`wider` in `hand.py`), and ways to mend one place
    seen side by side before anything is mixed (`mend-view.py`, `mend-try.py`).
27. Two mixes held against each other bit for bit, with the places where they part (`same-mix.py`).
28. The last checks of a finished file against the chosen one (`final-checks.py`), and sheets of three
    panels with plain labels (`final-sheets.py`).
