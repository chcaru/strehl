# Root's synthesis notes for the plan (written during the night, 2026-12-10)

> **Superseded.** This is the mid-round brief the drafting agents worked from. The plan is
> `docs/proposals/2026-12-image-quality-frontier.md`. Numbers here that were corrected later, and must
> not be quoted from this file: read noise (3.3 e- rms at ISO 100, 1.4 e- from ISO 400, not "2.6 e-" and
> "0.96 e- from ISO 800"); the group overhead (3.1 s, not "4.0 to 4.7 s"); the fold's share of the planes
> ("1.7 to 2.8 of 5.7 planes' worth" did not survive the review: only about a factor of two in the
> finest band stands); the furnace (not people) as the disturbance; the lamp. See `review.md`.

Working notes: how the lanes' findings fit together and how the deliverable
(`docs/proposals/2026-12-image-quality-frontier.md`) is to be organised. Updated as lanes report.

## What the owner asked for

A detailed plan and specification of a comprehensive set of substantial improvements to image quality
(and speed), from theory, the captures and live experiments. Nothing is implemented in this round. The
document must let a later agent build each item: mechanism, evidence with labels, data flow, where in
the engine, switches and arms, controls and acceptance thresholds, cost, risks, what would falsify it.

## The picture of the chain after tonight (one paragraph each, to be filled from the records)

1. **Capture is photon-limited and the plan wastes capture time.** A four-shot group costs 4T + 4.0-4.7 s:
   at 1/4 s the shutter is open 16 % of the time, at 1 s 43 %, at 3.2 s 70 %. The step cancels out of detail
   per minute; the shutter time does not. In a quiet house (heater off) a single exposure of up to 4 s loses
   2-2.5 % of mid-band power; with the house awake 3.2 s loses 9 %. ISO 125-320 are never right on this body
   (read noise 2.6 e- as at ISO 100; 0.96 e- from ISO 800). (exposure.md)
2. **The fold uses a third to a half of the planes that hold each fine detail.** The matched filter over
   the through-focus curve is the bound; the election reaches 1.7-2.8 of 5.7 planes' worth in the finest
   band. Planes are photons: halving the step is worth doubling the shutter time, if the fold uses them.
   (fusion.md)
3. **Red and blue are taken where green is sharp.** Axial colour puts red about 50 focus units (6 planes at
   step 8) from green at f/8 closest focus. (colour-focus.md; size of the loss and of the gain to come)
4. **The gather prints a sharpness pattern** (period about 150 px) and costs fine-band signal-to-noise when
   planes at unrelated phases are blended; cubic O-MOMS on prefiltered planes removes most of it at the same
   tap count. (resample.md)
5. **Restoration assumes a diffraction cutoff the lens does not have** and, at closest focus, spends its
   gain where there is no signal; the Detail control does nothing there. Physical cutoff from the lens
   state + the lens's measured transfer + a target tied to the aperture: the same sharpness at a third of
   the added fine-band noise. f/7.1 looks like the aperture to use (pending tonight's dense stacks).
   (optics.md)
6. **The lamp's output wanders** 2 % rms frame to frame and up to 6 % between groups; the default merge
   applies no per-plane gain. (photometric.md: footprint in masters to come)
7. **Depth edges**: the fold shows the layer with more contrast, not the layer in front; hairs are drawn in
   pieces. The layered model inverts with a blur law calibrated from the stack. (census.md D1, D2)
8. **Finish**: a bug punches black holes into saturated blue and violet lights in every insect picture
   (one line); the default develop is dark and folds 2-5 stops of glint into 1.5 codes; single-frame
   photosite hits survive the fold. (census.md R1-R4; rendering.md to come)
9. **Not losses (measured tonight)**: veiling glare (4-6 % over the darkest body, mostly the velvet's own
   light; the lens tail is at diffraction), a sensor-halves step (none), row noise (9-12 % of pixel noise,
   none survives the master), hot sites, placement (closed by the fix round at under 0.5 % of B2).

## How the items interact (decides the build order)

- **Photometric equalisation comes first.** Every estimator that blends planes (the present fold, the
  matched filter, per-channel election, depth-edge layering, half-stack restoration measurements) assumes
  planes agree in level; they differ by percent.
- **Gather before fusion.** The matched filter blends more planes at unrelated sub-pixel phases than the
  election does, so it pays the gather's coherence loss in full; O-MOMS first, or the two are measured
  together.
- **Matched filter, per-channel focus and depth-edge layering all need one thing: a trustworthy depth per
  pixel with its uncertainty, and a second depth where two layers overlap** (glints focused off the
  surface are the same problem as a hair over a wing). One depth product should serve all three; the
  earlier depth-held fusion failed exactly where one depth per pixel was false.
- **Restoration must be re-derived after the fusion changes**: a matched filter changes the transfer the
  fold delivers (no blend shrink to undo, less noise to gate), and the restoration's half-stack
  measurement must follow the new fold. The optics lane's target and budget are specified against the
  present fold and need the same acceptance run again after.
- **The capture plan and the fold are one decision.** Longer shutter + coarser step is right for the
  present fold too (it is photons per minute), but the matched filter is what makes a denser step worth
  capturing at all.
- **Per-channel election interacts with restoration's per-channel cutoffs** (red's low fitted cutoff may be
  its defocus) and with lateral colour through focus.
