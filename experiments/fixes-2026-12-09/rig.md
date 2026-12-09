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
