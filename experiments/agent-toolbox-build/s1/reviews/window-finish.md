# Review: a kept window carried to the finished picture

Read at `701af5dcf`, by a reader who wrote none of it. The program was built anew from that commit, and
main's program from its own source. The scripts and three sheets lie in `window-finish/`. Lengths are
pixels of the upright picture. "DN" is a step of 65,535 on the linear master. "99 %" is the difference
that 99 of 100 values stay under. No whole render of a real stack was run for this review.

## Verdict

1. **The code may merge**, after the mends of words below. No byte of a render changes. The two mends of
   code (4 and 5) are small and can follow.
2. **The two pictures may go to the owner, together**, as "a preview of these places, made from kept
   shots by the engine's own steps". Not as "the finished picture". One column of the dragonfly's sheet
   is wrong: "one sharp shot" at the hair is blurred there. The sheets `scarab-for-a-phone.png` and
   `dragonfly-for-a-phone.png` have the right shot. The dragonfly's picture must stand beside the
   scarab's: the arm that wins on the scarab does its worst harm on the dragonfly.
3. **A picture lane may judge a change of the glint layer with `finish` on the three older windows.** It
   may not call the result a whole render's bits, may not judge smooth ground nearer than 500 px to a
   cut edge when the merge is folded anew, may not judge with `alone=True`, and may not choose a default
   from the scarab alone.

## The ten claims

| Claim | Finding | Label |
| --- | --- | --- |
| 1 W1 | holds, with other words for a merge folded anew | MEASURED |
| 2 kernels recovered | holds | MEASURED, one part ARGUED |
| 3 other arms of the layer | holds | MEASURED |
| 4 arms that change the merge | the haze half is tested now; the rest is bounded | MEASURED, DERIVED |
| 5 W2 | holds, and is weaker than it reads for the subject's level | MEASURED |
| 6 card and processor | holds on the made stack, the scarab and the dragonfly | MEASURED |
| 7 ten places | holds; the ring with radius 8 is first at ten of ten, blind | MEASURED |
| 8 two harms | holds, and there are more harms than two | MEASURED |
| 9 a render's bytes | holds, and also for the photograph's pixels on the card | MEASURED |
| 10 first screen | holds: 45 lines | MEASURED |

### 1. W1 (`w1mine.py card`, `rusttests.py`)

My own made stack: 3072 x 2560, 16 planes, a seed, a colour matrix and a neutral of my own, one
shorter exposure, restoration on. Given the whole render's merge and its own numbers, 0 of 10,728,000
values differ from 256 px on. The deepest difference lies 95 px in. The other device gives the same.

With the merge folded anew, the greatest difference is 0.25 DN from 896 px on. The author's 0.03 is his
stack's figure (repeated: 0.0312), not a bound. From 256 px on it is 12.5 DN at 99 % and 212 at most.

Inputs of my own that must fail, and do, from 256 px on:

| What was wrong | 99 % | greatest |
| --- | --- | --- |
| the restoration's noise gate off | 11.8 | 54 |
| the noise of ISO 200 | 11.5 | 53 |
| the ceilings of the short exposure forgotten | 0 | 3,226,742 |
| one tap of one kernel moved by 0.001 | 2.2 | 53 |
| one light sample one step higher | 0 | 4.4 |

A subject's level a tenth too high changes nothing on my stack. W1 does not guard that number.

### 2. The recovered kernels (`resid.py`)

My 99 % takes the worst colour of a pixel, so it is a little higher than the author's.

| Window | judged half, 99 % | greatest | where the greatest lies |
| --- | --- | --- | --- |
| scarab | 0.017 | 0.14 | nowhere over 1 DN |
| dragonfly | 0.11 | 36.9 | 2706,2831; 2697,2967; 2683,2902; 2792,3637 |
| beetle | 0.058 | 5.06 | on glints of 400,000 to 870,000 DN |

Every value over 1 DN lies on a glint. On the dragonfly those glints are 2.3 to 3.2 million DN. The
miss is about one part in 100,000. No crop there could mislead an eye.

The judged half is not wholly unseen. The starting kernels and the colour matrix were fitted on the
whole window, and the number of rounds was chosen with the judged half's figures in view. There are at
most some hundreds of free numbers against 120,000 samples a colour, so a false good result is not to be
expected (ARGUED; a second fit from the other half was not run).

