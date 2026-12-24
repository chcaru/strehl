# Review of the kept window

Lane `tb3-review-window`, base `1fd75c77b`, against the lane's `README.md` here. The lane's built program
(`strehl-m3.exe`, SHA-256 `6aaa06c6...`) was run as it is; no build was made. The window and the fold were
read with a reader written for this review. The scripts named below are on the lane's G: folder, `py/`.

## Summary

1. **The tool is true, and more so than its record shows.** A window kept under the default switches and
   folded with the haze rule turned on gives the same bits as a window from a whole render under that
   rule. 800 px or more from the edge it is within 0.03 DN of that render; the rule itself moves the
   picture there by 454 DN at 99 %. This is the tool's purpose, and the record did not test it.
2. **The border is too small.** 384 px does not make a place true. The lane's 0.035 DN is the luck of its
   place: in the same untouched window, a place just as far from the edge is off by up to 8.1 DN.
3. So the lane's second reading ("on the place, no value over 1 DN") is a sharp test on a good place and a
   false alarm on a bad one. It caught every fault made here that changes the picture. It cannot see an
   even error under 1 DN, which is 12 % of the light in the darkest parts.
4. **A stale or damaged window is folded, not refused.** Another build gets a printed note, which the
   Python face does not show. A plane of zeros is folded in silence.
5. Unset, the bytes are the base's. Memory is bounded by one plane; the disk is not bounded.
6. **Verdict: fit after the changes listed.** None touches the engine's arithmetic.

## The claims

| # | Claim | Verdict |
| --- | --- | --- |
| 1 | Same master, unset and with a window kept | **Holds**, on one stack, card fold |
| 2 | 3.49 and 0.77 DN in the middle, 0.035 and 0.083 on the place | **Holds with a change**: the numbers are right, the promise drawn from them is not |
| 3 | Card and processor equal | **Holds** |
| 4 | The lane's reading catches what the root's misses | **Holds with a change**: only on a place far enough from a bright cut edge |
| 5 | Agrees with the other lane to two decimals | **Holds with a change**: three of four do; the fourth differs because the replay is off, not the window |
| 6 | Cost | **Holds**; the 33.5 GB is old behaviour |
| 7 | Tests | **Holds** as far as its logs go; not run again |

### 1. The same bytes

- A filling render of the beetle, with a window four times the area of the lane's, started with
  40 GB available. Master `c4ca359d1c438c9f...`. The base build's own master file and the lane's unset one
  were hashed again: the same. MEASURED, `job.py render r1-keep ... --keep 3968,2944,3264,3392`.
- The kept planes are the planes the fold took. Fourteen planes were compared with those the pit-floor
  lane's hook copied out of a whole render of its own build: 97,649,552 values, none differs. MEASURED,
  `bits.py`. This is the strongest single check of the copy, and both hooks pass it.
- Not shown on any stack: a whole render on the processor fold, a stack of single shots, a stack folded
  in more than one piece. UNVERIFIED. The two real windows each hold one piece.

### 2. How far from the edge a fold is true

**Why the middle is 3.49 and the place 0.035.** Both are 384 px or more from a cut edge. The error does
not depend on distance alone but on what light lies just beyond the cut. MEASURED, `edge.py`, beetle:

| Nearest cut edge, 384 to 512 px away | 99 % | Worst | Mean light in the strip at that side |
| --- | --- | --- | --- |
| left (as the file lies) | 6.43 DN | 8.13 | 413 DN |
| bottom | 0.66 | 3.34 | 50 |
| top | 0.35 | 0.52 | 68 |
| right | 0.07 | 0.12 | 94 |

The lane's place sits 800 px from the bright side and 384 px from the dark right one. Another place of the
same size in the same window, 384 px from the left side: 99 % at 4.7 DN, worst 8.1, 8.5 % of values over
1 DN. On the scarab the worst such place has 1.0 % over 1 DN.

**What decides it.** DERIVED. The kernel (1 4 6 4 1)/16 adds a variance of 4^k at each step down. After
seven steps the coarsest size sees a blur of 74 merge samples, and 105 after the way back up, which is
209 px. A cut edge therefore fades like the tail of that curve: about 3 % is left at 384 px and 0.1 % at
640. The strict reach is 508 samples down and up (1,016 px), and more for the weights. No window of this
size is free of its edge; what counts is the tail. The error is broad, not grain: most of it is left after
a blur of 8 samples (0.51 of 0.62 DN).

