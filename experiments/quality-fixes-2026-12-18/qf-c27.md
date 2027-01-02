# Candidate 27, stage 1: unset is candidate 26, and masters with the ring and the rule together

> **Status: stage 1 done. With every switch unset two whole stacks give candidate 26's masters. Five masters with the
> glint layer's ring and the coarse-evidence rule with its floor, two of them with the strike rejection as well, are made
> for looking, not for the library. A whole Cyphogastra is stacked under harsh light
> (section 9) and under crossed light (section 10). Nothing is packaged, timed or installed.**

Lane `impl/qf-c27`, from main `d496e6491`, row `quality-fixes-qf-c27-2026-12-24`. No source is changed.
Every picture and number here is from the device fold.

**What the picture gains, against the ring alone.** On the black jewel beetle the fine hairs come back
where there was a flat film, the red and purple crescents under the pits are gone, and one of the flat
green patches is half as bright and smaller. On the green scarab the legs lose their holes and purple
stains, and the gold of the wing cases is almost the same. **What stays.** Several flat green patches of
the beetle, small square outlines round some glints, and two coloured specks on the scarab's ground. **`STREHL_SITE_HITS=reject` takes the specks**
and 59 more like them in the two pictures, and moves no glint (section 7).

## 1. Build

`bash cargo27.sh build-cli build --locked --release --jobs 6 -p strehl-cli --bin strehl`: exit 0, no
error (MEASURED). The program names itself `d496e64911e1`; its hash is `be80bd6730c1b754`. The desktop
and the receiver were not built.

A misspelt value of `STREHL_PYRAMID_COARSE_EVIDENCE`, `STREHL_GLINT_LAYER_RING` or `STREHL_HOT_SITES` is
refused with a plain sentence (MEASURED).

## 2. Unset is candidate 26

`python -B run27.py --go u-scarab u-dragonfly` (MEASURED). Release build against candidate 26's package,
itself a release build.

| Stack | Kind | Master | Candidate 26's |
| --- | --- | --- | --- |
| Green scarab, 182 planes | four-shot | `af2f8af5f5405132` | equal |
| Dragonfly | four-shot, with highlight groups | `754588422a1482eb` | equal |

## 3. The masters

`python -B run27.py --go beetle scarab scarab-hot scarab-hits beetle-hits`.
The same maps as the masters that the two agents used, so their places hold. Restoration as in those. Each has its depth file, log and a line that the
switches are not cleared.

