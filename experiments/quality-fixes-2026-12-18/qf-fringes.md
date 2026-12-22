# qf-fringes: the orange and blue rims of the close-ups

> **Status, 2026-12-22: closed, nothing built.** Not independently reviewed. The rims are left as they
> are until a close-up is to be printed large or shown at full size.

Lane `qf-fringes`, 2026-12-21. Ledger row `quality-fixes-qf-fringes-2026-12-21`. Base f39f06b7c. No engine
code was changed. Evidence: `qf-fringes/` (scripts, tables, crops; captions in `crops/captions.txt`).

## Answer

The rims are the lens's sideways colour error. They are in the raw frames, and in the two close-ups. The
three published pictures (green scarab, dragonfly, glitter weevil) do not have them.

The engine takes most of the error out with one shift and one scale for each colour. On the four-shot
close-up that is not enough for red. Part of the light a red photosite records is green light, which the lens
puts where green is. The rest is true red, which it moves. How much of each a patch holds depends on the
patch's colour, so one scale cannot fit all patches.

The engine already has a two-part red for this (`STREHL_CA_COMPONENTS`, default off). On this close-up it is
the right model and its fit lands beside the target. The proposal at the end is to repair that fit and let
each picture say whether it needs the second part. It is not urgent: nobody sees the rims at Web size.

## What a person sees (my eye, native crops, one display transform)

- Close-ups, full size, enlarged 3 or 4 times: thin red or orange rims on one side of hairs and pale scales,
  blue on the other. Worst on the knee and the brown margin at the left. `crops/c-where.png`.
- Close-ups at Web size: no rims seen. `crops/c-web2.png`.
- Published pictures, Web size and full size, their worst patches included: no displaced rims.
  `crops/c-worst.png`, `crops/c-web2.png`, map `crops/map-published.jpg`.
- Not looked at: every corner of every picture. The places are the ones named on the sheets.

## Inputs

| Name | What | Identity |
| --- | --- | --- |
| night 11 | four-shot close-up, 64 planes, focus 60,000 to 61,071 | master 80ffc13ca3668992 |
| single | single-shot close-up from the survey, 141 planes | master 8bfc410b934c3deb |
| scarab, dragonfly, weevil | the published pictures | masters af2f8af5, 75458842, 20206763 |

New renders: candidate 23's `strehl-cli.exe`, GPU fold, flags in `scripts/run.py` (`BASE`) and
`tables/b1.txt`, `tables/b3.txt`, `tables/b4.txt`; hashes in `tables/renders.txt`. The render times there
are not timings: other lanes were working.

## The measure and what makes it fail (MEASURED)

`scripts/fr.py`: in 256 px patches, red and blue against green in **camera colour**, band 1 to 8 px. A patch
counts only if the colour looks like green there (correlation at least 0.8) and its halves agree. Tables give
the sharper half of the lit patches. `scripts/controls.py`, 120 patches of the scarab:

| Planted | Read |
| --- | --- |
| nothing | 0.000 px, 0.004 at 90 % |
| 0.3 px | 0.299 px |
| red 2.5 px softer, no shift | error 0.04 px median, 0.08 at 90 % |
| red from another place | 0 of 120 count |
| red hairs on a green scale | 29 of 120 count, error 0.02 px median, 0.08 at 90 % |

Repeats of one plane, eight times (`scripts/noise.py`): red scatters 0.014 px, but only 3 to 5 patches
count, so red's floor is thin evidence. Blue scatters 0.02 to 0.03 px on 9 and 19 patches.

The earlier review read the offsets in BT.709, after the camera matrix, which mixes the colours. Read that way
night 11's red gives 1.93 px on only 8 patches (`tables/masters.txt`). Those figures should not be used.

## Where it enters (MEASURED)

Offset against green, px, median / 90 %. Shift, scale and counts are in `tables/masters.txt` and
`tables/arms.txt`.

| Stage | Red | Blue |
| --- | --- | --- |
| night 11, raw frames, four shots at whole photosites, 10 planes pooled | 2.08 / 2.74 (23 patches) | 0.73 / 1.10 (73) |
| night 11 stack, restoration off | 0.37 / 0.93 (88) | 0.26 / 0.49 (134) |
| the same, colour refinement off | 0.34 / 0.85 (83) | 0.27 / 0.51 (132) |
| the same, two-part colours on | 0.49 / 0.78 (95) | 0.32 / 0.56 (126) |
| night 11, finished master | 0.43 / 0.97 (85) | 0.27 / 0.46 (134) |
| single-shot close-up, finished master | 0.20 / 0.48 (191) | 0.15 / 0.35 (207) |
| scarab | 0.08 / 0.19 (218) | 0.11 / 0.24 (210) |
| dragonfly | 0.08 / 0.22 (248) | 0.08 / 0.22 (254) |
| weevil | 0.08 / 0.18 (201) | 0.08 / 0.18 (220) |

