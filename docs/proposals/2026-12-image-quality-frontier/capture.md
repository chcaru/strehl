# Strehl image-quality frontier: capture

Part of [the image-quality frontier plan](../2026-12-image-quality-frontier.md) (2026-12-10). Nothing
here is implemented. Evidence labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.

**Status on 2026-12-13** (the plan's sections 14.4 and 14.5; records in
[experiments/frontier-impl-2026-12-10/](../../../experiments/frontier-impl-2026-12-10/README.md)):
- C6: built, on (a bug fix; `c6.md`).
- C8: built. A hold runs only where a rig defines one; the owner's heating hold runs on every capture,
  settles 120 s, and is put on again when the desktop that held it is lost (`c8a.md`, `c8b.md`,
  `hold-state.md`, `rig-night4.md`). On the beetle the running furnace smeared every frame and frames
  read still 10 to 12 minutes after it stopped; the mechanism is still not known (plan 14.4, row 33).
- C1, C2, C3: built behind the desktop's `capture-plan.json` (`plan.exposure`, `plan.step`,
  `plan.stillness_probe`), all off (`c1.md`, `c3c2.md`, `step-gap.md`). C1 as built never lengthens the
  shutter at base ISO (plan 14.1).
- C5: built, off (`capture-lamp.json`; `c5.md`).
- C4, C7: not started.

## 2. Capture