### 3 and 6. Other arms of the layer, and the two devices (`claim3.py`)

From the whole render's merge and the recovered numbers, against the whole renders' masters, from
256 px on, 99 % / greatest:

| Window | today | ring, radius 4 | layer off |
| --- | --- | --- | --- |
| scarab | 0.009 / 0.20 | 0.010 / 0.25 | 0.012 / 0.38 |
| dragonfly | 0.024 / 36.9 | 0.025 / 48.2 | 0.026 / 56.8 |

Folded anew on the card and on the processor, no value of either window differs, not even at the edge.

### 4. Arms that change the merge (`armc.py`, `armd.py`)

Whole renders with a changed merge do exist. The author did not use them. The window finishes the same
arm under TODAY'S numbers, and the whole render's own master judges it.

| Arm | the arm's own effect, 99 % / greatest | the window's miss, from 256 px | from 500 px |
| --- | --- | --- | --- |
| scarab, haze and ring | 3,745 / 924,683 | 19.3 / 558 | 12.7 / 258 |
| beetle, haze | 2,228 / 148,137 | 17.2 / 475 | 7.1 / 301 |
| beetle, haze and ring | not worked out | 16.6 / 475 | 6.7 / 288 |
| scarab, no change, folded anew | none | 19.7 / 4,767 | 0.98 / 80 |

So the miss is about half a hundredth of what the arm does. It comes from the "delivers" figures of the
three colours, which the haze moves by up to 0.9 %. Radii and cutoffs stay.

* **Pit cure's other half, two reads.** The restoration measures on the first read's half-stacks, in a
  render as in a window. So two reads cannot move its kernels at all. Measured on the window alone, haze
  and pit cure give identical kernels.
* **Pit cure, ring and radius 8.** Predicted miss 27 DN at 99 %, 454 at most. The green light at the ten
  places changes by at most 0.0005 of itself.
* **The join's mend.** Predicted 287 DN at 99 %, 7,759 at most. That is an over-estimate, because the
  small window measures the kernels badly. The green light at the ten places changes by at most 1.1 %,
  at 3960,4561.

None of this can turn claims 7 or 8, whose shares differ by tenths. The one whole render that would
settle the join is the scarab with `STREHL_HIGHLIGHT_EDGE=long` on the card, about 32 GB of commit. It
is not needed for the two pictures.

### 7. The ten places (`blind.py`, `decode.py`, `planes.py`, `judge.py`)

A fresh agent saw twelve sheets: two real shots of my own choice, then the arms in shuffled columns
without names. It was told no claim.

| Place | Its order |
| --- | --- |
| 3889,5698 | ring and 8 > join > pit cure > today |
| 4240,4515 | ring and 8 > pit cure > today = join |
| 3960,4561 | ring and 8 > pit cure > join > today |
| 3835,5157 | ring and 8 > pit cure > join > today |
| 4266,4286 | ring and 8 > pit cure > today > join |
| 4143,4786 | ring and 8 > pit cure > join > today |
| 4100,4904 | ring and 8 > pit cure > today > join |
| 4595,4212 | ring and 8 > pit cure > today > join |
| 4137,4517 | ring and 8 > join > pit cure > today |
| 4263,5029 | ring and 8 > pit cure > join = today |

"Ring and 8" stands for pit cure, ring and radius 8. It was called sure as the first at all ten. The
join's mend is last at 4266,4286, 4100,4904 and 4595,4212, and level with today at 4240,4515.

By measure, against every shot of the window and not one, the same arm is nearest at 10 of 10. The
ground round the glint, the glint left out, is nearest at 8. The glint alone is nearest at 7. One of my
measures is fooled by blur, so I do not lean on it alone.

The shares of light repeat the author's within 0.02 at eight places. At 3960,4561 my own shot gives
0.74, 0.85, 0.99, 0.73. At 4240,4515 my sharpest shot is another one, and the shares say nothing.
"The restoration does not change the order" holds for the shares: before it and after it they differ by
at most 0.06. Only today and the join at 3960,4561 change places, by a hair.

"Pit cure" is two switches, two reads and the haze's evidence. The caption must say so.

### 8. The harms, and those not listed (`fine8.py`, `harms.py`, `harmsheet.py`)

Share of the sharp shot's own fine structure, within 6 px, after the restoration:

