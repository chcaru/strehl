# Rig lane, night of 2026-12-09 (fix round)

The rig lane of [the fix round](README.md) (ledger row fix-rig-2026-12-09). Owner's authorisation
(2026-12-09 ~00:50): the rig, the Pi controller, the camera, the light and the heater, "but make
sure the heater is turned back on when done and that the camera and light are both off when done";
"the house should be still after 2:30am". Staged by the owner: a matte black PLA 3D-printed part
(fine print lines) and a new cleaned razor blade on the right of the view, both angled, the lens
brought as close as it goes (closest focus).

Scripts are in [rig/](rig/); scratch is `C:\strehl-scratch\sw\rig`; owner-facing crops in
`C:\strehl-scratch\sw\shared\rig`. Every rig action is in the session log below and, machine
readable, in `C:\strehl-scratch\sw\rig\series.jsonl`.

## Plan (written before 02:30; no camera contact before then)

Order, from 02:30, holding `C:\strehl-scratch\sw\locks\rig.lock`:

0. Host state as found (`night.py found`, camera off); thermostat read and recorded, then **off**
   (`night.py heater off`). A one-time scheduled task `StrehlRigWatchdog-2026-12-09` (07:30,
   [rig/watchdog.py](rig/watchdog.py)) switches the lamp and camera off and restores the thermostat
   if `rig.lock` still exists then (fail-safe; deleted at the end of a normal night).
1. **Warm-up idle law** (`night.py arm 36 180`): from cold (camera off since 2026-12-08 20:27), the
   camera plug on, connected, lamp on, managed power off; a coarse single-shot focus survey
   (57000..63450 step 300, 1/4 s, f/5.6, ISO 100) and a fine one (+-300 step 50) find P0 (median
   best position over textured tiles, `focus.py`); then warm.py's probes every 3 minutes at P0 (a 4 s
   thermometer frame and a 1/4 s base frame, single shots) and three sweeps (P0 +- 72, step 8,
   19 frames) at the start, middle and end. Otherwise idle (live view only). Poller (`poll.py`, 5 s)
   throughout; thermostat's room temperature read every 10 minutes. Analysis: `warm-analyse.py` and
   `hot.py` against the 2026-12-07 arms. The focus surveys at its start (about 35 frames in the
   first 3 minutes) are recorded as a deviation from a pure idle arm.