Evidence for this section: [exposure.md](../../../experiments/frontier-2026-12-10/exposure.md) (sensor,
lamp, stillness, the capture model, what two stacks hold),
[rig.md](../../../experiments/frontier-2026-12-10/rig.md) (the night's captures and how to repeat them),
[fusion.md](../../../experiments/frontier-2026-12-10/fusion.md) section 3.7 and 5.9 (density, the step),
[optics.md](../../../experiments/frontier-2026-12-10/optics.md) section 3 (aperture) and
[photometric.md](../../../experiments/frontier-2026-12-10/photometric.md) (the lamp's ripple). Scripts
under `experiments/frontier-2026-12-10/rig/` and `exposure/`.

The measured facts the items rest on (A7CR, the owner's lens with the 2x converter, the owner's lamp,
night of 2026-12-10, all MEASURED):

| Fact | Value |
| --- | --- |
| Gain | 0.400 DN per electron at ISO 100 (1.287 at 320, 3.29 at 800, 13.16 at 3200), from the green sites; good to about 2 %. The values for ISO 400 to 640 are interpolated |
| Read noise, from darks (rms over sites) | 3.3 e- at ISO 100 (the bulk of sites 2.8), 3.0 at 320, **1.4 at 400**, 1.4 at 500 and 640, 1.3 at 800, 1.2 at 3200. The low-noise conversion gain switches on between ISO 320 and 400 |
| Group cadence | the typical four-shot group takes 4 T + 3.1 s from 0.4 s up, within 0.2 s (4.89 s at 0.4 s, 7.15 s at 1 s, 11.1 s at 2 s, 15.8 s at 3.2 s; the overhead falls from 3.3 s to 3.0 s over that range), and 4.64 s at 1/4 s; now and then a group takes 2 s longer (two of six in one 0.4 s series); a single RAW takes T + 1.6 s |
| Shutter open, share of capture time | 0.22 at 1/4 s, 0.33 at 0.4 s, 0.56 at 1 s, 0.72 at 2 s, 0.81 at 3.2 s, 0.84 at 4 s |
| Blur inside one exposure, house asleep, heater off (signal power kept against 0.4 s, B1 / B2) | 0.994 / 0.987 at 1 s, 0.992 / 0.982 at 3.2 s, 0.990 / 0.975 at 4 s, 0.91 / 0.86 at 15 s |
| The same with the furnace running, house asleep (against the furnace-off groups of the same series) | 0.972 / 0.886 at 1 s, 0.977 / 0.910 at 3.2 s |
| Drift between a group's members (y, rms about the group's mean, the stillness probe's unit) | 0.06-0.09 px up to 1 s, 0.20 px at 3.2 s, 0.33-0.39 px at 4 s |
| Where the shots of a group land against the first (y, rms, members 2 / 3 / 4, from the RAWs of seven captures) | 0.15 / 0.23 / 0.25 photosite at 1/4 s; 0.12-0.19 / 0.19-0.30 / 0.22-0.33 at 1 s; 0.17-0.30 / 0.32-0.43 / 0.38-0.47 at 2 to 3.2 s; x is a third to a half of y. A member more than half a photosite from its place: 5 % of groups at 1/4 s, 0 to 18 % at 1 s, 15 to 36 % at 2 to 3.2 s |
| Signal contrast two stacks of equal light carry (1 s on every fourth plane against 1/4 s on every plane; one member, below 0.25 cycles/px) | the same within about 8 % (0.96 / 0.97 in B1 / B2 measured, 0.92 from the sensor model); the 1/4 s stack took 2.55 times as long |
| Two stacks of equal capture time (3.2 s at step 13 against 1 s at step 6) | signal contrast per plane at 3.2 s is 0.99 / 0.98 of the 1 s stack's (B1 / B2, one member); the 3.2 s stack collects 1.4 times the light per capture second, which a matched estimate could turn into 1.1 to 1.4 times the signal-to-noise power (measured noise against modelled) |
| The same pair rendered by the engine (fold only, default four-shot handling) | signal-to-noise power 2.06 / 1.44 / 2.29 in B1 / B2 / B3 on 11 tiles, 1.45 / 1.20 / 2.99 on 99; noise on blank lit tiles 0.20 / 0.26 / 0.42 where the light gives 0.68; the gate refused 107 of 121 groups at 1 s and 24 of 56 at 3.2 s |
| Lamp output | 0.10 to 0.3 % rms between frames when settled; unsettled twice tonight: 1 to 2.6 % rms from at least 01:46 to 03:19 (cause not established), and 1.7 % rms (steps to 6 %) for less than 7.5 minutes straight after an off-on cycle; the same over the whole frame; colour steady to 0.2 % |
| Lamp ripple | 120 Hz, 1.5 to 3.2 % of the level; bands of 0.19 % at 1/15 s, 0.34 % at 1/100 s, 0.96 % at 1/160 s; none at 1/4 s and longer |
| Focus repeatability | the lens returns to a position within about 1 unit (sd 0.76 over 8 visits); after excursions of 2000 units it returns 1.3 to 1.9 units short and the image stays shifted 1.4 to 1.8 px |
| Stored size of one RAW | 44-53 MB at ISO 100 on this subject, 64-66 MB at ISO 800, 76-77 MB at ISO 3200 |

**Corrections to this table (2026-12-11, from the implementation's reviews; the plan's section 14
lists them).** (1) Blur rows: the figures are means over six groups. One probe carries at least
+-0.024 in B2, so the quiet rows are flat within that; the 15 s row cannot be confirmed (against 1/4 s
no tile is unclipped in both, against 4 s it reads within one probe's error). (2) The furnace at 3.2 s
fits a blur of 0.25 px and keeps 0.900 of the fold-free B2 spectrum; on the day's `C-hold` series it
kept 0.90 +- 0.03 at 3.2 s and 0.88 at 0.4 s against a settled heater-off phase, and the stand took
about eight minutes to settle after it stopped. (3) Where the shots land: re-read with the engine's
estimator, member 3 of the 3.2 s repeat groups moves by about 0.03 photosite; the shares do not move.
Sources: [c3c2.md](../../../experiments/frontier-impl-2026-12-10/c3c2.md) and
[reviews/c3c2.md](../../../experiments/frontier-impl-2026-12-10/reviews/c3c2.md) (second review,
question 6), [reviews/c8b.md](../../../experiments/frontier-impl-2026-12-10/reviews/c8b.md) ("Step 6
after rework"), exposure.md 2c, 2d and 5 as corrected.

### C1. Expose by capture time: base ISO and the longest shutter the night allows

**What the owner will see.** Less grain where grain shows, in dark cuticle and smooth tone, for the
capture time spent. A four-shot group at 3.2 s collects 3.2 times the light of a group at 1 s for 2.2
times the capture time, and 12.8 times the light of a group at 1/4 s for 3.4 times the time. Where the
step can be widened (C2) the time comes back. Fine detail on well-lit texture is not expected to change
with light. With the engine as it is there is a second gain: a stack whose groups are dim loses most of
its four-shot groups at the gate (P4), and a fully exposed one keeps them.

**Mechanism.** A stack is photon-limited, and between exposures the camera collects nothing. A four-shot
group costs `4 T + 3.1 s`, so the share of capture time with the shutter open is
`d(T) = T / (T + 0.78 s)`: 22 % at 1/4 s, 56 % at 1 s, 81 % at 3.2 s. Per scene point and band, what a
stack holds per capture second is (DERIVED, exposure.md section 3)

```text
SNR_b / time  is proportional to   eta_b * e * M_s(T)^2 * d(T) / (1 + r^2 / (e T))
```

with `e` the electrons per second a tone delivers, `r` the read noise, `M_s(T)^2` the power kept through
the motion inside one exposure, and `eta_b` the share of what the planes hold that the fold delivers
(F2: about a half today). **The focus step is not in the expression**: at a fixed shutter time halving
the step doubles the planes, the time and the signal together. Shutter time and plane count are one
currency, light per unit of depth, and the shutter is the cheaper of the two because every group pays
the camera's 3.1 s: 3.2 s instead of 1 s gives 3.2 times the light for 2.2 times the capture time, where
3.2 times the planes at 1 s costs 3.2 times the time. Whether the time can be had back by a coarser step
is C2's question: on this subject at this focus the step could go from 6 to 13 units, but a product
stack is already stepped near the limit (20 units here), and for it the trade is light against time.
With the furnace off the measured `M_s^2` is nearly flat in shutter time (0.987 at 1 s, 0.982 at 3.2 s,
0.975 at 4 s in B2); a running furnace lowers it to about 0.89 to 0.91 at 1 s and at 3.2 s alike (C8),
so the shutter time does not choose between the stand's two states. Raising the ISO to shorten the
exposure throws light away: read noise matters only for tones under about 50 electrons a frame, and ISO
125 to 320 have ISO 100's read noise with less headroom. The low-noise range starts at ISO 400 (1.4 e-
against 3.3).

Today the calibration caps its long frame at 1.3 s (`capture-measure.rs`, `LONG_MAX_S`), the planner's
"Body first" advice and its stillness hold are off by default, and the stillness check reads live view,
which shows twice the up-down motion the RAWs have (`capture-stillness.rs`, module notes). Recent product
stacks were shot at 1/4 s to 1 s.

**Correction (2026-12-11).** The 1.3 s cap is on the survey's measuring frames, not on what the plan
takes. The survey extrapolates the full exposure from its long frame without a cap (`strehl survey`,
`base_s = t_long * 0.8 / body_top`), and today's fill takes the offered shutter nearest it
(`fill_with`: `advice.accept.code`, or the highlight pass's `base_code`, the same shutter). VERIFIED by
reading the code. The specification below caps every candidate at that same full exposure. So, on a
survey at base ISO, C1 as built never chooses a longer shutter than today's: it keeps today's or, on
measured motion, a shorter one (MEASURED in
[reviews/rework-c6-c1.md](../../../experiments/frontier-impl-2026-12-10/reviews/rework-c6-c1.md),
finding S1). What C1 promised, what it does and what would have to change are in the plan's section
14.

**Evidence.**

- Cadence, stillness, sensor: MEASURED (table above; `rig/cadence.py` from the host's journals,
  `rig/single.py`, `exposure/ptc.py`). The model: DERIVED.
- **Equal light, MEASURED** (exposure.md 4a; `rig/planphotons.py compare`, 45 tiles of the scarab's
  head). `dense-f8` at 1 s reduced to every fourth plane (31 planes, 223 s of capture) against
  `dense-f8-quarter` at 1/4 s on all 121 positions (569 s). The unit is fold-free: per tile and band,
  the sum over planes of one member's signal contrast power over one plane's noise power, the noise from
  the sensor model. The quarter-shutter stack reads 0.96 [0.94, 0.98] / 0.97 [0.95, 0.98] of the 1 s
  stack in B1 / B2 and took 2.55 times as long: 0.38 per capture second. What that measures is narrow:
  the summed contrast is the same and read noise is small. The unit's signal term reads a few percent
  high on the darker stack (far from focus the quarter stack reads more in 34 and 37 of 45 tiles;
  MEASURED by the reviewer, not independently checked,
  [review](../../../experiments/frontier-2026-12-10/review.md), claim 2), and the sensor model alone
  gives 0.92, so the honest figure is 0.92 to 0.97. The unit works on a half-resolution lattice: it has
  no band above 0.25 cycles/px, and the third figure the record prints is an alias band and is dropped.
- **Equal time, MEASURED** (exposure.md 4b, 29 tiles). `dense-f8` (1 s, step 6, 121 planes, 872 s)
  against `dense-f8-long` (3.2 s, step 13, 56 planes, 890 s). Signal contrast per plane at 3.2 s is 0.99
  / 0.98 of the 1 s stack's in B1 / B2: the blur inside the longer exposure costs 1 to 2 % below 0.25
  cycles/px (the reviewer's full-resolution pair unit agrees, 0.996 / 0.974, and is undetermined above
  0.30 cycles/px: pooled 0.83, interval -1.8 to 3.0). The 3.2 s stack collects 1.4 times the light per
  capture second (duty cycles: 1.45). In the unit that is 1.41 / 1.40 with the noise from the sensor
  model and 1.33 / 1.24 with the noise measured on each tile's defocused planes (1.30 / 1.13 with the
  reviewer's pooling); the long stack's planes are 6 to 12 % noisier than photon statistics and the
  cause is not separated. This is a ceiling for an estimate that uses every plane, not a measurement of
  a picture, and the equal time rests on the step going from 6 to 13.
- **The control that failed, and what replaced it.** The first version of the unit took its noise from
  `auto - cross` of one member's two green lattices, the tile's median over planes. On the equal-light
  pair it read 1.07 / 1.38 / 1.35, which cannot be. Plane by plane, that term rises 1.9-fold (B1) to
  19-fold (B2) at a tile's in-focus planes: it holds scene content the two lattices do not share. The
  noise now comes from the sensor model, checked on defocused planes only (4.15 / 3.87 / 3.85 measured
  against 4.24 modelled for quarter over full shutter; 0.34-0.36 against 0.32 for 3.2 s over 1 s).
- **What the unit cannot see, and what the engine says.** The unit reads one member of each group and
  knows nothing of the fold. In the engine (fusion.md 3.9: repeat groups of a still scene, each rendered
  as its own plane), two gate-assembled 3.2 s planes differ by 1.2 to 1.4 times the pipeline's noise
  below 0.2 cycles/px and by 1.7 to 2.3 times from 0.20 to 0.35: a plane of well-lit texture carries an
  error that is a fixed share of its signal (0.04 to 1.6 % of the signal power from 0.15 to 0.35
  cycles/px; ARGUED to be the cubic pull at the group's assembly, items
  [P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)
  and P3), and more light does not lower it. DERIVED from that for 3.2 s against 1 s at equal capture
  time: 1.18 to 1.27 below 0.15 cycles/px, 1.16 to 1.20 at 0.15 to 0.20, 0.88 to 1.05 from 0.20 to 0.35,
  where light alone gives 1.44. That error is 18 to 34 dB under the texture it rides on and is not
  visible grain; where grain is visible (shadows, smooth cuticle) the signal is weak and the plane stays
  photon-limited (ARGUED: no dark textured tile was in that scene). The fusion lane's raw route, which
  does not register members at all, shows the same thing more strongly (at equal light the 1/4 s stack
  beats the 1 s stack 2.3-fold from 0.23 to 0.30 cycles/px). **So the exposure rule buys what light
  buys: less noise where noise shows. It does not buy finer detail on lit texture.**
- **The same pair rendered by the engine, MEASURED**
  ([engine-pair.md](../../../experiments/frontier-2026-12-10/engine-pair.md); `rig/enginepair.py`; 16
  renders at the desktop's settings, restoration off unless said; author-run, not reviewed). Each stack
  folded as its even planes and as its odd planes. Long over dense, signal-to-noise power in B1 / B2 /
  B3: 2.06 / 1.44 / 2.29 on 11 strictly chosen tiles and 1.45 / 1.20 / 2.99 on 99 widely chosen ones;
  delivered signal amplitude 1.02 / 1.06 / 1.11; as shipped, 2 to 4 times. On blank lit tiles the long
  stack carries 0.20 / 0.26 / 0.42 of the dense stack's noise power, where the light alone gives 0.68.
  Most of this is not light. At 1 s the gate refused 107 of 121 groups (65 "offsets unmeasurable", 17
  read as zeros), rebuilt 51 at 1.51 times an assembled plane's variance and folded 56 as one shot of
  four. At 3.2 s it refused 24 of 56 and rebuilt all of them at 1.04 times. With every group folded
  alike (first shots only) the blank-tile noise ratio is 0.75 / 0.72 / 0.74, the light's within the unit
  (0.68, DERIVED from the open shutter time). The 1 s stack as the engine renders it reads 0.6 to 0.9 of
  its own first-shots-only render in signal-to-noise on detail, and its blank tiles are noisier than the
  first-shots render's (1.06 / 1.19 / 1.46). On detail below 0.30 cycles/px a split into half-stacks
  reads the difference between plane sets more than noise (review, claim 1); the blank-tile figures do
  not have that weakness. **So today the longer shutter wins by more than its light, because dim groups
  fail at the gate.** With the gate repaired (P4) the expected gain is the light's on smooth and dark
  tone; on lit fine texture it is UNVERIFIED (DERIVED above: little).
- Not measured: a product stack shot by this rule against the same subject shot as today's planner
  would shoot it, both rendered and looked at in the shadows. That pair is the acceptance.

**Specification.**

1. *Camera profile.* Add to the camera's data profile (not to code): read noise and gain per ISO, the
   ISO at which the low-noise conversion gain starts, the cadence model (`overhead_s_per_shot`,
   `group_floor_s`), and full scale. The A7CR's values are the table above (`overhead_s_per_shot` 0.78,
   `group_floor_s` 4.6, low-noise from ISO 400). A camera without a profile gets the conservative
   default: ISO as set, cadence `4 T + 4 s`.
2. *Candidates.* From the calibration's test pair the planner knows `t_full`, the ISO 100 shutter that
   puts the body's top (highlights set aside) at 0.8 of full scale (`strehl survey`, `census`, the
   `accept` and `body_first` advice), and `e`, the electrons per second of the body's lower quartile.
   Candidates are every camera shutter `T <= min(t_full, shutter_max_s)` at ISO 100 and, for each, the
   same exposure at the profile's low-noise ISOs (400 and up on this body) with `T` shortened in
   proportion, and ISO 400 at the same `T` wherever the body's top stays under 0.8 of full scale there
   (a subject whose full exposure at ISO 100 is at least two stops beyond the shutter cap).
3. *Choice.* For each candidate compute `Q = M_s(T)^2 * d(T) / (1 + r(ISO)^2 / (e T))`, with `M_s` for
   the finest band that carries signal at the working aperture (R1 gives the cutoff) from C3's
   measurement. Take the candidate with the largest `Q`; among candidates within 3 % of it take the
   shortest `T` (less exposed to a single disturbance, and less drift between a group's members). ISO
   values between base and the low-noise switch are never candidates.
4. *Without a stillness measurement* the planner assumes the quiet curve measured here (B2: 0.987 at
   1 s, 0.982 at 3.2 s, 0.975 at 4 s). A furnace or other fast disturbance lowers every shutter time
   alike (0.89 at 1 s, 0.91 at 3.2 s, MEASURED) and so does not change the choice; it is C8's business.
5. *Caps.* `LONG_MAX_S` becomes the profile's `shutter_max_s` (4 s for this rig; 15 s lost 14 % even
   asleep). The aperture arms' cap follows it.
6. *A longer group gives the stand more time to move between shots.* From the RAWs of seven captures
   (P4): the second, third and fourth shot sit 0.12 to 0.19 / 0.19 to 0.30 / 0.22 to 0.33 photosite from
   their places at 1 s and 0.17 to 0.30 / 0.32 to 0.43 / 0.38 to 0.47 at 2 to 3.2 s, and a shot is more
   than half a photosite off in 0 to 18 % of the groups at 1 s against 15 to 36 % at 2 to 3.2 s. Today
   the engine refuses such a group and rebuilds it at 1.04 to 3.3 times the noise (P4). So until P4's
   assembly is in, a longer shutter pays for its light with more rebuilt groups; and at the other end a
   dim group cannot be measured by the engine at all and is folded as one shot. The planner therefore
   shows, for the chosen `T`, the share of groups it expects to have a member past a quarter and past
   half a photosite (from C3's member offsets) beside the light gained, and the acceptance below counts
   both. No cap is set by rule: the stand, not the shutter, decides, and P4 changes what a displaced
   group costs.
7. *What the long base clips* goes to the highlight ladder as today (N13, N15); the ladder's rungs are
   short and cost little capture time (C5 says which rungs the lamp allows).
8. *Desktop.* The Exposure step shows the choice as a ruled readout: shutter, ISO, the share of capture
   time collecting light, the stillness figure and when it was measured, the share of groups expected to
   be rebuilt, and the next-best candidate with its cost in percent. The owner can hold any exposure by
   hand, as today.
9. *Switch.* `plan.exposure = by-capture-time | as-today` in the desktop's settings, default
   `as-today`. Agreed by the owner on 2026-12-10: it is built behind the switch now and becomes the
   default only when P4's work on the gate is in and the acceptance below, a rendered equal-time pair
   on the owner's rig, is met.

**Amended (2026-12-11): the rule as built and ruled.** Lane c1 built steps 1 to 9 behind
`plan.exposure`; its reviewer reworked it twice on the root's rulings
([c1.md](../../../experiments/frontier-impl-2026-12-10/c1.md);
[reviews/c1.md](../../../experiments/frontier-impl-2026-12-10/reviews/c1.md), "Rework" and "Second
rework"; re-checked in
[reviews/rework-c6-c1.md](../../../experiments/frontier-impl-2026-12-10/reviews/rework-c6-c1.md)).
Where this list and the steps above differ, this list holds.

- Step 1. The camera profile is one TOML file per camera model, `crates/strehl-core/profiles/<model>.toml`
  (read by `strehl_core::profile`; the noise model's figures and P6's filled rows share it), and a
  user's own `capture-camera.toml` beside `capture.json` in the same form
  ([integration.md](../../../experiments/frontier-impl-2026-12-10/integration.md), "One camera data
  profile"). `shutter_max_s` is not in it: a cap is a property of the stand, not the camera.
- Step 3, a floor on detail. No candidate longer than today's shutter is admitted unless its B2
  amplitude, less one honest error of the probe, is at least 0.97 of today's (`DETAIL_LINE`; the
  estimate alone let a noisier probe buy a longer shutter). The highlight groups' time is part of
  `d(T)`.
- Step 3, never less light than today without a reason. Today's exposure is always a candidate, past
  the cap or not. A shorter one is chosen only when a probe shows, beyond its error, that today's loses
  detail against it, and the plan says so in one sentence with the light given up.
- Step 4. No curve from this stand is assumed for another: with nothing measured the rule assumes no
  loss up to 1.3 s and the plan says the stillness is not measured. A probe counts only for the lens,
  aperture and focus position (within 1000 lens units) it was taken at.
- Step 5. The cap is the longest shutter this stand has measured (the stand's record in the lens
  memory), never under the calibration's 1.3 s. The probe may run at up to twice that while no loss is
  shown. The survey's shutters are planned to fit 90 % of its 360 s limit, and the calibration's added
  time is shown before it starts.
- Steps 2 and 3 together cap every candidate at the full exposure. On a survey at base ISO that is
  today's shutter, so the rule can only keep it or shorten it (plan, section 14).

**Acceptance.** Controls first: (a) the same stack against itself decimated to every second plane must
read half, within 5 %; (b) two interleaved halves of one stack must read 1.00 within 3 %; (c) the
equal-light pair must read 1.00 within 6 % in the fold-free unit (the control that caught the first
estimator). Then, on two subjects, two product stacks of equal capture time over the same depth, one as
today's planner would shoot it and one by C1, **rendered by the engine**: on the darkest third of the
subject's tiles and on its smooth tiles, noise power at matched delivered signal at most 0.85 of
today's (1.2 to 1.4 MEASURED in what the stack holds); on lit textured tiles B1 to B3 signal amplitude
not below 0.97 of today's and noise not above 1.05; the share of groups not assembled stated for both.

**Cost.** No render cost. Capture time unchanged by construction. One profile file and the planner's
candidate loop.

**Risks.** A single disturbance spoils a longer frame (the error correction retakes it; the cost of a
retake grows with T). A coarser step with a longer shutter is safe only down to C2's limit. Warm-up
drift does not change (same capture time). Dark signal at 3.2 s is 0.15 to 0.45 DN and hot sites are
negligible (MEASURED).

**Falsified by.** The rendered pair showing no less noise in the shadows and smooth tiles (under 1.1
times in signal-to-noise power there) once P4's gate work is in, or fine detail on lit texture falling
by more than 3 %.

**Depends on / interacts with.** C2 (the step), C3 (supplies `M_s` and the member offsets), P4 (what a
plane of lit texture is limited by, and the cost of a refused group), F2 (`eta`), C5 (rungs), C8 (the
furnace), R1 (the finest band with signal).

### C2. The step from the measured through-focus width

**What the owner will see.** A step that comes from the stack's own optics instead of a depth-of-field
formula: no detail lost between planes at wide apertures, and an honest price for every extra plane.

**Mechanism.** A detail of spatial frequency `f` is carried by the planes within its through-focus
coherent width `s`, which shrinks as the frequency rises. `s` is the sigma of the amplitude's
through-focus curve, `h(z) = exp(-z^2 / 2 s^2)`, the fusion lane's "coherent width"; the power curve's
full width at half maximum is 1.67 `s` and the planes' worth a band holds is 1.77 `s` over the step.
Under the election the step also sets how far the elected plane can sit from focus: at worst half a
step, which costs `exp(-(step / 2 s)^2 / 2)` of the finest band's amplitude (DERIVED, fusion.md 5.9): 2 %
at a step of 0.45 `s`, 9 % at 0.9 `s`, 19 % at 1.3 `s`. Planes denser than that are not wasted: they are
light (C1).

**Evidence.**

- MEASURED by the fusion lane (fusion.md 3.3, 3.7): the finest band's coherent width is 18 lens units at
  f/8 near focus 22,600 (the butterfly: 2.3 planes of 8 units), 12 units wide open on the green scarab
  near 20,000 (1.7 planes of 7 units), and 43 to 45 units at f/8 near focus 56,500 (tonight's scarab
  head, 0.19 to 0.25 cycles/px, the finest band the optics pass there; 67 units at 0.09). So 8 units on
  the butterfly and 20 units on tonight's product stack are both about 0.45 `s`, and 7 units wide open
  is 0.6 `s`: **the wide-open stacks are the ones stepped too coarsely.**
- MEASURED on tonight's dense stack and on the butterfly by decimation (fusion.md 3.7): each halving of
  the step buys the election 1.5 to 1.85 times and a matched estimate 1.5 to 1.95 times in
  signal-to-noise power, from 48 units down to 6, with no sign of saturating. Planes are photons for
  both estimators; the matched estimate carries about half the election's noise at every density, and a
  matched estimate from every second plane equals or beats the election from every plane.
- The width in lens units changes threefold between mid focus and close focus on this lens, so no fixed
  step is right. It must be measured per session.

**Specification.**

1. The calibration's sweep measures, per aperture arm, the coherent width `s` of the finest band that
   carries signal (the fusion lane's estimator, fusion.md 3.3 and 5.2: the coherent through-focus power
   of a band on tiles, fitted as a Gaussian; tiles on surfaces that do not slope more than a tenth of
   `s` across the tile, or with the tile's own depth range removed first: the rig record notes a
   5482-unit "width" read from 256 px tiles on tonight's steeply sloped head).
2. Step offered: `0.45 s` rounded down to the lens's grid, as the default. The Calibrate step shows the
   width, the step, the plane count and the capture time at C1's exposure.
3. A finer step is offered as what it is, more light per unit of depth at the group's fixed cost: the
   readout shows the capture time of "half the step" beside "the next longer shutter" so the cheaper one
   is plain (four planes at a quarter of the shutter cost 2.6 times the time of one plane at the full
   shutter: 4 x 4.64 s against 7.15 s). When the shutter is at its cap (C1), a finer step is the only way
   to more light and the planner says so.
4. The span runs past the nearest surface that matters by red's focus offset at that focus distance
   plus one coherent width: about 25 units near focus 22,600 (7 + 18) and 76 to 104 units near 56,500
   (33 to 37, plus 43 to 67). Red is sharp at larger lens units than green and larger units focus
   closer on this lens, so the extension is at the near end
   ([F3](fold.md#f3-red-and-blue-at-their-own-focus); DERIVED from the two lanes' tables). The election
   only softens red there; a matched window would lose it.

**Acceptance.** Control first: a stack decimated to twice the offered step must lose B3 amplitude (if it
does not, the width was overestimated or the band holds no signal). Then, on a dense stack decimated in
software to the offered step: B3 signal amplitude of the merged result at least 0.97 of the dense
stack's, on two subjects and two apertures, under the fold that ships.

**Cost.** None at render time. The sweep exists; the estimator runs on its frames.

**Risks.** A sloped subject inflates the width (step 1's guard). A band with no signal gives no width
(the estimator must report "no signal" and fall back to the next band down).

**Falsified by.** Detail lost at `0.45 s` that is present at half of it.

**Depends on / interacts with.** C1, F1 (the same through-focus fit), F2, F3 (the span), R1.

### C3. Stillness measured from RAWs, per exposure

**What the owner will see.** A stillness figure that matches what the stack will hold, taken in half a
minute, replacing a live-view estimate that is twice too cautious in one direction and blind to what a
3 s exposure does.

**Mechanism.** The two green lattices of one RAW see the same scene through the same exposure with
independent noise. Their cross-spectrum is the signal power in a band, free of noise bias. The ratio of
that power between a long exposure and a short one of the same scene is `M_s(T)^2`, the power the motion
inside the exposure removed. One member suffices, so drift between members does not enter; the members'
measured offsets give the drift separately.

**Evidence.** MEASURED tonight with exactly this estimator (exposure.md section 2c; `rig/single.py`): six
groups per setting give +-0.001 to +-0.003 asleep and +-0.014 awake; the same shutter against itself
reads 1.000 +- 0.002.

**Correction (2026-12-11).** Those +- figures are standard errors of a mean over six groups. One probe
(one long group against one short) carries about +-0.025 in B2 (at least +-0.007 / +-0.024 in B1 /
B2), and it resolves a blur from zero only from about 0.18 px at two sigma. The lattice ratio also
reads blur about 3 % low here, because detail above 0.25 cycles/px folds into the two green lattices.
And it is a ratio: a disturbance faster than the short exposure blurs both exposures alike and cancels.
On the day's `C-hold` series the running furnace cost 0.90 +- 0.03 of B2 at 3.2 s and 0.88 at 0.4 s
against a settled heater-off phase, and this probe read "no measurable difference". MEASURED:
[c3c2.md](../../../experiments/frontier-impl-2026-12-10/c3c2.md) ("Rework after review", finding 4;
"What this changes in the research round's numbers"),
[reviews/c8b.md](../../../experiments/frontier-impl-2026-12-10/reviews/c8b.md) (section 5 and "Step 6
after rework"). So "a stillness figure that matches what the stack will hold" holds for motion slower
than the short exposure only.

**What the probe found tonight: the furnace (MEASURED, exposure.md 2d; `rig/furnace.py`,
`rig/furnace_an.py`).** One continuous series of thirty 3.2 s groups at one focus position, the house
asleep, the heater switched from off to its normal mode part-way and the thermostat's state logged
every six seconds. Against the seven settled furnace-off groups, the nineteen furnace-on groups keep
0.977 of B1 and 0.910 of B2 signal power (0.966 / 0.881 in the first six groups after the start,
0.982 / 0.924 after; against all ten furnace-off groups 0.982 / 0.925). The step is at the furnace's
start (B2 per group: 1.072 before, 0.919 and 0.858 after), and the furnace-on groups scatter more. The
loss is the same for detail along x and along y and fits one Gaussian blur of 0.23 to 0.24 px; 43 of 45
tiles lose (MEASURED by the reviewer, not independently checked). (Corrected 2026-12-11: 0.25 px with
the lattices' folds modelled, 0.900 of the fold-free B2 spectrum; exposure.md 2d.) That equals the
difference between the earlier "house awake" and "house asleep" series at 3.2 s (0.977 / 0.927),
which is ARGUED to have been the furnace too: its state that hour was not recorded. The drift between a
group's members does
not change. A second series of forty-four 1 s groups through another furnace start reads the
same: 0.972 of B1 and 0.886 of B2 with the furnace running (28 groups against 11), the step one group
wide, the furnace-on groups scattering ten times more. The disturbance is fast: a 1 s exposure loses
what a 3.2 s exposure loses, and with the furnace off the power kept is nearly flat in shutter time up
to 4 s. So the stand's stillness on this rig has two states that alternate every few minutes whenever
the heating is on, a single probe sees one of them, and the shutter time does not choose between them.
What is not separated: there are two starts and no stop inside a series, so the furnace's state and the
passing of time are not fully apart; and the mechanism (vibration through the stand, moving air at the
subject or the lens, the start-up sequence). The series that settles both is in the plan's list of
captures owed: twenty minutes alternating a 0.4 s ISO 800 group with a 3.2 s ISO 100 group, begun three
minutes after any long focus move, with the heater scheduled so that the furnace starts and stops
twice.

**Specification.**

1. During calibration, at the busiest position: one four-shot group at the candidate long exposure
   (ISO 100, `T`), one at `T / 8` with the ISO raised eight times. Eight frames, 25 to 35 s.
2. Per member: 256 px tiles; keep tiles whose short-exposure B1 signal-to-noise exceeds 8 and that do
   not clip; cross-spectrum of the two greens in B1 and in B2 below 0.25 cycles/px (where the green
   lattices are valid); ratio long over short per tile; median over tiles and members.
3. Fit one blur, `M_s(f)^2 = exp(-4 pi^2 s^2 f^2)`, to the two bands; report `s` in px rms and the
   predicted loss in the finest band with signal.
4. From the same eight frames, the members' offsets (the engine's own measurement): report the rms
   drift between members and whether any two members share a photosite parity.
5. Feed `M_s` and the member drift to C1. Store the measurement with its time; C1 treats one older than
   the session as absent.
6. The live-view check stays as the quick look before any RAW is taken; its exposure limit is no longer
   used to hold the planner.

**Acceptance.** The same exposure against itself reads 1.00 +- 0.02 in B2. A planted blur (the long
frame convolved with a 0.3 px Gaussian before the measure) reads within 15 % of 0.3 px. A planted
whole-photosite slip of one member is reported.

**Amended (2026-12-11): the probe as built.** From lane c3c2's record and rework
([c3c2.md](../../../experiments/frontier-impl-2026-12-10/c3c2.md)), its two reviews, and the c1
reviewer's second rework ([reviews/c1.md](../../../experiments/frontier-impl-2026-12-10/reviews/c1.md),
point 5).

- Step 1. The request as specified (one test run with two positions, shutters long and short) is
  refused by every host: a test shot is one focus position
  ([reviews/integration.md](../../../experiments/frontier-impl-2026-12-10/reviews/integration.md),
  finding 3). The probe is now **two one-position test runs**: the long group at the plan's shutter,
  then the short group at the offered shutter nearest an eighth of it, read with `strehl stillness
  probe --long <run> --short <run>`. Both are at the plan's ISO: the host takes one ISO a run, and the
  ISO x 8 of step 1 is not built. Each run has a time limit and a Cancel.
- Step 2. The short frames' levels are corrected by a regression of the tiles' levels (an offset of a
  DN reads as blur at the size the probe exists to see). The folds above 0.25 cycles/px are modelled
  from the camera profile's noise model; without a profile the reading is bounded toward "stiller".
- Step 3. A pair whose loss is flat across the bands, or whose tiles disagree beyond the members'
  noise, is called inconclusive and gives no blur. The error is the tiles', the members' and a floor
  measured on this stand's same-exposure pairs (`FLOOR_KEPT` 0.007 / 0.024): one probe resolves B2 to
  about +-0.025.
- Step 5. A probe's age is its RAWs' capture time. C1 uses a probe only for the lens, aperture and
  focus position it was taken at (the C1 amendment above).
- Acceptance as run: the same exposure against itself is within two stated errors on 28 of 29 pairs
  of the furnace series; as a fixed band of +-0.02 it holds on 17 of 29, a property of the stand.
- What it cannot do: see a disturbance faster than its short exposure (the correction above). "Measure
  this hold" (C8 step 6) therefore no longer uses its ratio.

**Cost.** Eight exposures a calibration (electronic shutter: no wear).

**Risks.** One probe is one half-minute: a disturbance that comes later is not in it (the engine's
per-group checks remain the guard during the stack).

**Falsified by.** The probe disagreeing with the merged stack's own half-stack coherence by more than
its error bars on two stacks.

**Depends on / interacts with.** C1, P4.

### C4. Aperture: f/8 stays; f/7.1 is tried again after the restoration is rebuilt

Lane label: optics O4, with the record's sections 3.1 to 3.6
([optics.md](../../../experiments/frontier-2026-12-10/optics.md)). Author-run, no independent review;
green only; one lens (the owner's, with the 2x converter) at focus positions 56,000 to 63,000 unless
said.

**What the owner will see.** Nothing changes now: f/8 stays the working aperture at close focus, and the
calibration keeps comparing it with its whole-stop neighbours. Later, if the restoration is rebuilt
([R1](restoration.md#r1-the-cutoff-from-the-lens-state-the-fit-becomes-a-check) to
[R3](restoration.md#r3-a-target-tied-to-the-aperture-the-ring-bound-and-the-leak-are-settled-first)) and
the test below passes, f/7.1 at close focus: detail that reaches 10-12 % finer, in a slightly shorter
capture.

**Mechanism.**

1. *What opening the aperture does on the sensor.* The diffraction cutoff rises with the aperture: at
   the lens's closest focus 0.382 cycles/px at f/8 and 0.429 at f/7.1 (0.414 and 0.465 at focus 56,300,
   DERIVED). The lens also collects more light per second. But this lens loses transfer as it opens:
   measured over diffraction it delivers 0.83-0.93 at f/8, 0.65-0.83 at f/7.1 and 0.32-0.62 at f/5.6
   (ratios MEASURED on the print sweeps; R2). The two effects cross: below about 0.24 cycles/px f/8
   holds more contrast, above it f/7.1 does.
2. *The band that matters.* Where f/8 leads the merged picture has signal-to-noise to spare (100 to 520
   from 0.09 to 0.25 cycles/px in the merged f/8 product stack). Where f/7.1 leads is where it runs out
   (50 / 23 / 7 at 0.29 / 0.33 / 0.37) and where the restoration's gain is largest.
3. *Why the finished picture goes the other way today.* The restoration models the lens as diffraction
   at one fitted cutoff. The fit follows the aperture, so the model takes f/7.1 for a better lens than
   it is and spends less gain on it. And the pixel-shift gate refused more groups of the f/7.1 stack,
   so its fold was noisier
   ([P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)).
4. *A hypothesis that did not hold.* The round began with the argument that the photons in focus per
   scene point do not depend on the aperture under a matched fold, so that f/8 would gain depth of
   field for nothing. MEASURED otherwise: the through-focus width is nearly the same from f/5.6 to f/8
   (within 12 % on the print; f/7.1 0.89-0.96 and f/5.6 0.80-0.88 of f/8's on the scarab). The wider
   apertures need 5-25 % more planes, not twice as many, and collect up to twice the light per second.
5. *What the rig night's "f/8 best" was* (3.1). "B2 x1.75 at f/8 against f/5.6" is a ratio of contrast
   power at equal DN (x1.32 in amplitude) of unrestored single groups. It is a statement about
   contrast. It says nothing about signal-to-noise per capture second or about what a restoration can
   recover.

**Evidence.**

On the sensor, the print at focus 62,700 (3.2; the print sweeps of 2026-12-09, 416 tiles, MEASURED
ratios). Signal power against f/8, one four-shot group at equal DN:

| cycles/px | f/5.6 | f/6.3 | f/7.1 | f/11 |
| --- | --- | --- | --- | --- |
| 0.09 | 0.55 | 0.65 | 0.87 | 0.80 |
| 0.13 | 0.46 | 0.59 | 0.82 | 0.68 |
| 0.17 | 0.45 | 0.58 | 0.82 | 0.45 |
| 0.21 | 0.51 | 0.63 | 0.89 | |
| 0.25 | 0.66 | 0.77 | 1.05 | 0.04 |
| 0.29 | 1.09 | 1.15 | 1.41 | |
| 0.31 | 1.58 | 1.60 | 1.75 | |
| 0.33 | 1.80 | 1.74 | 1.61 | |
| 0.35-0.37 | f/8 has none | f/8 has none | f/8 has none | |

- Errors: resampling the tiles (`optics/boot_ratio.py`, 100 draws, 16-84 %) moves f/7.1's ratios by
  1-2 % up to 0.31 (0.850 (0.847-0.853) at 0.19, 1.407 (1.397-1.417) at 0.29); the 0.33 ring is not
  reliable (1.61, 1.33-2.31: f/8's signal is ending). The systematic terms are larger: every valid
  tile in place of the print's tile class lowers f/7.1's ratio below 0.2 from 0.81-0.87 to 0.77-0.82,
  and the target's glints fall 4 % behind the body at f/7.1 and 26 % at f/5.6 (they under-fill the
  wider pupils).
- The record's 3.2 also gives these ratios per second of capture, computed with a group overhead of
  4.35 s. That overhead is superseded (a four-shot group is 4 T + 3.1 s,
  [exposure.md](../../../experiments/frontier-2026-12-10/exposure.md) section 3), so that table is not
  carried. The scarab's table below uses measured plane times.

On the sensor, the scarab's head at focus 56,500 (3.3, MEASURED; captures of 2026-12-10, since
deleted). Four-shot groups every 6 units over 56140..56860, ISO 100, equal light by shutter:

| Stack | Aperture, shutter | Planes | Level on the common tiles | Plane to plane |
| --- | --- | --- | --- | --- |
| dense-f8 | f/8, 1 s | 121 | 541 DN | 7.13 s |
| dense-f56 | f/5.6, 0.5 s | 131 | 492 DN (0.909 of f/8's) | 5.20 s |
| dense-f71 | f/7.1, 0.8 s | 121 | 536 DN (0.991) | 6.28 s |
| dense-f8-quarter | f/8, 0.25 s | 121 | 135 DN | 4.64 s |

Every third plane reduced (`optics/dense_reduce.py`: the audit's decode, member registration and green
assembly, cross-spectrum rings of contrast on 64 px tiles), analysed with the print's ring method on
**448 tiles** valid in all three apertures (`optics/dense_analyse.py`). Against f/8 (peak = one plane;
area = peak x through-focus width; per second = x level ratio x f/8's plane time over the arm's):

| cycles/px | f/7.1 peak | area | peak /s | area /s | f/5.6 peak | area | peak /s | area /s |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0.09 | 0.91 | 0.85 | 1.02 | 0.96 | 0.60 | 0.55 | 0.75 | 0.69 |
| 0.13 | 0.89 | 0.85 | 1.00 | 0.96 | 0.59 | 0.54 | 0.73 | 0.67 |
| 0.17 | 0.88 | 0.86 | 0.99 | 0.96 | 0.60 | 0.54 | 0.74 | 0.67 |
| 0.19 | 0.90 | 0.86 | 1.01 | 0.97 | 0.62 | 0.55 | 0.78 | 0.69 |
| 0.21 | 0.93 | 0.88 | 1.05 | 0.99 | 0.66 | 0.57 | 0.82 | 0.71 |
| 0.23 | 0.98 | 0.91 | 1.11 | 1.02 | 0.72 | 0.60 | 0.90 | 0.75 |
| 0.25 | 1.06 | 0.94 | 1.19 | 1.06 | 0.81 | 0.65 | 1.01 | 0.81 |
| 0.27 | 1.16 | 0.99 | 1.30 | 1.12 | 0.92 | 0.71 | 1.14 | 0.88 |
| 0.29 | 1.28 | 1.06 | 1.44 | 1.19 | 1.06 | 0.77 | 1.32 | 0.96 |
| 0.31 | 1.48 | 1.15 | 1.67 | 1.30 | 1.31 | 0.89 | 1.63 | 1.11 |
| 0.33 | 1.80 | 1.31 | 2.03 | 1.47 | 1.79 | 1.10 | 2.23 | 1.37 |
| 0.35 | 2.41 | 1.60 | 2.71 | 1.80 | 2.77 | 1.47 | 3.45 | 1.83 |
| 0.39-0.41 | f/8 has none | | | | f/8 has none (to 0.45) | | | |

"Peak per second" is what one plane gets for its time. "Area per second" is what a stack gets when its
step follows each aperture's own through-focus width.

- **f/7.1 holds 0.87-0.91 of f/8's contrast power below 0.2 cycles/px and 1.16 / 1.28 / 1.48 / 1.80 at
  0.27 / 0.29 / 0.31 / 0.33.** Its signal reaches 0.41 against 0.37. **f/5.6 holds 0.58-0.62 below 0.2
  and is ahead only above 0.28.**
- The scarab repeats the print: the same shape and the same crossings (f/7.1 passes f/8 at 0.23-0.24
  on both, f/5.6 at 0.28-0.29 on both). The sizes are milder at 56,500 than at 62,700 in both
  directions.
- Best focus by ring against the same aperture's B2 peak, and the ring's width, focus units: at 0.33
  cycles/px f/8 -11 / 114, f/7.1 -12 / 83, f/5.6 -17 / 70; at 0.41, f/7.1 -56 / 90 and f/5.6 -43 / 68.
  Median B2 width 97 / 91 / 84 units at f/8 / f/7.1 / f/5.6. f/7.1's curve is 0.89-0.96 as wide as
  f/8's from 0.19 to 0.25 cycles/px, f/5.6's 0.80-0.88: a step that follows the width means 5-12 %
  more planes at f/7.1 and 15-25 % more at f/5.6.
- Median B2 best focus moves with the aperture: 56518 at f/8, 56533 at f/7.1 (+15), 56564 at f/5.6
  (+46), not drift-corrected.
- Control, and it does not read 1.00: the same aperture at a quarter of the exposure
  (dense-f8-quarter against dense-f8, 460 tiles) reproduces ring focus and widths within 1-2 units,
  but its peak ratio reads 1.03-1.07 from 0.11 to 0.33, flat in frequency (1.02-1.03 on tiles from 450
  to 715 DN, 1.12 on the darkest fifth). A term that depends on the level. The three apertures were
  exposed within 10 % of one level, where such a term is under 0.2 %. So between stacks at one level
  the method reproduces within about 3 %; between levels a factor of four apart it does not.
- How this is fooled: a 64 px tile spans about 83 units of the head's slope, as much as the
  through-focus width, so peaks are lowered and widths lengthened, more for the narrower curves (peak
  ratios lean against the wider apertures; the area does not change with the slope). The stacks were
  taken one after another over 50 minutes; the lamp was still settling after its re-light at 01:51
  (1-2 % between planes until about 03:19), which does not enter rings of contrast. The cuticle
  shines: these are the ratios the picture gets on such a subject, not the lens's transfer.

The fold delivers the ratio (3.3, `optics/dense_master.py`, MEASURED). One chunk of dense-f8 and of
dense-f71 (the same 31 planes, 56326..56506) rendered with the defaults; the restoration switched
itself off in both (too few in-focus tiles), so both are the unrestored fold. Green contrast ring power
on the 98 tiles in focus in both, f/7.1 over f/8: 0.87-0.91 from 0.09 to 0.19, then 0.93 / 0.97 /
1.02 / 1.10 / 1.19 / 1.30 / 1.43 / 1.74 at 0.21 / 0.23 / 0.25 / 0.27 / 0.29 / 0.31 / 0.33 / 0.35. From
0.25 up the fold gets 0.79-0.96 of the single planes' peak ratio. A single master has no second copy,
so signal and noise are not separated there (the floor is 6 % of the power at 0.31, 11 % at 0.33). The
two crops look alike by eye.

Capture time (3.5, MEASURED). At equal light a plane takes 6.28 s at f/7.1 against 7.13 s at f/8. With
5-12 % more planes for the narrower curve that is 1-8 % less capture time for a stack whose step
follows the width. The product stack itself, the same 52 planes and ladder: 625 s at f/7.1 against
721 s at f/8, 13 % less. Per second of capture f/7.1 equals f/8 below 0.2 cycles/px (0.95-1.02) and
leads by 6-30 % (whole stack) to 20-67 % (single plane) from 0.25 to 0.31.

As a finished picture (3.6, MEASURED in the engine). The product stack of the scarab's head captured
twice, the same 52 planes (55760..56780, step 20), path and ladder, ISO 100: f/8 at 2 s with a 0.2 s
rung on every second plane, f/7.1 at 1.6 s with a 1/6 s rung, about 20 minutes apart. Each rendered
with the defaults and with the restoration off (engine `3fa3a84c3`); reader `optics/product_pair.py`,
green, 33 in-focus tiles usable in both.

| | f/8 | f/7.1 | ratio (aperture: 1.12) |
| --- | --- | --- | --- |
| Green cutoff, joint fit (used) | 0.464 | 0.516 | 1.11 |
| Physical cutoff (DERIVED, R1) | 0.414 | 0.465 | 1.12 |
| Modelled system MTF at 0.2 / 0.3 cycles/px | 0.47 / 0.22 | 0.56 / 0.30 | 1.19 / 1.36 |
| Designed noise rise in 0.30-0.50 (budget 1.7) | x4.84 | x1.93 | |
| Delivered rise on the usable tiles | x6.49 | x1.97 | |

| cycles/px | merged signal, f/7.1 over f/8 | amplitude gain applied, f/8 | f/7.1 | restored signal, f/7.1 over f/8 |
| --- | --- | --- | --- | --- |
| 0.09 | 0.87 | 1.20 | 1.05 | 0.67 |
| 0.13 | 0.84 | 1.29 | 1.11 | 0.63 |
| 0.19 | 0.84 | 1.41 | 1.19 | 0.59 |
| 0.25 | 0.98 | 1.60 | 1.26 | 0.60 |
| 0.29 | 1.15 | 1.79 | 1.32 | 0.62 |
| 0.31 | 1.29 | 1.91 | 1.35 | 0.65 |
| 0.33 | 1.53 | 2.05 | 1.39 | 0.71 |
| 0.35 | 1.95 | 2.23 | 1.43 | 0.80 |
| 0.37 | 2.73 | 2.58 | 1.47 | 0.89 |
| 0.39 | 4.55 | 3.39 | 1.54 | 0.93 |

- The merged signal repeats the single planes: 0.83-0.87 below 0.21, level at 0.25, 1.15 / 1.29 /
  1.53 / 1.95 at 0.29 / 0.31 / 0.33 / 0.35. f/7.1 put more fine detail into the fold.
- **The restoration undoes it and more.** It models f/7.1's system as 1.19x f/8's in amplitude at 0.2
  cycles/px where the merged signal measures 0.92-0.93x. f/7.1 gets a gain of 1.19 where f/8 gets
  1.41, and **the restored f/7.1 picture carries 0.59-0.67 of f/8's signal power up to 0.31
  cycles/px** (0.77-0.82 in amplitude) and 0.71-0.93 from 0.33 to 0.39. The log reports both pictures
  at the target. The crops show it: f/8 is visibly the crisper.
- The thresholds written before the capture (restored signal at least 0.85 of f/8's below 0.21 and at
  least 1.15x from 0.27 to 0.33) are failed. **f/7.1 with today's restoration is refuted.** The lane's
  own earlier prediction (0.86 in the mid band, from an emulated fit on the print's spectra) was wrong:
  on a real stack the fit follows the aperture.
- **The f/7.1 stack also folded noisier, for a reason that is not the lens.** Its merged noise is 2 to
  5 times f/8's on the in-focus tiles (3.9x in 0.30-0.50 cycles/px), and the fine-scale power on the
  black ground is **5 to 7.6 times** f/8's (40 darkest tiles, restored or not). One base RAW of each
  stack has the same ground (green 1.78-1.87 DN rms in both). What differs is the pixel-shift gate
  (render logs, `optics/results/product-gate.txt`):

  | | f/8 | f/7.1 |
  | --- | --- | --- |
  | Groups refused by the gate, of 52 | 22 | 36 |
  | of them "offsets unmeasurable (too little scene structure)" | 1 | 14 |
  | Rebuilt from measured positions | 22 | 25 |
  | Not rebuilt (folded from one member) | 0 | 11 |
  | Rebuilt groups' green variance against an assembled plane, median | 1.09 | 1.31 |

  A group folded from one member carries a quarter of the light, which fits the single-site speckle on
  the f/7.1 ground. That the refusals are the whole cause is ARGUED: no render with the gate's
  decisions held equal was made. Even 22 of 52 at f/8 is high (15 of those are whole-photosite parity
  slips by the rig record's count), and that is P4's matter.
- How this is fooled: one pair, about 20 minutes apart. The dump's noise is the engine's half-stack
  difference, which also holds what differs between alternate planes. The gain is a median over 33
  tiles of a filter that the glint carry and the noise gate modify per sample. The reader's self-test
  (the f/8 render as both arms) reads 1.00 in every column.

Mid focus (3.4; MEASURED ratio, a weak check). The butterfly stacked from one mount at f/5.6 (focus
about 22,667) and at f/8 (22,657), 33 shared tiles, the dumps' reference signal, green, f/5.6 over
f/8 after the level term (0.76): 0.80 / 0.68 / 0.58 / 0.58 / 0.61 / 0.67 at 0.07 / 0.11 / 0.19 /
0.27 / 0.31 / 0.35 cycles/px, where two diffraction-limited lenses would give 1.10 / 1.17 / 1.38 /
1.72 / 2.00 / 2.39. So at mid focus too f/5.6 delivers about 0.6-0.7 of f/8's contrast power from
0.11 to 0.31 and passes f/8 only past 0.43. Weak because the reference frame is the nearest plane and
not the tile's best focus, the stacks were shot at different times, butterfly scales shine, and the
level term rests on the two lowest rings. It can show a deficit this large. It cannot rank f/7.1
against f/8, and nothing is known about f/7.1 away from close focus.

The calibration's aperture comparison (3.5; DERIVED from the check's documented rule, not run).
`strehl aperture-check` (`crates/strehl-cli/src/aperture-check-cmd.rs`) scores the amplitude in
0.10-0.25 cycles/px on the two green lattices of single RAWs and compares the preferred aperture with
its neighbours (f/5.6 and f/11 around f/8 in its tests). In that band f/7.1 reads 0.94-0.96 of f/8 in
amplitude (0.90-1.03 by ring, both subjects). That is inside the check's 10 % tie, and of tied
apertures the check takes the widest. Offered f/7.1 as an arm, it would choose it, and with today's
restoration that is the softer picture.

Not settled:

- An f/7.1 picture restored with its measured transfer does not exist (R1 to R3 are not built). What it
  should give is DERIVED: both apertures restored to one delivered MTF, f/7.1 then holding its merged
  signal advantage above 0.25 cycles/px, if its groups assemble as f/8's do.
- Whether f/7.1 itself makes the gate refuse groups, or the later capture did. One pair. The gate
  measures member offsets on scene structure, of which f/7.1 has 13-17 % less power below 0.2 cycles/px
  and a narrower in-focus strip: plausible, ARGUED.
- How much of the transfer loss wider than f/8 is the lens. The print's glints under-fill the wider
  pupils; the f/7.1 figures move by 3-4 %, the f/5.6 ones by up to a quarter.
- Everything away from focus positions 56,000 to 63,000. The aperture at which this lens stops being
  diffraction-limited moves with the lens position.
- Why fine detail focuses lower than mid detail at f/8 on the scarab (-11 units at 0.33) and not on
  the print: relief or lens, one subject.
- Red and blue: green only.

**Specification.**

Decision now: **f/8 stays the default and the preferred aperture.** f/5.6 and f/6.3 are not for
stacks: they lose below 0.28 cycles/px, focus their fine detail 9-60 units from their mid detail, and
would need per-band focus and a field map (R4), which nothing here justifies building. No code changes
with this decision. The four steps of the lane's O4, in order:

1. *Done (2026-12-10).* The product stack at both apertures, rendered with the defaults. Result: f/7.1
   is refuted for today's restoration (evidence above).
2. *Do not offer f/7.1 or any third-stop neighbour to the calibration's aperture comparison yet.* Its
   tie rule would choose f/7.1 over f/8 (0.94-0.96 in its band, inside the 10 % tie, the wider wins),
   and with today's restoration that is the softer picture. The comparison keeps its whole-stop
   neighbours.
3. *Find out why the gate refuses more groups at f/7.1.* An A-B-A capture: the product stack at f/8, at
   f/7.1, at f/8 again, back to back with nothing between, on a subject with detail across the frame,
   and the gate's own account of each (the render log names every refused group and its reason). If
   the refusals follow the aperture, the gate's offset measurement needs a band or a tile set that
   f/7.1 still fills. That work belongs to P4, not to this item.
4. *With R1 to R3 built, capture the pair again and render it.* Of the pair of 2026-12-10 only the
   f/8 stack is kept, so both arms are captured again in one night with `rig/fr.py` (commands in
   [rig.md](../../../experiments/frontier-2026-12-10/rig.md), `rig/seq5.sh` and `rig/seq6.sh`), on a
   subject at close focus: positions 55760..56780, step 20 (52 planes), ISO 100, heater off, house
   asleep; f/8 at 2 s with a 0.2 s rung on every second plane
   (`python fr.py product 55760 56780 20 800 100 2.0 0.2 every=2 tag=product`), f/7.1 at 1.6 s with a
   1/6 s rung (`python fr.py product 55760 56780 20 710 100 1.6 0.1667 every=2 tag=product-f71`). Both
   rendered with the restoration's dump and with `STREHL_OPTICAL_RESTORE=off`, read with
   `optics/product_pair.py`. f/7.1 becomes the preferred aperture for this lens with the converter
   above focus 56,000 when all four hold:
   - its restored signal power is within 5 % of f/8's from 0.09 to 0.25 cycles/px, both arms at one
     delivered MTF (one common target: R3's own target follows the aperture, so the two arms are
     otherwise meant to differ);
   - it is at least 1.15x f/8's from 0.29 to 0.35 where the target allows it;
   - the restored noise in 0.30-0.50 on the usable tiles and on the ground is no more than 1.1x f/8's;
   - the gate refuses no more groups than at f/8, within 3 of 52.

   Then step 2's arm is offered to the comparison, and for four-shot cameras the comparison reads a
   second band, 0.25-0.40 cycles/px, on the assembled greens of four-shot groups (the audit's
   `assemble_greens`) and reports both bands.
5. *Switch.* None in the engine. The aperture is a capture setting and already the owner's to hold.
6. *Follow-ups to the other capture items when f/7.1 is tried.* The step follows the aperture's own
   through-focus width (C2): 5-12 % more planes at f/7.1. Equal light at f/7.1 is a third of a stop
   less shutter (1.6 s for 2 s), which C1's exposure choice counts in its favour.

**Acceptance.** Controls first.

- The reader's self-test: the same render given as both arms reads 1.00 in every column (done).
- The two arms are exposed within 10 % of one level. The same aperture at a quarter of the exposure
  reads 1.03-1.07, not 1.00, so a pair at unequal levels proves nothing.
- A-B-A: the two f/8 stacks must agree with each other, in refused groups within 3 of 52 and in
  restored signal power within 5 %, before the f/7.1 arm between them is read. If they do not, the
  night is the cause and the capture is repeated.
- The gate's failing input: a pair in which one arm has groups folded from one member is not compared
  in noise at all (the pair of 2026-12-10 is that case).

Then step 4's four thresholds, on the GPU fold and with `STREHL_GPU_FOLD=off`. No rule 51 timing: no
code ships with this item.

**Cost.** Rig time only: 9 to 12 minutes a product stack (721 s at f/8, 625 s at f/7.1), so about 35
minutes for an A-B-A and 22 minutes for the pair of step 4. No render cost.

**Risks.**

- A subject whose detail all lies below 0.2 cycles/px loses 0.4-0.9 dB at f/7.1 for nothing.
- f/7.1's fine detail focuses up to 8 units from its mid detail on the print (12 units at 0.33
  cycles/px on the scarab, where f/8 shows 11): a third of a 20-unit step.
- One lens, one range of positions, two subjects. The print's glints under-fill the wider pupils, so
  the lens's own share of the loss is uncertain by 3-4 % at f/7.1.
- Offering f/7.1 to the comparison before step 4 passes would make the owner's pictures softer.

**Falsified by.** Step 4's thresholds failing with R1 to R3 built. Or a third subject on which f/7.1's
ratio to f/8 from 0.27 to 0.33 cycles/px falls under 1.1.

**Depends on / interacts with.**

- [R1](restoration.md#r1-the-cutoff-from-the-lens-state-the-fit-becomes-a-check),
  [R2](restoration.md#r2-the-lenss-measured-transfer-in-the-model) and
  [R3](restoration.md#r3-a-target-tied-to-the-aperture-the-ring-bound-and-the-leak-are-settled-first):
  required before step
  4. R2's transfer row for f/7.1 (0.65-0.69 at closest focus) is what makes two apertures restore
  alike.
- [P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly):
  the gate's refusals (22 and 36 of 52) and what member placement leaves in an assembled plane.
- C1 and C2: the shutter and the step at the wider aperture.
- [F3](fold.md#f3-red-and-blue-at-their-own-focus): everything here is green; red and blue at f/7.1
  are not measured.
- [R5](restoration.md#r5-two-gauges-coherent-power-past-the-cutoff-and-an-aberration-gauge-for-the-aperture-comparison):
  the aberration gauge (through-focus width over its diffraction width: 1.0-1.1 at f/8, 1.2 at f/7.1,
  1.6-1.8 at f/5.6) is read in the same comparison.
- [R4](restoration.md#r4-a-field-map-measure-before-building): f/7.1 and f/8 share one field shape
  (+-1.2 % in amplitude); a field map would matter only at f/5.6 and f/6.3.

### C5. The lamp: report its steadiness, and keep the short rungs off its ripple

**Decided by the owner, 2026-12-10.** The round first proposed a power mode that keeps the lamp on for
a whole session. It is not built. Shooting stack after stack is not a use Strehl is designed around,
and someone who does work that way can already set it up: with **Manage power** off the capture host
leaves the lamp alone, and the warm-up before a managed capture is a setting. Nothing about how the
lamp is powered is codified or enforced. What is left holds for any lamp and any way of working:
measure the steadiness, say so when the lamp is not steady, and keep short rungs off the ripple.

**What the owner will see.** A line in the calibration report, "lamp steady to x %", a warning when a
stack is about to be shot under a lamp that is not steady, and highlight rungs that carry no faint
bands.

**Mechanism.** Two separate things move the lamp's light. (1) Its mean level is unsettled at times: by
percent for some minutes straight after it is switched on, and tonight for an hour and a half for a
reason that is not established. (2) It ripples at twice the mains frequency all the time, and the
camera's electronic shutter reads the frame out over about a tenth of a second, so an exposure that is
not many ripple periods long is banded across the frame.

**Evidence (MEASURED; exposure.md section 1, photometric.md sections 2 and 6).**

| Series (60 identical frames over 120 s) | Lamp on since | Level over the median | rms | Neighbour step, rms (largest) |
| --- | --- | --- | --- | --- |
| 02:16 | 01:51 (25 min), lit from cold at 01:37 with one 2-minute interruption | 0.948 to 1.025 | 1.9 % | 1.1 % (3.8 %) |
| 04:15 | 01:51 (2.4 h) | 0.998 to 1.002 | 0.10 % | 0.06 % (0.16 %) |
| 04:30 | 04:30 (0 min), after 1.8 minutes off | 0.961 to 1.029 | 1.7 % | 1.9 % (6.2 %) |
| 04:38 | 04:30 (7.5 min) | 0.994 to 1.005 | 0.24 % | 0.15 % (0.41 %) |
| 04:55 | 04:30 (25 min) | 0.996 to 1.003 | 0.18 % | 0.10 % (0.24 %) |
| 05:10 | 04:30 (40 min) | 0.997 to 1.003 | 0.13 % | 0.11 % (0.28 %) |
| 05:30 | 04:30 (60 min) | 0.997 to 1.002 | 0.12 % | 0.06 % (0.12 %) |

- Two unsettled episodes. The first ran from at least 01:46, nine minutes after the cold start and
  before any off-on cycle, to 03:19 (the dense stacks' own plane levels: 1.45 % rms for the stack of
  02:55 to 03:10, 0.25 % for 03:36 to 03:46, 0.15 % for 04:00 to 04:15; photometric.md 5 and the
  reviewer's reading of the reductions). The second began at the instant of a re-light after 1.8
  minutes off, had little memory from frame to frame, and was over within 7.5 minutes. With the lamp
  then left on it read 0.24, 0.18, 0.13 and 0.12 % at 7.5, 25, 40 and 60 minutes.

- The wander is the same over the whole frame (left against right 0.015 % rms) and nearly colour-free
  (R/G 0.19 to 0.21 % rms). Consecutive four-shot groups differed by up to 6 % while the lamp was
  unsettled.
- The product stacks of 2 to 7 December wander 0.26 to 0.31 % rms plane to plane and those of 9
  December 0.5 to 0.7 % (photometric.md 2). Managed power lit the lamp from cold for each of them. So
  lighting the lamp from cold does not by itself bring an episode like tonight's first.
- What reaches the picture today is small: a plane's level arrives in the master at about a third of its
  size on a textured subject and a thirtieth on tonight's, and a planted 2 % rms wander gives 0.77 % rms
  in tone, 0.28 of an 8-bit code, never a step (photometric.md, MEASURED in the engine with planted
  levels). The root's first hypothesis, visible brightness bands in masters, is refuted. The wander
  matters for a fold that sums planes
  ([F2](fold.md#f2-matched-filter-fusion-of-the-finest-band-and-of-noise-limited-detail)) and for
  [P1](before-the-fold.md#p1-one-level-per-plane-measured-in-the-alignment-pass-and-divided-out-at-the-gather).
- The ripple at 120 Hz, the bands it draws in short exposures and the rule for the highlight rungs are
  in the block that closes this item.
- Cause. The second episode is tied to a re-light: it began at the instant of it and one event is all
  there is. The first is not explained. It was already present nine minutes after the cold start, before
  any off-on cycle, and it ended between two consecutive chunks of a stack. A warm-up from cold does not
  fit the December stacks. The photometric lane's reading, a disturbance on the lamp's supply that
  stopped at 03:19, fits the abrupt end and is UNVERIFIED. The review marks "the wander follows
  switch-on" as overstated ([review](../../../experiments/frontier-2026-12-10/review.md), claim 5); this
  item no longer rests on it.

**Specification.**

1. *Steadiness, measured.* Twenty identical single RAWs of the defocused subject (the flat step's
   frames serve: `T + 1.6 s` each, about 40 s at 0.4 s): the whole-frame mean of each over the series
   median; report the rms, the largest neighbour step and the trend. The calibration runs it, and the
   Capture step has a "Check lamp" action that runs it again. Over 0.5 % rms the report says "the lamp
   is not steady" and offers to wait and measure again. No warm-up time is assumed: the same 25 minutes
   after a switch-on read 1.9 % once and 0.18 % once on the night.
2. *After Strehl switches the lamp itself, it measures again.* A procedure of Strehl's own that turns
   the lamp off and on (dark frames from the Setup page under managed power) runs step 1 again before
   any frame whose level matters: the one re-light of the round cost minutes at 1.7 %. By hand a lens
   cap gives the same dark frames with the lamp untouched, and the guidance says so.
3. *Lamp history in the journal.* The host already knows how long the lamp has been on when it
   switched it (`light_on_for` in `strehl-capture/src/power.rs`; unknown when the lamp was found on or
   is powered by hand). Write that and the plug's power with each capture; the desktop shows "lamp on
   for 12 min" beside the plan. This is for diagnosis: the warning comes from step 1, never from the
   lamp's age.
4. *Rungs.* The rule for the highlight ladder's shutter times is in the block that closes this item.
5. *Not built: a session power mode* (the decision above). No setting, rule or guidance tells the
   user how to power the lamp.
6. *The experiment that would settle the cause* (rig time, optional; no code beyond a script): one
   continuous series of single RAWs of the defocused field, 0.4 s every 2 s for about 40 minutes, the
   lamp calm at the start, through three scheduled off-on cycles with off times of 10 s, 2 minutes and
   20 minutes, the plug's power written beside each frame. It gives the length of the transient
   against the off time three times over and says whether the plug's power follows the level (then it
   is the supply, and a regulated supply is the cure) or not (then it is the lamp). Nothing in Strehl
   waits on it: step 1 protects a stack whatever the cause. It informs the owner's own choice of
   hardware.

**Acceptance.** Step 1's series on a settled lamp reads under 0.3 % rms; on a lamp re-lit a minute ago
it reads over 1 % (both seen on the night). A planted 2 % step in one frame of a real series is
reported as the largest step. The host's power sequence is byte for byte today's with Manage power on
and with it off.

**Cost.** About 40 s in a calibration. Nothing at render.

**Risks.** A lamp that reads steady for 40 s and wanders during the stack: the long episode of the
night ended between two chunks of a stack, and nothing in twenty frames predicts such a thing. P1
removes what reaches the planes, and the stack's report carries the "light moved x %" line of the
block below.

**Falsified by.** Stacks whose planes wander by more than 1 % after a check that read steady, more
than once: the check then gives false comfort and only the per-stack record is worth keeping.

**Depends on / interacts with.** P1, F2, C8 (a flash has neither problem and brings its own
shot-to-shot spread, which P1 absorbs).

#### The 120 Hz ripple and the highlight rungs (photometric.md sections 3 to 5)

**What the owner will see.** Glints that are fused from short highlight rungs without a faint colour
pattern between the four members, and a rung ladder that avoids the shutter times the lamp bands.

**Mechanism.** The lamp carries a mains ripple at 120 Hz. The electronic shutter reads the frame from
top to bottom in about 101 ms (12.1 cycles of the ripple over 6336 rows, 16 microseconds a row;
DERIVED). An exposure that is not a whole number of ripple periods therefore records about 12 bands
down the frame. The size left is the ripple's depth times the sinc of the exposure counted in periods.
The camera's shutter times are powers of two (1/64 s, 1/16 s), not the nominal values, which decides
which times are whole periods. Each member of a four-shot group has its own ripple phase, so an
assembled short group carries the bands as a colour pattern between members.

**Evidence.**

- MEASURED (`photometric/rows.py`): inside a group the ratio of two members' row-bin means cancels
  the scene. Its spectrum has a line at 12.0 to 12.1 cycles per frame height only where the exposure
  is not a whole number of periods: butterfly 1/100 s rung 0.34 % (floor 0.08 %), E1 1/160 s rung
  0.96 % (floor 0.07 %); none above the floor on the corpus tiers that are whole periods (1/40 s
  to 1.6 s: 0.05 to 0.18 % against floors of 0.01 to 0.07 %). Tonight's 1/10 s and 0.4 s series,
  with a far lower floor (0.003 to 0.005 %), show the line at 0.03 %.
- MEASURED on one scene tonight (`photometric/ripple.py`, the ISO 100 bracket at f/8, two groups a
  shutter):

  | Nominal shutter | As a power of two: periods of 120 Hz, sinc | Line at 12.0-12.1 cycles | Band median |
  | --- | --- | --- | --- |
  | 1/60 s | 1/64 s: 1.875, 0.065 | 0.26 % | 0.06 % |
  | 1/15 s | 1/16 s: 7.5, 0.042 | 0.19 % | 0.02 % |
  | 1/4 s | 30, 0 | 0.005 % (none) | 0.005 % |
  | 1 s, 4 s | 120, 480, 0 | 0.002 % (none) | 0.001-0.003 % |

  A line at 1/60 and 1/15 s, which would be whole periods at the nominal times, is what says the times
  are powers of two.
- DERIVED: ripple depth = line / (sqrt 2 x sinc), two members at independent phase: 1.5 to 2.3 % of
  the light on the December stacks, 2.8 to 3.2 % tonight. It is 120 Hz and not 100 Hz: the 1/100 s and
  1/160 s tiers differ by a factor of 2.8, where 120 Hz predicts 2.1 and 100 Hz about thirty.
- DERIVED, what each rung keeps of the ripple: 1/8, 1/4, 1/2, 1 s and longer are whole periods and
  flat. 1/15, 1/30, 1/60 and 1/125 s keep 0.04 to 0.07 of it (0.1 to 0.2 % of row banding). 1/100 s
  keeps 0.15, 1/160 s 0.31, 1/200 s 0.52, 1/250 s 0.68 (0.2 to 2 %).
- MEASURED, section 4: on the butterfly's highlight groups (1/10 and 1/100 s) the engine's member
  gains and an independent estimate disagree by 0.54 % rms, because at 1/100 s the banding makes a
  member's gain depend on where in the frame it is read (the engine fits the central half). That is
  the size of the colour error between members in a fused glint at that shutter time.
- Against the fusion's hand-over gate of +-3 %: at most two thirds of the margin at 1/250 s and a
  tenth at 1/60 s. It lands only where the rung is used (clipped glints).
- Not measured: 1/250 s by row (too dark), the 1/200 s and 1/30 s tiers of three stacks (under 8 DN a
  row bin), any banding in a developed picture, the effect on the fusion's ratio fit (the lane states
  only the gate margin).
- The light has a settled and an unsettled state (photometric.md section 5; exposure.md section 1).
  Settled: 0.1 to 0.3 % rms between exposures. Unsettled: 1 to 2.6 % rms with dips of 4 to 8 % (tonight
  from at least 01:46 to 03:19, and for some minutes from 04:30; the December 9 stacks sit between, 0.5
  to 0.7 %). The episode of 04:30 began at a re-light. The long one is not explained: the lane's
  reading, another load on the lamp's supply until 03:19, fits its abrupt end and is UNVERIFIED; it is
  not the heater. What stays as measured: brighter means bluer (R/G -0.10, B/G +0.08 per unit of level,
  correlation 0.93 to 0.97 on the dense stack), the ripple, and the plug's own power reading moving
  between 165.9 and 170.5 W over the hour.

**Specification.**

1. *Rung rule (capture, free).* When the planner chooses highlight rungs, prefer 1/8 s and longer;
   then the whole stops down to 1/125 s (1/15, 1/30, 1/60, 1/125); the third-stop times between them
   and anything shorter than 1/125 s only when a glint needs them. The lane states the rule and not
   where it goes; this document places it in the survey's ladder (`strehl survey`, N13/N15) as an
   ordering of candidate shutters, not a new measurement.
   **Correction (2026-12-11): this list is right for 120 Hz only, and wrong at 100 Hz** (a lamp on 50
   Hz mains). There 1/60 s keeps 0.20 of the ripple and 1/125 s 0.26 (banded), while 1/50 and 1/100 s
   keep 0.016 (flat); even at 120 Hz 1/10, 1/20 and 1/40 s keep 0.008, less than the whole stops listed.
   The camera's power-of-two times decide it
   ([reviews/c5.md](../../../experiments/frontier-impl-2026-12-10/reviews/c5.md), section 2, DERIVED
   for every offered time). As built ([c5.md](../../../experiments/frontier-impl-2026-12-10/c5.md),
   section 4), the rule is stated in ripple periods: each time is classed flat (at most 0.03 of the
   ripple kept), low (at most 0.08) or banded, with the ripple's frequency (100 or 120 Hz) a rig
   setting, as the risks below asked; a banded short rung moves to the least banded offered time no
   longer than it and at most two thirds of a stop shorter; middle rungs off the ripple are tried
   first. Switch "Short groups off the lamp's ripple", off by default.
2. *No photometric row term.* The lane's reading is that none is needed for the picture.
   `STREHL_HIGHLIGHT_ROW_TERM` (A23/A24) is a displacement term, stays off, and does nothing for this.
3. *Record the plug's power.* The host already polls the plug. Write its power (and voltage where the
   plug reports it) into `events.jsonl` with each `capture_buffered`: a lamp history at about 0.1 W in
   168 W (0.06 %), for diagnosis and for a "light moved x % during this stack" line in the desktop. It
   does not replace P1's measurement from the frames (0.01 to 0.04 % of level, synchronous with the
   exposure); the plug is read about once a second and tonight's snapshots could not be matched to
   exposures.
4. *A regulated source is the real cure* for both the wander and the ripple (hardware; C8). P1 makes
   the picture indifferent to the first and the rung rule to the second.
5. *Keep the warm-up wait.* Survey 1's H34 (the lamp falls 8 to 11 % in the first minutes of a
   managed-power capture) is a separate, slow effect. The wait does not cover an unsettled period like
   tonight's long one; the steadiness check above (twenty identical frames before a stack) is what
   covers that.

**Acceptance.** The lane gives none for these; the following are this document's. Rung rule: on a
subject whose glints need a rung at or below 1/100 s, the same stack with the rung moved to the nearest
whole stop shows the 12-cycle line of the member ratio fall to the floor (control: the line must be
present at the third-stop time first, as on the butterfly's 1/100 s tier, 0.34 %). Power record: a
60-frame series of a defocused field, taken straight after switching the lamp on, shows the
journalled power correlating with the frame level (a settled lamp gives no test; whether the plug's
power follows the wander at all is UNVERIFIED, tonight's snapshots could not be matched to exposures).
Regulated source: the 12-cycle line at 1/250 s under 0.1 %, and the 60-frame level series under 0.3 %
rms when taken straight after switch-on (the present lamp already reads 0.10 % once settled, so only
the first minutes test a new source).

**Cost.** None at render time. One comparison in the ladder's choice; a few bytes an exposure in the
journal.

**Risks.** The lane names none; these are this document's. A rung forced a third of a stop longer
clips slightly more of a glint's core, and a rung forced shorter is noisier; the ladder's existing
rule for when a rung earns its place decides between them. A lamp on 50 Hz mains (a 100 Hz ripple)
has different whole periods: the rule should be stated in ripple periods with the frequency in the
rig's settings, not as a fixed list of shutter times.

**Falsified by.** The line at 12 cycles being absent on a third-stop rung under this lamp (then the
ripple or the readout time is not what was derived), or a regulated source arriving (then the rule is
moot).

**Depends on / interacts with.** C1 (the ladder's rungs for what the long base clips), C5 (the lamp's
health line), C8 (a flash or a regulated source removes the ripple), P1 (wander), the highlight
fusion's member gains and hand-over gate.

### C6. Storage admission that matches what is stored

**What the owner will see.** Deep stacks accepted that are refused today; an honest figure for what a
plan needs before it starts.

**Mechanism and evidence.** The host counts every RAW of a planned run at twice the largest file the
receiver has stored in its session, capped at the camera's limit of 160 MiB
(`strehl-capture/src/capacity.rs`, `frame_bound`). One noisy or high-ISO frame anywhere in a session sets
the bound for everything after it: tonight 168 MB a frame against 44 to 53 MB stored, and a 121-plane
stack that needed 23 GB was refused with 59 GB free (MEASURED; rig.md). In an ISO 100 session the bound
is about 100 MB a frame, twice the truth. Tonight's subject is 340 planes deep at a step of 20: about
65 GB as stored, more than the capture disk has free at all.

**Specification.**

1. The receiver keeps, per camera model and ISO, the largest stored size of the last 200 frames (a
   small JSON beside its settings; survives restarts). The bound for a plan is 1.15 times that figure
   for the plan's ISO, or twice the largest of any ISO when that ISO has no history, or the camera's
   limit when there is none.
2. The run's own five-second check stays as the guard against a subject that compresses worse than
   history says.
3. The desktop's plan readout shows the figure and the disk's free space together, and when a plan does
   not fit it offers the two remedies that exist: compact older stacks (the calibrated compaction, an
   explicit action) or another disk.
4. The host answers a refused run at once with the reason (it does: HTTP 409 with the bound). A client
   that waits for a run to start must fail within seconds on that answer; the round's own driver waited
   16 minutes before it was fixed (`rig/rigx.py`, `positions_run`).

**Acceptance.** A session that begins with ISO 3200 frames then plans an ISO 100 stack is bounded by the
ISO 100 history. A unit test plants an incompressible frame mid-run and the run stops with the disk above
the headroom.

**Amended (2026-12-11): the guard as built.** Step 2's five-second check alone let up to about eight
RAWs be committed at the history's bound before it saw a large one; in the worst case the disk filled
for plans of 6 to 13 RAWs (DERIVED,
[reviews/c6.md](../../../experiments/frontier-impl-2026-12-10/reviews/c6.md), question 1). As
reworked by its reviewer (same file, "Rework") and fixed again in
[reviews/rework-c6-c1.md](../../../experiments/frontier-impl-2026-12-10/reviews/rework-c6-c1.md)
(finding c6-1):

- Every group is checked, not one every five seconds. The RAWs in flight (the Pi's queue and the group
  about to be taken) are counted at the camera's limit, the rest of the plan at the history's bound
  (`capacity::run_check_frames`). Retakes past the plan count as in flight.
- The receiver is still read at most every 5 s; between readings the check takes that reading less the
  bytes stored since.
- Admission, the plan's figure, the 409 at dispatch and the schedule's check count the first group at
  the camera's limit, so a plan the readout admits passes the run's first check (about 0.43 GB more on
  an A7CR four-shot plan).
- The history is kept apart for RAWs stored compressed and uncompressed.
- VERIFIED in a simulation of the host's loop (RAWs at 125 MB and at the limit, plans of 4 to 64 RAWs,
  retakes): the disk never goes below the 512 MiB headroom. The real loop needs the camera bridge and
  was not run. Two hosts sending to one receiver are covered only by the receiver's own check before
  each write.

**Cost.** None at capture time. **Risks.** A subject far noisier than history (step 2 is the guard).
**Falsified by.** Nothing to falsify: it is accounting. **Depends on.** Nothing.

### C7. The 0.78 seconds between shots

**What the owner will see.** Shorter captures at every shutter time (speed).

**Mechanism and evidence.** From the host's journals (`rig/cadence.py`): focus move, arming and hand-over
total 0.1 s a group; the remaining 3.0 to 3.2 s a group passes inside the camera's four-shot sequence and
the transfer of four 125 MB files, 0.78 s a shot. Below 0.4 s the group does not get shorter (4.6 to
5.6 s), and a 0.1 s group is slower than a 0.4 s one, which is not explained. MEASURED. At 1 s, halving
the overhead would raise the open share from 0.56 to 0.72.

**Specification (an investigation with a number at the end, not a feature).** In the PTP lab, no stack:
time a four-shot group at 0.1, 0.4 and 1 s (a) as today, (b) with the camera's lossless compressed RAW,
if the decoder reads it bit-identically (compare one decoded frame against the uncompressed RAW of the
same static scene to the photon noise), (c) with the transfer of a group deferred to the next group's
exposures, if the camera allows the next sequence to start while objects are pending. Report seconds per
shot for each. Build whichever removes more than 0.2 s a shot.

**Acceptance.** The timing table, with the journal lines it was read from. **Cost.** An hour in the lab.
**Risks.** A compressed RAW that is not bit-identical (then (b) is dropped). **Falsified by.** The camera
refusing to start a sequence with objects pending and the compressed RAW saving under 0.2 s a shot: then
0.78 s is the camera's and the lever is C1 alone. **Depends on.** C1 (the profile's cadence model takes
the new figure).

### C8. More light, the flash, and holds for what disturbs the stand

**Decided by the owner, 2026-12-10.** The hold is wanted, on one condition: it is built for arbitrary
set-ups, not for this house. So Strehl knows nothing about heating. It knows a **hold**: something the
user names, which Strehl puts into a quiet state before a capture and puts back afterwards, by a route
the user supplies. This rig's furnace is the first hold and the evidence that one can be worth a tenth
of the mid-band signal. A refrigerator's compressor, a ventilation fan, an aquarium pump or the
compressor of an air table is the same thing to Strehl.

**What the owner will see.** In the rig's settings a list, "Hold during capture", empty by default.
With the heating entered there: stacks as sharp by day as at night, "Heating held until 03:40" while a
capture runs, with a button that releases it now, and a line in every stack's report saying whether it
was shot held. On any rig, with or without holds: a stillness trace along each stack that shows when
something disturbed the stand. And the price list for light, in capture time.

**Mechanism.** Light is bought with capture time at the camera's cadence. Stillness is bought by
having whatever shakes the stand quiet while the shutter is open. Strehl cannot know what that is on
someone else's rig. It can switch what the user points it at, and it can measure whether that helped.

**Evidence and what follows.**

- A fully exposed four-shot group takes 15.8 s under tonight's lamp at f/8 and ISO 100. A lamp eight
  times brighter makes it 4.9 s: 3.2 times faster, not eight, because the camera's overhead stays. A
  flash makes it 4.6 to 5.6 s (the sequence's floor): about three times faster, no faster than the
  brighter lamp, but with no motion inside the exposure at any hour, no lamp wander, and no heat on the
  specimen. DERIVED from the measured cadence.
- With the heating off the motion a flash would remove costs 1 to 2 % of mid-band power; with the
  furnace running about a tenth (MEASURED). So the flash's value on this rig is speed and indifference
  to the furnace, not a sharper stack than a quiet stand already gives. A flash does not remove the
  drift between a group's members (the group still lasts 4.6 s).
- The owner's flash research (the Godox AD400Pro II with its mains adapter; remote power unsolved)
  stands; this round adds the size of the gain and one requirement: per-plane level
  ([P1](before-the-fold.md#p1-one-level-per-plane-measured-in-the-alignment-pass-and-divided-out-at-the-gather))
  before any flash stack is folded.

- **The furnace.** With the heating held off, an exposure of 1 to 4 s keeps 0.98 to 0.99 of its
  mid-band signal against a short one. With the furnace running it keeps 0.89 at 1 s and 0.91 at 3.2 s
  (C3; two furnace starts, MEASURED). A shorter shutter does not escape it, so the planner's choice
  does not change; the sharpest stack is shot with the heating held off, at any hour.
  (Added 2026-12-11: the day's `C-hold` series, compared at one shutter against a settled heater-off
  phase, gives 0.90 +- 0.03 at 3.2 s and 0.88 at 0.4 s, and about eight minutes for the stand to settle
  after the furnace stops;
  [reviews/c8b.md](../../../experiments/frontier-impl-2026-12-10/reviews/c8b.md), "Step 6 after
  rework", MEASURED once.)
- The shots of a group feel the furnace as well. With it running, the second, third and fourth shot of
  a 1 s group sit 0.19 / 0.29 / 0.30 photosite rms from their places in y, against 0.12 / 0.19 / 0.22
  with it off, and a shot is more than a quarter photosite off in 56 % of the groups against 29 %
  (27 and 14 groups, MEASURED from the RAWs; exposure.md section 5). So the positions
  [P4](before-the-fold.md#p4-the-four-shots-of-a-group-measure-where-they-landed-and-assemble-them-exactly)
  measures in every group are a stillness reading that costs no extra frames. Step 7 uses it.
- One house, one stand, two furnace starts. What disturbs another stand, and by how much, is not known.
  That is why the specification measures a hold (step 6) and assumes nothing about what it is.

**Specification: holds (optional equipment; automatic, by hand, or absent).**

1. *What a hold is.* An entry in the rig's settings, any number of them, empty by default:

   | Field | Meaning | Default |
   | --- | --- | --- |
   | `name` | the user's own words ("Heating"); shown in the UI, written to the journal | required |
   | `route` | `command`, `outlet` or `ask` (step 2) | required |
   | `settle_s` | wait between the hold and the first exposure | 0 |
   | `max_minutes` | the longest the hold may last; then it is released whatever the capture is doing | 90 |
   | `when` | `always`, or only for plans whose shutter is at least a given time | `always` |
   | `on_fail` | `stop`: the capture does not start. `continue`: it starts and the stack is marked | `stop` |
   | `enabled` | a tick box, so a hold can be skipped for one capture without deleting it | on |

   Holds are applied in list order and released in reverse. The wait before the first exposure is the
   longest `settle_s` among them, and the planner's time estimate includes it.
2. *Routes.* Strehl ships no driver for any appliance.
   - `command`: two programs with their arguments, `hold` and `release`, and where they run
     (`on = host | desktop`). They are started directly, not through a shell, with a timeout (20 s by
     default); exit code 0 is success. The first line `hold` prints (up to 256 bytes) is kept as the
     hold's token and handed to `release` as its last argument and as `STREHL_HOLD_TOKEN`, so a script
     can put back exactly what it found: a thermostat's mode and set point, a fan's speed. An optional
     third program, `check` (exit 0 held, 1 released, anything else unknown), lets Strehl confirm both
     transitions. A web request is a `command` that runs `curl`; a built-in web route is not proposed
     until someone needs one.
   - `outlet`: a plug of a kind the capture host already drives (today a Shelly plug bound by its
     device id, as the lamp's and the camera's are), switched off for the hold and returned to the
     state it was read in. For things that only need their power cut. The settings text says plainly
     that it is not for anything that minds losing power.
   - `ask`: by hand. Before the start the Capture step shows the user's own line with a tick box
     ("Heating off?"), and at the end "You can put it back now". No driver and no watchdog. A
     scheduled stack lists the reminder in its summary and proceeds.
3. *Who runs it.* The capture host sequences every capture, whether it is started from the desktop,
   from the phone or by a schedule, so the host owns the sequence: hold, settle, stack, release.
   Routes on the host (`command` with `on = host`, `outlet`) work in every mode. A `command` with
   `on = desktop` is run by the desktop when the host asks. If no desktop is connected at the start
   (a scheduled stack, a capture from the phone) that hold fails by its `on_fail`, and the Schedule
   dialog says so when the stack is scheduled, not when it starts.
4. *Commands are defined locally.* A `command` is read from a settings file on the machine that runs
   it and cannot be created or changed over the network. The host's web page and the desktop can
   enable, disable, test and reorder holds; they cannot change what a hold executes. The host listens
   on the local network, and a command editable from there would be a remote shell. The journal
   records a hold's name, times and outcome, never its arguments or its token, which may carry a key.
5. *Release always happens.*
   - When the capture completes, fails or is cancelled.
   - When `max_minutes` pass: the hold is released, the capture carries on, and the stack is marked
     from that plane. Before the start the planner compares the estimated duration with each cap and
     says "Heating will be released after plane 212 of 300", so the user can raise the cap or split
     the stack.
   - When the process that applied it dies. Before running `hold`, the side that runs it writes a
     small hold record to disk (name, release program, token, deadline) and removes it after a
     successful release. A watchdog outside the capture process (a systemd timer on a Linux host; a
     detached helper on Windows and macOS, started before the hold) releases any record whose deadline
     has passed or whose owner is gone. The host and the desktop also release every record they find
     when they start, which covers a power cut.
   - A release that fails is tried again five times over two minutes. After that it is a standing
     alert on every connected UI ("Heating could not be released", with Retry) and a line in the
     stack's report.
   - What this cannot cover: a machine that never starts again releases nothing. The settings text
     says that a hold whose loss would matter should be one that ends by itself (a thermostat's own
     timed hold), with Strehl's release as the early exit.
6. *Measured, not assumed: "Measure this hold".* An action beside each hold. It runs C3's stillness
   probe (six groups at the plan's shutter) with the hold released, applies the hold, repeats the
   probe every 30 s for five minutes, and releases. It reports what the hold is worth on this rig at
   this shutter ("mid-band signal kept: 0.89 released, 0.98 held") and how long the stand takes to
   settle, which it offers as `settle_s`. A hold that changes nothing is reported as that ("no
   difference within 1 %"), which will be the answer in most rooms. The probe reads the minute it runs
   in, so the first probe has to be taken while the disturbance is present; the action waits for the
   user to start it and says why.
7. *A stillness trace for every stack, whatever the cause.* The positions P4 measures in each group,
   and C3's figure where the plan repeats frames, are kept per plane with the time. The stack's report
   draws them along the stack, marks the spans a hold covered, and names the planes that were less
   still ("planes 31 to 58, 02:10 to 02:25"). A user with no holds learns that something disturbed the
   stand and when. A user with holds sees whether they worked. This is the general form of what the
   round did by hand to find the furnace.
8. *Through a calibration and its review.* The calibration's stillness probe is taken with the holds
   applied and settled, so it reads the state the stack will be shot in. Holds applied for a
   calibration stay applied through the review that follows, within their caps, and the capture
   reuses them; the UI shows the time left, and leaving the Capture step releases them.
9. *In the journal.* For each hold: name, route, held at, settled at, released at, how it ended
   (capture end, cap, watchdog, by hand) and any failure.
10. *Absent.* With no holds configured nothing is shown, nothing runs and no line is added to a report
    except step 7's trace.

**Acceptance.** First on a hold that needs no hardware: `hold` and `release` are a script that writes a
file, and `check` reads it.

- A capture cancelled half-way releases within a minute. Killing the host process during a capture
  releases within a minute through the watchdog; so does killing the desktop for a hold with
  `on = desktop`; so does cutting the host's power and starting it again.
- `max_minutes` releases with the capture still running and marks the stack from that plane.
- `hold` exiting non-zero stops the capture before the first exposure (`stop`) or marks it
  (`continue`). A `check` that reads "released" after `hold` does the same.
- A `release` that fails five times raises the standing alert, and Retry clears it once it succeeds.
- `release` receives the line `hold` printed. The journal holds neither arguments nor token.
- A scheduled stack with an `on = desktop` hold is flagged in the Schedule dialog.
- Every one of the above on Linux (the Pi), Windows and macOS.

Then on the owner's rig, with the owner's thermostat script entered as a `command` hold: "Measure this
hold", started while the furnace runs, reads within 0.02 of 0.89 released and 0.98 held at 1 s (the
night's figures), and a stack shot held shows a flat stillness trace where a stack shot through a
furnace start shows the step (control: the 1 s repeat series of the round, kept as member positions in
`rig/results-memberstack-stillE.json`, must show it).

**Amended (2026-12-11): step 6 and the Linux host, as built and ruled.** Sources: lane c8b's record
and rework ([c8b.md](../../../experiments/frontier-impl-2026-12-10/c8b.md), "Rework"), its review
([reviews/c8b.md](../../../experiments/frontier-impl-2026-12-10/reviews/c8b.md)), lane linux
([linux.md](../../../experiments/frontier-impl-2026-12-10/linux.md), section 4).

- **Step 6 as specified could not work.** It judged each probe by C3's ratio of a long exposure to a
  short one taken in the same minute. The furnace blurs both and cancels in that ratio: on the day's
  `C-hold` series the ratio read "no measurable difference" where the same shutter compared across
  phases reads 0.88 to 0.89 with the heater running against about 1.00 off (reviews/c8b.md, section 5,
  MEASURED). The probe request it used was also refused by every host (C3's amendment).
- **Step 6 now compares phases at one shutter.** Per group, each member's two green lattices' cross
  power (detail that repeats), in contrast units, summed over tiles clear in every group, in B2. The
  long groups are compared with each other and the short ones with each other; the long arm gives the
  verdict and the short arm says "fast" or "slow". A released phase is judged against the held phases
  on both sides in time. The error comes from the scatter between half-phase blocks. Held groups taken
  within `settle_s` are left out. Verdicts: "helps", "less still with the hold applied" (which may
  also mean still settling), or "no measurable difference" with the loss it could have seen. The
  probe's own long-against-short reading stays as a second line and is never the verdict
  (`strehl stillness powers`, `strehl stillness compare`).
- **The settle.** The desktop runs released, held, released, five minutes each. On `C-hold` the stand
  took about eight minutes to settle after the furnace stopped, so that order cannot see the settle
  of a hold like this one, and the settle it offers is not trustworthy there. A settle is offered only
  when the held phase after a release comes back to the level of the held phase before it. On the
  frames of that series the furnace cost **0.90 +- 0.03** of B2 at 3.2 s against the settled stand
  (0.88 at 0.4 s); the comparison as built reads 0.920 +- 0.020 because its reference includes a phase
  still settling (reviews/c8b.md, "Step 6 after rework", questions 2 and 3).
- **At 1 s on the rig** (filled in 2026-12-11; record
  [rig-night.md](../../../experiments/frontier-impl-2026-12-10/rig-night.md), "The readings"; the
  rule below from
  [c8b.md](../../../experiments/frontier-impl-2026-12-10/c8b.md), "Unsettled baseline" and "The
  measure runs held first"). Session 2's re-read with the final build is in
  [rig-session2.md](../../../experiments/frontier-impl-2026-12-10/rig-session2.md). Night of
  2026-12-10/11, 1 s
  ISO 100 long arm and 1/8 s ISO 800 short arm at 56500, f/8, one probe a minute, the furnace's state
  read every 20 s. MEASURED with `strehl stillness compare`:
  - Furnace series, held 10 min (H1), released 5 min with the furnace running at every read (R), held
    15 min (H2). R against H1: **0.935 +- 0.004** kept at 1 s and **0.953 +- 0.009** at 1/8 s, "helps",
    "fast". So the loss at 1 s is smaller than the 0.89 of the acceptance above, which came from the
    research night's series.
  - Control, 30 probes with the heater held off throughout: **no measurable difference** at 1 s
    (1.014 +- 0.009 for probes 10 to 14 against 0 to 9, smallest loss it could see 3.3 %). The short arm
    alone read "worse" in one layout (released 1.8 to 2.3 % stiller), one-arm noise at that band, not a
    verdict.
  - **The stand had not come back 14 minutes after the furnace stopped** (by H2's end), in either arm
    and by the record's own independent measure too; the day's `C-hold` series came back in about 8.
  - **Between 01:09:30 and 01:13:30 of the control, with the heater off and the furnace never running,
    something else shook the stand**: single groups lost up to 24 % at 1 s and 54 % at 1/8 s. The cause
    is not known (UNVERIFIED).
  - What this changes in step 6 (built on `impl/c8c`): judged in its own order the tool first said
    "slow", because the unsettled H2 entered its baseline. Now a held phase that has not come back to
    the level before the release is not a baseline; the loss is judged against settled held frames only;
    with none left the reading is "inconclusive" and **no fast-or-slow word is given without a settled
    baseline**. And the desktop's measure **runs held first** (held, released, held, each held phase
    after the hold's settle wait); a first held phase still drifting is reported, with no number.
- **Step 4 and step 5 on a Linux host.** The watchdog is a systemd timer whose service does not see
  `/home`, `/root`, `/run/user` or the host's `/tmp`. A host `command` hold must keep its programs, and
  the files they read, in `/usr/local/lib/strehl-capture/holds` (root-owned, 0755, created by the
  deploy), and write only in the host's state folder. With the timer as its watchdog the host refuses
  a holds file whose command arguments name a path under `/home`, `/root`, `/run/user`, `/tmp` or
  `/var/tmp`, with a sentence that names the folder to use and never the
  argument (the root's ruling; linux.md section 4; test
  `a_command_hold_the_timer_cannot_reach_is_refused_with_the_folder_to_use`).

**Cost.** None in the engine and none at render. The settle time before a capture, and the room in its
quiet state for the length of one.

**Risks.** A hold left applied: the cap, the watchdog, the start-up sweep and the alert are the guard,
and a hold that ends by itself is the advice. A command that carries a key: never journalled, never
sent over the network. An `outlet` hold on something that minds losing power. A hold that hides a fault
better fixed at the stand; the stiffer frame the owner is building may make this one unnecessary, and
step 6 will say so.

**Falsified by.** "Measure this hold" on the owner's rig showing no difference with the furnace
running: the hold is then not worth having there, and only step 7's trace is left. The watchdog tests
failing on a platform: the `command` route is then not offered on it.

**Depends on / interacts with.** C3 (the probe), P4 (the per-group positions behind the trace), C1 (the
planner's time estimate and the shutter rule for `when`), C5, P1.