| Place | today | ring and 8 | layer off | the shot two planes on |
| --- | --- | --- | --- | --- |
| hair 1820,5552 | 0.36 | 0.27 | 0.77 | 0.69 |
| ridge 3155,4707 | 0.09 | 0.01 | 0.93 | 0.87 |

Along the ridge the ring with radius 8 holds under 0.07 from 12 px above the place to 6 px below it, and
0.32 to 0.43 for 18 px more above. Today's layer is under 0.5 only from 6 px above to 6 below. The blind
judge put layer off first at both, and the ring last at the ridge: "a big flat grey patch with a
straight vertical right edge". At the hair it put the ring before today, less surely.

I then looked over all of the three windows for fine structure that a real shot shows and an arm loses.
Spots of 60 px and more:

| Window and merge | today's layer | ring and radius 8 |
| --- | --- | --- |
| scarab, today's merge | 12 | 6 |
| scarab, pit cure | 4 | 3 |
| beetle, either | 0 | 0 |
| dragonfly, today's merge | 3 | 15 or more |

Harms that no sheet shows (`harms-not-listed.png`):

* **Scarab 4869,4976.** A gold glint, plain in the six shots I looked at, is gone under today's layer
  and more so with the ring and radius 8: greatest green 586 and 578 DN against 3,831 with the layer
  off. The whole renders show the same (586; ring with radius 4: 580; layer off 3,831). It is a fault
  of the layer.
* **Dragonfly 2794,3190.** The dark fold beside a teal glint is real and sharp in the shots. Ring and
  radius 8 smear it away over about 50 px. It holds 0.48 of the fine structure, today 0.75.
* **Dragonfly 2836,2718.** Ring and radius 8 paint a pale round haze of about 20 px beside a glint. No
  shot shows it. The ground there rises from 1,517 to 2,143 DN.
* **Dragonfly 3274,3108.** A small gold glint is lost under both.

Not every spot that the search names is a harm. At 2711,2468 the ring is nearer to the shots than layer
off is. The count is a search, not a score. The arm touches 40 % of the dragonfly's window, today's
layer 11 %.

So on the dragonfly the ring with radius 8 is worse than today's layer, and at more places than two.

### 9. Files and cost (`bytes.py`, `cold.py`, `look.py`)

On my made stack, on both devices, with and without a kept window: master, depth and photograph file are
main's to the byte. A plain render writes no new file. A fill writes `finish.json` (268,852 bytes) and
`finish.sha256` (64 bytes) into the kept window's folder in the store, when the master is done. Nothing
is written under the local application folder. No desktop crate asks for a kept window, so an installed
desktop writes neither file, in a library or elsewhere.

* Rule 51: off, no file and no pixel. The time was not measured, because the PC was not quiet.
* Rule 52: the record carries the key of the window, and that key holds the program's hash.
* Rule 56: a file of its own. A record cut short, one without its SHA and one that is absent are each
  refused by name, and the window still opens and folds.

### The code and the tests

The finish calls the functions of a whole render: the writer of the master, the glint layer, the depth
measurement, and the restoration, whose filter was split out and is shared. I found no changed default,
no volume of aligned frames, no statistic over padding and no private noise estimate.

| Check | Result |
| --- | --- |
| `cargo fmt -p strehl-cli -- --check` | 182 places, none in the lane's files |
| clippy, library, program, both test files | 8 places, none on the lane's lines |
| `pits-whole` | 10 passed; the ignored W1 by hand passed |
| `keep-window` | 2 passed |
| strehl-cli library | 835 passed, the 13 known failures, four times alike |
| `test-bench-finish.py`, `test-bench.py`, `test-shelf.py`, `shelf.py --check` | passed |
| `test-help.py`, with my program and an empty store | 55 passed |
| `test-bench-replay.py`, `test-bench-p1.py`, with my program | 18 and 48 passed, none skipped |

The flaky test did not fail in four runs. Whether main shows it cannot be judged from this. The lane
changed neither the test nor what it tests (ARGUED: a race between tests that share a setting).

## What is wrong

1. **The trusted edge is stated too near for a merge folded anew.** `.edge` and `true_from_border` say
   256 for every finish. That is true with the whole render's merge. With `finish(w)` or
   `finish(w, recipe)` the scarab misses its own master by up to 4,767 DN from 256 px on, 80 from 500
   and 0.9 from 700.