2. **R1** (`night.py r1 CENTRE T0`): four-shot sweeps, 30 positions 6 units apart centred on the PLA's
   print lines, ISO 100, shutter T0 x (N/5.6)^2: f/5.6, 6.3, 7.1, 8, 11, then **f/11 at T0 with ISO
   400** (an added arm: the same exposure time as f/5.6, so sway inside the exposure is the same and
   only the aperture differs; at closest focus a 1 s group kept 0.53 of B3 against 1/4 s in the
   audit), then f/5.6 again (repeat control). T0 from the idle arm's base frames: PLA texture well
   above noise, the razor's body not clipped. Each run reduced in the background as it lands
   (`reduce.py`: the audit's shared unit per group plus crops of the razor edge and the PLA) and its
   RAWs deleted.
3. **M1** (`night.py m1 START END STEP 800 T`): one real stack through the product path (marks, step,
   start; highlight groups as found, scaled to the base), about 30 planes through focus at f/8; kept.
4. **R2/R3** (`night.py r2 800 10 P1 P2 P3`): at three positions inside the in-focus range, 10 rounds
   each of a 1/30 s ISO 800 group (the frozen reference) then 1/8, 1/4, 1/2 and 1 s groups at ISO
   100, f/8 (the product's default aperture), four-shot; reduced per position, RAWs deleted.
5. Exposure-lane requests, if any, if time and disk allow. F1 is skipped (no empty ground staged).
6. `night.py restore` (the camera's settings and the plan as found), `night.py safe` (lamp off, camera
   off through the host, verified from the plugs), `night.py heater restore` (verified by reading
   back), `rig.lock` deleted, watchdog task deleted.

Disk: D: had 96 GB free; four-shot groups are 0.3-0.4 GB. R1 is about 210 groups and R2 150; each
run is reduced and deleted as it lands, so at most two or three runs sit on D: at a time. Kept: M1
and the reductions (about 2-3 MB a group).

## Instruments, checked before the rig

Each was exercised before the camera was touched (VERIFIED; scratch `C:\strehl-scratch\sw\rig\dry`).

- **Reduction** ([rig/reduce.py](rig/reduce.py)): the audit's shared unit, imported unchanged from
  `experiments/audit-2026-12-08/capture` (`common.decode`, `register.member_residuals`,
  `bands.assemble_greens`, `bands.pair_powers`, `bands.lattice_powers`), one `.npz` a four-shot group
  with the audit's keys plus crops of named ROIs (both assembled greens and member 0's CFA) and the
  clip mask. On 30 groups of the close weevil (`stack-1795476520452-8651`, read only):
  `python rig/reduce.py D:/StrehlCaptures/stack-1795476520452-8651 <dry>/weevil --rois <rois> --workers 5 --limit 30`
  -> 30 of 30, 1.5-3 MB a group, 26-87 s a group per worker (the host was busy with other lanes:
  CPU 96 %), about 2 GB of memory a worker. `--plant-blur 0.5` (control only) blurs both greens.
- **R1 analysis** ([rig/r1-analyse.py](rig/r1-analyse.py)) on those 30 groups given as two arms
  (identity): every ratio 1.0000 and every shift 0.00 (mechanics).
- **Planted blur** (`reduce.py ... --plant-blur 0.5`: scipy's discrete Gaussian, sigma 0.5 px, on
  both assembled greens): against the unblurred arm, R1's tile medians read B1 0.929 +- 0.001,
  B2 0.730 +- 0.002 (ratio of sums 0.928 / 0.732); the 0.02 cy/px rings summed over all groups read
  B1 0.933, B2 0.757, B3 0.357 against the kernel's own transfer weighted by the subject's spectrum
  0.932, 0.757, 0.326. The planted shift reads -0.11 / +0.36 units (B1 / B2; truth 0). **B3 on this
  subset (planes 1-30 of the close weevil, one group's B3 SNR about 1) is noise-limited**: tile
  medians 0.46, the three-groups-near-the-peak sum 1.20, both unusable; B3 is quoted tonight only
  with its bootstrap error and where the per-group SNR allows. R2's ratio of means over six
  "rounds" read B1 0.933, B2 0.733, B3 0.171 (`r2-analyse.py` on a planted layout,
  `dry/build-r2.py`); identity read 1.0000 in every band.
- **Slanted-edge MTF** ([rig/edge.py](rig/edge.py) `selftest`): planted edges with a known MTF
  (diffraction x pixel aperture x Gaussian) at 5-85 degrees, photon and read noise: the MTF at
  0.1-0.5 cy/px reads within 0.031 of the truth (about +0.02 at 0.1-0.2: the ESF's +-24 px window
  cuts the diffraction tails). **One edge cannot separate diffraction from blur**: a joint
  (N_eff, sigma) fit trades one for the other (planted 22 / 0.3 px read 11.1 / 1.1 px), so a single
  arm gives only an upper bound on N_eff (sigma held at 0: 11.3 for 11.6, 21.7 for 22). **A pair of
  edges at the same exposure time and apertures in a known ratio does** (shared sigma, N in the
  ratio): planted 11.6 / 0.4 read 11.0 / 0.43; 11.6 / 0 read 11.1 / 0.15; 13 / 0.7 read 12.0 / 0.73
  (N_eff 5-8 % low, sigma up to 0.15 px high). This is why R1 adds the f/11 arm at the f/5.6 shutter.

## Session log

(times local, 2026-12-09)

- 01:05 watchdog task `StrehlRigWatchdog-2026-12-09` created (07:30, acts only if `rig.lock` exists).
- 02:30:00 `rig.lock` taken. **Found** (`night.py found`): camera plug off, lamp off, disconnected,
  managed power ON, marks unset (start/end 0), step 8, settle 500 ms, highlight groups every second
  plane (1/20 s, ladder 1/200 s, react on), error correction on (2 retakes), subject outline the
  butterfly's (reference focus 22642).
- **Thermostat** read before any change (02:30:02): `selected_mode 1` (Heat), `target_c 21`,
  `indoor_c 21`, `equipment_state 0`. 02:30:07 switched **off** ("Verified mode: OFF"); read back
  `selected_mode 0`, target 21. Recorded in `heater-found.json`; to be restored to Heat.
- 02:30:17 **camera plug on** (cold: off since 2026-12-08 20:27, about 6 h); connected 8.5 s later,
  USB 5000 Mbit/s; the lens woke at 51048 and the host returned it to 23055. The camera read, before
  any change, f/5.6, 1.6 s, ISO 100, four-shot (`found-connected.json`). 02:30:25 **lamp on**;
  managed power off for the session. Poller (5 s) and thermostat reader (10 min) running.
- 02:30:27-02:31:13 coarse single-shot focus survey (22 frames 57000..63300 step 300, f/5.6, 1/4 s,
  ISO 100): every textured tile peaks at 62700. 02:31:29-02:31:58 fine survey (13 frames
  62400..63000 step 50): PLA (left two thirds, print lines nearly horizontal) best at 62700, the
  razor's bevel at 62650, the blade body right of it 62800-62850. **P0 = 62700.** The two surveys
  (35 single frames in the first 100 s) precede the probes; the arm is otherwise idle.
- 02:32:23 probe 0 (1.9 min on); 02:32:24-02:33:04 sweep 0 (P0 +- 72, step 8, 19 frames).

- 02:35-03:05 probes 1-11 every 3 minutes (4.9 ... 34.9 min on), sweep 1 at 20.1 min (02:50:22),
  sweep 2 at 35.1 min (03:05:23-03:06:04). 03:06:04 idle arm ended (12 probes, 3 sweeps). The camera
  plug drew 3.9-4.6 W; live view about 6.2 frames/s while idle (poller).
- 03:06:05 **R1 began** (`night.py r1 62690 0.25`): f/5.6 1/4 s 03:06-03:08:38 (152 s for 30
  four-shot groups, 6.9 GB), f/6.3 1/3 s 03:08:39-03:11:19, f/7.1 0.4 s 03:11:20-03:14:05, f/8 1/2 s
  03:14:06-03:16:52, f/11 1 s from 03:16:53. EXIF of an f/6.3 frame: ExposureTime 0.3 (1/3),
  FNumber 6.3, ISO 100, "FE 100mm F2.8 Macro GM OSS + 2X Teleconverter", 200 mm, **ShutterCount 2,
  ElectronicFrontCurtainShutter Off** (electronic shutter: no wear; VERIFIED with exiftool).
- 03:15 **memory incident (mine)**: three background reductions (15 workers, 22 GB) beside another
  lane's render (`strehl-k1.exe`, 21 GB) left 2.2 GB free. I stopped my three reducers (resumable;
  their processes only) at 03:16 and changed `reduce.py` to run one reduction at a time (a lock
  file) with 3 workers; memory free rose to 32-51 GB. Nothing else was touched.
- R1 continued: f/11 1 s 03:16:53-03:20:36 (222 s), f/11 1/4 s ISO 400 03:20:36-03:23:35, f/5.6
  1/4 s again 03:23:35-03:26:05. All seven sweeps 62600..62774 step 6, four-shot, 30 groups each.
- 03:23 the idle arm's 35 single-shot runs deleted after `warm-analyse.py` (6.7 GB).
- 03:26:17-03:31:23 **M1** (`night.py m1 62505 62895 13 800 0.5`): a plan stack through the product
  path (marks 62505 and 62895, step 13, f/8, 1/2 s, ISO 100, highlight groups every second plane at
  1/20 s with the 1/200 s rung, react on, error correction on), camera on 56 min at its start:
  **`D:\StrehlCaptures\stack-1796815577662-6379`**, 31 planes, 31 base and 32 highlight groups,
  252 RAWs, 11 GB, 306 s. Kept.
- 03:31:27 **R2/R3 began** (`night.py r2 800 10 62660 62700 62740`). Position 62660: ten rounds
  03:31:30-03:38:18 (each round = one four-shot group at 1/30 s ISO 800, then four four-shot groups
  at 1/8, 1/4, 1/2, 1 s ISO 100, all at the same position; about 40 s a round).
- 03:38-03:43 **stall (mine)**: `r2` held the capture until fewer than two reductions ran, and the
  reductions were now serialised by the lock, so the rig sat idle (camera and lamp on, live view).
  03:43:20 I stopped my `night.py r2` process (between runs; host phase complete), added
  `RIG_DEFER_REDUCE` (reduce afterwards with `night.py r2reduce`) and restarted it; it skipped the
  recorded 62660 block and began 62700 at 03:43:25.
- 03:43:25-03:50:04 R2 position 62700, 03:50:05-03:56:43 position 62740, ten rounds each. R2 done:
  30 rounds, 150 four-shot groups. 03:57 `night.py r2reduce` queued (behind the R1 reductions).
- 03:57:00-04:01:40 **calibration for E1** (`calib.py`, the installed desktop
  desktop-91a4c3304971948c headless on a scratch copy of the Capture settings; owner's window not
  open): stages sweep 1.7 s, test 39.7, survey 48.2, compare 202.3, return 277.8, done 279.1. Aperture
  compare left **f/8** ("finest detail x1.38 over f/5.6; f/11 not judged (0 tiles)"). It filled the
  exposure with **base 3.2 s ISO 100** and a highlight ladder 2 s / 1/5 s (every 2nd plane), plan
  62486..63005 step 15 (in focus 62543..62948, core 62664..62858). Its kept survey run (3.0 GB)
  deleted. The advice JSON itself (accept / highlight_pass / body_first rows) is not in
  `tools.calibration` of this build's snapshot; only the filled exposure is recorded.
- **E1 parameters (ARGUED):** T_cal = 3.2 s is over 1/8 s, so ISO 3200 (x32): T_cal = 1/10 s;
  T_short = the ladder's short rung 1/5 s / 32 = 1/160 s (the 2 s rung is 0.7 stop under the base,
  no use as a tier); T_hi = nearest 4 x T_cal = 0.4 s. 16 planes 62630..62855 step 15, f/8.