**Measured.** 99 % and worst, DN, by distance from the nearest cut edge:

| px | Beetle | Scarab | Beetle, large window (`big.py`) |
| --- | --- | --- | --- |
| 256 to 320 | 9.0, 40 | 4.7, 6.3 | 0.7, 2.1 (256 to 384) |
| 384 to 448 | 5.5, 8.1 | 1.4, 2.2 | 0.19, 0.73 (384 to 512) |
| 512 to 576 | 1.7, 3.0 | 0.23, 0.39 | 0.04, 0.21 (512 to 640) |
| 640 to 704 | 0.10, 0.27 | 0.02, 0.05 | 0.006, 0.05 (640 to 768) |
| 768 to 832 | 0.01, 0.02 | 0.000, 0.02 | 0.003, 0.02 (768 to 896) |

In dark parts it matters more than in DN: in the beetle's middle, values under 5 DN are off by 13 % of
their light at 99 %, values over 1,000 DN by 0.35 %.

**The same place with more border.** Three kinder edges than the worst would have made 768 px look safe. So
smaller windows were cut from the large one, all holding the place beside the bright side. MEASURED,
`border.py`, and `curve.py` for the window whose cut runs through the brightest light:

| Border on the bright side | Corner on a multiple of | 99 % | Worst | Over 1 DN |
| --- | --- | --- | --- | --- |
| 384 px, the lane's window | 256 | 3.9 | 8.1 | 5.2 % |
| 640 px | 128 | 0.92 | 2.5 | 0.8 % |
| 768 px | 64 only | 3.3 | 4.3 | 9.4 % |
| 896 px | 256 | 0.18 | 0.46, from the other sides at 384 px | none |
| 1,152 px | 128 | 0.18 | 0.46, the same | none |

Along the brightest cut the worst is 8.8 DN at 384 px, 2.5 at 640, 0.86 at 768, 0.38 at 832, 0.13 at 896.
Two things follow. The corner rule is real, but 128 merge samples are enough, as seven halvings say: 256
is twice what is needed.

**What a lane may trust:** 896 px from a cut edge, 0.13 DN at the worst found. At 768 px, 0.9 DN. At
384 px, 9 DN. The picture's own edge does not count. Better than any rule: the store already holds the
whole render's merge there, so the tool can measure each place's own error when it is filled.

### The test the record lacks: is a switched fold true?

The kept thresholds were measured under the filling render's switches, so a changed switch could have made
them stale. A second whole render was made under the haze rule. MEASURED, `big.py haze`, `haze.py`:

| 800 px or more from the edge | 99 % | Worst |
| --- | --- | --- |
| what the rule changes, whole render against whole render | 454 DN | 18,586 |
| the default window folded with the rule, against the render under it | 0.000 | 0.03 |
| the same fold against that render's own window | 0 | 0 |

The kept noise lists and thresholds of the two renders are equal. The thresholds are measured on each
size's own noise, before evidence is pooled, so pooling should not move them either (DERIVED). Whole
renders without pooling and without the lift were queued twice and did not start for want of 40 GB: for
switches other than the haze rule, UNVERIFIED.

### 3. Card against processor

Beetle 0 of 11,725,344 values differ, scarab 0 of 10,821,600; the files were read and counted again here,
bit by bit. With the haze rule on: 0 and 0. MEASURED, `big.py both`. The comparison is not empty: the
lane's own fold without halves differs in 1.1 million values.

### 4. Which reading catches what

Faults made on a copy of the beetle's window. MEASURED, `faults.py`. "Root" is 99 % of the middle within
5.1 DN; "lane" is no value over 1 DN on the place.