- **It is in the raw frames.** With one shift and scale taken out of both, a patch's leftover in the
  unrestored stack goes with its leftover in the raw frames: correlation +0.94 for red (17 patches, placebo
  at most +0.55), +0.73 for blue (67, at most +0.25). `scripts/same.py`.
- **Not the four-shot assembly.** On planes 9, 21, 33 and 45 shot 1 alone gives the same offsets as the four
  together (`tables/raws1.txt`). In two groups, one of night 11 and one of the weevil, the shots' positions
  agree between colours and with the engine's within 0.05 px (`tables/members.txt`).
- **Not the restoration, not the refinement.** See the table. The refinement's preview folds only 8 of night
  11's 64 planes, because its stride counts RAW files; its result still lies within 14 ppm and 0.03 px of
  what the same kind of measure reads on all 64 (`scripts/engine.py`).
- **The single-shot figure flatters.** Its demosaic borrows green's detail. On two raw planes red's scale
  reads -145 to -242 ppm through that demosaic, against -494 to -720 ppm from red's own sites.

The raw frames were decoded without the engine. On one frame of night 11 the two decodes agree on all 60
million samples, once values under black are put at 0 as the engine does (`scripts/decode.py`,
`tables/decode.txt`; one photosite out, they differ by 1,471 DN). The engine's side is a stack of that one
frame with alignment off. With the product's in-focus alignment on, a lone frame is resampled by about 0.15
% from the scale prior. Seen in passing, not followed.

## The shape of the leftover (MEASURED, night 11, restoration off)

| Question | Answer |
| --- | --- |
| Radial or not? | Radial. Red: 0.48 px rms along the radius, 0.25 across it. Blue: 0.28 and 0.17 |
| A smooth curve in radius? | No. At 3,200 to 4,000 px the middle half of red runs from -0.68 to -0.10 px. A cubed term scored on patches left out: 0.38 / 0.91 px, one scale 0.36 / 0.94 |
| Does it go with the plane in focus? | No. A scale that moves with the plane: 0.35 / 0.83, one scale 0.34 / 0.82 |
| Does the raw scale move through the stack? | Not seen. Red +24 ppm from plane 4 to 60, 95 % range -326 to +322, too wide to rule out a change. Blue +48 (-24 to +120) |
| Does it go with the patch's colour? | Yes. Red moves -617 ppm where red is mostly true red, and -410 and -400 ppm where more of it is green light; as large in 0 of 2,000 deals |
| Does a glossy patch sliding through focus explain it? | Not supported: worse than one scale on patches left out |

Scripts `shape.py`, `take.py`, `drift.py`, `drift-master.py`.

Across captures red's whole correction grows with the lens's focus position: -109 ppm (scarab, about 20,000),
-159 (weevil, 25,000), -318 (dragonfly, 33,000), about -455 (night 11, 60,500). ARGUED: this is why the
published pictures are clean. A smaller error leaves a smaller remainder. Subject and focus position change
together here, so the two are not separated.

## Mechanism, in the code

- One scale and one shift for each colour: `crates/strehl-core/src/ca-refine.rs` 746 (`trimmed_fit`), applied
  through `OpticalProfile::compose` in the gather, `crates/strehl-cli/src/align_cmd.rs` from line 4480.
- The fit is applied if it is under 1,000 ppm and 1.5 px (`merge_cmd.rs` 10297 and 10738). Its own scatter is
  not looked at. Night 11's red said 0.956 px rms; the published pictures say 0.15 to 0.18.
- The two-part model: `merge_cmd/colour-components.rs`, shares 0.18 / 0.17 and own scales -865 / +285 ppm in
  `optics.rs` (`A7CR_FE100GM_2XTC_COMPONENTS`), measured on another subject.

## The two-part red on this close-up

MEASURED, engine, restoration off, master c0fb07225019f2ce:

- What one shift and scale cannot remove falls from 0.36 / 0.90 to **0.22 / 0.50 px**. The radial excess goes:
  0.27 px along the radius, 0.23 across. So the model is the right one for red here. Blue: 0.24 / 0.45 to
  0.22 / 0.42, too little to claim.
