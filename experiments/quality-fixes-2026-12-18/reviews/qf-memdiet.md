# Review of qf-memdiet: a whole render that reserves less memory

Independent review of the branch `impl/qf-memdiet` (code `7ba4ad1f6`, record `3473d670f`, base
`41ffa3251`). The reviewer wrote none of it. Labels: MEASURED, VERIFIED (read in the code), DERIVED,
ARGUED, UNVERIFIED.

**Verdict: all five cuts may merge to main as they are. They may not be installed before the timings of
section 4.** No fault was found. The output is the same to the byte in 23 of 23 pairs of made renders. Four
statements of the record should be mended (section 6); none of them touches the code.

## 1. Each cut, read in the code

All of this section is VERIFIED by reading `7ba4ad1f6` unless a line says otherwise.

**A. Buffers at first use. Sound.**
- Both `make_room` calls take `&mut self`. One worker, or one preparation slot, owns its buffers, so two
  threads can never make the same ones. A second call finds them there and does nothing.
- Every road to the worker's planes passes `prepare_observed`, which makes room first: the plain fold,
  the temporal fold, the repair of a region. The other holder, `FramePrep`, was not changed.
- The one place that could now panic is `Probe::pyramid()` (`expect`). It needs a floor that was measured
  without the processor. That happens only when the card prepares the frames, and there the engine asks
  `null_floor`, which does not read the pyramid. `null_frame` is asked only after a measurement on the
  processor. No road to the panic was found.
- The buffers were asked for filled with zeros and still are. Nothing else reads them before a fill.
- No time is lost: the same memory is taken once a fold, a moment later.

**B. Six frames for four decoders. Sound; it can cost time.**
- *Can the fold wait for ever?* No. A decoder may claim place `p` while `p < taken + window`. The fold
  prepares at most half its slots at once, and the window is never under twice the slots. So the
  frame that the fold waits for has always been claimed, or may be claimed.
- *Can a decoder wait on a frame that nobody may claim?* No. A decoder waits for another decoder's
  measurement only when that one works on an EARLIER plane (the first user of the same highlight group).
  Places are claimed in order, so the earlier plane is already being decoded. The wait also ends when
  the pass ends, and after 20 seconds in any case.
- *The worst case.* The fold waits for a slow plane. The three other decoders may finish five planes
  more, where it was seven, and then stand idle. With equal decodes that needs a plane about 1.7 times
  as slow as its neighbours; it was 2.3. The first user of a highlight group is such a plane: it also
  measures the group's shift. The time lost is the rest of that one decode, not a stall (DERIVED).
- With 16 decoders the window is 18, as before, and the same ratio is 1.1. So the new window at four is
  still wider, for its decoders, than the one that installed renders on the card use.
- **The record is wrong about who gets this cut.** It says that without `STREHL_DECODE_THREADS` this PC
  uses 16 decoders and B gives nothing. That is true of the card only. A fold on the processor uses four
  decoders unless told otherwise, so B changes EVERY processor render by default. It also changes card
  renders on a PC of ten logical cores or fewer. The desktop sets no number of decoders.

**C. The preview's last highlight groups. Sound.**
- *Who read them?* Only the main pass, and only when it reached the stack's end. Nothing else did. A
  group that is gone is decoded again by the same function from the same files; the shift that was
  measured is kept in a memo of its own and does not go with the group.
- The new limit is what the reach needs, and two. The old code's own remark says what the two are for: the
  next group loaded ahead, and one that is still being decoded. So no group is thrown away while a frame
  in reach needs it.
- With 16 decoders the limit is the same as before (21 with a group at every plane, 12 with one at every
  second), so on the card C saves nothing at an installed render's settings (DERIVED).
- After a preview of more than eight groups it is E that empties the cache; C then keeps the main pass from
  filling it further than its reach. The trace's count of decoded groups cannot show how many the old
  program still held: the three loaders start before the count does, so it may miss up to three.

**D. One upload buffer for highlight groups. Sound; it moves a wait forward.**
- Two groups never need it at once. One thread stages, one group a frame, and `upload_frames` first waits
  for the buffer's last copy and for its new mapping. The two places on the card stay two, so a frame
  that is staged and not yet folded keeps its group.
- The author ARGUED that the copy stands before work that the fold waits for in any case. The order of
  the calls bears this out: frame n-1 is staged and its noise probe queued; n-2 is folded; n is staged.
  The new wait is for the copy of n-1. The fold waits for the probe of n-1 anyway, just after.
