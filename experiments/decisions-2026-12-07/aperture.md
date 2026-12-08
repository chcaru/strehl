# Aperture lane: f/8 by default, calibration chooses (2026-12-07)

The owner's items 2 and 3.3 of [the decisions](README.md):

> 2. f/8 looks good as the default. ... not sure if there are ever cases when f/8 or some other
>    aperature would be better -- would be good for calibration to auto select correctly based on
>    all this.
>
> 3.3. [measuring the aperture offset at calibration] if it's worth it and gives an image quality
>      improvement, yes.

Hard constraint (3.2): nothing that costs shutter wear.

Scripts: [aperture/](aperture/). Results (JSON): [aperture/results/](aperture/results/). Scratch:
`C:\strehl-scratch\day\aperture`. Both butterfly stacks were read only (each archived RAW restored to
scratch, read and deleted).

## Outcome

| What | State |
| --- | --- |
| `strehl aperture-check` (engine) | Built, pushed 11d3a846c. Tests (9), clippy clean on its files. |
| f/8 as the default, by calibration | Built, pushed 26a092250 (desktop + data in strehl-capture). The host is unchanged: no Pi deploy. |
| Calibration compares f/5.6 and f/11 and keeps the sharpest | Built in the same commit. Flow tests: one command per frame, arms deleted. **Run on the rig (section 6): chose f/8, as the direct sweeps did; the compare added 52.5 s.** |
| 3.3, the offset measured at calibration | Measured by every compare and used inside the pass. **Not stored as a lens table:** no image-quality gain to claim (below). |
| Rig validation | Done 2026-12-07 14:06-14:21 (the owner allowed a daytime test). ShutterCount still 2; captures deleted; host restored and read back (section 6). |

## 1. Shutter wear: none

VERIFIED: every rig frame read so far has `ShutterCount` 2 and `ElectronicFrontCurtainShutter` Off.
That covers four-shot frames 1 and 400 of the butterfly stacks (2026-12-06/07), and one-shot and
four-shot test and positions runs from 2026-11-23 and 2026-11-24 (`stack-1795467615919-8651` and
`stack-1795481648910-8651` are one RAW a plane), all "Sony Uncompressed 14-bit RAW":

    exiftool -s -ShutterCount -ElectronicFrontCurtainShutter -SonyRawFileType -ExposureTime <restored ARW>

ARGUED: the counter counts mechanical actuations. Two weeks of thousands of frames, in both modes,
without it moving means the rig shoots on the electronic shutter. Each calibration's compare adds
18 single RAWs, and none is kept (they are read and deleted). Under (3.2) these are measurement
frames, not wear. The rig session reads the counter again on tonight's frames.

## 2. When could another aperture beat f/8?

**Physics (DERIVED).** Measured N_eff is 13.1 at f/5.6 (the owner's lens and 2x converter on the
A7CR). The diffraction cutoff, 1/(lambda N_eff) at 0.55 um and 3.76 um pitch, is 0.52 cycles/px at
f/5.6, 0.37 at f/8 and 0.27 at f/11. At 0.175 cycles/px (the middle of the fine band, 0.10 to 0.25)
the diffraction MTF alone is 0.58, 0.42 and 0.23.

- **f/5.6 against f/8.** Diffraction alone would favour f/5.6 by 1.4x. Measured, f/8 is 1.29x better
  (below), so wide open the converter's aberrations cost at least 1.8x in this band. The lens is
  aberration-limited wide open.
- **f/11 against f/8.** Diffraction alone costs f/11 0.55x. f/11 could only win if f/8 still lost
  more than 1.8x to aberrations. Survey 2's scarab showed f/8 to f/11 falling as diffraction
  predicts (`experiments/improvement-opportunities-2026-12-05`, section 3.4). f/11 buys depth, not
  detail.
- **Where f/8 could lose: magnification (ARGUED, UNVERIFIED).** All the evidence is at lens
  positions 20,000 to 23,400 (about life size). The owner uses the lens out to 63,487 (closest
  focus, 2.83x). N_eff grows about as (1 + m), so at 2.83x f/8's N_eff nears 36 and its cutoff
  falls to about 0.19 cycles/px, inside the fine band. Diffraction then dominates, and f/5.6 may
  win. No data exists there.