2. **The help page promises too much.** ".light is what a whole render's linear master would hold there"
   has no condition. On the older windows `finish(w)` misses its master at the lane's own places by 23
   DN (scarab), 213 (dragonfly) and 11 (beetle) at most.
3. **An older window does not say whose numbers it uses.** The printed line says "a file handed in".
   That the numbers were recovered by a fit stands only in `.about['measured_from']`. An agent that
   reads only the page could take such a crop for the whole render's bits.
4. **A record that lacks a field is taken in silence.** Without `gains` the answer moves by 28,123 DN,
   without `subject` by 5,394, because the glint layer then stays off. Nothing is said.
5. **"Fill it again" cannot be followed through the bench.** With `finish.json` gone, `window(...)`
   opens the kept window as before, and `finish` refuses again.
6. **The page's memory figure.** It says "the memory of fold". The author measured 6.3 GB private.
7. **The dragonfly's "one sharp shot" is the wrong shot for the hair.** Plane 47 is sharp on the glint.
   The hair is sharp in plane 54.
8. **A second render into a window that is kept already writes `finish.json` anew.** A setting that is
   not in the window's key, such as the exposure of the photograph, is then the last render's. Low.

## Mends, each with a probe that fails today

1. `.edge` of a merge folded anew is 896, or two edges are given. Probe: `finish(w).edge` on a made
   stack is over 256 and `finish(w, light=w.whole).edge` is 256. Today both are 256. A place nearer than
   that must warn, not refuse: the older windows are too small for 896.
2. The sentence of `Gives` and of the README names its two conditions: the whole render's merge, and the
   whole render's own numbers. Probe: `python scripts/bench finish` holds the word "recovered" or
   "within". Today it holds neither.
3. The printed line of a finish names the source inside the file handed in. Probe: the `repr` of
   `finish(w, measured=file)` holds the file's `from`. Today it does not.
4. A record without `gains`, `matrix`, `subject` or `ceiling` is refused by the field's name. `null`
   stays allowed. Probe: take `subject` out of a record and hand it in. Today it finishes.
5. `window` fills anew, or says how, when `finish.json` is missing. Probe: delete the file, open the
   window again, call `finish`. Today it is refused each time.
6. `Costs` says 6.3 GB for a window of the older size. Probe: read the page.
7. The dragonfly's sheet uses plane 54 for the hair, and the caption of every sheet says that "pit cure"
   is two switches. Probe: look at the hair in the column "one sharp shot".
8. The sheet for the dragonfly also shows 2794,3190 and 2836,2718, and the scarab's shows 4869,4976.

## Not judged

The time and the memory of a fill. `look([S, a])` on an opened photograph of the library: not opened
here; the same Develop was used through the program. The join's mend and pit cure against a whole
render of their own.

## Second read: the mends, at `30251c878`

**It may merge.** The program read is the author's, which names itself `30251c878092` without `-dirty`.
Main's is `c4d11aaafd21`.

* **The probes** (`mends_probe.py`, MEASURED). Each failed on `701af5dcf` and passes now. `.edge` is 896
  for a merge folded anew and 256 with the render's own. The printed line gives the file's own words. A
  record without `beyond`, `gains`, `matrix`, `subject` or `ceiling` is refused by the field's name.
  With `finish.json` deleted, the same call of `window` writes it again and `finish` then works. The
  page and the sheets were read: each says what was asked.
* **Mend 1 is right.** 896 is the fold's own edge. A place between 256 and 896 warns and is not
  refused. The figures on the page (0.3, and 23, 213 and 11) are those of this review.
* **The merge in `window.rs`.** `--camera` names the noise for the pit cure, the one-exposure rule and
  the finish. The rule is set once, after the noise is known, and is not set twice. The text equals the
  engine lane's `28f5860b3`.
* **Same bytes** (`mends_bytes.py`, MEASURED). My made stack, 3072 x 2560, main's program against this
  one, card and processor, engine defaults and the owner's fuller settings: master and depth map are the
  same bytes, and no pixel of the photograph differs. Its file differs in the build's name. With one
  shot of the stack changed, 39,177 depth values differ, so that comparison can fail.

Left for later: a refusal for a lost `finish.json` also drops the window's note. Whoever then hands in
`measured=` and opens the window again another day gets a whole render, without having asked for it.
