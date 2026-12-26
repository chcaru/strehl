# What a whole render holds in memory, and what of it can go (lane qf-memdiet)

> **Status: five cuts built and committed, no switch. An independent reviewer found no fault: they may
> be merged, but not installed before the timings of section 8. The output is the same, byte for byte
> but for the build's name in a tag, on every made stack and on one kept window, card and processor. The
> peak commit falls by 0.24 to 0.63 GB on made stacks of 7.5 and 10.8 MP; at 61 MP a render on the card
> at this PC's default settings (16 decoders) saves only about 0.9 GB (DERIVED), with
> `STREHL_DECODE_THREADS=4` some 2 to 4 GB, and a render on the processor, which uses 4 decoders by
> default, some 2 to 3 GB. No real render was measured.**

Lane `impl/qf-memdiet`, from main `a8d75700e`. The checks here are author-run where no line names the
reviewer. All peaks are from made stacks, drawn by a program: no real stack was rendered. "Commit" is
the memory that Windows promises to a program (private bytes). The PC can promise 72.6 GB to all
programs together. "Working set" is what lies in real memory.

## 1. What a render holds

**The peak falls in the fold**, or at its end while the totals are read back, and not in the writing of
the picture (MEASURED on the made stacks here). It hardly grows with the number of planes (section 4).

The ten largest holders at 61 MP, four shots a plane, a highlight group at every second plane, four
decoders. The sizes are DERIVED from the code; the first four card rows agree with what the engine says
in its logs.

| # | Holder | GB | Where |
| --- | --- | --- | --- |
| 1 | The two half-stacks' totals (sums, weights, ensemble, hull) | 7.2, with the haze rule 8.1 | card |
| 2 | Four-shot groups decoded ahead of the fold, 8 of them | 3.9 | host |
| 3 | Highlight groups kept decoded: 8, or 11 with one at every plane | 3.9 to 5.4 | host |
| 4 | Group check: two slots, each with an upload buffer of 0.49 | 2.2 to 2.7 | card, mapped |
| 5 | Files read ahead (`STREHL_READ_AHEAD_MB=2048`) and their spare buffers | 2.0 to 2.3 | host |
| 6 | Upload buffers of the fold: two for frames, two for highlight groups | 2.0 | mapped |
| 7 | Frames (9 slots) and highlight groups (8 slots) on the card | 2.1 | card |
| 8 | The fold's work space | 1.5 | card |
| 9 | Full-size colour planes, with the highlight scratch | 1.3 | card |
| 10 | The glint layer | 0.8 to 0.9 | card |

