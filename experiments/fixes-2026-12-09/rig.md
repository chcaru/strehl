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