| Animal | Arm, under `G:\strehl-work\qf-c27\masters\` | Switches | Master |
| --- | --- | --- | --- |
| Black jewel beetle | `black-jewel-beetle\ring-floor` | ring, rule with floor | `0adb9f024449e539` |
| Green scarab | `green-scarab\ring-floor` | ring, rule with floor | `1fe001dcd322b175` |
| Green scarab | `green-scarab\ring-floor-hot-sites` | the same and `STREHL_HOT_SITES=stack` | `760d425d5eacd83e` |
| Green scarab | `green-scarab\ring-floor-hits` | ring, rule with floor, `STREHL_SITE_HITS=reject` | `83008e04edfc50a1` |
| Black jewel beetle | `black-jewel-beetle\ring-floor-hits` | ring, rule with floor, `STREHL_SITE_HITS=reject` | `2880e8cc607410f4` |

Ring: `STREHL_GLINT_LAYER_RING=layer`. Rule with floor:
`STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`. Peak working set 16.0 GB at most. Commands, switches
and log lines: `results/runs.json`.

## 4. The black jewel beetle's faults

Places are x, y in the upright picture. `crops/beetle-full-size.jpg` at full size, `crops/beetle-x4.jpg`
at four times; origins and gains are in `crops27.py`. Levels are linear green, or red, in
ten-thousandths (`results/beetle-levels.txt`, MEASURED).

| Fault | Today | Ring alone | Ring and rule with floor |
| --- | --- | --- | --- |
| Flat green patches beside the shield's pits, x 2100 to 2500, y 2700 to 3100 | there | the same | **still there.** Some shrink, one keeps its level (37.5 to 37.4), one is brighter (7.6 to 11.8) |
| The patch near (3800, 3130) | there, 105 | the same | **still there**, smaller and half as bright (56). The skin beside it is unchanged (89) |
| Red and purple crescents under the pits | there, red 19 and 32 | the same | **gone** at the pit measured (red 8 and 9, no longer above green) |
| Toothed dark rims round green glints | there | gone | gone |
| Square glints at (1745, 5280) and (1794, 5325) | there | rounded | rounded |
| Block edges in the green mirror near (2250, 5500) | there | much the same | softer, not gone |

Not asked for, and the largest change: on the skin round the square glints the rule brings back dozens
of fine hairs that today's master and the ring alone show as a flat dark film.

The ring alone does nothing for the patches and the crescents: their levels are today's to the last digit
shown (MEASURED). What the rule alone does for the rims and the squares is not shown; there is no such arm.

## 5. The green scarab: ring alone against ring and rule

The places were found by difference (`diff27.py`, blocks of 32 px at a gain of 2). 5.5 % of the pixels
differ by more than 5 of 255 and 1.1 % by more than 20.

- **Where they differ most** (`crops/scarab-most-different.jpg`, `-x4.jpg`): the legs. The rule fills
  holes in the blue mirror of the hind leg, takes away flat green and grey pieces and purple stains, and
  shows hairs at the edge as hairs. One glint at (3568, 4271) is drawn with a small dark notch that the
  ring alone does not have.
- **At the agent's glint and gold places** (`crops/scarab-agent-places.jpg`, `-x4.jpg`): almost no
  change. A few small dark pixels beside glints are gone. A small square outline by a glint near (3320,
  5460) stays, and so does the pure blue lower edge of the crumb on the head (2862, 1285).

## 6. The two specks on the scarab's ground

The agent gave them as row and column of the upright picture. In the master they are at x 8744, y 5203
and x 3749, y 4704. `crops/scarab-specks-x4.jpg`; peak of the speck's own colour, linear
(`results/specks.txt`, MEASURED):

| Speck | Today | Ring alone | Ring and rule | With the hot-site guards | With `STREHL_SITE_HITS=reject` |
| --- | --- | --- | --- | --- | --- |
| Blue, (8744, 5203) | 0.1308 | 0.1308 | 0.1308 | 0.1308 | 0.0023, the ground |
| Green, (3749, 4704) | 0.1350 | 0.1350 | 0.1349 | 0.1349 | 0.0006, the ground |

**They are not hot sites, and the guards are not at fault.**

- The guards listed 41 sites. The log counts 0 found and left alone, for each of its three reasons. A
  place seen in too few of the eight groups looked at is not counted there.
- No listed site ever lands nearer than 598 px to the blue speck or 322 px to the green one, in any
  plane (`trail.py`, DERIVED from the alignment). An earlier version of this record said 550 and 318: it
  left out that the picture's field of view is scaled to 0.9905. A steady site would also draw a trail
  24 px long or more there, not one point.
- **They are particle strikes, in one shot each, and already known.** The lane [qf-specks](qf-specks.md)
  has both places in its table `tables/pair-scarab.txt`. Its switch `STREHL_SITE_HITS=reject` took them
  from 2,142 to 6 DN and from 2,077 to 33 DN under today's fold. Together with the ring and the rule it
  takes both as well (`crops/green-scarab-two-specks-hits.jpg`).

## 7. What the strike rejection changed

`ring-floor` against `ring-floor-hits`, whole pictures of 60.2 million pixels (`hits27.py`,
`results/hits-*.txt`, MEASURED). A spot is a group of touching pixels that differ by more than 0.001 of
linear light.

| | Green scarab | Black jewel beetle |
| --- | --- | --- |
| Sensor sites repaired, by the log | 132 in 728 frames | 56 in 524 frames |
| Spots changed in the picture | 39 | 22 |
| Pixels that differ by more than 0.001 | 524 | 442 |
| Pixels that differ by more than 0.01 | 85 | 45 |
| Largest change | 0.1346 | 0.0363 |
| Farthest that a spot lies from a repaired site | 2.0 px | 2.4 px |
| Largest change more than 12 px from every spot | 0.0008 | 0.0007 |
| Largest change in any pixel brighter than 0.2 | 0.000004 | 0.00002 |

- **It took strikes, not glints.** Every spot lies on a site that the log names, and the test repairs a
  site only when the other shots of its group are quiet there. No pixel brighter than 0.2 moved
  by more than 0.00002 (`glints27.py`).
- All 61 spots were looked at, before and after (`crops/*-hits-all.jpg`; the five largest of each at four
  times in `crops/*-hits-largest.jpg`). 60 are a lone coloured or white point that goes, with the hairs,
  scales and glints beside it unchanged. The other, on the beetle at (4632, 5874), is a small scale with
  a dark dent from a strike; it is whole again.
- Nine of the beetle's 22 lie on the animal, by eye. Nearly all of the scarab's lie on the ground.
- The five largest, upright places. Scarab: (4704, 5754), (5203, 759), (5766, 7569), (4370, 8282),
  (2128, 957). Beetle: (1548, 8310), (1186, 6640), (6175, 4585), (4071, 5841), (967, 9101).
- Strikes that it left are not counted. The log leaves candidates that sit on a lit background (35 and 38)
  or beside a clipped sample, so a strike on a bright part of the animal can remain.

## 8. What is not shown

- The rule with its floor on the processor's fold. Until then the masters are for looking.
- Any timing. None was taken.
- An arm with all four switches: ring, rule with floor, hot sites, `STREHL_SITE_HITS=reject`. The guards
  and the rejection were each rendered with the ring and the rule, not with each other.
- Whether the ring and the rule harm a place that no difference sheet shows. The sheets are the places
  of largest difference and the places the agents named, not the whole picture.

## 9. The whole Cyphogastra, harsh light

181 planes, 1.6 s base, highlight groups at 0.4 s and 1/15 s on every second plane, 1,452 shots.
`python -B run27.py --go night-installed`, then `night-ring-hits night-ring-floor-hits`. The first arm
solved its own map, as the desktop does; the other two used that map (181 placed, 0 refused). The first
arm ended well, and then the script stopped on its own count of the saved maps; its record was written
afterwards. The capture was not changed (MEASURED): it still holds 1,456 files, all older than the renders.

| Arm, under `masters\cyphogastra-night\` | Switches | Master |
| --- | --- | --- |
| `installed` | none | `cbaa2fc25144627a` |
| `ring-hits` | ring, `STREHL_SITE_HITS=reject` | `2d137871a3c0d4fb` |
| `ring-floor-hits` | the same and the rule with floor | `278be3d6c209d5f3` |

**`ring-floor-hits` is NOT CLEARED: this is a ladder stack.** The check of the rule on the processor's fold
is still owed for stacks with an exposure ladder. **Nothing may be concluded from this arm about the
rule's correctness on ladders.** What is said below is only what the picture shows at the places looked at.

**The picture**, `crops/cyphogastra-night-installed-2400.jpg`: `dev.py` calls `strehl develop` with
exposure +3, highlights -80, whites -40, shadows +20, contrast 20, vibrance 20, the ground key seeded,
2,400 px, output sharpening 0.4. Then it is turned upright and saved as JPEG at quality 95. 0.41 % of
the pixels have one colour at the top and 0.0001 % all three.

**What was looked at.** `crops/cyphogastra-night-full-size.jpg` and `-x4.jpg` (five places), the twelve
places where the arms differ most, ten of them at four times (`night27.py diff`, `at`).

- **`installed` and `ring-hits`: flat film on dark skin beside bright metal.** The skin's grain is
  missing there in patches with visible edges, the worst beside the wing seam at upright (3168, 6575).
  **The grain is in the RAWs.** At five such places the sharpest single plane shows it (`grain.py`,
  `crops/cyphogastra-night-grain.png`: installed, ring-hits, ring-floor-hits, single plane).
- **`ring-floor-hits` shows that grain** at all five. Its fine pattern matches the single plane at 0.85 to
  0.95, against 0.79 to 0.90 for `installed` (MEASURED). 1.7 % of the pixels differ visibly from `ring-hits`
  (more than 5 of 255 at a gain of 4).
- **`ring-hits` against `installed`:** 0.3 % of the pixels differ so. A few edges of large mirrors are
  smoother. The rejection repaired 112 sites in 724 frames.
- **In all three:** the largest mirrors are soft-edged where they meet the pits, and small pure green
  or yellow points sit in the pits. Whether those points are the beetle's is UNVERIFIED.
- **Not a fault:** the round dark disc on the claw joint at upright (5722, 1760). It is sharp in a single
  RAW of plane 42 (`disc.py`).

**Plane 167** (lens 25,130). Its base group passed the gate, so it was **not** rebuilt. The log places its
shots at (0.04, -0.85), (1.15, -0.43) and (1.13, 0.54). The engine took them as the four positions (0, 0),
(0, -1), (1, 0), (1, 1), which still cover every colour, and corrected the rest, up to 0.46 photosite, to
first order. "0 rebuilt" is the log's own count. No cell of the depth map is in focus past plane 164, so it
adds no sharp detail (MEASURED). Plane 180 has the largest rest, 0.48, and lies past it too.

**The five demoted groups at 1/15 s** are planes 1, 5, 9 (too little structure), 13 and 19 (pairs apart by
0.23 photosite), by `strehl pixel-shift --all-groups` (`results/night-groups.txt`). **The render's log does
not name them.** It says "181 whole, up to 2 rungs". The code reads a shorter rung's group and drops the
verdict (`merge_ladder` in `highlight-fusion.rs`). By the code each is rebuilt from measured positions, or
used as its first shot if that fails (DERIVED). 0.009 % of the depth map's cells are in focus in the first
20 planes, so little can show. **Owed: one log line for a demoted rung.**

## 10. The Cyphogastra under crossed light

Pass X: the same 181 lens places as section 9, crossed polarisers, 5 s, f/8, ISO 100, four shots a plane, no
highlight groups. `python -B run27.py --go crossed-installed crossed-ring-floor-hits`. The first arm solved
its own map; the second used it.

| Arm, under `masters\cyphogastra-crossed\` | Switches | Master | Peak working set | Least memory available |
| --- | --- | --- | --- | --- |
| `installed` | none | `b153522e47ea7c5d` | 11.0 GB | 27.8 GB |
| `ring-floor-hits` | ring, rule with floor, `STREHL_SITE_HITS=reject` | `09a97cf970627eec` | 9.2 GB | 31.8 GB |

The log of both: 181 planes placed, 0 refused; 181 of 181 groups assembled from four shots, 0 rebuilt, 0
folded as one shot. The capture was not changed. There is no exposure ladder here. The rule's check on the
processor's fold is still owed, so the second arm stays for looking.

**Framing.** Against the harsh master the crossed one lies 0.8 px left and 5.8 px up in the master's axes, 464 ppm
smaller, turned by 0.004 degrees (95 places, rest 0.17 px, `crossed27.py register`, MEASURED).
The size comes from the engine: it scaled the two fields of view to 0.9896 and 0.9901. The pictures below are
put on the harsh framing by that measure, and the sheet's crops too, to a whole pixel.

**The bar**, `crops/cyphogastra-crossed-bar-2400.jpg`: Strehl's own Develop by the recipe of section 9,
unchanged. Crossed light is brighter in the eyes and foot pads, so at that recipe they burn: 0.31 % of the
pixels are white in all colours, against 0.0001 % under harsh light. `crops/cyphogastra-crossed-lower-2400.jpg` is
the same recipe with exposure +1.3 instead of +3: 0.01 %, and the eyes keep their yellow.

**Harsh beside crossed**, `installed` both, full size (`crops/cyphogastra-harsh-crossed.jpg`):

- **Pits of the right wing case:** the burnt white and yellow rims become blue and violet with their relief.
- **Dark skin beside bright metal:** the flat film beside the seam is almost gone and the grain shows.
- **Shield:** the white mirror keeps its colour and its pits. Dust stands out more.
- **Right middle claw:** the place given, (3,900, 5,900), is it when read as master x, y. **Under crossed light
  the hook is there**, whole and sharp, in the stack and in single planes 80 to 86 counted from 0
  (`crops/cyphogastra-crossed-claw.png`). Under harsh light the joint is as sharp in the stack as in the single
  planes, but only scattered points of the upper hook are lit, and the stack adds two soft blobs beside it that
  the single planes looked at do not show (`crops/cyphogastra-harsh-claw.png`). Fainter blobs stay under
  crossed light.

**`ring-floor-hits` against `installed`:** 0.32 % of the pixels differ visibly. At six of the places of largest
difference (`crops/cyphogastra-crossed-arms-x4.jpg`) it is better or equal: grain in two flat patches, a hair no
longer cut off by a flat piece, specks gone from the ground. The rejection repaired 426 sites in 724 frames,
against 112 under harsh light with 1.6 s.

**Faults in both arms**

- **Black flecks in the dark blue of the wing cases. They are the seeded ground key, not the stack**
  (`crops/cyphogastra-crossed-key.png`: with the key, without it, harsh). The key turns 0.82 % of the
  animal black here and none of it under harsh light (`key27.py`, MEASURED). This skin is as dark as the ground. A
  Keep area over the animal should cure it (ARGUED).
- **A grey glow on the ground at the right**, near upright (6000, 4280). It is light, not a merge fault: about 17 DN
  against 7 on the left, in the first, middle and last plane (MEASURED). The key does not take it out.

## 11. Stage 2: main as it stands at the start of 2027, for an install

Branch `impl/qf-c27b`, from main `fbb5481f0`. Sections 1 to 10 were made on an older main. Its crates have
changed in 254 files since, so nothing of section 2 carries over, and every proof is made again.

New in this candidate, besides what main holds:

- **`strehl serves`** prints what the program can be asked: its commands with their options, its switches with
  their form and words, the form of a kept window, its build and its commit. `strehl-history --serves` does the
  same for the questions of the history. An older program passes over a switch that it does not know without a
  word, so the toolbox must ask before it trusts an installed one.
- **The package has the history's program**, `strehl-history.exe`, beside `strehl-cli.exe`. It reads and
  writes files and opens no port.

Nothing becomes a default.

### 11.1 Pass lines, written before the first run

1. **Tests.** The suites of core, edit, cli and ui, and of the smaller crates, pass. A failure that main has
   by the same name is named.
2. **Unset is candidate 26, device fold.** The package's `strehl-cli.exe` gives candidate 26's masters, whole
   files by SHA-256, on three stacks: the close-up `cc01f466981193a7`, the dragonfly `754588422a1482eb`, the
   green scarab `af2f8af5f5405132`. Every capture folder is unchanged. What can fail it: another hash.
3. **Unset is candidate 26, processor fold.** The same two masters for the dragonfly and the close-up with
   `STREHL_GPU_FOLD=off`, made in the quiet slot.
4. **Exports.** Web and HDR of one finished master with its edits: the same bytes from both command lines.
5. **Desktop.** Without a window it imports the close-up, stacks it by itself and gives `cc01f466981193a7`.
6. **Rule 56.** The catalogue and the run record go 27, 26, 27 and 26, 27, 26 without an error and with the
   same content. Control: a catalogue with another format number is refused and not written. **Added after the
   reviewer's second list, before its own first run:** a photograph edited in 27 (tone, two regions, relief, crop,
   a kept version) opens in 26 with the same development and the same exported pixels, is edited there, and comes
   back to 27 so; 27's first version can be taken back. Control: the comparison sees what 26 changed.
7. **Rule 51, every switch unset, candidate 26 against 27**, in one quiet slot of at most 90 minutes. Device
   renders (first and later) and exports: means of three within 1 % are no cost; over that it is a cost only if
   27 is slower by more than two standard errors. Processor fold, both passes: the dragonfly in the order 26,
   27, 27, 26; the means within 1 % close it, 27 slower by more than 1 % in both pairs is a cost, and anything
   else is drift and is said as such. One pair of the close-up, if the slot has room, closes nothing by itself.
   Peak memory: 27 within 2 % of 26. Smoothness: `check-smoothness.py compare` on the medians of three.
   **Cells with a switch on are not run.** An install whose new features are all off does not owe them. They
   stay owed before any of these becomes a default or a control.
8. **A capture folder that holds a folder `recipe`**: the three steps `receiver`, `desktop` and `newest` of
   `experiments/agent-toolbox-build/stack-recipe/trial.py` hold, every line.
9. **The installer** on a made place: every line of `qf-c27/install-trial.py` holds.

### 11.2 Results

**The package is c27b, `desktop-29727d1aa5c4b35a`, from commit `371a1b5b8`.** Its receipt's 10 files match
(MEASURED). First 16 of the SHA-256: `strehl-cli.exe` `3e191febfa7c1a5d`, `Strehl.exe` `8c6b63c3ffd74dc9`,
`strehl-history.exe` `2447c6949a2c0459`.

It was built twice. The first, `desktop-28468dec8a62fd75` from `9008ee109`, lacked two lines of the switch register
(see the suites). What was made with the first one says so below.

**Unset is candidate 26, device fold** (pass line 2, MEASURED). The FIRST package's own `strehl-cli.exe`, one render
each, whole files by SHA-256. Every capture folder is unchanged.

| Stack | Master, first 16 | Equal to candidate 26 |
| --- | --- | --- |
| Close-up | `cc01f466981193a7` | yes |
| Dragonfly | `754588422a1482eb` | yes |
| Green scarab | `af2f8af5f5405132` | yes |

**A capture folder that holds a folder `recipe`** (pass line 8, MEASURED). `trial.py` with a copy of the
first package, made stacks and scratch settings: every line of its steps holds, at the first run.

- **`receiver`**, on a port of this PC alone: it took three journals and a shot into a run that has a recipe.
  Every byte and time of the recipe is as before.
- **`desktop`**, without a window: the same count of shots with a recipe beside them and without. It merged the
  stack without a complaint, and the stack is unchanged.
- **`newest`**: the desktop names the run that is really going on. The control turns it: with the other folder's
  time set to now it is not named, and with the old time it is named again.
- **`render`** and **`compact`**: the same merge with and without a recipe; Compact leaves the recipe's bytes
  and times, and the recipe names the 64 shots that were compacted.
- Each desktop closed when it was asked. The ending by its process number was not needed, so it stays untried.

**The suites** (pass line 1, MEASURED), debug builds, `cargo test --locked --no-fail-fast`:

| Crate | Passed | Failed | Ignored | Exit |
| --- | --- | --- | --- | --- |
| strehl-core, at `9008ee109` | 1,239 | 0 | 13 | 0 |
| strehl-edit, at `9008ee109` | 486 | 0 | 5 | 0 |
| strehl-cli | 908 | 0 | 45 | 0 |
| strehl-ui | 2,254 | 1 | 67 | 101 |
| strehl-gpu | 36 | 0 | 62 | 0 |
| strehl-plugin | 36 | 0 | 0 | 0 |
| strehl-raw-codec | 30 | 0 | 0 | 0 |
| strehl-capture | 309 | 0 | 0 | 0 |
| strehl-raw | 58 | 0 | 4 | 0 |

The tests that read private captures are among the ignored ones. At `9008ee109` the command line's suite had one
failure: the register did not name two words that `serves` brought. Hence `371a1b5b8`, which adds those two lines
and nothing else to the crates.

The one failure of the desktop is main's own, `needs_you_lists_collections_search_and_sort_select_the_right_subjects`.
Subjects without a render take the present day there, and a search for "subject 01" finds "2027-01" too. It fails
in every January and on the first of each month (DERIVED; `crates/strehl-ui` is the same on main).

**Owed to the next candidate:** a fixed day in that test's made library.

`cargo clippy --all-targets -- -D warnings` passes for strehl-edit. For strehl-cli it does not: 42 warnings, in
files that are main's and unchanged here and in experiments that the tests include. None is in a file that this
candidate changed.

**What the package is fit for.** This PC. Its receipt's 10 files match, its source equals the commit and the
notices are there. The sources of the dependencies are not in it, so it is not for handing on (found by the
reviewer).

**What `serves` says and what not.** It gives names, not behaviour. A mend of the engine that brings no new name is
not seen by who asks.

**The way back to candidate 26 has one exception** (by the reviewer's reading). Candidate 26 refuses settings with a
layer in them and would write over them. Layers are off unless somebody allows them. **A photograph whose history
holds a layer made with 27 must not be opened with 26 again.**

**The installer** is `qf-c27/install27.py`, and its trial is `qf-c27/install-trial.py`. Both lie on this branch.

**The first one could leave the PC without a receiver and without a word.** The reviewer held one file of the
install folder from the moment the receiver was stopped. The copy failed, the roll-back tried for a minute and
raised, and the line that starts the receiver was never reached. Ended from outside after the stop, it left a mixed
folder, and the same command again refused. A file that could not be read during the roll-back copy left a partial
copy that blocked the day. All three were measured on made places (MEASURED by the reviewer).

**What it does now.**

- The roll-back copy is made under another name and gets its own only when it is whole. A partial one is never
  counted and never blocks.
- The new files are laid beside the old ones and compared. Only then the receiver is stopped. Each new file takes
  the old one's place at once, by a rename.
- A failure after the stop puts the old files back one by one. What cannot be put back is named. The receiver is
  started whatever happened, by its start script or else by its own old command line.
- The installed program is asked for its version with a limit of 30 s.
- Every ending writes a report. It ends with 0 if it installed, 3 if nothing was changed, 4 if the old Strehl is
  back whole, 5 if a person must look.
- **For an installer that is killed there are two things.** A note beside the install folder says what was under
  way. A second program, started outside the installer's own tree before the stop, waits for the installer's end;
  if the note is still there then, it puts the old files back and starts the receiver. It was chosen over the note
  alone, for nobody would read the note in time: a capture in the night needs the receiver at once. The note is for
  a power cut, which kills both. `heal`, or the same command again, reads it.

**Its trial on a made place** (pass line 9, MEASURED): all 30 lines hold with the package c27b. Candidate 26 was laid in
as the installed Strehl, with a receiver on a port of this PC alone.

1. A dry run changes nothing and names what it would delete.
2. A package that differs from its own receipt is refused. So is the build that is installed already.
3. A program of the install folder that runs holds the install.
4. A package whose program says another build is rolled back, with nothing left over. A file that cannot be read
   while the roll-back copy is made: nothing is changed, and the receiver never stops.
5. A file held from the stop on, through the whole roll-back: the receiver runs, the report names the file and it
   ends with 5. Once the file is free, the second program puts the rest right.
   **Where it is `Strehl.exe` itself,** one receiver runs on. The reviewer had seen nine in a row, for each pass
   stopped the one before. Now it is stopped once at most, and only if nobody else holds the file, no program of the
   install folder runs and no capture is in progress. Each of the first two is tried; the third is the install's
   own look of 10 s, which has no case of its own.
6. The installer killed between stop and start, half of the files changed: the second program starts a receiver,
   with the old files.
7. Both killed: no receiver, and a note. A dry run says so, and `heal` puts it right.
8. The same command again over what a killed one left: it heals first and then installs the 10 files of the receipt.
   It keeps the newest two roll-back folders of four.

The first installer, put through this trial before the case of `Strehl.exe` was added, fails at cases 4 and 5 and
goes no further. The trial also found two faults in the new one, both mended. A file that the older Strehl did not
have, already taken away in an earlier pass, counted as one that could not be put right, and the second program
went on for its 15 minutes. And a note without the second program's number made `heal` wait for ever.

Not tried: a receiver that is taking in shots. That part is candidate 26's, unchanged.