Smaller: the noise probe's buffers on the host, 0.38, which a render on the card never touched. On the
processor row 1 lies in real memory, and rows 4 and 6 to 9 are replaced by the fold's workspace (3.3),
two preparation slots of about 2 each, and buffers of a worker that no frame used (1.4 with the
probe's).

## 2. The card's memory counts in the PC's commit, one for one

MEASURED on the made stacks of 3.8 MP, main's program, Windows' own counters for the one process:

| Stack | Commit less working set, while folding | Card memory committed (on the card + mapped) |
| --- | --- | --- |
| 16 planes | 1,564 MB | 1,555 MB (1,406 + 149) |
| 48 planes | 1,611 MB | 1,557 MB (1,406 + 151) |

- The median difference over the fold was 0 MB and 78 MB. When the render let its card buffers go, both
  fell in the same half second: 795 and 838 MB of commit, 1,280 and 1,152 MB of card memory in steps
  that the finish had begun to refill.
- So in the table the card and mapped rows are commit that no real memory backs. A real render recorded
  before (`integration.md`) had 33.39 GB of commit and 15.42 GB of working set: **about 18 GB, a little
  over half, is the card's** (DERIVED from the two figures and the rule above). The rows marked card or
  mapped add up to 17.1 to 18.6 GB.
- No way is known here to keep a card buffer from being charged: Windows promises room for every buffer
  that it may have to move out of the card. UNVERIFIED beyond that; the engine was not changed for it.
- So a shortage of commit says little about real memory: a render can fail for want of commit while much
  real memory lies free.

## 3. What was cut

Only when memory is taken and given back changes; nothing that is computed changes. None has a switch.

| Cut | What | Where | Expected at 61 MP |
| --- | --- | --- | --- |
| A | The noise probe's buffers, and the worker's own preparation buffers, are made at their first use | `gatefloor.rs`, `merge_cmd.rs` | card 0.38 GB; processor 1.4 GB, commit only |
| B | The fold's window is the decoders and two more: 6 frames for 4 decoders, not 8 | `decode-ahead.rs` | 1.0 GB, and 0.5 GB of highlight groups |
| C | A long stack no longer keeps the preview's last highlight groups through its main pass | `highlight-fusion.rs` | 0 to 1.0 GB |
| D | One upload buffer for highlight groups, not two | `strehl-gpu/src/lib.rs` | 0.49 GB, card fold only |
| E | When the last plane is in, the pools for files to come and the idle highlight groups go before the finish asks for memory | `merge_cmd.rs` | about 6 GB, but only at the end |

- **A.** The buffers were made filled with zeros and are made so now. A card render never used them.
- **B and C.** A decode is a pure function of its files and the fold takes planes in order, so how many
  wait decoded changes no sample. With the engine's own number of decoders for the card on this PC (16)
  the window is 18, as before; the processor's fold has 4 by default.
- **D.** The next upload waits until the last copy has left the buffer. That copy stands in the card's
  queue before work that the fold waits for in any case (ARGUED).
- **E** was not in the plan. The first made stack showed the peak at the read-back, so A to D alone
  would not have lowered it. A highlight group that the restoration's reference tiles ask for again is
  decoded again.

## 4. Measured

Main's program `0bc42abdc8c5` (old) against `7ba4ad1f6` (new; the first runs used the same source built
before its commit). Four decoders, two pyramid workers, a highlight group at every plane. The read-ahead
was scaled to the picture (128 MB at 3.8 MP, 256 at 7.5, 360 at 10.8), as 2,048 is to 61. Peak commit of
the one process, in MB, by Windows' own high-water mark; means, with the number of runs. The working set
was read every 50 ms.

| Stack | Route | Old | New | Less |
| --- | --- | --- | --- | --- |
| 3.8 MP, 16 planes | card | 3,132 (2) | 2,978 (2) | 153 |
| | processor | 2,715 (2) | 2,424 (2) | 291 |
| 3.8 MP, 48 planes | card | 3,316 (3) | 3,204 (2) | 111 |
| | processor | 2,755 (2) | 2,577 (2) | 178 |
| 7.5 MP, 16 planes | card | 5,033 (5) | 4,792 (5) | 241 |
| | processor | 4,576 (4) | 4,166 (4) | 410 |
| 10.8 MP, 16 planes | card | 7,018 (11) | 6,485 (11) | 533 |
| | processor | 6,630 (1) | 5,998 (1) | 632 |

- **The scatter of one run is about 100 MB** (two runs of one program differ by up to 300), so the cut
  at 3.8 MP on the card is no larger than the noise of a run. At 7.5 MP the ranges just do not meet, at
  10.8 MP they lie 180 MB apart.
- 16 planes against 48 (both 3.8 MP): the old program's peak grows by about 180 MB on the card, 40 on
  the processor.
- The working set falls too: at 10.8 MP by about 720 MB on the card and 270 on the processor. On the
  card that is mostly cut E. The reviewer read these runs again: the old program's working set was
  highest in the finish (3,266 MB), where it still held all its pools; the new one's is highest in the
  fold (2,546 MB).
- E adds nothing to the fall of the peak commit at 10.8 MP on the card: that peak stands in the fold,
  before E acts.

