# One place of a stack, kept and merged again

Lane `tb3-window`, first piece of the bench of toolbox 3 (part two). Base commit `5e227a895`.
**Standing: a provisional prototype.** Nothing here goes to main before the design is accepted, and
names may change. It ships in no package and changes no default. Rule 51 has not been dealt with: **no
figure here is a timing.**

## What it does

`strehl stack ... --keep-window X,Y,W,H[,TURN] --window-store DIR` does the whole render as always, and
beside it keeps one rectangle of the placed planes as the merge takes them. `strehl window KEPT --out
DIR` merges that rectangle again with the engine's own fold, on the card or on the processor, under the
switches given to it and no others. `scripts/bench/` is the Python face: `window`, `fold`; its README is
the manual.

The rectangle is the place asked for with 384 master pixels round it (192 of the merge's), its corner
moved out to a multiple of 256 of the merge's pixels and its side at least 1,800 master pixels, so that
all eight sizes of detail are whole and sit on the whole render's own grid.

## What a window keeps, and where it comes from

| Of the whole render | How it is kept |
| --- | --- |
| Placement, with the cover scale | The planes are kept already placed, so nothing is left to apply. The map and the scale are written beside them for the record |
| Each plane's noise at each size | The numbers measured over the whole picture, a list a plane; and the variance of each pixel |
| What the averaging gate decides | Its thresholds, a few numbers a size, taken from the whole merge. They act only at the last step. The decision itself is made again from the window's own sums |
| The corner | By the rule above; the engine puts it there |
| All eight sizes | By the least side above |
| Pieces and halves; four shots; short exposures | Each plane's piece is written down and folded in the same order, in halves where the whole was. The copy is taken after the shots are joined and the short exposures are blended in |

Form on disk: `window.json`, `planes.bin`, `whole.f32` (the whole render's merge there), `map.txt`. A
kept plane is 16-bit whole numbers and a list of the samples that are not whole (at most 1.7 % of a
colour plane here, MEASURED); the variance is f32. It reads back bit for bit (VERIFIED by a test). The
folder's name is a hash of the program, the files, the map, the rectangle and every switch but nine that
change no sample.

**Where the copy is taken.** On the card: after the gather, the highlight fusion and the variance,
before the hull, the lift and the pyramids (`crates/strehl-gpu/src/window.rs`). On the processor: the
planes just folded. Unasked, there is no room laid out for it, no kernel recorded and no read-back.

## The seven checks, as they came out

Beetle: the black jewel beetle, 131 planes of four shots, dark. Scarab: the green scarab, 182 planes,
bright metal, short exposures blended in. Windows of a place of 800 x 800 master pixels: beetle round
(4768, 3695), scarab round (4600, 4700), upright. All on one build of `4a4f8f8e2`; the engine after it
changed only in line breaks.

| # | Check | Result |
| --- | --- | --- |
| 1 | Unset: base build against this one, release, beetle, master's hash | **PASS** (MEASURED). Both `c4ca359d1c438c9f...`. The finished file's pixels are equal too; its 12 other bytes are the program's stamp. With a window kept the master and the finished file are the same bytes again |
| 2 | Window against the whole render, 384 px or more from a cut edge, 99 % of values | **PASS** (MEASURED). Beetle 3.49 DN (worst 8.1); scarab 0.77 (worst 2.2). Expected 0.03 to 5.1 |
| 3 | Card against processor, the same window | **PASS** (MEASURED). Beetle 0 of 11,725,344 values differ; scarab 0 of 10,821,600 |
| 4 | Each check fails on an input made to fail it | **PASS for the corner, FAIL for the gate** by check 2's own reading (MEASURED, below) |
| 5 | The first question, the beetle's two flat patches | **PASS** (MEASURED, below) |
| 6 | Cost, no timings | Below |
| 7 | Tests, clippy, format | **PASS with one test left out**, and clippy as on main (below) |

### Check 4: what each kept thing is worth

One thing left out on purpose (`--leave-out`, for checks only), the fold on the card, DN:

| Left out | Middle, 99 % (beetle) | On the place, 99 % | Over 1 DN on the place | Worst on the place |
| --- | --- | --- | --- | --- |
| nothing | 3.49 | 0.035, scarab 0.083 | none, none | 0.1, 0.2 |
| corner (two samples cut off) | not read | 32, scarab 156 | 12.8 %, 26.0 % | 2,228, 6,307 |
| two of the eight sizes | 50.5 | 20, scarab 31 | 25.5 %, 26.7 % | 292, 225 |
| each plane's noise | 11.6 | 4.9, scarab 29 | 4.2 %, 8.3 % | 1,960, 4,093 |
| the gate's thresholds | 3.85 | 0.31, scarab 0.17 | 0.52 %, 0.38 % | 35, 55 |
| pieces and halves | 3.49 | 0.035, scarab 0.083 | none, none | 0.1, 0.2 |

**The reading fixed for check 2 (99 % within 5.1 DN) cannot catch a missing gate.** The gate shows only
at the finest size and in one value in two hundred. The second reading, on the place itself with *no
value over 1 DN*, catches it on both stacks. It was chosen after the first had failed on the beetle, and
then held on the scarab. Neither catches missing pieces: those serve equal bytes, not a true picture.
The placement cannot be left out, since the planes are kept placed. The middle's column is from build
`80e9e3d00`, whose folds gave the same figures as the final build's wherever both were run.

Check 1's failing input: another lane's master of the same stack with two switches on has another hash
(`0adb9f024449e539...`). Check 3's: on the place, card against processor 0 of 1,920,000 values differ;
against the processor without halves 1,132,758 do, by at most 0.03 DN.

### Check 5: the first question

The pit-floor lane had asked which plane wins on two flat patches, and what the haze rule
(`STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast`) changes there. P1 is (4950, 3580), P2 (4587, 3810),
48 pixels a side. `beetle.py` and `winner.py`, MEASURED:

| | P1 | that lane | P2 | that lane |
| --- | --- | --- | --- | --- |
| Right plane, found again from the kept planes | 83 | 83 | 95 | 95 |
| Grain kept, as rendered | 0.379 | 0.38 | 0.627 | 0.63 |
| Grain kept, haze rule on | 0.477 | 0.49 | 0.687 | 0.69 |
| Plane with most weight, finest size | 84 | 84 | 96 | 96 |
| Plane with most weight, second size | 47 | 47 | 96 | 95 |
| Same winner as the card's in the whole render, two finest sizes | 0.998, 1.000 | | 0.998, 1.000 | |

The last row reads the winners that lane copied out of a whole render on the card, sample by sample; the
kept window names them on the processor. Over all the samples both hold it is 0.997 and 0.991, and about
four in five of the others lie within 16 samples of the edge of what both hold; why there is UNVERIFIED.
**How independent this is:** the merge's arithmetic is (theirs is a replay in Python, this is the
engine), and so are the kept planes. The lane's code had been read here and its figures were known; its
measure of grain was written again to compare like with like. It is not a blind test. **"The plane that
won" has two meanings**, most samples and most weight, and they part where nobody wins clearly: at P1's
second size plane 41 or 44 wins most samples and 47 has most weight, at a median share of 0.37. `winner`
is one answer a sample; how to sum it over a patch is the reader's choice, to be named.

### Check 6: what it costs

MEASURED, one run each, the owner's other programs at work. **No timings.** "Load" is the whole PC's.

| | Beetle, 131 planes | Scarab, 182 planes |
| --- | --- | --- |
| Whole render that also fills | 93 s, load 60 % | 105 s, load 66 % |
| The same without a window | 101 and 121 s, load 63 and 67 % | not run |
| One fold on the card | 2.1 and 8.9 s, of it 1.5 and 8.1 s reading the disk | 11.6 s, 10.7 s reading |
| One fold on the processor | 5.5 s, 1.6 to 1.8 s reading | 7.1 s, 2.2 s reading |
| Peak memory of a fold with its Python, committed | 3.4 GB | 3.4 GB |
| Peak memory of the filling render, committed (working set) | 32.6 GB (15.9) | 33.5 GB (14.8) |
| On disk | 3.7 GB | 4.8 GB |

Without a window the beetle's render committed 32.0 to 32.6 GB, so the filling adds less than two runs
differ by. Under the haze rule the processor folds twice to name winners.

### Check 7

MEASURED, each program run from its crate's folder, `--test-threads 6`:
- `strehl-core`, `strehl-gpu`: 1,222 passed, none failed, 49 ignored. Of the ignored ones the card's
  `fold` (7) and the new `window` (2) were run and passed. New: 4 tests in core, 5 in the command line's
  crate, 2 on the card.
- `strehl-cli`: the 13 tests known to fail on main fail on the base and here, the same 13 names (2 in
  `gatefloor`, 5 in `joint_pupil_bridge`, 6 in `noise_pupil_bridge`).
- `byte-freeze`'s renders are not in this check: stopped on the base, **skipped** here (its other five
  tests pass on both). Check 1 stands in; see the finding below.