- What is lost: the copy of a group into the buffer (0.49 GB at 61 MP) no longer overlaps the card's work
  on frame n-3. At worst that is one memory copy a plane, and only where the CARD is what the fold waits
  for: 16 decoders and a new group at every plane.
- A lost card: the wait and the mapping both give an error, not a hang, as before.
- No test of its own reaches this road (`stage_fused` with a group is in no test). Whole renders do, those
  of section 2 with 54 and 80 different groups.

**E. Pools let go after the last plane. Sound; it also acts where it need not.**
- *Does anything want them afterwards?* The restoration's reference tiles may want a group again, and a
  second read of the pits reads all planes again. Both ask through `load` or the pool, find nothing and
  make it anew. The cache hands out shared owners, so a group in use is not freed under its user.
- *A later pass in the same process.* The helper thread is entered in the same list as the other late
  frees, and the next fold waits for that list before it takes memory. So the pools cannot be emptied
  under a later fold.
- *A lost card or an error.* The cut runs only when the last chunk was folded. A pass run again starts
  with empty pools, as the first did.
- *The desktop's next render* is a new process (`engine.rs` starts the engine), so nothing is carried over.
- **The one place where E takes memory that is wanted at once is after the colour preview.** The main
  pass follows and builds its pools anew: up to nine member buffers and eight for highlight groups, about
  2 GB at 61 MP to be touched again. That is some tenths of a second, spread over the decoders (ARGUED).
- **Left on the table:** a stack of eight groups or fewer keeps them all to the end of the MAIN pass too,
  up to 3.9 GB, though no later pass wants them. Asking whether the preview is running would free them.

## 2. The bytes

**What was drawn.** Two made stacks of the reviewer's own, and the author's stack of 7.5 MP. The author's
runs had no colour preview: its made files name no lens. Here the lens profile was named
(`STREHL_FIX_CA`), so that a first render makes the preview, and then the whole pass in the same process.