- As rendered the median is **worse**, 0.49 against 0.37, because the refinement's fit of the true-red part is
  off by -86 ppm and 0.22 px. It is measured on the true-red part alone (`set_own_only`), a faint difference
  picture, and said 1.678 px rms.
- Fitted on half of the picture from the finished colours (`scripts/twofit.py`), night 11 asks for a share of
  0.16, near the 0.18 recorded on another subject; the single-shot close-up asks for 0.18.
- The published pictures ask for little: scarab 0.00, dragonfly 0.04, weevil 0.08, and gain 0.01 px or
  nothing.

Prototype outside the engine (`scripts/proto.py`, one more resampling, red only): night 11 goes from
0.37 / 0.93 to **0.30 / 0.62 px**, the weevil stays at 0.08 / 0.18, and the placebo makes both worse. Its
numbers were chosen on the pictures it is scored on, so read it as an upper guide. On halves not used for the
fit the gain is small, 0.38 / 0.91 to 0.35 / 0.86 px, and it wins in 74 % of the deals. By eye
(`crops/c-proto.png`, `crops/c-parts.png`) the red rims get thinner and a faint teal edge appears on the other
side of some hairs. It is an improvement a person has to look for.

**Weevil control** (MEASURED, engine, the published render's settings on candidate 23 with the switch on,
master e835d1dbdd498c57): red gets slightly worse, 0.08 / 0.18 to 0.12 / 0.24 px; blue stays. I see no
difference in `crops/c-weevil.png`. So the switch must not go on for every picture.

## What the decision record says

- Facts 1989 and 1990: constants for the lens are wrong for each capture; fit at run time. The proposal keeps
  to that.
- Fact 1992: red and blue taken from their own focus is real and rejected. Not proposed again.
- `experiments/a7cr-fourshot-impl-2026-11-17/results.md` item 8: the two-part model took the scarab of that
  day from 1.026 to 0.077 px in fine red, for 3 % more red noise, and was slightly worse on the dragonfly's
  corners. It waited for a stack where the default misses. Night 11 is one.

## Proposal (nothing built)

This is a modelling question, not a small fault, so it stops here.

1. **Fit.** Measure on the composed preview, not on the true-red part alone. Fit shift and scale for the
   true-red part with each patch weighted by one less its green share (`twofit.py`). Keep the recorded share;
   a fitted one is loose (0.02 to 0.20 on night 11).
2. **Gate.** Use the second part only if it beats one scale on patches the fit has not seen, by a margin that
   leaves the scarab, dragonfly and weevil on today's bytes. The margin has to be set on more than these five
   pictures. "Wins more often" is not enough: the dragonfly wins 93 % of the deals for 0.01 px.
3. **Reach.** Four-shot groups assembled from measured channels only. On night 11 that is 53 of 64 groups; the
   11 rebuilt ones keep one scale. Single shots are not helped.

4. **Speed.** With the switch on, the GPU still folds but every frame is prepared on the CPU (`merge_cmd.rs`
   5790: "lateral colour by component is gathered on the CPU"). The weevil took 967 s that way, start to
   end; its published render's log says 11 s and 52 s for its two passes. Those are not timings (other lanes
   were working, other builds, other parts counted), but the size of the gap is plain. The two-part gather
   has to be written for the device before it can ship.

**Price** (ARGUED): the fit and the gate are small, in `ca-refine.rs` and `merge_cmd.rs`. The device gather
is the larger half. Red noise about 3 % up where it is on. Rule 51 is owed in full.

**What it would bring:** on night 11 about a third off the 90 % figure at best, red only, seen only enlarged.

**Recommendation:** leave it until a close-up is to be printed large or shown at full size. Before building,
show the finished before and after at the owner's settings (rule 57); this lane has it on the linear master
only.

## Not verified

- The two-part model on night 11 with restoration and the owner's export: the arm was dropped to spare the
  queue. So was `STREHL_PIXEL_SHIFT=member1`; the raw frames answer its question.
- Why about 0.2 to 0.3 px stays after the two-part model.
- One close-up subject, one lens, one light.

## Kept on disk

`C:\strehl-scratch\impl\qf-fringes`: masters of `n11-off`, `n11-parts`, `gw-parts` (2.1 GB), the offset tables
and crop sheets in `out`. Deleted: the other arms, caches, the copied single-shot arm, the restored RAW.
