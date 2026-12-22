# Review of lane qf-closeupp0: the whole-depth close-up, checked on the PC

**Verdict: SOUND WITH CHANGES.** The lane's main answer stands: a whole-depth close-up exists already,
its alignment holds, and at Web size a night on the rig would not show. The changes:

1. The stop rule must go. It stops night 11's own four-shot stack and the published weevil, and it
   passes a knocked animal whose picture is spoiled.
2. "The gain comes from light" is wrong. It comes from the four sensor positions. 6.2 times the light
   gives 3 to 12 %, four positions 25 to 36 %.
3. The pass line of 1.6 does not test for four shots, and 2.07 against 1.55 is not "a third more detail".
4. "The published file's own recipe" was not used in the pairs: Adaptive is missing from it.
5. A four-shot night is not free of bright specks, as the record suggests.
6. "One component each" is wrong for the survey, and the rotation left open can be closed.

Reviewed: `qf-closeupp0.md` at b9e3bfa12. Worktree branch `impl/qf-review-closeupp0`, base main
3fdd72035. No build, no engine change, no rig. Renders: `strehl-cli.exe` of candidate 23, sha256
`54092a1e55f2...`, build `desktop-86ea3d4578ae6eba`, GPU fold, through `scripts/run.py` and
`batches/r*.txt`, each arm with its own map and cache. Scripts, tables and crops are in
[qf-closeupp0/](qf-closeupp0/); crop origins in `crops/captions.txt`. "I see" means my eye on crops.
Plane px are half-resolution green px, 2 native px each.

**Reproduced (MEASURED).** Candidate 23 makes the survey's master again, byte for byte (sha256
`8bfc410b934c3deb...`): 141 placed, scores 0.334 and 0.561, 4 planes on the prior alone.

## a. What a night would buy

- **Web size: nothing I can see.** (My eye, at the five blind places where both are
  sharp, three of them only in part.)
- **Full-size HDR export, zoomed in: slightly smoother and crisper scales**, and colour in some small
  spots that burn out in one shot. The published picture is far behind both.
- **Large print: first visible at about 70 cm wide, looked at from 30 cm.** Seen from a distance equal to
  its own width, no print of any size shows it.

How the print figure was made (ARGUED). The single shots' signal over noise falls to 10, and their
contrast to 0.91 of four shots, at 0.21 cycles/px (table in c). I take 15 cycles per degree as where a
viewer notices a small loss, so 71 px per degree. The frame is 9,504 px wide, which gives a width of 2.3
times the viewing distance. At the eye's limit of 30 cycles per degree it is 1.2 times: 35 cm wide from
30 cm. The half-size crops (`half-*.png`, 16 made; only `half-snout-scales.png` is kept in the
repository) agree: I see almost nothing there. The restoration also acts on coarser structure (table
below), which could show a little earlier. No print was made.

How night 11 differs from a real night, and which way each pushes:

| Difference | Pushes night 11 | Size |
| --- | --- | --- |
| Lamp fell 31 % during it | too low | small: 6.2 times the light moved the measure by only 3 % on four shots |
| A sixth of the depth, few parts in front of others | too high | not known; no four-shot stack over the whole depth exists |
| Restoration and glint layer, which one shot does not get | too high as "detail" | contrast x 1.30 at 0.11 cycles/px, 1.44 at 0.21, 1.54 at 0.29 (`tables/restored.txt`) |
| Step 17 against 45 | too high | not seen: the survey draws detail like one shot of night 11 at step 34 |

The restoration is mostly sharpening of what is there, so a finish could give part of it to the single
shots, at the price of more noise (ARGUED). It is the largest difference inside Web size's range.

**If a night is run, 1.3 s a shot may do (MEASURED on one slab).** Four shots of 1.3 s reach 97 % of
what four shots of 8 s reach (0.291 against 0.301 cycles/px) and draw the same contrast. That would
save 84 minutes of exposure over 187 planes (DERIVED: 6.7 s, four shots). It was read on the brighter
textured tiles only. Dark parts are not covered.

## b. Blind places

I chose 16 places from the published picture before opening either close-up (commit 31d9af680,
`tables/blind-places.txt`). Both close-ups were then exported with the owner's own saved develop. Night
11 is sharp only on the back and the knee.

- **Back, middle.** Web: the two close-ups look the same. Full size: night 11 is smoother inside each
  scale; the single shots show finer, harsher sparkle. `web-back-mid.png`, `native-back-mid.png`.
