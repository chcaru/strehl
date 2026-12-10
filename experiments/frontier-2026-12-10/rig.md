# Frontier 2026-12-10, rig lane: the night's captures on the new scarab

Ledger row `frontier-rig-2026-12-10`. Root-run. Drivers in [rig/](rig/) (`fr.py`, `rigx.py`, `night.py`
copied from the long-base test, `seq1.sh`, `seq3.sh`, `still.py`, `look.py`); scratch
`C:\strehl-scratch\frontier\rig` (logs, `captures.json`, reductions); captures moved from
`D:\StrehlCaptures` to `C:\strehl-scratch\frontier\caps` as they finish (they are this lane's own test
captures, kind `survey`), to be deleted when the round's numbers are written.

## Subject and state as found (01:36)

- Camera off, lamp off, plan 62630..62855 step 8 (the long-base test's), heater Heat 21 C, error
  correction on, managed power on. Recorded in `found.json` / `found-connected.json`; restored at the end.
- The lens woke at its stored position 23055 (the butterfly's), where the new subject is a green blur.
  A coarse single-shot sweep (56000..63450 step 250) and a finer one (54500..58500 step 100) found it:
  **a green scarab seen from the front and above, the head far and the pronotum near.** Head: focus
  54500 (front edge, right of the frame, with setae and an eye) to about 58500; pronotum (smooth, glossy)
  from about 57500 to 61250 and beyond; elytra further left, out of focus throughout. More than 6700
  focus units of depth: about 340 planes at a step of 20. The head's cuticle is finely wrinkled and
  punctured (good texture) and slopes about 1.3 focus units per photosite across the frame.
- At f/8, ISO 100, 3.2 s the in-focus head reads about 1500 DN (green), the pronotum's sheen 3500-4600 DN,
  99.99th percentile 11800 DN, a few sites at the container top: a bright subject with no hard glints.

## Timeline

| Time | What | Tag(s) in `captures.json` |
| --- | --- | --- |
| 01:37 | camera and lamp on (cold start), managed power off | |
| 01:40-01:46 | one RAW at 23055; coarse and fine focus sweeps (ISO 800, 0.4 s) | shot, coarse, fine |
| 01:46-01:49 | flats: the fully defocused field at 23055, six single RAWs per exposure at ISO 100 (3.2, 0.8 s), 320 (1, 0.25 s), 800 (0.4, 0.1 s), 3200 (0.1 s) | flat-iso* |
| 01:49-01:51 | darks, lamp off, four single RAWs per exposure: ISO 100 (3.2, 1, 0.4 s), 320, 800, 3200 | dark-iso* |
| 02:01-02:05 | stillness, house awake, heater running: six four-shot groups at 56500 at each of 0.1 s ISO 3200, 0.4 s ISO 800, 1 s ISO 320, 3.2 s ISO 100 | stillA-* |
| 02:16-02:19 | lamp series: 60 identical single RAWs of the defocused field, one every 2 s | lamp-series |
| 02:30 | heater off (verified: mode OFF) | |
| 02:30-02:35 | stillness, house asleep, heater off: the same four settings | stillB-* |
| 02:35-02:39 | ISO 100 bracket at 56500, four-shot, 1/250, 1/60, 1/15, 1/4, 1, 4, 15 s, twice (asked by the veil lane, withdrawn while it ran; kept for the 4 s and 15 s stillness points) | skirt-f8 |
| 02:39-02:54 | **lost**: the host refused the 121-plane dense run ("Stack needs up to 81.77 GB including headroom; only 59.57 GB is free") without starting it and the driver waited for a sequence that never began. Driver now fails within 25 s on a refusal and captures dense stacks in chunks of about 30 planes, each moved to C: as it ends. | |
| 02:55-03:10 | dense through-focus stack, f/8, 1 s, ISO 100, 56140..56860 step 6 (121 planes, four chunks), four-shot, no ladder | dense-f8 |
| 03:10-03:22 | the same at f/5.6, 0.5 s, 56080..56860 (131 planes) | dense-f56 |
| 03:22-03:36 | the same at f/7.1, 0.8 s, 56140..56860 | dense-f71 |
| 03:36-03:46 | f/8 again at a quarter of the shutter time (0.25 s), the same 121 positions | dense-f8-quarter |

(continued below as the night goes)

## Focus repeatability (MEASURED, `rig/focusrep.py`, `rig/focusrep_an.py`, `rig/results-focus-repeat.json`)

Fourteen single RAWs (ISO 800, 0.4 s, f/8), each its own run because the host takes the positions of one
run in one direction only ("each plane is approached from the same side"; a mixed list is refused with
409): 56500 twice, then 56500 again after a trip to 56000, to 57000, to 54600 and to 58500, and after
frames 6 units below and above it.

**Gauge.** The head's surface crosses the plane of focus at an angle, so a focus change moves the sharp
strip sideways. Per row band, the log ratio of fine-detail energy between a frame and the first frame
cancels the scene's texture and leaves a straight line in x whose slope is the strip's movement over its
squared width; a per-band constant from the night's fine sweep (56400 and 56600 against 56500) turns it
into lens focus units. A whole-image translation is measured by phase correlation and its effect removed
(a planted 2 px translation reads 2.00 px). Two of sixteen row bands pass the linearity test (+-200 units
against +-100 within 25 %) and are used. **Planted control: the frames commanded -6 and +6 units read -6.2
and +6.4 against their neighbours.** A first gauge that cross-correlated the energy profiles read those
frames as +-1 (the texture pins the peak) and was discarded.

| Visit to 56500 | Came from | Focus read, units | Image translation x / y, px |
| --- | --- | --- | --- |
| 1 (reference) | | 0 | 0 / 0 |
| 2 | 56500 (no travel) | -0.46 +- 0.22 | -0.07 / -0.22 |
| 3 | 56000 | +0.37 +- 0.17 | +0.13 / -0.33 |
| 4 | 57000 | +0.36 +- 0.30 | +0.08 / +0.36 |
| 5 | 54600 | -1.87 +- 0.37 | -1.61 / +0.01 |
| 6 | 58500 | -1.31 +- 0.15 | -1.41 / +0.20 |
| 7 | 56494 | -1.08 +- 0.14 | -1.66 / +0.17 |
| 8 | 56506 | -0.53 +- 0.04 | -1.58 / +0.62 |

- **The lens returns to a commanded position within about one focus unit** (sd 0.76 over eight visits,
  +-0.5 after trips of 500 units). Against the steps in use (6 to 20 units) plane spacing inside a
  monotonic run can be taken as commanded.
- **A long excursion leaves a mark.** After the trip to 54600 (1900 units away) the focus came back 1.3
  to 1.9 units short and the image 1.4 to 1.8 px to the side, and the sideways shift stayed for the
  remaining frames. A plane retaken after the host has travelled far (error correction, deferred
  retakes) therefore arrives displaced by more than a pixel; the alignment must place it by measurement,
  not by its neighbours.
- The image moves 0.045 px per focus unit at 1050 px right of centre (the sweep's +-100 unit frames sit
  -4.5 and +4.4 px from 56500): 21 ppm of scale per unit, the breathing the engine fits at runtime.
- Evidence is thin in one respect: two row bands, one subject, one night. The +-6 control is what makes
  it usable.

## The product-path stack of the head (MEASURED; `rig/render.py`, pictures in the round's picture folder)

`D:\StrehlCaptures\stack-1796903300319-8919`: 55760..56780, step 20, 52 planes, four-shot, f/8, ISO 100,
2 s base and a 0.2 s highlight group on every second plane, through the product path (marks, step, start).
Capture 721 s (13.9 s a plane). It covers a slab of the head only: the pronotum and elytra are outside its
range by design (the full subject does not fit the disk, see below).

Rendered with engine `3fa3a84c3` under the desktop's settings, GPU fold: 42.2 s wall, 52 / 52 frames folded
in 24.9 s. The engine's own report on this stack bears out two of the lanes' findings on a subject they did
not design their tests on:

- **Restoration.** Fitted cutoffs R / G / B 0.414 / 0.464 / 0.534 cycles/px, where the optics lane's
  model-free figure for f/8 at this focus distance is 0.38 for green. The Detail line reads "target 0.70 px
  chosen of 0.70-0.35, designed rise x4.84: even the widest target exceeds the budget [1.70], so it is
  used" (red: noise power in 0.30-0.50 cycles/px x2.88 delivered).
- **Highlight groups.** The measured base-to-rung ratio is 10.03 to 10.12 against the commanded 10: the
  lamp between a base group and its rung, absorbed by the ratio fit as the photometric lane says.

What the picture shows (`product-overview.png`, four native 400 px crops): the head's cuticle is sharp and
carries a regular pattern of dots at about 4.5 px pitch (0.22 cycles/px) that follows the cuticle's
polygonal cells, a demanding and useful target in the middle band; the ground is black; the lit area's
median is code 132 of 255 (this subject has no hard glints, so the default places it well). At 100 % the
dots are resolved with visible grain between them.

**A lost graphics device ends a render.** The first attempt died 3 minutes in: the graphics driver logged
errors (`nvlddmkm` 153) while a lane's GPU job filled the card (30.2 of 32.6 GB), the engine reported
"Parent device is lost" from the alignment's probe read-back, panicked on several threads, stayed alive
for minutes and exited with an abort (wall 379.6 s, exit 3221226505). Nothing was written. The second
attempt, with the card free, is the result above. Log kept for the plan (`product-device-lost.log`).

## What each capture is for

| Capture | Lane | Question |
| --- | --- | --- |
| flats, darks | exposure, veil | gain and read noise per ISO, the conversion-gain switch, rows and columns, hot sites, the halves step |
| lamp-series | exposure, photometric | how the lamp's output moves over two minutes |
| stillA, stillB, skirt-f8 | exposure | detail kept by shutter time, awake against asleep; drift between members |
| dense-f8 / f56 / f71 | fusion, colour-focus, optics, photometric, learned | through-focus transfer per frequency and per channel at three apertures on one subject; decimation (step 6 against 12, 24, 48); apertures at equal capture time |
| dense-f8-quarter | fusion | "planes are photons": every plane at a quarter of the shutter time against every fourth plane at the full time |
| product | census (root), all | what the current build makes of the current subject through the product path |

## Results

The measurements made from these captures are in [exposure.md](exposure.md) (sensor model, lamp,
stillness, the capture plan) and in the lanes' records. Rig-side findings:

- **Free space on D: caps the depth of a stack, and the admission rule makes the cap about three times
  tighter than the disk.** The host counts every RAW of a planned run at twice the largest file the
  receiver has stored in its session, never above the camera's limit of 160 MiB (`capacity.rs`
  `frame_bound`). Tonight it stood at that limit, 168 MB a frame: one poorly compressible frame anywhere
  in the receiver's session sets it for everything after (tonight's ISO 3200 archives are 76-77 MB; ISO
  100 archives of this subject are 44-53 MB, darks 21 MB). So with 55-60 GB free a run of more than about 350 frames is
  refused: 85 four-shot planes, or 58 with a highlight rung on every second plane. In a session of ISO
  100 frames only the bound is about 100 MB a frame (about 140 planes). Either way this subject, which
  is 340 planes deep at a step of 20 (about 65 GB as stored, without highlight groups), cannot be shot
  whole on this disk today. MEASURED (stored sizes per capture: `caps`; refusal: the host's message).
- A refused `capture_positions` leaves the sequence id unchanged and the phase `complete`; a scripted
  client must read the message.
