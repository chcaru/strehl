# Candidate 26: the rule of relative evidence and the Plate tool, packaged

> **Status: packaged as `desktop-638aa1ba3679f2ba`. With every switch off and no plate it gives
> candidate 24's pictures (section 4). Timed (section 5): no cost shown in later renders, exports or the CPU fold, by the
> readings fixed beforehand. Installed (section 6).**

Lane `impl/qf-c26`, from main `bcb605ca0`, row `quality-fixes-qf-c26-2026-12-23`. It is main with two parts that had
never been compiled together:

- candidate 25: the rule of relative evidence, off unless `STREHL_PYRAMID_COARSE_EVIDENCE=relative` ([qf-c25.md](qf-c25.md));
- the Plate tool in Develop ([qf-plate.md](qf-plate.md)), which does nothing until a plate is set.

**Nothing becomes a default.** Candidate 25 itself is not installed; the timings it owed run on this package.

## 1. Does main build?

Yes (MEASURED). On `bcb605ca0`, release, `--locked`: both programs of the package, and the whole workspace, with no warning in
the package's build.

**Examples of the command line.** Six did not compile on main: `lightwarn-read`, `blend-render`, `build-demosaic-truth`,
`build-gatefloor`, `cover-reference` and `native-cfa-develop`. No package, test or script of this lane uses them.

- `lightwarn-read` is mended here (`experiments/quality-fixes-2026-12-18/qf-lightwarn/read-light.rs`). It called names of
  the light reading that candidate 24 had changed. Seven lines. The field `range` is gone from the reading, so the example now
  prints the drift over at most 16 planes in its place. It compiles (MEASURED); it was not run.
- The other five are not mended. They fail on names that they do not find (`StillClipped`, a field `body`). The files concerned
  are the same as in candidate 24 (VERIFIED), so this candidate did not break them.

## 2. Tests (MEASURED, on the code of the package)

| Crate | Passed | Failed | Ignored |
| --- | --- | --- | --- |
| strehl-core | 1,181 | 0 | 13 |
| strehl-edit | 277 | 0 | 4 |
| strehl-cli | 772 | 13 | 37 |
| strehl-ui | 2,087 | 0 | 66 |

The 13 are the same ones by name that fail on main without this candidate. The five frozen renders of strehl-cli hold.

## 3. The package (MEASURED; `package26.ps1`, `pkgcheck.py`)

`desktop-638aa1ba3679f2ba`, from this branch's commit `d04dec131` (main and the mended example). The receipt's 9 files match, and
its 1,339 source files are those of the worktree. First 16 of the SHA-256: `strehl-cli.exe` `fc01530b56dd074d`, `Strehl.exe`
`6a674cd2ca852d65`.

`install26.py` is candidate 25's script with this candidate's names and paths. It has two modes, `check` and `install`, and
stops at any other word (VERIFIED by reading). It has not been run in any mode.

## 4. Proofs

**Every switch off, no plate, device fold: candidate 24's masters (MEASURED).** The package's own `strehl-cli.exe`, eight stacks,
whole files compared by SHA-256; every capture folder unchanged.

| Stack | Master, first 16 | Equal |
| --- | --- | --- |
| Close-up | `cc01f466981193a7` | yes |
| Dragonfly | `754588422a1482eb` | yes |
| Green-gold scarab | `704a43aa6ca53337` | yes |
| Green scarab | `af2f8af5f5405132` | yes |
| Green weevil | `20206763fa66fb21` | yes |
| Jewel beetle, pass 1 | `d8cc0d6c4dcadf16` | yes |
| Jewel beetle, pass 2 | `66d7ee0917e0b69e` | yes |
| Blue butterfly | `542524b15043f69c` | yes |

**Exports (MEASURED).** The green-gold scarab with its published edits and the owner's HDR and Web presets:

| Export | Compared | Equal, whole files |
| --- | --- | --- |
| HDR without a plate | candidate 24's command line, this one's | yes, 23,211,125 bytes |
| Web without a plate | the same | yes, 1,963,157 bytes |
| HDR with a plate | this candidate's desktop, its command line | yes, 22,018,010 bytes |
| Web with a plate | the same | yes, 1,736,736 bytes |

The plate is the trial's: 6,762 x 10,143 px, turned 0.7 degrees.

**The desktop (MEASURED).** Every run was headless or offscreen, with a scratch library, cache, settings and `LOCALAPPDATA`.

