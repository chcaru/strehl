# Review of qf-joinblack: black and one-coloured pixels beside clipped glints

**Verdict: yes, fit to merge behind its off switch. The last build is the right one of the two.**
The mend does what it is for, and I could not make it harm a real light in a single plane. It is not
ready to be a default. Three things would sink it there:

1. **The hottest points of some glints get darker in the fold.** 64 of my 311 glints lose more than a
   tenth of their top: 0.55 of the sharp plane's today, 0.29 with the mend (middle values). Outlines
   are much better, cores are not. Whether the glint layer gives the cores back is unknown.
2. **Line A cannot fail the mend, and it does not see what is left.** The mend holds a value between
   four samples; line A asks whether it lies between sixteen that hold those four. Where another colour
   is clipped the mend still writes the shorter exposure's noise into a colour that the long one holds.
3. **No timing and no whole render exist.**

2026-12-25. Reviewed: `impl/qf-joinblack` at `fc5af7c4c`, with its program built at `3f1317cab` (it
names that commit; no crate file changed after it). Labels: MEASURED (I ran it), VERIFIED (I repeated
a claim), READ, DERIVED, ARGUED. Scripts and logs are in [`qf-joinblack/`](qf-joinblack/). All numpy
figures come from `mine.py`, my own writing of the join from the engine's source. It gives the engine's
planes within 0.01 DN at 99.7 to 99.99 % of the sites and nowhere more than 1 % and 2 DN off, today and
with the mend.

## 1. The cause: right in the main, but one rival was not ruled out (MEASURED, `cause.py`, `faults.py`)

Four of the ten tabled pixels, from the raw samples by hand: my sums give the table's figures. The
shorter exposure is taken whole (weight 1) at dark sites the long one holds. That part is shown.

**The resampler's negative lobes are a cause of their own.** The lane left them out while the noise
stayed in, and the noise alone makes as many faults. So its test could not show their share. I put the
long exposure's own light, without noise or steps, in the shorter one's place:

| Faults under, over | scarab, plane 126 | scarab, plane 95 | beetle, plane 99 |
| --- | --- | --- | --- |
| as it is | 111, 30 | 217, 39 | 30, 16 |
| clean light, the engine's pull | **34, 0** | **109, 0** | 30, 0 |
| clean light, a pull without negative lobes | 0, 0 | 0, 0 | 30, 0 |
| clean light, whole steps only | 36, 0 | 124, 0 | 31, 0 |
| clean light, read noise only | 75, 24 | 215, 39 | 29, 0 |
| all three put back | 138, 16 | 220, 32 | 36, 0 |

- The shorter exposure holds the glint's true height, so its lobes dig deeper than the long one's. This
  is a third to a half of the black on the scarab. One of the lane's own ten, the green one at 66,81, is
  of this kind: samples of 2 to 47 steps, a pull of -1.7.
- The steps of 81 DN do almost nothing. The read noise does the rest.
- The shifts of the four shots are ruled out: the lane's figures stand.
- **The beetle's box is another case.** All 30 "under" lie in bright light (4,000 to 14,000 DN) with
  another colour at the clip. The ratio there is 19.6, and the shorter exposure is borrowed from the
  plane before it. The two exposures disagree; it is not noise.
- The 5 and 13 faults of the long exposure alone are its own negative lobes: a pull without them has
  none at those sites.

The mend's hold between the four samples cures both causes, so the wrong emphasis costs nothing.

## 2. The code (READ)

- **Rules kept.** It uses no noise model at all, so it makes no private one. Storage is u16, sums are
  f32. On the card nothing is listed, sorted or uploaded per site: 16 numbers a frame.
- **Switch off:** the same dispatches; one more test of a flag in the shader. Not timed.
- **On the processor** it keeps the bright tiles a second time as f32: about 7 % of the scarab's plane,
  0.05 GB (DERIVED, `rest.py`). Made on the thread that plans the frame. Say so in the timings.
- **Register: right.** The two switch files are alike, `test-shelf.py` says OK, `check-defaults.py`
  ends with exit 1 on this branch and on main, both for one other switch. `control` fits while it is
  off; if it is ever proposed as a default it must become `quality`.
- **It acts where no clipped sample is near.** 37 % of the values it changes on the scarab's plane lie
  further than 4 px from any clipped sample, beside light over three quarters of the range. That is
  today's own reach, and the mend is better there too. The header of `highlight-edge.rs` says only
  "beside a clipped glint". The record says it in line C; the switch's text should too.
- The frame's refused group and the colour preview blend as off: as the text says.