- 04:02:43 **E1 began** (`night.py e1 62630 15 65546 65696 16 3200`). 04:02:46-04:08:14 E1 ran:
  **`D:\StrehlCaptures\stack-1796817766087-6379`**, 16 planes, 16 base groups (0.4 s) and 32
  highlight groups (1/10 s, 1/160 s) on every plane, 192 RAWs, 16 GB. Kept.
- **Error correction switched itself off** in both kept stacks: M1 at its 9th group
  (`error_correction_off`, "no check from the PC within 15 s", highlight reactions off) and E1 at its
  first group (same reason). The receiver alone was running (no desktop window), CPU at 95-99 % from
  other lanes and my reductions. MEASURED (events.jsonl); cause UNVERIFIED.
- 04:08:20 `night.py restore`: every setting OK against found-connected.json except the start/end
  marks (found unset, now 62630/62855; the host has no "clear mark" command).
- 04:08:35 `night.py safe`: lamp off, camera shut down then supply off. 04:08:54 read back
  **camera off 0.0 W, light off 0.0 W**, host disconnected. VERIFIED.
- 04:09:01 **heater restored**: `t6_local.py heat`, "Verified mode: HEAT"; read back selected_mode 1
  (Heat), target 21 °C, indoor 20 °C, equipment heating. VERIFIED.