- It imported the close-up and stacked it by itself: the master is `cc01f466981193a7`, as from the command line.
- Its HDR and Web exports of the green-gold scarab without a plate equal the command line's.
- **The catalogue goes back and forth unchanged** between this candidate and candidate 24, headless, in the orders 26, 24, 26
  and 24, 26, 24: every step opened without an error, saved, and left the same content. The control, a catalogue with another
  format number, is refused and not written, as with candidate 25.
- An older build and the plate's own file were tested by the Plate lane and its review, not again here.

## 5. The timings

`night26.py`, one slot on a quiet PC, 41 cells, none cut and none dropped (MEASURED). Every stack's master equals candidate
24's. The exports without a plate are the same bytes from both programs. Rows: `qf-c26/results/night.jsonl`, in the order they
ran; table: `python -B qf-c26/nsum.py`.

**The reading was fixed before the slot.** Device and export cells: arms within 1 % in the mean are no cost, and the bound on one
stack is really 2 to 4 %. CPU fold: means within 1 % are closed; candidate 26 slower by more than 1 % in both halves is a real
cost; anything else is drift and needs two more pairs.

The driver's compiler was already quiet in the first sampled render (1.4 thousand million cycles), so one `settle` cell was enough.

### 5.1 Later device renders and exports

Mean wall seconds of three runs, shuffled. The error is one standard error of the difference.

| Cell | Candidate 24 | Candidate 26 | Difference | Peak working set, 24 / 26 | Peak private, 24 / 26 |
| --- | --- | --- | --- | --- | --- |
| Close-up, later | 19.88 | 19.55 | -1.7 % (1.3) | 13.0 / 13.0 GB | 28.8 / 28.4 GB |
| Dragonfly, later | 24.36 | 24.16 | -0.8 % (0.4) | 11.8 / 11.9 GB | 26.6 / 26.9 GB |
| Jewel beetle, later | 24.69 | 25.43 | +3.0 % (3.7) | 12.5 / 12.3 GB | 27.8 / 27.9 GB |
| **Later, all three** | 68.93 | 69.14 | **+0.3 % (1.4)** | | |
| Export HDR, no plate | 41.21 | 42.50 | +3.1 % (1.8) | 3.6 / 3.5 GB | 4.0 / 4.0 GB |
| Export Web, no plate | 24.60 | 24.48 | -0.5 % (2.5) | 2.3 / 2.3 GB | 2.6 / 2.6 GB |
| **Exports, both** | 65.81 | 66.98 | **+1.8 % (1.5)** | | |

- **Later renders: no cost in the mean over the three stacks.** Taken one by one, only the dragonfly is within 1 %. The jewel
  beetle's +3.0 % comes from one run of 27.1 s, the first cell after `settle`; its medians differ by 0.4 %. The run is kept in.
- **Export HDR: not within 1 % after three runs a side, so left open here and closed by section 5.3.** The medians differ by 3.0 % as well. The processor time does not follow: 1,026
  against 1,019 s in the mean, 0.6 % less for this candidate. The difference is under two standard errors.

**What a plate costs**, against the same export of this candidate without one:

| Export | No plate | With a plate | Difference | Processor time | Peak working set |
| --- | --- | --- | --- | --- | --- |
| HDR | 42.50 | 42.96 | +1.1 % | 981 against 1,019 s | 3.7 against 3.5 GB |
| Web | 24.48 | 24.06 | -1.7 % | 205 against 228 s | 2.4 against 2.3 GB |

The extra work is the turn by 0.7 degrees and the cut. The plate also leaves fewer pixels to encode, which is why the processor
time falls (ARGUED). Neither difference is larger than the scatter of the runs. The plated files are 36 bytes shorter than
those of section 4 in both formats; the slot writes one-letter author words, the proofs wrote longer ones (ARGUED to be the
cause; the pixels were not compared again).

### 5.2 The CPU fold

The dragonfly with `STREHL_GPU_FOLD=off`, in the order 24, 26, 26, 24.

| Pair | Candidate 24 | Candidate 26 | Difference | Final pass's fold, 24 / 26 | Other programs |
| --- | --- | --- | --- | --- | --- |
| First, both passes folded | 623.0 | 598.9 | -3.9 % | 531.2 / 512.1 s | 0.4 / 0.3 cores |
| Second, first pass kept | 574.4 | 565.2 | -1.6 % | 555.4 / 543.9 s | 6.4 / 6.3 cores |
| **Mean** | 598.7 | 582.0 | **-2.8 %** | 543.3 / 528.0 s | |

Peak memory, both programs alike: 29.6 GB working set and 30.9 GB private in the first pair, 24.0 and 29.0 GB in the second.