- **The learned restoration**, if it survives its hallucination controls, sits after everything and must
  be re-trained on the new fold's half-stacks; it is the only item that is not physics, so it stays
  optional and off.

## Ranking principles

1. Requirement failures and bugs first, whatever their size (black holes; the ground stays black).
2. Then by measured size of the loss removed in the finished picture at 100 % and at print size, in the
   audit's units where they apply, discounted by evidence quality (MEASURED on two subjects > one subject
   > plant only > DERIVED > ARGUED).
3. Then by what it unlocks for others (the depth product; photometric equalisation).
4. Cost: rule 51 applies to everything that would ship; an item that cannot run on the device fold within
   a stated budget is an option, not a default.

## The document's outline

0. Summary: the ranked programme in one table (item, what the owner will see, size, evidence, cost, order).
1. Where the picture stands: the chain and the measured budget after tonight (and what was refuted).
2. Capture (C1...): the plan as an optimisation; shutter by stillness; ISO; aperture; the lamp (wander,
   supply, flash); storage admission; what the calibration step must measure and decide.
3. Before the fold (P1...): per-plane photometric equalisation; photosite hit rejection; the gather.
4. The fold (F1...): the depth product; matched-filter fusion; per-channel focus; depth edges (front layer
   first, de-veil).
5. After the fold (R1...): restoration model, target and budget; field map; aberration gauge.
6. Finish (D1...): the black-hole bug; tone that keeps detail; colour through the curve; glints; output
   sharpening by size; HDR; dither; dark-tone noise; the learned stage (optional).
7. Build order, dependencies, acceptance protocol (subjects, arms, controls, rule 51), and speed budget.
8. Rig and hardware: what tonight's measurements say about the lamp, the heater, the flash, disk.
9. Refuted or not worth building, with the number.
10. Open questions and rig requests.

Each item: Mechanism / Evidence (labelled, with the record's section) / Specification (data flow, where in
the engine by file, switches and arms) / Acceptance (controls first, thresholds) / Cost / Risks / Falsified by.

## Drafting rules for the deliverable (parts are drafted in `C:\strehl-scratch\frontier\plan\`, assembled by the root)

**Numbering.** The lanes' own labels collide (census R1-R4, rendering R1-R8, optics O1-O7, resample S1-S9,
colour-focus CF1-CF5, veil V-1/V-2). The deliverable renumbers by stage and names the lane's label once:

| Stage | Items | From |
| --- | --- | --- |
| 2 Capture | C1 exposure by capture time, C2 step, C3 stillness probe, C4 aperture, C5 lamp, C6 storage admission, C7 cadence, C8 light | exposure.md, rig.md, optics O4, fusion |
| 3 Before the fold | P1 per-plane level, P2 photosite hits and noisy sites, P3 the gather | photometric.md, census R2, veil V-2, resample S1-S9 |
| 4 The fold | F1 the depth product, F2 matched-filter fusion, F3 red and blue at their own focus, F4 the front layer at depth edges, F5 the veil behind a defocused foreground | fusion.md, colour-focus CF1-CF4, census D1-D2 |
| 5 Restoration | R1 cutoff from the lens state, R2 the lens's measured transfer, R3 target and budget, R4 field map, R5 gauges | optics O1-O3, O5-O7 |
| 6 Finish | D1 black holes (bug), D2 body placement and the roll-off, D3 colour at constant hue, D4 relief, D5 reduced exports, D6 gain-map export, D7 noise map, D8 camera colour, D9 learned restoration (optional) | census R1, R3, R4; rendering R1-R8; learned.md |

**Item template** (every item, in this order, bold run-in heads):

    ### <ID>. <Title in plain words>
    **What the owner will see.** One or two sentences, no jargon.
    **Mechanism.** Why the loss exists, with the formula if there is one.
    **Evidence.** The numbers, each labelled MEASURED / VERIFIED / DERIVED / ARGUED / UNVERIFIED, with the
    record and section, the subject(s), and the control that was run. What was NOT measured.
    **Specification.** Numbered steps a later agent can build from: data flow, where in the engine (crate,
    file, function as the lane found them), constants and formulae in full, device fold and CPU fold,
    switches with their values and defaults, the arms to run.
    **Acceptance.** Controls first (the input that makes the measure fail), then thresholds, subjects,
    GPU and CPU fold, rule 51 timings where it would ship.
    **Cost.** Passes, memory, time, as measured or as estimated (say which).
    **Risks.** What can go wrong in the picture, and the guard.
    **Falsified by.** The result that stops the item.
    **Depends on / interacts with.** Other items by ID.

**Rules.** Carry a lane's specification over in full (constants, tap values, thresholds); do not compress
it to a summary. Do not upgrade a label: a prototype on crops is not an engine result. Where two lanes
disagree, or a lane's premise was refuted by another (the veil; the halves step; the 4.0-4.7 s overhead,
now 3.1 s a group), say so in the item and follow the refutation. Nothing in the document is implemented;
every new behaviour is specified behind a default-off switch with off byte-identical to today. Plain
words, short sentences, no em dashes, no "we". Links are relative to `docs/proposals/`
(`../../experiments/frontier-2026-12-10/<lane>.md`). One final newline.