- The examples of `strehl-cli` do not compile on main (`StillClipped` in `ui-progress.rs`), so the tests
  were built with `--lib --bins --tests`.
- `cargo clippy --locked -p <crate> --lib --bins --tests --no-deps -- -D warnings`: `strehl-gpu` clean;
  `strehl-core` and `strehl-cli` end with 101 on lines that are not of this lane, none on a line of it.
  `cargo fmt -- --check`: 412 places on main's lines, none on this lane's. Both by line number.

**A finding for every lane: the full `strehl-cli` test suite starts whole processor folds.** Its
`byte-freeze` test renders stacks of 20 frames, twice a row, from the owner's capture library, unless
`STREHL_CAPTURES` and `STREHL_FOURSHOT_CAPTURES` point at an empty place. This lane started it unread
and stopped it in the fifth row. The one capture folder it opened was looked at by time: no file created
or changed. Its output goes to TEMP, and so do folders the ordinary tests leave behind, so TEMP should
point into the lane's folder. Extra, not part of check 7: the program it started was this lane's build,
and the four finished rows, two of them pyramid folds, held their recorded hashes.

## Stages

Out by a switch main already has (`--without`): the gate; the clamp to the planes' range; the lift of
each colour's four sites; evidence pooled over the finer sizes; the haze rule; each plane's own noise.
`--set` takes fifteen switches in all, and says why it refuses another.