| stack | size | planes | highlight groups | why |
| --- | --- | --- | --- | --- |
| n | 1536 x 1024 | 80 | 54, at two planes in three | C and E in a stack of more than eight groups |
| p | 2048 x 1360 | 80 | 80, one at every plane | the same, with the reach at its longest |
| m (the author's) | 7.5 MP | 16 | 16 | the memory pairs, and the restoration's reference tiles |

**What was compared.** The photograph (sRGB TIFF) and the linear master, 16 bits. The whole file, with only
the build's name in the TIFF tag blanked, and the samples alone. New: `strehl-diet2.exe` (`7ba4ad1f6184`).
Old: `strehl-f8.exe` (`0bc42abdc8c5`) in seven renders, main's `strehl-main.exe` (`3b8b01912771`) in sixteen.

**All 23 pairs are equal, photograph and master (MEASURED).**

| stack | fold | decoders | first render, with preview | later render |
| --- | --- | --- | --- | --- |
| n | card | 2, 4, 16 | equal, equal, equal | equal, equal, equal |
| n | processor | 2, 4, 16 | equal, equal, equal | equal, equal, equal |
| p | card | 4 | equal | equal |
| p | processor | 4 | equal | not run |
| m | card, processor | 4 | equal, equal | not run |
| m, no preview | card, processor | 4 | equal three times, equal three times | not run |

- For one stack and one fold the number of decoders changes nothing either, nor does first or later: the
  twelve card renders of n are one file, and so are its twelve processor renders.
- The roads were really taken: the trace shows the preview's fold and the main fold, and highlight groups
  decoded in both; the restoration ran on m and p (`optical restore : ON`), and on m it gathered three
  reference frames again after cut E had emptied the pools. On n the restoration refused itself (too few
  tiles in focus).
- **The comparison can say no.** One sample of a picture changed by one: file and samples differ. Only the
  build's name changed: equal. The same render with `STREHL_GLINT_LAYER=off`: both files differ.
- After a preview, card and processor do not give the same bytes as each other. The OLD programs do the
  same, so it is not this change's. Without the preview the two folds agree on m.
- The old program `strehl-f8.exe`, which the author used, is older than the branch's base by more than
  tools: a switch of the glint layer came in between, off by default. Equal bytes therefore cover both. The
  sixteen renders against `strehl-main.exe` close the matter.
- Two renders were stopped by the reviewer's own memory guard, when other lanes held the memory. They were
  thrown away and made again.
- **A slow one was looked at.** With two decoders, one later render of the new program folded for 18.0 s
  where the old took 7.6. No wait ran out: the longest silence was 1.1 s, and every decode took 2.4 times
  as long as in the other run, evenly. That is the load of a busy PC; in several other pairs the old render was the slow one.

## 3. The saving

**Is "peak private bytes" measured soundly? Yes, more soundly than the record says.** The record says
"read every 50 ms". The number it uses is the high-water mark that Windows keeps for the process
(`PeakPagefileUsage`), read with the same call. So a peak between two readings is not missed. Only a peak
after the last reading could be, and a render does not end at its peak. The working set's peak is a sample
in the author's table; in this review it is the kernel's mark too (VERIFIED by reading `peaks.py`).

**The 7.5 MP pair, three runs each, alternated** (MEASURED, four decoders, read-ahead 256 MB, kernel marks,
MB):

| fold | | old | new | less |
| --- | --- | --- | --- | --- |
| card | private bytes | 5157, 5214, 5044 | 4787, 4824, 4786 | 339 |
| | working set | 2508, 2363, 2454 | 2133, 2176, 2124 | 297 |
| processor | private bytes | 4507, 4487, 4463 | 4100, 4116, 4109 | 377 |
| | working set | 3780, 3812, 3765 | 3616, 3610, 3528 | 201 |

No old run reaches down to a new one. The author has 241 and 410 for the private bytes: the same size,
inside the scatter. With the preview (one pair each) the cut is 174 on the card and 383 on the processor.
On the small stacks n and p it is lost in the scatter on the card: from 135 less to 175 MORE, single runs.

**The prediction at 61 MP was made again** from the author's kept `results.jsonl`: the same straight lines
and the same numbers (MEASURED on the author's runs, the 61 MP figure DERIVED). The record gives a range to
each total and none to the difference. With two standard errors it is:

| at 61 MP | the cut in private bytes | the cut in working set |
| --- | --- | --- |
| card | 3.6 GB, give or take 2.2 | 6.2 GB, give or take 2.5 |
| processor | 3.2 GB, give or take 3.9 | 1.4 GB, give or take 1.6 |

That is a line carried from 11 to 60 megapixels, and it assumes that the shape stays a line. On the card the
saving is real; its size is known to within a factor of four. On the processor the made stacks alone do not
prove one at 61 MP. "Plan with 2 to 4 GB" is honest for the card. The record's own count of the buffers
that are no longer made, 1.9 to 2.9 GB for A to D with four decoders, supports it and is the better reason.

**What the installed desktop will gain is less.** The author's figures are at four decoders. With the
card and 16 decoders, B and C change nothing. What is left there is A (0.38 GB) and D (0.49 GB, only with
highlight groups), and E, which acts after the fold's own peak: about 0.9 GB (DERIVED). The record says
that B gives nothing there; it does not say what is left.

**The working set's fall on the card is explained: it is cut E.** The author's traces were read again, for
the time at which each figure peaks (10.8 MP, card, the mean of eleven runs each, MB, MEASURED):

| | up to the last plane | read back | after |
| --- | --- | --- | --- |
| private bytes, before | **7012** | 6536 | 6305 |
| private bytes, after | **6480** | 6019 | 5447 |
| working set, before | 2833 | 2439 | **3266** |
| working set, after | **2546** | 2147 | 2364 |

The old program's working set was highest in the FINISH: it still held every pool and cached group while
the finish touched new memory. E lets go of about 900 MB there, and the highest point moves back to the
fold. The same table shows that E adds nothing to the fall of the private bytes' peak at this size, because
that peak stands during the fold.

## 4. The timing that is owed before an install

No time in this review counts. The PC was busy throughout, and the same render took from 18 to 52 seconds.

**The arms.** The commit that is to be installed, and the same source with `7ba4ad1f6` taken out, both built
the same way. Not `strehl-f8.exe`: it is older in other ways (section 2).

**The runs.** A quiet PC, nothing else on the card. Each cell at least five times, alternated old and new.
Peak private bytes, peak working set and the host's load beside each time (rules 51 and 53). A cell that
stopped early is marked incomplete (rule 54).

| axis | cells |
| --- | --- |
| stack | a typical four-shot stack at 61 MP; one with a highlight group at every plane |
| render | the first (with the colour preview) and a later one |
| fold | card; `STREHL_GPU_FOLD=off` |
| decoders | none named (the installed case: 16 on the card, 4 on the processor); and 4 on the card |

That is twelve cells. `STREHL_FOLD_TRACE=1` in all.

**Where it could be slower, and the line of the trace that would show it:**

1. **Processor fold, both renders, every install (B).** `fold thread waiting for decodes` and
   `decoder threads idle`. This is the first cell to run: B is on there by default.
2. **Card with 4 decoders (B).** The same two lines. In the author's own traces at 10.8 MP the idle time
   went from a median of 0.00 to 0.32 thread-seconds; a sign, on a busy PC, not a time.
3. **Card with 16 decoders and a group at every plane (D).** `upload (stage)`.
4. **The first render on both folds (E).** The first planes of the main pass after the preview take their
   pools anew, and groups that the preview left are decoded again: `hl: companion decode+judge`.
5. **The reference tiles (E).** `reference tiles : N frames gathered again (... s)`: groups of the last
   planes are decoded again where they were still in memory. In the author's traces the median went from
   1.9 to 2.3 s, inside the scatter.

A loss that repeats in cell 1 or 2 is mended by giving B back (`8` in place of `2 * lookahead` at the
floor) and keeping the rest. That gives back 1.0 to 1.5 GB at 61 MP, by the record's table.

## 5. The suites

- **The 13 red tests of `strehl-cli` are not this change's (MEASURED).** They were run by name on a test
  program built from the OLD source (`tb3-window\bin\r5-lib.exe`): all 13 fail there too. Main has mended
  them since (`dbe746824`).
- The author's logs show 842 tests of `strehl-cli` passed and those 13 red, and all of the card's tests
  green. They were read, not repeated: the author's test programs are gone, and nothing was built here.
- The branch still merges with main at `ca7fd5cb0` without a conflict (`git merge-tree`, exit 0). In the
  files that both changed, main changed tests. **After the merge the suites of `strehl-cli` and
  `strehl-gpu` should be run once on the merged tree**: no test program of that tree exists yet.

## 6. What the record should say otherwise

1. B is not idle at the engine's own settings. It acts on every processor render (four decoders by
   default), and on the card on a PC of ten logical cores or fewer.
2. The fall of the working set on the card is explained. It is E (section 3).
3. At 10.8 MP on the card E adds nothing to the fall of the commit's peak; that peak stands in the fold.
4. At 61 MP the cut has a range of its own: 3.6 GB, give or take 2.2, on the card. On the card with 16
   decoders, which is the installed case, about 0.9 GB of A to D is left.

Two things for later, neither needed for the merge: E could free a stack of eight groups or fewer too, once
no preview is running; and a test of `stage_fused` with a highlight group would hold D by itself.

## 7. Commands and files

Every program started here had `LOCALAPPDATA`, `TEMP`, `TMP` and `STREHL_CACHE_DIR` in scratch folders on
G:. Each hold of the card had a ticket and a slot. No real stack was opened, and no safety check refused
anything.

```text
python -B mk.py <folder>  and  python -B mkp.py <folder> 2048 1360 80      draw stacks n and p
strehl compact <stack> --apply                                             (my made stacks only)
strehl stack <stack> --merge pyramid --srgb --out photo.tiff --linear-master master.tiff
    STREHL_FOLD_TRACE=1 STREHL_WARPMAP=<made map> STREHL_FIX_CA=a7c2-fe100gm-2xtc-x4cpl
    STREHL_DECODE_THREADS=2|4|16  STREHL_GPU_FOLD=off (processor)  STREHL_READ_AHEAD_MB=64|96|256
python -B rv.py "<what>" <jobs>.json         one hold: ticket, slot, renders, kernel marks, hashes
python -B chain4.py, chain5.py               the holds in turn
python -B cmp.py > log/cmp.txt               the pairs
python -B flip.py                            the comparison made to fail
python -B when.py                            where the author's peaks stand
r5-lib.exe --exact --test-threads 2 <the 13 names>
git merge-tree --write-tree main 3473d670f
```

Kept in `G:\strehl-work\qf-review-memdiet` (15 MB): the scripts, the job lists, `results.jsonl`, the logs
and each run's `trace.json`. Deleted: both made stacks, the caches and every picture; `mk.py` and `mkp.py`
draw the stacks again.