- **Knee.** The same at Web and half size. At full size night 11 separates the grains better.
- **Snout scales and eye** (not shown by the lane at this size). Single shots only. Scales and eye facets
  are far better drawn than in the published picture. `half-snout-scales.png`, `web-eye.png`.
- **Dark parts.** Clean in the single shots, with no visible noise at the owner's brightness.
- **Orange and blue rims** a few px wide show on edges at full size in both close-ups. Whole tiles are in
  register to 0.05 px (`tables/fringe.txt`), so it is not a shift of one colour. Not traced.
- **The upper leg changes colour.** At (1250, 3250) the published deep blue is a dull blue-green in the
  close-up. In master light it is 0.85 stops down in red, 1.36 in green and 2.50 in blue. Night 11 reads
  the same balance there, so it is not from single shots (MEASURED). The cause is probably the new
  mounting and light angle on structural colour (ARGUED). The lane does not mention it.
- The foot and the antenna stand elsewhere since the animal was remounted. Pairs there do not show the
  same point.

## c. Detail or light

`scripts/twobytwo.py`, `tables/twobytwo.txt`: night 11's slab, the same 32 planes, one or four shots, 1.3
or 8 s, restoration off, 146 tiles. Signal is read from independent stacks only, so noise cannot add to
it. MEASURED.

| Stack | Contrast at 0.19 / 0.24 / 0.29 | Signal over noise falls to 10 at, cycles/px | The same, all at equal noise |
| --- | --- | --- | --- |
| Four shots of 8 s | 1 / 1 / 1 | 0.301 | 0.309 |
| Four shots of 1.3 s | 1.01 / 1.01 / 1.02 | 0.291 | 0.310 |
| One shot of 8 s (two of them) | 0.97, 0.98 / 0.90, 0.89 / 0.79, 0.77 | 0.236, 0.240 | 0.292, 0.291 |
| One shot of 1.3 s (two of them) | 0.98, 0.99 / 0.90, 0.91 / 0.80, 0.82 | 0.214, 0.214 | 0.293, 0.294 |
| The survey picture, whole depth | 0.95 / 0.87 / 0.79 | 0.208 | 0.291 |

- **It is neither light nor mainly detail.** Four positions remove the false fine texture that one shot
  leaves. More light hardly removes it: the power where no signal is left falls from 11.0 to 8.3 with 6.2
  times the light, and to 2.5 with four 1.3 s shots.
- **As drawn detail the two differ by 6 %** [5, 7] at equal noise. "2.07 against 1.55" invites a reading
  of a third more detail. The lane's equal-light figure of 0.67 assumes that light sets the reading, and
  this table contradicts that.
- **The survey is as good as one shot of night 11.** Whole depth and step 45 cost nothing I can measure.
- Controls: a 0.6 px blur reads as it should (0.58 where 0.56 is due); added noise leaves contrast at 1.00
  and lowers the noise measure from 0.301 to 0.225; wrongly paired tiles read 0.00 to 0.02.
- **How this can be fooled:** the survey comes from another run, so any real difference in the scene lowers
  its contrast figure. Tiles are the sharpest quarter of the lit ones.
- **The line of 1.6** was set from the captures it judges. One 8 s shot a plane would read about 1.76 on
  it (DERIVED, 1.55 x 0.236 / 0.208), so it would pass a capture whose four-shot part had failed.
  Better: contrast against a single member of the same stack at 0.24 and 0.29 cycles/px. Four shots read 1.11 and 1.27
  there; one shot reads 1. That needs its own test on a second subject.
- The lane's 1.55 was read only on tiles that are sharp in night 11, so it speaks for that slab.

## d. Alignment: it stands

`scripts/siftfit.py`, `cmpmap.py`, `aligncontrol.py`; `tables/align-survey.txt`, `align-controls.txt`. My
estimate matches features on the 141 real frames and shares no code with the engine. MEASURED.

| Planes apart | In-focus map against mine, at sharp features, median | Ordinary map |
| --- | --- | --- |
| 1 | 0.05 plane px (90 % under 0.12) | 0.17 |
| 3 | 0.10 | 0.45 |
| 8 | 0.31 | 1.04 |

- By sixth of the depth, neighbours: 0.08, 0.06, 0.05, 0.04, 0.05, 0.07. The ends are not worse where
  anything is in focus. The worst pair, 0.60, starts at 55,837, where nothing is.
- Whole range, middle plane fixed: 1.90 px rms from mine, 4.28 in the last sixth. My own short and long
  spans differ by 4.4 there, so that is my limit as much as the map's. It bends geometry, not sharpness.
