# Review of the kept window

Lane `tb3-review-window`, base `1fd75c77b`, against the lane's `README.md` here. The lane's built program
(`strehl-m3.exe`, SHA-256 `6aaa06c6...`) was run; no build was made. Kept windows and folds were read with
a reader written for this review. Its scripts are named in the text and lie on the lane's G: folder, `py/`.

## Summary

1. **The tool is true, more so than its record shows.** The default window folded with the haze rule on
   gives the same bits as a window kept by a whole render under that rule. 800 px or more from the edge it
   is within 0.03 DN of that render; the rule itself moves the picture there by 454 DN at 99 %.
2. **The border is too small.** At 384 px from a cut edge a fold can be 9 DN off. The lane's 0.035 DN is
   the luck of its place: another place in the same window, as near to the edge, is up to 8.1 DN off.
3. So the lane's second reading (on the place, no value over 1 DN) is sharp on a good place and a false
   alarm on a bad one. It caught every fault made here that breaks the picture, except an even error
   under 1 DN, which is 12 % of the light in the darkest parts.
4. **A stale or damaged window is folded, not refused.** Another build gets a printed note, which the
   Python face does not show. A plane of zeros is folded in silence.
5. Unset, the bytes are the base's. Memory holds one plane; the size on disk has no limit.
6. **Verdict: fit after the changes listed.** None touches the engine's arithmetic.

## The claims

| # | Claim | Verdict |
| --- | --- | --- |
| 1 | Same master, unset and with a window kept | **Holds**, on one stack, card fold |
| 2 | 3.49 and 0.77 DN in the middle, 0.035 and 0.083 on the place | **Holds with a change**: the numbers are right, the promise drawn from them is not |
| 3 | Card and processor equal | **Holds** |
| 4 | The lane's reading catches what the root's misses | **Holds with a change**: only on a place far enough from a bright cut edge |
| 5 | Agrees with the other lane to two decimals | **Holds with a change**: three figures of four; in the fourth the replay is off, not the window |
| 6 | Cost | **Holds**; the 33.5 GB is old behaviour |
| 7 | Tests | **Holds** as far as its logs go; not run again |

**1. The same bytes.** A filling render of the beetle, its window four times the area of the lane's, gave
master `c4ca359d1c438c9f...`. The base build's own master file and the lane's unset one, hashed again, are
the same. MEASURED, `job.py render r1-keep ... --keep 3968,2944,3264,3392`. The kept planes are the planes
the fold took: fourteen were compared with those the pit-floor lane's hook copied out of a render of its
own build, and of 97,649,552 values none differs (MEASURED, `bits.py`). Both hooks pass. UNVERIFIED on any
stack: a whole render on the processor, single shots, and a fold in more than one piece (both real windows
hold one piece).

**3. Card against processor.** Beetle 0 of 11,725,344 values differ, scarab 0 of 10,821,600, counted again
here bit by bit; with the haze rule on, 0 and 0. MEASURED, `big.py both`.

**5. The other lane's question.** As filled 0.379 and 0.627 against 0.38 and 0.63. Under the haze rule
0.687 against 0.69, and 0.477 against 0.49: **not** equal to two decimals. The whole render under the rule
gives 0.477 and 0.687 (MEASURED, `grain.py`), so the window is right. The lane's table shows both figures.
Why 0.3 and 0.9 % of the winners differ was not looked into: cannot be judged.