- **Subject (ARGUED).** Clipping and texture change how many tiles can be judged, not which aperture
  is sharper. The check reports "could not tell" rather than guess.

So f/8 is right everywhere measured, and the one plausible exception (high magnification) is
exactly where nothing has been measured. A check at the subject's own magnification is worth its
18 frames.

**Correction (2026-12-07, fixes lane; the paragraphs above are left as written).** The physics
paragraph does not predict this estimator's readings, and its own rig data show it. With N_eff
13.1, 18.7 and 25.7 at f/5.6, f/8 and f/11, diffraction alone gives f/11 / f/8 = 0.55 at 0.175
cycles/px (DERIVED, recomputed). The check read 1.008 +- 0.012 and 1.012 +- 0.010 on the rig's
dense sweeps, the same as the f/8 repeat (1.009), and 0.940 +- 0.004 in the calibration pass
(section 6). Survey 2's scarab finest ring read 0.947, against 0.26 from the same model. For
diffraction alone to give 0.94 at 0.175 cycles/px, f/8's N_eff would have to be about 4.3. At
about life size it cannot be below about 16 (N (1 + m)), so diffraction at the stated N_eff is not
what limits the band this check measures (DERIVED, `experiments/software-round-2026-12-07/fixes/neff.py`).
Possible causes are the measured N_eff (13.1 may not hold at these lens positions), focus sampling
(a tile's best plane falls between planes 8 units apart, which costs the shallower aperture more)
and the two biases that favour the narrower aperture (aliasing about 2 %, 128 px tiles about 5 %).
None is separated here (UNVERIFIED). Three statements above rest on the model and are withdrawn as
derivations:
- "diffraction alone would favour f/5.6 by 1.4x", and so "aberrations cost at least 1.8x";
- "f/11 costs 0.55x" and "f/8 to f/11 falling as diffraction predicts";
- the magnification argument's numbers (N_eff near 36 at 2.83x; cutoff 0.19 cycles/px). Whether f/8
  loses at high magnification remains an open, unmeasured question, as it was.

f/8 stays the default on the measurements alone. The check now requires a narrower aperture to beat
a wider one by about 10 % rather than 5 %, so the biases cannot choose it
(`experiments/software-round-2026-12-07/fixes.md`, item 2).

**Data: the butterfly** (`D:\StrehlCaptures\stack-1796590004308-2293` at f/5.6, 0.5 s, and
`stack-1796648455445-2293` at f/8, 1 s; 99 planes 8 apart each; f/8 registered (6, 10) px over by
`powers.py offset`, even crop).

The estimator is survey 2's: the cross power of the two green lattices per 128 px tile and ring,
over the squared level. Per tile, a Gaussian through-focus fit on 0.06 to 0.15 cycles/px, each
ring's height taken at the tile's own best focus, and amplitude = sqrt(sum arm / sum reference).
f/8 over f/5.6, MEASURED:

| Variant (128 px tiles) | Tiles | Fine 0.10-0.25 c/px | Mid 0.03-0.10 | By ring |
| --- | --- | --- | --- | --- |
| B: clean tiles (no clipped green sample in any frame of either arm) | 322 | **1.292 +- 0.006** | 1.095 | 1.057 1.056 1.144 1.252 1.338 1.383 |
| C: B, median of per-tile ratios | 322 | | | 1.06 1.06 1.144 1.253 1.346 1.386 |
| E: B, member 3 (another sampling phase) | 322 | 1.293 +- 0.006 | 1.095 | |
| F: B, dim / bright half | 161 / 161 | 1.289 / 1.298 | | |
| A: clipped tile-frames left out of each fit instead | 1225 | 1.039 +- 0.012 | 1.092 | 1.121 ... 0.997 |
| The engine (`strehl aperture-check`), whole stacks | 300 | **1.281 +- 0.009** | 1.097 | 1.063 1.060 1.146 1.243 1.325 1.363 |

Variant A is a failing design, kept as the counter-example. Leaving clipped frames out of a fit
removes the brighter arm's near-focus frames, which drags its peak down: 1.04 at 128 px tiles and
0.955 at 256 px. The engine therefore judges only clean tiles. 256 px tiles left 24 clean tiles
(1.305 +- 0.011), 128 px tiles 322.

    python aperture/powers.py run <stack> <out.npz> 1,3 <dy> <dx>        (STREHL_TC=64)
    python aperture/variants.py <f56.npz> <f8.npz> <out.json>
    strehl aperture-check --arm 560=<f/5.6 stack> --arm 800=<f/8 stack> --reference 560 --shift 800=6,10

**Short sweeps reproduce the whole stack (MEASURED).** In Python, 67 windows (7 to 25 frames, 8 or
16 apart, all along the stack) read f/8 over f/5.6 from 1.23 to 1.37. Two controls stayed near 1:
member 3 against member 1 of the same frames read 0.988 to 1.009, and even against odd frames
0.987 to 1.016 (`variants.py windows`).

The engine was also run in the calibration's own geometry: a 25-frame f/8 cluster 8 apart against
nine f/5.6 frames, centred 11 units higher (the table's offset). Results by arm spacing:

| f/5.6 arm | Six places along the stack: f/8 over f/5.6 | Tiles judged |
| --- | --- | --- |
| 9 frames 16 apart | 1.25 to 1.37; one place could not tell (10 tiles) | 10-45 |
| **9 frames 24 apart (0.6 sharp depths, built)** | **1.24 to 1.32** | **16-88** |
| 11 frames 16 apart | 1.24 to 1.31 | 15-63 |

f/8 was chosen at every place, and the halves control read 0.994 to 1.006
(`aperture/short-arms.py`, results `engine-short-arms-*.json`).

## 3. What was built

**Engine:** `strehl aperture-check --arm <f>=<run> ... --reference <f> [--window <f>=<lo>..<hi>]
[--json]` (`crates/strehl-cli/src/aperture-check-cmd.rs`):

- It uses a radix-2 FFT of its own (no FFT crate in the workspace) and 64-sample lattice tiles.
- Tiles must be lit (over the 40th percentile of the reference's brightest frame) and clean (no
  green sample at 0.94 of white in any frame of any arm).
- A tile counts only with a good fit in both arms: R^2 over 0.6, the peak one spacing inside, two
  frames each side, and the width off the grid's ends.
- Errors come from a bootstrap over tiles.
- **The control:** the reference's even and odd frames are two sweeps of one aperture and must agree
  within max(3 sigma, 5 %).
- **Choice:** among arms with 12 or more tiles, the widest aperture within max(2 sigma, 5 %) of the
  best (the same detail for less exposure). Otherwise "could not tell", and the reference is kept.
- **Reason line**, e.g. "f/8: finest detail x1.29 over f/5.6; f/11 no better and twice the
  exposure".
- `--shift` and `--stride` exist only for reading stacks taken apart. A calibration needs neither.

Tests cover the FFT against a direct DFT, level invariance, noise staying out of the cross power, a
planted Gaussian blur's transfer (the failing input), a planted peak, the choice and tie rule, the
failed control, all-clipped tiles, and shot selection.

**Where the default lives:** in the desktop's calibration pass, not on the host. The camera keeps
whatever aperture it last had, which is the owner's. Setting f/8 on its own at host start would
change a held exposure behind the owner's back.

- `AperturePreference::owners_macro()` in `crates/strehl-capture/src/focus_offset.rs` (beside the
  focus-offset table): f/8, compare f/5.6 and f/11, for "FE 100mm F2.8 Macro GM OSS + 2X
  Teleconverter". A host that names no lens is taken as the owner's.
- **Held.aperture:** set when the owner picks an aperture (picker or reuse), cleared by New
  capture. When held, the pass measures at the owner's aperture and compares nothing; the readout
  says "as you set it".
- **Pass start (stage `aperture`):** before the sweep, the camera goes to f/8. The exposure the pass
  puts back at the end follows the light, highlight groups follow too, and held marks move by the
  focus offset (`aperture::change_from`). Nothing the pass fills becomes held.
- **Compare stage** (after the survey, before Return), for each neighbour:
  1. The camera goes to that aperture (one command a frame), then one RAW a plane.
  2. Nine positions 3 cluster spacings apart (0.6 sharp depths), centred on the busiest position
     plus the table's offset, at the survey's long shutter times (f / f_ref)^2 (4 s at most).
  3. The run comes back unread (`Calibration::Switching { arm: true }`); the last arm sets
     four-shot again.

  Then `strehl aperture-check` reads the arms against the survey's kept cluster (its focus window),
  and the arms' runs are deleted.
- **When another aperture wins:** the camera is left at it, and the survey is restated for it
  (`measure::at_aperture`). Bounds move by the measured focus shift (the table's when its error is
  3 units or more), every advised shutter scales by the light, and the sharp depth and suggested
  step scale by the measured width ratio. The fill, the column's markers and the staleness check
  then read it unchanged. The survey's calibration result is put back on the workspace (the plan
  reads it) restated the same way.
- **When the compare fails:** nothing is compared, the arms are deleted, and the survey's aperture
  and result come back. A stop also puts the survey's aperture back.
- **Readout row "Aperture":** the verdict and what it read ("9 RAWs each at f/5.6 and f/11 against
  the survey's 31 at f/8; 48 tiles, 72 s"), or why nothing was compared. The "Plan" row says "set
  f/8, ..." when the pass changed it. The picker's hover text and `docs/desktop-control.md` (stages
  `aperture`, `compare`; the snapshot's `aperture` block) say the same.
- Tests in `capture-aperture-pass-tests.rs` drive the pass's aperture stage and a whole compare
  through the workspace's own poll against a detached host. They check:
  - one command per frame;
  - the arm positions and shutters;
  - four-shot set again by the last arm;
  - the arms' folders deleted;
  - the survey's aperture and result restored;
  - the readout row.

  Unit tests cover the restated survey, the verdict, the engine's arguments and the row.
- Checks run: strehl-ui 1697 passed; strehl-capture 119; clippy `-D warnings` clean on strehl-ui
  and strehl-capture. strehl-cli's crate-wide clippy fails on 8 lib and 34 lib-test lints in files
  this lane did not touch; none are in `aperture-check-cmd*.rs`.

**Cost per calibration:** 18 single RAWs, 0 mechanical actuations, two aperture changes and one
extra one-RAW/four-shot switch. On the rig the compare took 52.5 s (section 6, MEASURED, one pass). The engine read the butterfly's 34-frame
geometry in about 2 s and the two whole stacks in 12 s, but host-quiet.lock was not held, so these
are indications, not timings.

## 4. Item 3.3: the offset, measured but not stored

Every compare measures each arm's best-focus shift against the survey's aperture: the median over
tiles of the difference in fitted peaks, with its error. On the butterfly the whole stacks read
-11.0 +- 0.5 units f/8 against f/5.6 (the table says -11.5). The 67 Python windows, though, read from -4 to
+16 units along the stack (`focus_shift_units_median`, `python-windows-t64.json`). Two stacks taken an hour apart carry
the focus creep the night measured (about 0.27 units a minute), so the shift and the creep cannot
be separated from these data (ARGUED).

Image quality:

- The pass now surveys at the aperture it keeps, f/8 in every case measured, so the offset does not
  enter its bounds at all.
- Only when the compare chooses another aperture does the measured shift move the bounds, and it is
  used then.
- A 2-unit error in a 69-unit-wide peak costs about 0.2 % of the end plane's power (DERIVED, Gaussian
  peak). That is far under anything visible.
- Storing per-lens measured offsets would replace the scarab table for guide frames and marks on a
  new aperture, with no image-quality gain to show.

So the measured shift is used inside the pass and kept in the readout's check JSON (`compared[].
focus_shift`), but not written into `capture-focus-offsets.json`.

## 5. The rig session's plan (written before the rig was touched)

The butterfly is left on the rig. Nothing below needs the Pi redeployed (the host's code is
unchanged). Commands are in `aperture/rig.py` (scratch `C:\strehl-scratch\day\aperture\rig`).

1. `python rig.py found`: the host's whole state as found.
2. `python rig.py direct 22640`. Camera and lamp are switched on if off (lamp: 150 s wait), then one
   RAW a plane. Sweeps of 25 positions 8 apart:
   - f/8 at 1 s (`f8a`);
   - f/5.6 at 0.5 s, 12 units higher (`f56`);
   - f/11 at 2 s, 2 lower (`f11`);
   - f/8 again (`f8b`, the same-aperture control across minutes).

   100 RAWs, about 7 minutes.
3. `python rig.py check <worktree strehl.exe>` reads the sweeps three ways:
   - **dense**, all frames: the direct verdict;
   - **pass geometry**, f/5.6 and f/11 every third frame (nine 24 apart);
   - **repeat**, f8b against f8a, which must read 1.00 within its error.
4. The product path. A headless desktop built from this worktree
   (`scripts/strehl-control.py launch --capture --capture-settings <scratch copy of capture.json>`,
   with LOCALAPPDATA in scratch so the lens memory and offsets stay out of the owner's) runs
   `calibrate`, which is a whole pass:
   - live sweep, test pair (2 RAWs), survey (about 45 RAWs), compare (18 RAWs);
   - one proof plane (one four-shot group, plus its highlight group if the plan has them);
   - 8-10 minutes.

   Its `capture.tools.calibration.pass.aperture.check` must choose what step 3's dense verdict
   chooses. This step runs only if the owner's desktop window is closed or the root agrees: the pass
   moves the lens and fills the host's plan.
5. `python rig.py shutter <strehl-raw-archive.exe> <exiftool>`: ShutterCount on each sweep's first
   RAW (expected 2 throughout).
6. `python rig.py delete`, and the headless pass's kept survey run: every test capture deleted
   (they are survey runs created after `found`).
7. `python rig.py restore`, plus the plan's step and settle: marks, exposure, highlight groups,
   aperture, focus, shot count, error correction, managed power, lamp and camera plug, all as found.
   The default changes how calibration behaves, not the camera, so the camera's aperture is put back
   as found.

In all: about 165 single RAWs and 4 to 8 four-shot frames (the proof), **0 mechanical actuations**,
about 30 to 40 minutes. The thermostat is not needed (short sweeps; each tile is fitted at its own
best focus) and will not be touched.

## 6. The rig session (2026-12-07, 14:06 to 14:21)

The owner said "you can probably do a test calibration run right now", so the root granted
`rig.lock` at 14:06 and lifted the 03:00 wait. It was daytime; the thermostat was not touched and
nothing read the indoor temperature. The subject was the butterfly, unmoved. The owner's desktop
window was not open: only the installed capture receiver ran, which `calib-pass.py` checked before
it launched. Results are in [aperture/results/rig-2026-12-07/](aperture/results/rig-2026-12-07/).

**Found** (14:06): camera plug off, disconnected, lamp off, managed power on, error correction on,
marks 22275 and 23055, step 8, highlight groups every second plane. At its first connection, before
anything changed it, the camera read f/5.6, 0.5 s, ISO 100, four-shot, lens at 23055
(`found-connected.json`). Managed power was switched off for the sweeps (each run would otherwise
wait for the lamp) and put back by the restore.

**Direct sweeps** (`rig.py direct 22632`, 14:09 to 14:14 after the lamp's 150 s): 25 single RAWs
each, 8 units apart, with f/8 centred at 22632.

| Sweep | Exposure | Positions | Wall |
| --- | --- | --- | --- |
| f8a | f/8, 1 s | 22536..22728 | 73 s |
| f56 | f/5.6, 0.5 s | 22548..22740 | 58 s |
| f11 | f/11, 2 s | 22534..22726 | 97 s |
| f8b | f/8, 1 s | 22536..22728 | 72 s |

**Read** (`rig.py check`, the worktree's release `strehl.exe`, MEASURED). The table gives each arm
against f/8 as arm / f/8, so below 1 means f/8 is sharper.

| Reading | Control (f8a even/odd) | f/5.6 / f/8 fine | f/11 / f/8 fine | Verdict |
| --- | --- | --- | --- | --- |
| dense, all 25 frames | 1.001 | 0.728 +- 0.011 (33 tiles; f/8 x1.37) | 1.008 +- 0.012 (33; a tie) | f/8 |
| pass geometry (f/5.6 and f/11 every third frame) | 1.001 | 0.747 +- 0.016 (31; x1.34) | 1.012 +- 0.010 (32; a tie) | f/8 |
| repeat, f8b against f8a | 1.001 | | f8b 1.009 +- 0.008 (36) | (reads 1.00, as it must) |

The f/5.6 focus shift read +18.0 +- 0.6 units (the table's +12 is what the sweep was centred on;
the peak stayed inside it). f/11 read +1.0 +- 1.0. f/11 ties with f/8 on these 33 tiles, and the
tie rule keeps f/8, the wider aperture with the same detail, at half the exposure. Only 33 of
about 1,040 clean tiles were judged, because a tile's peak must fall a spacing inside a 25-position
sweep in both arms. The tiles are those near the sweep's middle, not the whole subject.

**The product path** (`calib-pass.py`: the worktree's release `strehl-ui.exe`, headless, on a
scratch copy of the Capture settings, deleted afterwards; the owner's settings folder was not
written, checked by modification time). `calibrate` ran the whole pass:

| Stage | Began (s) | Took (s) |
| --- | --- | --- |
| sweep (live view) | 0.6 | 38 |
| light (wait to 150 s on) | 38.6 | 112 |
| test pair | 150.4 | 9.5 |
| survey | 159.9 | 124 |
| **compare** (18 RAWs, aperture changes, `aperture-check`, arms deleted) | **284.1** | **52.5** |
| return | 336.6 | 1.2 |
| done | 337.8 | |

The camera was already at f/8 (the last sweep), so the `aperture` stage passed in under a second.
The compare's verdict, MEASURED on the survey's cluster (29 RAWs at f/8) against the 9-RAW arms
(control 0.999, 1,060 clean tiles, the engine 2.7 s; the desktop's own `compare_seconds` 53.0), was "f/8: finest detail x1.21 over f/5.6; finest detail x1.06 over
f/11":

- f/5.6 / f/8: 0.826 +- 0.011 on 321 tiles, shift +15 units;
- f/11 / f/8: 0.940 +- 0.004 on 317 tiles, shift -5 units.

The camera was left at f/8 (`aperture.before` 800, `left` 800). **The pass chose what the direct
sweeps chose.** Its ratios differ (x1.21 against x1.37; f/11 x1.06 against a tie). They are judged on ten
times as many tiles (321 against 33), around the busiest depth 22523 rather than 22632, so on a
largely different part of the subject (ARGUED: subject dependence, not estimator error; both
controls read 1.00). The choice is the same either way. The compare arms were deleted by the desktop; the pass's kept
survey (2.7 GB) was deleted by `rig.py delete-pass`.

**Its time: 52.5 s** (MEASURED, one pass, wall clock from the snapshot's stage changes at 1 s
polling). That is 16 % of the 338 s pass, or 23 % excluding the lamp's wait. No proof plane ran
before the driver shut the session (proof `results` empty, not running), so the proof was not
observed in this session (UNVERIFIED here; it is not this lane's change).

**Shutter** (`rig.py shutter`, exiftool on each sweep's first RAW): ShutterCount 2 on all four,
ElectronicFrontCurtainShutter Off, Sony Uncompressed 14-bit RAW (VERIFIED). The count was 2 before
and is 2 after 100 sweep RAWs, the pass's survey and test pair, and its 18 compare RAWs.

**Deleted:** the four sweeps (1.59, 1.51, 1.66, 1.59 GB) and the pass's survey (2.69 GB). Nothing
started after 14:06 remains on `D:\StrehlCaptures`.

**Restored** (`rig.py restore`, 14:21). While the camera was still connected, each setting was read
back before the next step (the helpers wait for the host to report the value and fail otherwise):

- f/5.6, 0.5 s, ISO 100;
- highlight groups;
- marks 22275 and 23055;
- four-shot, error correction on;
- lens at 23055;
- managed power on.

Then the lamp off and the camera plug off. The host's state afterwards equals the state as found
in every field: phase, connection, plan (every key, including step, settle and subject), program,
highlight groups, error correction, managed power, lamp and camera plug. The lock was then removed.