## 3. Bytes (VERIFIED on a harder stack, `madestack.py`)

My made stack: 12 planes, 60 glints of six colours, shots with their own shifts and gains, a shorter
exposure 0.38 px away at 1/80, and glints that clip that too (the lift path ran on 7 planes).

- Unset against main's program: the same master bytes, on the card and on the processor. `off` too.
- `long`, card against processor: the same bytes, 0 of 983,040 values apart.
- Must fail, and do: `long` against unset, 805,062 values apart; one code of one shot changed by 40.

## 4. The last build or the one before: the last (MEASURED, `builds.py`, `left64.py`, `faint.py`)

| Five places | line A over | beside bright, unclipped ones over | off the long light by over 4 noises |
| --- | --- | --- | --- |
| today | 218 (and 763 under) | 173 | 12,685 of 23,267 |
| the last build | 3 | 11 | 3,942 |
| the one before | 0 | 0 | 3,924 |
| a bound at 15,360, the white level in the files | **17** | 3 | 4,034 |

- What is left over is small: by a near stand-in for the lane's rule 169 sites on the whole plane,
  6 % too bright in the middle, 21 % at nineteen in twenty. Single pixels at glint rims. At one place
  with three of them I see no difference between the builds, at 4x, shown bright and dark
  ([leftseen.png](qf-joinblack/leftseen.png): long alone, today, last, before).
- The build before cuts a peak down to the clip on any camera that clips under the container's top.
  That loses a whole glint, against 64 pixels a little too bright. On made glints just over the clip it
  already loses 0.1 to 0.3 points more of the top.
- **The bound "at the camera's own white level" is no way out here.** The files say 15,360, but real
  samples run on to 16,383 (8 to 273 photosites a place). A bound at 15,360 leaves more faults. At the
  real clip it is the build before. Take it off the list of what is owed.

## 5. Faint and one-coloured glints: no real light is lost (MEASURED, `faint.py`)

- **The 132 blue peaks:** at all 132 the long exposure holds the blue everywhere, far from its clip. Its
  tops are 1,486 DN in the mean, the mend's 1,540, today's 1,828. Today's peak was noise. The 13 red
  ones the same: 8,112, 8,070, 8,408.
- **Made glints of one colour**, 60 a row, 1.5 to 3 times the clip, noise from the injected model: tops
  off the truth by -3.4 (blue), -3.3 (red) and -2.7 % (green) with today and with the mend alike. The
  light summed is 0.1 to 0.5 % over the truth today and 1.8 to 2.1 % with the mend: small and new.
  Between 1.02 and 1.5 times the clip the mend's top is 0 to 0.3 points lower.
- **What stays.** In the other two colours of those glints the error is 90 to 102 DN today, 51 to 60
  with the mend and 21 to 24 in the long exposure. On the real plane 39 % of the glints whose blue the
  long exposure holds still have a blue top over 1.1 times its own (today 42 %).

**Where that comes from, and a way that I tried** (`blindspot.py`, `builds.py`, `fringe.py`). The
brightest of the four photosites is taken over all colours. A blue sample of 700 DN is thrown away
since the green beside it is clipped. The long exposure reads true there: 0.993 to 0.995 of it is what
the shorter one sums to. With each colour's own clip 41 of 23,267 sites are off by over 4 noises, not
3,942. **But it is not free:** where the shorter exposure lies 0.5 px out of place, white glints get
coloured rims, 0.20 of the light against the mend's 0.07 (0.07 for both where it lies right; made
glints of 1.5 to 3 times the clip). The lane's rule is the safe one. The other is a question for a
second round, not a repair.

## 6. The rim on the beetle: the long exposure is the truth (MEASURED, `rim.py`)

- Not the bias of clamped noise: the shorter exposure without floor or steps reads the same 6 to 7 %
  more from 2.5 to 9 px out, at light of 3,000 to 9,000 DN, where a floor does nothing.
- Not light that the mend takes away: the shorter exposure of plane 99 is plane 98's. It fits the long
  one only when moved by 0.5 to 0.8 px and blurred by about 1.5 px. It is another focus. On the scarab's
  plane 126, which has its own, the two agree within 1 % from 1.5 to 4.5 px.
- So the record's "difference in place or in level" is right, and its cause is the borrowing.

## 7. Line C (VERIFIED, `linec.py`)

- The author is right that it was a poor line. It fails on what the mend should do, and two of its three
  failing inputs do not fail it.