**6. The 33.5 GB.** The base build commits 31.9 GB on the beetle (the lane's ledger); two filling renders
here 32.9 and 34.6 GB, working set 15.9 and 16.0. The commit falls from 27 to 16 GB when the fold lets the
card go, with 8.9 GB asked for on the card: most of that step is the driver's backing of card memory
(ARGUED). Rule 53 records 42 GB for a plain render. The 11 GB in the brief is nearer the working set. The
window adds 48 MB on the card for the lane's place, 189 MB for the large one, and one plane in memory.

**7. Tests.** The logs show 993 passed in core, 20 on the card, 779 passed and the same 13 names failed in
the command line's crate. VERIFIED by reading. No test covers a window filled on the card and folded from
disk, several pieces on the card, or a stale or damaged store.

## Claim 2: how far from the edge a fold is true

**Why 3.49 in the middle and 0.035 on the place.** Both are 384 px or more from a cut edge. The error
depends on the light just beyond the cut as well. MEASURED on the beetle, `edge.py`, lying as in the file,
384 to 512 px from the nearest cut edge:

| Nearest cut edge | 99 % | Worst | Mean light in the strip at that side |
| --- | --- | --- | --- |
| left | 6.43 DN | 8.13 | 413 DN |
| bottom, top, right | 0.66, 0.35, 0.07 | 3.34, 0.52, 0.12 | 50, 68, 94 |

The lane's place is 800 px from the bright left side. A place of the same size 384 px from it has 99 % at
4.7 DN, worst 8.1, and 8.5 % of values over 1 DN. On the scarab the worst such place has 1.0 % over 1 DN.
Dark parts suffer most: in the beetle's middle, values under 5 DN are off by 13 % of their light at 99 %.

**What decides it.** DERIVED. The kernel (1 4 6 4 1)/16 widens by a variance of 4^k at each step down.
After seven steps the coarsest size sees a blur of 74 merge samples, and 105 after the way back up, 209 px.
A cut fades like the tail of that curve: 3 % is left at 384 px, 0.1 % at 640. The strict reach is 508
samples (1,016 px), and more for the weights. No window of this size is free of its edge.

**Measured with more border.** Smaller windows were cut from the large one, all holding the place beside
the bright side (`border.py`):

| Border on the bright side | Corner on a multiple of | 99 % | Worst | Over 1 DN |
| --- | --- | --- | --- | --- |
| 384 px, the lane's window | 256 | 3.9 | 8.1 | 5.2 % |
| 640 px | 128 | 0.92 | 2.5 | 0.8 % |
| 768 px | 64 only | 3.3 | 4.3 | 9.4 % |
| 896 px | 256 | 0.18 | 0.46, from the other sides at 384 px | none |
| 1,152 px | 128 | 0.18 | 0.46, the same | none |

Where the cut runs through the brightest light, the worst is 8.8 DN at 384 px, 2.5 at 640, 0.86 at 768,
0.13 at 896 (`curve.py`). The corner rule is real, but 128 merge samples are enough, as seven halvings say.

**What a lane may trust:** 896 px from a cut edge, 0.13 DN at the worst found. At 768 px, 0.9 DN. At 384 px,
9 DN. The picture's own edge does not count. Better than a rule: the store holds the whole render's merge,
so the tool can measure each place's own error when it is filled.

## The test the record lacks: is a switched fold true?

The kept thresholds were measured under the filling render's switches, so another switch might have made
them stale. A second whole render was made under the haze rule. MEASURED, `big.py haze`, 800 px or more
from the edge:

| | 99 % | Worst |
| --- | --- | --- |
| what the rule changes, whole render against whole render | 454 DN | 18,586 |
| the default window folded with the rule, against the render under it | 0.000 | 0.03 |
| the same fold against that render's own window | 0 | 0 |

The two renders kept equal noise lists and thresholds. For the other switches this is UNVERIFIED: a render
without pooling was queued and did not start for want of 40 GB, and one without the lift waited behind it.

## Claim 4: which reading catches what

Faults made on a copy of the beetle's window. MEASURED, `faults.py`. Root: 99 % of the middle within
5.1 DN. Lane: no value over 1 DN on the place; its worst is given.

| Fault | Root | Lane |
| --- | --- | --- |
| none | 3.49, passes | 0.12, passes |
| plane 5, 60 or 130 lost | 3.5 to 4.0, **misses** | 17 to 58, caught |
| plane 84 lost, or shifted by one sample | 8.1, 27, caught | caught |
| plane 60 shifted by one sample | 3.38, **misses** (better than no fault) | 78, caught |
| plane 84 1 % too bright | 4.3, **misses** | 1,471, caught |
| planes 84 and 85 changed over; two noise lists changed over | 3.49, 3.7, **misses** | 15, 157, caught |
| thresholds one size off | 3.8, **misses** | 35, caught |
| `--without` clamp, lift, pooled | 81 to 706, caught | caught |
| planes in reverse order | passes | passes: the picture is the same |
| every plane 0.8 DN too high (`small.py`, added to the fold's result) | not read | 0.92, **misses** |

The lane's reading is good. It is **fooled into passing** by a small even error, which matters in black
ground and pits, and **fooled into failing** by a good window with a bright cut nearby. The root's reading
is fooled into passing by anything rarer than one value in a hundred or smaller than the edge's own error,
and should be dropped. With 896 px of border the lane's can be tighter: 0.2 DN.

## The code

`window.rs` is `crates/strehl-cli/src/merge_cmd/window.rs`; lines are of `1fd75c77b`.

- **The invariant.** Filling and folding hold one plane in memory. On disk it is an aligned volume by
  design, with **no limit**: `rect_round` (`window.rs:129`) takes the whole picture, about 55 GB for 131
  planes (DERIVED), and nothing looks at the free space.
- **Rule 52.** The key holds the program's hash, files, map and every switch but nine, and `window()` fills
  again under a new build. **But the fold does not refuse** (`window.rs:992`): the lane's `m2` program folded
  an `m3` window with exit code 0 and a note, which `bench.fold` keeps out of sight.
- **Half-written store.** Written aside, then renamed: sound. A cut `planes.bin` or `window.json` is refused.
  **A plane zeroed on disk is folded in silence**, 11,170 DN off (MEASURED, `store.py`): no sum is kept and
  nothing is flushed before the rename. A killed filling leaves its `.part-` folder.
- **A failed keep costs the photograph.** An error in `keep` or `seal` (`merge_cmd.rs:7654`, `:12266`), a full
  disk for one, ends the render before its picture is written (VERIFIED by reading).
- **Accepted and ignored.** `--merge estimator` and `--region-only-master` never reach `window::begin`
  (`merge_cmd.rs:11424`), and nothing says so (VERIFIED by reading). `--set STREHL_GREEN_PAIR_LIFT` acts only
  on single shots: on a four-shot window it changes 0 values.
- **Reachable.** Nothing runs unasked, but the command and both flags are in every build's command line and
  help (`lib.rs:274`, `:437`), so a merge puts them in the next package.
- **Cost.** Unset: a few locks and an empty test a plane; no buffer, kernel or read-back (VERIFIED by
  reading). On: the copy waits for the card, packs and writes on the thread that feeds it (`:7652`).

## The manual, cold

MEASURED, `cold/try.py`, on a kept window; `window()` itself was not run, for want of memory. Addresses,
planes, noise, winners, a stage out and a changed recipe worked at the first try from the page alone. Wrong
names and values were refused clearly. It never says how true the window is, and a comment on `wide` wrongly
promises everything past 384 px. An error names a `log.txt` already deleted. `window()` renders with
`STREHL_GPU_FOLD=auto`, so a full card sends a whole stack to the processor, which the lanes' rules forbid.

## Changes asked for

Before a merge:
1. `scripts/bench/README.md` and the note on `wide`: "trust a place 896 px from a cut edge to 0.13 DN; at
   384 px it can be 9 DN off". After a fill, fold the place once and keep its worst distance from the whole.
2. The lane's `README.md`: the same; "two decimals" for three of four; the fold accepts another build.
3. `window.rs:27` and `:29`: `STEP` 256 to 128, `BORDER` 192 to 448. About twice the disk (DERIVED).
4. `window.rs:992`: refuse another build unless a flag allows it; `bench.fold` says it aloud.
5. A hash of each plane's bytes in `window.json`, checked on reading; flush before the rename.
6. Refuse `--keep-window` with the estimator and region-only repair, before any frame is decoded.

Before any package is built from it:
7. Hide the command and flags, or put them behind a Cargo feature that packages leave out.
8. A limit on the rectangle and a look at free space; clear dead `.part-` folders; a failed keep drops the
   window with a loud line and finishes the photograph.
9. Refuse the green-pair switch for twelve planes; `STREHL_GPU_FOLD=on` in `RENDER`; keep the log on error.
10. Tests: two pieces on the card; a zeroed plane and another build refused; a bright side beyond the cut.

## What a rule 51 timing must cover

- **Unset** against the base: a typical stack, one with short exposures everywhere, one of single shots;
  both passes; card fold and `STREHL_GPU_FOLD=off`; `STREHL_FOLD_TRACE=1`.
- **Filling**: the smallest and the largest window allowed, against unset, with the copy's share of the
  feeding thread, on the slowest disk a store may use. **Folding**: card, processor, disk cold and warm.
- Committed memory, working set and card memory beside each; the master's bytes on both folds.

## Next step

Changes 1 to 6, then `edge.py` again on both stacks and one whole render with another switch, as above.
