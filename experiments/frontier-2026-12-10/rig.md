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