- Total scale: mine +0.1028, in-focus +0.1032, ordinary +0.1050 (natural logarithm).
- **Scale is smooth in focus.** A cubic leaves 0.38 px at a corner, at most 1.67 at 62,092.
- **Rotation can be closed.** Pairs 8 to 32 planes apart differ from the engine's zero by 0.5 mrad or
  less. My whole-range sum is -2.6 mrad. The lane's -8 mrad comes from adding up small errors of
  neighbour pairs.
- Controls: planted scale, turn and shift are read back to 0.02 px; one frame moved by 0.5 px reads 0.50.
- **Overstated:** "one component each". The lane's own `tables/placement/svp.txt` gives five for the
  survey: the main one and four lone end planes. Harmless here, since those planes hold nothing sharp.

## e. The silent failure, and why the stop rule must go

**The lane's failing input is confirmed (MEASURED).** The ten-times plant again gives score 0.892, 45
planes on the prior alone and no refusal.

**The rule stops sound captures (MEASURED from the logs, `tables/stoprule-scan.txt`):**

| Sound capture | Planes on the prior alone | In-focus score | Rule |
| --- | --- | --- | --- |
| Night 11, its four-shot stack | 0 | **0.899** | stops |
| The published glitter weevil | **24.1 %** | 0.253 | stops |
| The lane's own thinned runs of that weevil (four) | 24 to 25 % | 0.28 to 0.29 | stops |
| The lane's own 11 and 12 plane parts of night 11 | 0 | 0.615, 0.704 | stops |
| The lane's day 12 survey | 23.2 % | 0.283 | stops |
| Dragonfly, two scarabs | 0 | 0.383 to 0.523 | passes |

So "passes every sound solve here" is contradicted by the lane's own logs. "Score under 0.6 in the first
minutes" would have stopped the very capture the plan copies.

**A second failing input, which the rule passes (MEASURED).** `scripts/knock.py`: the survey's frames,
with the animal moved once, between planes 75 and 76. Truth in the target files; `tables/knock.txt`.

| Knock | Score | On the prior alone | Error at the knock, in-focus map (chosen) | Ordinary map there |
| --- | --- | --- | --- | --- |
| None | 0.334 | 4 | | |
| Move (12, -7) plane px, turn 6 mrad | 0.367 | 4 | **16.0 plane px** | under 0.5 |
| Move (12, -7) | 0.374 | 4 | **11.4** | 0.74 |
| Move (3, -2), turn 1 mrad | 0.363 | 4 | 2.7 | 0.51 |

The engine reports 141 placed and 0 refused. It throws away a map that followed the knock for one that
smoothed it over. In the picture the near and far parts sit 26 native px apart, and scales are doubled
where they meet: `crops/knock/knock.png`, `tables/knock-picture.txt`. For a three-hour capture this
is the likelier accident than a scale change of 234 %.

**Open point for the engine, with these failing inputs.** It should report the largest disagreement of
its two maps from one plane to the next, and the plane. Over the solves on disk (`tables/stepgap.txt`):

| | Largest step between the two maps |
| --- | --- |
| Sound real captures | 0.3 to 1.75 plane px |
| Sound plants | 2.3, 2.5 |
| Knocks | 2.3, 10.8, 15.6 |
| Four times, ten times | 2.75, 6.3 |

A gap over 3 finds the two large knocks and the ten-times plant, and misses the small knock and the
four-times one. It is a figure to print and look at, not a tested limit. The share of in-focus tiles kept
(0.7 % on the ten-times plant, 14 % or more on sound ones) is a second one.

## f. Ground and edges

`scripts/ground.py`, `tables/ground-own.txt`, the owner's develop at matched brightness. MEASURED.

- Open ground is 56.5 % of the frame. Beyond 200 px from the animal 99.97 % is exactly black and 99.99 %
  is under 0.05 nits. Beyond 60 px it is 98.5 and 99.1 %. Counting every px up to the outline, 89 and 91 %.
- The rest is a thin rim: 0.3 to 0.4 nits, mostly within 30 px. It would not be noticed.
- **Worst place:** the notch at the root of the leg, about (930, 3930), a faint green veil up to 0.6
  nits. The published picture is black there. I see it only eight times brighter.
- The dark band of the master (200 to 600 px out) goes below the ground key. It does not show.
- **Depth crossings:** no wide halo in the four places looked at (`crops/edges/crossings.png`).
- The key does not eat the black body more than in the published picture: 26 % of the black snout is
  exactly black against 22 %, 38 against 46 % under 0.05 nits (`tables/darkpart.txt`).

