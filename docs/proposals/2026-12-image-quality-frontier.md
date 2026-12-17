# Strehl: the image-quality frontier (plan and specification)

**Status:** Proposal. Nothing in this document is implemented. Every new behaviour is specified behind
a switch that is off by default, with off byte-identical to today.
**Date:** 2026-12-10.
**Amended:** 2026-12-11. Steps 0 to 2 of section 7 were built behind switches and reviewed
([experiments/frontier-impl-2026-12-10/](../../experiments/frontier-impl-2026-12-10/README.md)). The
reviews corrected several figures of the round and several lines of the specifications. Section 14
lists every correction; the places they touch carry dated notes. The text otherwise stands as written.
2026-12-13: section 14.4 adds the corrections of 2026-12-12 and 13, and section 14.5 gives each item's
state (built and on, behind a switch, stopped, not started) with its record. Evening of 2026-12-13:
section 14.6 adds the day's corrections, and section 14.5 is brought up to date.
**Origin:** the owner's request of the same night: look for more image-quality improvements, dig deep
in theory, on the existing captures and with live experiments on the rig, and produce a detailed plan
and specification; do not implement.
**Written against:** the engine at `3fa3a84c3` (the build every render of the round used).
**Decisions:** the owner answered the open decisions on 2026-12-10: four by name, the rest by accepting
the recommendations. They are worked into the items and listed in section 10. Section 12 has what the
owner granted for the implementation.
**Evidence:** [the round's record](../../experiments/frontier-2026-12-10/README.md): one record per line
of inquiry, with their scripts and results, and
[the independent review](../../experiments/frontier-2026-12-10/review.md) of the headline claims.
**Specifications:** one file per stage in [2026-12-image-quality-frontier/](2026-12-image-quality-frontier/):
[capture](2026-12-image-quality-frontier/capture.md) (C1 to C8),
[before the fold](2026-12-image-quality-frontier/before-the-fold.md) (P1 to P6),
[the fold](2026-12-image-quality-frontier/fold.md) (F1 to F5),
[restoration](2026-12-image-quality-frontier/restoration.md) (R1 to R5),
[finish](2026-12-image-quality-frontier/finish.md) (D1 to D9).

## How to read this

This document is the plan: what was found, what to build, in what order, how each item is accepted, and
what was looked for and is not there. Each item here is a paragraph and a link. The linked files carry
the full specification of every item in one template: what the owner will see, mechanism, evidence with
its label, numbered specification, acceptance, cost, risks, what would falsify it, and what it depends
on. Evidence labels are the repository's: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. A prototype on
crops is not an engine result and is never called one. "Tonight" and "the night" mean the night of
2026-12-10, when the captures were made.

## Summary

The round measured every link of the chain from the lamp to the exported file, each against what that
link could deliver at best, with a night of captures made for the purpose (a new green scarab at close
focus). An independent review then challenged the eleven headline claims. This document follows its
verdicts: several of the round's first figures were lowered or withdrawn, and section 13 says which.

What stands, in the order the owner would notice it:

1. **Black pits inside the brightest coloured lights** of every insect picture counted: 209 to 10,255
   pixels a picture. The cause is verified in source and the fix is four small edits (D1).
2. **The four shots of a pixel-shift group do not land where pixel shift needs them, and the engine
   loses much of what they hold when they do not.** Measured from the RAWs of nine captures, the second
   to fourth shots sit 0.12 to 0.47 photosite rms from their places, up and down, further the longer the
   group lasts. The engine refused 15 to 36 of 52 groups on tonight's four product stacks. On a 1 s
   stack it refused 107 of 121 and folded 56 as one shot of four, although the RAWs place every one of
   them to 0.03 photosite. A picture is band-limited, so four shots at known positions determine it
   exactly wherever they sit; at the measured positions that costs 2 to 4 % of noise in green and 5 to
   21 % in red and blue at the median (DERIVED bound). A Python prototype of that assembly recovers a
   planted scene exactly at the measured positions and reads as predicted on a third of the real pairs;
   on the rest it fails for a reason not yet found. (P4) (2026-12-11: the reason was the prototype's
   score, not the assembly; built behind a switch, it assembles all 121 groups of the 1 s stack, where
   the default assembles 14 and folds 56 as one shot. Section 14.) (2026-12-13: the default gate now
measures every group from its own windows first; section 14.4, row 30.)
3. **The capture spends its time with the shutter closed.** A four-shot group costs four exposures
   plus 3.1 s, so a 3.2 s group collects 1.4 times the light per capture second of a 1 s group and 3.8
   times that of a 1/4 s group, and the blur inside the longer exposure costs 1 to 2 % below 0.25
   cycles/px (MEASURED). That is less grain in shadows and smooth tone for the time spent. It is not
   finer detail on well-lit texture, and a longer group gives the stand more time to move between
   shots, which is item 2's business (C1 to C3). (2026-12-11: today's planner already takes the full
   exposure, and C1 as specified cannot go past it, so on a survey at base ISO C1 never lengthens the
   shutter. The gain is real against a shorter, held exposure, not against today's planner. Section
   14.)
4. **The fold elects where it could average, in the finest band.** On bright single-surface texture
   the election carries about twice the sensor-noise power of a matched estimate above 0.30 cycles/px
   (MEASURED from four directions; the review agrees; 2026-12-11: a third, not half, on a planted truth,
   and matched fusion is "not now": section 14.3, row 26). The round's larger figures for coarser bands
   did not survive the review: there the score read the difference between plane sets, not noise, and
   on a planted stack a one-pass matched estimate is worse than the election below 0.30 cycles/px. F2
   is confined to where it is supported and is accepted against a planted truth (F1, F2).
5. **The restoration amplifies where there is no signal.** At close focus its cutoff is about 10 %
   high, its designed noise rise is 5.5 times against a budget of 1.7, and the Detail control gives
   the same file at safe and crisp (MEASURED, VERIFIED, reproduced by the review). What a better target
   would save is not established: "the same sharpness at a third of the grain" is withdrawn, and R3
   starts with one experiment that settles the ring beside glints (R1 to R3). (2026-12-13: a stack
   with too few tiles to measure its own cutoff is now restored on a stored fit; the cutoff itself is
   not more accurate; section 14.4, row 32.)

Around them are defects with a place: red and blue taken at green's focus at close range (F3: clear on
neutral subjects, 3 to 6 % on the scarab); hairs drawn in pieces where two layers cross (F4); fine
detail that is crisp and soft in patches from the resampling (P3); and one blue row in six that holds
the camera's own interpolation, not a measurement, which no stage of the engine knows (P6, found by the
review and confirmed).

The night also settled things about the room. The furnace, not people and not the length of the
exposure, blurs this stand: about a tenth of mid-band signal at 1 s and at 3.2 s alike while it runs, 1
to 2 % with it off (two furnace starts). The lamp holds 0.1 to 0.3 % when settled and was unsettled
twice, once for some minutes after an off-on cycle and once for an hour and a half for a reason not
established. The camera's low-noise gain starts at ISO 400, not 320. (2026-12-13: on a second subject
the running furnace smeared every frame, and frames read still 10 to 12 minutes after it stopped;
section 14.4, row 33.)

And it refuted a list of its own starting hypotheses: a veil of stray light worth subtracting, a step
between the sensor's halves, tone bands from the lamp's wander, a free stop at ISO 320, a better picture
at f/7.1 today, placing the body by a rule (it darkens some pictures and greys the ground beside the
silhouette; no Body control is built), and a learned denoiser worth shipping (section 9).

No item was built. Most of the gains rest on prototypes or bounds outside the engine, and the plan says
for each what must be shown in the engine before it becomes a default (section 7). (2026-12-13: what
was built since, and each item's state, is in section 14.5.)

## The items, ranked

Ranked by what the owner would see, weighted by how sure the evidence is and what it costs.

| # | Item | What changes | Size of the gain (label) | Cost | State |
| --- | --- | --- | --- | --- | --- |
| 1 | **D1** Black holes in saturated lights | The black pits inside blue and violet glints go | 209 to 10,255 hole pixels a picture, to 0 (count MEASURED twice; cause VERIFIED in source; the full fix DERIVED, not run) | none; about 17 faint pixels per million on an unkeyed ground | bug, four edits in two crates |
| 2 | **P4** The four shots of a group: measured, then assembled exactly | Every group used as four shots: less grain and more colour detail, most in dim stacks; no red fringe from rebuilt groups | the engine refused 15 to 36 of 52 groups on four product stacks and 107 of 121 on a 1 s stack, folding 56 as one shot; the RAWs place every group to 0.03 photosite; an exact assembly would carry 1.02 to 1.04 times a perfect group's noise in green and 1.05 to 1.21 in red and blue at the median (positions MEASURED from RAWs; bound DERIVED; prototype passes on planted data, mixed on real groups; 2026-12-11: the mixed result was the prototype's score, and "no red fringe" has no fringe to remove: a rebuilt red is 0.07 px off, not 0.47; section 14) | kernel taps for displaced groups only; not measured in the engine | measured from RAWs; bound with controls; Python prototype; two default-off switches |
| 3 | **C1, C2, C3** Expose by capture time; step from the measured width; stillness from RAWs | Less grain in shadows and smooth tone for the capture time spent | a 3.2 s group collects 1.4 times the light per capture second of a 1 s group and 3.8 times that of a 1/4 s group; contrast per plane kept 0.98 to 0.99 (MEASURED); not a gain on lit fine texture; 2026-12-11: as built, C1 never lengthens today's shutter on a survey at base ISO, so this gain is against held exposures only (section 14) | none at render | planner and profile work; C1 becomes the default after P4 and a rendered pair (agreed) |
| 4 | **C8** Holds: quieting what disturbs the stand during a capture | Stacks as sharp by day as at night; a stillness trace along every stack | about a tenth of mid-band signal at 1 s and at 3.2 s while the furnace runs (MEASURED, two furnace starts, this rig) | the settle time before a capture | wanted by the owner; specified for any set-up (commands, outlets, by hand), measured per rig |
| 5 | **F1, F2** The depth product; matched fusion of the finest band | Less grain in the finest detail of bright single-surface texture and in dark, noise-limited detail | about half the election's sensor-noise power above 0.30 cycles/px (MEASURED from four directions, Python); nothing claimed below 0.30 (2026-12-11: a third on a planted truth; the lane closed "not now"; section 14.3, rows 26 and 27) | one more pass or a preview, estimated | prototype; accepted against a planted truth |
| 6 | **R1, R2, R3** Restoration that knows the lens | At close focus a Detail control that works and less fine grain, after one settling experiment | cutoff about 10 % high; designed rise 5.5 against a budget of 1.7; safe and crisp give the same file (MEASURED, VERIFIED); the saving of a new target is not established | none at render; a calibration ladder | measure first: the ring beside glints, then the owner's choice of two pictures |
| 7 | **F3** Red and blue at their own focus | Sharper red on neutral subjects at closest focus; little on the scarab | the shift with an end rule returns x1.11-1.27 in red amplitude on neutral crops and x1.03-1.06 on the scarab after the finish (MEASURED on emulations; the scarab by the reviewer) | a ring of weight maps, estimated | emulation; with F2 |
| 8 | **F4** The front layer at depth edges | Hairs over wings drawn whole | 11 to 24 % of lit pixels in hairy regions hold two layers; the master follows the back one on 17 to 20 % of those (MEASURED, no validated control) | a tile pass after the fold | prototype with crude mattes |
| 9 | **P3** The gather | Fine detail even across the frame | B3 power 14 % lower at half phase in a shipped master (MEASURED); the new gather is predicted to remove two thirds to three quarters of it (not run in the engine) | +3 % GPU, +5 % CPU, 241 MB, estimated | Python on real groups |
| 10 | **C5** The lamp: steadiness measured, rungs off the ripple | A measured steadiness line before a stack; no faint bands in short rungs | 0.1 to 0.3 % when settled; 1.7 % for minutes after an off-on cycle; 1 to 2.6 % for an hour and a half once, cause open; bands of 0.2 to 1 % in rungs off the ripple's whole periods (MEASURED) | 40 s a calibration | a report and a rule for the ladder; no power mode (decided) |
| 11 | **C6** Storage admission | Deep stacks accepted that are refused today | bound 168 MB a frame against 44-53 MB stored (MEASURED) | none | accounting bug |
| 12 | **X1** Survive a lost graphics device | A render that fails says so and retries | one render lost 380 s and its picture tonight (MEASURED) | none | error handling (section 8) |
| 13 | **P2** Photosite hits; the noisy-site map | No lone coloured pixels on the ground | 9 to 26 specks a picture (MEASURED) | not timed | derived |
| 14 | **P6** Blue rows the camera fills in | Correct noise and hit detection on blue; perhaps blue detail on one row pair in six | 514 of 3088 blue rows hold computed values with 0.54 to 0.58 of a plain site's noise (MEASURED twice; 2026-12-11: 520 of the 3168 blue rows of the active area, the factor about 0.537 from ISO 400; section 14); the effect in a picture is not measured | a list in the camera profile | found by the review, confirmed; measure first |
| 15 | **P1** One level per plane | Nothing today; needed under F2 and flash | a plane's level reaches the master at 1/3 to 1/30 of its size (MEASURED in the engine) | none | engine diagnostic patch exists |
| 16 | **D2, D3** One roll-off for SDR and HDR; a black ground under a lift; hue held | Glints with cores when a picture is lifted; the ground stays black beside the animal; SDR and HDR alike | roll-off 1.9x in the glint zone against today's shoulder at an equal lift (prototype); the band beside the silhouette read 15.9 codes under the prototype's lift against 1.65 | per pixel, not timed | the Body control is not built (decided); the roll-off was never rendered without a lift; the band is measured first |
| 17 | **D5, D6, D7** Reduced exports in linear light; gain-map export; a noise map | Web copies that sparkle; one file for SDR and HDR | tone-then-resize loses 6 to 8 % of luminance and up to two thirds of glint peaks (MEASURED, prototype) | export time | prototypes |
| 18 | **F5** The veil behind a defocused foreground | A slightly cleaner layer behind hairs | 6 % of a hair's contrast, the master keeps half (MEASURED, one crop; a second lane reads it as negligible) | per tile | after F4, if at all |
| 19 | **D4** Relief; **D8** camera colour | More form in the elytra (taste); a measured white balance | +19 to +59 % local contrast (prototype); colour not measured | per pixel; one chart frame | optional |
| 20 | **P5** The pattern the planes share | A lower floor in the deepest shadows after F2 | dark pattern 0.30 to 0.36 DN rms, the same shape after 2.7 hours and 15 % larger (MEASURED); its share in a master not measured | 61 MB a map | measure first |
| 21 | **R4, R5** Field map; two gauges | Nothing now | field flat to 1.2 % at f/7.1 against f/8 (MEASURED) | none | measure before building |
| 22 | **C4** Aperture | Nothing now: f/8 stays | f/7.1 holds 1.16 to 1.80 times f/8 from 0.27 to 0.33 cycles/px on the sensor and loses as a finished picture today (MEASURED) | rig time | retest after R1-R3 |
| 23 | **C7** The 0.78 s between shots | Shorter captures | 3.1 s of every group is camera overhead (MEASURED) | an hour in the lab | investigation |
| - | **D9** Learned restoration | Nothing: not proposed | 23 to 35 % of fine noise power removed, invisible at native scale (MEASURED) | - | kept on file |

## 1. Where the picture stands

### 1.1 The chain, and what each link costs

A finished picture is the end of a chain: light on the specimen, the lens, the sensor, the exposure
plan, the assembly of each pixel-shift group, the placement and resampling of each plane, the fold that
chooses among planes, the restoration that undoes the optics, and the develop that turns a linear master
into a file. The audit of 2026-12-08 ranked the losses in the master. This round measured each link
again, with theory for what the link could deliver at best, and with a night of captures made for the
purpose. The table is the result. "Loss" is against what the same capture could have given.

| Link | What is lost today | Size (label) | Item |
| --- | --- | --- | --- |
| Exposure plan | Capture time with the shutter closed. A four-shot group costs 4 T + 3.1 s, so at 1/4 s the shutter is open 22 % of the time, at 1 s 56 %, at 3.2 s 81 %. | A 3.2 s group collects 1.4 times the light per capture second of a 1 s group; contrast per plane is kept at 0.98 to 0.99 below 0.25 cycles/px (MEASURED). The same light cut into 1/4 s planes takes 2.55 times as long (MEASURED). What the finished picture gains is light-limited noise, not lit fine detail | C1, C2, C3, C7 |
| Lamp | The lamp's level is unsettled at times: 1.7 % rms frame to frame for some minutes after an off-on cycle, 1 to 2.6 % for an hour and a half once for a reason not established, 0.1 to 0.3 % otherwise. The merge applies no gain per plane. The lamp also ripples at 120 Hz by 1.5 to 3 %, which bands short exposures. | A plane's level reaches the master at a third to a thirtieth of its size, under 1 % of tone (MEASURED in the engine); bands of 0.2 to 1 % in highlight rungs that are not whole ripple periods (MEASURED) | C5, P1 |
| Group assembly | The four shots of a group do not land a whole photosite apart, and land further apart the longer the group lasts. The engine refuses or cannot measure many groups and folds some as one shot of four. | The second to fourth shots of a group sit 0.12 to 0.47 photosite rms from their places, up and down; a shot lands past half a photosite in 5 % of groups at 1/4 s and 15 to 36 % at 2 to 3.2 s (MEASURED from RAWs). The engine refused 15 to 36 of 52 groups on four product stacks and 107 of 121 on a 1 s stack, 56 folded as one shot; a refused group costs 1.04 to 3.3 times the noise. An exact assembly at the measured positions would carry 1.02 to 1.04 (green) and 1.05 to 1.21 (red, blue) at the median (DERIVED bound) | P4 |
| Sensor | Single-frame photosite hits survive the fold; 1.1 % of photosites carry 27 % of the read variance and draw dotted trails on the ground. | 9 to 26 lone primary-coloured pixels on a picture's ground (MEASURED); reach onto the subject UNVERIFIED | P2 |
| Resampling | The Catmull-Rom gather's transfer depends on the sub-pixel phase of each pull, which drifts across the frame. | B3 power 14 % lower at half phase in a shipped master; one plane's B3 amplitude runs 1.00 to 0.69 by phase (MEASURED); 6 to 10 % of B3 signal-to-noise power where planes at unrelated phases are blended (DERIVED) | P3 |
| The fold | The election weights the planes that hold a detail by a high power of their energy; in the finest band its noise is that of about half the planes' worth it could use. | About twice the sensor-noise power of a matched estimate above 0.30 cycles/px on bright single-surface texture (MEASURED from four directions, Python; the review agrees). Below 0.30 nothing is claimed: the first figures there were not noise (2026-12-11: section 14.3, row 26) | F1, F2 |
| The fold, colour | Red and blue are taken at green's best plane. At the lens's closest focus red focuses about 50 lens units (six planes at a step of 8) from green. | On neutral targets red keeps 0.77 of its B1 power and 0.65 of B2 at f/8 at closest focus (MEASURED); on the green scarab at 56,500 the loss is 3 to 6 % of red amplitude; nothing at 20,000 to 23,000 | F3 |
| The fold, depth edges | Where two sharp layers overlap, the fold shows the one with more contrast, not the one in front. | 11 to 24 % of lit pixels in hairy regions hold two sharp layers; the master follows the back one on 17 to 20 % of those (MEASURED, no validated one-layer control) | F4, F5 |
| Restoration | The model's diffraction cutoff is about 10 % higher than the lens's at closest focus; the filter's largest gain sits where there is no signal, and the Detail control does nothing there. | The designed noise gain in 0.30 to 0.50 cycles/px is 5.5 times against a budget of 1.7 (MEASURED, VERIFIED). What a better target would save is not established | R1, R2, R3 |
| Develop | Colours with non-positive luminance are drawn black. The default places white on the glints, so a dark glinting body sits stops under it. | 209 to 10,255 black pixels inside the brightest lights of every insect picture counted (MEASURED, cause VERIFIED in source). Body placement is a choice the Exposure control already gives, not a loss; a lift flattens the glints and is expected to grey the ground beside the silhouette | D1, D2, D3 |
| Sensor, blue | One blue row in six holds values the camera computed from neighbours before writing the RAW. No stage knows. | 514 of 3088 blue rows (2026-12-11: 520 of 3168, section 14), 0.54 to 0.58 of a plain site's noise, shared with eight neighbours (MEASURED twice); effect in a picture not measured | P6 |

### 1.2 What acts on the grain, and why no product is claimed

Four of the links act on one quantity, the noise under detail at a given sharpness: how much light the
capture collects per minute (C1), how many of the four shots of each group the engine can use (P4), how
much of what the planes hold the fold delivers in the finest band (F2), and how much the restoration
amplifies to reach its target (R1 to R3). An earlier draft multiplied three of them into "five to nine
times". That figure is withdrawn. The review showed that the fold's factor holds only above 0.30
cycles/px on bright single-surface texture, that the restoration's saving is design arithmetic with an
unresolved ring, and that the capture's factor is light, which shows in shadows and smooth tone and not
on lit fine texture. The factors act in different bands and on different parts of a picture.

What can be said: each is measured or bounded on its own (section 7 gives the order in which each can
be shown in the engine on its own), and the one that reaches every band and every tone is P4, because a
group folded as one shot of four has four times the noise everywhere.

The other links do not act on the grain; they are defects with a place: a pattern, a colour fringe, a
broken hair, a black hole. Each is small in area and plain at 100 %.

### 1.3 What the round did not find

Section 9 lists what was looked for and is not there: a veil of stray light over the body, a step
between the sensor's halves, row noise in the master, a low-noise mode at ISO 320. The lens tail is at
the diffraction level and the stand is not the limit of sharpness on a quiet night. The limits are
photons, how the planes are combined, and how the master is developed.

### 1.4 Tonight's subject

A green scarab seen from the front and above, the head far and the pronotum near, at about 2x. The
head's cuticle is finely wrinkled and punctured and slopes about 1.3 lens focus units per photosite, so
any one plane holds a sharp strip 150 to 300 px wide. The subject is more than 6700 focus units deep:
340 planes at a step of 20. At f/8 and ISO 100 a 3.2 s exposure places its brightest sheen near full
scale. It has no hard glints.