- 04:09:11 pollers stopped (`poll.stop`), watchdog task StrehlRigWatchdog-2026-12-09 deleted,
  **rig.lock deleted**. The rig is done; reductions (CPU only, one at a time, 3 workers) continue.

**The scene** (fine survey's best frame, `focus-fine-idle-best.png`): the razor's cutting edge runs
diagonally (x = 0.554 y + 4488 in active photosites, about 29 degrees from the columns); left of it
a narrow dark gap, then the PLA; right of it the bevel (about 160 px wide, grind marks across it),
then the blade body. At native scale the cutting edge is serrated by the grind marks and the bevel's
brightness ramps up over 40-50 px (`edge-look.png`): **not a clean knife edge**. The slanted-edge
reading on a single frame's lattices gave line residuals of 3-26 lattice px and meaningless MTFs, so
the edge MTF is demoted to a secondary, relative reading (the ratio of two apertures' edge spectra
cancels the object); the band powers on PLA tiles and on the bevel band (grind marks: fine,
high-contrast texture) are the primary R1 measurement. Levels at 1/4 s, f/5.6, ISO 100 (probe 0,
`levels.py`): PLA median 135-166 DN, p99.9 3000-4800 (print-line glints); bevel median 94-136,
p99.9 1100-2600; frame max 13645. **T0 = 1/4 s** (the audit's close-weevil exposure; at 1/2 s the
print-line glints would reach the clip, and f/11 would need 2 s at closest focus).

## Results

### 1. Warm-up while idle, from cold, at closest focus (MEASURED)

`python rig/warm-analyse.py series.jsonl poll.jsonl idle warm-idle.json sites.npz` (scratch
`C:\strehl-scratch\sw\rig`), 02:30:17-03:06:04: camera on, live view, lamp on, heater off; one
f/5.6 1/4 s ISO 100 single shot at 62700 every 3 minutes (12 probes) and a 19-frame focus sweep
(62628..62772 step 8) at 2.1, 20.1 and 35.1 minutes. Placement is the probe's fitted shift / scale
/ rotation against probe 0 on the most textured 256 px tiles (control: a planted shift read back
within 0.003 px, scale within 1 ppm). Camera plug 3.9 W mean (3.8-3.9 quartiles); live view
6.2 frames/s while idle.

| min on | ty px | tx px | scale ppm | rot µrad | focus units (probe) | rate px/min |
| --- | --- | --- | --- | --- | --- | --- |
| 1.9 | 0 | 0 | 0 | 0 | -0.8 | |
| 4.9 | -3.24 | -1.14 | 59 | 26 | 3.6 | 1.14 |
| 7.9 | -4.01 | -2.08 | 113 | 43 | 6.7 | 0.40 |
| 10.9 | -4.02 | -2.60 | 132 | 47 | 9.5 | 0.17 |
| 13.9 | -3.24 | -2.72 | 168 | 65 | 12.4 | 0.26 |
| 16.9 | -2.19 | -2.93 | 202 | 75 | 15.5 | 0.36 |
| 19.9 | -1.89 | -3.36 | 232 | 75 | 18.1 | 0.17 |
| 22.9 | -1.01 | -4.58 | 243 | 101 | 20.0* | 0.50 |
| 25.9 | 0.33 | -4.71 | 267 | 97 | 20.0* | 0.45 |
| 28.9 | 1.03 | -5.24 | 297 | 116 | 20.0* | 0.30 |
| 31.9 | 2.31 | -5.50 | 319 | 115 | 20.0* | 0.43 |
| 34.9 | 3.70 | -5.47 | 347 | 119 | 20.0* | 0.46 |

\* the probe's focus reading is clipped at the edge of its 20-unit grid; the sweeps carry it on.
Focus from the sweeps (paired tiles' best-focus change against sweep 0): **+15.5 ± 0.1 units at
20.1 min, +25.7 ± 0.2 at 35.1 min** (530 tiles; quartiles 14.2-17.6 and 24.0-28.6).

- **It did not settle in 35 minutes.** The image walked 1.1 px/min at first, slowed to 0.17 px/min
  at 11 minutes, then **reversed in y and kept moving at 0.3-0.5 px/min to the end** (y -4.0 ->
  +3.7 px between 11 and 35 min). Scale grew almost linearly, about 10 ppm/min (347 ppm at 35 min,
  i.e. 1.6 px at the frame corners), and focus crept about 0.7 units/min the whole time, with no
  sign of an asymptote (the exponential fits are degenerate: ty's time constant runs to its 200-min
  bound; scale tau 32 ± 6 min, focus tau 14 ± 2 min from the probes alone).
- **Against the earlier arms** (`rig/idle-compare.py`, 2026-12-07 laws at life size, weevil): idle
  then settled under 0.2 px/min in **6 min** (-4.97 + 8.33 exp(-t/1.96)), capturing in **13 min**
  (-8.36 + 9.66 exp(-t/6.3)). Tonight's idle walk is still at 0.4-0.5 px/min at 35 min. The first
  10 minutes look like the old idle law (the same -4 px in y, settling by ~10 min); the later
  reversal does not.
- **ARGUED, not separated:** the heater was off (room 21.5 -> 20.5 °C over the arm, thermostat
  log every 10 min), so the late, slow, roughly linear walk, scale and focus creep can be the
  stand and lens cooling with the room, on top of the camera warming; and closest focus with the
  2x converter magnifies any subject-side motion about 2-3x against life size. One arm cannot split
  room from camera. The warm-up thermometer (hot-site dark excess) had no unlit ground to read
  (PLA and razor fill the frame), so `hot.py` was not run and there is no camera-temperature proxy.
- For a stack: at 0.4 px/min and 0.7 units/min, a 5-minute stack moves about 2 px and 3.5 focus
  units end to end (DERIVED from the table); placement absorbs the shift; the focus creep is a
  quarter of a 13-15 unit step.

### 2. R1: aperture at closest focus (MEASURED unless marked)

Seven sweeps, 03:06-03:26, each 30 four-shot groups at 62600..62774 step 6, ISO 100, exposure
scaled with the f-number to the camera's nearest shutter; f/11 repeated at 1/4 s ISO 400 (same
light, a quarter of the time) and f/5.6 repeated last. Reduced per group with the audit's shared unit
(`rig/reduce.py`: two-green cross power per 256 px tile, B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50
cy/px; 37 x 24 tiles), then `python rig/r1-analyse.py r1.json r1 classes.json r1-results.json
--edges edge1,...,edge5 --edge-guess edges.json` (scratch). Per tile and band a Gaussian + constant
through-focus fit; a tile counts if its B2 peak lies 2 steps inside the sweep and above 8x one
group's noise. Ratios are sums over the same tiles of the mean of the three groups nearest the
peak, against f/5.6 (first sweep), bootstrap s.e. 0.002-0.02. `bands.py` divides each tile's
power by its own level squared, so these are ratios of contrast power; the arms' levels differ
from f/5.6's by 1.06-1.07x (shutter steps and nominal f-numbers), which the normalisation absorbs.
PLA class: 466-474 tiles.

| arm | shutter | B1 kept | B2 kept | best focus B2, drift-corrected | B2 FWHM (units) | B2 S/N one group | member rms px |
| --- | --- | --- | --- | --- | --- | --- | --- |
| f/5.6 | 1/4 s | 1 | 1 | 0 | 93 | 94 | 0.144 |
| f/6.3 | 1/3 s | 1.25 | 1.16 | -28 | 100 | 109 | 0.139 |
| f/7.1 | 0.4 s | 1.60 | 1.63 | -42 | 93 | 162 | 0.133 |
| **f/8** | 1/2 s | **1.79** | **1.75** | -48 | 105 | 121 | 0.172 |
| f/11 | 1 s | 1.61 | 0.71 | -61 | 200 (wider than the sweep: extrapolated) | 95 | 0.249 |
| f/11 ISO 400 | 1/4 s | 1.62 | 0.71 | -66 | 205 | 27 | 0.183 |
| f/5.6 repeat (+17.5 min) | 1/4 s | 1.03 | 0.99 | +10.0 raw | 100 | 100 | 0.169 |

- **f/8 is the best aperture here for B1-B2**: +79 % B1 and +75 % B2 contrast power over f/5.6,
  f/7.1 close behind (+60/+63 %); f/11 loses B2 (0.71) and doubles the through-focus width. The
  repeat control holds to 3 % (B1 1.03, B2 0.99), so steps of 10 % and more are real. This agrees
  with the desktop's own aperture compare run at 03:58 ("f/8: finest detail x1.38 over f/5.6",
  left at f/8) and with the 2026-12-05 scarab finding (f/7.1-f/8 beat wide open).