Not covered: the glint layer, the restoration, the colour smoothing and the tone, which come after the
merge; strike and hot-site rejection, the joining of the four shots and the blending of the short
exposures, which come before the copy. Those are in the kept planes as the render made them: another
setting needs another fill.

## What does not work, or was not tried

- **The winner on the card**: refused with the reason. The processor names it.
- **`window` cannot tell which way is up.** It takes `turn`, 1 for the rig's camera. The address was
  tried on a mark (`mark.py`, a streak at (5016, 3554) on the beetle): master and window show it at the
  same pixel; one pixel off fits worse (0.9894 against 0.9815).
- An address belongs to the full-size master, not to a picture cropped or scaled on export. A new build
  makes every kept window stale (rule 52).
- `--pyramid-select`, `--pyramid-base`, temporal energy, region repair and `STREHL_FUSION` refuse a fill
  or a fold.
- Stacks of single shots: only the made stack of the tests. A crop of the cover: UNVERIFIED.

## What the pit-floor lane must change to attach

Its `fold-dump.rs` copies the same planes at the same line of `record_fold` and more besides. In order:
1. `add_dump`'s rectangles, `dump_planes`, the two `STREHL_FOLD_DUMP*` names and `planes.npy` go:
   `Layout::add_window`, `Recorder::window` and `GpuFold::read_window` do that part.
2. `dump_level` stays where it is, after each `rec.accum` and before `rec.relative_add`. In a window's
   fold the whole level is the window, so its rectangle is the level.
3. `dump_frame` must also be called where the planes come from the host (`GpuFold::add_frame`): a window
   is folded that way, and the lane's copy runs only where the card prepares the planes.
4. `took` then gives the winner on the card, and `Folded::write` has the place for it. `dump_finish` is
   not needed.
5. In its Python, `Window.raw(j)` becomes `bench.Window(...)._read(j)`: the same 12 planes and the
   variance, h x w. `fr`'s beta is `about['frames'][j]['beta']`; its power by size is not kept and has
   to come from the fold.

## To run it again

```
strehl stack <stack> --merge pyramid --srgb --out o.tiff --keep-window 4368,3295,800,800,1 --window-store <dir>
strehl window <kept> --as-filled --on both --winner --out <dir>
python -B checks.py <kept> <program> whole|both|leave|direct
python -B beetle.py <kept> <program>
python -B winner.py <kept> <program> <the pit-floor lane's window folder> <scratch>
python -B mark.py <kept> <master.tiff> <out.png>
```

Renders ran under the switches in `scripts/bench/__init__.py` (`RENDER`, `PACE`), each with its own copy
of the warp map and nothing written beside the captures (beetle: the capture's list of files, sizes and
dates was the same after as before; scarab: no such list was taken for this fill, and the newest file
and the folder itself date from the capture).
