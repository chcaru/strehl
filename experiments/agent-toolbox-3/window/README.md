# One place of a stack, kept and merged again

Lane `tb3-window`, first piece of the bench of toolbox 3 (part two). Base commit `5e227a895`.
**Standing: a provisional prototype.** Nothing here goes to main before the design is accepted, and
names may change. It ships in no package and changes no default. Rule 51 has not been dealt with: **no
figure here is a timing.** An independent review (branch `impl/tb3-review-window`, `review.md`) asked
for six changes; they are made, and what it found wrong in this record is corrected below.

## What it does

`strehl stack ... --keep-window X,Y,W,H[,TURN] --window-store DIR` does the whole render as always, and
beside it keeps one rectangle of the placed planes as the merge takes them. `strehl window KEPT --out
DIR` merges that rectangle again with the engine's own fold, on the card or on the processor, under the
switches given to it and no others. `scripts/bench/` is the Python face: `window`, `fold`; its README is
the manual.

The rectangle is the place asked for with 896 master pixels round it (448 of the merge's), its corner
moved out to a multiple of 128 of the merge's pixels, so that all eight sizes of detail sit on the whole
render's own grid.

**How far to trust it.** What is wrong near a cut edge comes from the light beyond the cut, so it
depends on the place. The review, MEASURED on larger windows of the same two stacks: at 384 px it can be
9 DN off, at 768 px 0.9, at 896 px 0.13. This lane first kept 384 px and promised 0.035 DN at 99 %: true
of its own place and luck elsewhere. In the same beetle window the side with 413 DN beyond it was up to
8.1 DN off. `bench.window` now folds each new place once and keeps `w.worst`, the largest distance from
the whole render there.

**It is truer than was claimed.** The review rendered the beetle whole with the haze rule on. The
default window folded under the rule gives the same bits as a window that render filled, and 800 px or
more from the edge it is within 0.03 DN of that render, where the rule itself moves 454 DN at 99 %
(MEASURED by the review). Other switches: UNVERIFIED.

## What a window keeps, and where it comes from

| Of the whole render | How it is kept |
| --- | --- |
| Placement, with the cover scale | The planes are kept already placed, so nothing is left to apply. The map and the scale are written beside them for the record |
| Each plane's noise at each size | The numbers measured over the whole picture, a list a plane; and the variance of each pixel |
| What the averaging gate decides | Its thresholds, a few numbers a size, taken from the whole merge. They act only at the last step. The decision itself is made again from the window's own sums |
| The corner | By the rule above; the engine puts it there |
| All eight sizes | A side is never under 1,800 master pixels |
| Pieces and halves; four shots; short exposures | Each plane's piece is written down and folded in the same order, in halves where the whole was. The copy is taken after the shots are joined and the short exposures are blended in |

Form on disk: `window.json`, `planes.bin`, `whole.f32` (the whole render's merge there), `map.txt`. A
kept plane is 16-bit whole numbers and a list of the samples that are not whole (at most 1.7 % of a
colour plane here, MEASURED); the variance is f32. It reads back bit for bit (VERIFIED by a test). Every
block has its SHA-256 in `window.json`, checked whenever it is read, and the files are flushed to the
disk before the folder gets its name. The folder's name is a hash of the program, the files, the map,
the rectangle and every switch but nine that change no sample.

**Where the copy is taken.** On the card: after the gather, the highlight fusion and the variance,
before the hull, the lift and the pyramids (`crates/strehl-gpu/src/window.rs`). On the processor: the
planes just folded. Unasked, there is no room laid out for it, no kernel recorded and no read-back.

## The six changes, each with a test

| Change | Test | Before | After |
| --- | --- | --- | --- |
| 1. The distance stated; a new place folded once, its worst kept | `scripts/test-bench.py`: a fill keeps its distance; a poor window says so | the face had no such figure | pass |
| 2. This record | | | corrected |
| 3. Border 448 and corner step 128, in merge samples | The made stack, with bright ground that begins short of the cut and runs on past it: no value over 1 DN on the place | 2.35 DN | pass |
| 4. Another build's window refused, unless `--filled-by` names that build; then marked (`same_build`, `filled_by`) and said aloud | `another_builds_window...`; `refuse.py` on the beetle | folded, exit 0, a note | exit 1; named: exit 0, "FOR A LOOK ONLY" |
| 5. A hash for every block, checked by the engine and by Python; files flushed before the name | `a_plane_changed_on_disk...`; `test-bench.py`; `refuse.py`, plane 84 of a copy zeroed | folded, exit 0, up to 11,170 DN off | exit 1, the plane named |
| 6. The estimator and region-only repair refuse `--keep-window` | `tests/keep-window.rs`, with a stack that does not exist | went on to look for the stack | refused first |

MEASURED or VERIFIED by those runs. "Before" is the same test on a build with the change taken out, or
the earlier program. The flush itself has no test: it would need a power cut. The arithmetic is as it
was: the new program and the one before give the same bits for the two kept windows, on card and
processor. Those windows are of the earlier program, their hashes added later, so they were folded "for
a look"; the worst value on the place is 0.12 DN (beetle) and 0.18 (scarab), as before. **The new border
has not been tried on a stack of the rig by this lane**: the ground for it is the review's measurement
and the made stack.

The figures and the seven checks are in [checks.md](checks.md).

## Owed before any package

Not built here; all from the review.

1. The command `window` and the flags `--keep-window`, `--window-store` show in every build's command
   line. They must be hidden, or left out of packages by a Cargo feature.
2. A limit on the rectangle (the whole picture would be some 55 GB) and a look at the free space; dead
   `.part-` folders cleared; a failed keep drops the window with a loud line and finishes the
   photograph. Today a full disk ends the render before its picture is written.
3. The green-pair switch refused for twelve planes, where it does nothing; `STREHL_GPU_FOLD=on` in
   `RENDER`, since `auto` lets a full card send a whole stack to the processor; the log kept on an
   error.
4. A test of two pieces on the card.
5. **Rule 51.** Unset against the base: a typical stack, one with short exposures everywhere, one of
   single shots; both passes; card fold and `STREHL_GPU_FOLD=off`; `STREHL_FOLD_TRACE=1`. Filling: the
   smallest and the largest window allowed against unset, with the copy's, the hashes' and the flush's
   share of the feeding thread, on the slowest disk a store may use. Folding: card, processor, disk cold
   and warm. Committed memory, working set and card memory beside each; the master's bytes on both
   folds.
6. One fill with the new border on each stack, to read its distance on the place itself and near a
   bright cut (`checks.py`), and one whole render under another switch.

## Stages

Out by a switch main already has (`--without`): the gate; the clamp to the planes' range; the lift of
each colour's four sites; evidence pooled over the finer sizes; the haze rule; each plane's own noise.
`--set` takes fifteen switches in all, and says why it refuses another.

Not covered: the glint layer, the restoration, the colour smoothing and the tone, which come after the
merge; strike and hot-site rejection, the joining of the four shots and the blending of the short
exposures, which come before the copy and need another fill for another setting.

## What does not work, or was not tried

- **The winner on the card**: refused with the reason. The processor names it.
- **`window` cannot tell which way is up.** It takes `turn`, 1 for the rig's camera. The address was
  tried on a mark (`mark.py`, a streak at (5016, 3554) on the beetle): master and window show it at the
  same pixel; one pixel off fits worse (0.9894 against 0.9815).
- An address belongs to the full-size master, not to a picture cropped or scaled on export. A new build
  makes every kept window stale (rule 52): folding one is refused unless `--filled-by` names the build
  that filled it, and the result then says it is for a look only.
- `--pyramid-select`, `--pyramid-base`, temporal energy, region repair, `STREHL_FUSION` and the
  estimator refuse a fill or a fold; the estimator and the region-only repair before any frame is
  decoded.
- Stacks of single shots: only the made stack of the tests. A crop of the cover: UNVERIFIED.

## What the pit-floor lane must change to attach

In its `fold-dump.rs`, `add_dump`'s rectangles, `dump_planes`, `dump_finish`, both `STREHL_FOLD_DUMP*`
names and `planes.npy` go: `Layout::add_window`, `Recorder::window` and `GpuFold::read_window` do that
part. `dump_level` stays where it is, its rectangle being the level; `dump_frame` must also be called in
`GpuFold::add_frame`, since a window's planes come from the host. `took` then gives the winner on the
card, and `Folded::write` has the place for it. In its Python, `Window.raw(j)` becomes
`bench.Window(...)._read(j)` and `fr`'s beta `about['frames'][j]['beta']`; its power by size is not
kept.

## To run it again

```
strehl stack <stack> --merge pyramid --srgb --out o.tiff --keep-window 4368,3295,800,800,1 --window-store <dir>
strehl window <kept> --as-filled --on both --winner --out <dir>
python -B checks.py <kept> <program> whole|both|leave|direct
python -B beetle.py <kept> <program>
python -B winner.py <kept> <program> <the pit-floor lane's window folder> <scratch>
python -B mark.py <kept> <master.tiff> <out.png>
python -B refuse.py <kept, of another build> <program> <scratch>
python scripts/test-bench.py
```

Renders ran under `RENDER` and `PACE` of `scripts/bench/__init__.py`, each with its own copy of the warp
map and nothing written beside the captures (beetle: the list of files, sizes and dates was the same
after as before; scarab: no list was taken, and the newest file dates from the capture).