- **Candidate 26 is slower in neither half**, so the real cost that the reading asks about is not seen.
- **The slot alone did not close it.** The means differ by more than 1 %, so by the fixed reading this is drift. A faster candidate 26
  is not claimed: no change in the source would explain it.
- The 29 s by which candidate 25 was slower (its record, section 9) did not come back, and the sign turned round.
- **The two pairs did not do the same work.** The first run of each program folded both passes. The second found the first pass's
  measurements kept in its folder and folded one. Within a pair the two programs did the same work.
- **The second pair was not quiet.** Something else used about six cores in both of its cells. Which program is not known: the
  script records the sum only. No render or build of another lane was found, and Windows reported no virus scan.
- The first cell also spent 199 s of processor time in the system, against 85 s in the second. The cause was not looked for.

### 5.3 The two open items, run again

`more26.py`, 16 cells, none cut (MEASURED). The same outputs again: every export the same bytes, every master
candidate 24's.

**HDR export without a plate**, six more runs a side, in the order 24, 26, 26, 24. The reading was fixed
before these runs, over all nine: closed under 1 %, or under two standard errors with the standard error at 1
% or less.

| Runs a side | Candidate 24 | Candidate 26 | Difference | Standard error | Processor time, 24 / 26 |
| --- | --- | --- | --- | --- | --- |
| All nine | 41.12 | 41.54 | +1.01 % | 0.91 % | 1,022 / 1,024 s |
| The six new ones | 41.08 | 41.05 | -0.05 % | 0.72 % | |

**Closed**, by the second clause: the difference is 1.1 standard errors. Peak memory is alike, 3.6 GB working
set and 4.0 GB private.

**CPU fold**, the dragonfly, in the order 26, 24, 24, 26. All four runs did the same work: before each, the
program's kept folder was put back to one same state, in which the first pass's measurements are kept. Each
run folded **one pass, the final one**, so these figures are for one pass. The kept folder was unchanged after
every run. The reading was fixed before: a cost only if candidate 26 is slower by more than 1 % in both new
pairs.

| Pair | Candidate 24 | Candidate 26 | Difference | Other programs, mean, 24 / 26 |
| --- | --- | --- | --- | --- |
| Third | 539.8 | 533.6 | -1.1 % | 0.7 cores / not logged |
| Fourth | 543.5 | 596.4 | **VOID** | 0.8 / 5.6 cores |

**Closed: no CPU-fold cost shown in three pairs; a fourth was spoiled by other load.** Peak memory is alike:
24.1 to 24.2 GB working set, 29.0 to 29.1 GB private.

- **The fourth pair is void, not a result.** Nine other lanes were started during candidate 26's cell. Over
  one core at times, with the mean over the cell: Windows Defender 1.3 cores, `python` 0.8, `git` 0.7, the
  system 0.7, `pwsh` 0.3, `grep` 0.3, `find` 0.1.
- In all three pairs that count candidate 26 is the faster, by 1.1 to 3.9 %. That is not claimed as a
  speed-up.
- The names are missing for candidate 26's cell in the third pair: `busy.py` failed when it wrote its report,
  after the render had ended and its row was saved. It was mended and the rest went on. The coarse count of
  the row gives 0.3 cores for the others.
- The six cores in the second pair of section 5.2 remain unnamed.

## 6. The install

Installed with `install26.py` over candidate 24 (MEASURED). Every switch stays off.

- All nine files of the install folder equal the package's receipt, and the command line names itself
  `desktop-638aa1ba3679f2ba`.
- The background receiver was stopped for 15 seconds or less and runs again, on the same port and with the
  same command line.
- Roll-back copies: candidates 24 and 23 are kept, candidate 22's was deleted. Four single files of the
  archive tool, copies from before earlier installs, were left alone.
- **The way back:** with no Strehl window open and the receiver stopped, copy the files of
  `Strehl-backup-20261223-c24-desktop-f39d9882a937b313` over the install folder, then run the receiver's own
  start script.

**Does the graphics driver compile again for the installed programs?** No (MEASURED, `after26.py`). Two later
renders of the dragonfly with the installed command line, sampled, with scratch settings and folders, gave
candidate 24's master. No sample fell in the driver's compiler. An unsettled driver took 47 to 51 thousand
million cycles there. A third render, of the package's own command line, showed the same.

The three took 58, 88 and 61 s against 30 s for the same sampled render on the quiet PC. That is no figure of
the program: other work held 15 to 22 cores beside them.

What candidate 25 owes before the rule can become a default is in its own record, section 10.
