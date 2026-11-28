# Strehl: improvement opportunities, 2026-11-28

**Status:** Investigation. A survey of what could be better across the whole of Strehl
(engine, capture host and camera driver, calibration and workflow, desktop, outputs, rig,
portability, process), for the owner to choose from. Nothing here is implemented, and no
product code was changed. Each item says what it rests on.
**Date:** 2026-11-28.
**Origin:** the owner's request: "find opportunities for improvement with Strehl … any part
of Strehl is open … the more you can find, the better … you can exercise Strehl and the rig
as you need … produce an extensive and detailed writeup".
**Written against:** `origin/main` at `02e55ae4f`; installed desktop
`desktop-f88d128f907bcfba`; the Pi host as deployed on 2026-11-27.
**Evidence:** [the experiment folder](../../experiments/improvement-opportunities-2026-11-28/README.md):
today's rig session (scripts, logs, numbers), and five reviews written for this document
(engine code, capture stack, desktop, the project's own open items, outside techniques)
kept whole under `reviews/` because they carry the citations and the long tail.
**Labels** as in `AGENTS.md`: MEASURED (today unless a source is named), CODE (the cited
lines were read), DERIVED, ARGUED, UNVERIFIED; "known" marks what a project document
already records as open. Effort: S (days), M (a week or two), L (more).
Everything measured here is author-run on one subject in two stagings and has had no
independent review.

**To read it quickly:** section 1 is the short list; section 3 is what the rig showed
today; sections 4 to 6 are image quality (engine, new camera capabilities, hardware);
7 to 9 are capture, driver and desktop; 10 to 13 are outputs, performance, portability
and process; 14 lists what is already decided, waiting or ruled out. About 250 numbered
items in all (Q engine quality, N new capture capabilities, R rig, W workflow, H host and
driver, U desktop, O outputs, P performance, S setup and portability, T tests and
process).

## 1. The short list

Ranked by what each would change for a finished picture or for an evening at the rig,
against its cost. The first group are defects found or confirmed today.

### 1.1 Fix first (small, and each cost time today)

1. **A stale plan is not noticed, and the one-button calibration can calibrate the
   backdrop.** `Start` shot blur from the previous staging's plan; the calibration twice swept
   that plan's range and took dust on the backdrop for the subject (W1, W2, H9). Look
   before trusting memory; refuse Start when the marks lie outside the measured range.
2. **The lens position is lost at every camera power cycle** and managed power cycles the
   camera after every capture (H10). Restore it at connect.
3. **Stopping a calibration leaves the camera in single-shot mode, the next pass inherits
   it, and the host kept shooting after Stop** (seen once: W3, H16, H18). Start is also live during a
   pass, and bare Enter starts a capture (U2).
4. **The render hides what it gave up.** Groups stacked from one shot, an alignment error
   above the engine's own "usable" line, a restoration run from another capture's fit:
   all on stderr, none in the UI (Q40, Q29, Q2, U23).
5. **Capture time lost to waiting:** every shutter change drains the upload queue (0.83 s,
   twice per highlight plane), the highlight group forfeits the lens pre-move, the survey
   alternates shutters (H1 to H3).

### 1.2 The largest quality levers

6. **Assemble every four-shot group from where its members actually were** (N11, Q26 to
   Q28). With the owner walking, 7 of 16 groups failed the gate (4 of them because one
   shot had slipped a whole photosite); with the house quiet, none. In the full stack 63
   groups were retaken, every one for a slip (about ten of the 48 minutes), and 10 planes
   were still stacked from a single shot. The engine measures each member's offset to
   about 0.01 px and then refuses the group when the offsets are not the ideal four.
7. **Freeze the motion with light** (R1 flash, R3 more light), and build the rigid frame
   (R11). Sony documents flash with pixel shift at 1/8 s sync on this body; a speedlight
   pop is about a ten-thousandth of a second. With item 6 this removes sway from the
   picture, and takes a plane from 13 s toward the camera's 4.3 s floor.
8. **Guide frames: one stopped-down exposure per stack** (N1 to N7; needs H24). The camera
   takes aperture commands over the tether (measured today). One 20 s frame at f/22 holds
   the whole tilted wing where a wide-open frame holds a strip: a proof picture before
   the capture, physically correct coarse bands, an opacity cue for occlusion, the dust
   frame, and possibly an anchor for alignment (a first trial gave the right
   magnification law and not yet the precision). No hardware.
9. **An exposure ladder chosen from the subject, and a tone that shows what was
   captured** (N13 to N16, Q47, U33, U34). The wing's median sits at half a per cent of
   full scale while its glints reach 33 times it. Two tiers leave the body seven stops
   down and read most highlight sites at a signal-to-noise of 25 where a middle tier gives
   70; and the default tone renders today's stack as glare on black although the linear
   master, lifted 24 times, shows the whole wing.
10. **Colour detail that is measured and then blurred away** (Q30): fine red sits a pixel
    from green and a 1 px chroma blur hides it. The fix is built behind two switches;
    what it lacks is a second-subject harness (T2) and device kernels (P1).
11. **Glare as a controlled variable** (R5 to R8): switched cross and parallel
    polarisation, and several light directions fused with one depth index. On a wing this
    is the difference between stripes of glare on black and a lit membrane.
12. **A depth map as an output** (O1): computed on every four-shot render and never
    written. It unlocks depth-aware retouching (U35), calibrated stereo and relief (O2,
    O3), a depth prior in the merge (Q14, Q17), and two-layer output for overlapping
    membranes (O5).

### 1.3 What would most change working with it

13. **One review card after calibration, with named stages and time left** (U11, U12):
    the owner's "one button, then review, adjust, confirm", which today arrives as values
    scattered through four steps.
14. **Tell me when it is done; say what happened next** (U17, U14).
15. **Compare two renders; make the checks act; let me leave planes out** (U24, U22, U25).
16. **Optics profiles and a measured scale** (U51, S4): micrometres in Capture, a scale
    bar on every export, real measurement.
17. **A draft stack and a proof frame before the long capture** (W7, N1); tilt advice
    (W6: today's wing needed 216 planes and 48 minutes because it is tilted).

### 1.4 What would most speed up the work itself

18. **A second-subject harness** (T2): one command that scores a switch against the
    default on a named stack, GPU and CPU fold, with timings. About eight defaults wait
    on it.
19. **Engine tests in CI, the leaking test, a one-page status for the A7CR era** (T1, T3,
    T5).

## 2. How this was done

- **Read:** the engine at `02e55ae4f` (alignment, merge, four-shot path, restoration,
  highlight fusion, noise, output), the capture crate and the desktop's capture code, 72
  offscreen renders of the installed desktop, and the project's proposals, experiment
  logs and ledgers for what they already record as open. Outside sources for what
  competitors and other fields do; the GPL and LGPL sources named in `AGENTS.md` were not
  opened.
- **Ran, on the rig:** a property census of the camera; aperture, exposure and sixteen-shot
  series through an experimental copy of the bridge (never installed as the product's);
  the product's own calibration three times; two stillness bursts (the owner walking about
  the house, then the house quiet); camera power cycles; and one complete capture
  and render of the re-staged wing through the product path with the installed desktop
  following it headless.
- **Ran, on the PC:** a controlled test of one suspected engine defect (it did not hold
  up: Q1), and a first trial of registering planes against a guide frame.
- **Not done:** no flash, polariser or second light was available, so section 6 is
  argued from outside measurements and this rig's own sway figures; nothing in the engine
  was changed; the UI was reviewed from static renders, so nothing here measures
  smoothness.

## 3. What was measured on the rig today

Rig: A7CR (firmware 2.01), FE 100mm F2.8 Macro GM OSS + 2x converter, the KL 1500 lamp,
the tripod beside the table, the Pi host at its deployed build, installed desktop
`desktop-f88d128f907bcfba`. Subject: the owner's re-staged dragonfly wing, a close and
steeply tilted view. The owner was walking about the house for the whole session unless a
line says otherwise. All of it is author-run and MEASURED unless marked; scripts, logs and
the record of commands are in
[the experiment folder](../../experiments/improvement-opportunities-2026-11-28/README.md).

### 3.1 The plan on the host was for another staging, and nothing noticed

- The camera woke with the lens at 51,048. The host's plan read 32,332 to 33,169 (step 8,
  106 planes, highlight groups every second plane), the range of the 2026-11-26 staging.
  A live sweep of the travel found the wing sharp from about 56,800 to 59,600.
- A first test frame at 32,750 was pure blur (large out-of-focus glint discs). `Start`
  on the stale plan was accepted and shot two four-shot planes of it before it was
  stopped; the estimate was 23 minutes and 106 planes.
- From 25,000 units away, stopping down does not rescue a view: at f/45 the wing is still
  a field of discs.

### 3.2 The one-button calibration on a re-staged subject

| Pass | What it swept | What it found | Outcome |
| --- | --- | --- | --- |
| 1 | 29,750 to 35,750 (around the old marks; lens at 58,000 since connect) | 105 tiles in focus at 33,875 to 34,250, "busiest 34,136" | stopped by hand in the light wait |
| 2 | the same window (the lens had been moved away and back to 58,000, which reads as not moved) | 116 tiles at 33,911 to 34,270 | went on to the test pair (body top 0.14 at 1.3 s) and the survey; stopped by hand |
| 3 | 55,008 to 61,008 (lens nudged to 58,008) | 371 tiles, 56,801 to 59,793 | done in 522 s: in focus 56,891 to 59,861, sharp depth about 100 units, step 14, base 1 s with highlight groups at 1/60 s |

- What passes 1 and 2 found in focus near 34,100 is dust and fibres on the backdrop; the
  live frame there shows them sharp under the wing's blur.
- After `stop_calibration` in pass 2 the desktop reported the pass stopped at once; the
  host shot the remaining 34 of 47 survey frames (98 s) and the camera stayed in
  single-shot mode. OBSERVED once.
- Pass 3: sweep 37 s, light wait 21 s (the lamp had been on about 40 minutes; the desktop
  counts from when it first saw the light), test pair 21 s, survey 425 s for 135 frames,
  read 21 s. Live-to-RAW focus offset measured +34.0 units. (The proof plane that follows a
  pass ran late: the camera had been taken for the lab series within a minute.)
- The plan the pass left on the host: step 14, 1 s, highlight groups at 1/60 s with one
  shot each, one shot per plane, and the old marks 32,332 to 33,169: "61 planes planned".
- The survey's exposure reading (subject, green, share of the 1.3 s full scale): median
  0.0053, 99th percentile 0.65, 99.9th 1.07; brightest site 30.5 times full scale, planned
  for 60.9 with its one-stop margin.
- Two commands sent to the host while the desktop was sending its own (its proof shot, after
  the reconnect) were accepted with HTTP 200 and not carried out (an error-correction
  switch and a `capture_positions`). OBSERVED twice.

### 3.3 The camera over the tether (lab bridge, controller disconnected)

- **Properties:** 428 reported, 176 writable and enabled in the capture mode; the product
  bridge names 21. The census (code, type, writable, enabled, value, allowed values) is
  `rig/census.txt`; names are Sony's and were not looked up for most.
- **Aperture (0x5007):** writes from f/5.6 to f/45 and back read back
  each (0.12 to 0.33 s), thirteen frames in 124 s including four 20 s exposures.
- **Sixteen-shot (0xd23a = 16):** accepted and read back; sixteen RAWs at 0.6 s in 19 s
  (1.13 s a member, each fetched in about 0.4 s over the 5 Gbit link), then set back to 4.
- **Lens identity** is a readable string property; the pixel-shift interval offers 1, 2,
  3, 4, 5, 10, 15, 30 s; the standard flash-mode property (0x500c) and a property shaped
  like a ±3 EV flash compensation (0xd200) are writable.

### 3.4 How bright the glints are (one plane in focus at 58,000; f/5.6, ISO 100)

Five exposures from 2.5 s to 1/100 s; radiance per site from the longest unpinned one, in
units of the 2.5 s frame's full scale (16,383 less black).

| | Value |
| --- | --- |
| Median site | 0.0049 |
| 90th / 99th / 99.9th / 99.99th percentile | 0.023 / 0.54 / 5.0 / 12.2 |
| Brightest site | 32.7 (62.8 times the 1.3 s full scale; the survey read 30.5) |
| Sites above 1 / 2 / 4 / 8 / 16 / 32 times full scale | 369,549 / 192,181 / 83,314 / 23,962 / 1,462 / 1 |
| Pinned sites at 2.5 s / 0.6 s / 1/6 s / 1/25 s | 378,961 / 84,112 / 1,699 / 0 |
| By colour, sites above full scale | red 22,536; green 138,460 and 138,405; blue 70,148 |
| Shutter step ratios, measured (nominal) | 4.01 (4.17), 4.00 (3.6), 4.00 (4.17), 3.98 (4.0) |

The glints are cyan: green pins first, then blue, red hardly at all, which is what turns
an unfused glint white with coloured edges.

### 3.5 Aperture series (same plane; exposure raised to match)

| Aperture | Light against 1/N² | Detail energy against f/5.6, median over tiles with signal: about 0.13 / 0.06 / 0.03 cycles/px | The same, on the fifth of tiles sharpest wide open |
| --- | --- | --- | --- |
| f/8 | 1.10 | 0.87 / 1.36 / 1.46 | 0.93 / 1.12 / 1.05 |
| f/11 | 1.02 | 1.55 / 2.83 / 2.80 | 1.01 / 1.24 / 1.14 |
| f/16 | 1.10 | 3.43 / 6.76 / 4.41 | 1.12 / 1.30 / 1.17 |
| f/22 | 1.01 | 6.81 / 10.8 / 6.61 | 1.12 / 1.28 / 1.16 |
| f/32 | 1.03 | 5.92 / 22.5 / 11.5 | 0.78 / 0.89 / 1.03 |
| f/45 | 0.96 | lost / 15.9 / 16.8 | 0.41 / 0.51 / 0.79 |

- Green half-resolution plane, 128 px tiles, noise removed with the profile's model,
  frames registered to the wide-open one (shifts under 0.6 px). The tile measure mixes two
  things on a tilted subject: diffraction loss and the growth of the sharp strip inside
  each tile. It shows how much of the picture one frame holds, not the lens's transfer.
- Pictures (kept out of the repository): one f/5.6 frame against one f/22 frame of the
  whole wing, and native crops at f/5.6, f/11, f/22, f/45.
- Bright sites (above a quarter of full scale wide open, unpinned) fall to a median 0.77,
  0.66, 0.61, 0.59 of their wide-open level at f/8, f/11, f/16, f/22 after exposure
  matching; dim sites stay at 0.98 to 1.03. Confounded with defocus (section 5.1).

### 3.6 One complete capture and render through the product

Plan: 56,870 to 59,880, step 14 (216 planes), four-shot, 1 s at ISO 100 and f/5.6,
highlight groups every second plane at 1/60 s, error correction on (two retakes at most),
the installed desktop following headless and relaying verdicts. The first 147 planes were
shot with the owner walking about the house, the last 69 with the house quiet.

| | |
| --- | --- |
| Capture | 47 min 34 s (13.2 s a plane); 279 base groups (63 of them retakes), 108 highlight groups, 1,548 RAWs, 47 GB |
| Where the time went | base groups 69.0 % (7.01 s each); highlight groups 14.2 % (3.75 s each); shutter changes 6.5 % (0.83 s median, 216 of them); focus moves 2.2 % |
| Retakes | 54 over the 147 planes shot while walking (0.37 a plane); 9 over the 69 quiet planes (0.13 a plane); 4 planes used both retakes and still failed |
| Why | every retake reason in the journal is "a shot slipped by a whole photosite" |
| Render (closing render after follow) | 13.5 s preview pass + 43.8 s main pass |
| Four-shot yield | 206 of 216 planes assembled; 10 stacked from member 1 alone (8 for local disagreement of 0.52 to 0.65 px against a 0.51 px limit, 2 for a slip) |
| Highlights | 170 planes fused (76 of those from member 1 of a demoted highlight group); 46 planes left at the base exposure because the pair's shift was "unmeasurable"; ratio 62.7 to 64.4; the engine's highlight timer reads 67.2 s |
| Alignment | held-out error "NOT MEASURED" (the live ladder leaves too few edges); 0.9599 of the field kept (4.0 % of the width dropped to cover every frame) |
| Restoration | fitted on this stack: cutoffs 0.760 / 0.852 / 0.980 cycles/px (R / G / B), target 0.55 px |
| Lateral colour left by the profile | red scale -150.8 ppm, tile rms 0.535 px (0.205 px on the flat staging of 2026-11-26) |
| Gate | 37.5 % of finest-band coefficients averaged |
| Tone | subject outline from the manifest is the old staging's (58.1 % of the frame); subject median 0.0022 of the linear scale placed at 0.002; white 2.60 to 0.91 |

- **The picture.** At the product's tone the result is stripes of glare on black. The
  same linear master times 24 shows the whole wing: every cell, vein and wax patch, with
  the membrane's colours. The stack holds the subject; the default tone does not show it
  (pictures in the experiment's `outputs/`, not in the repository).
- At that lift, smooth membrane shows hard-edged patches with scattered blue specks, and
  the ground along the wing's upper silhouette carries a darker, greenish rim.
- The capture's survey was also stacked: when the calibration pass ended, the desktop
  treated the kept survey run (135 single frames) as a finished capture and rendered it
  as a photograph.

### 3.7 Stillness, and what the house does to it

Sixteen four-shot groups at one position (58,000; 1 s), no retakes, judged by the product's
own checker (`strehl pixel-shift --all-groups`).

| | Owner walking | House quiet |
| --- | --- | --- |
| Groups with a whole-photosite slip | 4 | 0 |
| Groups failing the gate (retaken in a capture, demoted in a render) | 7 | 0 |
| Groups passing without residual compensation | 1 | 6 |
| Member residual against member 1, rms x / y | 0.22 / 0.23 px | 0.14 / 0.19 px |
| Median / 90th percentile / largest | 0.28 / 0.48 / 0.65 px | 0.16 / 0.39 / 0.52 px |
| Local disagreement after compensation, median / largest (limit 0.51) | 0.31 / 1.03 px | 0.25 / 0.39 px |

- One four-shot group at 2.5 s measured from its RAWs (phase of the cross-spectrum over
  sixteen 512 px tiles; a planted (0.50, -0.25) px shift read back within 0.006 px): the
  members sat (+1.12, -0.02), (+1.32, -0.89) and (-0.51, -0.81) px from the first, against
  an ideal (1, 0), (1, -1), (0, -1): up to half a pixel off within ten seconds.
- One sixteen-shot group at 2.5 s (50 s): the half-photosite lattice is visible in the
  measured offsets and smeared by the same 0.1 to 0.5 px.
- **Camera power cycle:** from 58,000 the lens woke at 51,048; from 40,000 it woke at
  51,048; the session began at 51,048. The body woke each time with the exposure of its
  last capture (1 s), not the 2.5 s it was found with; the session ended on a four-shot
  group at 2.5 s so that it wakes as found.

### 3.8 The 2026-11-26 dragonfly stack, rendered again with the installed build

- 151 of 151 planes assembled and 151 fused (the render the owner has, from the build
  before the fusion fix, fused none); ratio 49.6 to 51.3; the glints now carry colour where
  they were white. Native crops still show red specks inside glints, a two-pixel mesh
  beside the brightest ones and hard-edged patches in the smooth membrane beside them.
- First render with an empty private cache, below-normal priority, a capture running:
  18.1 s preview pass + 49.3 s main pass, of which the engine's highlight timer reads
  39.7 s. The owner's render of the same stack before fusion: 13.1 s + 24.8 s.
- Alignment: held-out error 6.5 plane px. The solve gives the planes a rotation that is
  +4.1 mrad at one end of the stack, zero at the reference plane and +0.9 mrad at the
  other end (12 plane px at the corner across its span), and a vertical shift of the same
  V shape (-7.5, 0, -4.4 px). A lens that only refocuses does not rotate its image, and a
  drift in time would not turn round at the reference plane; cause not established.
- Restoration ran from another capture's stored cutoffs (the fit on this stack ran to its
  ceiling: 93 of 200 planned tiles near clipping).

### 3.9 A test of the four-shot noise gate (Q1)

The 2026-11-26 stack rendered with the default gate and with the floor halved in every
band (`STREHL_GATE_FLOOR_SCALE=0.5,…`), each also as odd and even half-stacks; green
channel of the linear masters, 256 px tiles; noise power from half the difference of the
halves, signal power from their mean less that.

| Band, cycles/px | Noise, halved over default: plain ground (89 tiles) | Noise: subject (158 tiles) | Shared signal, halved over default: subject |
| --- | --- | --- | --- |
| 0.03 to 0.08 | 1.13 | 2.63 | 0.945 |
| 0.08 to 0.16 | 1.57 | 1.87 | 0.916 |
| 0.16 to 0.24 | 1.79 | 1.33 | 0.917 |
| 0.24 to 0.32 | 1.85 | 1.13 | 0.923 |
| 0.32 to 0.45 | 1.76 | 1.03 | 0.932 |

- Control: on plain ground the signal-to-noise ratio is 0.26 or less in every band in
  both arms (there is nothing there to find), so the instrument does not invent signal.
- The averaged share fell from 49.8 % and 19.8 % of the two finest bands to 39.3 % and 0 %.
- Halving the gate adds noise everywhere and loses 5 to 8 % of what the half-stacks share.
  On this subject the default gate is the better of the two.

### 3.10 A first trial of placing planes against a guide frame (N3)

Member 1 of every twelfth plane of today's stack registered against the single f/22 frame
(taken at 58,000 before the capture), at quarter scale on structure of 30 to 100 px, tile
phase correlation and one similarity, iterated; a planted 2,000 ppm, 1.0 mrad, (3.3, -2.1)
px transform read back as 1,997 ppm, 0.993 mrad, (3.29, -2.09) px.

- Scale against focus position: 18.5 ppm a unit from the guide frame (17.9 using only each
  plane's sharpest tiles), 18.25 from the engine's solve. They agree within 2 %.
- Precision: tile residuals of 2 to 5 px within about 600 units of the guide frame's
  focus and 10 to 50 px beyond, where the f/22 frame is itself out of focus; rotation
  scatters by 1.8 to 3.2 mrad rms where the engine's own varies by 0.4.
- So: a guide frame can be registered to planes more than ten sharp depths away and gives
  the right magnification law, and this quick estimator is far too coarse to judge the
  engine's placements. A real test needs the engine's estimator, tiles weighted to where
  each plane is sharp, and a guide frame every thousand units or so on a subject this deep.
- A by-product worth following: registering against out-of-focus content left residuals
  of several pixels that restricting to sharp tiles reduced, as the off-axis pupil's
  vignetting would cause (Q7, Q12).

## 4. Stack quality inside the engine

Sources: a read-only review of the engine at `02e55ae4f`
([reviews/engine-review.md](../../experiments/improvement-opportunities-2026-11-28/reviews/engine-review.md):
the pipeline as the code implements it, 70 items, 8 suspected bugs, the switch table), the
inventory of what the project's own documents record as open
([reviews/docs-inventory.md](../../experiments/improvement-opportunities-2026-11-28/reviews/docs-inventory.md)),
and today's renders. CODE means the cited lines were read; "known" means a project
document already records it. Paths are under `crates/`. Almost every A7CR quality number
on record rests on one subject (the white scarab), author-run.

The pipeline in one paragraph, as the code runs it for a four-shot capture: member 1 of
each group is registered at half resolution (a 12 x 8 grid of 128 px tiles, integer ZNCC
with a parabola peak, one similarity per pair, global solve with unit weights and a
smoothness prior); each plane's four members are checked and either assembled to measured
R, G, B at every site or demoted to member 1 alone; the plane is resampled once
(Catmull-Rom) onto twelve half-resolution site planes; a seven-band pyramid of
`0.5 (G1 + G2)` elects frames per coefficient above a noise gate, shares the weights with
all twelve planes, and averages every frame where none clears the gate; the collapse is
clamped to the input hull, restored against a fitted diffraction cutoff, chroma is
smoothed at 1 px, and tone is placed on the subject.

### 4.1 Defects and suspects (each is one experiment; Q1 was run today)

- **Q1 The noise gate's model does not know about four-shot assembly; tested today, and the
  gate is not too high.** CODE (`strehl-core/src/pyramid.rs:868`, `noise.rs:327`,
  `strehl-cli/src/merge_cmd/gatefloor.rs:276`): the election luma's variance is modelled
  as the mean of two single samples and the probe measures a single-shot gather, while in
  an assembled plane each green site is already the mean of two members, so the gate
  should sit near four times the true noise power instead of two. *Tested* (section 3.9):
  halving the floor on the 2026-11-26 dragonfly took the averaged share from 49.8 % and
  19.8 % of the two finest bands to 39.3 % and 0 %, raised noise power on plain ground by
  1.13 to 1.85 times and on the subject by 1.03 to 2.6 times, and lowered the signal the
  two half-stacks share by 5 to 8 % in every band. So on this subject the stricter gate is
  the better one; the mismatch is real in the code and worth confirming with
  `STREHL_GATE_FLOOR=debug`, but "lower the gate" is not the fix. The right value per
  plane kind (assembled, demoted) is a job for T2's harness (Q24).
- **Q2 Alignment reports itself unusable and nobody is told.** MEASURED from the owner's
  render logs: the solve's median held-out corner error is 0.40 plane px on a 1,321-frame
  A7C II stack, but 2.2 and 2.9 px on the two scarab stacks, 3.6 and 4.4 px on two weevil
  stacks and **6.5 px on the 2026-11-26 dragonfly** (plane px are half-resolution: double
  them for the output). `align` prints "above T_usable of 4.0 px … not a precise solve"
  when run by hand (`strehl-cli/src/align_cmd.rs:1241`); the render log prints the bare
  number and the desktop shows "Aligned · all placed". The corner figure is dominated by
  long-span edges and may overstate the error where the subject is, so the first step is
  to measure placement where the merge consumes it (Q6), and the second to surface the
  number (U23). On a mostly black frame with a tilted, glinting subject the pair
  measurements have little to hold on to. Two more observations from today: the solve
  gives the 2026-11-26 planes a rotation shaped like a V about the reference plane (+4.1
  mrad at one end, 0, +0.9 at the other: 12 plane px at the corner), which a refocusing
  lens cannot produce (section 3.8): constrain rotation to zero or to a slow drift and see
  what the held-out error does; and today's stack, followed live, has no held-out figure
  at all ("NOT MEASURED"). Section 5.1 proposes a reference for the solve to hold on to.
- **Q3 The lateral-colour preview folds four times fewer planes than its comment
  promises** on four-shot stacks (stride from the RAW count, applied to plane indices:
  `merge_cmd.rs:9872-9913`); a 40-plane stack previews 8. Thin measurement, small stacks
  can fail its tile minimum. S.
- **Q4 Coloured specks, a two-pixel mesh and blotches at glints** (known, causes not
  investigated; visible in every glint-bearing render: sections 3.6 and 3.8). Candidate mechanisms,
  each testable on one tile: pinned samples carried into the 12-plane merge with different
  weights per channel; the per-plane hull clamp shifting one channel (Q16); the
  restoration's linear kernel ringing beside a pin (measured -259 DN beside a glint); the
  highlight guard reading 0.95 of the pin instead of the still-pinned list after fusion.
- **Q5 Restoration can vanish silently or cost a second full fold.** Six skip sites
  (blockers at activation, no depth, fewer than 8 usable tiles, no cutoff and no stored
  fit, failure at the write: "NOT APPLIED … writing the unrestored image"); on the weevil
  it was silently not applied; on the 2026-11-26 dragonfly it ran from another capture's
  stored fit because 93 of 200 planned tiles were near clipping. Fall back to the last
  stored system for this lens, decide feasibility from the preview's depth tap, and put
  the state in the output (Q40). S to M.

### 4.2 Alignment

- **Q6 Score placement where the merge consumes it, per frame, on every render.** The
  engine rule already says this; the product has no such number. After the fold, for each
  plane, register its in-focus tiles against the merged result (or its neighbours) and
  report the residual field's rms and worst tile. It replaces the corner figure as the
  check, feeds U23, and is the instrument for every item below. M.
- **Q7 Weight registration by where each pair is sharp.** Every accepted tile of the fixed
  grid counts equally (`strehl-core/src/align.rs:1847`), while the merge takes a frame
  only where it is sharp and out-of-focus regions move differently (pupil shift). M.
- **Q8 Gradient-based sub-pixel refinement.** Tiles are integer ZNCC plus a separable
  parabola (the code's own estimate: about 0.1 px); the member registration in the same
  codebase reaches about 0.012 px with Lucas-Kanade on band-passed data. M.
- **Q9 The magnification step is about 8 % short** (known, MEASURED: 10 ppm a plane on a
  124 ppm step, changing sign along the stack; frames five apart sit 0.53 px from each
  other). Candidates in code: unwarped tiles, unit edge weights mixing long spans although
  inverse-variance weighting exists, the λ = 1 smoothness prior, and a free transform per
  frame where `solve_poly` (unused on the default path) can fit scale as a low-order
  function of focus position. The first refinement attempt was measured harmful; the next
  should use tiles sharp in both frames and a planted 40 ppm control. M.
- **Q10 Use the commanded focus positions.** The solve's smoothness rows use frame order;
  the manifest holds every plane's lens position. Second differences against focus
  position handle retakes and non-uniform steps, and magnification against focus position
  is a lens property that can be remembered (S4) and used as a prior. S to M.
- **Q11 Align on four-shot data.** Registration sees member 1's two greens at half
  resolution: a quarter of the photons and none of the top octave. Use all four members'
  green. M.
- **Q12 Look for a non-similarity term before building one.** Tile residuals after each
  fit are computed and discarded (`align.rs:1942`). Journal them: a radial pattern means
  distortion that changes with focus, a depth-correlated one means parallax, a patch that
  wanders means the subject moved (a wing in an air current, a settling leg). S for the
  look; the map of local motion is itself a check worth showing (U23).
- **Q13 Refused frames leave a silent focus gap** (dropped, counted in a banner). Flag
  the plane for retake during `follow`, or place it by interpolation with a warning. S.

### 4.3 The merge

- **Q14 Sub-gate coefficients are averaged over every frame.** Where no frame clears the
  floor the output is the plain mean of all planes (`pyramid.rs:4098`); the module's own
  note says about `n_focus / N` of weak detail survives, worse as stacks deepen, "not yet
  measured". Low-contrast texture (smooth cuticle, wing membrane) is exactly what falls
  below the gate. Average only planes within a window around the local depth (the depth
  the four-shot render already measures). M. Check: flat-ROI noise first, then half-stack
  detail on low-contrast tiles.
- **Q15 Elect on full-resolution green.** The election luma is the mean of two diagonal
  green sites although the carry holds measured green at all four; that mean passes 31 %
  of axis-aligned detail at 0.4 cycles/px, so the octave with the shallowest depth of
  field barely votes. Add an evidence level from all four green phases; later, take bands
  at full resolution instead of per site plane (the calibrated-fusion work found per-plane
  bands capped fine detail at 0.92). M, then L (bit-identical GPU twin).
- **Q16 Clamp and report per pixel, not per plane.** Each of the twelve planes is clamped
  to its own min/max, so a clamp on one channel shifts colour; `clamped_fraction` exists
  and is never reported. S to measure.
- **Q17 A depth prior on the election.** Each coefficient weights frames independently;
  the only spatial regularisation is a 5 x 5 energy smoothing. Multiplying weights by a
  broad window around a regularised depth suppresses far-off-depth winners: blurred
  foreground over background, defocus rims around glints, dust trails. It is smaller than
  replacing the election with depth fusion and keeps the ensemble gate. M to L.
- **Q18 Occlusion edges and see-through ghosting** (known as the most visible remaining
  defect at 1:1 on bristly subjects; four archived attempts failed because "any ordering
  rule needs an opacity estimate"). Two things have changed: a depth map exists in the
  four-shot render, and the aperture can be driven (sections 5.1 and 5.2), which may
  supply the opacity cue the earlier attempts lacked. The published route is a layered
  matte from frames focused behind a thin occluder (Liu, Narasimhan, Dubrawski 2017). L.
- **Q19 Pinned samples vote like ordinary values.** An in-focus specular is a flat pinned
  plateau with no band energy, so defocused frames, where it is spread and unclipped, win:
  highlights come out blurred, dim and ringed on planes without a companion. Treat samples
  at the pin as censored in the energy and count a pinned frame as focus evidence there.
  (A clip mask in the election was measured harmful once, M54, on the A7C II path; the
  censoring proposed here is of the energy, with fusion supplying the values.) M.
- **Q20 Glint-aware focus.** Glints are bright only near their own focus (0.45 of peak at
  5 planes, 0.23 at 10; MEASURED on the weevil). For sites the highlight group marks as
  specular, peak brightness in the short exposure is a sharper focus cue than band energy,
  and the defocused disc of a glint is the main source of the coloured rims in section
  3.5. Use "brightest in the short group" as the election there. M.
- **Q21 Per-plane flux gain.** Photometric normalisation is absent from the default
  backend; whole-frame flux moved 8 to 37 % across old brackets and the lamp falls 8 to
  11 % in the first minutes of a managed-power capture (H34). Measure a gain per plane in
  the alignment pass and scale the noise with it; required for flash (R1). S to M.
- **Q22 Calibrated depth-guided fusion is the largest measured noise lever** (known,
  default off: detail 1.00 to 1.09 of the election's at noise 0.72 to 0.84, missing its
  blue and dark-level bars, CPU fold only, two folds). Its remaining defects (dark areas
  lifted near bright edges, the coarse-election arm 14 to 35 % bright) and its device
  kernel (P1) are the path to shipping it. L.
- **Q23 Use the subject outline in the merge,** not only for tone: outside it force the
  plain mean (no background mottle, spill or dust trails) and keep alignment tiles and
  restoration statistics to the subject. M.
- **Q24 Re-commission gate 2.0 and the exponent ladder on four-shot data.** They were
  chosen on 33 MP single-shot stacks. Runs only, once T2's harness exists. S.
- **Q25 Election on green only.** With measured red and blue at every site, a
  noise-weighted multi-channel energy helps red-only or blue-only detail (interference
  colours). Speculative; interacts with Q32. M.

### 4.4 The four-shot path

- **Q26 Demotion is all-or-nothing and loses three quarters of the light.** A group that
  fails its check becomes member 1 demosaiced; members 2 to 4 are not even decoded
  (`strehl-cli/src/pixel-shift-cmd.rs:1648`). On this rig that is common: 17 of 21 base
  groups on one earlier rig gate; today 7 of 16 first tries with the owner walking, and
  10 planes of 216 even after 63 retakes (sections 3.6, 3.7). In
  rising effort: fold all four members as four single-shot frames at their measured
  offsets (same light, no colour assembly); demote per tile from the witness's existing
  tile map; assemble three members when one is the outlier. S to M each. With R1 (flash)
  this is the pair that removes sway from the picture.
- **Q27 Groups whose members slipped a whole photosite are demoted** (40 of 95 at 1 s on
  the close tile, by the code's own comment). Assemble from any integer offsets: with
  three parities every site still has two measured colours. M to L.
- **Q28 Residual compensation is first order on the assembled, mixed-member channel.**
  Shift each member's own colour sub-lattice by its measured residual before
  interleaving; tolerances could then rise well above 0.2 px. M to L.
- **Q29 Count the four-shot yield.** No figure exists before Start or after a render for
  how many planes stacked from four shots, how many from one. One line in the Checks tab
  and the capture's end review (U14, U23). S.
- **Q30 Colour detail is being thrown away to hide a registration error** (known,
  MEASURED): the default leaves fine red 1.03 px rms from green (2.4 px at the corners)
  and hides it with a 1 px chroma blur that keeps 0.62 / 0.28 / 0.08 of a colour signal.
  The fix exists as two default-off switches (colour by component: red 1.026 to 0.077 px;
  measured chroma filter: error 82 % to 12 %). They need the second-subject harness (T2)
  and device kernels (P1). On an iridescent wing this is most of the picture's colour
  resolution.
- **Q31 Sensor fixed pattern** is about as large as photon noise in midtone grain (known,
  MEASURED: 0.30 to 0.40 % per photosite; the self-built flat removes 83 to 90 % of it,
  default off, 125 s on the CPU). Build it once per body, store it as a profile, apply it
  as one multiply on the device (P1). M.
- **Q32 Axial colour** (red focuses 3 to 3.5 planes after green, blue 2 to 2.5; known) is
  refused with assembly. Matters as soon as Q30 lands. L.
- **Q33 Dust has no route on four-shot stacks.** Defect correction is refused with
  assembly and the shipped dust map is another body's. A stack-derived, multi-scale,
  sensor-fixed map is cheap here because the picture scales and shifts across the stack
  while dust stays put; the same per-sample hook applies it. The stopped-down frames of
  section 5.1 make dust visible directly (the classic f/22 dust frame). M.
- **Q34 The green pair as a per-site outlier test.** Green is the mean of two photosites
  taken seconds apart; where they differ by many sigma keep the one consistent with its
  neighbours: free rejection of hot pixels, cosmic hits and a moving speck. S to M.

### 4.5 Restoration and detail

- **Q35 The cutoff fit fails on glinting and dark subjects** (weevil: ran to its ceiling;
  dragonfly: borrowed another capture's fit). The lens's response is a property of lens,
  aperture and focus position, not of the stack: measure it once per lens from the
  calibration slide's edges (Setup "Detail"), store it by focus position, and use the
  per-stack fit only as a check. This also frees single-shot stacks to be restored. M.
- **Q36 One global kernel per channel.** Modulate strength by the ensemble blend map so
  averaged flat ground is not sharpened, or two to three kernel classes by local blend
  width: more crispness at the same visible grain. M.
- **Q37 One target serves three channels** (red's noise rises 2.0 to 2.4 times at Safe);
  Crisp misses its budget on two of four stacks; the search uses designed, not delivered,
  gain. Per-channel targets and a delivered-gain search. S to M.
- **Q38 Measured per-channel transfer** (blue's contrast is 0.78 to 0.87 of green's where
  the model assumes 1.04 to 1.20: part of the coloured rim; known, awaits the neutral
  slide stack under the stack lights, which now exists twice on disk). M.
- **Q39 Under-exposure is the largest software-adjacent loss** (the weevil ran 2.4 stops
  under to protect glints; finest-band SNR power 5). Now that highlight groups fuse
  (151 of 151 planes on the dragonfly since 2026-11-27), expose the body properly and let
  the short group hold the glints: this is a Capture default, section 7.

### 4.6 What the render tells the user

- **Q40 A render receipt.** Every fallback lives on stderr: groups demoted, highlight
  planes refused, restoration skipped or borrowed, lateral-colour refinement not applied,
  frames refused, the held-out alignment error, "may contain black regions". Write one
  machine-readable receipt beside the output and draw it in the Checks tab (U23). S.
- **Q41 Per-frame exposure consistency is not checked.** ISO comes from frame 0; a frame
  at another shutter, ISO or (after H24) aperture is merged as is. S.
- **Q42 A bare `strehl stack` on a four-shot folder stacks 784 ordinary frames** (the
  desktop sets the switch; the CLI default is off). Detect the journal and say so. S.

### 4.7 Colour, tone and the master

- **Q43 Highlight neutralisation is baked into the linear master** (clip, roll-off and
  matrix before the write). Keep the master camera-native with the matrix as metadata so
  Develop can re-decide; reconstruct a channel that alone pins from the other two with
  local colour ratios. M.
- **Q44 One decoder matrix and frame 0's as-shot white balance.** For a fixed studio
  light, a one-time target-derived matrix and white point (a neutral patch in the Setup
  page's Bright sitting). Iridescent blues and cyans sit at the edge of sRGB: check what
  the BT.709 master clips (the result is "sRGB for looking at"; the master is BT.709
  float, so out-of-gamut values survive only if nothing clamps them). M.
- **Q45 No noise reduction and no per-pixel variance.** Effective frame count varies
  between elected and averaged regions and demoted planes; a variance map from the fold's
  weights allows noise-aware finishing (U33) and honest confidence in the depth map. M.
- **Q46 No dithering on 8-bit export** (smooth dark backdrops band). S.
- **Q47 The default tone hides today's subject.** Subject tone placed the wing's median
  at 0.002 and the result reads as glare on black, while the linear master lifted 24 times
  shows every cell (section 3.6). When the body's median lies five or more stops under the
  diffuse top, place the body, not the top, and compress the range above it (a base-layer
  or local tone operator; an HDR export shows it without compression). The outline it
  metered was also the previous staging's (W2). Earlier notes: it moved the scarab 1.44
  stops up and the weevil 0.38 down, awaits the owner's look, and is not wired on
  half-size writes.

## 5. New things the camera can do for the picture

The highlight pass removed a problem that is hard in software by asking the camera for
more data. This section is the same move applied to what today's session found the
camera will do when asked. Measurements are in section 3; nothing here is built.

### 5.1 Guide frames: one stopped-down exposure per stack (new; the strongest candidate)

**What was measured.** The camera sets its aperture over the tether in 0.1 to 0.3 s
(f/5.6 to f/45, read back every time), and the light follows 1/N² within about 10 %. On
today's tilted wing a single wide-open frame holds a thin band in focus; a single f/22
frame (20 s at ISO 200) shows the whole wing recognisably sharp at overview scale and
resolves veins and cells at native scale everywhere, softer than a focused wide-open
frame. Per 128 px tile, against the wide-open frame, the f/22 frame carries a median of
6.8 times the detail energy near 0.13 cycles/px, 10.8 times near 0.06 and 6.6 times near
0.03; f/16 gives 3.4 / 6.8 / 4.4, f/32 gives 5.9 / 22 / 11.5, and f/45 loses the finest
of those bands to diffraction and ISO 800 noise. One frame, twenty seconds, no hardware.

**What it is for.**

- **N1 Proof picture.** Before a 40-minute capture, show the owner the whole subject in
  one frame as the stack will frame it: composition, where the glare lies, how the tone
  will sit, what the outline is. It is the cheapest form of W7 and the natural last step
  of the one-button calibration ("this is what you are about to shoot").
- **N2 Subject outline and depth prior from one frame.** Auto outline today needs a sweep
  of live frames or seven planes of focus energy; a guide frame is an image of the
  subject, so ordinary segmentation applies.
- **N3 An anchor for alignment.** The solve registers neighbours and chains spans, and its
  own held-out error grows with depth and with dark, glinting subjects (Q2: 2.2 to 6.5
  plane px on A7CR stacks). A guide frame shares content with every plane at the scales
  registration uses, so each plane gets a direct edge to one reference: no chain, no
  drift, a fixed gauge, and a plane that moved (a wing lifting in warm air) stands out
  against it. Take one at the start, one at the end, and one every N planes: their mutual
  registration measures the thermal walk (1 to 6 px on record) independently of the
  stack. This is "do not chain alignment edges or rely on one fixed reference" answered
  with a reference that is in focus everywhere. *First trial (section 3.10):* planes up
  to 1,500 focus units from the guide frame registered against it with the same
  magnification law as the solve (18.5 against 18.25 ppm a unit), but the quick estimator
  left residuals of 2 to 5 px, far too coarse to judge the solve, and one f/22 frame is
  itself out of focus beyond about 600 units on a subject this deep. Unproven; the next
  trial needs the engine's estimator, sharp-tile weights and several guide frames.
- **N4 Low-frequency truth.** In a focus stack the coarse bands are the hard ones: every
  plane's coarse band contains every other depth's blur, which is where halos, glow around
  bright features and rims at depth steps come from, and why the merge needs pooled
  evidence and an ensemble gate. A stopped-down frame is a physically all-in-focus picture
  at coarse scales. Take the base band and the two or three coarsest pyramid levels from
  the guide frame (registered, flux-matched), and let the stack supply only the scales the
  guide frame cannot resolve. The same frame gives the per-plane flux reference (Q21) and
  the "true shadow level" the fusion work could not establish to better than 5 %.
- **N5 An opacity cue for occlusion.** A wide aperture sees around a thin foreground
  (a bristle, a vein, a wing edge) when focused behind it, which is the see-through
  ghosting four earlier attempts could not fix for want of "an opacity estimate". The
  stopped-down frame shows what actually occludes what. Where the stack's result shows
  background through a structure that the guide frame shows as opaque, the nearer layer
  wins (Q18).
- **N6 The dust frame.** Sensor dust is sharpest stopped down, which is why f/22 against a
  plain ground is the classic dust test. The guide frame is a dust map of this session
  for free (Q33), and the Setup page's dust sitting becomes one command.
- **N7 A glint census at every depth at once.** Today's sparse survey read the brightest
  site at 30.5 times the 1.3 s full scale and planned for 60.9; one in-focus plane
  measured 62.8 (section 3.4). A guide frame sees every glint near its focus in one
  exposure. Caveat below.

**What can go wrong, and how each is measured.**

- *Glints change with aperture.* A specular facet fills only part of the pupil; a smaller
  aperture keeps or loses it. Bright sites fell to a median 0.6 of their wide-open level
  by f/16 to f/22 while dim sites stayed at 1.0, but that figure mixes the shrinking of
  out-of-focus glint discs with any true angular selectivity (UNVERIFIED: a short-exposure
  pair per aperture would separate them). So N4 must exclude specular sites (the highlight
  group already marks them) and N7 needs a calibration factor.
- *Focus shift with aperture* (spherical aberration): compare the best-focus plane of a
  wide-open and a stopped-down mini-sweep once per lens.
- *Exposure:* f/22 costs 16 times the light: 16 s at the 1 s base, or 4 s at ISO 400.
  Guide frames tolerate noise (they supply coarse bands) and sway (they are registered).
- *Field:* the entrance pupil stays where it is, so perspective does not change; vignetting
  does, smoothly.

**Order of work.** N1 needs only H24 (an `aperture` command) and a button. N4 and N5 are
engine experiments that can run on files already on disk (today's stack and its guide
frames are kept); N3 needs a better trial than today's before it is worth building.

### 5.2 A stopped-down guide stack (for bristles and deep subjects)

- **N8** Where N5 needs depth as well as opacity (crossing bristles), a coarse second
  stack at f/16 with four times the step supplies occlusion order and the mid bands at
  every depth: about a quarter of the planes at eight times the exposure. Interleaved by
  the host (aperture is a per-group property once H24 exists). L; only after N3 to N5
  show what one frame cannot do.
- **N9 Aperture as a plan variable.** On planes that hold a few per cent of the picture
  (W8) a one-stop smaller aperture doubles the depth each covers. The tile measure of
  section 3.5 cannot say what that costs on in-focus detail (a tilted subject gains depth
  inside every tile); a slanted-edge series on the slide would. UNVERIFIED, cheap to
  measure.

### 5.3 Sixteen-shot pixel shift

- **N10** The camera accepts it over the tether (section 3.3): sixteen RAWs in 19 s at
  0.6 s. What the sixteen positions looked like on this rig: the half-photosite lattice is
  there, smeared by 0.1 to 0.5 px of sway over the 50 s a group takes at 2.5 s, so a
  sixteen-shot assembly cannot assume the commanded pattern. It must place each member
  where it was measured (N11).
- At the owner's aperture the optics pass little beyond what four shots sample: green's
  cutoff is 0.53 to 0.59 cycles/px against a four-shot Nyquist of 0.5, so sixteen shots
  buy alias suppression and noise, not resolution (a published A7R IV test reaches the
  same conclusion). **Where it pays is the bare lens:** without the 2x converter the
  working aperture is about f/6.5, the green cutoff near 285 cycles/mm against the 133
  that four shots sample (DERIVED, on record since 2026-11-14). Sixteen shots on the bare
  lens would resolve what the converter resolves over four times the area: tiling without
  a stage. One stack with the converter off decides it; the owner could not shoot it when
  it was first proposed, and the tether no longer stands in the way.

### 5.4 One assembly for any burst

- **N11 Place every member where it was measured.** Four-shot assembly today requires the
  four canonical parities and agreement within half a pixel after a first-order
  correction, and refuses the group otherwise: 7 of 16 groups with the owner walking,
  none with the house quiet, 63 retakes and 10 single-shot planes in today's stack
  (sections 3.6, 3.7). A merge on measured positions
  (kernel regression per colour onto the output grid, with a robustness weight, as in
  hand-held multi-frame super-resolution) treats a clean four-shot group, a group with a
  slipped member, a group that swayed 0.3 px, five members where one is dropped, and a
  sixteen-shot group as the same problem. It subsumes Q26 to Q28, makes the retake gate
  about blur inside a member and not agreement between members, and is what makes flash
  (R1) pay in full. L, and probably the most valuable single engine change for this rig.
- **N12 Lucky members.** With N11 the host can ask for one or two extra members per group
  and the engine weights them by measured blur; a retake becomes "one more member", not
  "the group again" (10 s today).

### 5.5 An exposure ladder chosen from the subject

**What was measured** (one plane in focus, f/5.6, ISO 100; radiance per site from the
longest unpinned exposure of five, in units of the 2.5 s frame's full scale): median
0.0049, 99th percentile 0.54, 99.9th 5.0, maximum 32.7. Sites above full scale: 369,549
(0.61 % of the frame); above 4 times, 83,314; above 8 times, 23,962; above 16 times,
1,462; above 32 times, one. The camera's shutter steps measured 4.01, 4.00, 4.00 and 3.98
where the nominal values say 4.17, 3.6, 4.17 and 4.0.

- **N13 Three tiers, not two.** With the base at 1 s and the short group at 1/60 s, a
  site just above the base's clip is read from a frame with one sixtieth of the light:
  signal-to-noise about 25 where the site next to it, just below the clip, has 198. Most
  highlight sites are only a little over: at this plane 93 % of the sites above the 2.5 s
  clip lie within 8 times it. A middle tier at one eighth of the base reads them at about
  70. The engine already records extra tiers and ignores them (`highlight-fusion.rs:200`).
  The iridescent bands are the picture on this subject, and they are exactly these sites.
- **N14 A long tier for the body.** The median site sits at half a per cent of full scale
  at 2.5 s (0.2 % at the advised 1 s: about 75 electrons, signal-to-noise near 8 a
  sample), and the tone curve then lifts it seven stops. A long group (4 to 8 times the
  base) on every plane, or every second, lifts the membrane and veins out of the noise
  while the base and short tiers hold what it pins. The host's re-shoot offers a shadow
  pass and the engine ignores it today. More light (R3) or flash (R1) does the same in
  less time, which is why this and section 6.1 belong together.
- **N15 Choose the ladder from the survey's histogram.** The survey holds per-position
  maxima and percentiles for long and short frames; the advice reduces them to one
  shutter pair. Pick the number of tiers and their ratios so that no populated range of
  radiance is read at a signal-to-noise below a floor, and show the choice as a small
  histogram with the tiers drawn on it (a lens, in the app's sense).
- **N16 React when a short group still pins.** The survey underestimated the peak by a
  factor of two at one plane (N7). When a plane's short group has pinned sites, append a
  shorter group at once (the X5 reactive pass is built and has never run on the rig).
- **N17 Read the camera's real shutter times.** Ratios are re-measured per pair today
  because the lamp drifts; the nominal step ratios are also wrong by up to 11 %. Keep a
  per-body table of measured ratios (a Setup sitting) so a refused ratio fit can fall back
  to a number that is right.
- **N18 The second gain stage probably does not matter here** (photon-limited at every
  level measured; the earlier ISO test read 12.1 against 11.0). One A/B closes S6.

## 6. The rig: light, stillness, motion

The measured limits today are light and stillness, not the lens or the engine: flat areas
reach about 10 % of full scale at 0.6 s; the camera sways 0.2 to 0.6 px rms against the
subject at closest focus (about 2.6 Hz or an alias); with the owner walking 7 of 16
four-shot groups fail their check, with the house quiet none, and even then members sit a
median 0.16 px from where they should (section 3.7); the close tile keeps a third of its
vertical fine detail. Everything below is
hardware the Pi can drive (its 40-pin header is unused, H37). Sources for outside facts
are in [reviews/external-research.md](../../experiments/improvement-opportunities-2026-11-28/reviews/external-research.md).
None of this section is measured on this rig; each item names the cheapest test.

### 6.1 Flash: the largest single lever

- **R1 Flash-lit pixel-shift groups.** Sony's A7CR guide states that Pixel Shift Multi
  Shooting fires the flash with a sync speed of 1/8 s (the optical wireless flash cannot be
  used; the interval should allow for recharge). A speedlight at 1/16 to 1/64 power lasts
  60 to 130 µs (Godox V1, measured by a third party; repeatable within about 3 %). At the
  measured sway (0.5 px rms at 2.6 Hz peaks near 12 px/s) that is 0.001 px of smear inside
  a frame, against 0.4 px over 1/30 s and the whole oscillation over 1/4 s and longer.
  What remains is displacement between members, which the engine already measures per
  member to about 0.01 px and which Q26 to Q28 and N11 turn from "demote the group"
  into "register the member". DERIVED.
  - *Gains:* the sway stops costing resolution inside a frame (the measured vertical loss
    at closest focus is the largest loss in the system); planes drop from 11 to 13 s at
    1.3 to 2.5 s exposures toward the camera's 4.3 s floor; ambient light and lamp warm-up
    stop mattering; heat on the specimen falls.
  - *What it needs:* a flash on the hot shoe or a sync cord (radio triggers with pixel
    shift are unverified); flash mode and compensation over the tether (H27) or manual
    power on the unit; the pixel-shift interval as the recycle time (H26); **per-frame
    light normalisation** because low-power pops vary a few per cent (the engine has no
    per-plane gain on the default path, Q21; within a group members are already
    gain-normalised); highlight groups as a flash-power tier instead of a shutter tier
    (H40); a modelling light for live view (the existing lamp, off during exposures).
  - *Risks:* dropped pops; overheating at high power over thousands of frames (use two
    units at low power); thin membranes are reported to twitch under flash from sudden
    heating, and a dragonfly wing is exactly that subject, so test it first.
  - *Cheapest test:* one plane of the calibration slide, flash against lamp, compare
    member registration and the vertical-to-horizontal detail ratio.
- **R2 Light pulse as a global shutter.** Pixel shift runs on the electronic shutter,
  whose readout is around 0.05 to 0.1 s on this sensor family (forum figures; unmeasured
  here). With continuous light, a short exposure samples rows over that time, so sway
  becomes a row-dependent shear, not a uniform blur. A flash or LED pulse inside the
  window where all rows integrate has neither. Mapping that window (1 ms pulses at
  stepped delays; a partly lit frame shows the edge) is a one-evening experiment that also
  measures the readout time nobody has measured on the 7CR.
- **R3 More continuous light, if not flash.** Reported figures: a 150 W COB at 170 mm gave
  about 5 stops over a small LED lamp. The KL 1500 halogen through fibre guides is dim and
  drifts 8 to 11 % as it warms. A high-CRI COB (or two) lit only during exposures from a
  Pi-switched driver takes exposures to 1/50 to 1/250 s: blur falls roughly 3x at 1/15 s
  and 13x at 1/60 s (DERIVED from the sway spectrum), capture time falls to the floor,
  and heat stays low. Row-wise registration (R2) then matters.
- **R4 Per-frame light meter.** A photodiode on a Pi input, or a white reference patch in
  the frame corner, read per exposure: removes lamp drift and flash variation from the
  stack before the merge and from the exposure-ratio fit of highlight groups (the ratio is
  re-measured per pair today because the lamp moves 5 % between groups). S.

### 6.2 Polarisation and the direction of light: glare as a controlled variable

The dragonfly wing shows the problem at its hardest: the picture is glare and interference
colour on a subject whose diffuse level is under 1 % (section 3.4). Highlight groups keep
the glare from clipping; they cannot show what is under it, or light the parts of the
membrane that no lamp position reaches.

- **R5 Switched polarisation banks.** Two LED banks behind crossed polarising film and a
  fixed analyser on the lens; the Pi picks cross or parallel per group, with no moving
  part. Cross removes specular glare and shows veins, pigment and what lies under a
  glint; parallel minus cross is the specular layer (glare and thin-film colour) on its
  own. One registered capture yields a **glare control in Develop** (how much specular to
  add back, and where), which no stacker offers because none controls the light. Costs
  about 2 stops; metallic cuticle goes nearly black under cross, so it is a per-subject
  choice. A museum drawer imager already automates a polariser wheel; nothing published
  combines it with focus stacks. *Test:* two film-covered lamps and a polariser on the
  lens, one plane, by hand.
- **R6 Cross-polarised group as highlight recovery.** For the pinned planes only, a
  cross-polarised group recovers the colour under the specular instead of only unclipping
  it; it slots into the existing highlight-group machinery as another tier.
- **R7 Direction channels.** Four to eight switched sectors (an addressable ring or four
  lamps on Pi outputs), each a group per plane, fused with one depth index. Yields (a)
  **coverage**: the union of the specular coverage of several directions lights the whole
  membrane instead of the stripes one lamp reaches (compare the two pictures of section 3.6); (b)
  per-pixel maximum, minimum or median across directions as specular-free or
  specular-rich renders; (c) surface normals and a relightable result (photometric stereo
  on focus stacks is unpublished for insects; near lights cause "cupping", so a chrome-ball
  probe per channel belongs in the rig profile). Capture time multiplies by the number of
  directions, so it wants R1 or R3 first. *Test:* four lamps by hand on one plane.
- **R8 Wing mode.** A switchable transmitted or dark-field back light as a second channel
  for venation, beside reflected light on black for interference patterns (they are
  invisible against white). Registered channels, blended in Develop.
- **R9 UV-induced fluorescence** as a registered channel (a 365 nm source with a blocking
  filter is reported to show wing veins flash does not); needs an interlock for eye
  safety.
- **R10 Diffusion.** What matters is how much of the sphere around the subject the
  diffuser covers; a paper or foam dome with the lamps outside costs nothing and changes
  glints from points to soft sheens. Worth one comparison plane before any electronics.

### 6.3 Stillness

- **R11 The rigid frame** (the owner's v3 design, estimated 300 to 400 Hz with ideal
  joints against a tripod's 5 to 15 Hz) is the cure for the sway and for the 1 to 6 px
  thermal walk; nothing in software replaces it. The acceptance test already exists: the
  30-shot RAW burst and the half-stack vertical-to-horizontal detail ratio at closest
  focus (0.32 to 0.51 today against 0.74 to 0.86 at life size). Isolators that resonate at
  3 to 4 Hz sit beside the 2.6 Hz sway and would not attenuate it.
- **R12 Find the source before building.** Untested: SteadyShot or lens OSS active (H29:
  read and assert it); the lamp's fan on the same surface; the tripod's column. The
  camera's own registration is the only sensor of the quantity that matters (camera minus
  subject): a geophone (16 µV for 0.5 µm at 2.6 Hz, well above amplifier noise) is a cheap
  sentinel for footsteps and doors, an accelerometer is not (the ADXL355's floor is 2.6 µm
  rms in a 10 Hz band).
- **R13 Use the stillness you have (software, no hardware).**
  - *Measured settle gate:* expose when tracked motion is below a threshold, not after a
    fixed delay (needs H6's faster live view).
  - *Lucky members:* with flash or short exposures, take five members for a four-shot
    group and keep the four that register best; with long exposures, score blur per member
    and retake only the worst member, not the group.
  - *Phase-gated exposure:* a 50 ms window at the oscillation's turning point smears about
    0.06 px against 0.56 px at the zero crossing (DERIVED); needs a phase estimate from
    live view.
  - *A stillness log:* every group already measures member offsets. Plot them against
    time of day across captures: it would have shown the owner today whether walking in
    the house matters (section 3.7), and it is the instrument for R11 and R12.

### 6.4 Motion beyond the lens

- **R14 XY stage for tiles** (deferred by the owner; the close tile showed about twice
  the real detail at 2.83x). When it comes: a commanded grid, overlap correlation and a
  global solve with depth maps stitched alongside (the MIST and ASHLAR method); flat-field
  first; parallax in overlaps is the known failure with a non-telecentric lens, so seams
  must follow depth. Stage repeatability of ±3 to 10 µm is 2 to 7 px: the stage guarantees
  overlap and the images close the loop.
- **R15 Stage metrology by image.** Calibrate any axis (the lens's focus units, a rail, an
  XY stage, a by-hand micrometer) with the camera and the slide: step, backlash,
  repeatability. The Setup spec's Return sitting is this for the lens.
- **R16 A rotation axis** for true stereo pairs and, later, stack-then-reconstruct 3-D
  (recent work shows focus-stacking each view first, then Gaussian splatting with the
  stage poses as a warm start). Iridescence and transparency break multi-view consistency,
  so this is for beetles, not wings.
- **R17 The body.** The A7R VI (shipped June 2026) syncs flash at 1/50 s in pixel shift,
  reads out about five times faster and allows lossless-compressed pixel-shift RAW. Not a
  recommendation; a fact to weigh if R1 becomes the way of working.

## 7. Capture workflow and calibration

Today was the first time the one-button calibration met a subject that had been re-staged
since the last plan (the owner's "slightly differently staged" dragonfly wing: now a close,
steeply tilted view near the lens's near end). Section 3.1 and 3.2 give what happened;
the items here are what it suggests, followed by what the project's own notes already
list as open.

### 7.1 From today's run

- **W1 "Find the subject" must not depend on history.** The pass seeds its sweep from the
  marks, else the plan's held range, unless the lens position differs from the position
  at connect (`crates/strehl-ui/src/capture-workspace.rs:1155-1181`). Twice it swept
  29,750 to 35,750 around yesterday's range while the wing sat at 56,900 to 59,900, found
  the only sharp thing there (dust on the backdrop, 105 and 116 tiles at 34,060 to
  34,250), called it the subject and went on to the test pair and the survey. MEASURED.
  - Make the first stage a look, not a memory: a coarse scan of the whole travel costs
    about 40 s (13 positions at 3,000 units found the wing today; 24 more at 400 units
    refined it), and the specified "Search the whole travel" action is unbuilt. Run it
    whenever the seeded window fails a plausibility test.
  - Plausibility tests that would have caught it: the kept tiles cover a few per cent of
    the subject outline where a subject covers most of it; the sharp tiles are isolated
    specks with no neighbours at adjacent positions; the frame at the "busiest" position
    is mostly large, bright, smooth discs (out-of-focus glints), which the level and
    glint maps already measure.
  - "Moved since connect" is `position != connect_position`: bringing the lens back to
    where it stood at connect reads as not moved (it did, in pass 2). Track commanded
    moves instead.
- **W2 Held values can contradict measured ones, silently.** After the successful pass
  the host plan had the new step (14) and exposure (1 s, highlight groups at 1/60 s) and
  the old marks (32,332 to 33,169): "61 planes planned", every one of them 24,000 units
  from the subject. The measured-or-held rule kept the marks because they were set. The
  review card (U11) must show held values beside measured ones and refuse Start when the
  marks lie outside the measured in-focus range, in words ("your marks are 23,700 units
  from where the subject is in focus · Use the measured range").
- **W3 Stopping a pass leaves the camera in single-shot mode, and the next pass inherits
  it.** After pass 2 was stopped the camera stayed at one shot per plane; pass 3 then
  "restored" one shot and the plan read `shots 1` with single-shot highlight groups, on a
  rig that was four-shot when the session began. OBSERVED once. The pass should restore
  the state recorded when the calibration was first asked for, and the plan should say
  "four-shot" as a choice the owner made, not a camera state it inherits (H16).
- **W4 The pass took 8 min 42 s against the "about 5 minutes" on its button.** Sweep 37 s,
  light wait 21 s, test pair 21 s, survey 425 s (135 frames at two shutters: 3.15 s a
  frame), read 21 s. A deep subject (3,000 units against yesterday's 800) needs a longer
  survey, and each frame pays for a shutter change that drains the upload queue (H1, H3).
  Estimate the time from the sweep's range before the survey starts, show it (U12), and
  fix H1 and H3: the survey should cost about 2 s a frame.
- **W5 The exposure advice meters the top 0.1 % while the body's median sits at 0.5 % of
  full scale** (survey, green: p50 0.0053, p99 0.65, p99.9 1.07 at 1.3 s; glints to 30
  times full scale). The advice ("a highlight pass at 1 s with a short group at 1/60 s")
  protects the top and leaves almost the whole wing seven stops down. Section 5.5 proposes
  an exposure ladder chosen from the survey's radiance histogram, including the long tier
  the engine already records and ignores. Known in part (the unbuilt treatment table and
  body median of the calibration spec).
- **W6 Tilt advice.** The wing spans 2,970 focus units (212 planes at step 14) because it
  is tilted, and the Depth lens already holds the fit: "levelling the subject about this
  axis by about N degrees would cut the stack from 212 planes to about 60". Advice only;
  the photographer may want the view. Dropped from the spec; today's staging is the case
  for it.
- **W7 A draft stack before the real one.** A single-shot, coarse-step pass through the
  measured range (about 55 planes, 2 to 3 minutes) rendered at half size shows the framing
  after alignment (the 2026-11-26 render kept 0.9862 of the field), the tone, where glints
  pin and where focus runs out, before 40 minutes are committed. The survey's kept RAWs
  are most of that draft already. (P6 is its engine half.)
- **W8 Effort where the picture is.** The survey counts in-focus tiles per position (10 at
  56,891, 275 at 57,926, a long tail to 59,861). Planes that hold a few per cent of the
  picture can be single-shot, skip their highlight group, or use a coarser step; planes
  that hold most of it get four shots and retakes. A plan as a list of positions with
  per-position treatment needs variable-step plans in the host (they exist as explicit
  positions but drop highlight groups).
- **W8b The calibration's survey is stacked as if it were a capture.** When pass 3 ended
  the desktop rendered the kept survey run (135 single frames) as a photograph: in the
  owner's window that is a render in the pictures folder and a stack in the library that
  nobody asked for. Calibration runs should carry their own capture kind and never reach
  the auto-stack.
- **W9 Remember the staging.** Lens memory is keyed by focus position and subject name
  only. Keep the last calibration's live frame with the plan and compare it with the
  current one at connect: "the picture has changed since this plan was made" is a
  one-frame test and is the general form of W1 and H9.

### 7.2 Already recorded as open (kept here so the list is complete)

- **W10 One exposure adviser.** Four advice functions are still drawn together and two
  rows say "Suggested"; `UseAdvice` sends the survey's shutter with the camera's current
  ISO (a bug by reading).
- **W11 The proof plane reports less than specified** (no measured ratio, pins in the
  base group, whether the short group holds them, body level against prediction, bytes a
  RAW).
- **W12 Staleness:** two of seven causes are built (outline changed, light settling). Add
  camera power cycle, lens moved, aperture, light power, age, and the Verify test shot.
- **W13 Missing calibration actions:** exposure-only recalibration; retaking short frames
  three stops shorter when they pin; "Search the whole travel".
- **W14 Self-stopping capture and coverage advice** (the live merge finds where no sharp
  plane exists yet and where the subject ends: 4 to 18 planes saved on record, and "the
  largest disk saving available").
- **W15 The re-shoot loop's remainder:** probe group, infill planes, pause and resume of
  highlight groups; retakes after a capture are not stacked automatically; a manual retake
  costs 47 to 73 s and lands 0.1 to 2.5 px away.
- **W16 Test runs steal "latest capture"** (after any test shot or proof, a re-shoot into
  the previous real capture is no longer offered) and stay on disk (125 to 500 MB each).
- **W17 Subject outline tools:** add/subtract brush, a depth limit, Auto on textured or
  light backdrops and on frame-filling subjects. Today's oblique wing fills the frame
  edge to edge and overlaps its own blurred far half: a hard case for Auto worth keeping
  as a fixture.
- **W18 The calibration has now met two stagings of one subject.** Every rig gate is the
  dragonfly; the sweep's near end was fragile on the first; the spec's remaining gates
  (Search further, per-value markers, staleness rings, memory by subject, the Cover,
  Light and Glints lenses) are built and unrun on the rig.

## 8. Camera driver, capture host and transfer

Source: a read-only review of `crates/strehl-capture` and the desktop's capture code
(full answers and 67 items with citations in
[reviews/capture-review.md](../../experiments/improvement-opportunities-2026-11-28/reviews/capture-review.md)),
plus what today's rig session ran into. `cap/` is `crates/strehl-capture/src/`.

### 8.1 Speed

- **H1 Every shutter change waits for the upload queue to drain.** `set_exposure` and
  `set_pixel_shift` first wait for every queued RAW and the journal to reach the PC
  (`cap/transfer.rs:952-958`). CODE. MEASURED in today's stack journal: 0.83 s median
  from `exposure_intent` to `exposure_complete` over 216 changes, twice per highlight
  plane, 6.5 % of the capture's time; the calibration survey pays it at every second
  frame (3.15 s a frame against a 1.6 to 2.3 s single-shot plane). Drain only between
  runs. S.
- **H2 Pre-move the lens during the highlight group.** Pipelining is switched off for a
  highlight plane (`cap/worker.rs:1502`). Pass the next plane to the highlight group: about
  1.2 s a highlight plane. S.
- **H3 Survey in two passes, not alternating shutters** (two changes instead of about
  sixty), or the `exposures[]` field the Setup spec proposes. S.
- **H4 Fetch the last RAW during the next group's first exposure** (known: 5.65 to about
  5.1 s a plane). M.
- **H5 Take verdict polling, journal fsyncs and hashing off the path to the shutter.** One
  GET per owed group with a 2 s timeout runs on the camera thread; every journal event is
  an fsync on the microSD and `capture_intent` embeds every property's allowed list; the
  whole `events.jsonl` is re-read twice a plane; each RAW is re-read to hash it. Background
  poller, one fsync per plane, values only, hash in the download stream. S each; part of
  the 0.03 to 0.38 s intent-to-shutter time.
- **H6 Live view is capped by three stacked polling loops** (120, 160 and 200 ms), not by
  the camera: 5.6 to 6.0 fps through the host against 30 fps at the bridge, each frame
  base64 in JSON and decoded to RGB on the Pi whether or not anything needs it. An
  event-driven pump with binary framing and a capture timestamp gives about five times the
  frames: the 37 s sweep and the 20 s stillness check shrink accordingly, and the timestamp
  is the first step to explaining why RAW focus sits +27 to +30 units from the live peak
  and why live view reads vertical motion twice the RAWs. M.
- **H7 Wired Ethernet to the Pi** (known; Wi-Fi's 58 to 69 MB/s is the bound once exposures
  shorten, which flash or more light will do). S, owner.
- **H8 16 KiB command limit against documented maxima.** 4,096 positions need over 20 KB;
  a 64-ring subject far more (`cap/remote.rs:124`). Raise the limit or page. S.

### 8.2 Robustness and recovery

- **H9 A stale plan is not guarded** (MEASURED today, section 3.1). Start would have shot
  106 four-shot planes of blur; nothing checks that anything is in focus inside the marks.
  Before Start, look: one live frame at the busiest planned position scored against the
  defocus floor of the sweep, or simply refuse when the plan's calibration is older than
  the last power cycle or lens move of more than a few sharp depths. S.
- **H10 The lens position is lost at every camera power cycle** and managed power cycles
  the camera after every capture. Today the camera woke at 51,048 with the wing at 56,800
  to 59,600 and the plan at 32,332 to 33,169. The host knows the last position: restore it
  at connect (through the approach), and show "lens returned to 58,000". S. MEASURED
  (section 3.7): from 58,000 and from 40,000 the lens woke at 51,048 both times.
- **H11 Continue an interrupted stack.** A fault, a restart or a Stop ends the run, though
  the journal holds plan, positions and planes taken; follow-ups need `result.json` and an
  in-memory pointer. "Continue from plane N" from the journal. M to L.
- **H12 A stalled pre-move turns a finished group into an uncertain-exposure fault** after
  up to 120 s (`cap/ptp.rs:526-548`), although all four RAWs were fetched; the ordinary
  focus path detects a stall in 1.5 s and retries. End the group when its files are in and
  let the focus step retry. S to M.
- **H13 A network blip aborts the run:** the capacity check is a 3 s request with no
  retry, journal uploads get 10 s where RAWs get 180 s. Treat both as "PC not ready". S.
- **H14 One missed verdict silently turns error correction off for the rest of the run**
  and the state still shows it on; verdicts live in memory only. Persist or replay them,
  fail open per group, show "checks off since plane N". S to M.
- **H15 Stopping the service kills the bridge mid-operation** (`KillSignal=SIGINT` with the
  default kill mode; no handler), skipping the camera-settings restore. `KillMode=mixed`,
  handle SIGTERM, join the worker. S to M.
- **H16 The controller should own the exposure and the shot mode.** A remote exposure is
  undone at shutdown and the body wakes with its last capture's settings (today: 2.5 s,
  where earlier notes say 1.3 s). After a stopped calibration the camera was left in
  single-shot mode (OBSERVED once today, section 3.2). Keep the intended ISO, shutter,
  aperture and shot count on the Pi, re-apply at connect, show a mismatch; restore the
  base shutter on every exit path of `capture()` (a highlight-group error leaves the
  camera five stops under). S to M.
- **H17 Persist controller settings** (manage power, error correction, retake count, plan
  settings reset on a restart; known). S.
- **H18 Stop should stop.** After `stop_calibration` during the survey the desktop reported
  the pass stopped at once while the host shot the remaining 34 of 47 survey planes (98 s;
  OBSERVED once today). Stop and Pause in a stack wait for the whole group. Send the stop
  to the host, and use the camera's cancel control if the reference has one. S to M.
- **H19 Automatic reconnect when idle; a watchdog; `Restart=always`.** An idle status
  failure faults and waits for a person; after five failed starts a minute only SSH helps.
  M.
- **H20 An in-app way out of lost-RAW intents and stray temp files** after a Pi power
  loss (today they block connect until files are removed by hand). M.
- **H21 Connect without the PC** for look-and-focus, captures refused. M.
- **H22 Say why the receiver refused** (disk full, conflict and unknown run are all 503
  and the Pi retries blind for 180 s); admit stacks by observed size (160 MiB a RAW is
  assumed where stored RAWs are 31 to 61 MB: about 2.7 times deeper stacks). S.
- **H22b Commands accepted and not carried out.** Twice today a command sent while the
  desktop was sending its own returned HTTP 200 and never ran (an error-correction switch,
  a `capture_positions`); the 2026-11-27 log records the same for an exposure and a lens
  move sent together. A second client (the phone remote, a schedule, an agent) makes this
  an everyday case: answer 409 when a command is superseded, or queue it. S.
- **H23 Possible races reported by the review (medium confidence, unverified):** two upload
  threads share one `state` string; frame names can be reused after a partial group; the
  desktop predicts `sequence_id + 1`, which breaks if the phone or a schedule starts
  something; `follow` judges highlight groups with a different rule than the stack.

### 8.3 Camera capabilities not yet used

The census of section 3.3 lists 428 properties, 176 of them writable and enabled in the
capture mode. The driver touches 21. Those worth exposing, each with what it buys:

- **H24 Aperture (0x5007): writes take 0.1 to 0.3 s and read back** (MEASURED today,
  f/5.6 to f/45 and back). The driver treats it as a run invariant. Add an `aperture`
  command and record it per group; it is the door to section 5's guide frames and to the
  Setup page's stopped-down dust frame.
- **H25 Sixteen-shot pixel shift (0xd23a = 16) is accepted over the tether** on firmware
  2.01 (MEASURED today: sixteen RAWs, 1.13 s a member at 0.6 s). `cap/ptp.rs:642` says the
  public protocol allows 1 and 4 only, and three documents repeat it. Allow 16 in the
  bridge and controller; the assembly is the engine's work (section 5.4).
- **H26 Pixel-shift interval (0xd23b)** is forced to "shortest"; the camera offers 1, 2, 3,
  4, 5, 10, 15, 30 s. 19 of 26 groups had members 0.14 to 0.50 px apart with no cause
  found. If the sensor's own shift needs settling time, a 1 s interval is the cure; if
  flash arrives, the interval is the recycle time. A 48-group A/B decides it. S.
- **H27 The flash-mode property (0x500c) and what looks like flash compensation (0xd200)
  are writable.** Section 6.1.
- **H28 In-camera focus bracket** appears to be configurable (properties shaped like its
  shot count 2 to 299 and step width 1 to 10 are writable; names unverified). Worth one
  timing test as a fast single-shot scout pass; Sony states it cannot be combined with
  pixel shift.
- **H29 Read and record what is never read:** shutter type, SteadyShot (assert off; the
  untested hypothesis for the sway), white balance (fix it for live-view measurements),
  body serial and firmware, lens identity (the camera reports "FE 100mm F2.8 Macro GM OSS +
  2X Teleconverter" as a property). Key lens travel, lens memory and the cutoff store by
  lens and body: today a lens change silently reuses them.
- **H30 Set file type, compression and drive mode at connect** instead of failing with
  "Capture mode invariant 0x5013 changed" after the camera was used by hand. S.
- **H31 A `dump` command in the product bridge** (the census took a lab build): first step
  for any new body and the core of a diagnostics bundle. S.
- **H32 Host-plus-card destination** as a safety copy for multi-hour runs (try: does the
  card write slow the group?). S.
- **H33 Sony's notice that "Camera Control PTP 2 commands may become unusable on some
  models from 2027".** The bridge negotiates PTP 3 (`0x12c`), so it is probably unaffected;
  confirm against the reference's README before a firmware update, and note Sony's remark
  that focus position values must be re-measured after body firmware 2.00.

### 8.4 Light and power

- **H34 Warm-up by measurement, and say when the light came on.** A managed-power stack
  waits 5 s while the lamp falls 8 to 11 % and the picture drifts 4 to 6 px over the next
  minutes; calibration waits a fixed 150 s counted from when this desktop first saw the
  light (today it waited although the lamp had been on for 40 minutes). Publish `on_since`
  from the Pi; wait for the level's slope, not a constant; or correct per-frame flux in
  the engine (Q21). S to M.
- **H35 Keep the light warm between captures** (managed power turns it off after every
  capture; the plug's own auto-off is the backstop), and a per-run light choice
  (`wake | keep | off`) so dark frames are dark. S.
- **H36 Optional and other plugs; a by-hand light.** Both plugs are required and must be
  one Shelly model. S to M.
- **H37 The Pi's 40-pin header is unused.** It is the cheap route to everything in section
  6: a flash trigger line, a photodiode for per-frame light, LED sectors, polariser banks,
  stepper drivers for XY and Z. A small "outputs" abstraction in the controller (named
  channels with a state per group) serves all of them. M.

### 8.5 Extensibility, operations, security

- **H38 Write the bridge protocol down and add a capabilities object** (axis range, shot
  options, exposure in seconds, sensor size, magnifier space, model, serial). M.
- **H39 A focuser seam** separate from the camera, with the bridge emitting "exposures
  done" so any focuser can pre-move: the place a rail, a Z block or an XY stage plugs in.
  M to L.
- **H40 Tile index, light set and flash power as manifest fields** (a tier is a shutter
  code today; file names are a fixed pattern). L, when the hardware exists.
- **H41 Build identity over HTTP, a health block and a diagnostics bundle.** Bridge stderr
  is discarded; Pi temperature, throttling and Wi-Fi rate need SSH. S to M.
- **H42 One tracked deploy for both sides** with versioned directories and rollback; the
  Pi deploy imports a git-ignored helper and its health check requires both plugs. M.
- **H43 A scripted-camera test of a whole run** (highlight groups, stalls, partial
  groups) and `--self-test` on the Pi. M.
- **H44 Security:** the plugs take unauthenticated commands (any LAN device can cut camera
  power mid-exposure); one static key crosses Wi-Fi in clear on every poll;
  `/opt/strehl-capture` was world-writable and first on the library path; the service user
  has password-less sudo. Shelly digest auth, key rotation or per-request HMAC, root-owned
  0755, a narrow sudo rule. S to M.
- **H45 Stale capture documents** (`docs/pi-capture.md` still describes a four-RAW queue,
  one upload and a five-second lamp warm-up; "Connect your A7C II"; "inspect the SD card").
  S.

## 9. Desktop: Library, Capture, Stack, Develop, Export

Source: a review of 72 offscreen renders of the installed build (`desktop-f88d128f907bcfba`,
isolated catalog copy) and targeted code reading; full list with citations in
[reviews/ui-review.md](../../experiments/improvement-opportunities-2026-11-28/reviews/ui-review.md)
(119 items, 20 bugs). Static renders say nothing about smoothness; every change to a
scrubbed or animated surface still owes the before/after frame timing rule 51 asks for.
`ui/` below is `crates/strehl-ui/src/`. Items the project's own notes already list as open
are marked (known).

### 9.1 Bugs worth fixing first (all small)

| # | What | Evidence |
| --- | --- | --- |
| U1 | **In-flight "started HH:MM" always shows the current time.** `local_time_in(-elapsed)` clamps negative seconds to zero. | CODE `ui/capture-flight.rs:1723`, `ui/capture-style.rs:754`; seen in two fixtures |
| U2 | **Start is live during the one-button calibration pass**, and bare Enter starts a capture with no confirmation. `start_blockers` tests the old step calibration only. One stray key commits the rig and tens of GB. | CODE `ui/capture-preflight.rs:223`, `ui/capture-station.rs:1357`; fixture shows "Ready" with an enabled Start while calibrating |
| U3 | **A dead control and three dead lenses on Stack.** "Render 2 vs Render 1" discards its result; lenses 3 to 5 are drawn, bound to keys and can never be chosen; "0 of 6 checks need a look" counts two rows hard-coded "Not measured". | CODE `ui/app-station-stack.rs:42-52, 284-306, 1208` (known for the lenses) |
| U4 | **Export history table overlaps** at fixed column offsets; long names run into the next column. | CODE `ui/export-station.rs:1217` |
| U5 | **Collisions at 1280 x 800** (minimum is 1060 x 720): Library counts under the search field, Stack detail chips under Fit/100 %, Capture "Subject" over "Ready", magnifier label clipped. | OBS three `-small` renders |
| U6 | **The Live View panel covers the subject box's lower-right handle; the Depth legend sits on the lower-left one.** At 1280 px the panel hides a third of the picture. | OBS `02-capture-plan*.png` |
| U7 | **Offline Calibrate note blames the host** ("update it to calibrate") when it is simply not connected. | CODE `ui/capture-plan.rs:847` |
| U8 | **The calibrated inspector overflows**; Exposure falls below the fold and a line is cut in half (known: about 60 px at 1680 x 1050). | OBS |
| U9 | **AVIF exports show blank tiles** on the subject page (both of the owner's ticked presets are AVIF). | CODE `ui/library-previews.rs:542` |
| U10 | **Wrong or stale words:** "Scale comes from the lens data recorded in the RAW" (it does not), "PROJECT / source bracket / RESULT" empty states, "No longer in Projects", "Circle an issue in Edit", a recipe help text naming "the weevil", a developer note shown in Preferences, the engine room showing the Stack station's key hints. | CODE + OBS |

### 9.2 Capture

- **U11 One review-and-accept card after calibration.** Values arrive field by field with a
  per-field "Use". The owner asked for one button, then review, adjust, confirm: show one
  card ("range 37,112 to 37,758 · step 6: 112 planes, 8.2 min, 29 GB · 1/8 s ISO 100 · highlight
  groups every 2nd plane"), with Accept all and Adjust, then Start. Fold step 2's six rows
  to one line once accepted (fixes U8). M.
- **U12 Calibration progress with named stages and time left.** Today one sentence and
  five unlabelled ticks, with "about 5 minutes" promised. Name them (Sweep · Light · Test ·
  Survey · Read), show time left and each value as its stage ends. S.
- **U13 A real Connect control and a by-hand line.** "Connect to the Pi first" is printed
  twice; the ways in are "SETTINGS" and a 9.5 px caps link. Step 1 gets a primary Connect;
  the black canvas says what to do, including "No rig today? Shoot on the camera and bring
  the folder in". The connection window itself is pre-Studio egui (collapsing headers,
  spinner) with a specific LAN address as placeholder: rebuild it as a sheet or fold it
  into the Setup page. S + M.
- **U14 A finished capture says what happened next.** The footer offers "New capture"
  while the top bar reads "Nothing running". Add a Next row ("Stacking now · 2:10 left ·
  Open" or "Not stacked: reason · Stack now") and make "Open the stack" primary; replace
  the end-of-capture paragraph with a four-row tally (first try · after a retake · one
  shot · failed every try). S.
- **U15 Focus units only.** No micrometre appears anywhere in Capture. With a measured
  scale (S4, U51) show "664 units ≈ 1.9 mm · step 7 ≈ 20 µm" and a live
  scale bar and field of view on the canvas. M.
- **U16 The lens toolbar is one flat row of fourteen controls.** Group it (LENS, one of ·
  AIDS · OUTLINE) and give lenses keys 1 to 5 as on Stack. S.
- **U17 Tell me when it is done.** No toast, taskbar progress or sound exists (grep), and
  "Tell my phone" was never built. Windows toast with Open, taskbar progress, optional
  chime and webhook for capture end, stack end, a fault, and "needs you". S to M.
- **U18 Glance should use the window:** ring and type scale with the window, whole top
  rule colours when it needs you. S.
- **U19 Capture presets and a views checklist.** Named presets ("Small beetle 2.8x") for
  step policy, settle, exposure and highlight groups; dorsal / lateral / ventral / head as
  planned stacks under one subject. M.
- **U20 Ghost of the last hero over live view** for re-posing a specimen; a "Dust" lens on
  the proof plane that marks specks on the ground before a ten-minute capture. M.
- **U21 Caps links look like caps labels** ("CHECK STILLNESS (20 S)" against "SUBJECT").
  Give actions one consistent mark. S.

### 9.3 Stack and the engine room

- **U22 Checks that act.** Rows are hover-only. Empty planes: mark them on the rail and
  offer "Leave out and render again"; Range: hold the first and last plane; Alignment:
  open its evidence. Rewrite engine wording ("ON (sidecar), reference frame 76, 153 placed
  / 0 refused, 0.0 s") as a sentence. M.
- **U23 Show what the engine quietly gave up.** The render log holds the facts a user
  needs and the UI shows none of them: groups demoted to one shot, planes whose highlight
  group was refused, restoration skipped or run from a borrowed fit, an alignment held-out
  error above the engine's own 4 px "usable" line (6.5 px on the 2026-11-26 dragonfly, 4.4
  on a weevil stack; section 4.6). One Checks row each, from a render receipt (Q40).
  S to M.
- **U24 Compare two renders.** Build hold-to-flicker and reuse Develop's split line at the
  same viewport; Renders rows get date, duration, size and the recipe difference from the
  previous render, plus rename / delete / set as hero. M.
- **U25 Leave planes out.** The recipe has only a prefix limit. Drag a range on the rail,
  "Leave out planes 1 to 6", render again (also the manual cure for a sneeze). M.
- **U26 Quick look.** A half-size or every-other-plane render with its own estimate before
  the full one (`--draft` and half-size TIFF exist). S to M.
- **U27 Recipe panel** still uses pre-Studio widgets; mark settings that differ from the
  shown render and state each option's cost. The quality switches of section 4 need to
  appear here before the owner can try any of them (the desktop strips every `STREHL_*`
  variable). M.
- **U28 Filmstrip:** 15 tiles of 75 x 45 px for 153 planes and dark; add a draggable strip
  height, display gain on previews and density that follows the rail's zoom (measure scrub
  cost before and after). Plane hold leaves 200 px unused and shows five maps reading
  "100 % kept". M.
- **U29 Activity log is empty for a saved render.** Show the saved log's summary: stage
  times, GPU or CPU fold, cache hits, Open log, Copy. S.
- **U30 Engine room:** 8 to 9 px text, old vocabulary, stays dark in Lightbox; over budget
  at 6,000 planes (known). M.

### 9.4 Develop

- **U31 Tool keys and sliders.** Nine unlabelled 16 px icons whose keys (V C I B J K R L N)
  appear nowhere; sliders are pointer-only. Print the key under each icon; click a number
  to type, arrows ±1, Shift ±10, Shift-drag fine, a visible reset. S to M.
- **U32 Histogram and clipping.** 64 grey bins in 54 px with its caption painted over it;
  clipping marks only pure black and white from a 1024 px mask. Per-channel histogram with
  clip flags, per-channel and out-of-gamut clipping for a chosen export preset, and the
  RAW-referred clipping view (known, unbuilt): "which sites were pinned in the capture
  itself, and did the highlight group hold them". M.
- **U33 Detail by size.** The Detail group is one sentence. An eight-band equaliser on the
  app's own detail sizes (2 to 256 px, the spectrum colours of the Stack lenses), plus
  noise reduction driven by the engine's variance map (Q45). Distinctive and
  consistent with the lenses. L.
- **U34 Tone and colour for iridescent subjects.** Adjustments stop at ten sliders. Add a
  point curve and per-hue hue / saturation / lightness; interference colours on a wing need
  exactly that. L.
- **U35 Depth-aware retouch.** The depth brush picks its plane range blind on a 30 px rail.
  With an exported depth map (O1) the brush takes its source plane from the depth
  under the cursor and the wheel walks depth; add a preview and "take the range from the
  core sample here". This is the Zerene/Helicon retouch workflow without the hunting, and
  their users report one to two hours of it per image. M to L.
- **U36 Find dust.** Propose specks on the ground for one-click accept (the Backdrop tool
  already separates subject from ground); heal gets a draggable source and a stroke mode
  for fibres. M.
- **U37 Backdrop to a clean ground** (black, white, grey, gradient) with edge defringe,
  from the capture's subject outline. M.
- **U38 Crop:** aspect row, rotate 90°, flip, straighten along a drawn line. S.
- **U39 Versions:** thumbnails, rename / delete / duplicate, compare-with-current, "Before"
  as any saved version, a visible history list; the heading prints a run folder id. M.
- **U40 Measure and annotate.** With a scale: drag for µm, measurements listed in Layers,
  optional burn-in, publication labels and arrows; later, depth-corrected lengths
  (section 10). M.
- **U41 Match the views.** Paste or sync a develop recipe across a subject's stacks. M.

### 9.5 Export and outputs

- **U42 Destination below the fold; size as a drag-number.** Put the folder in the footer;
  offer Full · 4096 · 2560 · 2048 · Custom and, for print, centimetres at a ppi. S.
- **U43 Encoder effort hides its price** (effort 10 makes the HDR preset "about 12 min";
  the measured trade is 172.5 s against 39.0 s for 2.6 %). Show the trade beside the
  number; use history ("53 MB last time") when settings match. S.
- **U44 Name tokens:** add {stack} {render} {version} {planes} {mag}; drop empty tokens;
  the table shows the format, not the preset's name. S.
- **U45 Capture facts in metadata:** lens, magnification, planes, step, four-shot, taxon,
  µm per pixel; Audiovisual Core / Darwin Core sidecar for collection users. M.
- **U46 Batch export from a Library selection.** M.
- **U47 New outputs** (section 10): through-focus clip, rocking/stereo/anaglyph, depth map
  and relief, deep-zoom tiles with a ruler, gain-map JPEG beside HDR AVIF, a plate of
  several views with scale bars. M to L each.
- **U48 Print targets:** size, paper-white preview, ICC soft proof (README: not
  implemented), and "honest print size" from measured sharpness, not pixel count. L.

### 9.6 Library

- **U49 Empty states.** An empty Library is a blank page; station empty states speak the
  pre-Studio model. A ruled placard with three actions, per-filter lines. S.
- **U50 Stack rows cannot be told apart** (machine ids, date, planes). Default a title from
  facts ("24 Nov 15:51 · dorsal") and add a facts line ("153 planes · step 7 · 4-shot · ISO
  100 1/8 s · 12 min · 6.0 GB · differs from the previous stack: step 7 to 5"). S.
- **U51 Optics profiles and specimen metadata.** Every one of the 18 subjects reads "not
  calibrated"; scale is typed per subject. Named profiles (lens + magnification to µm per
  pixel), measured once from the slide and inherited; a Specimen block (taxon, sex/stage,
  locality, collector, collection number, preparation) and a view tag per stack, feeding
  search, name tokens and export metadata. M.
- **U52 Storage sheet.** Per volume and per kind (sources, renders, linear masters, caches,
  exports), subjects by size, with Compact, "delete all but the newest render", "clear
  caches"; today the card links to Capture. Include the 2.4 GB of test-shot runs that stay
  on disk (known). M.
- **U53 Picks, marks, filter chips; list-view headers that sort; a light table** for two to
  four renders with synced zoom. M to L.
- **U54 Back up or move the library; a "Missing files" filter** (11 stacks' sources are
  missing in the owner's catalog; known). M.

### 9.7 Across the app

- **U55 Window state is not kept** (fixed 1440 x 940 start). Save size, position,
  maximised, monitor and zoom per station. S.
- **U56 Keys:** Ctrl+1 to 5 for stations, Z / Ctrl+0 / +/- zoom in every viewer, a `?`
  sheet generated from one key table; the palette has about 20 commands and lacks Render
  again, Calibrate, Start/Pause, Before/After, lenses, Copy diagnostics. S to M.
- **U57 Preferences holds six settings.** Add default folders, units, text size (9.5 px
  caps exist; add a 90 to 150 % scale and an 11 px floor), fold device and thread cap, cache
  sizes with Clear, notifications. M.
- **U58 About and diagnostics:** build id, GPU and backend, fold mode, cache paths, host
  and bridge versions (the host serves no build identity today), Copy diagnostics. A panic
  hook with a crash report and a next-launch notice. S to M.
- **U59 One vocabulary.** "photos", "frames", "captures", "planes", "result", "render"
  and "Projects" all appear. Fix a glossary, sweep the strings, and make every caps label
  clickable for its two-line definition ("kept", "one shot", "proof", "sharp depth"). M.
- **U60 Try the studio without a rig.** The synthetic capture fixtures exist: offer a
  sample subject from the empty Library that walks all five stations. M.
- **U61 Station-scoped undo; undo for the capture plan** (marks, step, Use). M.
- **U62 Agent interface:** export cannot use a preset, resize or add the scale bar; no
  delete/merge; no way to stage the screen or screenshot the live window; no live trail
  with per-step undo and a visible Pause/Revoke while a session is attached. M.
- **U63 Smoothness has no end-to-end measure.** CPU paint timings exclude presentation,
  decode and input; three spike classes are unattributed (25 to 44 ms at the start of a
  long render, 14 to 28 ms in the zoomed plane view, 33 to 48 ms after a large export;
  known). Build one harness that records input-to-photon frame times for a scripted scrub,
  zoom and pan, and gate UI changes on it. M.

## 10. New products of a stack

Strehl holds things no other stacker holds at render time: the aligned planes on a GPU,
the focus position of every plane in lens units, a noise model, and (once O1 lands) a
depth map. Competitors ship weak versions of most of the following; their users'
complaints are quoted in the review.

- **O1 Depth map with confidence, as a first-class output.** The engine measures depth on
  every four-shot render and writes none of it. Accumulating two sums in the fold (weight
  times plane index, and its square) gives per-pixel depth and spread for free. It is the
  enabling piece for U35, O2 to O6, Q14, Q17, Q18 and the Stack station's unbuilt
  Depth lens.
- **O2 Calibrated depth.** Focus units to micrometres from the Setup page's Scale and
  Return sittings, so the map is metric: relief export (GLB/OBJ with texture and a
  confidence mask), and 3-D distances in the Measure tool. A published study found 2-D
  scans of dragonfly forewings read 1.6 % short because a flat image cannot compensate for
  curvature; today's staging is a wing tilted through several millimetres.
- **O3 Stereo, anaglyph and rocking views with shifts in degrees.** Zerene's synthetic
  stereo shifts each frame "in proportion to its position in the stack" by a percentage
  found by trial; with depth and scale the shift is a real angle, capped near the
  aperture's half-angle (about ±5.7° at NA 0.1), and written as side-by-side, anaglyph,
  animated AVIF or MP4.
- **O4 Focus-through and stack-build clips** from the aligned planes (flicker removed by
  the per-plane flux gain).
- **O5 Two-layer output for membranes.** Where the focus profile is bimodal (one wing over
  another; a membrane over its ground), emit front and back layers instead of one fused
  surface, and let Develop choose or blend. The 2026-11-26 render has the case (one wing
  lying over the other, the lower one's veins blurred through the upper). The classical
  method (Schechner, Kiryati, Basri 2000) removes each layer's
  blurred contribution from the other; it is ill-conditioned below about one depth of
  field of separation (about 55 µm here).
- **O6 Deep-zoom publishing:** IIIF tiles with the physical-dimensions service so a viewer
  draws a ruler; optionally a focus slider from slabs.
- **O7 HDR stills that travel:** an ISO 21496-1 gain-map JPEG beside the HDR AVIF; fused
  highlight groups hold real specular headroom, which is the content HDR displays show
  best.
- **O8 A plate:** several views of one subject on a sheet with scale bars, labels and a
  caption from the specimen metadata.
- **O9 The capture recipe as provenance:** every output carries what made it (planes,
  step, exposure tiers, switches, demotions, build), as Zerene now writes source and
  registration values into its outputs; C2PA when it matters.
- **O10 Print sizing from measured sharpness.** The restoration already fits the system's
  cutoff per stack; state the largest print at which the finest real detail still resolves
  at a chosen viewing distance.

## 11. Engine performance and memory

Where the time is today (scarab, 196 four-shot planes, 9950X3D + RTX 5090; MEASURED
earlier): later render 17.6 to 18.0 s, first render 41 to 45 s, CPU route about 180 s,
peak private memory 30 GB, 14 GB on the device. Today's 216-plane stack rendered in 13.5 s
+ 43.8 s after being followed during capture (section 3.6).

- **P1 The quality switches have no fast route, so none can ship.** Self-flat, colour by
  component, defect correction and any non-default resampler push frame preparation back
  to the CPU; calibrated fusion needs the CPU fold and two folds; the only timings on
  record predate the GPU default (341 s default, 495 s with four switches, 847 s with
  fusion). Under rule 51 each needs a device kernel before default-on. The cheapest three:
  a stored per-body flat as one multiply in the device `assemble` kernel; the component
  split in the device gather; guide weights as a per-level depth lookup folding into the
  second accumulator arena that half-stacks already use. M, M, L.
- **P2 Group checks on the device (known Q13).** About 16 s of a first render (members 2
  to 4 cost 1,555 ms a plane against 375 ms with a journal). Matters for every imported or
  unfollowed stack. Pair with **P3: have the receiver run `follow` for runs nobody
  watches**, which turns most first renders into later renders. M each.
- **P3b Highlight fusion is the largest stage of a fused render.** On the 151-plane
  dragonfly the engine's own timer gives 39.7 s of a 49.3 s main pass to highlight fusion
  (first render, below-normal priority, a capture running: indicative only), against 24.8 s
  for the whole pass of the same stack before fusion worked; on today's 216-plane stack
  the timer reads 67.2 s beside a 43.8 s main pass, so it may be summed over threads:
  establish what it measures first. The cost is decoding the 151
  companion groups. Decode only the tiles of a companion that lie near pinned sites of its
  base plane (the archive is chunked and indexed), or have the receiver store a "highlight
  patch" beside each short group at capture time. M. Rule 51 asks for exactly this
  measurement, on GPU and CPU fold, before fusion's cost is accepted.
- **P4 Cache the lateral-colour residual.** The preview pass runs on every render (4.3 s
  of 20.5 s); key the measured residual by stack digest, warp map, profile and code
  version. S. Also fixes Adjust: today every control restacks both passes.
- **P5 A second full fold when restoration finds no depth; three passes on `--limit 8`.**
  Decide feasibility from the preview's depth tap before the main fold. S to M.
- **P6 A draft tier.** A half-resolution proxy fold (members binned, no carry, no
  restoration) for previews during capture, Quick look (U26) and the Adjust loop; a stored
  quarter-size plane is about 23 MB. M.
- **P7 Region re-render as a general tool.** It exists for depth repair only and refuses
  colour carry, restoration and fusion, so every A7CR repair is a full restack. "Re-render
  this rectangle with other settings" is also the natural A/B instrument. M.
- **P8 Memory.** Half-stacks double the accumulators and force one chunk (about 3.8 GB per
  12-plane accumulator, 1.4 GB of it the hull): share one hull across the halves, store
  bounds as rounded u16. Decode-ahead is bounded by a count (16 decoders x four 122 MB
  members x 12 planes), not bytes: attribute the 21 to 30 GB peak, then bound by bytes. A
  12 GB card needs single accumulators; the product refuses non-discrete devices. M.
- **P9 Device robustness.** Map and poll results are `.expect(...)` (twelve sites in
  `crates/strehl-gpu/src/lib.rs`), there is no device-lost handler, and one buffer already
  hit the 2 GiB binding limit on a backlit slide. Return errors and redo the chunk on the
  CPU: chunks are canonical, so the bytes match. M.
- **P10 The fold is memory-bandwidth bound and SIMD is patchy** (0.26 / 0.22 / 0.23 s a
  frame at 8 / 16 / 32 threads; AVX-512 only in alignment). The CPU fold is what any
  machine without an eligible GPU runs: 0.83 s a plane. M to L.
- **P11 Confidence-map and focus-evidence passes** cost a second decode and warp of every
  frame (50 s; 24 to 35 times the render). Accumulate what they need inside the fold, as
  the depth tap already does (that move saved 128 s of 346 s), or keep them as offline
  tools. O1 proposes the in-fold depth and spread sums that replace both.
- **P12 Unmeasured host options** (large pages, power plan, clang-cl for Zstd's assembly
  decoder, PGO; known). Measured nulls not to repeat: WSL2, a faster drive, deeper
  read-ahead, the integrated GPU, more decoders, `target-cpu=native`, memory-mapped reads.
- **P13 Storage.** Thinning is numbers-only by the owner's decision (every second scarab
  plane saves 25.6 GB at detail 0.998 to 1.000); superseded groups stay on disk (250 MB a
  retake); calibrated compact is qualified on one stack at ISO 100; the cache root and the
  receiver's partial files are never pruned; a 6,000-plane stack with five renders adds
  6.5 MB to a catalog capped at 32 MiB. Each is known; together they are the Storage sheet
  of U52.

## 12. Other cameras, lenses and rigs

The Setup page is specified (about 23,000 words, eleven mockups) and nothing of it is
built; seven owner decisions wait. This review adds only what bears on it.

- **S1 Profiles as files, then Dark and Bright in the engine** (spec E1, E3): a new body
  costs "an agent's evening" today and unknown bodies silently get unity gain and 4 e-.
  The four-shot witness already fits a photon-transfer line per group and throws it away
  ("for reports only"): aggregate it per render as a free runtime check of the profile and
  as the model for an unprofiled body. S to M.
- **S2 White level from the measured clip** (decision 3). The sensor is linear to 16,383;
  the engine normalises by 15,360 and treats 6.9 % of the range as clipped, and four
  thresholds disagree (witness 0.95 of range, restoration 0.80, highlight ramp 0.75 to
  0.90 of the pin, the 14-bit pin hard-coded in about ten places). One measured definition
  per body gains about 0.1 stop and removes the census's wrong pin prediction (1,488
  predicted, 1,018 observed). S to M; moves the byte-freeze.
- **S3 Optics identity everywhere.** Lens memory, `lens-travel.json` and the cutoff store
  carry no lens, converter, aperture or body key. The camera reports the lens string
  (H29). Needed before a second lens or any aperture work.
- **S4 Scale as a measured property** (spec P4), consumed by Capture (U15), Develop (U40)
  and Export; and because a lens-focused stack is a perspective projection about the
  entrance pupil, record magnification against focus position (the alignment solve
  already measures it: about -13 ppm a unit) so a scale bar can state the depth it is
  right at.
- **S5 Other makers' RAW** (spec E2): only `.arw` and RGGB are accepted; 22 of 24 public
  files decode. Needs one real stack from another maker.
- **S6 A second base ISO.** The profile holds read noise 1.39 e- at ISO 400 against 3.30 e-
  at ISO 100; sources put the A7R IV/V family's gain step at ISO 320. Nothing in Capture
  uses it. Probably small here: every level measured today is photon-limited (N18). One
  A/B at equal shutter closes it. S.
- **S7 GPU and platform portability:** Vulkan + discrete + shader f64 only; only Windows
  has rendered real photographs. A tolerance-tested f32 tier for other devices. L.

## 13. Tests, tooling and process

- **T1 CI does not test the engine.** It runs the desktop and edit crates plus two
  filters; core, CLI, GPU and raw suites and all examples are outside it. The CLI examples
  that textually include `align_cmd.rs` no longer compile (since c1ddc101d); 8 to 13 CLI
  tests fail without private data; clippy `-D warnings` and `cargo fmt --check` fail in
  several files. Add the engine suites that need no private data, and a job that builds
  the examples. S to M.
- **T2 A second-subject harness.** Roughly eight defaults wait on "a second subject" and
  every bar was run by hand on the scarab. A weevil four-shot stack, a close tile, two
  slide stacks and now two dragonfly stagings are on disk. One command that runs the
  half-stack instruments (flat-ROI control first) on a named stack, for a named switch,
  against the default, GPU and CPU fold, with timings: that is what turns default-off work
  into default-on decisions. M. Highest leverage item in this section.
- **T3 The leaking test.** `independent-reader-controls.rs` creates
  `experiments/m194f-production-bridge/independent-input-*` in the tree on every CLI test
  run and never cleans up (165 directories today). S.
- **T4 The switch ratchet is failing unrecorded** (`scripts/check-defaults.py` exits 1:
  129 of 218 switches undeclared), lenient parsing lets a typo silently do nothing in five
  switches, and research knobs panic where the desktop expects an error. S.
- **T5 Stale documents.** README and ARCHITECTURE describe the pre-A7CR product ("GPU is
  entirely unused"); STATUS (9,229 lines) and OWNER-ACTIONS stop in September; the
  milestone ledger has about twenty rows reading "live" and no close-out; no current
  captures-needed list exists after the pivot. One page, "where the product stands on the
  A7CR", would replace reading 2 MB. S to M.
- **T6 Evidence outside the repository.** Timings and patches cited by committed documents
  live in `outputs/` and `C:/strehl-scratch/` (13 GB). Keep the small files with their
  experiment. S.
- **T7 Independent review backlog.** Every A7CR quality, capture and setup measurement is
  author-run, including this document's. The research workflow asks for a reviewer who
  re-chooses estimator, reference and null.
- **T8 Process-global render state** (53 statics across the merge modules), a 15,582-line
  `merge_cmd.rs` with three functions over 700 lines, and a bit-identical WGSL twin for
  every merge change. A tolerance-tested experimental device tier, with bit-identity kept
  for what ships, would let quality work move at the engine's speed. L.
- **T9 Unreachable code to decide about:** `strehl-inference` is referenced by no crate;
  `strehl-plugin` cannot reach the default backend; `robust.rs`, `outlier.rs`,
  `softgate.rs`, `edgeaware.rs` are estimator-only. Wire, park in a feature, or delete.
- **T10 Release:** no code signing, no vendored dependencies in the package script, no
  update path in the app (U58), a Windows install script without in-flight checks.

## 14. What is already decided, waiting, or ruled out

So that nothing above is mistaken for new when it is known, or proposed again when it was
measured and rejected. The full inventory with sources (about 230 items) is
[reviews/docs-inventory.md](../../experiments/improvement-opportunities-2026-11-28/reviews/docs-inventory.md).

### 14.1 Waiting on the owner

| Decision or action | Blocks |
| --- | --- |
| Default-on, per item, for self-flat, colour by component, measured chroma filter, calibrated fusion "after the second subject" | Q22, Q30, Q31 (and see T2: the second subject exists on disk; the harness does not) |
| Engine white from the measured clip (Setup decision 3) | S2, the census's pin prediction, the plane checker's pinned cue, the highlight guard |
| The other six Setup decisions (names; files first or tethering now; lens colour per stack; dust and pattern drawn or applied; own measurement or shipped profile; three further readings) | Section 12 |
| Thin stacks on disk; trim sources; compact beyond one stack | P13, U52 |
| Sharp depth at the median or the narrowest tenth; step at width/7 or width/5 (today: 212 planes against about 150) | W4, capture time |
| 2000 ms settle on every plane; delete test-shot runs; auto re-stack after late retakes | Capture |
| A look at native crops: base, fused, Tame glints; Detail strengths; the tone shoulder and target | Q37, Q47 |
| Output sharpening in a preset; version in the stamp; typeface or egui upgrade | Export, shell |
| Ethernet to the Pi; more light or a strobe; the rigid frame (v3 not yet confirmed) | H7, section 6 |
| Converter off for one sixteen-shot stack; neutral slide under the stack lights; shadow reference; magenta gel pair | N10, Q38, Q22 |
| Whether to resume multi-stack sessions, tiled capture, the September scorecard | Section 6.4; paused work |

### 14.2 Built and waiting behind a switch

Reachable only from the command line (the desktop strips every `STREHL_*` variable):
`STREHL_SELF_FLAT`, `STREHL_CA_COMPONENTS`, `STREHL_CHROMA_FILTER=measured`,
`STREHL_FUSION=calibrated|depth`, `STREHL_OPTICAL_RESTORE_GATHER`, `STREHL_AXIAL_CA`
(refused with assembly), `STREHL_DEFECT` (refused with assembly; no A7CR map),
`STREHL_DETAIL=crisp`, `--resampler lanczos3`, `--focus-evidence`, `--confidence-map`,
`strehl compact`, output sharpening. Each is described with its measurements in the
engine review's table. Section 4 says which are worth finishing.

### 14.3 Measured and rejected: do not propose again without new evidence

- **Merge and restoration:** frame refinement v1 (fine detail 0.814 to 0.783); fusion gated
  on agreement with the election; locally adaptive restoration (1 to 2 %); wider or signed
  weights across focus (ceiling 7.6 best frames); a sharper resampler alone (detail and
  noise both 1.11); member-residual compensation as a gain in itself (neutral; the 1.43x
  came from rescued groups); a clip mask in the election (M54); an outlier mask (fires on
  29.55 % of a stationary subject); a soft gate; a fitted shrinkage carried across scenes;
  deconvolution on the A7C II (M115); chroma smoothing at 2 px; a finer focus step for
  detail or noise; temporal-energy guidance (the placebo reproduces the gain); occlusion
  rules without an opacity estimate; per-channel focus offset by borrowing frames; a
  defect map for four-shot stacks (no photosite more than 5 % off); breathing
  super-resolution from one-dimensional diversity.
- **Performance:** WSL2; a faster drive; the upload stager; deeper read-ahead; the
  integrated GPU; more decoders; `target-cpu=native`; memory-mapped reads; cross-frame
  lossless coding; JPEG-LS or JPEG XL for sensor data; a depth-sparse fold; a fold
  checkpoint; higher AVIF effort (172.5 s against 39.0 s for 2.6 %).
- **Capture:** settle time from 100 ms to 2 s (no effect); ISO in place of exposure; every
  fourth plane; a 1 s exposure at closest focus on the tripod; highlight groups only where
  the glints are; Sony's AF metadata as a focus prior; live view for settle timing; a
  proof from camera previews; raw per-pixel sharpest-frame depth (34 % speckle).
- **Changed premises worth a second look** (the rejection depended on something that is
  no longer true): super-resolution was rejected for one-dimensional diversity, and pixel
  shift plus measured sway is two-dimensional (N11); occlusion handling failed for want of
  an opacity estimate, and a guide frame supplies one (N5); deconvolution and
  per-channel focus were A7C II verdicts the owner asked to treat as hypotheses on the
  A7CR; "pixel shift is indistinguishable from four averaged exposures" was one still
  group at this aperture and says nothing about the bare lens (N10).