The product-path stack of the head (52 planes at a step of 20, 2 s with a 0.2 s rung on every second
plane, f/8, 721 s of capture) renders in 42 s on the current build (`3fa3a84c3`, GPU fold). The ground
is black and the head is sharp, with the cuticle's dot pattern at a pitch of 4.5 px. The log holds
three of this plan's findings on a subject none of the lanes designed their tests on: the restoration
fits cutoffs of 0.414 / 0.464 / 0.534 cycles/px (red / green / blue) where the lens state gives about
0.41 for green (R1); its designed noise rise is 4.84 against a budget of 1.70, "even the widest target
exceeds the budget, so it is used" (R3); and the pixel-shift gate refused 22 of the 52 groups, 15 for a
member more than half a photosite from its place, and rebuilt them from measured positions (P4). The
first attempt at this render died with a lost graphics device while another job filled the card
(section 8).

## 2. Capture: the items in brief

What the camera, the lamp and the planner do before any pixel is processed. No item here changes the
engine. Full specifications: [capture.md](2026-12-image-quality-frontier/capture.md).

**[C1. Expose by capture time: base ISO and the longest shutter the night allows](2026-12-image-quality-frontier/capture.md#c1-expose-by-capture-time-base-iso-and-the-longest-shutter-the-night-allows)**

A four-shot group costs four exposures plus 3.1 s of camera overhead, so at 1/4 s the shutter is open 22
% of the capture and at 3.2 s 81 %. Two pairs of stacks shot for the purpose show that the contrast a
plane carries does not depend on the shutter time on a quiet stand, so light per capture second is what
the shutter buys, and it shows where noise is light-limited: shadows and smooth tone. The planner should
choose, at base ISO, the shutter that maximises light per capture second times the measured stillness,
with the highlight ladder taking what the long base clips, and show beside it how many groups it expects
to have a displaced shot. ISO 125 to 320 are never right on this body (the low-noise gain starts at ISO
400). The independent review lowered the round's first wording ("holds 1.2 to 1.4 times as much") to
this. Agreed by the owner: built behind its switch now, the default only after P4's work on the gate and
a rendered equal-time pair.

(2026-12-11.) Built behind `plan.exposure` and reworked twice on the root's rulings. Its review of the
rework found that on a real survey the rule only ever keeps today's exposure or, on measured motion,
shortens it: today's calibration already takes the full exposure, which is also the longest choice the
item allows. Section 14.1 says what C1 promised, what it does, and what would have to change.

(2026-12-11, day 2.) The pair's margin was mostly one-shot folding: with every group assembled the gain
is the light's, about 0.7 in noise power. Section 14.3, rows 22 and 25.

*Needs:* C3, C2, P4. **Could sink it:** a longer group gives the stand more time to move between shots
(a member past half a photosite in 15 to 36 % of groups at 2 to 3.2 s against 0 to 18 % at 1 s); until
P4's assembly is in, that costs rebuilt groups.

**[C2. The step from the measured through-focus width](2026-12-image-quality-frontier/capture.md#c2-the-step-from-the-measured-through-focus-width)**

A detail is carried by the planes within its through-focus width, and under the election the step sets
how far the chosen plane can sit from focus. The width in lens units changes more than twofold between
mid focus and close focus on this lens, so the step must be measured each session from the calibration's
sweep: 0.45 of the finest band's width. Denser planes are not wasted (each halving of the step buys 1.5
to 1.85 times in signal-to-noise power under the election, MEASURED), but they are the expensive way to
buy light, and the readout should say so. The span extends past the nearest surface by red's focus
offset plus one width (F3).

*Needs:* C1, F1 (the same fit). **Could sink it:** a sloped subject inflating the width (guarded).

(2026-12-11, day 2.) Thin structures: step 20 loses at most 3.4 % at the worst phase; 5 % is crossed
between step 20 and step 40. Section 14.3, row 23.

**[C3. Stillness measured from RAWs, per exposure](2026-12-image-quality-frontier/capture.md#c3-stillness-measured-from-raws-per-exposure)**

The two green lattices of one RAW give the signal power in a band free of noise bias, so the ratio
between a long exposure and a short one of the same scene is the power the motion inside the exposure
removed. One member suffices, which keeps drift between members out of the figure; the members' measured
offsets report that drift separately. The probe feeds C1's choice of shutter and replaces the live-view
limit that holds the planner today.

(2026-12-11.) A ratio of a long exposure to a short one cannot see a disturbance faster than the short
exposure: the furnace blurs both and cancels. One probe carries about +-0.025 in B2, not +-0.002. As
specified, the probe asked the host for a two-position test run, which every host refuses; it is now
two one-position runs at the plan's ISO. Section 14 and capture.md C3, "Amended".

*Needs:* nothing. **Could sink it:** a stand whose state changes minute to minute (it does, with the
furnace: C8).

**[C4. Aperture: f/8 stays; f/7.1 is tried again after the restoration is rebuilt](2026-12-image-quality-frontier/capture.md#c4-aperture-f8-stays-f71-is-tried-again-after-the-restoration-is-rebuilt)**

Opening the aperture a third of a stop raises the diffraction cutoff and puts more fine detail on the
sensor, but the restoration takes the wider aperture for a better lens than it is and spends less gain
on it, and the pixel-shift gate refused 36 of 52 groups of the f/7.1 stack against 22. The finished
f/7.1 picture is the softer one. So f/8 stays, third-stop apertures are kept out of the calibration's
comparison (its tie rule would choose f/7.1), and the pair is shot again after the restoration is
rebuilt.

*Needs:* R1 to R3, P4. **Could sink it:** the retest's thresholds.

**[C5. The lamp: report its steadiness, and keep the short rungs off its ripple](2026-12-image-quality-frontier/capture.md#c5-the-lamp-report-its-steadiness-and-keep-the-short-rungs-off-its-ripple)**

The lamp was unsettled twice on the night of the round: for some minutes straight after an off-on cycle,
and for an hour and a half for a reason that is not established (it began before any off-on cycle; the
round's first reading, a warm-up, did not survive the review). Today's fold hides most of it (a plane's
level reaches the master at a third to a thirtieth of its size), but a fold that sums planes will not.
The item measures the lamp's steadiness from twenty identical frames before a stack, instead of assuming
a warm-up time, and takes highlight rungs from shutter times that are whole numbers of the lamp's 120 Hz
ripple periods. The round also proposed a power mode that keeps the lamp on for a session. The owner
decided against it: shooting stack after stack is not a use to design for, and Manage power can already
be switched off by someone who works that way.

*Needs:* nothing. **Could sink it:** stacks whose planes wander after a check that read steady (the
check then gives false comfort and only the per-stack record is kept).

**[C6. Storage admission that matches what is stored](2026-12-image-quality-frontier/capture.md#c6-storage-admission-that-matches-what-is-stored)**

The host bounds every RAW of a plan at twice the largest file its session has seen, so one high-ISO
frame sets the bound for everything after it. Keep the largest stored size per camera and ISO over the
last 200 frames and bound a plan at 1.15 times the figure for its own ISO; the run's own five-second
check stays as the guard.

*Needs:* nothing. **Could sink it:** nothing.

**[C7. The 0.78 seconds between shots](2026-12-image-quality-frontier/capture.md#c7-the-078-seconds-between-shots)**

Focus move, arming and hand-over take 0.1 s a group; the rest passes inside the camera's four-shot
sequence and the transfer of four 125 MB files. Time a group with compressed RAW and with the transfer
deferred into the next group's exposures, and build whichever removes more than 0.2 s a shot.

*Needs:* nothing. **Could sink it:** the camera refusing to start a sequence with files pending.

**[C8. More light, the flash, and holds for what disturbs the stand](2026-12-image-quality-frontier/capture.md#c8-more-light-the-flash-and-holds-for-what-disturbs-the-stand)**

With the house asleep, a running furnace costs about a tenth of the mid-band signal at 1 s and at 3.2 s
alike; with it off the stand is nearly as still at 4 s as at 1 s. So the heating, not the hour and not
the shutter time, decides how still this stand is. The owner wants Strehl to hold such a thing off
during a capture, built for any set-up and not for this house. So the item specifies a hold: something
the user names, switched to its quiet state before a capture and put back afterwards by a route the user
supplies (a command, a plug the host already drives, or a line to tick by hand), with a cap, a watchdog
that releases it if Strehl dies, and no command that can be changed over the network. "Measure this
hold" says what a hold is worth on the rig in front of it, and every stack gets a stillness trace that
shows when something disturbed the stand, whatever it was. A flash would remove the blur inside an
exposure at any hour and the lamp's wander with it, and is worth about a factor three in speed; it does
not stop the stand moving between the shots of a group.

*Needs:* C3 (the probe), P4 (the per-group positions behind the trace). **Could sink it:** the hold
measuring nothing on the owner's rig with the furnace running; the watchdog failing on a platform.

(2026-12-11.) "Measure this hold" built on C3's ratio could not see the furnace; it now compares
phases at one shutter. On the day's frames the furnace cost about a tenth of the detail at 3.2 s
(0.90 +- 0.03) and as much at 0.4 s, and the stand took about eight minutes to settle after it
stopped, longer than the desktop's five-minute phases. On a Linux host, hold programs live in
`/usr/local/lib/strehl-capture/holds`. Section 14 and capture.md C8, "Amended".

(2026-12-11, day 2.) The furnace's steady phase leaves a 1 s frame 0.12 to 0.18 of its mid-band detail,
and the detail is back within 2 % only 18 to 28 minutes after it stops. Section 14.3, row 24.

## 3. Before the fold: the items in brief

What reaches the fold, per plane and per photosite: the plane's level, single-frame defects, the
resampling of each plane, and the assembly of a four-shot group. Full specifications:
[before-the-fold.md](2026-12-image-quality-frontier/before-the-fold.md).

**[P1. One level per plane, measured in the alignment pass and divided out at the gather](2026-12-image-quality-frontier/before-the-fold.md#p1-one-level-per-plane-measured-in-the-alignment-pass-and-divided-out-at-the-gather)**

Each plane is recorded at the lamp's level during its exposure, and the fold applies no gain between
planes. The lamp holds 0.1 to 0.3 % between frames when settled and was unsettled twice on the night of
the round (1 to 2.6 % rms for an hour and a half for a reason not established, and 1.7 % for some
minutes straight after an off-on cycle). The first guess, that this prints steps of tone along depth, is
refuted for the present fold: with levels planted and removed in the real engine a plane's level reaches
the picture at a third of its size on a textured subject and a thirtieth on tonight's, under 1 % of tone
and never a step. The item measures one level per plane from block means in the alignment pass, journals
it, removes a slow trend and divides the rest out through parameters the gather already has, so the
fold's path gains no work. It is specified at low priority because a matched fold and a flash both want
planes at one level, and because the level record tells the owner the light moved.

*Needs:* nothing to build. Wanted by F2 and C8 (flash); C5's steadiness check sits beside it. **Could
sink it:** control A2, if the estimator's own noise moves a constant-light master by more than the lamp
moves a real one; or a steadier lamp leaving nothing to correct (under 0.05 % rms).

**[P2. Single-frame photosite hits, and the noisy-site map](2026-12-image-quality-frontier/before-the-fold.md#p2-single-frame-photosite-hits-and-the-noisy-site-map)**

Two different things put false single pixels into the picture. A particle hit or a blinking site in one
frame reads thousands of DN above its neighbours; on empty ground it is the only contrast in the stack,
so the fold keeps it as a pixel of one primary. Separately, about 1 % of photosites swing far more than
the rest, and because the placement moves from frame to frame each one draws a dotted trail that the
ground key now hides. Part 1 tests every photosite against its same-colour neighbours and against the
same scene point in the two adjacent planes, and repairs a hit before assembly. Part 2 gives the noise
model a per-site read term from dark frames taken once, so every stage down-weights those sites. Part 1
is cheap and comes first; part 2 is the lowest priority of the section.

*Needs:* part 2 needs the Setup page (designed, not built) or a route from the stack itself (not
prototyped). Both parts are to be measured again under F2. **Could sink it:** part 1's threshold as
written (8 sigma: 10.7 DN at black) would also flag the swinging sites, thousands a frame where 0.05 is
expected; and a real facet that flashes in one plane must survive.

**[P3. The gather: cubic O-MOMS on prefiltered planes](2026-12-image-quality-frontier/before-the-fold.md#p3-the-gather-cubic-o-moms-on-prefiltered-planes)**

Every frame is resampled onto the stack's geometry, and the Catmull-Rom kernel softens the finest band
by an amount that depends on the sub-pixel phase, which drifts across the frame. One plane therefore
carries patches of crisp and soft, and a blend of planes at unrelated phases loses 6 to 10 % of the
finest band's signal-to-noise for good. The pattern was found in a shipped master for the first time
this round. The item replaces the kernel with cubic O-MOMS on prefiltered planes, which keeps the same
four taps at the gather, is flat to 0.2 % below the finest band and is predicted to remove two thirds to
three quarters of the pattern (not yet run in the engine); a guard returns to Catmull-Rom within 6
samples of a clipped sample, and the gate-floor probe, the highlight companion and the restoration's
model go through the same kernel. The two earlier attempts at a sharper gather used a first-order kernel
and left the probe on the old one; this one answers both.

*Needs:* P2 part 1 (a hit would ring through the prefilter), P4 held fixed or built first (the other
resampling a plane goes through), F2 to see its full gain, R1 to R3 fitted on masters made with the new
kernel. **Could sink it:** B3 at matched noise falling on the scarab with the gate-floor probe on the
same kernel, as it did for Keys -1; or beta not falling on the butterfly master.

**[P4. The four shots of a group: measure where they landed, and assemble them exactly](2026-12-image-quality-frontier/before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)**

Pixel shift assumes four exposures one photosite apart. Measured from the RAWs of nine captures tonight,
they are not: the stand moves the picture up and down by a third of a photosite between shots, more the
longer the group lasts, with no focus move and with the furnace off. The engine corrects small residuals
to first order, refuses groups it cannot trust and rebuilds them at higher noise with red half a pixel
off, and on a dim stack it cannot measure the offsets at all and falls back to one shot of four,
although the RAWs carry the offsets plainly. The picture is band-limited below what a full grid carries,
so four lattices at known positions determine it exactly wherever they sit; the noise that costs is
known from the positions alone and is small for almost every group measured. The item specifies the
report, an offset measurement on windows the group chooses for itself, the exact assembly as a per-group
kernel, the plane's noise factor handed to the fold, the red fix, and the capture-side tests (settle
after the focus move, the gap between shots). The existing measured-positions arm is worse than the
default and is not the estimator meant. A Python prototype of the exact assembly passes on planted data
and on a third of the real pairs and fails on the rest for a reason not found; that is run down before
any engine work.

(2026-12-11.) Three statements above are corrected. A rebuilt group's red is not half a pixel off: the
0.47 px was the research instrument's own lateral-colour fit per one-group render, and the true figure
is 0.07 px, so the "red fix" has nothing to fix. The prototype's failure was its score's 1 px
registration limit. And the engine's gate refuses some good groups: its witness reads 1.28 to 1.32
times too high. The exact assembly is built behind its switch with its offsets from windows only, a
regulariser of 0.03 (not the Wiener value) and a guard in place of the witness's local test; it is not
a default before a change to the restoration. Section 14 and before-the-fold.md P4, "Amended".

(2026-12-11, day 2.) Windows-first offsets for the default gate halve the noise power on 1 s stacks and
were accepted on review; not a default yet. Section 14.3, rows 21 and 29.

*Needs:* nothing; R1's cutoff for the kernel's prior when it lands. **Could sink it:** the planted
control failing, or the exact assembly showing more difference between planes of a still scene than
today's default at equal noise, as the existing measured-positions arm does.

**[P5. The pattern the planes share: a stored dark map with a fitted scale, and the flat field on the device](2026-12-image-quality-frontier/before-the-fold.md#p5-the-pattern-the-planes-share-a-stored-dark-map-with-a-fitted-scale-and-the-flat-field-on-the-device)**

Noise that differs from frame to frame averages down when planes are combined; a pattern fixed to the
photosites does not, because neighbouring planes are warped by a fraction of a photosite against each
other. The better the fold averages, the sooner that pattern is the floor in the deepest shadows. The
pattern kept its shape for 2.7 hours and grew about 15 % as the camera warmed, so a stored map needs a
fitted scale. It is small on subject tones today, so the item measures first, on another day's darks and
on a master with F2's arm on, and builds the map (and moves the existing flat field to the device) only
if the pattern is more than 15 % of the delivered noise there.

*Needs:* F2 and a picture lifted by hand to matter; the Setup page or a lens cap for the frames. **Could
sink it:** twelve capped darks on another day not matching tonight's pattern; or its own first step
reading under 15 % of the delivered noise.

**[P6. Blue rows the camera fills in: a site map, and what each stage does about them](2026-12-image-quality-frontier/before-the-fold.md#p6-blue-rows-the-camera-fills-in-a-site-map-and-what-each-stage-does-about-them)**

One blue row in six on this camera does not hold plain measurements. Their noise is about half of what
light gives a plain site and is shared with the neighbours, which photon noise cannot be, so the camera
computed those values before writing the RAW; they look like rows of focus-detect sites that the camera
fills in. No part of the engine knows. The noise model is wrong there, the hit detector cannot see a hit
there, blue's fitted gain came out 8 to 10 % low because of them, and in a four-shot plane one pair of
rows in six carries interpolated blue. The item stores the rows in the camera profile, corrects the
noise model first, and tests on a picture whether more is worth doing.

*Needs:* nothing for the map and the noise model; P4's exact assembly for the rest. **Could sink it:**
the row pattern reading under 2 % in a single plane as well as in a master (then it is a matter for the
noise model only).

## 4. The fold: the items in brief

How the planes are combined: the depth each picture point is in focus at, the estimate of each band from
the planes that hold it, the colours, and the places where two layers overlap. Full specifications:
[fold.md](2026-12-image-quality-frontier/fold.md).

**[F1. The depth product](2026-12-image-quality-frontier/fold.md#f1-the-depth-product)**

A matched window has to know where each coefficient's focus lies along the stack, how sure that is, and
whether a second layer is there. Today's depth map holds one peak per 8 px cell and no uncertainty, and
the earlier depth-held fusion failed exactly where one depth per cell was false. F1 is a preview pass
before the fold that writes, per cell, the strongest layer's fractional plane with its uncertainty, a
second layer where the stack holds one (one definition shared by F2, F4 and F5), a confidence flag and a
glint flag, plus the coherent widths per level. The surface is regularised over neighbours in proportion
to its uncertainty; a per-pixel maximum puts windows on the wrong planes, and the review's planted stack
shows the same against a known scene. Which of two layers is in front comes from the manifest's lens
positions and one sign in the lens profile.

*Needs:* the glint layer's mask; one sign in the lens profile. **Could sink it:** the 1 plane rms
threshold failing on 8 px cells although it holds at tile scale; the regularised depth doing no better
than the raw one against a planted rough surface.

**[F2. Matched-filter fusion of the finest band and of noise-limited detail](2026-12-image-quality-frontier/fold.md#f2-matched-filter-fusion-of-the-finest-band-and-of-noise-limited-detail)**

The fold elects each fine detail from about two planes at exponent 8, with weights read from a coarser
band, although three to nine planes hold it. A matched filter over the through-focus curve can be formed
from the band energies the fold already measures, as running sums in one pass. The independent review
cut the claim down: only the finest band's factor of two is a noise statement, the lane's score cannot
see a repeatable error, and on a planted stack the one-pass form is worse than the election below 0.30
cycles/px on bright texture and better above, and better in every band where the subject is dark. So the
item is now confined: first the planes that hold what lies above 0.25 cycles/px, then coarser fine
detail only where a gate finds it noise-limited, with planes weighted by their own noise. Its first
acceptance is error against a planted truth, with the lane's original scope kept as the arm that must
fail.

*Needs:* F1 (second stage), F3 (accepted together), F4 (two-layer zones), P1 first, P4 (refused groups
give planes of unequal noise); R1 to R3 accepted again after it. **Could sink it:** its error against a
planted scene above the election's where it acts (criterion 0); bright single-surface texture being a
small share of a subject; A8 passing, in which case the fix is a table of constants.

(2026-12-11.) The lane closed with the verdict "not now": the ideal takes about a third, not half; the
buildable arm fails criterion 0 on the repaired harness; the specification's errors are corrected in
fold.md. Section 14.3, rows 26 to 28.

**[F3. Red and blue at their own focus](2026-12-image-quality-frontier/fold.md#f3-red-and-blue-at-their-own-focus)**

The fold elects on green and replays one weight map into all twelve planes, but the lens focuses red 33
to 52 lens units from green at close focus (7 at 22,600). Red is then taken up to half a band width from
its own focus and keeps 0.61 to 0.77 of its band power. The remedy keeps the election as it is and gives
red green's weight from the plane where green stood at red's focus; blue stays as today. The lane's one
losing crop turned out, in the review, to lie before the stack's first plane, so the form to build is
the plain shift with a rule for the stack's end and the lane's two-candidate blend is kept only as a
fallback. An offset record per lens state feeds it, the lateral-colour refinement, the restoration's
references and the glint layer follow it, and the capture runs a few planes past the subject's nearest
surface.

*Needs:* P1; F1 and F2 (accepted together; meaningful alone under today's election); R1 to R3 (the
restoration's references move with it); C2's span. **Could sink it:** the device fold not reproducing
the emulation's gain; the end rule not carrying to the engine's own alignment over three planes; too
little to see on coloured subjects to be worth the ring.

**[F4. The front layer at depth edges](2026-12-image-quality-frontier/fold.md#f4-the-front-layer-at-depth-edges)**

Where a pixel holds two sharp layers the picture must show the nearer one wherever it covers, but the
fold's weights follow contrast alone, so the stronger layer wins, front or back. The frame focused on
the front layer shows it clean, so its matte and colour can be read there. F4 is a tile pass after the
fold: candidates from the two-peak depth product, a per-stack blur law (0.742 px of radius per plane at
f/8, 1.017 at f/5.6, MEASURED), front label and matte per pixel, an occlusion test that refuses
reflections, then the front layer composited over the fold of the planes behind it. A lone hair over the
black ground is already drawn correctly; the defect needs a background with contrast of its own.

*Needs:* F1 (second layer, which is in front, glint flag); F2 (its two-layer solve supplies the layers
on the coefficients F2 covers, once it exists). **Could sink it:** mattes estimated in the engine giving
a cut-out look or fringes; the prototype's split into two depth groups already fails on a tilted surface
under hairs, and the per-pixel version is untested.

**[F5. The veil behind a defocused foreground](2026-12-image-quality-frontier/fold.md#f5-the-veil-behind-a-defocused-foreground)**

In the frames focused behind a foreground, the foreground's light is spread over its blur disc and part
of the pupil is blocked. With F4's matte and blur law the back frames can be corrected, `(I - S) / A`,
before the tile is folded again, with a held-out frame as a run-time gate on the law. The veil lane
argues the fold already removes the pedestal because it is coarse; the census lane's one crop says half
of a 6 % veil survives beside hairs. Both agree it is the smaller of the two depth-edge effects. It is
specified so that it can be tried, after F4, and dropped if F4 leaves nothing to see.

*Needs:* all of F4. **Could sink it:** with F4 on, the edge-profile ratio already at 0.905 or less, or
no veil visible beside the hairs at 100 %: then it is not built.

## 5. Restoration: the items in brief

Undoing the optics: what the model believes about the lens, what target it aims for, and how much noise
it may spend. Full specifications: [restoration.md](2026-12-image-quality-frontier/restoration.md).

**[R1. The cutoff from the lens state; the fit becomes a check](2026-12-image-quality-frontier/restoration.md#r1-the-cutoff-from-the-lens-state-the-fit-becomes-a-check)**

A lens passes nothing finer than its diffraction cutoff, and at close focus the working f-number is 2.3
times the one set on the camera, so the cutoff is much lower than at ordinary distances. The engine fits
the cutoff from each stack on a grid that stops at 0.40 cycles/px and reads it about 10 % high at
closest focus; f/5.6 stacks never measure it at all. The restoration then puts its largest gain where
the lens passes nothing. R1 takes the cutoff from a small table keyed by lens and focus position,
measured without a model, and keeps the per-stack fit as a logged check that warns when the two differ
by more than 10 %. Away from a measured row nothing changes. It must not ship without R3.

*Needs:* R3 (required), R2. **Could sink it:** alone it doubles the noise (x11.0 designed against x5.6,
MEASURED in the engine); and only one row is measured, so it applies from about focus 59,600 to the
close end until more ladders are shot.

(2026-12-11, day 2.) The restoration's go or no-go is fragile on a glinting subject: the scarab's 1 s
stacks run on exactly the minimum of 8 tiles and the 3.2 s stacks are refused. Section 14.3, rows 25
and 28.

**[R2. The lens's measured transfer in the model](2026-12-image-quality-frontier/restoration.md#r2-the-lenss-measured-transfer-in-the-model)**

The restoration divides by a model of the lens, and the model is pure diffraction. At close focus this
lens delivers 0.83 to 0.93 of diffraction at f/8 and 0.65 to 0.83 at f/7.1, so the model overstates the
lens and the picture ends below its target, by a different amount at each aperture. R2 adds a measured
transfer table per lens state to the model. The table comes from a transfer ladder: two through-focus
sweeps of a flat matte target, one at the working aperture and one at a reference aperture, with three
checks before a row is stored. Rows are proposed for f/8 and f/7.1 only.

*Needs:* R1, R3; a flat target without glints. **Could sink it:** the object: the print's glints
under-fill the wider pupils (4 % at f/7.1, 26 % at f/5.6), so no table measured so far is the lens
alone; two pupil-filling targets more than 10 % apart falsify it.

**[R3. A target tied to the aperture: the ring bound and the leak are settled first](2026-12-image-quality-frontier/restoration.md#r3-a-target-tied-to-the-aperture-the-ring-bound-and-the-leak-are-settled-first)**

The Detail control picks a Gaussian target inside a noise budget. At closest focus that target asks for
1.8 to 3.7 times more than a perfect lens of that aperture can give, no candidate fits the budget, the
widest is used, and the result is set by the gain cap and the model's error: a designed noise rise of
x5.5 against a budget of 1.7, with the largest gain where there is no signal, and a Detail control whose
settings give the same file. R3 replaces the Gaussian by the aperture's own diffraction curve raised to
a power g, so the target means the same at every magnification and the budget chooses g. The independent
review showed that three aims cannot all hold at close focus: today's sharpness, the budget, and a ring
that is safe beside glints forty times the body. So the item now begins with one experiment on an
unrestored master that measures the ring and the leak, and then offers the owner two pictures on crops.
Fixing the model (R1, R2) without the target doubles the noise, so the three ship together or not at
all.

*Needs:* R1 and R2 together; accepted again after F2; set D5's output sharpening after it. **Could sink
it:** the ring beside real glints being deeper than today's with the guard on; the owner refusing the
softer picture; the delivered rise on flat ground, with the band past the cutoff counted, not falling to
half of today's.

**[R4. A field map: measure before building](2026-12-image-quality-frontier/restoration.md#r4-a-field-map-measure-before-building)**

The restoration uses one radial kernel for the whole frame. The sweeps show that f/7.1 and f/8 share one
field shape and that f/5.6 does not, with a decentring signature. f/8's own field shape could not be
read because the reference aperture's sweep was too short. R4 has R2's ladder report the transfer by 3 x
3 zone and by direction, and builds a zoned kernel only if zones differ by more than 5 % at the working
aperture.

*Needs:* R2's ladder on a target that covers the frame. **Could sink it:** zones agreeing within 5 % at
the working aperture, in which case nothing is built.

**[R5. Two gauges: coherent power past the cutoff, and an aberration gauge for the aperture comparison](2026-12-image-quality-frontier/restoration.md#r5-two-gauges-coherent-power-past-the-cutoff-and-an-aberration-gauge-for-the-aperture-comparison)**

Past the diffraction cutoff the lens passes nothing, so power that two independent reference frames
share there is not optical. The overexposed capture has it, equal in red and green, and its frames also
disagree in the mid band; that is why its joint fit fails, and 12 to 30 % of the pattern reaches the
picture. The cause is upstream of the restoration: member placement or the ladder's hand-over. The
second gauge compares a band's through-focus width with its diffraction width, which needs no object
model and no second aperture.

*Needs:* R1's physical cutoff; P4 for the cause of the pattern. **Could sink it:** the first gauge
cannot be computed where 1.05 x cutoff is past 0.49 cycles/px (mid focus); the second reads relief or an
under-filled pupil as aberration.

## 6. Finish: the items in brief

From the linear master to a file: tone, colour, export. Full specifications:
[finish.md](2026-12-image-quality-frontier/finish.md).

**[D1. Black holes in saturated lights (bug)](2026-12-image-quality-frontier/finish.md#d1-black-holes-in-saturated-lights-bug)**

The develop computes one gain from a pixel's luminance and returns black when that luminance is not
positive. A saturated blue or violet outside BT.709 has a negative luminance, so the brightest
structural colours come out as black pits, in the SDR export, the HDR export and the engine's
photograph. The rule exists twice (the desktop's `DisplayBaseline::place` and the engine photograph's
`Tone::gain` call). The fix is the census lane's norm, `max(luma, 0.0722 * largest channel)`: it equals
the luminance for every colour without a negative channel, so in-gamut pixels are bit-identical. The
review found that this is not the whole fix. The gamut blend that follows aims at a grey of the same
clamped luminance, which is black for these colours, and only the saturation knee before it rescues
them: with the knee at identity or switched off, 802 holes remain on tonight's picture. So the blend's
grey target takes the same norm, in both of its copies; then no colour with a positive channel can come
out black. A fully keyed ground is exactly zero either way; noise on an unkeyed ground that was black
becomes a faint colour in a few pixels per million. The two scarab pictures at the low end of the count
read exactly 209 each, an equality nobody checked. It ships first and alone.

*Needs:* nothing. **Could sink it:** any in-gamut pixel changing; a hole surviving with the knee at
identity or off; the keyed ground's exact-zero count moving.

**[D2. One roll-off for SDR and HDR, and a ground that stays black under a lift](2026-12-image-quality-frontier/finish.md#d2-one-roll-off-for-sdr-and-hdr-and-a-ground-that-stays-black-under-a-lift)**

The default puts white on the top thousandth of the picture, so on a dark, glinting insect the body's
median sits five to seven stops under white, and the shoulder flattens two to five stops of glint
structure into one saturated colour. The rendering lane proposed a Body control that places the body's
median on a mid tone. The review cut it down, and the owner left the choice to the round: it is not
built. Its lift is what the Exposure control already gives, its suggested level has the wrong sign on
some subjects (it would darken tonight's evenly lit scarab by 2.26 stops), and lifted, the margin beside
the silhouette reads 15.9 codes, the grey ground the owner refused once. Two parts are kept, because
they serve the Exposure control the owner already has. One is the roll-off, a logarithmic shoulder on
luminance sized by the display's headroom: under a lift it keeps the glints graded where today's
shoulder flattens them, and it makes the SDR and HDR renditions one function. The other is the band
beside the silhouette, measured first under a lift by hand and then held at its unlifted level by a key
that knows coverage or a gain that follows it; neither remedy is prototyped.

*Needs:* D1 first; D3 (same switch); F1 (a "no focus evidence" flag for the key). **Could sink it:** the
owner preferring today's shoulder on the glint crops; no remedy holding the band (the roll-off is then
all that is left).

**[D3. Contrast and gamut at constant hue](2026-12-image-quality-frontier/finish.md#d3-contrast-and-gamut-at-constant-hue)**

The display contrast curve is applied per channel, which turns hues (golds run 9 degrees red in the
shadows and 8 green in the highlights) and is also what gives the picture its saturation. The proposal
applies the curve to luminance and carries lightness and chroma in OKLab, with a chroma factor that
reproduces today's saturation, then reduces chroma at constant hue until the colour is in gamut. The
prototype keeps the product's saturation knee as its first step, and the specification follows the
prototype. The "Glint colour" control named with it exists only at its default: the prototype accepts
the parameter and never uses it.

*Needs:* D2. **Could sink it:** blues looking more purple than today's.

**[D4. Relief: a local Laplacian step (optional, off by default)](2026-12-image-quality-frontier/finish.md#d4-relief-a-local-laplacian-step-optional-off-by-default)**

A lift with a global curve compresses the bright end. A local Laplacian pyramid compresses large steps
and keeps small ones, and returns part of that contrast. The measurement also closes a door: a
bilateral lattice, which is how the product's Adaptive treatment is built, behaves like a global curve
on glint fields, so the owner's Adaptive recipes cannot open these pictures however they are tuned. It
is a refinement and a matter of taste.

*Needs:* D2. **Could sink it:** no interactive preview through the cache; the processed look below beta
0.5.

**[D5. Reduced exports: resize in scene-linear light, then tone, then sharpen](2026-12-image-quality-frontier/finish.md#d5-reduced-exports-resize-in-scene-linear-light-then-tone-then-sharpen)**

The product develops at full size and then reduces, so a glint compressed by the tone curve contributes
less to the small pixel than its light would. Reducing the linear master first, with a kernel that has
no negative weight (a tent), then developing at the output size and sharpening, keeps the glints'
energy. A kernel with negative lobes would dig holes beside glints in linear light, which is why
Mitchell and Lanczos are not used there.

*Needs:* nothing; larger on a lifted picture. **Could sink it:** small glints twinkling (aliasing 0.084
against 0.045).

**[D6. Gain-map export](2026-12-image-quality-frontier/finish.md#d6-gain-map-export)**

With D2 the SDR and HDR renditions are one function at two headrooms, so their ratio is small and
sparse: non-zero on 14 % of the scarab. An SDR base plus that ratio as a gain map (ISO 21496-1) is one
file for both displays. The map must be stored at full size because glints are a pixel or two wide.

*Needs:* D2. **Could sink it:** viewer support; nothing in the arithmetic.

**[D7. A noise map from the fold, and what reads it](2026-12-image-quality-frontier/finish.md#d7-a-noise-map-from-the-fold-and-what-reads-it)**

No per-pixel noise figure exists on the default backend. The fold already sums its weights per band;
summing their squares for the finest band gives, with the injected noise model, a sigma per pixel at no
extra pass. The restoration's gate, the sharpening threshold and an optional clean-up of dark tones on
thin stacks would read it.

*Needs:* nearly free once F2 exists (ARGUED). **Could sink it:** the map disagreeing with the half-stack
sigma (it is a model: swinging sites and rebuilt groups are outside it).

**[D8. Camera colour: a chart frame, and the matrix on narrow-band colour](2026-12-image-quality-frontier/finish.md#d8-camera-colour-a-chart-frame-and-the-matrix-on-narrow-band-colour)**

White balance is one fixed preset on every stack and the corpus holds no neutral reference. One frame of
a grey card and a colour chart under the rig's lamp settles the white and gives a matrix for this lamp.
The colours outside every real gamut are the camera matrix extrapolating on narrow-band structural
colour; fixing that needs the sensor's spectral sensitivities and is research of unknown size.

*Needs:* the lamp measured steady (C5). **Could sink it:** the grey card reading neutral
under the present preset.

**[D9. Learned restoration from the stack's own halves (tried with controls; not proposed)](2026-12-image-quality-frontier/finish.md#d9-learned-restoration-from-the-stacks-own-halves-tried-with-controls-not-proposed)**

A small network trained on a stack's own odd-plane and even-plane pictures, with no outside data, beats
the classical filter two to one and passed its hallucination tests. It is not proposed for three
reasons: the two halves are different pictures on 15 % of the subject, and guarding those pixels leaves
it half the subject; the noise it works on is 1.0 to 1.4 % rms contrast and its output cannot be told
from its input at native scale; and the matched fold of F2 takes most of that noise first, on every
pixel, with no training. Reopen after F2 ships, on F2's halves, if grain in the dark tones is still the
complaint.

*Needs:* F2 first. **Could sink it for good:** under 1 dB on a matched fold.

## 7. Build order, the common acceptance protocol, and the speed budget

### 7.1 Order and why

The items are not independent. The order below is the one in which each step can be measured against a
baseline that the earlier steps have already made trustworthy.

| Step | Items | Why here |
| --- | --- | --- |
| 0 | D1 (black holes), C6 (storage admission), X1 (lost graphics device) | Bugs. Independent of everything, small, and visible to the owner today. |
| 1 | C3 (stillness probe), C5 (lamp), C8 (holds), C2 (step); C1 behind its switch | No engine change. Every later stack is captured with more light and under a known lamp and stand, so every later measurement is easier. C1's default waits for step 2 and for its rendered pair. |
| 2 | P4 (the four shots of a group): the report line, offsets from the group's own structure, the planted control, then the exact assembly on the kept stacks | It reaches every band and every tone, it decides what a longer or a shorter shutter is worth, and every later fine-band measurement reads through it. P6's map and noise model go with it. |
| 3 | P1 (per-plane level); P3 (the gather), then P2 (hits) | P1 is free at render time and wanted under any fold that sums planes. A matched filter blends more planes at unrelated sub-pixel phases than the election does, so it pays the gather's loss in full: P3 before F2, or the two measured as one change. |
| 4 | F1 (the depth product), F2 (matched fusion), prototyped on green | The largest single gain in fine-band noise. F1 is also what F3, F4 and F5 read. The cheapest arm (a softer exponent on the fine levels only, which the command line refuses today) comes first. |
| 5 | F3 (red and blue at their own focus), accepted together with F2 | A matched window centred on green's depth is off red's focus at close range; neither item becomes a default alone. F3 under the election is still a meaningful arm on its own. |
| 6 | R1, R2, R3 (restoration), designed against today's fold, accepted again on the new one; then C4's aperture retest | F2 changes the fold's delivered transfer and noise. The restoration leaves per-ring signal-to-noise where the fold put it, so its target and budget are set last. R3's design check on measured spectra comes before any engine work. |
| 7 | F4 (the front layer); F5 only if a veil is still seen | Need a second depth where two layers overlap. The hardest items; the prototype's mattes are the weak part. |
| 8 | D2 to D8 (finish), R4, R5, P5 | Per pixel, optional, or measure-first. D2's roll-off can be judged at any time on existing masters. P5 matters only once F2 has lowered the random noise. |
| 9 | C7 (cadence), D9 (learned restoration, not proposed) | Investigative, or on file. |

Steps 0 and 1 and the D items of step 8 do not depend on the fold and can proceed in parallel with steps
2 to 7.

### 7.2 The common acceptance protocol

Every item names its own thresholds. These rules apply to all of them and are not repeated.

1. **Off is today.** With the item's switch off, the master's SHA-256 equals the baseline build's on the
   butterfly and the ladder scarab, GPU fold and CPU fold. Checked before any arm is read.
2. **Controls first.** Before a headline number is read: the flat-ROI control for any sharpness measure,
   the planted failing input for any gate or metric, and one causal placebo (a wrong-plane arm, a reversed
   offset, a shuffled level series: each item names its own). A measure that cannot be made to fail is not
   used.
3. **Subjects.** The standing stacks on `D:\StrehlCaptures` (read only): the butterfly
   (`stack-1796648455445-2293`), the ladder scarab (`stack-1796555766941-2293`), the close weevil, and M1
   (f/8, closest focus). Plus one newly captured dense stack per fold item (step at most a fifth of the
   finest band's through-focus width; `python fr.py dense ...` in the rig record), because decimation
   studies need more planes than a product stack has.
4. **Arms.** One fresh isolated warp map per arm (`STREHL_WARPMAP`), or an isolated input copy. Never a
   shared capture sidecar. Resolved flags, defaults, worker count and build identity recorded per arm.
5. **Units.** The audit's: 256 px tiles, bands B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cycles/px;
   signal by the cross-spectrum of independent halves (two greens of a group, or odd and even planes of a
   stack); noise at matched transfer, never transfer at unmatched noise. Where the working aperture's
   diffraction cutoff lies inside B3 (f/8 at closest focus: 0.38 cycles/px), B3 is read below the cutoff
   only.
6. **Pictures.** Native crops of at most 400 px, one display transform for all arms, origins and sizes
   recorded. Defects are counted where they can be counted (holes, notches, hits, broken hairs).
7. **Both folds.** GPU fold and CPU fold (`STREHL_GPU_FOLD=off`) for every engine item.
8. **Rule 51 before default-on.** A typical stack and one that triggers the item everywhere; both render
   passes; GPU and CPU fold; `STREHL_FOLD_TRACE=1`; against the same build with the item off; host load
   stated; not while the owner uses the machine.
9. **Independent review.** The author's checks do not close an item. A reviewer who did not write it
   challenges the estimator, the reference, the arms, the null and the defaults.

### 7.3 The speed budget

Nothing in this plan may ship slower than its budget; a feature that cannot meet it stays an option.
The budgets are relative to the build that precedes each item, later render, on the butterfly.

The costs below are the lanes' own statements. Almost none is a measurement in the engine, and the
"budget" column is this plan's target for a default-on item, to be met under rule 51 or accepted by the
owner explicitly.

| Item | Cost as the record states it | Budget for a default-on item (later render, butterfly) |
| --- | --- | --- |
| C1 | none at render. Capture time is unchanged only where the step can widen (C2); for a stack already stepped at the limit it is 3.2 times the light for 2.2 times the time. | no render cost |
| C2 | none; the calibration's sweep already has the frames. | no render cost |
| C3 | eight exposures a calibration. | no render cost |
| C4 | rig time only. | no render cost |
| C5 | about 40 s in a calibration. | no render cost |
| C6 | none. | no render cost |
| C7 | an hour in the PTP lab. | no render cost |
| C8 | none in the engine; the settle time before a capture. | no render cost |
| P1 | estimated by the lane, not timed: block means once per frame on a decoder thread (first solve at most +1 %, a journalled stack +0), nothing on the fold's path, 3.6 k floats a frame. | 0 % |
| P2 | not timed (UNVERIFIED). Part 1: a 3 x 3 same-colour comparison per photosite per frame on the decoder threads, which must hold a three-plane window. Part 2: one byte per photosite per ISO on disk (61 MB raw), one lookup per sample, and twelve lamp-off RAWs per ISO from the owner once. | +1 % |
| P3 | UNVERIFIED in the engine. Two 25-tap passes per channel plane per assembled frame, one 241 MB scratch plane on the device, three mask passes; the gather keeps its 16 taps. Acceptance bound: later render within +3 % (GPU) and +5 % (CPU fold). | +3 % GPU, +5 % CPU |
| P4 | a second offset measurement for groups the witness cannot place; kernel design per group; at the gather a displaced group costs its kernel's taps. Not measured in the engine. | 0 % for a group at its nominal places; displaced groups by rule 51 |
| P5 | 61 MB a map on the device per ISO in use, one subtraction per sample, estimated. | +1 % |
| P6 | a list of 514 rows (2026-12-11: 520) in the camera profile; one multiply per mapped blue site in the noise model; the rest not measured. | 0 % |
| F1 | ARGUED, not measured: one preview pass over every second plane, one member, luma only (50 of 396 decodes on a 99-plane stack), about a tenth of the fold. | with F2 |
| F2 | Not measured; nothing built. The lane's expectation: under 10 % of render time for the first stage, under 25 % with F1's preview; 1.2 to 2.4 GB more device memory at 61 MP (DERIVED from the fold's layout), somewhat less for the first stage (lifted planes only). | +10 % with F1 |
| F3 | UNVERIFIED until built. DERIVED: about 10 to 15 % more accumulator memory for the ring (0.56-0.72 GB); a few per cent of the accumulate stage (ARGUED); 4 to 5 more planes on a 31-plane closest-focus stack (+14 % capture time). The fallback arm adds 0.4 GB. | +5 %, +15 % accumulator memory |
| F4 | Not measured. Proportional to the candidate area (a few per cent of a frame, estimated); about 360 MB of kept CFA crops (estimated); zero when off. | +5 % on a hairy subject, 0 elsewhere |
| F5 | The lane's estimate, not measured: negligible beside the gather; zero when off. | with F4 |
| R1 | none at render (the lane's statement, not timed); a row costs rig time (R2's ladder). | 0 % |
| R2 | 6-15 minutes of rig time per lens state (the lane's estimate); none at render. | 0 % |
| R3 | the settling experiment is Python on one unrestored master. A build is design time only (the lane's statement); a 48 px kernel where needed is 2.2x the convolution's work, at most about 5-7 s (UNVERIFIED estimate). | 0 % (kernel size as today where the design allows) |
| R4 | the measurement rides on R2's ladder; a build would cost at most twice the restoration's convolution in overlap bands (the lane's estimate). | n/a |
| R5 | none at render. | 0 % |
| D1 | none measurable (one `max` per pixel, one more in the blend for out-of-range pixels); a bug fix, no switch. On an unkeyed ground about 17 pixels per million rise over 4 codes, mean unmoved (MEASURED by the reviewer on one picture, not independently checked). | 0 % |
| D2 | none measurable per pixel: the shoulder is replaced, not added. Under a lift at knee 0.5 the bright zone kept 0.43x to 0.59x of the default's fine contrast on the two subjects measured. | develop and export only |
| D3 | UNVERIFIED in the product; an OKLab round trip per pixel and one root for out-of-gamut pixels. | develop and export only |
| D4 | UNVERIFIED on the device; 8.3 s per megapixel in numpy (about 8 minutes a master on the CPU); interactive only through a cached gain texture. | optional control |
| D5 | not estimated; ARGUED not slower (the develop runs on fewer pixels). | export only |
| D6 | one more 8-bit plane per export; file size UNVERIFIED. | export only |
| D7 | one accumulator and one half-resolution plane, no extra pass (ARGUED, not timed). | 0 % when off |
| D8 | one frame of a grey card and chart by hand; one field in the rig's profile. | n/a |
| D9 | 4 minutes of the GPU per stack to train, 1.3 s to apply. | not proposed |

## 8. The rig, the room and the machine

Findings of the night that are not engine items. Each has its number in
[exposure.md](../../experiments/frontier-2026-12-10/exposure.md) or
[rig.md](../../experiments/frontier-2026-12-10/rig.md).

### 8.1 The furnace is the stand's disturbance

With the house asleep, one continuous series of thirty 3.2 s groups was shot through a scheduled furnace
start. A 3.2 s exposure taken while the furnace runs keeps 0.977 of its B1 signal power and 0.910 of B2
against the settled furnace-off groups before it (0.982 / 0.925 against all ten; 0.966 / 0.881 in the
first minute and a half). A second series, forty-four 1 s groups through another start, reads 0.972 /
0.886: the disturbance is fast, and a shorter shutter does not escape it. With the furnace off the
power kept is nearly flat in shutter time up to 4 s. MEASURED, two starts; the review reproduced the
first and found the loss the same along x and y, like a blur of 0.23 to 0.24 px. Not separated: there is
no furnace stop inside a series, and the mechanism (vibration through the stand, moving air, the
start-up) is not known. That the earlier "house awake" loss was the furnace too is ARGUED: its state
that hour was not recorded.

(2026-12-11.) The blur is 0.25 px, not 0.23 to 0.24: the review's figure did not model the detail that
folds into the two green lattices (exposure.md 2d, corrected). A series of the kind this section
asked for was shot on the afternoon of 2026-12-10 (the `C-hold` series: 3.2 s ISO 100 and 0.4 s ISO 800
groups through heater phases off, Heat, off, Heat; one furnace start and one stop). At one shutter
against the settled heater-off phase the running furnace kept 0.90 +- 0.03 of B2 at 3.2 s and
0.88 at 0.4 s, and after it stopped the stand took about eight minutes to come back. MEASURED, one
stop. Section 14.

(2026-12-11, day 2.) Section 14.3, row 24: the furnace's first minutes and its steady phase on single
frames, and the settle to 5 % and to 2 %.

(2026-12-13.) Section 14.4, row 33: on the beetle, night of 2026-12-12/13, the running furnace smeared
every frame deeply, twice, and frames read still again 10 to 12 minutes after it stopped; the PC's load
and the lamp made no difference. MEASURED; reviewed "stands, with stated limits". The mechanism (burner,
blower, warm air; stand or specimen) is still not known.

What follows: the hour matters less than the heating, and the shutter time does not matter to it at
all. A stack shot at midday with the heating held off should be as still as tonight's.
[C8](2026-12-image-quality-frontier/capture.md#c8-more-light-the-flash-and-holds-for-what-disturbs-the-stand)
specifies holds for this, built for any set-up: the owner's heating is the first, entered as a command
of the owner's own, and a line to tick by hand is the route for a rig with no automation.

### 8.2 The lamp: steady when settled, unsettled twice

0.10 to 0.3 % rms between frames when settled. Unsettled twice on the night: 1 to 2.6 % rms from at
least 01:46 to 03:19, beginning before any off-on cycle and ending within three minutes, cause not
established; and 1.7 % rms, with steps to 6 %, for less than 7.5 minutes straight after an off-on cycle
of 1.8 minutes. With the lamp then left on it read 0.24, 0.18, 0.13 and 0.12 % at 7.5, 25, 40 and 60
minutes. The December stacks, which managed power lit from cold, wander 0.26 to 0.31 %, so lighting
from cold does not by itself bring an episode like the first. MEASURED; the review marks "the wander
follows switch-on" as overstated and this plan no longer says it.
[C5](2026-12-image-quality-frontier/capture.md#c5-the-lamp-report-its-steadiness-and-keep-the-short-rungs-off-its-ripple)
measures the lamp's steadiness before a stack and names the one series that would settle the cause. It
sets no rule for how the lamp is powered (the owner's decision).

### 8.3 Focus returns, the picture does not quite

The lens returns to a commanded position within about one unit (sd 0.76 over eight visits). After an
excursion of 2000 units it comes back 1.3 to 1.9 units short and the image stays shifted by 1.4 to
1.8 px. The first three groups after a 33,000-unit move hold 3 to 9 % less B2 signal than the groups
that follow: about 45 s of settling. Breathing is 0.045 px per unit at 1050 px off centre. MEASURED
(`rig/focusrep_an.py`, `rig/furnace_an.py`). Consequence for procedures: approach the first plane of a
stack from the stack's own direction and wait 45 s after any long move before a frame that matters (a
calibration pair, the first plane). The host already refuses a run whose positions reverse.

### 8.4 The disk bounds the depth

Tonight's subject is 340 planes deep at a step of 20: about 65 GB as stored, more than the capture disk
has free. The host's admission rule refused a 121-plane stack that needed 23 GB with 59 GB free
([C6](2026-12-image-quality-frontier/capture.md#c6-storage-admission-that-matches-what-is-stored)).
A whole-depth stack of a subject like this needs the calibrated compaction run first, or another disk.

### 8.5 X1. A lost graphics device must not cost a render

**What the owner will see.** A render that is interrupted by the graphics driver says so within
seconds and finishes on a second attempt, instead of hanging for six minutes and leaving nothing.

**Evidence.** MEASURED once tonight: the first render of the product stack died with "Parent device is
lost" (Windows logged `nvlddmkm` event 153; another process of this round had filled the card to 30.2
of 32.6 GB). A worker thread panicked inside `Device::poll`, the process hung, and it exited with
3221226505 after 379.6 s with no picture (`C:\strehl-scratch\frontier\rig\product-device-lost.log`, kept
in the record as `rig/product-device-lost.log`). The same stack rendered in 42.2 s once the card was
free. VERIFIED by search: no device-lost callback and no uncaptured-error handler is registered anywhere
under `crates/` (`strehl-gpu` uses wgpu 30).

**Specification.**

1. In `strehl-gpu`, at device creation, register wgpu's device-lost callback and its uncaptured-error
   handler (names to be checked against wgpu 30). Both set one atomic flag, record the reason, and wake
   every thread waiting on the device.
2. Every blocking wait on the device in the fold (polls, buffer maps, submissions awaited) checks the
   flag and returns a `GpuLost` error. No path may panic on a lost device.
3. On `GpuLost` the render stops within 5 s and releases its buffers. Policy
   `STREHL_GPU_LOST = retry | cpu | fail`, default `retry`: wait 10 s, create a fresh device, and run
   the interrupted pass again from its start (passes are deterministic; journals and the solved warp
   map are on disk and are reused). A second loss in the same render: finish on the CPU fold and say so
   in the banner, or with `fail` stop with a message that names the cause.
4. Before a GPU fold starts, read the adapter's memory budget and current use where the backend
   reports them and compare with the fold's own estimate; when it does not fit, say which and wait up
   to a stated time before falling back.
5. The desktop shows the failure as a message with a Retry button. It never shows a stalled progress
   bar: a render with no progress event for 60 s is reported as stalled.

**Acceptance.** A test destroys the device in the middle of a fold: the render ends within 5 s with
`GpuLost`; with `retry` the master's SHA-256 equals an undisturbed render's; no process is left behind.
With the card filled by another process before the fold starts, step 4 reports it. **Cost.** None when
nothing is lost. **Risks.** A retry that loses the device again for the same reason (the second-loss
rule). **Falsified by.** Nothing: it is error handling.

### 8.6 Captures still owed (a later night; none is a blocker)

| For | Capture | Why |
| --- | --- | --- |
| R2 | A transfer ladder on plain matte paper at closest focus: f/5.6, f/7.1, f/8, f/11, four-shot, equal level, 40 planes of 8 units centred on each arm's own best focus, the first arm repeated last | separates the lens's share of the transfer loss from the subject's (glints under-fill wider pupils) |
| R1, R2 | The same ladder near focus 22,600 | the second anchor of N_eff / N and how aberrated f/5.6 and f/7.1 are at mid focus |
| R3 | A clean slanted edge (a backlit razor blade, about 5 degrees to the rows) in the ladder's frame | the overshoot threshold and an absolute transfer |
| P4, C1 | Two series of 3.2 s groups stepping 20 units, the settle time after the focus move as today and 2 s longer, twenty groups each | whether the focus move adds to the first shot's displacement (member 2 sits 0.30 photosite off in focus stacks, 0.17 to 0.25 in repeat series) |
| C8 | Twenty minutes alternating a 0.4 s ISO 800 group with a 3.2 s ISO 100 group, begun three minutes after any long focus move, the heater scheduled so the furnace starts and stops twice | separates the furnace's state from the passing of time, and gives the shutter dependence in one run (2026-12-11: shot on 2026-12-10 as the `C-hold` series, with one furnace start and one stop; section 8.1) |
| F2, F4 | A product stack of a hairy subject at the normal step, and again at twice the shutter and twice the step | the exposure rule against density on real two-layer areas |
| C5 (optional; for the owner's choice of hardware) | One series of single RAWs of the defocused field, 0.4 s every 2 s for 40 minutes, through three scheduled off-on cycles (off for 10 s, 2 minutes, 20 minutes), the plug's power written beside each frame | the length of the lamp's transient against the off time, and whether the plug's power follows the level (the supply) or not (the lamp) |
| P5 | Twelve capped darks at ISO 100 on another day, camera cold | whether a stored dark map keeps from day to day (tonight's 04:30 set is kept for the comparison) |
| veil.md V-1 | The lamp's surround masked against unmasked | the only stray-light question left open |
| R4 | With the 2x converter off, one aperture pair at one position (only if the owner wants to change the set-up) | whether the outer-zone loss belongs to the converter |

**What is kept from tonight, and what is deleted.** 205 GB of RAWs were shot for this round. 153 GB are
deleted at its end. 52 GB are kept in `C:\strehl-scratch\frontier\caps`, because the first acceptance
tests of P4, C1, F2 and P5 run on them and a still night with the furnace off costs a night to repeat:
the 1 s dense stack (four folders, 20 GB) and the 3.2 s dense stack of the same span (two folders,
11 GB), which are the equal-time pair; the thirty 3.2 s repeat groups (6 GB); the 2 s product stack of
the head (13 GB); the dark set of 04:30, the ISO 100 flats and the bracket (3 GB). The folder names and
what each is are in [rig.md](../../experiments/frontier-2026-12-10/rig.md). They are the round's own
test captures, not library stacks, and the owner can delete the folder at any time. Everything else can
be shot again with `experiments/frontier-2026-12-10/rig/fr.py`; rig.md lists the commands and settings.

The four product stacks of the night, for the record (52 groups each, heater off):

| Stack | Captured | Refused by the gate | Of those: member past half a photosite / misregistered / local / offsets unmeasurable | Folded as one shot | Members' residual in y from the RAWs, rms (2 / 3 / 4) | Groups with a member past half a photosite, from the RAWs |
| --- | --- | --- | --- | --- | --- | --- |
| f/8, 2 s | 03:48 | 22 | 15 / 4 / 2 / 1 | 0 | 0.30 / 0.43 / 0.41 | 29 % |
| f/7.1, 1.6 s | 04:17 | 36 | 14 unmeasurable; the rest not tallied by kind | 11 | 0.24 / 0.34 / 0.37 | 25 % |
| f/8, 2 s again | 05:34 | 16 | 11 / 5 / 0 / 0 | 0 | 0.21 / 0.29 / 0.31 | 15 % |
| f/8, 1 s | 05:47 | 15 | 2 / 2 / 0 / 11 | 7 | 0.13 / 0.24 / 0.24 | 2 % |

The count of refusals follows how much the stand moved in that quarter of an hour and how dim the
groups are, not the aperture (MEASURED; the gate's verdicts from the engine's logs, the positions from
`rig/memberstack.py`).

## 9. Refuted, or not worth building, with the number

Each line names an idea that was live at the start of this round (some of them the root's own
hypotheses), the measurement that closed it, and what would reopen it. They are listed so that a later
round does not spend a night on them again.

### 9.1 Hypotheses of this round that the evidence refuted

| Idea | What was measured | Record |
| --- | --- | --- |
| **A veil of stray light lies over the dark body** and a subtraction would deepen it (5 to 20 % was the guess). | Refused on size. The lens's tail beside a sharp edge is at or under diffraction from 5 px out (one subject, f/5.6). A smooth light of 0.2 to 0.3 % of the frame's mean lies on the ground (0.4 to 0.5 % near the subject). On the old scarab it is under the velvet's own light; on tonight's frame-filling scarab it is most of the ground's light and scene-coloured, cause not separated (MEASURED by the reviewer, not independently checked). The subject's black point is open; a black trap in the frame would settle it. Withdrawn: "the ground's light is the velvet's own" as a general statement. | veil.md 1; review.md claim 11 |
| **The sensor's two halves differ by a step** (the long-base record's 2.7 %). | 30 pairs of flat frames agree left against right to 2e-4; under 0.04 % in gain and 0.03 DN in offset at ISO 100. The earlier figure was scene motion. MEASURED. | exposure.md 1, veil.md 2.3 |
| **ISO 320 turns on the low-noise conversion gain**, so 1 s at ISO 320 is a free stop. | Read noise from darks (rms over sites): 3.3 e- at ISO 100, 3.0 at 320, 1.4 at 400, 1.3 at 800. The switch is between ISO 320 and 400. ISO 125 to 320 have base ISO's noise and less headroom. MEASURED. (The root's first table said 2.6 and 0.96 e- from a statistic that is quantised on integer data; withdrawn.) | exposure.md 1 |
| **In-focus photons do not depend on the aperture**, so stopping down costs only time. | DERIVED by the fusion lane: the depth of field of coarse detail grows with the f-number, so the planes that hold a detail scale with it. What holds is that the information at a frequency is proportional to exposure time over the focus step. | fusion.md 1.2 |
| **The election reads about two planes however many there are**, so denser planes return little under today's fold. | Each halving of the step buys the election 1.5 to 1.85 times in signal-to-noise power from 48 units down to 6 (a matched estimate 1.5 to 1.95 times). The election's loss is a constant factor of about two at every density. MEASURED by decimation on two subjects. | fusion.md 3.7 |
| **Row noise and hot photosites reach the picture.** | Rows: 0.12-0.16 DN a row, a tenth of pixel noise, and nothing survives into the master. Steady hot sites: 43 over 20 DN in 60 million at ISO 100. Dark signal at 3.2 s: +0.15 to +0.45 DN. MEASURED. (The swinging sites are a different population: P2.) | veil.md 2.2, 2.4 |
| **The lamp's wander draws tone bands along depth in the master** (each region carrying its plane's level). | Plane levels planted and removed in the real engine: a 5 % brighter plane raises the cells it is in focus on by 0.4 % and every other cell by 0.06 %; a 2 % rms wander moved the butterfly's master by 0.77 % rms, a quarter of an 8-bit code, and tonight's own dense chunk by 0.07 %. The fold's coarse bands average over many planes. MEASURED. It is not the cause of the audit's fold seams either. | photometric.md 6, 7 |
| **The lamp's wander follows switching it on** (the root's second reading; the first was an appliance on the same circuit). | Neither is shown. The same 25 minutes after a switch-on read 1.9 % once and 0.18 % once; the long episode began before any off-on cycle; stacks lit from cold in December wander 0.3 %. One episode is tied to a re-light, the other is unexplained. MEASURED; the review's verdict. | exposure.md 1; review.md claim 5 |
| **People moving about the house blur the long exposures**, and a longer exposure is blurred more. | With the house asleep, the furnace alone reproduces the whole loss: 0.977 / 0.910 of B1 / B2 signal power at 3.2 s and 0.972 / 0.886 at 1 s. With it off the power kept is nearly flat in shutter time up to 4 s. MEASURED, two furnace starts. | exposure.md 2c, 2d |
| **The gate refuses good groups** on product stacks (the reading of the first repeat series), and **assembling every group from measured positions as the engine does it today** would lift fine detail. | On the 2 s product stack the RAWs agree with the gate: of 15 groups refused for parity, 11 have a member past half a photosite and 4 sit at 0.44 to 0.48. The gate fails on dim groups instead (65 of 121 "unmeasurable" at 1 s, all placed from the RAWs). And the existing measured-positions arm reads worse than the default (1.87 to 2.54 against 1.38 to 1.93 times the noise from 0.15 to 0.30 cycles/px). What P4 proposes is a different estimator. MEASURED. (2026-12-11: the first half is refuted only in part. The gate's witness reads a pair's shift 1.28 to 1.32 times too high, by a factor that depends on content, and refuses 4 of 52 groups on the product stack for that reason alone; section 14.) | exposure.md 5; fusion.md 3.9 |
| **The fold wastes half the planes' worth in every band**, and the three largest gains multiply to five to nine times less noise. | Only the finest band's factor of two stands. In B1 and B2 the half-stack score read the difference between plane sets (sensor noise is 3.5 % and 9 % of it), and a planted stack returns the same ratios with the noise removed. The product is withdrawn. The review's verdict. | review.md claim 1 |
| **A target tied to the aperture gives the same sharpness at a third of the fine grain.** | Design arithmetic on a deleted dump, scored up to 0.30 cycles/px only, with a ring four times today's; the item's own ring bound rejects the designs. Withdrawn as a claim; R3 measures first. | review.md claim 6 |
| **Placing the body's median by a default rule** makes a lit specimen on a black ground. | The gain is what the Exposure control gives. The rule would darken tonight's scarab by 2.3 stops, and lifted, the ground beside the silhouette reads 15.9 codes: the grey ground refused before. No Body control is built (section 10). | review.md claim 9 |
| **The group overhead is 4.0 to 4.7 s**, so one second costs 57 % of its time. | From the host's journals a four-shot group costs 4 T + 3.1 s. The first figure came from whole-run wall times, start-up included. MEASURED. | exposure.md 3 |
| **A through-focus width from 256 px tiles tells the depth of field** on this subject. | The surface slopes 1.3 focus units a photosite; a 256 px tile spans 330 units of depth and the "width" it reads (5482 units) is the tile's, not the optics'. Not used. | rig.md |
| **`auto - cross` of a member's two green lattices is the noise of a plane.** | It rises 1.9-fold (B1) to 19-fold (B2) at a tile's in-focus planes and made an equal-light control read 1.07 / 1.38 / 1.35. It holds scene content the lattices do not share. Usable on defocused planes only. MEASURED. | exposure.md 4 |
| **f/7.1 is the better aperture at close focus** because it puts more fine detail on the sensor. | It does (1.16 to 1.80 times f/8's contrast power from 0.27 to 0.33 cycles/px), and the finished picture is softer: today's restoration models f/7.1's system as 1.19 times f/8's where it measures 0.92, and the gate refused 36 of 52 groups. MEASURED on a pair of product stacks. Reopen after R1 to R3. | optics.md 3.3, 3.6 |

### 9.2 Not to build

- **Veil subtraction, glint-skirt subtraction, black correction, row correction from the ground, a halves
  correction, hot-site repair.** Each with its number in veil.md, "Not to build". The largest of them is
  under 2 % of the darkest third of a subject.
- **A sharper gather kernel of the same family (Keys a = -1), Lanczos-3, exact Fourier resampling.** Keys
  -1 is first order, over-boosts B2 by 7 to 11 % at half phase and notches glints on unclipped data
  (271 to 936 notches against 0); two earlier rounds stopped it and this round found why. A sinc rings
  across the frame from glints 30 times the pin. The replacement is P3. (resample.md, "The candidates")
- **Phase-aware gains on Catmull-Rom.** Measured no better than Catmull-Rom itself on the plant (B3
  fidelity 0.22-0.66 against 0.30-0.76). A scalar per band cannot flatten a slope inside the band.
- **Accumulation without interpolation** (kernel regression across frames). A focus stack has about 1.2
  sharp planes per coefficient; with one contributing frame a splat is a worse interpolator. It returns
  only with burst capture of one plane. (Inside one four-shot group the case is different: four
  lattices at known positions determine a band-limited picture exactly. That is P4.)
- **A finer working lattice for the fold.** It would remove the gather's pattern completely, at 2 to
  2.25 times the fold's pixels, memory and time. Not while P3 gets most of the uniformity for a few per
  cent; worth a second look together with F2, which blends more planes.
- **A placement field finer than the global fit.** Closed by the fix round of 2026-12-09 at under 0.5 %
  of B2. (Placement of the four shots inside a group is a different matter: P4.)
- **Fusion in the frequency domain, or weights per frequency ring.** Ring weights read 0.49 / 0.55 / 0.46
  of the election's noise against 0.49 / 0.54 / 0.47 for weights per band (MEASURED, fusion.md 3.4). A
  per-band matched fold followed by the existing restoration is the joint estimator to within these
  numbers.
- **`STREHL_FUSION=depth` as it stands.** Its noise gain is real (0.39 to 0.55 of the fold) and so are
  its faults, reproduced in the prototype of its rule: amplitude 0.77 to 0.81, glint peaks up 14 to
  17 %, two-layer detail down to 0.82, a dark lift. F1 and F2 are what a correct version does
  differently (fusion.md 4, answer 4).
- **Each colour's own election.** Biased, and 1.8 to 2.7 times the B3 noise power (MEASURED on the
  emulation, colour-focus.md). **Restoring red's defocus in the restoration** instead of fetching red
  from its own planes costs 1.5 times red's noise power for the same B2 amplitude, and the planes that
  hold the signal are in the stack. F3 fetches them.
- **A free-form least-noise restoration response** (a quadratic programme over the radial response).
  Its optimum buys "sharpness" where noise is cheapest: it lifts 0.05 to 0.15 cycles/px to 1 and gives
  up the fine detail (line spread 2.68 px against 2.42). The answer is set by the sharpness functional,
  which is a perceptual choice. R3 keeps a one-parameter family with a physical meaning (optics.md 4.4).
- **Third-stop apertures in the calibration's aperture comparison, now.** Its tie rule would choose
  f/7.1 over f/8, and with today's restoration that is the softer picture (optics.md O4).
- **Dither, a larger Adaptive lattice, Lanczos or Mitchell reduction in scene-linear light, a reduced
  gain map.** Tried or weighed by the rendering lane and not proposed (rendering.md, "Not proposed").
- **Sixteen-shot pixel shift at close focus.** The camera takes it over PTP (survey of 2026-11-28) and
  nobody has measured a stack with it. DERIVED from the optics lane's cutoffs: at closest focus the
  optics end at 0.38 cycles/px at f/8 and 0.43 at f/7.1, below the four-shot Nyquist of 0.5, so a
  half-pitch lattice would sample nothing new and cost four times the frames. It stays open only where
  the cutoff passes 0.5 cycles/px (f/5.6 at closest focus reaches 0.54 on paper but is aberrated there;
  lower magnifications were not measured this round).
- **A learned restoration stage trained on the stack's own halves (D9).** Tried, with controls, and not
  proposed. A 169 000-weight bias-free network trained by Noise2Noise on a stack's own odd and even
  half-stack masters removes, at unchanged detail (signal kept at least 0.997), 23 % of the noise power
  above 0.30 cycles/px on the butterfly at f/8 and 35 % on the scarab at f/5.6; a classical two-stage
  DCT removes 8 % and 21 %; no linear filter more than 2 %. MEASURED on held-out blocks. Why not: the two
  halves are different pictures on 15 % of subject pixels (glints, the election), which hold 93 to 98 %
  of the half-difference energy; the noise it works on is 1.0 to 1.4 % rms contrast in the full stack
  and at native scale its output cannot be told from its input; and after a matched fold (F2) an
  estimated 0.6 to 1.5 dB remains for it (DERIVED, UNVERIFIED). Reopen after F2 ships if dark-tone grain
  is then still the complaint. The specification is kept in learned.md and summarised as
  [D9](2026-12-image-quality-frontier/finish.md).

### 9.3 Looked for and not found (census of ten default renders)

Noise or chroma noise in dark tones as a visible defect (what reads as noise at 100 % is scene), seams
on smooth cuticle, softening of a lone hair, banding in the 16-bit file, the four-shot zipper. The
audit's "ghost layer" at the butterfly's wing tear is real displaced scales. (census.md 3.8)

## 10. Decisions: made on 2026-12-10, and still the owner's

### Decided on 2026-12-10

The owner answered four of the decisions this plan first listed as open. The items are rewritten to the
answers.

1. **Lamp on for the session (C5): not built.** Shooting stack after stack is not a use to design for,
   and a user who does work that way can already switch Manage power off and leave the lamp on. Nothing
   about how the lamp is powered is codified or enforced. C5 keeps the steadiness check and the rung
   rule.
2. **Holding the heating off during a capture (C8): wanted, built generically.** Not for this house but
   for arbitrary set-ups. C8 now specifies holds: named by the user, reached by a command, by a plug the
   host already drives or by hand, capped, released by a watchdog, and measured on the rig before they
   are trusted.
3. **The exposure rule's default (C1): as recommended.** Built behind its switch now; the default only
   after P4's work on the gate and a rendered equal-time pair on the owner's rig.
4. **The Body control (D2): left to the round, and not built.** It gives what the Exposure control
   already gives, its suggested level has the wrong sign on some subjects, and it greys the ground
   beside the silhouette. D2 keeps the roll-off and the black ground under a lift, both of which serve
   the Exposure control. It is reopened only if the owner finds Exposure raised by hand on most dark
   subjects.

5. **Every other recommendation in this section: accepted** ("yes, go with your reco"). The lists
   below are therefore decisions, and each says "Accepted" where it said "Recommendation". Some still
   end in the owner's eye on crops, because the recommendation was to judge there: R3's ring bound, its
   two pictures, what Natural means and today's grit; the roll-off's knee and cores; F3 on coloured
   subjects. D4 Relief waits for the owner's wish. P3's cost is accepted or not when its engine numbers
   exist (rule 51). Two need the owner's hands when their step comes: the transfer ladder's matte
   target and edge (step 6 of section 7) and the chart frame (D8).

Nothing in the plan waits on a further answer before work can start.

### Capture, the room and this round

1. **A regulated lamp supply or a flash (C5, C8).** Whether the lamp's long unsettled episode is the
   supply's or the lamp's is not known; C5's forty-minute series says which. A flash removes wander and
   motion inside an exposure together and is worth about a factor three in speed; it does not remove
   the movement between the shots of a group. Accepted: the series first; the flash decision
   stays with the owner's earlier research.
2. **Disk (C6).** A whole-depth stack of tonight's subject is about 65 GB as stored. Accepted:
   run the calibrated compaction on older stacks before a subject this deep, or capture to another disk.
3. **Tonight's test captures.** 205 GB were shot. 153 GB are deleted. 52 GB are kept on C: (not on the
   capture disk) because P4's, C1's and F2's first acceptance tests run on them (section 8.6). If the
   owner would rather have the space, the folder can go; the tests then need a still night to reshoot.
4. **The plan's marks.** The capture host's start and end marks were unset when the round began and are
   now at 55760 and 56780 (the head slab of the product stacks); the driver found no command that
   unsets them. Every other setting was restored as found.

### Before the fold

1. **P2 part 2, the noisy-site map: build it or leave it.** It needs twelve lamp-off RAWs per ISO from
   the Setup page (by hand: a lens cap) and its defect is hidden by the ground key at the default tone.
   Accepted: leave it until F2, or the owner's own lifts, show the trails; build part 1 first.
2. **P3's cost.** Up to +3 % (GPU) and +5 % (CPU fold) of later-render time and 241 MB more device
   memory, for a gain that measures but does not show at a glance. Rule 51 asks the owner to accept
   overhead beyond the irreducible work. Accepted: build it as a default-off arm and decide on arm
   A1's engine numbers.
3. **P1 on by default once its controls pass.** The lane's plan is `off` until reviewed, then `wander`.
   Accepted: yes; it costs nothing at render time and off stays byte-identical.

### The fold

- **F2 is a quality item, not a capture-time item.** The earlier offer (half the planes for the same
  noise) rested on noise figures between two estimates and is withdrawn with them. Accepted:
  judge F2 on the planted-truth acceptance and on native crops, at the same capture.
- **The depth file's layout.** `.depth.tif` gains five pages (second layer, uncertainties, flags);
  pages 0 and 1 stay as today. Accepted: accept.
- **F4's kept crops.** F4 wants about 360 MB of unaligned u16 CFA crops of candidate tiles kept
  through the frame loop, which touches "never materialise an aligned-frame volume". Accepted:
  allow it (unaligned storage, gathered at the consumer), or have the tile pass decode again and
  accept the time.
- **F3's capture extension.** 4 to 5 more planes at closest focus (+14 % capture time), 2 near 56,500.
  Accepted: on, where the subject and not the ground occupies the near end.
- **F3 at all on coloured subjects.** After the colour finish the green scarab gains 3 to 6 % in one
  band (emulation). Accepted: build the plain shift for neutral detail at closest focus and
  let the threshold and the owner's eye decide elsewhere.
- **F5 at all.** Accepted: do not build until F4 is accepted and a veil is still seen.

### Restoration

- **The ring bound (R3).** 1.5 % as the lane wrote it gives a softer picture than today's at safe
  (about g 0.85) and makes crisp equal to safe; about 3.5 % admits the predicted designs and a deeper
  dark ring beside glints. Accepted: decide on crops from the design check (R3 step 1), not on
  the number.
- **What "safe" promises (R3).** If the picture keeps gain past the cutoff and the leak cannot be
  removed, a noise budget of 1.7 cannot be met at closest focus. Accepted: find the leak's cause
  first; move the budget only if it cannot be removed.
- **Natural changes meaning (R3).** From the 0.70 px Gaussian to "what a perfect lens of this aperture
  gives". At mid focus that is softer than today's Natural (0.59 / 0.39 against 0.68 / 0.42 at 0.2 /
  0.3 cycles/px). Accepted: accept for the new target only, behind its switch; judge on crops.
- **Losing today's grit (R3).** The design gives up the 0.32-0.36 cycles/px band that today's filter
  lifts at signal-to-noise 6 to 1. Accepted: the owner's side-by-side crops at matched noise
  decide; it is the item's stated falsifier.
- **A transfer ladder session (R1, R2, R4).** A flat matte target without glints (plain paper, unglazed
  ceramic or a toner-printed noise pattern, all UNTESTED), 6-15 minutes per lens state, at closest
  focus and at one mid focus position; a clean slanted edge in the same frame for R3's edge threshold.
  Accepted: yes, before any engine work on R1 to R3.
- **Aperture (C4).** f/8 stays; do not offer f/7.1 to the calibration yet. Accepted as stated.
- **The converter.** One aperture pair with the 2x converter off would show whether the outer-zone loss
  is the converter's. Only if the owner is willing to change the set-up; not needed for R1 to R3.

### Finish

1. **D1 on an unkeyed ground.** The fix turns a few black noise pixels on a ground without a key into
   faint colour (about 17 per million over 4 codes, mean unmoved, one picture). Accepted: accept
   it; the keyed ground is untouched, and a level ramp is specified as an arm if the owner sees them.
2. **D2's knee and cores going to white.** The roll-off's knee: 0.8 of the headroom (today's, so a
   photograph that is not lifted changes least) or 0.5 (the prototype's, more room for glints under a
   lift). Accepted: 0.8 as the default with the Highlights control beside it; judge both on the
   glint crops, lifted and not lifted.
3. **D4 Relief.** Taste; off by default; build only if the owner wants it after seeing the roll-off.
4. **D8 the chart frame.** One frame by hand with a grey card and a 24-patch chart, with the lamp
   measured steady first (C5). Accepted: do it; it also decides whether the blade's blue cast is
   real.
5. **D9.** Nothing to decide now; accepted: not to build.

## 11. What is open

The largest unknowns, in the order in which they would change the plan. The full list, stage by stage,
with the places where two records disagree, is in
[open-points.md](2026-12-image-quality-frontier/open-points.md).

1. **Nothing of F1 to F5, P3, P4's exact assembly or R1 to R3 has run in the engine** (2026-12-11:
   P4's exact assembly now has; item 2). The fold's
   factor of two in the finest band was measured by Python prototypes on the engine's own planes: a
   full-resolution green on a plain pyramid, where the engine fuses twelve half-resolution site planes
   with one luma weight. The cheapest engine arm (a softer exponent on the fine levels only) is the
   first thing to build for F2, because it tests the claim with almost no new code.
2. **The four shots of a group (P4).** The positions and the bound are measured and derived; the
   estimator is not proven. Its Python prototype passes on planted data and on the 19 real pairs where
   its inputs were sane, and reads tens of times the noise on the others, where the nominal arm reads
   1.1 to 2.7; that failure has to be run down first. The error two well-assembled engine planes still
   carry above 0.2 cycles/px is ARGUED to be the cubic pull at the assembly (P3 inside the group), from
   its size, its rise with frequency and a Python assembly that does not show it; not tested in the
   engine. And nothing here says what the stiffer frame will change.
   (2026-12-11: the failure was run down, it was the prototype's score; the exact assembly now runs in
   the engine behind its switch and is not a default before a change to the restoration. Section 14.)
3. **R3's three aims cannot all hold at close focus:** today's sharpness, the noise budget, and a
   ring that is safe beside glints forty times the body. The item starts with one experiment on an
   unrestored master and then needs the owner's choice between two pictures.
4. **Two layers at scale.** F4 and F2's two-layer solve rest on three crops of one stack and two
   tiles. On 51 to 81 % of the pixels counted as two-layered the master follows neither layer, and what
   it shows there is not known.
5. **Red and blue.** Every fold and restoration measurement of this round is green. F3's offsets are
   measured at four focus distances with nothing between 23,000 and 56,000.
6. **One lens, one camera, one stand, one night.** The cutoffs, the lens transfer, the furnace, the
   lamp and the cadence are this rig's. The methods transfer; the numbers go into profiles, and the
   calibration items (C2, C3, C5, R1, R2) exist so that they are measured, not assumed.
7. **The owner's eye.** D2's knee and cores, R3's "Natural", and whether today's grit above
   0.3 cycles/px is missed when it is gone are choices to be made on side-by-side crops, not by a
   number.

## 12. Carrying on from here

- The record of the round is
  [experiments/frontier-2026-12-10/](../../experiments/frontier-2026-12-10/README.md): one Markdown file
  per line of inquiry, each naming its scripts, commands and results.
  [rig.md](../../experiments/frontier-2026-12-10/rig.md) has the night's timeline and the command for
  every capture; [review.md](../../experiments/frontier-2026-12-10/review.md) is the independent review.
- Pictures the specifications cite by name are in `experiments/frontier-2026-12-10/pictures/`, one
  folder per line of inquiry. The lanes' other pictures were not kept.
- The rig driver used all night is `experiments/frontier-2026-12-10/rig/fr.py` (survey, repeat, dense,
  product, darks, lamp series, heater, restore, safe). It talks to the capture host and never to the
  desktop.
- Milestone rows for this round are in `docs/agents/milestone-ledger.md` under "Frontier research of
  2026-12-10". Allocate new rows there before building any item.

### The hand-off for implementation (owner, 2026-12-10)

- **Scope of the first hand-off.** Steps 0 to 2 of section 7, then a review: the three bug fixes (D1,
  C6, X1); the capture-side items (C3, C5, C8, C2, and C1 behind its switch); the four-shot work (P4,
  with P6's site map and noise model). This is the round's recommendation; the owner answered "yep" to
  it and named no other scope. P4 starts by running down its prototype's failure on real groups (its
  specification, step 8) before any engine work.
- **Access.** Asked whether the implementer may use the rig, the lamp and the heater at night as the
  round did, the owner answered "full access". Asked about installing the desktop build and deploying
  the capture host once acceptance passes: "full permission to update install w/e on the computer and
  rig". Both were given on 2026-12-10 for this implementation. A later session confirms with the owner
  that they still stand before acting on them.
- **What the access does not change.** Capture corpora stay read-only. Nothing is timed while the owner
  uses the machine. Rig captures run late, when the household is asleep (the owner's standing
  preference), and the furnace finding of section 8.1 is the reason they are better then. The heater,
  the camera and the lamp are left as found, and the restore is a script on the machine, not a step
  the session has to remember: the session that drove this round stopped for two and a half hours on
  a usage limit, and the camera and lamp stayed on until it resumed. The owner's running Strehl window
  is never closed. Rule 51 applies before anything becomes a default.
- **Keep the captures.** `C:\strehl-scratch\frontier\caps` (52 GB) holds the stacks the acceptance
  tests of P4, C1 and F2 run on. It is not deleted until those are accepted.
- **The stage.** The green scarab of the round is on the stage at close focus (about 56,500). The
  owner says when it is swapped. The capture host's marks stand at 55760 and 56780.
- **Still to come from the owner, later:** crops to judge (the roll-off's knee, R3's two pictures); a
  sheet of matte paper and a razor edge on the stage for the transfer ladder (step 6); a grey card
  and a colour chart for one frame (D8, optional).

## 13. What the independent review changed

A reviewer that took no part in any line of inquiry challenged the eleven headline claims: the
estimator, the reference, the arm, the null and the defaults behind each, with re-runs where the data
was still on disk ([review.md](../../experiments/frontier-2026-12-10/review.md)). Its own measurements
are author-run too and are labelled as the reviewer's wherever this plan uses them. The table gives its
verdict and what this plan did about it. The four-shot measurements of section 8.6 and item P4, and the
engine-rendered pair, were made after or beside the review and are not reviewed.

| # | Claim as the round first made it | Verdict | What changed here |
| --- | --- | --- | --- |
| 1 | The fold wastes half the planes' worth | Overstated. Stands with a caveat in the finest band only | F2 confined to the finest band and to noise-limited detail; accepted against a planted truth, because the lane's score cannot see bias; "five to nine times" withdrawn (1.2) |
| 2 | A 3.2 s stack holds 1.2 to 1.4 times a 1 s stack at equal capture time | The cadence and the contrast per plane stand; "1.2 to 1.4" is overstated as a gain in the picture | C1 states light per capture second, where it shows, and that the time comes back only where the step can widen; the alias band is dropped from every triple |
| 3 | The furnace is the disturbance | Stands with a caveat | 8.1 carries both starts, the choice of reference, and what is not separated; the settling series is owed |
| 4 | Sensor: gain switch at ISO 400, read noise, dark pattern | Stands; the dark pattern is the same shape but 15 % larger | P5's map takes a fitted scale; the reviewer's finding of filled blue rows became P6 after an independent check |
| 5 | The lamp's wander follows switch-on | The figures stand; the cause is overstated; "managed power puts every stack inside the unstable period" is not supported | C5 measures steadiness, assumes no warm-up time and sets no power rule; the claim is in the refuted list |
| 6 | The same sharpness at a third of the fine grain | The defect stands (cutoff about 10 % high, rise 5.5, inert Detail); the saving is overstated; R3 as specified not supported | R3 rewritten: one settling experiment first, then two pictures for the owner to choose between |
| 7 | Red at its own focus returns x1.11 to 1.27 | The offset and the loss stand on neutral targets; the gain is overstated on a coloured subject | F3 builds the shift with an end rule first, states x1.03 to 1.06 on the scarab, and drops the fringe measure as an acceptance on coloured subjects |
| 8 | Black holes, one-line fix | The defect stands; the fix needs more | D1 is four edits, tested with the gamut knee at identity and on an unkeyed ground |
| 9 | Place the body, not the glints | Overstated | No Body control is built (the owner left the choice to the round); D2 keeps the roll-off and a ground that stays black under a lift |
| 10 | The gather's 14 % pattern; O-MOMS removes most of it | Stands with a caveat; "four fifths averaged out" is two thirds | P3 states the prediction as a prediction |
| 11 | No veil; the ground's light is the velvet's own | The size stands; the cause is not supported in general | The refusal of veil work rests on size; the subject's black point is listed as open |

The review's five least trusted statements were the fold's B1 and B2 figures, the restoration's saving,
the lamp's cause, the body default and the velvet. None of them is asserted in this plan any longer.

Not reviewed: fusion.md 3.6, 3.9 and 5.10; the engine pair; the member positions and the exact-assembly
bound and prototype (P4); the depth-edge study (F4); the learned lane; most of rendering.md beyond the
body rule; the aperture comparison (C4); P6's independent check. No reviewer judged a picture by eye
beyond one crop. The owner's decisions of 2026-12-10 came after the review: C8's holds and D2 as it now
stands are written to those decisions and have not been reviewed either.

## 14. Corrections from the implementation of steps 0 to 2

Added on 2026-12-11. Steps 0 to 2 of section 7 were built behind switches by about fifteen lanes, each
followed by an independent review. The reviews found figures of this round, and lines of its
specifications, that are wrong. Each row says what was said, what is true, the review that established
it, and whether it changes the rank or the wording of an item. The records and reviews are in
[experiments/frontier-impl-2026-12-10/](../../experiments/frontier-impl-2026-12-10/README.md) (record
`<lane>.md`, review `reviews/<lane>.md`); the paths below are relative to it. The places each row
touches in this plan, the specifications and the research record carry a dated note. The lane that
wrote this section lists every change in `docs.md` there. Since 2026-12-11 07:38 the records are on
main. (Updated at the end of 2026-12-11: after the rig re-test passed, the code too is on main,
8eb96da28, and that build is installed; day 2's corrections are in section 14.3.)

| # | What was said | What is true | Where it was established | Rank or wording |
| --- | --- | --- | --- | --- |
| 1 | The furnace's loss "fits one Gaussian blur of 0.23 to 0.24 px" (8.1; C3) | **0.25 px** (0.251) once the detail that folds into the two green lattices is modelled; it keeps 0.900 of the fold-free B2 spectrum, against the lattice ratio's 0.910 (MEASURED) | `c3c2.md`, "What this changes in the research round's numbers"; checked in `reviews/c3c2.md`, second review, question 6 | Wording only |
| 2 | One stillness reading is good to +-0.002 ("the same shutter against itself reads 1.000 +- 0.002"; C3, exposure.md 2c) | Those were standard errors of a mean of six groups. **One probe carries about +-0.025 in B2** (at least +-0.007 / +-0.024 in B1 / B2) and resolves a blur from zero only from about 0.18 px (MEASURED on the furnace series' 29 pairs) | `c3c2.md`, "Rework after review", finding 4; `reviews/c3c2.md`, finding 2 and second review | Wording. C3's acceptance "1.00 +- 0.02" holds on 17 of 29 same-exposure pairs as a fixed band (a property of the stand) and on 28 of 29 within two stated errors |
| 3 | Where the shots of a group land, from `rig/memberstack.py` (exposure.md 5; P4 evidence 1; C1 spec 6; C8) | Re-read with the engine's estimator, **member 3 of a 3.2 s group moves by about 0.03 photosite** (y about 0.31 to 0.28 with the furnace off, 0.39 to 0.36 with it running); the shares past a quarter and past half a photosite do not move (MEASURED; other rows not re-readable) | `reviews/c3c2.md`, second review, question 6 | None |
| 4 | P4 step 2: measure "as `rig/memberstack.py` does", 2 x 2 binned, a position accepted when its spread is under 0.05 | **The Python binned estimator is the noisy one**: biased on members 3 and 4 by up to 0.08 photosite, spread 0.02 to 0.22 between windows where the engine's block fit reads 0.004 to 0.022; a spread over windows is not an error (MEASURED) | `reviews/c3c2.md`, finding 3; `reviews/p4a.md`, findings 1 and 2, question 2 | P4 step 2 replaced (before-the-fold.md P4, "Amended") |
| 5 | "The rebuilt red is displaced by 0.47 px" (P4 brief: "red half a pixel off"; P4 mechanism 3, evidence 9, step 6; fusion.md 3.9; "no red fringe from rebuilt groups" in item 2) | The 0.47 was an artefact of the research script: each one-group render fitted its own lateral-colour correction. Under one shared correction a rebuilt and an assembled plane differ by **0.07 px** red less green (0.02 for one group both ways). No engine defect (MEASURED; VERIFIED with a shared-fit control) | `p4a.md`, "Step 6"; `reviews/p4a.md`, question 4 | Wording: P4 step 6 has nothing to fix and there is no red fringe to remove; rank unchanged |
| 6 | The exact-assembly prototype "fails on the rest for a reason not yet found" (Summary 2, P4, 11.2, open-points, exact-assembly.md) | The failure was **the score's 1 px registration limit**: eight of 135 pairs needed 1.02 to 1.42 px and were scored unregistered. With the limit lifted the exact arm reads 1.04 to 1.21 times the noise in green over all 135 pairs, the nominal arm 1.18 to 1.92; the positions were right (MEASURED, reproduced) | `p4-proto.md`; `reviews/p4-proto.md` | Wording; P4's blocking open point is closed; rank unchanged |
| 7 | P4 step 3: `s2` "the noise over the signal power" (the Wiener value, `s2 = 1` in the prototype prior's units); the smallest support within 5 %; one tap at the nominal places | `s2` **0.01 to 0.03** (built 0.03); the Wiener value softens a perfect group (red 0.94 at 0.30 to 0.35 cycles/px). Support a fixed radius, **R 3.5 for green**, 2.5 for red and blue. **Nominal offsets are usable only within 0.01 photosite**: at 0.03 the kernel and the nominal assembly differ by up to twice the sensor noise in green (DERIVED and MEASURED on plants) | `reviews/p4-proto.md`, question 3, finding 1, question 7 (d); `p4b.md`, bars 1 to 4; `reviews/p4b.md` | Specification only |
| 8 | "514 of 3088 blue rows" hold computed values, at 0.54 to 0.58 of a plain site's noise (1.1, item 14, 7.3, P6) | **520 of the 3168 blue rows** of the active area; 514 of 3088 was a narrower range. The variance factor is **0.59 at ISO 100** (the profile's; the review measured 0.56 to 0.57) and **about 0.537 from ISO 400** (MEASURED on five flat sets at four ISOs) | `reviews/p6.md`, question 1 and finding 3; `integration.md`, "The filled rows' variance by ISO" | Wording |
| 9 | C5's rung list: 1/8 s and longer, then the whole stops 1/15, 1/30, 1/60, 1/125 s | **Wrong at 100 Hz**: there 1/60 s (0.20 of the ripple kept) and 1/125 s (0.26) band, and 1/50 and 1/100 s are flat; at 120 Hz 1/10, 1/20 and 1/40 s are flatter than the list. Built in ripple periods, with the frequency a rig setting (DERIVED for every offered time) | `reviews/c5.md`, section 2; `c5.md`, section 4 | Specification wording |
| 10 | "The engine's verdicts on the 2 s product stack are right" (P4 evidence 2); "the gate refuses good groups" is refuted (9.1) | **The default gate's witness reads 1.28 to 1.32 times too high**, by a factor that depends on content (`2 pi f / sin(2 pi f)`), and refuses good groups for that reason alone: 4 of 52 on the product stack, 3 on the 1 s dense stack (MEASURED; under windows-first 2 of the 4 product groups are assembled, the other 2 stay refused for other reasons). Some "slip" refusals at 0.44 to 0.48 photosite are probably the gate's fit rounding (DERIVED) | `p4a.md`, "Rework after review", section 6; `reviews/p4a.md`, second review, finding 4 | Wording of 9.1 and P4. The default is unchanged (the owner's decision); `exact` does not use the witness |
| 11 | P4 acceptance: "the master's red and blue signal in 0.15 to 0.50 cycles/px not lower" | **The default four-shot path copies green detail into red and blue** at 0.15 to 0.25 cycles/px (one-shot and rebuilt planes), and its first-order compensation **overshoots a planted truth by 12 to 15 %** in power; the exact kernel returns red within 0.2 %. The exact assembly's lower red and blue there is the removal of that, not a loss (MEASURED on a plant and on real data) | `reviews/p4b.md`, "Bar 6", question 2; `p4b.md`, "Rulings recorded" | P4 acceptance wording |
| 12 | P4 needs "nothing; R1's cutoff for the kernel's prior" | With the restoration on, an `exact` master measures softer (0.70 to 0.96 of the default's detail on the day's stack D) because **the restoration gates its lift on one frame's modelled noise** and fits its cutoff on each render, so it lifts the quieter exact planes less, or not at all. That is a restoration item; **`exact` cannot be a default before it** (VERIFIED as a reading; the mechanism ARGUED from the report lines and the code) | `reviews/p4b.md`, "Bar 6", finding B1 and question 4; `p4b.md`, "Decisions for the root (after the rework)" | P4's rank stands; its default now waits on R1 and on a restoration change no item specifies yet (the gate keyed on the master's own noise), so after step 6 |
| 13 | C3: "a stillness figure that matches what the stack will hold"; spec step 1, one long and one short group in one request, the short at `T / 8` and eight times the ISO | **The probe divides a long exposure by a short one, so it cannot see a disturbance faster than its short exposure**: on the day's frames the furnace cost 0.90 of B2 and the ratio read no difference. As specified it asked a host for **a two-position test run, which every host refuses**; it is now **two one-position runs**, both at the plan's ISO | `reviews/c8b.md`, section 5 and "Step 6 after rework"; `reviews/integration.md`, finding 3; `reviews/c1.md`, "Second rework", point 5 | C3's wording: it measures slow motion and blur that a short exposure escapes; fast disturbances are C8's |
| 14 | C8 step 6, "Measure this hold": C3's probe released and held, a settle offered; acceptance within 0.02 of 0.89 / 0.98 at 1 s | Step 6 **compares held against released phases at the same shutter**. On real frames the furnace costs **about a tenth of the detail at 3.2 s (0.90 +- 0.03)** and as much at 0.4 s (0.88), and **the stand takes about eight minutes to settle** after it stops, longer than the desktop's five-minute phases (MEASURED, one afternoon). At 1 s, on the night of 2026-12-10/11: **0.935 +- 0.004 at 1 s and 0.953 +- 0.009 at 1/8 s** against the held phase before, "fast"; the control (heater off throughout) reads no measurable difference at 1 s; **the stand was not back 14 minutes after the furnace stopped**; and an unexplained shake hit the control between 01:09:30 and 01:13:30 with the furnace off (MEASURED). Consequences, built: the measure runs held first, is judged against settled held phases only, and gives no fast-or-slow word without a settled baseline | `c8b.md`, "Rework"; `reviews/c8b.md`, "Step 6 after rework", questions 2 and 3; `rig-night.md`, "The readings"; `rig-session2.md`; `c8b.md`, "Unsettled baseline" and "The measure runs held first" | C8 wording; rank unchanged ("about a tenth" holds at 3.2 s by day; at 1 s at night the furnace cost 6.5 %) |
| 15 | C1 and item 3: the planner should choose the longest shutter the night allows; "a 3.2 s group collects 1.4 times the light per capture second"; "today the calibration caps its long frame at 1.3 s ... recent product stacks were shot at 1/4 s to 1 s" | **On real surveys the rule only ever keeps today's exposure or, on measured motion, shortens it**: today's calibration already takes the full exposure, which is also the longest choice the item allows (MEASURED by the reviewer; VERIFIED by reading the code, 14.1) | `reviews/rework-c6-c1.md`, finding S1 | Changes the wording of item 3 and of C1; whether C1 keeps its share of row 3 is the root's and the owner's (14.1) |
| 16 | The rendered equal-time pair, C1's acceptance, was owed (section 7.1, C1 "Acceptance") | Rendered on 2026-12-11 on the scarab's head: 3.2 s at step 20 against 1 s at step 9, equal capture time, f/8, ISO 100. Controls (a), (b), a light check and noise and blur plants pass; (c) could not be run (its RAWs are gone). **Noise** on dark and smooth tiles: 0.32 to 0.36 of the 1 s arm's power in 0.15 to 0.35 cycles/px as shipped, where the light alone gives 0.70 to 0.73. **Detail** as shipped 0.89 to 0.91 (fails 0.97), 1.01 to 1.04 with the restoration off on both arms. **Depth**: far tiles over near at least 0.98, no softness between the coarse planes. The replicate agrees. Under the exact assembly the noise ratio is 0.72 to 0.77 and detail 1.02. MEASURED; one subject | `pair.md` (not independently reviewed) | No rank change; what it means for C1 and C2 is in 14.2 |
| 17 | (Found by the pair) the long arm loses detail as shipped | **The restoration is refused on every 3.2 s render of the pair** ("1 usable in-focus tile ... near clipping; at least 8 are needed"), and runs on every 1 s render; the whole 9 to 11 % deficit is that. **Most of the shipped noise gap is the 1 s arm's groups dropped to one shot** (7 to 10 of 32 planes; none at 3.2 s): with every group folded alike, or assembled exactly, the gap is the light's. MEASURED (amplitude with the restoration off; the exact renders) and ARGUED (the mechanisms) | `pair.md`, "Detail", "Noise", "The exact assembly" | Adds to row 12: the restoration's tile rule is a second reason it decides per render; no rank change |
| 18 | D1 fixes the black holes ("colours of non-positive luminance render black") | D1 also changes "floor" pixels (positive luminance, a negative channel, luma under 0.0722 of the largest channel): 175 on the product stack, 3,619 on the butterfly, none on the scarab. **None moves by more than one 8-bit code**; the "83 codes" is on the 16-bit scale (0.32 of an 8-bit code). A default run newly writes `<out>.four-shot-groups.json` (about 2.6 KB a group) and new log lines, runs a 10 s heartbeat thread and asks the card's free memory before a fold; no measurable extra read. **Default masters are identical to the build the owner runs on three stacks, GPU and CPU fold** (MEASURED) | `accept.md`, sections 2 and 3, "D1 beyond holes", "The final head" | D1 wording; no rank change |
| 19 | Row 3: member 3 "re-read with the engine's estimator"; the calibration's member offsets | That estimator was the calibration's old one-step block fit, and **it is biased by lateral colour** on members 3 and 4: 0.007 to 0.015 photosite low on plants made from the real frames, about half of the 0.02 seen on real groups; the rest is unexplained. The calibration now uses the engine's windows measurement, which returns the plants' truth within 0.0023 (MEASURED) | `integration.md`, "Round 3, after acceptance: the member offsets settled with truth in hand" | None; row 3's 0.03 is a difference between two estimators, not a truth |
| 20 | The desktop's Checks tab: 19 groups rebuilt on the product stack; the four-shot line: 22 | **The Checks tab under-counted**: the engine named each group's demotion and rebuild once per process, so the 3 refused groups of the lateral-colour preview pass were not named again in the render pass (22 - 3 = 19). Now once per pass; at the final head both read 22. And **two process-wide maps keyed by frame index are gone** (the exact assembly's colour scales and the refused rebuild's scale now travel with the group); one, `demoted_noise::folded`, remains behind a switch that is off by default (MEASURED; VERIFIED by reading) | `p4a.md`, "Counts reconciled"; `integration.md`, "Round 3, the last merge" and "The frame-keyed state, closed"; `accept.md`, "The final head" | None |

Two further records were repaired, not corrected. `experiments/frontier-2026-12-10/exposure.md` lost its
sections 2 and 3 in commit `efc56c722`; they are restored from `2725068df`, so the citations "exposure.md
2c", "2d" and "section 3" resolve again. Its series E (the 1 s furnace series, 0.972 / 0.886) was never
committed there; its figures are read back from the committed `rig/results-furnace-1s.json`.

The specifications also changed where a review or a ruling changed an item's design, without a figure
being wrong. Each has a dated "Amended" block in its file: C1 (one TOML camera profile, the detail floor
judged on the lower bound, never less light than today without a measured reason, the cap from the
stand's own record, a probe used only for its lens, aperture and focus), C3 (two one-position runs; the
level offset and the folds; inconclusive readings), C6 (the RAWs in flight counted at the camera's limit
at every group, the first group at the limit in the admission, retakes past the plan), C8 (step 6; the
holds folder `/usr/local/lib/strehl-capture/holds` on a Linux host), P4 (offsets from windows only, the
kernel's settings, the guard in place of the witness's local test, which groups are taken), P6 (520 rows,
the factor by ISO, the TOML profile).

### 14.1 C1: what the rule can choose

**What C1 as built does.**

- VERIFIED by reading the code (`strehl-ui` `capture-exposure-rule.rs`, `decide`, at the integration
  head `8f6cede72`). Candidates are the offered shutters at the base ISO and at the profile's low-noise
  ISOs, each no longer than 1.02 times the full exposure at its ISO (`full_at`: the survey's
  `advice.accept.s` scaled by the survey's ISO over the candidate's) and than 1.02 times the cap (the
  longest shutter this stand has measured for this lens, aperture and focus, never under 1.3 s).
  Today's shutter at today's ISO is always added, past the cap or not. A candidate longer than today's
  is admitted only when its detail, less the probe's error, is at least 0.97 of today's and it gives
  at least today's light per capture second. A shorter one is admitted only when a probe shows, beyond
  its error, that today's shutter loses detail against it.
- VERIFIED by reading the code. Today's shutter is the offered shutter nearest (in log time) the
  survey's full exposure, `base_s = t_long * 0.8 / body_top`, which is extrapolated from the long frame
  and not capped at its 1.3 s (`strehl-cli` `survey-cmd.rs`, the advice; `strehl-ui`
  `capture-measure.rs`, `fill_with` and `calibrated`: "accept" and "highlight_pass" both take that
  shutter, and the survey never suggests "protect").
- DERIVED from the two. With the survey at base ISO, the base-ISO candidates end at 1.02 times the full
  exposure. Today's shutter sits within a sixth of a stop of it, so the next offered shutter above
  today's (a third of a stop longer) lies past that bound. The low-noise candidates are at most a
  quarter of the full exposure. So no candidate is longer than today's.
- MEASURED by the reviewer (`reviews/rework-c6-c1.md`, S1, a temporary test since removed): surveys as
  the engine writes them at full exposures of 0.3, 1, 2, 5 and 10 s, and the recorded pronotum survey
  (ISO 100, full exposure 2.24 s, today's 2 s), each admit one candidate, today's, and the rule returns
  it.
- So on a survey at base ISO **C1 as built is a stillness guard**: it keeps today's exposure, or
  shortens it when a probe shows the motion costs detail, and says what light that gives up. The detail
  floor on longer shutters (the second rework's point 2) never acts. DERIVED.
- One case where it can lengthen (DERIVED, not measured): a survey taken at a raised ISO. Its full
  exposure at ISO 100 is then the survey's times the ISO ratio, so base-ISO candidates may run up to
  the cap (1.3 s, or the longest probed) and collect more light than today's. Whether the owner's
  calibrations ever run at a raised ISO is not established (UNVERIFIED); the recorded survey is at ISO
  100.

**What the plan promised.** Item 3 and C1 promise light per capture second: a 3.2 s group collects 3.2
times the light of a 1 s group for 2.2 times the time, and the planner chooses, at base ISO, the
shutter that maximises it times the stillness (C1, "What the owner will see" and step 3). It rests on
two statements of C1's mechanism: the calibration caps its long frame at 1.3 s, and recent product
stacks were shot at 1/4 s to 1 s. ARGUED: at base ISO and a fixed lamp and aperture, the light a frame
may take is set by the body's top, not by the shutter. A longer shutter at the same ISO is more light
only up to the full exposure, and today's planner already stops there. The measurements behind the
promise compare exposures chosen by hand: the round's 1 s stacks sat at a third of the light the
subject allowed (452 DN against 1396 DN at 3.2 s, exposure.md 4b; at 3.2 s "the brightest sheen near
full scale", section 1.4). Whether the stacks of 1/4 s to 1 s were held by hand or the full exposure
of brighter subjects is not established. **So the reviewer is right about the plan as written** for a
survey at base ISO: step 2's ceiling, `T <= min(t_full, shutter_max_s)`, is today's choice.

**What would have to change for a longer exposure ever to be chosen.** (ARGUED, from the code read
above; nothing changed.)

- **The limit.** Step 2's ceiling at the full exposure (the code's `t > full * 1.02`). Past it the
  body's top clips. A longer base needs a ceiling past the full exposure with the clipped body sites
  carried by highlight groups. That ceiling already exists in the survey as the "Body first" advice
  (`body_first_advice`): up to two stops over the full exposure, while at most 1 % of the body's sites
  reach the fusion's hand-over, with highlight groups on every plane whose first rung is the full
  exposure (VERIFIED by reading). Body first is off by default, and the rule stands aside when it is on.
- **The input.** The rule would read `advice.body_first` (its shutter, rungs and body share) as the
  ceiling of its base-ISO candidates, and cost its rungs on every plane in `d(T)`, not the survey's
  highlight pass on every second plane.
- **The cap and the floor.** A candidate longer than today's must also lie within the stand's measured
  cap and pass the detail floor on a probe taken at or near that shutter. On a stand with no probe
  nothing longer than 1.3 s can be chosen, so the first calibrations would grow the cap as the second
  rework built it. The review's latent flaw goes with this: the error used for the floor is the
  probe's, not the larger error of its extrapolation to a shutter more than twice the probe's span
  away (S1, last paragraph).
- **Or the premise.** Restate C1 as what it is: a stillness guard on today's exposure, with the light
  per capture second as its readout. Then the "less grain for the time spent" of item 3 belongs to
  Body first and to the exposure control the owner already has, and the row's gain is not C1's to
  deliver against today's planner. The choice between the two is the root's and the owner's.

### 14.2 The rendered equal-time pair: what it means for C1 and C2

Added on 2026-12-11 from [pair.md](../../experiments/frontier-impl-2026-12-10/pair.md), which was
not independently reviewed. One subject (the scarab's glinting head), one stand, one lamp level,
f/8, a 280-unit slab; the 3.2 s arm was set by hand, not chosen by C1's rule.

**For C1.**

- The physics C1 rests on holds on this subject. At equal capture time the 3.2 s arm carries 0.72 to
  0.77 of the 1 s arm's noise power when every group of both arms is assembled exactly, and 0.69 to
  0.74 when every group is folded as its first shot: the light's share from the duty cycles. Detail
  without the restoration is equal or slightly better (1.01 to 1.04). MEASURED.
- As shipped the pair fails C1's acceptance on lit texture (0.89 to 0.91 against the 0.97 line), but
  not because of the exposure: the restoration is refused on every 3.2 s render because too many of its
  planned tiles sit near clipping, and runs on every 1 s render. MEASURED (the amplitude with the
  restoration off); the mechanism ARGUED from the restoration's own lines. A full exposure on a
  glinting subject is what today's planner already takes (14.1), so this refusal can reach default
  stacks too (ARGUED, not measured on a default stack).
- As shipped the noise margin is about twice the light's (0.32 to 0.36). The extra factor is today's
  four-shot handling at 1 s, where 7 to 10 of 32 groups fall back to one shot (ARGUED from the group
  reports; the exact renders remove it). So that part of the gain belongs to P4, and the exact assembly,
  if made the default, takes it away.
- What follows (ARGUED): the pair supports exposing for the body over a shorter held exposure, which is
  the route of 14.1's first option, not C1 as built (which could not have chosen 3.2 s here). It makes
  the restoration's refusal near clipping a condition of any longer default, beside row 12's gate.
- What one subject cannot show: the restoration's verdict on a matte subject (it may run on both arms);
  the one-shot fallbacks on a subject where the 1 s gate passes more groups; stand motion at 3.2 s on
  another stand or night; the capture order, which always put the 3.2 s step-20 arm after a 1 s arm
  (the replicate across sessions agrees).

**For C2.**

- The coarse arm's step of 20 is about 0.45 of this subject's finest-band width (about 44 units): C2's
  offered step. Tiles 5 to 10 units from the nearest 3.2 s plane keep the same amplitude against the
  1 s arm as tiles 0 to 5 units away: far over near 0.99 to 1.01, lower bound 0.98 in the first two
  rings, in every kind of render (MEASURED). The width estimate predicted 0.965 (DERIVED); the cost is
  smaller than predicted, for a reason not separated.
- A finer step at the same shutter (step 14, 1.45 times the time) lowered noise power to 0.76 to 0.89
  and added no detail (MEASURED): planes are light, not sharpness, at this step.
- So C2's rule of 0.45 of the width is supported on one subject at f/8; nothing coarser was tested, and
  a subject with finer relief or a wider aperture could show the step's cost.

### 14.3 Day 2 (2026-12-11)

Added at the end of 2026-12-11. The code of steps 0 to 2 is on main (8eb96da28) and installed; the
records named here are in
[experiments/frontier-impl-2026-12-10/](../../experiments/frontier-impl-2026-12-10/README.md). Each row
says what the plan said, what day 2 found, the source, and what it changes. Where a lane was not
independently reviewed, the row says so.

| # | What was said | What is true | Where it was established | Rank or wording |
| --- | --- | --- | --- | --- |
| 21 | P4: today's gate measures offsets first with the witness and reaches the windows only for groups the witness could not place (P4 step 2; rows 4 and 10) | Measuring every group's offsets from its own windows first ("windows-first") **halves the noise power on 1 s stacks** (0.48 to 0.54 of today's with the restoration off on both arms) and keeps as much repeating detail; the groups it newly assembles are right at native pixels (VERIFIED by its review). Its two downstream fixes (the lateral-colour preview, the restoration on B5) were sent back. Round 3 was ACCEPTED: on 1 s stacks end to end with the restoration on, detail 1.020 / 1.059 / 1.124 of today's and noise power 0.39 to 0.57; the restoration's tiles and decision equal today's on eight stacks; lateral colour better in camera colour on the 1 s stacks and a wash in output colour. Not a default yet: it runs today's whole path first to borrow the restoration plan (about a second render), a rule 51 timing is owed, then the owner's word | `reviews/gate-windows.md`, "Verdict", question 1 and "Second pass"; `gate-windows.md`, round 3 | P4 keeps its rank; the default gate change is now the cheaper half of P4's gain |
| 22 | C1 and 14.2: at equal capture time the 3.2 s arm carries "0.32 to 0.36" of the 1 s arm's noise power | That margin was mostly the 1 s arm's groups folded as one shot. Once every group is assembled the 3.2 s arm carries 0.72 to 0.77, about the light's 0.69 to 0.74 (MEASURED). Its detail is level (1.01 to 1.04) only with the restoration off on both arms, because the restoration is refused on the 3.2 s scarab stacks (row 25) | `pair.md`, "Noise" and "The exact assembly"; `restore-bright.md`, round 2 | C1's gain on this subject is the light's, about 0.7 in noise power, not a third |
| 23 | C2: a step of 0.45 of the finest band's width, and the depth coverage of the pair | On thin structures, against a dense reference: step 20 loses at most 3.4 % at the worst phase (step 8: 1.8 %); the 5 % line is crossed between step 20 and step 40 (40: 5.5 %, 60: 9.0 %, 80: 11.4 %); the null reads up to 1.9 %. The fold blends neighbours in a gap; it does not drop the structure. MEASURED. The measured-step rule is about twice as careful as 5 % needs (DERIVED). Not independently reviewed | `step-gap.md` | C2 supported; a coarser step is open to a decision, not a default |
| 24 | C8 and 8.1: the furnace costs "about a tenth" of mid-band detail; the stand settles in about 8 minutes (day) or more than 14 (night) | Single 1 s frames at one position, two runs: the furnace's first two minutes cost 5 to 12 % of mid-band detail; in its steady phase a frame keeps only 0.12 to 0.18 of it. After it stops the detail is back within 5 % in 2 to 5 minutes and within 2 % only after 18 to 28. A finished stack taken in the furnace's first two and a half minutes kept 96 % of mid-band and 91 % of the finest detail, with the same noise. MEASURED; the cause (stand or subject in moving air) not established; `hold-picture` not independently reviewed | `rig-day2.md`, part 3; `hold-picture.md` | C8's case is stronger; the owner's hold settles 120 s, which covers the 5 % level only |
| 25 | R1 to R3 and rows 12 and 17: the restoration is refused on 3.2 s renders "near clipping"; that it is refused on full exposures in general was ARGUED | The gate counts planned tiles (at least 8). On the scarab every 1 s render ran on exactly 8, the minimum, and the 3.2 s stacks on fewer once tiles near clipping are refused. Weighed as evidence (the confident mass of the tiles clear of clipping), the 1 s stacks carry 11.1 to 11.4 and the 3.2 s stacks 4.5, against a threshold of 12 taken from a thinning control; under that rule nothing of the pair is restored. Round 1's widened plan (detail 0.99 to 1.02) does not stand. MEASURED; round 2 not reviewed | `restore-bright.md`, round 2 and its labels; `reviews/restore-bright.md` (round 1, ACCEPT WITH FIXES) | The restoration's decision is fragile on a glinting subject; the fix is in its measurement, not the gate |
| 26 | Summary item 4, item 5, 1.1, F2: matched fusion takes "about half the election's sensor-noise power above 0.30 cycles/px" | On the repaired planted-truth harness the ideal estimator takes about a third of the election's B3 noise power at matched transfer (0.64) and about 30 % of its B3 error against the scene. The cheap arm A8 was dropped. The full arm with the noise-limit gate fails criterion 0: flat 0.95 against a bar of 0.85 and an oracle of 0.70, rough 1.34, dim 1.09, unequal planes 3.11. True plane variances fix the unequal row (to 0.88); true depth helps dim (0.77) and rough (1.20) and hurts flat (1.13). (Round 3, not reviewed.) MEASURED on a plant. Lane closed: **not now** | `matched-fusion.md`, "Conclusion" and round 3; `reviews/matched-fusion.md`, both passes | F1 and F2 drop from row 5's place: later only depth-guided, after the depth product and plane variances exist and a real subject is shown to hold enough noise-limited fine detail |
| 27 | fold.md F2 and before-the-fold.md P1, as specified | Seven corrections, each a dated note in the specification: "about half" (above); A8 needs a second weight map and normaliser, not "one table and the gain"; criterion 0 scored per tile and ring in crisp bands with a must-pass oracle and must-fail blur, bar `1 - (1 - oracle) / 2`, because one gain per wide band rewards a blur; criterion 0b dropped as a gate; criterion 10 restated at one fixed target and one shared restoration fit; P1's control A1 cannot pass with `wander` as specified; `P = sqrt(2) S4 / S2` reads 1.41 times high where one plane holds the detail, the lifted planes' noise unit is not the luma's, and source A must know the planes' variances. P1 works on both folds behind its switch (VERIFIED) | `matched-fusion.md`, "Conclusion", corrections 1 to 7; `reviews/matched-fusion.md` | Specification only |
| 28 | The injected noise model is right for every stage that reads it | Not reviewed (round 3 came after the review's last pass): on real stacks the typical lifted coefficient reads 0.43 to 0.61 of F-A's noise unit for lifted planes, built on the injected model (MEASURED by the lane; UNVERIFIED); whether the injected model or the unit built on it is at fault is not separated. The restoration's gate reads the same model, so it may be affected too (ARGUED, not measured) | `matched-fusion.md`, round 3, question 1 (not reviewed) | An open point for P2, F2 and the restoration items |
| 29 | The lateral-colour refinement corrects what the shipped profile leaves (implicit in P4 and F3) | Today's refinement measures on single-shot demosaiced planes, which already copy green, so it has been cancelling most of the profile's correction: the profile's red is -465 ppm, the refinement reads +429 to +453 ppm on one-shot previews, and the net applied red correction on B5 and case g is about -36 ppm. Harmless for those planes; the few truly assembled planes of such stacks are left nearly uncorrected, about 1 px at mid-field (DERIVED, not inspected). Under windows-first the preview measures assembled planes and corrects what it should. The review's earlier objection, measured in output colour, which mixes channels, is withdrawn. MEASURED by the lane and the reviewer | `reviews/gate-windows.md`, "Second pass", claim 1; `gate-windows.md`, round 3 | An open point for the refinement's owner; it bears on F3 and on any default that assembles more groups |

### 14.4 Days 3 and 4 (2026-12-12 and 13)

Added on 2026-12-13. Candidates 2 to 7 brought two new defaults and a report behind a switch onto main
(ad23627cc) and the installed build; the rig tested them on the nights of 2026-12-11/12 and
2026-12-12/13. The records are in
[experiments/frontier-impl-2026-12-10/](../../experiments/frontier-impl-2026-12-10/README.md) (the paths
below are relative to it); its README has the installs, the timings and the owner's lists.

| # | What was said | What is true | Where it was established | Rank or wording |
| --- | --- | --- | --- | --- |
| 30 | Row 21: windows-first is "not a default yet": it runs today's whole path first to borrow the restoration plan (about a second render); a rule 51 timing is owed | Made one render: the restoration plans its tiles from member 1 of every group, which the gate cannot move, and the windows, the plan and the lateral-colour refinement are kept between renders under keys that include the running binary's hash. The root's rule 51 timing on an idle PC: later renders faster on both folds (product 19.9 to 16.5 s GPU, 68.0 to 64.7 s CPU); a capture's first render +4 % (product) to -15 % (case g) on the GPU fold and +11 to +18 % on the CPU fold (MEASURED, means of three; the tip agrees where its incomplete first-render run reached). Default on since the owner's yes of 2026-12-12, accepting the CPU fold's cost; off value `witness` | `gate-windows.md`, round 5 and "The flip"; `reviews/gate-windows.md`, fourth to sixth passes; the README's state section and `gate-windows/root-timing/` | P4's cheaper half ships; the exact assembly stays off (row 12) |
| 31 | Row 21: on 1 s stacks "detail 1.020 / 1.059 / 1.124 of today's", "the restoration's tiles and decision equal today's on eight stacks" | That was round 3, which borrowed today's plan. As shipped, B5 and B6 have 7 usable member-1 tiles and are restored on a stored fit (row 32): against today's restored render, detail 1.07 / 1.18 / 1.35 / 1.80 and noise power 0.60 / 0.58 / 0.49 / 0.63 by ring (MEASURED by the review). The instrument counts a restoration halo as detail; at matched noise the middle rings' lift is what a blind unsharp mask gives, only the finest ring is above it (four overlapping tiles; MEASURED by the lane); that the owner sees it so is UNVERIFIED | `reviews/gate-windows.md`, "B5 and B6 with the seeded store, against round 3"; `gate-windows.md`, "For the owner: B5 and B6 as shipped, against round 3" | Wording: on these stacks part of the shipped gain is the restoration's, to be judged by eye |
| 32 | Row 25 and R1 to R3: a stack under eight usable tiles is not restored; "the fix is in its measurement, not the gate" | A stack with 1 to 7 usable tiles is now restored on a stored fit of the same lens set-up (camera, lens and converter, f-number) within 1 000 focus units that passed a screen; stacks with 8 or more keep their bytes (VERIFIED). Default on since the owner's yes of 2026-12-11; `STREHL_RESTORE_STORED_WHEN_SHORT=off` restores the old rule. The lever was the blend transfer (1 on this path), not the tile count. The reviews lowered the lane's claims: the "property of the gear" evidence is one scene repeated; the stored value is another stack's joint fit, 8 to 13 % above the DERIVED physical cutoff near the scarab's focus and 16 to 26 % above the sweep for the beetle's seeds (a gentler restoration, the safe direction); "about as strong as today's restoration treats stacks that pass; no better founded in the cutoff, better founded in the blend"; its 1.10 to 1.39 lift over a blind mask is the noise gate's credit, which any gated lift gets (DERIVED); designed noise rise x6.8 to x6.9 on B5 and B6, over budget like today's passing stacks (MEASURED). One subject and one lens; f/5.6 not tested against the screen | `restore-gear.md`, "R8. The flip"; `reviews/restore-gear.md`, first to fifth passes | R1 only in part: its lens-state rows from a sweep are not built and sweeps S1 and S2 are not run; R3's target is still the condition for a stronger lift (first pass) |
| 33 | Row 24 and 8.1: the furnace's cost on the scarab; the stand back within 5 % in 2 to 5 minutes; the cause not established | On the beetle (rig night 4), with the furnace running every frame is deeply soft, twice: 128 of 128 frames at Qa 0.37 to 0.40 against still frames, the image moving about 7 photosites close to the sensor's y within an exposure. Frames read still again 10 to 12 minutes after it stops (two series and one point). The PC's load and the lamp on for 1 h 24 min make no difference. MEASURED; the review: "stands, with stated limits". Not shown: burner, blower or warm air; stand or pinned specimen (no rigid target was shot). 79 of 824 frames are soft with the furnace idle for over 12 minutes, 36 of them 53 minutes after the last run, unexplained. "Worst 5 to 8 minutes after the stop" is suggestive only, and the rig record's 72 degrees is a fit artefact | `rig-night4.md`, Part 3; `reviews/frame-blur.md`, sixth pass (`impl/review-blur` 409c7a2d6) | C8's case stronger. The hold's 120 s settle is short for this subject: the reviewer would defend 15 minutes after the furnace last ran. The settle is the owner's decision |
| 34 | (The frame-blur brief; `reviews/restore-gear.md`, fifth pass) 15 to 23 % of frames of three beetle stacks (n2 to n4) blurred along y, none of n1's (MEASURED there) | Against n1 on an absolute measure every frame of n2 to n4 is softer along y: 358 of 392 under the still range (MEASURED). The 15 to 23 % was a detector judging each member against its own group, with recall 0.44 against the absolute measure. A continuous vibration whose strength wanders, not independent events (ARGUED from MEASURED). Retaking the better of two whole groups recovers 0.10 / 0.03 of the loss, as a random pick does (MEASURED). The furnace is the leading candidate for n2 to n4, not proven: night 3's calls are inferred (row 33's review) | `reviews/frame-blur.md`, first and sixth passes; `frame-blur.md`, round 3 | No item rests on it. Retakes do not cure this smear; a report behind `STREHL_FOLLOW_SMEAR` (off) says "Moved while shooting" and is not a default |
| 35 | Row 29: under windows-first the preview measures assembled planes and corrects what it should | Built with the gate: the preview folds the windows-first groups and measures the colour the master is built from (`band`). In camera colour the lateral colour is better on the 1 s stacks; in output colour red is worse on B5, case g, the product stack and the butterfly (MEASURED). The review takes camera colour as the right zero and withdrew its earlier objection. The refinement takes about half of what it should (MEASURED); that and the ladder's red are open with the refinement's owner | `gate-windows.md`, round 3, "The fix"; `reviews/gate-windows.md`, "Claim 1" | Open point for F3 |

### 14.5 Where each item stands (2026-12-13)

(Brought up to date on the evening of 2026-12-13, from section 14.6. "Parked" means built behind a
switch that is off, with the code left on its lane branch and not on main. Brought up to date again on
2026-12-15, from sections 14.7 and 14.8: candidate 14 is installed and on main. And again on the evening
of 2026-12-15, from section 14.9: candidate 15 is installed and on main. On 2026-12-16 the rows for C8,
C2 and D6 only: candidate 17 gives holds back at a clean close, offers the measured step and switches the
one-file export on; it is built, not installed.)

Each row: the state on main and in the installed build, its switch and the record. "On" means on by
default; "off" means built behind a switch that is off by default. Records are in
[experiments/frontier-impl-2026-12-10/](../../experiments/frontier-impl-2026-12-10/README.md).

| Item | State | Switch (off value) | Record |
| --- | --- | --- | --- |
| D1 black holes | built, on (a bug fix) | none | `d1.md`, `accept.md` |
| C6 storage admission | built, on (a bug fix) | none | `c6.md` |
| X1 a lost graphics device | built, on: a lost device retries | `STREHL_GPU_LOST` (`retry` by default; `cpu`, `fail`) | `x1.md` |
| C5 the lamp | built, off: the lamp check in each calibration, the rung rule | `capture-lamp.json` `check_in_calibration`, `rung_rule` (false) | `c5.md` |
| C8 holds | built; a hold runs only where a rig defines it. In use on the owner's rig for every capture (the heating hold, settle 900 s since 2026-12-13, row 46); "Measure this hold" built; a lost holder's hold put on again (rig night 4); the hold lane closed (candidate 8); the settle kept at 900 s after rig night 6 (row 57); a hold kept between a session's stacks built and reviewed, in a fix round, not installed (row 64). That kept hold installed with candidate 16 (2026-12-16). Candidate 17 (not installed): a clean close of the desktop gives its kept or standing holds back and tells the host, so the next stack starts without the lost-desktop alert or a mark (reviewed) | `holds.json` (absent: no holds); the close: `STREHL_HOLD_CLOSE` (`off`) | `c8a.md`, `c8b.md`, `hold-state.md`, `rig-night4.md`, `session-hold.md`, `hold-close.md` |
| C3 stillness from RAWs | built, off | `plan.stillness_probe` | `c3c2.md`, `c1.md` |
| C2 the measured step | built, off; step 20 holds thin structures within 3.4 % (not independently reviewed); the planner's final form reviewed and in candidate 13, one rig night owed before it is offered (row 51). Since 2026-12-16 in candidate 17 (not installed): after a calibration, Capture offers the measured step as an option, off by default; the owner presses Use or Keep mine, nothing is applied by itself (reviewed in three rounds) | `plan.step`; the offer: `capture-step-offer.json` `offer` (false) | `c3c2.md`, `step-gap.md`, `step-thin.md` |
| C1 expose by capture time | built, off; as built a stillness guard that never lengthens at base ISO (14.1). A change that may choose a base past the full exposure with a covering rung is parked (row 36) | `plan.exposure` | `c1.md`, `expose-long.md` |
| C4 aperture, C7 the time between shots | not started | | |
| P4 the four shots | windows-first gate on (2026-12-12); the exact assembly off; the group report on | `STREHL_PIXEL_SHIFT_OFFSETS` (`witness`); `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` (off) | `gate-windows.md`, `p4a.md`, `p4b.md` |
| P6 the filled blue rows | built, off; the rows listed in the camera profile | `STREHL_FILLED_SITES=noise` (default `off`) | `p6.md` |
| P1 one level per plane | prototyped behind a switch on both folds; not merged | | `matched-fusion.md` |
| P2 photosite hits | parked: specks 11 to 7 on the scarab, not worth a review and timings (row 39) | `STREHL_SITE_HITS=reject`, `STREHL_GROUND_ISLANDS=clear` (off) | `p2-hits.md` |
| P3 the gather | step 0 run; not built (row 40) | | `p2-hits.md`, "P3 step 0" |
| P5 | not started | | |
| F1, F2 depth product, matched fusion | stopped: "not now" | | `matched-fusion.md` |
| F3 red and blue at their own focus | parked: measurable, at the edge of what can be seen; three acceptance lines fail (row 41) | `STREHL_COLOUR_FOCUS` (off) | `f3-focus.md` |
| F4 the front layer | not built: not visible at native scale; needs F1 (row 42) | | `f4-proto.md` |
| F5 | not started | | |
| R1 restoration that knows the lens | in part, on: short stacks restored on a stored, screened fit; a member-1 fallback, on in candidates 9 and 10 (row 44); a skipped restoration says why in plain words, on since candidate 13 (row 52); the lens-state rows and sweeps not done | `STREHL_RESTORE_STORED_WHEN_SHORT` (`off`); `STREHL_RESTORE_MEMBER_FALLBACK` (`off`); `STREHL_RESTORE_SAY_WHY` (`off`) | `restore-gear.md`, `restore-plan.md`, `restore-short.md` |
| R2 the ladder | not started (no ladder run) | | |
| R3 the target | parked: built behind a switch, not reviewed; the owner prefers today's strength, so the Detail control still writes one file (row 43) | `STREHL_RESTORE_TARGET=aperture` (off) | `restore-gear.md`, R11 |
| (R) refusal near clipping | a finding, not merged: an evidence gate of mass 12, round 2 not reviewed. Short stacks that come out unrestored do so for want of span or for glints, not a regression (row 52) | | `restore-bright.md`, `restore-short.md` |
| R4, R5 | not started | | |
| D2 one roll-off, white cores | not built: the Glints control already grades cores (row 38) | | `finish-export.md` |
| D5 reduced exports in linear light | stopped: no gain at the owner's export size (row 37) | `STREHL_RESIZE_ORDER=linear-first` (off, on its branch) | `finish-export.md` |
| D3 hue held through the finish | not built: the owner keeps today's hue (row 62) | | `screen-rest.md` |
| D4 Relief | built, an option in Develop, off by default, per photograph; in candidate 15, installed (row 62) | none: `<name>.strehl-relief.json` absent or 0 | `relief.md` |
| D6 one file for SDR and HDR | built, off: an SDR base with a gain map, and a desktop choice "Both in one file"; the owner's look and a rule 51 timing owed (row 50; the timing measured, row 63). Candidate 17 (not installed) switches the choice on by default in its own commit 202c5c944; the owner said yes on 2026-12-16 after looking at the check page; a preset that does not choose it writes the same file | `STREHL_GAIN_MAP` (`off`; off by default before candidate 17) | `d6-gainmap.md` |
| D7 to D9 | not started | | |

Built outside the items, from the rig's findings: the host cuts the camera's power when it dies
(`camera-safe.md`); a lost desktop's hold shown honestly and put on again (`hold-state.md`); error
correction goes off only when the checker is silent for 60 s, and Start is refused at once when no
desktop runs a hold (`capture-fixes.md`); a "moved while shooting" report behind `STREHL_FOLLOW_SMEAR`,
off (`frame-blur.md`); a by-hand dust tool in Develop, in candidate 10 (`spot-tool.md`, row 45).
(2026-12-15.) Since then: the "moved while shooting" report is on by default from 16 judged planes
(candidate 11, row 54); a re-stack from Develop keeps colour carry and the restoration (candidate 13,
row 53); AVIF exports keep their Exif item in one piece, so ffmpeg opens them (candidate 14, row 56).
Outside Strehl, a local branch of the site makes its SDR sizes from Strehl's SDR export (row 55).

### 14.6 The evening of 2026-12-13

Added on the evening of 2026-12-13. The owner asked at midday for image quality and progress against
this plan. Ten lanes ran; their records are in
[experiments/frontier-impl-2026-12-10/](../../experiments/frontier-impl-2026-12-10/README.md) (the paths
below are relative to it), including the records of lanes whose code is parked on its branch. Five
items were measurable and not visible in a finished picture at the owner's settings (rows 36, 37, 39, 41
and 42); the engineering ledger's rule 57 follows from that.

| # | What was said | What is true | Where it was established | Rank or wording |
| --- | --- | --- | --- | --- |
| 36 | 14.2 and row 22: at equal capture time the 3.2 s arm carries "0.32 to 0.36" of the 1 s arm's noise power, "a third" | That margin was the old four-shot gate's one-shot folding: re-rendered with `STREHL_PIXEL_SHIFT_OFFSETS=witness` the pair reads 0.32 / 0.37 again (MEASURED by the review). On today's build (windows-first), 3.2 s at step 20 against 1 s at step 9: detail level (0.99 to 1.01, the review's correction of the lane's 1.02 to 1.05, which was the restoration lifting one arm more) and noise power 0.68 to 0.71, the light's share (MEASURED). With covering rungs on every plane the gain at equal time is 0.82 to 0.88, about 0.63 with the owner's ladder on both arms (DERIVED by the review). About 30 green sites a frame clip at 3.2 s, at most a stop over; on the desktop's display the cores are white in both arms (2 249 against 2 255 pixels at the top code), so the glint loss is not visible there (MEASURED by the review) | `expose-long.md`, "The plain answer" and section 4; `reviews/expose-long.md`, findings 1 to 5 | C1's gain is the light's, not a third. A planner change that may choose a base past the full exposure, with a covering rung, is built behind `plan.exposure` (code on `impl/expose-long`, not merged; review "Follow-up"); on the scarab it keeps today's exposure. The rung policy waits for the night of 2026-12-13/14's captures |
| 37 | Item 17, D5: a tone-then-resize copy "loses 6 to 8 % of luminance and up to two thirds of glint peaks" | **Wrong on the luminance**: today's reduced copy keeps the full picture's mean light exactly (1.000); the 6 to 8 % was the gap between the two orders on a box-filter prototype (VERIFIED by the review). At the owner's only reduced preset (Web: HDR AVIF, 2546 px, sharpening 0.5) the linear-first copy's glints are dimmer than today's, not brighter: scarab 476 nits against 558 today and 506 for the reviewer's reference; weevil 161 against 183 and 168 (MEASURED by the reviewer). Its 3 x 3 hold cancels the sharpening at every local peak: transfer 0.81 / 0.61 against today's 0.96 / 0.78 at 0.25 / 0.375 cycles per output pixel (MEASURED) | `finish-export.md`, "Closed on 2026-12-13"; `reviews/finish-export.md`, "Verdicts" and question 5 | D5 stopped: at the owner's export size there is no gain to deliver. The code (`STREHL_RESIZE_ORDER=linear-first`, off) stays on `impl/finish-export`, not merged |
| 38 | D2: one roll-off for SDR and HDR, white cores under a lift | Measured only, not built. The existing Glints control already grades glint cores; only white cores would be new (the review). The owner wants no control for what an existing control does | `finish-export.md`, "Closed on 2026-12-13"; `reviews/finish-export.md`, question 7 | D2 not built |
| 39 | P2: 9 to 26 specks a picture on the ground (1.1, item 13) | Built behind `STREHL_SITE_HITS=reject` and `STREHL_GROUND_ISLANDS=clear`, both off. Ground specks 11 to 7 on the scarab, 6 to 4 on two others; every speck traced to a hit is gone; glints fall at most 1.9e-4 of their peak (MEASURED). Most specks that remain are dust dots, where no automatic rule is safe. The gain is too small to see at native scale for the review and timings it would cost (the lane's closing) | `p2-hits.md`, "Closing", "Round 3" | P2 parked, not merged, not reviewed. The dust dots went to a by-hand tool (row 43) |
| 40 | P3: the gather's phase pattern, B3 power 14 % lower at half phase | P3 step 0 found the pattern on the butterfly (14 % fold-only, 15 % restored) and none on a scarab master (MEASURED). P3 stands as its own item; not built | `p2-hits.md`, "P3 step 0" | No rank change; not started as an engine item |
| 41 | F3: red and blue at their own focus return x1.11 to 1.27 in red amplitude on neutral crops, x1.03 to 1.06 on the scarab | Built behind `STREHL_COLOUR_FOCUS`, off. Red +15 % / +22 % in B1 / B2 at the fold on the neutral subject, +11 % / +8 % after the finish; +4.5 % in B1 on the product scarab (MEASURED). Three acceptance lines fail: false colour -15 % (asked 20 %), a residual of 0.06 px on the weevil (allowed 0.03), and tiles losing up to 22 % of B1 on the scarab's rim and setae. In native crops the gain is "at the edge of what can be seen" (the lane) | `f3-focus.md`, "Closed", sections 4 and 7 | F3 parked on `impl/f3-focus`, not merged, not reviewed |
| 42 | F4: hairs over wings drawn in pieces; the master follows the back layer on 17 to 20 % of crossings | The defect is real (correlation 0.51 to 0.64 across the exhibit tuft against 0.9 or more elsewhere; MEASURED) but is not seen at native scale: it shows at 3x with a gain of 4 (ARGUED, the lane's eye). On the harlequin 87 to 100 % of crossings are whole. The prototype's own faults are visible at 1x | `f4-proto.md`, "The plain answer", "Step 1" | F4 not built: not visible, and an engine version needs F1, which is stopped |
| 43 | Summary item 5 and R3: the Detail control "gives the same file at safe and crisp"; R3 settles the target | R3 built behind `STREHL_RESTORE_TARGET=aperture` (off; code on `impl/restore-gear`, not merged, not reviewed). With it, safe and crisp differ and the ring beside glints halves on the product stack (4.4 % to 2.2 %; MEASURED). Shown the crops, the owner answered: "i prefer today's in both crops." So today's strength stays, and on the shipped path the Detail control still writes one file at safe and crisp on every f/8 close-focus stack rendered (VERIFIED: both `dbbd6f27` on the product stack) | `restore-gear.md`, "R11. R3 built" | R3 parked. Open design point (ARGUED, not built): Detail with today's strength as the top step and softer steps below it |
| 44 | Row 30: under windows-first "the restoration plans its tiles from member 1 of every group" | That left a highlight-ladder stack (E1) unrestored since 2026-12-12: member 1 holds no fused ceiling, so every in-focus tile read near clipping (0 usable of 200), where the build of 2026-12-09 restored it. Fixed by a fallback, on by default: when member 1 leaves under 8 cool tiles and the merged planes leave 8 or more, the tiles are judged on the merged planes. E1 restored again (83 usable tiles); the product stack, n1 and B7 unchanged (MEASURED). A no-rung stack with 1 to 7 cool tiles in member 1 and 8 or more merged would also change; none tried is in that class (the review) | `restore-plan.md`; `reviews/restore-plan.md` | `STREHL_RESTORE_MEMBER_FALLBACK` (`=off` for before), in candidates 9 and 10 |
| 45 | (Outside the plan) the dust dots P2 cannot clear safely | A by-hand tool: in Develop a click turns a lit dust island of 48 px or less on the keyed ground into pure black, in the preview and every export; a click on the subject is refused; the master is untouched. Reviewed three times; the first review found that an older build opening the new recipe erased every edit at its next save, fixed by keeping the dots in their own file (MEASURED by the review) | `spot-tool.md`; `reviews/spot-tool.md` | In candidate 10; engineering ledger rule 56 |
| 46 | Row 33: the hold's 120 s settle is short for this subject; the settle is the owner's decision | Decided: the owner's Heating hold settles 900 s (15 minutes) since 2026-12-13 11:46 | `rig-night4.md`, last section | C8's settle is now measured per rig and set by its owner |
| 47 | (The frame-blur brief) a detector that flags smeared frames, so that they can be left out or retaken | Leaving flagged frames out lifts the y-detail by 14 to 36 % of the loss (random: -16 to +23 %) at 1.1 to 2.2 times the noise power; retaking the better of two whole groups recovers 0.10 / 0.03, as a random pick does (MEASURED). "The real gain is a still stand": the still stack keeps 1.5 to 2.4 times the y detail | `frame-blur.md`, rounds 1 and 3 | The report stays report only and off; the cure is a still stand, which the hold and its settle aim at |
| 48 | Section 7.3, rule 51: the week's cost on a capture's first render was owed | First render, GPU fold, product stack, an idle PC, three repeats each: candidate 7 44.1 s against 42.8 s for the build of 2026-12-09 (+3 %), the same peak memory (about 42 GB private). Case g, windows-first against `witness`: 22.1 s against 26.4 s. The CPU-fold cells were not run: 40.4 to 40.7 GB available against the 45 GB the run asked (MEASURED) | `README.md`, "The final timing"; `gate-windows/root-timing/timing-final-summary.txt` | The CPU fold's first-render cost stays measured on one pair only |

### 14.7 Day 5 (2026-12-14)

Added on 2026-12-15. Candidates 11 to 14 were built on 2026-12-14; 13 was installed on the PC that
evening and 14 at 01:06 on 2026-12-15, and both are on main (4b25d1d6e, 0482bbfcc). The Pi is unchanged
since candidate 10. The records are in
[experiments/frontier-impl-2026-12-10/](../../experiments/frontier-impl-2026-12-10/README.md) (the paths
below are relative to it); its README has the installs, the switches and the owner's lists. Every row
here rests on an independent review unless it says otherwise.

| # | What was said | What is true | Where it was established | Rank or wording |
| --- | --- | --- | --- | --- |
| 49 | Section 14.5: the items not started, or built and off, each carry a gain to build for | Screened against the owner's finished pictures (engineering rule 57). Nothing left in the engine shows: P3, F5 (at the edge), P4's exact assembly and D9 are measurable and not visible; P1, P5, P6, R2, R4, R5, C3, C4, C7 and D7 do nothing to today's pictures. D6 shows: in Edge on an SDR screen the owner's HDR Web file holds about half the SDR rendition's light on bright subjects, and the site's own tone map gives SDR visitors 0.82 to 0.85 of the light and 16 to 27 % less chroma (MEASURED by the review). D3 is a small change; D4 is a look that lifts the body's darks by up to 1.6 stops, near the lift the owner refused (Q47). The review found (R) occurring on short stacks (row 52) | `screen-rest.md`, "Follow-up"; `reviews/screen-rest.md`, both passes | D6 took a lane (row 50). D3 and D4 are pairs for the owner; nothing built. No other item earns a lane now |
| 50 | D6: one Web file that SDR and HDR screens each show right needs encoder work, AVIF later than JPEG | Built in Strehl's own AVIF writer behind `STREHL_GAIN_MAP` (off): an SDR base equal to the SDR export to 0 codes, with an ISO 21496-1 gain map; Edge 159 applies it. At the Web size the file is 22, 59 and 67 % larger than today's HDR file on three pictures. Below 1 nit its HDR side is worse than today's (deltaE ITP medians 1.4 to 3.5 against 0.7 to 0.8); from 1 to 203 nits about equal; above 203 nits better. A closed loop on the encoder's own reconstruction would cure the shadows at about +78 to +111 % in size (DERIVED, a stand-in on the harlequin and the moth). The desktop offers "Both in one file" only with the switch on; rule 56 holds for its marks files (MEASURED by the review) | `d6-gainmap.md`; `reviews/d6-gainmap.md`, four reads of the build | Built, off, in candidates 13 and 14. To ship: the owner's look at the shadows on an HDR screen, then a rule 51 timing; the closed loop only if the owner sees the defect |
| 51 | C2 and row 23: the measured step at 0.45 of the finest band's width, as built and off | On the owner's own stacks C2's estimator reads a width of 18 to 21 lens units, so 0.45 offers steps of 8 or 9 where the owner shot 6 to 8 (MEASURED). Every second plane keeps 0.989 to 0.996 of the mid band; every third is a small real loss (MEASURED). The planner's final form: 0.6 of the width, held so a sharp surface stays over 30 % of its peak for 5 frames on a curve of `W / sqrt 2`, and offered only when Start to End spans at least 20 widths. It plans butterfly kept, scarab step 10, golden beetle 11, weevil 11, saving 18, 24 and 36 % of the time with highlight groups on every plane (DERIVED from the journals). On the scarab, highlight groups on every second plane of the coarser plan keep 0.975 of the whole's mid band, against 0.993 without groups; with groups on every plane the glint tiles come back to 0.994 against 0.978 in a 41-plane window, restoration off (MEASURED by the review; not shown at full depth) | `step-thin.md`, corrections and section 9; `reviews/step-thin.md`, "Final delta read"; `reviews/restore-short-2.md`, sections 1 and 2 | C2 stays off. One rig night owed: one of the owner's usual subjects over its whole depth at today's step and the planner's, showing the coarser stack restores, looks the same at 100 % and takes the shorter time |
| 52 | Row 25, R1 and (R): short stacks are refused "near clipping"; the stored fit restores stacks of 1 to 7 tiles | Night 5's 8-plane D1 and D3 plan no tile, and the product-path D1's depth map fails: too little of the subject comes into focus and goes out again within 140 units. An 11-plane weevil window has 23 of 28 areas near clipping and no screened f/5.6 fit near its focus. The build of 2026-12-09 restores none of them either: not a regression (MEASURED by the lane; not re-checked by the review). The span in through-focus widths decides: failures at 8 widths or less, success at 10 or more (ARGUED from eight cases); the owner's stacks span 37 to 68 and keep the restoration at every second plane (15 to 117 usable tiles, MEASURED). A skipped restoration now says why in plain words (`STREHL_RESTORE_SAY_WHY`, on). A stand-in that reads unscreened fits is off and documented unsafe | `restore-short.md`, sections 1 to 3, 9 and 10; `reviews/restore-short.md`; `reviews/restore-short-2.md` | R1 wording. The guard for a coarser step is the span in widths (row 51). No screened f/5.6 fit exists; making one writes the owner's store |
| 53 | (Outside the plan) a re-stack from Develop renders the same picture as a first stack | The desktop sent any carried recipe as `--region-recipe`, and the engine then turned colour carry off, and the restoration with it. Two of the owner's photographs, the weevil and the golden beetle, were re-stacked so on 2026-12-05 and are the source of their latest exports; no library recipe held a real repair (VERIFIED). On the weevil a first stack carries 1.23 and 1.60 times the power in the two finest bands at 100 % (median tile) and adds no defect; at the Web size the two agree within 3 % (MEASURED by the review). Fixed: the recipe goes to the engine only for an enabled source-range repair (`STREHL_REGION_RECIPE`, `always` for before) | `region-recipe-survey.md`; `reviews/region-recipe-survey.md`; `spot-tool.md`, round 6; `reviews/spot-tool.md`, round 6 | In candidate 13. The owner's cure is a re-stack and a new export. A real repair still renders without colour carry, said only in the Checks row |
| 54 | Rows 34 and 47: the "moved while shooting" report stays off | On by default from 16 judged planes since candidate 11, installed with 13, on the owner's yes (relayed by the root); the band of 8 to 15 planes stays behind `STREHL_FOLLOW_SMEAR=on`. Rule 51: +0.011 to +0.013 s a plane on the checker during capture, no measurable change in a render on either fold, smoothness no regression (MEASURED, three counted runs a cell, two cells at 2 of 3) | `frame-blur.md`, rounds 14 to 16; `reviews/frame-blur.md`, tenth to twelfth passes | Still report only: no retake and no frame left out |
| 55 | (Outside the plan; row 49) the site shows SDR visitors the owner's picture | The gallery tone-maps the HDR export for its SDR sizes. A local branch of the monorepo, `site/sdr-from-strehl-export` (never pushed), makes them from Strehl's own SDR export of the same edits, found through Strehl's export history and guarded against a stale pair; every other photograph builds byte for byte as before (435 of 435 files, MEASURED). Reviewed three times, the last "fit to offer to the owner after one README change", which was made. End to end, two photographs exported by candidate 14 reached every SDR and HDR size and the download by the README's steps (MEASURED) | `site-sdr.md`; `reviews/site-sdr.md`; `reviews/avif-exif.md`, "Addendum" | The owner's: merge, an `SDR` preset beside `HDR`, export again. The Madagascan flower beetle's source must be restored first |
| 56 | (Found by row 55) Strehl's AVIF exports are standard files any reader opens | Since 2026-11-21 the Exif item of a plain AVIF export was stored in two pieces, which ffmpeg 8.1.1 refuses; on the site's scripts that blocks the HDR photographs. Now one piece (`STREHL_AVIF_EXIF`, on): only `iloc` and `meta`'s size change, 8 bytes smaller; pixels, AV1 payload and Exif bytes identical (MEASURED by the review) | `avif-exif.md`; `reviews/avif-exif.md` | In candidate 14. Exports written before it stay unreadable by ffmpeg until exported again |

### 14.8 The night of 2026-12-15

Added on 2026-12-15. Rig night 6 ran on the owner's "sure" from 02:23 to 03:07: the settle probe and two
fan-off arms; the step pair (its part 2) was not run. A bathroom fan across the hall, on for every
earlier rig night, was off (the owner's word). The records are as in 14.7.

| # | What was said | What is true | Where it was established | Rank or wording |
| --- | --- | --- | --- | --- |
| 57 | Row 46: the settle is 15 minutes; the probe would say whether it can be shorter | After a 5.3-minute forced furnace run the beetle's frames were soft at 7 and 9 minutes and still from 11 (MEASURED). The analysis proposed 13 minutes; the review overturned it: the scarab's records show a loss lasting to 12.3 minutes after one stop and not gone by 14 after another, night 6's boundary coincides with the lamp's first minutes (lit 7 minutes after the stop), and a long run on a cold morning was never tested | `rig-night6.md`, Part 1; `night6-analysis.md`, section 2; `reviews/night6-analysis.md`, section 2 | The settle stays 900 s. The right rule is "after the machine stops", which nothing in the product can see today |
| 58 | (The owner's note) the bathroom fan, on for every earlier night, may shake the stand | Read at each area's own best focus over three nights, the fan-off night is within 0.5 % of the two fan-on nights along y against x and within 1.5 % overall; the two fan-on nights differ as much from each other. A steady smear the size of the furnace's after-stop smear would have shown; a smaller one cannot be ruled out (MEASURED / ARGUED by the review; the analysis said only that the data cannot tell) | `night6-analysis.md`, section 3; `reviews/night6-analysis.md`, section 4 | No sign it matters. Leave it off on capture nights; a same-night test only if the owner wants it on |
| 59 | (Frame-blur round 17) night 5's ordinary Start was soft in its first 25 seconds, 15 minutes into its settle | Against its own retake 17 s later the loss is in plane 1's member 1 and less in member 2, gone by member 3: a ring-down of a few seconds at the Start, not the furnace's decay tail (MEASURED by the review). The product path's own start on night 5 was still (MEASURED by the lane). Cause unknown (the approach move, the first actuation after 15 idle minutes: UNVERIFIED) | `frame-blur.md`, round 17 (not reviewed on its own); `night6-analysis.md`, 2.5; `reviews/night6-analysis.md`, 2.6 | No item rests on it. The product's retake caught it. A rig test is listed |
| 60 | (The analysis) larger savings than a shorter settle: a hold standing between stacks; no settle when the furnace has not run | A hold standing across a session's stacks pays the settle once: supported by the records (night 5's stand held from 02:31 to 03:32 through ten arms, every report silent), not built. No settle when the furnace has not run: not supported, since the settle also warms the lamp and the hold program does not keep a record of the last run | `reviews/night6-analysis.md`, section 6 | The first is a build item for the owner's word; the second waits on the lamp question (row 61) |
| 61 | (Found by the review) the lamp is settled when a capture starts | The lamp's first minutes coincide with softer frames twice: night 6's P1 and P2 also lose 2 to 5 % of detail in every direction, and night 5's A1, shot in its lamp's first 4 minutes, reads 1.4 % low (MEASURED); that the lamp causes it is not shown | `reviews/night6-analysis.md`, sections 2.1, 2.2 and 4 | Suspected, unshown: a rig test is listed |

### 14.9 The evening of 2026-12-15

Added on the evening of 2026-12-15. Candidate 15 (candidate 14 and Relief) was installed on the PC at
20:25 and is on main (d54de24be); the Pi is unchanged since candidate 10. The records are as in 14.7.

| # | What was said | What is true | Where it was established | Rank or wording |
| --- | --- | --- | --- | --- |
| 62 | Row 49: D3 and D4 are pairs for the owner, nothing built | The owner: "I would make it an option in Develop. it's a tradeoff." D4 is built as Relief, one control in Develop under Glints, off by default and set per photograph; its value in `<name>.strehl-relief.json`, never in a recipe or preset. Off, every export equals candidate 14's byte for byte bar the time stamp (MEASURED). At 1.00 it gives the approved look on the scarab and the harlequin (within 2 and 3 codes); the ground keyed to black stays code 0 at full size; the cost is the darkest body tones, the weevil's black band turning to blue-grey grain (fine noise 1.75 to 3.18 codes rms). With it on: opening about 1.5 s longer, the fit view about 30 updates a second against 55 on another slider, exports 2.1 to 2.9 s and 0.8 to 1.4 GB more (the lane's cells). D3: the owner keeps today's hue (relayed by the root) | `relief.md`; `reviews/relief.md`, three rounds; `integration.md`, "Candidate 15"; `briefs/relief.md` | D4 ships as an option, never a default (the refusal of a body lift stands). D3 not built |
| 63 | Row 50: the gain map's rule 51 timing owed | Measured on the candidate 14 package, 36 runs: one "Both" file costs 1.57 to 1.81 times one SDR export and is 12 to 25 % quicker than the SDR and HDR files written separately (DERIVED from separate runs); at full size it peaks at 6.3 to 6.5 GB private against 4.5 to 4.7 GB (MEASURED; not independently reviewed) | `d6-gainmap-timing.md` | Still off; only the owner's look at the shadows is left |
| 64 | Row 60: a hold kept across a session's stacks is supported, not built | Built (lane `session-hold`) and reviewed "fit after named changes": a settle raised while a hold is kept is not waited (MEASURED); a Start whose warm-ups outlast the kept time pays the full settle or is refused; and, for the owner's hold, which runs on the PC, a PC put to sleep or shut down while a hold is kept leaves the heating held until Strehl next runs (ARGUED). The last applies to today's installed build too, during a stack or a stand | `session-hold.md` and `reviews/session-hold.md` on `impl/session-hold` and `impl/review-hold2` (not on main) | C8: in a fix round; the PC and the Pi together, then a rig acceptance night |
| 65 | Row 61: the lamp's first minutes are suspected of softening frames | Rig day 7, session 1: a cold lamp with a cold camera was not softer in its first minutes; the re-lit lamp's phase was the softest of the day; a cold camera moved the four-shot positions more (0.22 to 0.26 px rms against 0.11 to 0.16). The day's still null was softer than night 6's, so the day cannot settle it. A first look, UNVERIFIED and not reviewed | `rig-day7.md`, session 1 | Open; the Start's ring-down (row 59) was not tested (session 2 not run) |