- **Best focus moves with aperture**: B2's peak sits 28, 42, 48 and 61-66 units nearer the low end
  at f/6.3, f/7.1, f/8 and f/11 than at f/5.6 (corrected for the 0.57 units/min creep the repeat
  measured: f/5.6 moved +10.0 units in 17.5 minutes; corrected with B2's own rate). At f/8 that is
  three to four 13-15 unit planes: a focus range surveyed at one aperture and captured at another is
  off by that much. Shift s.e. 0.2-0.5 units; the drift correction assumes a linear creep (ARGUED).
- **Time is free at f/11 for B1-B2**: 1 s at ISO 100 and 1/4 s at ISO 400 give the same contrast
  (1.61/0.71 and 1.62/0.71); the long exposure gains the expected S/N (95 against 27, x3.5 for x4 light).
- **B3 is not measurable on this scene at these levels.** One group's B3 S/N is +0.2 to +1.3 at
  f/5.6 and -0.5 to +0.7 at f/8 and f/11, and it does **not** vary with focus (the same at 90
  units out of focus as at the peak; per-group table from the reduced files), so it is a bias or
  noise floor, not optics; at f/11 its sum is negative (-0.77 of f/5.6's), which no optical signal
  can give (UNVERIFIED cause; the matte black PLA sits at 135-166 DN). The B3 ratio columns in
  `r1-results.json` must not be read as detail.
- **PLA against the razor: not available.** The blade body is in focus at 62800-62850, beyond the
  sweep (centred on the PLA as the brief asked), so no razor tile has a peak inside it; the bevel
  band yields 0-2 tiles. The slanted-edge MTF fails its own quality gate on every crop (straight-line
  residual 6-15 px: the edge is serrated by grind marks and its bevel ramps over 40-50 px), so there
  is **no edge MTF and no N_eff measurement** tonight. DERIVED instead: with N_eff = N(1+m) and m
  about 2 at closest focus with the 2x converter, f/8 gives N_eff about 24 and a diffraction cutoff
  of 3.756/(0.55 x 24) = 0.28 cy/px, below B3; f/11 about 0.21, inside B2, matching f/11's B2 loss.
  The earlier measured N_eff 13.1 at f/5.6 (other framing) would put f/8's cutoff at 0.36.
- Crops: `C:\strehl-scratch\sw\shared\rig\r1-<roi>-strip.png` (pla1-3, edge1/3/5; native
  384 px, mean of the two assembled greens, one display transform per ROI from f/5.6; order f/5.6,
  6.3, 7.1, 8, 11, 11 ISO 400, f/5.6 repeat; each arm at the ROI's own B2 best focus; the edge
  crops sit at the sweep's end, 62774, short of the blade's focus). `r1-<roi>.json` lists groups.

### 3. R2/R3: exposure time at closest focus, f/8 (MEASURED unless marked)

30 rounds (ten at each of 62660, 62700, 62740), each one four-shot group at 1/30 s ISO 800 (the
frozen reference) then four-shot groups at 1/8, 1/4, 1/2 and 1 s at ISO 100 at the same position.
147 of 150 groups reduced (round 8's long run and round 9 at 62700 were not: their reduction was
stopped when the root's host-quiet.lock appeared at 04:41; the three runs, 2.0 GB, are still on D:).
`python rig/r2-analyse.py r2.json r2 r2-results.json`: tiles with no clipped sample in any group of
the block and frozen B1 above 8x noise (669-722 tiles); kept = mean contrast power of every long
group of one exposure over the mean of every frozen group (ratio of means, bootstrap s.e.).

| exposure | B1 kept (3 positions) | B2 kept | B2 S/N one group | member rms px |
| --- | --- | --- | --- | --- |
| 1/30 s ISO 800 (frozen) | 1 | 1 | 4.5-5.5 | 0.13-0.16 |
| 1/8 s ISO 100 | 0.98 / 0.99 / 0.98 | 0.96 / 1.02 / 0.99 | 18-23 | 0.10-0.13 |
| 1/4 s | 0.97 / 0.97 / 0.97 | 0.94 / 0.94 / 0.94 | 35-41 | 0.12-0.14 |
| 1/2 s | 0.98 / 0.97 / 0.98 | 0.97 / 0.95 / 0.97 | 65-74 | 0.12-0.17 |
| 1 s | 0.97 / 0.98 / 0.97 | 0.94 / 0.98 / 0.94 | 72-143 | 0.15-0.18 |

B1 s.e. 0.004-0.01, B2 0.015-0.04. Placebos: frozen against the next round's frozen 1.000 (B1) and
0.997-1.007 (B2); each long exposure against itself one round later 0.997-1.010 (B1), 0.99-1.05
(B2); frozen first half against second half 0.99-1.01 (B1), 0.98-1.04 (B2).

- **At f/8 and closest focus, 1/8 s to 1 s keep the same B1 and B2.** Every long exposure sits
  2-3 % (B1) and 2-6 % (B2) under the frozen group, and the shortfall does not grow from 1/8 s to
  1 s (1 s against 1/8 s: B1 0.97-0.99, B2 0.96-0.99, within 2 s.e.). Sway inside the exposure is not
  visible in B1-B2 up to 1 s here. The common offset is between ISO 800 and ISO 100, not a time
  effect (ARGUED: it is flat in time; its cause is not separated).
- **S/N gained:** B2 S/N of one group doubles with each stop, 18-23 -> 35-41 -> 65-74, then 72-143
  at 1 s (the 1 s step gains less at 62660 and 62740, 1.6x and 1.1x: clip-matched tiles, so not
  clipping; UNVERIFIED cause). Against the frozen reference (ISO 800, 1/30 s: 0.27 of 1 s's light)
  1/2 s at ISO 100 gives about 14x the S/N power.
- **B3 kept: not measurable.** B3 S/N is -0.24 to +0.18 in every exposure, frozen included; the B3
  placebos read 1.1-1.7 ± 0.2-0.5. At f/8 at this magnification B3 lies at or beyond the
  diffraction cutoff (section 2, DERIVED), so the series cannot test the exposure lane's B3 model;
  that needs f/5.6 or a brighter, finer subject.
- Calibration advice for this framing (asked for by the exposure lane): base **3.2 s ISO 100 at
  f/8**, highlight ladder 2 s and 1/5 s; the stillness check's longest still exposure was not read
  (no desktop session was up apart from the pass).

**150 of 150 (lane fix-e1m1, 2026-12-09 ~05:50; MEASURED).** The three unreduced 62700 runs were
reduced (`night.py r2reduce 62700`; the partly reduced -1796816936437 finished with the same
`reduce.py` arguments) and deleted from D:, and `r2-analyse.py r2.json r2 r2-results.json` rerun
(the 147-group file kept as `r2-results-147.json`). Position 62700 now has 10 rounds (681 tiles):
kept B1 0.99 / 0.97 / 0.97 / 0.98 and B2 1.02 / 0.94 / 0.95 / 0.98 at 1/8, 1/4, 1/2, 1 s, every
value within 0.004 of the 147-group figures; over the three positions B1 0.98 / 0.97 / 0.98 / 0.97,
B2 0.99 / 0.94 / 0.96 / 0.95 (ratio of means; unchanged to two decimals). The table and conclusions
above stand.

### 4. M1 and E1 (kept for the other lanes)

- **M1** `D:\StrehlCaptures\stack-1796815577662-6379`: product-path plan stack, f/8 1/2 s ISO 100,
  62505..62895 step 13, 31 planes, 31 base and 32 highlight groups (1/20 s, 1/200 s), 10.5 GB.
- **E1** `D:\StrehlCaptures\stack-1796817766087-6379`: f/8 ISO 3200, 62630..62855 step 15,
  16 planes, base 0.4 s plus highlight groups 1/10 s (T_cal) and 1/160 s (T_short) on every plane,
  15.4 GB. Neither is rendered or analysed here (the exposure lane reads E1 read-only).
- In both, error correction switched itself off early ("no check from the PC within 15 s").

## End state and disk

- **Camera off, light off** (host power read-back 0.0 W each, 04:08:54), **heater Heat, 21 °C**
  (read back 04:09:05), rig.lock deleted 04:09:11, watchdog task deleted, pollers stopped. VERIFIED.
- Written to D: tonight about 120 GiB; deleted after reduction 91.8 GiB; **left: 27.9 GiB** (M1
  10.5, E1 15.4, three unreduced R2 runs 2.0).
- Scratch left in `C:\strehl-scratch\sw\rig` (2.1 GB): reduced groups `r1/` (1.2 GB) and `r2/`
  (0.9 GB) for review, the logs, `series.jsonl`, `poll.jsonl`, the results JSONs and the focus maps.
  Dry-check data, RAW temp and the audit temp are deleted. Owner crops in
  `C:\strehl-scratch\sw\shared\rig` (6.3 MB).