- "Further than 4 px from any bright sample": 178,519,898 of 178,519,898 values keep their bits. True,
  but by the way the code is built: the mend is asked only inside that window. The same holds of line E.
- **The right line:** where a site is changed and the long exposure holds its colour in all sixteen
  samples, the value lies within 4 noises of the long pull at 99 % of the sites. Today: 45 %. The mend:
  **83 %, a miss.** By each colour's own clip: 99.8 %. Its failing input is today's plane.

## 8. The picture, on the mended window (MEASURED, `blind.py`, `glints.py`, `shape.py`, `rest.py`)

Plane 126 of the mended window is the strips' own, bit for bit. The folds are the lane's; I did not
fold again. **Blind, 28 places picked by a rule, answers written before the key:**

| | mend better | today better | the same |
| --- | --- | --- | --- |
| glints (12 at random) | 9 | 1 | 2 |
| hairs and lines beside glints (6) | 6 | 0 | 0 |
| pits (6) | 6 | 0 | 0 |
| flat skin (4) | 0 | 0 | 4 |

- Sheets: `blind-0`, `-1`, `-3`, `-4`, `-5` (sharp plane, A, B; 80 px at 4x). The hair across the rim
  glint at 4629,5216 is whole with the mend and cut today: [rims.png](qf-joinblack/rims.png), last row.
- **My display was bright, so it showed outlines and hid cores.** Shown dark
  ([tops.png](qf-joinblack/tops.png), left half), the mend's fold loses the hot point of some glints
  that today's keeps: 4263,5029 falls from 87,419 to 25,016 DN, the sharp plane has 103,557. 64 of 311
  get dimmer by over 10 %, 90 brighter. 123 come nearer to the sharp top, 84 go further from it.
- **Dark specks, my count** (under 0.4 of the least of the four next px, those over 500 DN; red, green,
  blue): today 49, 53, 10; the mend 51, 60, 3. By this stricter count they do **not** fall. Bright ones
  fall: 5, 13, 10 to 2, 4, 5. The lane's count (under a quarter of the 5 x 5 median) falls by two
  thirds because it takes in the broad torn patches. Those do go.
- **The small dark rims** at 4484,5320 and 4500,4720 are in both folds, one px wide, inside the glint's
  edge. ARGUED: the fold's step from one plane to another. My test for light under every plane found
  none in either fold, but nothing ever made that test fail, so it proves nothing.

## 9. The two other lanes' questions (MEASURED, `glints.py`, `shape.py`, `rest.py`)

Sharp plane: each glint's brightest plane, taken both as today joins it and as the mend does. The
figures are the same within 0.02 either way.

| 311 glints, area over the sharp plane's, 50 and 90 % | today | mend |
| --- | --- | --- |
| over half its **own** top (that review's measure) | 1.65, 11.1 | **2.32**, 7.3 |
| over 3,000 DN | 1.09, 1.52 | 0.89, 0.97 |
| over 8,000 DN | 0.27, 0.85 | 0.51, 0.87 |
| the same px, over 3,000 DN | 0.71 | 0.85 |
| tiles whose fine marks fail, near glints (of 1,697) | 680 | **235** |
| the same elsewhere (of 1,511) | 214 | 213 |

- **"About their true shape" holds for the outline only.** By that lane's own measure the areas get
  worse in the middle, since the tops fall and the measure hangs on the top. The mend does not take the
  place of the glint-shape form.
- **Pits:** dark tiles beside glints that fail: 362 to 194 of 996. Dark tiles elsewhere: 211 to 210 of
  1,388. So the flat discs away from glints are untouched, and beside glints about half of the failing
  tiles go. The pit cure is still needed. 32 tiles are new failures.

## 10. "GPU upload buffer was not re-mapped" (READ)

- `upload_frames` waits for the copy, then looks at a flag that a callback sets. In wgpu 30.0.1
  `Device::poll` first takes the finished callbacks off the list and calls them after it has let its
  locks go. If another thread's poll took the callback, the wait returns at once and the flag is not
  yet set. The author's reading is right.
- **It could stop a render of the installed product.** The error does not mark the device as lost, so
  neither the retry nor the fall back to the processor takes it up. It should be rare on real stacks,
  where a buffer is asked for again long after its copy. I did not measure that.
- 0 of 10 renders on the card hit it here.

## Not checked

The 7 and 105 sites left on the beetle and the dragonfly (their strips are gone, and joins of them were
not allowed); a finished picture with the glint layer and the restoration; the kept window's noise
shares, which are today's; timings; the tests and clippy (nothing was built); a camera other than this.
