# Rig lane, night of 2026-12-07

The rig lane of [the night's build](README.md): the owner's items 5.1 (the butterfly at f/8, GA5's
breathing sweep) and 5.3's measurements (does a camera that is only on warm and walk like one that
is capturing; the walk law; whether sentinel planes are worth their minute). Scripts are in
[rig/](rig/); scratch is `C:\strehl-scratch\night\rig`; machine-readable results for the drift and
capture lanes are in `C:\strehl-scratch\night\shared\rig-results.json`.

Subject: the butterfly, unmoved since the owner's f/5.6 stack
`D:\StrehlCaptures\stack-1796590004308-2293` (2026-12-06; 99 four-shot planes 22275..23055 step 8,
0.5 s at ISO 100, highlight groups every second plane at 1/20 s with the 1/200 s reaction, FE 100mm
F2.8 Macro GM + 2x TC, reference focus 22642, 1038 s, camera on 18 min at its start).

## Plan (written before 03:00; no rig contact before then)

1. 03:00: take `rig.lock`; read the thermostat and record it; switch it off; record the host's
   whole state as found (`stack8.py found`).
2. **Arm IDLE** (`warm.py arm idle idle 40`): from a cold camera (plug off at least 30 minutes),
   camera and lamp on, connected and otherwise idle; a probe every 3 minutes at P0 = 22642
   (a 4 s thermometer frame and a 0.5 s frame, single shots) and a 17-frame through-focus sweep
   (P0 +- 40, step 5) at the start, middle and end. Then camera and lamp off for at least 30
   minutes.
3. **Arm CAPTURING** (`warm.py arm capturing capturing 40`): the same probes and sweeps, and between
   them four-shot ladders at the base exposure, continuously, as in a stack (deleted as they land).
4. The butterfly at f/8 through the product path (`stack8.py run 800 655370 65546 65636 -10 f8`):
   1.0 s base, 1/10 s highlight groups, 1/100 s reaction (each the f/5.6 value times (8/5.6)^2 to the
   camera's nearest), both marks 10 units lower (survey section 3.4: best focus 10 to 14 units lower at
   f/8). The camera is warm (40 minutes on).
5. Sentinels (`stack8.py sentinel f8 <folder>`): first, middle and last planes again, four-shot.
6. GA5's breathing sweep (`breathing-sweep.py`, f/22, 27 positions 30 units apart across the plan,
   then the first again).
7. Restore (`stack8.py restore`), thermostat back, `rig.lock` to `capture`.

A camera plug poller (`poll.py`, every 5 s) records the camera's watts, its power age, the phase and
the live-view counter throughout.

## Instruments, checked before the rig (dry checks on the f/5.6 stack)

[rig/measure.py](rig/measure.py) holds the measurements; each was exercised on the owner's f/5.6
butterfly stack before the rig was touched (VERIFIED; commands below, outputs in scratch).

- **Registration** (the survey's `twin-register.py`, unchanged: 512 px tiles, phase of the
  cross-power, similarity about the frame centre). Planted 150 ppm / 80 µrad / (0.40, -0.25) px
  read 148.3 ppm / 80.1 µrad / (0.398, -0.247) px, residual 0.006 px. Member 3 against member 1
  of one four-shot group (same moment, the actuator's one-photosite step) read (-1.05, +0.91) px
  and -1.7 +- 0.4 ppm: the scale floor is about 2 ppm.
  `python rig/dry-check.py D:/StrehlCaptures/stack-1796590004308-2293 <out.json>`
- **Best focus from a through-focus sweep** (per 128-sample tile of the green lattices, the
  cross-spectrum of the two lattices at 0.06-0.15 cycles/px over the squared level, as the survey's
  `aperture-sharpness.py`; each tile's log power fitted with a parabola over **every** sample at or
  above a quarter of its peak, never three points). Planes 40-60 (step 8) as a sweep: 175 tiles
  with the peak inside, FWHM 69 units (the survey measured 68-71 on the scarab). The same sweep
  from member 3 against member 1 (a different sampling phase, so aliasing differs): best focus
  +0.17 +- 0.04 units over 88 paired tiles, per-tile scatter 0.31 units.
  `python rig/dry-check-focus.py D:/StrehlCaptures/stack-1796590004308-2293 <out.json>`
- **Focus offset of one frame** against a measured sweep (linear interpolation of each tile's log
  power, a common gain, L1 over flank tiles): leave-one-out on the stack, each held-out plane told
  4 units higher reads exactly +4.0 more (it follows a known offset); but the planes themselves
  read -1.6 to +1.8 units off their commanded positions (member 3 agrees with member 1 within
  0.35, so this is the plane, not the estimator's noise: ARGUED, the lens's move-to-move
  positioning scatter, or interpolation over the 16-unit gap the held-out plane leaves). A first
  version (a fitted parabola extrapolated down the flanks, Huber with a moving scale) read -6, +5
  and +25 units on the same frames and was discarded. Consequence: the sweeps' whole-curve fits
  are the focus measurement; a single probe's reading is a secondary track with about +-1 unit of
  scatter.
- **Hot photosites** on the unlit ground: the butterfly fills most of the frame (the render log:
  subject 89 %, background 5 %), so the ground is the darkest 3 % by a 65 px mean, shrunk by 20 px
  (2.4 % of the frame; 4.6 DN, sigma 2.5 DN at 0.5 s), and a hot site must be isolated (4 x its
  four nearest same-colour neighbours' excess) as well as over 8 DN in three 4 s frames. A mock
  arm whose thermometer frames were ordinary frames selected 779,000 "sites" under the survey's
  rule (its darkest quarter takes in the subject here); hence the change.
- **The whole arm analysis** ([rig/warm-analyse.py](rig/warm-analyse.py)) run on a mock arm made
  from the stack ([rig/dry-check-arm.py](rig/dry-check-arm.py)): probe 1 = member 3 read
  (-1.07, +0.89) px, -1.0 ppm; probe 2 = probe 0 read 0; sweep from member 3 read +0.17 +- 0.04.

CLI for renders: built in this worktree at 6e5da304a (`cargo build --release --locked -p
strehl-cli`, 5 m 39 s, NASM from `%LOCALAPPDATA%\bin\NASM`).