**The output.** Hashes of the linear master, and of the photograph with its Software tag blanked. That
tag names the build, so two programs never write the same whole file; the pixels of one pair were
compared by themselves as well.

| Input | Routes | Old = new |
| --- | --- | --- |
| 3.8 MP, 16 planes | card; processor; card with frames prepared on the processor; one worker, no lookahead | yes |
| 3.8 MP, 48 planes | card, processor | yes |
| 7.5 MP, 16 planes | card, processor; both with three decoders | yes |
| 10.8 MP, 16 planes | card, processor | yes |
| One kept window of a real beetle, folded again | card (9 arrays), processor (25 arrays) | yes |

- **The comparison can fail.** With the glint layer off both hashes change. The window folded without
  its clamp differs in its light plane, on the card and on the processor. One sample changed by one
  makes the pixel comparison say no.
- **Not exercised:** a colour preview before the render, which every real render of a new stack has. Cut
  C acts mostly after one, and so does part of E. **The reviewer's renders cover this:** 23 pairs, old
  against new, all equal in photograph and master, on stacks with 54 and 80 highlight groups, with the
  preview and without, on the card and on the processor, with 2, 4 and 16 decoders.
- **The settings** (main's program, 7.5 MP): a read-ahead scaled to an eighth, as 256 is to 2,048, and
  three decoders give the same bytes. Peak 5,158 MB with 2,048 and four; 4,958 with 256 and four; 5,018
  with 2,048 and three. With the new program three decoders give 4,380 (4,908 with four).
  `STREHL_READ_AHEAD_MB=512` was not run by that value.

**Time.** The PC was never quiet: the new program's fold took from 6 to 126 s on one stack. So these
ratios are no claim.

| Fold's time, new over old, in alternated pairs | Pairs | Median | All |
| --- | --- | --- | --- |
| 10.8 MP, card | 11 | 0.77 | 0.46 0.63 0.66 0.68 0.68 0.77 1.03 1.08 1.51 1.71 11.5 |
| 7.5 MP, card | 3 | 0.71 | 0.46 0.71 0.81 |
| 7.5 MP, processor | 2 | | 0.57 1.13 |
| 10.8 MP, processor | 1 | | 0.75 |

- The quickest fold of each program at 10.8 MP on the card: 6.0 s new, 9.4 s old. There is no sign that
  the new one is slower, and no proof that it is quicker. The mean of the 11 pairs' logarithms gives
  1.08, between 0.63 and 1.83.
- **The pair at 11.5** was looked at. That run was slow from the card's start-up, before the fold, to
  the restoration after it, and no one wait stands out. The old program had such a run too (130 s where
  another took 17). The PC's load explains it (ARGUED); a stall that only the smaller window brings
  would show in the fold alone.
- The upload step, where cut D could have made the fold wait: 0.37 to 1.08 s new in ten of the 11 pairs
  and 2.11 in one, 0.68 to 1.03 s old.

No pass was added. The fold's trace names the same steps, and in both programs nine tenths of the fold
is waiting for decodes.

**Tests.** `strehl-cli` library: 842 pass, 13 fail, 39 left out. `keep-window` 2 of 2, `pits-whole` 12
of 12, `strehl-gpu` 11 of 11. The 13 are research controls that want a fresh folder, a setting or
recorded files that this checkout does not have. The two of them that test the noise probe (cut A) pass
once they are given a folder. The reviewer ran all 13 on a test program of the old source: they fail
there too. Main has mended them since.  The card's own tests, which are left out by default, were run:
upload, fold, group check, a lost card, support, window, probe: all pass (27). Clippy fails on 33 old
places in research code and tests, none in a changed line; `rustfmt` has nothing to say to the changed
lines.

**The merged tree** (`a5a801b25`: this branch with main at `ca7fd5cb0`; MEASURED, author-run):

| What | Passed | Failed | Left out |
| --- | --- | --- | --- |
| `strehl-cli` library | 857 (main's 855 and two new ones) | 0 | 39 |
| `keep-window`, `pits-whole` | 14 | 0 | 3 |
| `strehl-core`, library and test files | 1,234 | 0 | 13 |
| `strehl-gpu`, plain | 11 | 0 | |
| `strehl-gpu`, those that need the card | 33 | 0 | 7: five timings and tools of `timing` and `room`, a timing of the group check, the census |

The 7.5 MP stack against main's program `3b8b01912771`, card and processor: photograph (without the
build's name) and master equal. Peak commit 5,170 to 4,944 MB on the card, 4,590 to 4,100 on the
processor, one run each. Clippy names five places in the six changed files, all in lines that this
branch did not touch, and none in `strehl-gpu`.

The builders' slot was held for 29 minutes in one piece: 17 for the `strehl-cli` tests, 10 for the
`strehl-gpu` tests, 2 for clippy. Another lane could have gone between.

## 5. The prediction for a real whole render

A straight line through the runs at 3.8, 7.5 and 10.8 MP, 16 planes (DERIVED; two standard errors):

| At 60.2 MP | Old | New | Less |
| --- | --- | --- | --- |
| Card, commit | 33.9 ± 1.2 GB | 30.4 ± 1.3 GB | about 3.5 GB |
| Processor, commit | 32.3 ± 2.2 GB | 29.6 ± 1.7 GB | about 2.7 GB |
| Card, working set | 15.2 ± 1.5 GB | 9.9 ± 1.3 GB | about 5 GB |
| Processor, working set | 26.8 ± 0.5 GB | 25.6 ± 1.0 GB | about 1 GB |

- **The cut has a range of its own**, two standard errors, at 61 MP and with 4 decoders: 3.6 ± 1.8 GB on
  the card, 2.7 ± 2.9 GB on the processor. The reviewer, from the same file of runs, gives 3.6 ± 2.2 and
  3.2 ± 3.9. The choice of runs matters: the card's numbered pairs alone give 5.0 ± 2.7. So on the
  processor the made stacks do not prove a saving at 61 MP.
- **How far to trust it.** The line reaches six times beyond its last point. But for the old program it
  can be checked: real renders recorded before held 31.9 to 33.5 GB of commit on the card and 15.4 GB of
  working set, and the line says 33.9 and 15.2. The *difference* has no such check. The table of section
  3 gives 1.9 to 2.9 GB for A to D on the card, and E adds only where the end of the fold was the peak.
  **Plan with 2 to 4 GB for 4 decoders.**
- On the processor these renders hold 26 to 33 GB of real memory in the records, not the 45 to 50 GB of
  the task's text.
- Planes add little: about 6 MB each at 3.8 MP. If that grows with the picture, 150 planes hold some GB
  more than 16; the real renders above, one of them of 135 planes, do not show it. UNVERIFIED.
- **What a render on this PC saves**, at 61 MP (DERIVED from the table of section 3, not measured):

| Render | Decoders | Cuts that act on the peak | Less |
| --- | --- | --- | --- |
| Card, default settings | 16 | A 0.38; D 0.49, only with highlight groups | about 0.9 GB |
| Card, `STREHL_DECODE_THREADS=4` | 4 | A, B, C, D | 2 to 4 GB |
| Processor, default settings | 4 | A 1.4; B 1.0 to 1.5 | about 2 to 3 GB |

- So B is not idle by default: every render on the processor uses 4 decoders. On the card it acts where
  a PC has ten logical cores or fewer, or where the setting asks for few decoders. With 16 the window is
  18, as before.
- The setting itself saves more than the cuts: 18 groups held become 6, some 5.9 GB of frames at 61 MP
  (DERIVED). It costs time where the card is quicker than four decoders; how much was not measured here.

- A desktop's re-stack peaked at 40.9 GB (`integration.md`). Its extra holders were not looked at.

## 6. The rest of the PC: waiting Python tools

MEASURED before the cut: 33 Python programs held 32.7 GB of commit and 4.7 GB of working set. numpy and
scipy each reserve memory for as many threads as the machine has. A tool that only imports `bench` held
1,528 MB; asked for four threads it holds 243 MB. Commit `41ffa3251` sets that in `import bench` and in
the programs of `scripts/`. A reviewer read it, and it is on main. **A correction:** this lane first
said that `scripts/bench` has no matrix product. It has some (`develop.py`, `field.py`, `painted.py`,
`peek.py`, `small.py`, and `pure.py` and `split.py` of the shelf). The reader hashed them at 1, 4 and 32
threads on made arrays: the same bytes.

The suites' parts that start the engine, each with 4 and with 32 threads (MEASURED): `test-bench-replay`
18 OK, `test-bench-p1` 48 OK, `test-bench-m1` 41 OK (one left out by itself), the same with both. The
results of the matrix products that ran there (2 in `p1`, 46 in `m1`) have the same bytes with 4 and 32
threads, and the figures that `p1` and `replay` print are the same. The matrix hashes come from a hook
around numpy; `replay` calls none, so there only the printed figures stand. NOT RUN with the engine:
`test-bench-finish` (two tests skipped) and `test-help` (54 of 55 skipped).

## 7. Left on the table

- **One upload buffer for the group check's two slots** (0.49 GB). It may hold a decoder up while
  another uploads.
- **One upload buffer for frames, not two** (0.49 GB). The same doubt.
- **Settings, no code:** see section 4 for `STREHL_READ_AHEAD_MB=512` and three decoders.
- **Cut E for short stacks** (the reviewer's): a stack of eight highlight groups or fewer keeps them to
  the end of the main pass too, up to 3.9 GB, though nothing wants them after it.
- **A test of its own for D** (the reviewer's): no test stages a frame with a highlight group; only
  whole renders do.
- **The largest row, the two half-stacks' totals.** Two proposals, neither built (ARGUED):
  - *One half at a time.* Fold the even planes, finish them, put their totals into a file (3.6 GB), fold
    the odd planes in the same buffers, finish them, and add the file's totals. Each half meets the same
    planes in the same order, so its sums keep their bits. The glint layer sums over all planes in order
    and would need sums by half, which changes its last bits. Highlight groups shared by two neighbours
    are decoded twice. Saves 3.6 to 4.1 GB.
  - *A fold in tiles.* Fold the upper and the lower half of the picture in two passes, each with a
    border as wide as the coarsest size of detail reaches (about 500 sites). Halves rows 1, 7, 8, 9 and
    10, some 6 GB. Every file is read and decoded twice, and the finish must join the two so that no
    border sample is used.

## 8. Owed

- **Before an install: the timings of rule 51**, in the reviewer's plan. The commit to be installed
  against the same source with `7ba4ad1f6` taken out, both built the same way. A quiet PC, each cell at
  least five times, old and new in turn, `STREHL_FOLD_TRACE=1`, with peak commit, peak working set and
  the PC's load beside each time.

| Axis | Cells |
| --- | --- |
| Stack, 61 MP, four shots | a typical one; one with a highlight group at every plane |
| Render | the first, with the colour preview; a later one |
| Fold and decoders | card, none named (16); card, 4; processor, none named (4) |

- That is twelve cells. Where the new program could be slower, in the order to look:
  1. The processor's fold (B). Trace: `fold thread waiting for decodes`, `decoder threads idle`.
  2. The card with 4 decoders (B). The same two lines.
  3. The card with 16 decoders and a group at every plane (D). `upload (stage)`.
  4. The start of the main pass after a preview (E): its pools are made anew. `hl: companion
     decode+judge`.
  5. The reference tiles (E): the last groups are decoded again. `reference tiles`.
- If B costs time in 1 or 2, give its floor of 8 back in `decode_ahead::window` and keep the rest. That
  returns 1.0 to 1.5 GB.
- A whole real render's peak with this program, against section 5.