| Fault | Root | Lane (worst on the place) |
| --- | --- | --- |
| none | 3.49, passes | 0.12, passes |
| plane 5, 60 or 130 lost | 3.5 to 4.0, **misses** | 17 to 58, caught |
| plane 84 lost (it wins P1's finest size) | 8.1, caught | 11,170, caught |
| plane 84 shifted by one sample | 27, caught | caught |
| plane 60 shifted by one sample | 3.38, **misses** (better than none) | 78, caught |
| plane 84 1 % too bright | 4.3, **misses** | 1,471, caught |
| planes 84 and 85 changed over | 3.49, **misses** | 15, caught |
| two noise lists changed over | 3.7, **misses** | 157, caught |
| thresholds one size off | 3.8, **misses** | 35, caught |
| all noise lists 10 % too large | 6.8, caught | 31, caught |
| `--without` clamp, lift, pooled | 81 to 706, caught | caught |
| planes in reverse order | passes | passes: the picture is the same |
| every plane 0.8 DN too high | passes | 0.92, **misses** |

The lane's reading is good and was not bent to fit. Its two weaknesses:

- **Fooled into passing** by a small even error. 0.8 DN everywhere passes, and it is 12 % of the light in
  the 17 % of the place under 10 DN (`small.py`). Black ground and pits are where these lanes look.
- **Fooled into failing** by a good window: the place in section 2 with 8.5 % of values over 1 DN.

The root's reading is fooled into passing by anything rarer than one value in a hundred, or smaller than
the edge's own error. It should be dropped. With 896 px of border the lane's reading can be five times
tighter: no value over 0.2 DN on the place.

### 5. The other lane's question

As filled, 0.379 and 0.627 against 0.38 and 0.63: equal to two decimals. Under the haze rule 0.687 against
0.69, equal, and 0.477 against 0.49, **not** equal. The whole render under the rule settles it: 0.477 and
0.687 (MEASURED, `grain.py`). The window is right and the replay is 0.013 off. The lane shows both figures
in its table; the sentence "to two decimals" is what goes too far. That the winners differ in 0.3 and
0.9 % of the samples was not looked into: cannot be judged.

### 6. The 33.5 GB

Old behaviour. The base build commits 31.9 GB on the beetle (the lane's ledger); two filling renders here
32.9 and 34.6 GB, working set 15.9 and 16.0. The commit falls from 27 to 16 GB when the fold ends and lets
the card go, with 8.9 GB asked for on the card: most of that step is the driver's backing of card memory
(ARGUED). Rule 53 records 42 GB for the same reason. A plain render's 11 GB must be another quantity; the
working set here is 11 to 14 GB for most of the run. The window adds 48 MB on the card for the lane's place
and 189 MB for the large one, one plane in memory, and nothing that grows with the number of planes.

### 7. Tests

The lane's logs show 993 passed in core, 11 and 9 on the card, 779 passed and the same 13 failed in the
command line's crate. VERIFIED by reading; not run again. No test covers a window filled on the card and
folded from disk, more than one piece on the card, or a stale or damaged store.

## The code

Lines are of `1fd75c77b`. `window.rs` is `crates/strehl-cli/src/merge_cmd/window.rs`.

- **The invariant.** "Never materialise an aligned-frame volume" holds in memory: filling and folding both
  hold one plane. On disk it is a volume by design, and **its size has no limit**: `rect_round`
  (`window.rs:129`) takes the whole picture, and a test asks for it. That is about 55 GB for 131 planes
  (DERIVED), written with no look at the free space.
- **Rule 52.** The key holds the program's hash, the files, the map and every switch but nine. Good; an
  unknown switch makes a new key, the safe way round. The Python `window()` fills again under a new
  build. **But the fold does not refuse:** `window.rs:992` prints a note and goes on, and
  `scripts/bench/__init__.py` keeps the note in `said`. The lane's own `m2` program folded an `m3` window
  with exit code 0. The README's "a new build makes every kept window stale" is not true of the fold.
- **Half-written store.** Written aside and renamed at the end: sound. A cut `planes.bin` or `window.json`
  is refused, with a bare message. **A plane zeroed on disk is folded in silence**, 11,170 DN off (MEASURED,
  `store.py`). Nothing is flushed to the disk before the rename, and no sum of the content is kept. This PC
  has lost power during a run before. A killed filling leaves its `.part-` folder for ever.
- **A failed keep costs the photograph.** An error in `keep` or `seal` (`merge_cmd.rs:7654`, `:12266`), a
  full disk for one, ends the whole render before its picture is written.
- **Asked for and not done, without a word.** `--merge estimator` and `--region-only-master` never reach
  `window::begin` (`merge_cmd.rs:11424`), so `--keep-window` is accepted and ignored there (VERIFIED by
  reading). This file refuses such flags elsewhere, for good reasons it states.
- **A switch that does nothing.** `STREHL_GREEN_PAIR_LIFT` is taken by `--set`, but acts only on stacks of
  single shots. On a four-shot window it changes 0 values, and nothing says so.
- **Reachable by default?** Nothing runs unless asked. But the command and the two flags are in every
  build's command line and its help (`lib.rs:274`, `:437`), so a merge puts them in the installed program.
- **Unset cost.** Two or three locks and one empty test a plane; no buffer, kernel or read-back (VERIFIED by
  reading). `held_against` in the haze rule's inner loop is the same arithmetic moved.
- **When on**, the copy waits for the card, packs and writes on the thread that feeds the card
  (`merge_cmd.rs:7652`). Rule 51 forbids that in anything that ships.

## The manual, cold

MEASURED, `cold/try.py`, on the lane's kept window; `window()` itself was not run, for want of memory. Addresses, planes, noise, winners, a stage out and a changed recipe
worked at the first try from the page alone. A wrong stage, a misspelt value and a switch from before the
merge were each refused in clear words. What a stranger would trip over:

- It never says how true the window is. "The outer 384 px are not the whole render's merge" is in a
  comment in the code, and wrongly promises the rest.
- An error names a `log.txt` that has already been deleted.
- `window()` renders with `STREHL_GPU_FOLD=auto`: with the card short of room the whole stack falls to
  the processor, which the lanes' rules forbid. It should ask for `on`.

## Changes asked for, smallest first

1. `scripts/bench/README.md`: add the table of distances and "trust a place 896 px from a cut edge to
   0.13 DN; at 384 px it can be 9 DN off". Correct the note on `wide`. After a fill, fold the place once
   and keep its worst distance from the whole render beside the window, for `window()` to show.
2. `README.md` here: say that 0.035 and 0.083 are for places whose near sides are dark; "to two decimals"
   for three of four; that a fold of another build is allowed with a note, or change 4.
3. `window.rs:29`: `BORDER` from 192 to 448 merge samples. and `STEP` from 256 to 128. A place
   of 800 px then costs about twice the disk, 7 GB on the beetle (DERIVED).
4. `window.rs:992`: refuse a window of another build unless a flag says otherwise (folding old planes with
   a new rule is a good use, so keep the way open). `bench.fold` says it aloud too.
5. Write a hash of each plane's bytes into `window.json`, check it on reading, flush before the rename.
6. Refuse `--keep-window` with the estimator and with region-only repair, before any frame is decoded.
7. A limit on the rectangle (about 2,048 merge samples a side, more by an explicit word) and a look at the
   free space before the fold. Remove old `.part-` folders of programs that no longer run.
8. `keep` and `seal` failures: drop the window with a loud line, finish the photograph.
9. Hide the command and both flags from the help, or put them behind a Cargo feature that packages leave
   out. Refuse `STREHL_GREEN_PAIR_LIFT` for a window of twelve planes. `STREHL_GPU_FOLD=on` in `RENDER`.
10. Tests: a window folded in two pieces on the card; a zeroed plane refused; another build refused; and
    in the made-stack test, a bright side beyond the cut edge.

Changes 1 to 6 before a merge. 7 to 10 may follow, but 9 before any package is built from it.

## What a rule 51 timing must cover before an installed build can reach it

- **Unset** against the base build: a typical stack and one with short exposures blended everywhere; both
  passes; card fold and `STREHL_GPU_FOLD=off`; a stack of single shots; with `STREHL_FOLD_TRACE=1`.
- **Filling**: the smallest window and the largest allowed, on the same stacks, against unset; the trace's
  share of the copy, the packing and the writing on the feeding thread; the slowest disk a store may use.
- **Folding**: card and processor, disk cold and warm, with and without winners, haze rule off and on.
- Peak committed memory, working set and card memory beside each (rule 53), and the master's bytes on both
  folds (rule 50).

## Next step

Make changes 1 to 6 and run `edge.py`'s table again on both stacks. Then let the pit-floor lane's question
be asked with the tool instead of its replay: the replay is 0.013 off where the window is not.
