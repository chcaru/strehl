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

| 03:46-03:48 | focus repeatability: 14 single RAWs, 56500 revisited after travel of 500, 500, 1900 and 2000 units, and 6 units either side | focus-repeat |
| 03:48-04:00 | product-path stack of the head: 55760..56780 step 20 (52 planes), f/8, 2 s, 0.2 s rung on every second plane | product |
| 04:00-04:15 | dense through-focus stack at 3.2 s, step 13, the same span as `dense-f8` (56 planes, two chunks): the equal-time partner of the 1 s stack | dense-f8-long |
| 04:15-04:18 | lamp series 2 (the lamp on for 2.4 hours) | lamp-series-2 |
| 04:18-04:28 | the product stack again at f/7.1, 1.6 s, 1/6 s rung | product-f71 |
| 04:28-04:30 | lamp off: darks at ISO 400, 500, 640 (0.4 s, four each) and three four-shot dark groups at ISO 100, 2.5 s; lamp on again at 04:30:17 | dark-iso400, dark-iso500, dark-iso640, dark4-iso100 |
| 04:30-04:32 | lamp series 3, begun one second after the re-light | lamp-series-3 |
| 04:32 | heater restored (Heat, 21 C; verified) | |
| 04:34-04:38 | stillness after the restore: 0.4 s, 1 s, 3.2 s, six groups each. A failed design (the furnace stopped at an unknown moment); kept only as a hint | stillC-* |
| 04:38-04:40 | lamp series 4 | lamp-series-4 |
| 04:40 | heater off | |
| 04:42-04:50 | furnace test at 3.2 s: thirty groups at 56500, heater restored by schedule at +163 s, thermostat logged every 6 s; furnace running from 04:44:41 | stillD-100-3.2 |
| 04:54 | heater off | |
| 04:55-04:57 | lamp series 5 | lamp-series-5 |
| 05:10-05:12 | lamp series 6 | lamp-series-6 |
| 05:14-05:19 | furnace test at 1 s: forty-four groups, heater restored at +109 s (05:15:41), furnace running to the end; heater verified Heat 21 C at 05:19:19 | stillE-100-1 |
| 05:30-05:32 | lamp series 7 | lamp-series-7 |
| 05:32 | heater off; 150 s for the furnace's fan to stop | |
| 05:35-05:47 | the f/8 product stack again (2 s, 0.2 s rung) | product-b |
| 05:47-05:55 | the same at 1 s with a 0.1 s rung | product-1s |
| 05:55 | heater restored (Heat, 21 C; verified at 05:55:27 and again at 08:32) | |
| 05:51-08:31 | **nothing ran.** The session that drove the rig hit a usage limit and stopped. The camera and the lamp stayed on, idle, for two and a half hours until it resumed. | |
| 08:32 | host settings restored as found; lamp and camera off (verified: 0.0 W each, "Camera shut down, supply off"); rig lock released | |

**State left.** Heater Heat 21 C. Camera off, lamp off, managed power on, error correction on, step 8,
lens at 23055, as found. One difference: the plan's start and end marks were unset when the round began
and are now set at 55760 and 56780 (the product stacks' slab); the driver's restore has no command that
unsets them. Nothing of this round is in `D:\StrehlCaptures` (56 GB free, as at the start).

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
  figure for green at f/8 at this focus position is 0.412 to 0.415 (DERIVED from its measured row at
  closest focus, 0.382). The Detail line reads "target 0.70 px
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
| dense-f8-long | exposure | equal capture time against `dense-f8`: 3.2 s at step 13 against 1 s at step 6 |
| focus-repeat | rig | how well the lens returns to a position, and what the picture does |
| product-f71, product-b, product-1s | optics, exposure | the product stack at f/7.1, again at f/8 two hours later, and at 1 s: what the gate refuses and where the members sat |
| stillC, stillD, stillE | exposure | the furnace: one continuous series through a scheduled start at 3.2 s and at 1 s |
| lamp-series-2 to -7 | exposure | the lamp after 2.4 hours on, straight after an off-on cycle, and 7.5, 25, 40 and 60 minutes after it |
| dark-iso400 to 640, dark4-iso100 | exposure | where the low-noise gain starts; the pattern the frames share |

## What is kept and what is deleted

205 GB of RAWs in 72 capture folders were shot for this round and moved to `C:\strehl-scratch\frontier\caps`.
153 GB are deleted at the end of the round. 52 GB are kept there, because the first acceptance tests of the
plan's items P4, C1, F2 and P5 run on them and a still night with the furnace off costs a night to repeat:

| Folder under `C:\strehl-scratch\frontier\caps` | What | Size |
| --- | --- | --- |
| `stack-1796900092655-8919`, `stack-1796900324430-8919`, `stack-1796900554801-8919`, `stack-1796900787786-8919` | `dense-f8`: 1 s, step 6, 121 planes, four chunks | 20.3 GB |
| `stack-1796904022337-8919`, `stack-1796904475001-8919` | `dense-f8-long`: 3.2 s, step 13, 56 planes, two chunks | 10.6 GB |
| `stack-1796906514061-8919` | `stillD-100-3.2`: thirty 3.2 s groups at one position | 5.7 GB |
| `stack-1796903300319-8919` | `product`: the 2 s product stack of the head | 12.9 GB |
| `stack-1796898880610-8919` | `skirt-f8`: the ISO 100 bracket | 1.9 GB |
| `stack-1796895967525-8919` | `flat-iso100`: the lit defocused field | 0.6 GB |
| `stack-1796905771911-8919` | `dark4-iso100`: the 04:30 dark set | 0.2 GB |

They are this round's own test captures, not library stacks. `captures.json` beside them (and
`rig/captures.json` here) says what each folder is, for the deleted ones too. The driver's log of the
night is `rig/results-series.jsonl`; the thermostat as logged through the two furnace series is
`rig/results-stillD-thermostat.jsonl` and `rig/results-stillE-thermostat.jsonl`. Everything else can be shot again with `rig/fr.py`:

```
python fr.py repeat <tag> 56500 800 <ISO> <groups> <seconds>         # repeat groups at one position
python fr.py dense <tag> 56140 56860 6 800 100 1.0                   # a dense through-focus stack
python fr.py product 55760 56780 20 800 100 2.0 0.2 every=2 tag=<tag>
python fr.py singles <tag> 23055 800 800 60 0.4                      # a lamp series
python furnace.py <tag> <groups> <seconds> <restore after s>         # a series through a furnace start
python memberstack.py <capture folder> <out.json>                    # where the four shots landed
```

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