## g. Specks

- **Class confirmed (MEASURED).** On raw frames, dark areas only, 13 one-frame events over 60 DN: 33 [18,
  57] over the 141 frames; over 100 DN 20 [9, 40]. The lane's 16 [3, 48] holds. The strongest is its own:
  frame 107, 632 DN.
- **Night 11's dark frames show them too:** at 8 s 0.72 [0.46, 1.08] a frame over 100 DN, at 1.3 s 0.12
  [0.02, 0.45]. They scale with time, as particle strikes would.
- **A plant in one of four members still reaches the master (MEASURED).** 600 plants, 100 to 2,000 DN;
  `tables/specks-planted-read.txt`. On dark ground, red and blue sites keep about 1 % of the rise a single
  shot gives, but **green sites keep 40 to 47 %**.
- So a night of 748 shots of 8 s would collect about 540 strikes over 100 DN, half on green (DERIVED).
  Each is 15 times fainter against the animal than in the survey, so only the strongest show: perhaps
  twenty, much like the survey (DERIVED from two strikes over 1,000 DN in 32 frames, so very loose).
- **No switch catches them on single shots.** `STREHL_DEFECT` corrects fixed sites from a map and is off by
  default. I read the source and found no test against neighbouring frames (VERIFIED by reading, not run).

## h. Brightness and look

- **The published file has Adaptive in it (MEASURED).** The owner's saved edits reproduce it (median
  difference 0, largest 0.007 PQ). The lane's `recipe-published.json` does not: it is 0.23 stops brighter
  at the median and up to 0.69 between 4 and 16 nits, and 16 % of px differ by over 0.01 PQ
  (`tables/pubdiff.txt`). So the capture was not the only difference in the lane's pairs, and its
  close-ups look a little lighter in the middle tones.
- **0.9 stops stands.** I get 0.91 from the masters, and with it the finished light agrees to 0.04 stops
  at the median and 0.01 on the sums. A tenth of the cells are over 1 stop darker and a tenth over 1 stop
  brighter: lighting, not exposure (`tables/ownlevel.txt`).
- **The owner's develop does not change the comparison** between the two close-ups: my crops use it, and
  the answer is the lane's.
- **Not shown to anyone yet:** the survey with an Adaptive measured on itself in the desktop. I carried
  the published picture's curves over by place on the animal. No heals and no scale bar.
- The lane's night 11 three-ways are close enough in brightness.

## i. Highlight groups on every second plane

Both arms rendered again and the whole frame searched in 32 px tiles (`scripts/rungsearch.py`,
`tables/rungs.txt`; a planted disc is found first). MEASURED.

- 27,023 lit tiles: change over light 0.7 % at the 90th percentile, 6.8 % at the 99th, 22.5 % at most;
  122 tiles over 10 %.
- The twelve worst are bright glints and their close surroundings. I see no fault in either arm:
  `crops/rungs/rungs-worst.png`. Among px over 1.0 one in a hundred is under 0.6 of its value.
- It stands for this slab. The lane's own limits (one subject, one slab, no timing) stay.

## Unverified

- Any four-shot result over the whole depth, and how restoration and glint layer behave at depth crossings.
- The print figure on a real print, and the 750 burnt spots, which I did not count.
- How often a knock like mine happens on this rig, and how the engine behaves with several small ones.
- The red plane of the four-shot arm without restoration sits up to 0.8 px off green in a tenth of the
  tiles (0.44 finished, 0.07 in single shots). Not traced.
- The cause of the leg's colour change and of the orange and blue rims.

## Things to know

- My first pair of exports was too dark: I had left out the white each master carries. Remade; the first
  is not used.
- Some of my decoding ran with 8 workers outside the render lock, and may have held over 4 GB.
- My scratch went over its 30 GB for a time (48 GB).
- One of my scripts left a Python cache file in the lane's worktree
  (`qf-closeupp0/scripts/__pycache__/pairs.cpython-312.pyc`, ignored by Git). I have left it alone.

## Kept on disk

`C:\strehl-scratch\impl\qf-review-closeupp0\`, about 0.2 GB: exports `runs\svpf\own.avif` (the
close-up at the owner's develop), `runs\n11\own.avif`, `runs\pub\`, render logs, solved maps, alignment
reports and the ledger. All masters and capture copies are deleted; `batches/` makes them again.
