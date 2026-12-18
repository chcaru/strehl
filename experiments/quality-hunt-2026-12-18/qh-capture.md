# qh-capture: frontier capture (quality hunt, 2026-12-18)

Lane `qh-capture`, branch `impl/qh-capture`. Research only: nothing built into the product, nothing
installed, the rig not touched. Scripts and small tables under [qh-capture/](qh-capture/). Evidence labels:
MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. MAKER marks a figure published by a manufacturer; 3RD a
third party's measurement; FORUM a user's claim (web research, 2026-12-18; sources in section 9).

Status: first cut written at 01:30 to 01:53 before rig night 11; **second pass from 05:15 with night 11
measured** (section 10); **third pass from 06:10 after the review** (`impl/qh-review-capture`): entries 01,
05, 08 and 09 corrected in place, the step re-tested with the placement pinned, focus drift measured
(section 10.9). First-cut entries are corrected in place where tonight changed them, each with a
"Second pass" line; the summary table below is the second pass's. The rig requests are in
`C:\strehl-scratch\impl\qh\rig-requests.md`, section "From lane qh-capture".

## 1. Summary

The close-up (2.83x, f/8) is a different capture from the life-size one. Its light is about eight times
dimmer per photosite, so the planner's full exposure is 8 s, and the full-depth plan of 2026-12-17 is 351
planes and 251 minutes. The heating hold ends after 90 minutes, so about two thirds of such a stack is
shot with the furnace free to run. At life size a running furnace costs a tenth of the mid band; the sway
the house drives is 2.8 times larger in pixels at the close-up, so there it may cost far more (DERIVED;
tonight's request R5 measures it). **Second pass:** R5 measured 0.85 of the mid band kept at 2.83x, so the
hold is worth about 15 % there; the larger finding is that a whole close-up (350 planes, 245 minutes) does
not fit one night at all, that the lamp moved by up to 12 to 17 % inside groups for a whole hold, and that
the close-up calibration's survey is three times denser than its own rule. The findings, ranked after the
second pass:

| Id | Finding | Gain | Label | Confidence |
| --- | --- | --- | --- | --- |
| [06](#qh-capture-06-a-whole-close-up-does-not-fit-one-night-plan-it-to-fit) | A whole close-up does not fit one night (350 to 470 planes, 245 to 328 min, 4 to 5 holds); plan it to fit: step 34 and light first | step 34 saves 104 to 164 min with no measurable detail lost (placement pinned); noise power x1.9 in smooth tones | MEASURED times and pinned renders (third pass), DERIVED levers | high (arithmetic), medium-high (step 34) |
| [07](#qh-capture-07-the-lamp-was-unsteady-for-a-whole-hold-after-a-re-light-and-its-light-follows-its-own-power) | The lamp was unsteady for a whole hold after a re-light; its light follows its own power, not the mains | members within 2 % instead of up to 12-17 %; about 1 % colour between members removed | MEASURED | high (light moved), low (picture cost) |
| [08](#qh-capture-08-the-calibrations-survey-at-the-close-up-is-planned-at-a-45-unit-width-and-runs-out-of-time) | The close-up survey is planned at the 45-unit default width: 300 frames, 817 s against a 720 s limit; its cluster is never recognised | with a working cluster and the real width, about 129 frames, 320 s | MEASURED + VERIFIED (review) | high (cause), medium (fix) |
| [09](#qh-capture-09-the-reactive-highlight-rung-depends-on-the-pcs-check-and-takes-one-step-only) | REFUTED as stated (review): no reaction fired on night 11, the PC was checking in the owner's stacks. Survives: one reactive step (4x) falls short of the scarab's 5.8x green; an iterated rung would hold it | untested idea | MEASURED (qh-raw pins) | low |
| [02](#qh-capture-02-at-the-close-up-a-higher-iso-or-a-shorter-shutter-buys-only-time) | A higher ISO or shorter shutter at the close-up buys only time | 8 s keeps SNR 21.0 at the darkest body tones against 10.8 (2 s ISO 400) and 10.7 (2 s ISO 100) | MEASURED (E-R4) | high (noise), medium (visible) |
| [01](#qh-capture-01-the-close-up-outlasts-the-heating-hold-shoot-it-in-held-chunks) | Shoot a close-up in held chunks | avoids start-up planes (0.55 of B2) and running planes (0.91), a few per cent on average (review) | MEASURED (R5, review) | medium |
| [03](#qh-capture-03-more-light-at-the-source-an-led-fibre-source-on-the-same-guides) | An LED fibre source on the same guides | 1.83x light (time, not visible grain); ripple and wander gone; colour: 2 % luminance noise only | MAKER + MEASURED + DERIVED | medium |
| [05](#qh-capture-05-short-rungs-under-the-lamps-ripple-the-rule-cannot-reach-below-1120-s) | Short rungs under the lamp's ripple: only 1/8 s and longer are flat; 1/125 s 0.37 %, 1/250 s 3.1 % | moving 1/200 s to 1/125 s cuts the band about eight-fold | MEASURED (F, qh-raw, review) | medium (defect), low (visible) |
| [04](#qh-capture-04-the-first-plane-after-the-approach-may-need-a-longer-wait) | WITHDRAWN: no ring-down after an approach or a move at 2.83x | none | MEASURED | (negative 11) |

Counts after the second pass: 8 entries (04 withdrawn), 13 negatives (section 6), 9 ideas not tested
(section 8, two of them answered), 5 proposed sessions (section 7; order in 10.8).

## 2. The light budget

Where the photons go, from the lamp to the photosite, at the close-up (f/8 marked, 2.83x).

| Stage | Figure | Source | Label |
| --- | --- | --- | --- |
| Lamp | Schott KL 1500 LCD, 150 W 15 V EFR halogen. 600 lm at step 6, 500 lm at step 5, 250 lm at step 4; lamp life about 50 h, 150 h, 1,500 h at those steps. Electronic knob: stabilised lamp voltage, changes level and colour; mechanical aperture A to E, about 2x a position, colour unchanged | Schott datasheet and manual | MAKER |
| What the plug draws | 165.9 to 170.5 W over an hour | frontier capture.md C5 | MEASURED |
| The owner's step and aperture | not recorded | | UNVERIFIED (session S1 asks) |
| Colour | the owner's white balance is 3300 K in 136 of 146 stacks: blue multiplier 2.57, red 1.78 (green 1). The camera's daylight preset is blue 1.77, red 2.47. For a neutral surface the lamp gives 0.69 times the blue electrons per green electron that a daylight-balanced source would, and 1.39 times the red | ExifTool on the first RAW of every stack in the library | MEASURED (white balance as set; that the set WB matches the lamp is ARGUED) |
| Ripple and wander | 120 Hz ripple 1.5 to 3.2 % of the level; between frames 0.1 to 0.3 % rms settled, 1 to 2.6 % unsettled | frontier capture.md C5 | MEASURED |
| Source polariser | a linear film passes about 0.42 of unpolarised light (XP42 film 42 %, XP38 38.5 %) | Edmund Optics | MAKER (the rig's film type is not recorded) |
| Subject and analyser, crossed | the depolarised diffuse light passes the analyser at one half (cross-polarised image = half the diffuse); a CPL passes about 0.47 of what it lets through | Ma et al. 2007; Breakthrough X4 | MAKER, DERIVED |
| Both polarisers, on the body's diffuse light | about 0.2 of the light without them (-2.3 stops). The 2026 corpus measured CPL stacks at least 1.7 stops down | captures-needed.md section on the CPL | DERIVED; MEASURED (corpus) |
| Lens | green cutoff 0.452 cycles/px at f/8 on night 9's close-up: working f-number 15.1, Airy diameter 5.4 px, object-side NA 0.094 | tiled-step0 README (engine fit); [optics-out.txt](qh-capture/optics-out.txt) | MEASURED cutoff, DERIVED |
| At the photosite | body, e-/s: green p25 347, p50 770, p99 2,560; blue p25 135, p50 308; red p25 139, p50 254 | day 10 calibration survey (`cal-A5.json`, `survey.body`, at 1.26 s, full scale 14,848 DN, 0.400 DN/e) | MEASURED |
| One 8 s frame | green p25 2,780 e- (SNR 53), blue p25 1,080 e- (SNR 33) | [policy-out.txt](qh-capture/policy-out.txt) | DERIVED |
| Read noise | 3.3 e- at ISO 100, 1.4 e- from ISO 400 | frontier capture.md table | MEASURED |
| Dark signal | 0.15 to 0.45 DN at 3.2 s (0.4 to 1.1 e-); at 8 s pending | frontier capture.md C1; tonight's darks (qh-raw R2, qh-capture R3) | MEASURED / waits on tonight |

**What limits the picture at 8 s.** Per frame, photon noise: read noise matters only under about 41
electrons a frame (section 4) and the body's lower quartile collects 1,080 to 2,780. Dark signal at 8 s
is expected near 1 to 3 e- (scaled from 3.2 s), a shot noise of under 2 e- (DERIVED; tonight's darks
check it). Over the stack: the hold. The plan is 251 minutes; the hold covers its first 75 to 90 minutes
(the desktop's own words on Accept's plan: "Heating will be released after plane 127 of 351", or "98 of
351" under the calibration's stand; rig-day10.md, A6a). Drift over four hours is absorbed by the global
alignment (not a capture limit, ARGUED). And where detail ends: on night 9's close-up detail above noise
ends at about 0.7 of the optics' cutoff (tiled-step0 README, MEASURED), so noise, not diffraction or
sampling, sets where fine detail stops there; more light moves that point (section 5 and
[optics-out.txt](qh-capture/optics-out.txt)).

**Ways to more photons a second without changing the look**, ranked by gain over cost:

| Rank | Change | Gain | Cost and look | Needs the owner |
| --- | --- | --- | --- | --- |
| 1 | LED fibre source on the same guides (Schott KL 2500 LED: 1,100 lm at a 9 mm guide, about 5,600 K, DC, "matches a 250 W halogen") | +0.87 stop overall against 600 lm; per channel about +1.4 stop blue, +0.9 green, +0.4 red (DERIVED from lumens and the white-balance ratios); no 120 Hz ripple, no lamp wander (MAKER claims "ripple free DC") | a purchase (price not checked); same guides, so same light geometry and look; colour changes (cooler), handled by white balance | buy and swap |
| 2 | Guides closer to the subject | inverse square: 0.71 of the distance is +1 stop (ARGUED: holds for a small source, not for light already filling a diffuser) | free; the light's size and angle change, so the look can change | move the guides (S1) |
| 3 | A second source into the same diffuser | +1 stop for an identical second source | a purchase; same look if the diffuser mixes them | buy and place |
| 4 | Lamp step | step 6 over step 5: +0.26 stop at a third of the lamp's life | not advised: life 50 h | read the knob (S1) |
| 5 | Better polariser film at the source | +0.15 stop if the film is a 38 % type (42.6 % against 38.5 %) | small cost | identify the film |
| known | Flash (frontier C8; owner's study) | speed about 3x, no motion inside the exposure | see C8 and the flash note; highlight rungs unsolved | buy |
| not | ISO, aperture, dropping the polarisers | none (section 4); aperture refused (f/8 measured 1.23x the detail of f/5.6 at the close-up, rig-day10 A5); polarisers +2.3 stops but the glare returns | | |

## 3. The exposure policy model

Script [policy.py](qh-capture/policy.py), output [policy-out.txt](qh-capture/policy-out.txt). Inputs, all
from the records: the close-up plan (56,169 to 62,109, step 17, ladder every 2 planes at 1.3 s with a
reactive 1/8 s; rig-day10.md A6a and C3); the body's rates above; gain and read noise; the cadence `4 T +
3.1 s` with a floor of 4.6 s; the hold's 90-minute cap and 900 s settle (rig-day10.md part 2); the
furnace's loss at life size (0.90 of B2 at 1 to 3.2 s, frontier C8). One ASSUMED figure: a 20-minute
break for the house to recover between held chunks.

The unit is C1's: signal-to-noise power per unit of depth, light per depth (`T x light / step`) times the
signal power the motion leaves (held planes 1, unheld planes the furnace's kept share). The furnace's
kept share at the close-up is given two ways: as measured at life size (B2 0.90, B3 0.75), and scaled by
the magnification as a rigid translation (sigma 0.29 -> 0.81 px: B2 0.43, B3 0.10; ARGUED from the
2026-11-23 stillness test, sway 0.18 px rms at life size against 0.46 to 0.62 px at closest focus).

| Policy | Minutes | Planes held | Light per depth | SNR a frame, green / blue p25 | B2 (x1, 2.83x) | B3 (x1, 2.83x) |
| --- | --- | --- | --- | --- | --- | --- |
| P0 today: ISO 100, 8 s | 266 | 0.30 | 1.00 | 53 / 33 | 0.93, 0.60 | 0.82, 0.36 |
| P1 ISO 100, 2 s | 126 | 0.68 | 0.25 | 26 / 16 | 0.24, 0.20 | 0.23, 0.18 |
| P2 ISO 400, 2 s | 126 | 0.68 | 0.25 | 26 / 16 | 0.24, 0.20 | 0.23, 0.18 |
| P3 ISO 100, 8 s, held chunks | 371 | 1.00 | 1.00 | 53 / 33 | 1.00, 1.00 | 1.00, 1.00 |
| P4 4x light, 2 s | 115 | 0.75 | 1.00 | 53 / 33 | 0.98, 0.86 | 0.94, 0.78 |
| P5 2x light, 4 s, chunks | 200 | 1.00 | 1.00 | 53 / 33 | 1.00, 1.00 | 1.00, 1.00 |
| P6 8 s, step 25, chunks | 255 | 1.00 | 0.68 | 53 / 33 | 0.68, 0.68 | 0.68, 0.68 |
| P7 8x light, 1 s | 91 | 0.98 | 1.00 | 53 / 33 | 1.00, 0.99 | 0.99, 0.98 |

Stack time against light ([light-time.txt](qh-capture/light-time.txt)): x1 266 min, x1.83 174 min, x2
165 min, x4 115 min, x8 91 min (the first that fits one hold).

**The policy it gives (DERIVED).**
1. For one plane and a fixed number of seconds: one frame at base ISO, as long as full scale and
   stillness allow. Several shorter frames pay the camera's 3.1 s a group each; a higher conversion-gain
   ISO gains under 2 % SNR at the body's tones (section 4).
2. For the stack at a fixed time: light per depth is the currency (C1). The shutter is the cheaper way to
   buy it. More frames per plane and a finer step buy the same light at the overhead's price; the finer
   step also samples depth a little better (known ground: no measured gain).
3. New at the close-up: when a stack outlasts its hold, do not shorten the shutter to fit. Shoot held
   chunks (entry 01) or add light (entry 03). Shortening loses 75 % of the light for a hold that, at life
   size, is worth 7 to 10 %; even at the scaled furnace loss P0 keeps 0.60 / 0.36 against P1's 0.20 / 0.18.
4. The one case where a short held frame beats a long unheld one is a band where the furnace keeps
   under a quarter of the signal: B3 at the scaled loss (0.10). Tonight's R5 says whether that exists.

**Its check (waits on tonight).** R4 (interleaved 8 s ISO 100, 2 s ISO 400, 2 s ISO 100 at the repeat
plane): the 2 s arms must read noise power 3.5 to 4.5 times the 8 s arm's on lit smooth tiles (the model
gives 4.0 from photons, 4.1 with ISO 100's read noise), and ISO 400 against ISO 100 at 2 s within 5 %. If the 8 s
arm's mid band reads more than 4 % below the 2 s arms' after clip-matching, in-exposure motion at the
close-up is larger than the model's held value of 1 and policy 1 needs a cap. R5 (repeat groups with
the furnace running) gives the furnace's kept share at 2.83x, which sets the table's last four columns.

## 4. Lead by lead

**Lead 1, light.** Section 2.

**Lead 2, exposure strategy.** Section 3. The higher conversion gain on this sensor starts between ISO
320 and 400 (MEASURED in the frontier; 3RD for the A7R V gives 320). At equal exposure time ISO 400 beats
ISO 100 by 10 % in SNR only under about 41 electrons a frame (DERIVED from 3.3 and 1.4 e-); the body's
lower quartile collects 270 e- in blue even at 2 s. The owner's library holds 14 stacks at ISO 3200 and
one close-up at ISO 800 and 1.6 s (`stack-1796854665711-8919`, the razor), each a choice of time over
light; at the close-up that choice is entry 02.

**Lead 3, timing.** The waits: the settle after a move, 500 ms from the camera's focus-result event
(`ptp.rs`, `focus`; measured lag figures in its comments), and 2000 ms for the first plane after the
approach (`worker.rs`, `AFTER_APPROACH_MS`, MEASURED 2026-11-20: 45 of 48 groups passed at 500 ms, two
misses on the first plane; 48 of 48 at 2000 ms). Between the four shots: the camera's own sequence at its
shortest interval, 0.50 to 0.61 s between objects beyond the shutter (night 9, C7 (a), MEASURED). The
lens leaves for the next plane during the last RAW's transfer. Known ground: a settle of 100 ms to 2 s
made no difference, and a longer pixel-shift interval did not help (H26, 2026-11-28). The first frame
after a move: the Start's ring-down (entry 04) is the one measured effect.

**Lead 4, the shutter and the lamp.** The readout is about 0.1 s (DERIVED 101 ms in the frontier;
forum figures 98 and 111 ms for the A7CR; Kasson measured about 1/10 s on the A7R IV at 14 bits). The
camera's times are powers of two, so the whole-period times at 120 Hz are 1/8 s, 1/4 s and every longer
time; 1/15, 1/30, 1/60 and 1/125 s keep 0.04 to 0.07 of the ripple (frontier C5, built behind a switch,
off). Tonight's close-up ladder (1.3 s, 1/8 s) is flat. The owner's life-size plan's reactive rung,
1/200 s, keeps 0.52 (entry 05). The only time under 1/60 s that is near flat is 1/125 s; a DC source
(entry 03) is the general cure.

**Lead 5, camera settings.** Section 6, negatives 1 to 3.

**Lead 6, optics.** At the close-up the optics' green cutoff (0.452 cycles/px) sits at 0.90 of the
photosite Nyquist frequency and at 1.81 of the Bayer red and blue Nyquist frequency: green is sampled
adequately by the sensor alone, and four-shot's value there is colour sampling and SNR, not luminance
resolution (DERIVED; consistent with "pixel shift as resolution ... indistinguishable from four averaged
exposures", known ground). Aperture by magnification: f/8 was measured better than f/5.6 at the close-up
(1.23x the finest detail, rig-day10 A5) and f/7.1 no better than f/8 at life size (C4); nothing to change.
The converter's cost against other routes to 2.83x: an objective of NA 0.14 used at 2.8x would give a
working f-number of 10 against 15.1, 1.5 times the cutoff and 2.3 times the light per photosite, but it
needs a rail and a tube lens (known ground: macro-rail research and the close-tile note, which put the
objective route at 10x; parked with tiling). Stray light: negative 9 and session S3.

**Lead 7, new capture methods.** Survey 1's R5 to R10 already list switched polarisation banks, direction
channels, a wing mode, UV fluorescence and diffusion, each with a test. This lane adds the sessions that
run them with the rig as it stands (section 7) and the published basis for the polarisation pair (Ma et
al. 2007: cross = half the diffuse, parallel = half the diffuse plus the specular, so diffuse = 2 x cross
and specular = parallel - cross).

## 5. Entries

### qh-capture-01: The close-up outlasts the heating hold; shoot it in held chunks
- Where: host (capture controller), with a desktop readout
- What is lost today: a full-depth close-up of the weevil is about 351 planes and 251 minutes; the hold
  releases after 90 minutes, so 64 to 70 % of the planes are shot while the furnace may run, which at
  life size costs a tenth of the mid band and at 2.83x may cost much more.
- Evidence: MEASURED, the plan and the cap: rig-day10.md A6a ("Heating will be released after plane 127 of
  351"; "98 of 351" under the calibration's stand) and part 2 (the cap released mid-stack at plane 54 of
  B5, `ended: cap`, the stack ran on). MEASURED at life size: furnace 0.90 to 0.935 of B2 kept (frontier
  C8; rig-night.md). DERIVED: the policy model (section 3) and the scaled furnace loss. Commands:
  `python -I policy.py` in `qh-capture/` (Python 3, no inputs beyond the constants it cites).
- Cause: the close-up's light (entry 03) sets 8 s; 8 s sets 43 s a plane; the cap is fixed at 90 minutes
  from hold-on. Shown by the plan's own arithmetic.
- Proposed fix: a hold field `chunks` (off by default) with `recover_minutes` (default 20). With it on,
  the host never starts a plane that would end past the cap: it finishes the group, releases every hold,
  waits `recover_minutes` (camera and lamp left on, so no new warm-up), applies the holds again, waits
  their settle, and resumes at the next plane with the same plan. The journal marks each chunk; the plan
  view shows "3 held chunks, 6 h 11 min" beside today's "Heating will be released after plane 127". By
  hand: the same as two or three captures resumed from a plane, with `ask` holds. Generic: a refrigerator
  or a fan hold gets the same pause. Files: `crates/strehl-capture/src/hold.rs` (cap), `worker.rs`
  (plane loop), `program.rs` (time), `crates/strehl-ui/src/capture-holds.rs`.
- Expected gain: on the 64 to 70 % of planes shot unheld today, B2 signal power x1.07 to x1.11 if the
  close-up's furnace loss equals life size's, up to x2.3 (B2) and x10 (B3) if it scales with the
  magnification (DERIVED; R5 decides). Per stack in C1's unit: 0.93 -> 1.00 or 0.60 -> 1.00 in B2.
- Cost and risks: +105 minutes on a 251-minute plan (371 against 266); the camera and lamp on for that
  time; the house's temperature (the cap exists for it; the recovery is the user's setting). Risk: drift
  over a 35-minute pause (the camera keeps warming): the global pairwise alignment is built for it
  (ARGUED; check on the first chunked stack that the chunk seam shows no step in placement). No render
  cost. Rule 51: none (capture side).
- Control: R5 tonight. If the furnace's loss at 2.83x is within 3 % of the held repeat set's, the entry
  falls to the life-size figure (x1.07 to x1.11 on unheld planes) and its value is small against the time.
  The comparison must be at one plane with matched clipping, and the held arm must be settled (the
  "Measure this hold" rule).
- Known ground: frontier C8 (holds, the cap), the kept hold, the cap's wording rows (ML
  `frontier-impl-cap-words-2026-12-17`); "split the stack" exists only as words. Chunking is new.
- Confidence: medium. The plan arithmetic is measured; the size of the gain rests on R5.
- **Second pass (R5 measured, section 10.5):** the furnace keeps **0.85 +- 0.06 of B2** at 2.83x (8 s,
  six groups, against the nearest held groups; groups land within 0.15 photosite of the held ones). So
  the gain on planes shot unheld is about **x1.18**, not up to x2.3; the scaled prediction is refuted.
  The entry stands as the means of spreading a close-up across holds (entry 06), where depth coverage is
  the larger reason.

- **Third pass, corrected by the review (`impl/qh-review-capture`, `reviews/qh-capture.md`):** per group the furnace reads **0.546 at its start-up** (the first
  group after the release, the furnace starting at once) and **0.87 to 0.91 while running** (five groups),
  against a held trend that itself falls 0.18 % a minute (focus drift, section 10.9). Against that trend a
  running furnace keeps about 0.91 of B2 (x1.10), on the roughly 30 % of unheld time it runs (7 minutes in
  24 on the night's thermostat log), and a start keeps about 0.55 on the one or two groups that catch it.
  So the hold's worth at 2.83x is in never shooting start-up and running planes; averaged over an unheld
  stack the B2 cost is a few per cent, with rare bad planes. The "x1.18" above is withdrawn.
### qh-capture-02: At the close-up, a higher ISO or a shorter shutter buys only time
- Where: capture (planner advice; desktop Exposure step)
- What is lost today: a close-up shot at a higher ISO to shorten it (the library's razor stack, ISO 800 at
  1.6 s, one eighth of the full exposure's light) keeps a quarter to an eighth of the light, and its fine
  detail ends 18 to 27 % lower in frequency at a quarter of the light, 28 to 46 % lower at an eighth.
- Evidence: DERIVED from MEASURED inputs. (a) Read noise 3.3 against 1.4 e- and the body's measured rates:
  ISO 400 at 2 s reads SNR 16.37 against ISO 100's 16.11 at blue p25 (1.6 %); the break-even of 10 % is 41
  e- a frame ([policy-out.txt](qh-capture/policy-out.txt)). (b) Detail end: measured at 0.70 of the cutoff
  at night 9's light; half the light moves it to 0.62 to 0.64 of the cutoff, a quarter to 0.51 to 0.58, an
  eighth to 0.38 to 0.51
  (diffraction MTF, flat and f^-2 subject spectra; [optics-out.txt](qh-capture/optics-out.txt)). (c) The
  policy table: P1 and P2 keep 0.20 to 0.24 of today's SNR power per depth, against 0.60 to 0.93 for
  today's long unheld planes. MEASURED: the library's ISO census (14 stacks at ISO 3200, the razor at 800;
  `settings-census.tsv`).
- Cause: photon noise dominates every body tone at the close-up; a higher gain adds no photons.
- Proposed fix: no new switch. The planner's existing rule (frontier C1 as built: base ISO, never less
  light than today without a measured reason) stays; at the close-up the Exposure step shows the light a
  chosen ISO gives up ("ISO 800 at 1.6 s: 1/8 of the light; fine detail ends about a quarter lower") and
  offers held chunks (entry 01) when the reason is the hold. Files:
  `crates/strehl-ui/src/capture-measure.rs`.
- Expected gain: for stacks the owner would otherwise shorten: 4 to 8 times the light; detail end +22 to
  +36 % in frequency against a quarter of the light, +38 to +86 % against an eighth (DERIVED; the flat
  spectrum is the upper figure; restoration and aberrations not modelled).
- Cost and risks: a longer stack. The risk is motion inside long frames at 2.83x, measured large before
  the hold existed (2026-11-23: 1 s kept 0.65 to 0.82 of fine signal against 1/4 s). R4 tonight
  re-measures it under the hold.
- Control: R4 tonight (section 3, "Its check"). The noise ratio between 2 s and 8 s must read about 4; if
  the 8 s arm loses more than 4 % of mid band to motion, the rule needs a stillness cap at 2.83x (C1 step
  5 has the mechanism).
- Known ground: C1 (base ISO, longest shutter), DI List 3 ("ISO in place of exposure: SNR 12.1 vs 11.0");
  close-tile note (1 s at closest focus). New: the close-up's own numbers and the hold as the reason a
  user shortens.
- Confidence: medium-high for the noise side (measured inputs, standard model); medium for the net,
  until R4.
- **Second pass (R4 measured, section 10.1):** on the 96 smooth tiles of the subject's darkest quarter,
  **SNR 21.0 at 8 s ISO 100, 10.8 at 2 s ISO 400, 10.7 at 2 s ISO 100** (ratio 1.95; ISO 400 over ISO 100
  1.005; measured over model variance 1.05 / 1.02 / 0.91; `noise_r4.py`, 16 frames an arm). Minutes saved by
  2 s: 24 s a plane on the base group, about 150 minutes on a whole close-up (245 -> about 95). The noise
  half is now MEASURED (confidence high); whether half the SNR shows in the close-up's picture is not shown
  (no rendered 2 s slab; a reviewer found the 8 s slab not noise-limited, so 2 s may pass, and only a pair
  can say). The proposed rule changes: base ISO stays (the high-gain ISO buys nothing); a shorter shutter
  is a lever for depth (entry 06) to be priced by a rendered pair, not a free gain.

### qh-capture-03: More light at the source: an LED fibre source on the same guides
- Where: rig (hardware), with nothing in the software beyond the lamp's colour in a profile
- What is lost today: at the close-up the lamp sets an 8 s shutter and a four-hour stack; its 3300 K
  colour gives blue 0.69 times the electrons a daylight-balanced source would, on a subject whose scales
  are blue-green; its 120 Hz ripple bands short rungs and its level wanders.
- Evidence: MAKER: KL 1500 LCD 600 lm at step 6 (500 at step 5), KL 2500 LED 1,100 lm at 9 mm, about
  5,600 K, "ripple free DC". MEASURED: white balance in 146 stacks (3300 K: blue 2.57; camera daylight
  preset blue 1.77); body rates by colour (blue p25 135 e-/s against green 347); ripple and wander (C5).
  DERIVED: stack time against light (light-time.txt: x1.83 gives 174 min against 266) and detail end
  (+7 to +9 % in frequency at 2x light).
- Cause: a 150 W halogen through fibres; shown by the maker's figures and the measured rates.
- Proposed fix: replace the KL 1500 LCD with an LED cold-light source that takes the same guides (the KL
  2500 LED is one; others not checked), on the same Shelly plug. Software: the lamp's ripple frequency
  setting (C5) set to none; white balance from a target (session S4).
- Expected gain: +0.87 stop overall; per colour about +1.4 (blue), +0.9 (green), +0.4 (red); close-up
  266 -> about 174 minutes at equal light per depth, or the same time at 1.8 times the light; the
  ripple's bands and the lamp's wander gone (MAKER claim; check with C5's 60-frame series and the
  12-cycle line at 1/250 s).
- Cost and risks: a purchase (price not checked). The maker's lumens are at the guide's end; coupling into
  the owner's guides and diffuser is not known (ARGUED: same guide diameter class). LED spectra have a
  deep cyan gap and a red tail that differ from halogen, which changes colour rendering of the
  structural colours (session S4's target is the control). The KL 1600 LED (680 lm) gives only +0.18 stop
  and is not worth it.
- Control: before buying, nothing on the rig can test it. After: the same survey body levels per colour
  at the same lamp geometry, against today's day 10 survey.
- Known ground: survey 1 R3 (a COB LED, figures from a forum, the KL 1500 "dim"); C5 step 4 ("a regulated
  source is the real cure"); C8 (flash). New: the measured per-colour budget, the same-guide LED that
  keeps the look, the blue deficit from the WB tables, and the hold-time consequence.
- Confidence: medium. The rates and colour are measured; the gain rests on maker figures.
- **Second pass (section 10.6 and entry 07):** qh-raw's negative and this entry measure different things:
  the colour alone changes developed luminance noise by 2 % (qh-raw); the +0.87 stop is quantity. The
  entry's case is now quantity (a whole close-up 245 -> about 155 minutes) and steadiness (tonight's lamp
  moved up to 12 to 17 % inside a group and carried 0.6 to 3.3 % ripple bands under 1/8 s), not blue.

### qh-capture-04: The first plane after the approach may need a longer wait
- Where: host
- What is lost today: at a Start, plane 1's first one or two members can be softer than the rest (a
  ring-down over seconds).
- Evidence: MEASURED once and reviewed: night 5, plane 1 member 1 at 0.959 and member 2 at 0.983 of its
  retake 17 s later, members 3 and 4 clean (frontier-impl README, "Night 5's soft start";
  reviews/night6-analysis.md). Night 7's first group 0.961 / 0.972 / 0.970 / 1.000 against a median of
  0.973 (UNVERIFIED, unreviewed). The host waits 2000 ms after the approach (`AFTER_APPROACH_MS`).
- Cause: not known. The approach is the longest move of a capture; a ring-down of the stand after it fits
  (ARGUED).
- Proposed fix: if R2 tonight shows the ring-down at 2.83x, lengthen `AFTER_APPROACH_MS` to cover it (the
  time to member 3 at 1 s is about 3.5 s, so 5000 ms; costs 3 s a stack). No shutter spent.
- Expected gain: one plane a stack: 2 to 4 % of its first member's fine signal.
- Cost and risks: 3 s a capture.
- Control: R2 (first groups after an approach against the repeat set's later groups); if member 1 of the
  first group sits inside the spread of later groups' members, drop the entry.
- Known ground: night 5 and 7 records; the 2026-11-20 settle test that set 2000 ms; DI List 3 (settle
  between planes, no effect).
- Confidence: low.
- **Second pass: WITHDRAWN.** No ring-down at 2.83x tonight: 17 survey runs of `E`, each starting with
  the approach and the 2000 ms settle, read member 1 over members 2 to 4 at 0.999 in the first group and
  0.993 in the second (paired +0.009 +- 0.005); `C2`'s groups after a +17 move and back 1.005 against
  0.993 unmoved (`sharp.py`; negative 11). Night 5's soft start is not reproduced with today's 2000 ms
  settle.

### qh-capture-05: Short rungs under the lamp's ripple: the rule cannot reach below 1/120 s
- Where: capture (planner), rig (source)
- What is lost today: the owner's life-size plan (restored after every rig night: ladder every 2 at 1/20
  s, reactive 1/200 s) puts its reactive rung on a time that keeps 0.52 of a 1.5 to 3.2 % ripple: row
  bands of 0.8 to 1.7 % and a colour error of that size between members in the glints it fuses.
- Evidence: DERIVED from MEASURED ripple (C5 table: 1/100 s line 0.34 %, 1/160 s 0.96 %; 1/200 s too dark
  to measure there) and the camera's power-of-two times (1/200 s nominal is 1/203 s: 0.59 periods).
  The plan's rungs: rig-night9.md part 0 and rig-day10.md part 4. C5's rung rule is built and off, and it
  moves a banded rung only to a shorter time; under 1/120 s every shorter time is more banded (1/250 s
  keeps 0.68).
- Cause: the lamp's AC ripple and a readout of about 0.1 s.
- Proposed fix: let the rung rule move a rung under 1/120 s up to 1/125 s (0.066 kept) when the census
  shows the glints fit within 2/3 stop more exposure; otherwise keep it and record the band size in the
  stack's report. The real cure is entry 03.
- Expected gain: bands in reactive rungs from 0.8 to 1.7 % down to about 0.1 to 0.2 %; visible only, if at
  all, as a faint colour pattern in fused glint cores (not shown; the frontier found nothing in a
  developed picture).
- Cost and risks: 2/3 stop more clipping in the reactive rung.
- Control: tonight's flicker groups (the rig lane's short-exposure set) must show the 12-cycle line at the
  owner's 1/200 s; a planted 1 % row band in a reactive group, rendered, must show in the glint's colour
  before the entry is worth building.
- Known ground: frontier C5 (rule built, off; the 50 Hz correction). New: the owner's actual rung and the
  rule's one-way reach.
- Confidence: medium that the bands exist; low that they are visible.
- **Second pass (`F`, measured by qh-raw, `banding2-night11-F.tsv`):** row-band line 1/8 s 0.023 % (null
  0.019), 1/25 s 0.27 %, 1/30 s 0.32 %, 1/50 s 0.66 %, 1/60 s 0.35 %, 1/100 s 0.83 %, **1/125 s 0.63 % (null
  0.32)**, 1/250 s 3.3 % (null 0.6). The first cut's fix (move 1/200 s to 1/125 s, about 0.1 to 0.2 %) is
  wrong on tonight's lamp: 1/125 s is banded. Only 1/8 s and longer are flat. The close-up's own ladder (1.3
  s, reactive 1/8 s) is flat; the owner's life-size reactive 1/200 s sits between 0.63 and 3.3 %. Corrected
  fix: keep reactive rungs at 1/8 s or longer where the census allows; under that, record the band size,
  and treat a DC source (entry 03) as the cure. Entry 09's second rung inherits this.

## 6. Negatives (looked at and found clean)

1. **The camera's RAW settings are clean in every stack.** The first RAW of all 146 stacks in the library
   (MEASURED, `settings_census.py`, ExifTool, [settings-census.tsv](qh-capture/settings-census.tsv)): Sony
   uncompressed 14-bit in 146; Long Exposure NR off, High ISO NR off, SteadyShot (`ImageStabilization`)
   off, electronic front curtain off, vignetting, CA and distortion correction off, DRO off, multi-frame
   NR off in 146. Shutter count 2 (or 0) in every stack: the mechanical shutter never fires (the body
   shoots electronically). White level 15360 and black 512 in all. This closes survey 1 R12's "untested:
   SteadyShot or lens OSS active".
2. **The electronic shutter gives 14 bits.** The 1.6 s ISO 800 member of `stack-1796854665711-8919` uses
   every low bit (values mod 4: 0.241 / 0.242 / 0.241 / 0.276, the excess at 3 being the clip at 16383);
   15,814 distinct values in a 4000 x 6000 crop (MEASURED). Sony lists the A7CR's single e-shutter shots
   as 14-bit for every RAW type (MAKER).
3. **Long Exposure NR cannot run.** Unavailable with the electronic shutter (MAKER, help guide), off in
   every RAW (negative 1), and the cadence `4 T + 3.1 s` holds to 3.2 s with no dark frame (MEASURED).
   The host checks RAW type and compression before every group (`ptp.rs`, `mode`); SteadyShot and the
   shutter type have no PTP property (H29) but are in the EXIF; a receiver check of the first RAW would
   guard a by-hand change (not proposed as an entry: nothing found to guard against).
4. **A higher conversion gain gains nothing at the close-up's tones** (entry 02, the noise half).
5. **The pixel-shift interval** (H26, 2026-11-28: shortest against 1 s and 3 s, no help). The lane's first
   rig request repeated it and was withdrawn.
6. **The settle between planes** (DI List 3: 100 ms to 2 s, no effect).
7. **Sampling at the close-up.** The green cutoff is 0.90 of the photosite Nyquist frequency; the sensor
   does not limit green there (DERIVED from the measured cutoff).
8. **Lens corrections and shading are not baked into the RAWs** (negative 1; MAKER pages are silent,
   forum reports say shading correction alters raw values only when switched on).
9. **The ground's light.** On a life-size black-ground stack (`stack-1796268703331-23913`, 2.5 s, ISO
   100, frames 1 and 405) the ground away from the subject reads 7 to 12 DN (7 to 12 e-/s, 0.8 to 1.3 %
   of the subject's median), with a gradient across the frame (8 to 14 DN in the placebo rings) and no
   fall with distance beyond 64 cells; the rise within 32 cells is the subject's own defocused light, not
   separable from glare on one frame (MEASURED, `glare.py`). Dark signal is 50 times smaller. So the
   ground is lit, not dark; the engine keys it black (default on). Whether any of it is lens glare needs
   session S3; no capture entry follows from one frame.
10. **Lucky selection among repeated frames, at life size.** Held, a 1 to 4 s exposure keeps 0.98 to 0.99
    of the mid band against a short one (C1 table), so choosing the best of several frames can gain at
    most 1 to 2 % there (DERIVED). At 2.83x it waits on the repeat set (idea 1).
11. **No ring-down after an approach or a move at 2.83x** (second pass; entry 04 withdrawn; `sharp.py`).
12. **No spatial filter on long exposures up to 8 s** (qh-raw on tonight's darks: hot sites grow with time,
    photon noise white at every time; the 8 s readout's extra dark variance is 1.5 % of the variance at 100
    DN). Idea 2 answered.
13. **Placement at one plane over an hour:** held groups wander under 0.3 photosite in an hour at 2.83x and a
    running furnace moves them 0.15 (`shifts.py`); nothing a capture must correct.

## 7. Proposed sessions that need the owner's hands

Each is short and needs nothing bought. Times include setting up; captures at the close-up as staged.

- **S1, the light as it stands (15 min).** (1) Read and say the KL 1500's display (step, colour
  temperature) and the mechanical aperture's letter. (2) Measure, with a ruler, each guide's tip to the
  subject and say whether a diffuser sits between. (3) Run the calibration's survey once as staged. (4)
  Move the guides to 0.7 of their distance, same angles; survey again. (5) Put them back. Decides: the
  inverse-square gain on this rig, whether the look changes (the two survey frames side by side), and the
  lamp's life at its step.
- **S2, the sheen pair (20 min, the owner's question).** (1) Choose 8 planes across the weevil's scales.
  (2) Shoot them as today (crossed). (3) Rotate the polarising film at the source by 90 degrees (not the
  lens's filter, so the camera is not touched); shoot the same 8 planes at the same exposure (the ladder
  takes the brighter glints). (4) Rotate it back. Analysis (scripts in this lane, no product change):
  diffuse = 2 x crossed, sheen = parallel - crossed, per plane after alignment; a render with sheen added
  at 0, 0.25, 0.5 and 1. Decides: whether a "sheen" control in Develop (survey 1 R5's glare control) shows
  body colour unobscured with some sheen kept, from two passes and no new hardware. The automatic path
  (survey 1 R5: switched banks, or a servo on the source film) follows only if the owner likes the result.
- **S3, stray light (15 min).** (1) With the lamp as staged, lift the specimen out; shoot 4 frames of the
  bare ground at the stack's base exposure and 4 with the lens capped. (2) Put the specimen back; shoot 4.
  (3) Add a black flock card or a hood around the front of the lens, nothing in the light's path; shoot 4.
  Decides: the ground's own light, the light the subject throws onto it (with minus without, away from
  the subject), and what a hood or flag removes (veiling glare near the subject). Feeds the ground key.
- **S4, a colour target under the rig's light (20 min; known ground S1 Q44, SP GT3: the colour matrix is
  built and off waiting for this).** A small reflective colour target that fits the life-size field (36 x
  24 mm; a nano-size checker or loose painted chips; product sizes not checked), laid flat on the ground at
  the subject's height; four-shot, crossed polarisers as shot, one plane at the base exposure and one
  ladder rung; then the same with the polarisers parallel. Decides the colour matrix for this lamp and
  polariser state, and whether the polariser state changes it.
- **S5, a second light direction (15 min, only with a second source to hand).** One plane: light A alone,
  B alone, both; check that A + B equals both within 1 %, then view A against B. Decides whether direction
  channels (survey 1 R7) separate shape and texture on this subject before any hardware is bought.

## 8. Ideas not tested (each with the experiment that would settle it)

1. **Lucky selection at the close-up.** The repeat set tonight (qh-raw R1): per group, the members' fine
   cross-power at one plane; the best of 8 against the mean. Settles whether selection or weighting by
   measured stillness gains more than 3 % at 2.83x.
2. **A spatial filter on long exposures ("star eater").** The A7R IV filters from 3.2 s (3RD); for the A7R
   V the reports conflict (FORUM); nothing for the A7CR. The close-up's base is 8 s. Settled by R3 tonight:
   hot sites and the dark-noise spectrum against shutter time from 1 s to 8 s. If filtered from some
   time, a camera-profile entry caps the planned shutter below it.
3. **Plug power as a light meter.** R5 of this lane's first draft (withdrawn for rig time): frame level
   against the plug's power at 1 Hz, in C5's 40-minute off-on series. Settles whether the wander is the
   supply.
4. **A source polariser on a servo** (generic "polariser state" equipment with an `ask` by-hand route).
   After S2 only.
5. **Direction channels and relighting** (survey 1 R7). After S5 only.
6. **A flat field made by the rig.** Known ground (4S item 1, built, off). The rig could defocus a white
   card at each aperture; settled by S3's bare-ground frames plus a card.
7. **Dark frames at a stack's end** (qh-raw R2 covers it; frontier C4's matched darks).
8. **Focus dither between passes.** Equivalent to a finer step in light per depth; known ground found no
   direction in finer steps for noise. A two-pass capture with a half-step offset against one pass at the
   half step, both rendered, would settle whether interleaved passes (which spread drift) differ.
9. **An objective at the close-up** (NA 0.14 at 2.8x: 1.5x the cutoff, 2.3x the light per photosite,
   DERIVED). Needs a rail; parked with tiling.

## 9. What waited on tonight, what was not looked at, what is kept

**Waited on rig night 11, answered in section 10:** R2 (no ring-down; entry 04 withdrawn), R3 (no spatial
filter; idea 2 answered, by qh-raw), R4 (MEASURED; entry 02), R5 (MEASURED; entry 01), the flicker groups
(entry 05 corrected), the repeat set (idea 1: not measurable tonight, the lamp's wander dominates). R1 was
withdrawn (known ground).

**Not looked at:** the lamp's heat on the specimen; the camera's thermal drift beyond the records; the
host's retake policy; sixteen-shot capture (the engine has no assembly); the light's angle and diffusion
(survey 1 R10).

**Kept on disk** (second pass): `C:\strehl-scratch\impl\qh-capture\r\` (the three renders of night 11's product
stack: masters and results, about 2.7 GB, for the review's re-run; delete after it), `...\arms\` (the
every-2nd and every-3rd plane folders: hard links into night 11's product folder, no extra space; delete with
the renders), `...\n11\` (powers, pixel-shift reports, level tables: under 100 MB). Restored RAWs were
deleted after each read. Nothing was written to `D:\StrehlCaptures` or to `caps\night11`. The scratch copy
of the lens memory taken in the first pass was deleted in the second.

**Sources (web, 2026-12-18).** Schott KL 1500 LCD datasheet (galvoptics.co.uk) and manual
(manualzilla.com/doc/6139578); KL 2500 LED sheets (media.schott.com; medicaltools.se kl2500led); KL 1600
LED sheet (assets.fishersci.com); Edmund Optics XP42 film page; Breakthrough X4 (glazerscamera.com);
Sony help guide ILCE-7CR (helpguide.sony.net/ilc/2370: pixel shift, shutter type, long exposure NR);
Sony support article 00229990 (14-bit limits); Kasson, a7R IV silent shutter speed and full well
(blog.kasson.com); PetaPixel 2019-09-16 (a7R IV star eater); DPReview forum thread 4738227 (A7R V);
Ma et al. 2007, EGSR (vgl.ict.usc.edu).

## 10. Second pass: rig night 11 measured (2026-12-18, from 05:15)

Night 11's sets (`C:\strehl-scratch\impl\rig\caps\night11\`, read-only; the rig lane's record
`experiments/quality-hunt-2026-12-18/rig-night11.md` on `impl/rig-night11`). Tools: the reference build's
`strehl-cli.exe` (candidate 19, `C:\strehl-scratch\impl\integration\c19\package\`) for `stillness powers`,
`stillness compare` and `pixel-shift`; this lane's Python on RAWs restored one at a time by
`strehl-raw-archive.exe restore` into scratch and deleted after. Tables under
[qh-capture/n11/](qh-capture/n11/). Lane qh-raw measured `C`, `D`, `E` and `F` at the sensor level
(`impl/qh-raw`, `qh-raw.md` and `qh-raw/`); its numbers are cited, not repeated.

- **Third pass, corrected by the review (`impl/qh-review-capture`, `reviews/qh-capture.md`):** at the 120 Hz line 1/125 s reads **0.37 %** (the 0.63 % above is
  other structure at 8 cycles a frame height); every time from 1/25 to 1/125 s carries 0.3 to 0.8 %, 1/250 s
  3.1 %. The first cut's move from 1/200 s to 1/125 s does reduce the band about eight-fold; "only 1/8 s
  and longer are flat" stays true. The owner's 1/200 s is the plan's fixed second rung (`shorter`), not a
  reaction (entry 09). Visibility in a fused glint is not shown.
### 10.1 What tonight measured against what the first cut modelled

| First-cut claim | Tonight | Label | Where |
| --- | --- | --- | --- |
| 02: at 2 s the body's darkest tones keep half the SNR of 8 s; ISO 400 adds under 2 % | **SNR 21.0 at 8 s ISO 100, 10.8 at 2 s ISO 400, 10.7 at 2 s ISO 100** on the 96 smooth tiles of the subject's darkest quarter (471, 121, 113 e- a frame); ratio 1.95 and 1.96 (model 2.00); ISO 400 over ISO 100 at 2 s **1.005**; measured over model variance 1.05, 1.02, 0.91 | MEASURED | `noise_r4.py`, [n11/noise-r4.txt](qh-capture/n11/noise-r4.txt); `E-R4`, 16 frames an arm |
| 01: the furnace at 2.83x may cost far more than at life size (scaled to 0.43 of B2) | **B2 kept 0.85 +- 0.06** (B1 0.93 +- 0.06) against the held 8 s groups nearest in time; 0.75 +- 0.08 against the earlier held set, which itself drifted (placebo below). Placement: **groups land within 0.15 photosite** of the held groups (y +0.10 to +0.15); drift inside a group 0.51 photosite (largest member, median) against 0.43 and 0.31 held | MEASURED | `stillness compare`, [n11/compare-summary.txt](qh-capture/n11/compare-summary.txt); `shifts.py`, [n11/shifts.tsv](qh-capture/n11/shifts.tsv); `members.py`, [n11/members.tsv](qh-capture/n11/members.tsv) |
| The scaled prediction | **refuted**: 0.85, not 0.43. The loss at 2.83x is about 1.5 to 2 times life size's (0.90 to 0.935 there), not the 4 to 9 times a rigid translation scaled by magnification gives | MEASURED against DERIVED | as above |
| 04: a ring-down after the approach | **not seen**: 17 survey runs of `E` (each begins with the approach and the 2000 ms first-plane settle) read member 1 over members 2 to 4 at 0.999 in their first group and 0.993 in their second (paired difference +0.009 +- 0.005); the 1 s run of `C` 0.997 to 1.006 in every group; `C2` (a move of +17 and back before each group) 1.005 against 0.993 for unmoved groups | MEASURED | `sharp.py`, [n11/sharp-E.tsv](qh-capture/n11/sharp-E.tsv), [n11/sharp.tsv](qh-capture/n11/sharp.tsv) |
| 05: the owner's 1/200 s rung keeps 0.52 of the ripple; 1/125 s would keep 0.066 | qh-raw's row-band line on `F` (amplitude over a flat 1/8 s reference): **1/8 s 0.023 % (null 0.019), 1/125 s 0.63 % (null 0.32), 1/100 s 0.83 %, 1/250 s 3.3 % (null 0.6)**; 1/200 s was not shot. 1/125 s is not flat on tonight's lamp | MEASURED (qh-raw) | `qh-raw/banding2-night11-F.tsv` |
| R3 (idea 2): a spatial filter on long frames | **none up to 8 s** (hot sites grow with time; photon noise white at every time); the 8 s readout carries 46 % more dark variance (1.90 against 1.30 DN^2), 1.5 % of the variance at 100 DN | MEASURED (qh-raw) | `qh-raw.md`, tonight's darks |
| Idea 1: lucky selection at 2.83x | per-group B2 in the held repeat set varies 1.4 % (coefficient of variation) and follows time (focus drift, -0.18 % a minute), not the lamp (r -0.06, the review). The second pass's "follows the lamp, r 0.76" is withdrawn: it was a level-normalised band statistic that a level change biases. Selection could gain at most the 1.4 % spread, less what drift explains | MEASURED (review) | `powers` of `C` |
| The policy model's photon rates | the darkest smooth body tiles collect 471 e- in 8 s (59 e-/s) and the green p25 of the survey 347 e-/s: the same order as the model's | MEASURED | as above |

Controls. `stillness compare` placebo: the held 8 s set split in halves reads 0.98 +- 0.01 (a 2 % drift
inside the held hour, so every held-against-released reading carries about 2 % of drift; the 0.85 above is
against the held groups nearest in time). The group placement's control: the reference frame against itself
reads 0.000. The noise estimator's control: measured over model variance near 1 in every arm (texture
leaking into G1 - G2 would push every arm over 1 alike). The ring-down statistic's control: unmoved later
groups spread 0.92 to 1.04.

### 10.2 Where a close-up plane's time goes, and a whole close-up in one night

From the product stack's journal (`timeline.py`, [n11/product-groups.tsv](qh-capture/n11/product-groups.tsv);
MEASURED): 64 planes, 128 groups, **41.9 s a plane**.

| Part | Seconds a plane | Share |
| --- | --- | --- |
| Base exposure, 4 x 8 s | 32.0 | 76 % |
| The base group's camera time and transfer beyond the exposure (0.51 s between shots, about 1.6 s to the first RAW) | 3.1 | 7 % |
| Highlight groups: 1.3 s group 8.16 s and the plan's fixed second rung at 1/8 s (`shorter`, not a reaction; the review) 4.29 s, on every second plane | 6.2 | 15 % |
| Focus moves (the lens leaves during the last transfer: 0.02 s median), journal, checks | 0.6 | 1 % |

A whole close-up: the subject is in focus from about 56,200 to 62,100 (day 10's pass; tonight's sweeps
55,593 to 62,090), **350 to 380 planes at step 17, 245 to 265 minutes at 41.9 s**, plus the 15-minute settle.
A hold shoots at most 75 minutes (its 90-minute cap less the settle), so a whole close-up needs 4 holds:
about 360 minutes of heating off, where the rig lane's night allows 170 (tonight 128.7 went on two holds and
a 2-minute stand). **At today's settings a whole close-up does not fit one night, held or not.**

The honest levers, each with tonight's numbers:

| Lever | Seconds a plane | Planes | Minutes (shooting) | Holds | Picture cost | Label |
| --- | --- | --- | --- | --- | --- | --- |
| Today: 8 s, step 17, rungs every 2nd plane | 41.9 | 350 | 245 | 4 | none | MEASURED |
| 2 s at ISO 400 (or ISO 100; same) | about 16 (11.1 base; rungs at a quarter of today's, 1/3 s and 1/32 s, 4.4 and 4.6 s, every 2nd plane; 0.6) | 350 | about 95 | 2 | **SNR halved** at every tone (MEASURED 1.95x); detail end 18 to 27 % lower in frequency (DERIVED); visibility in the picture not shown | MEASURED / DERIVED |
| Twice the light (a second source into the same diffuser, or guides at 0.7 of their distance) at 4 s | about 25 | 350 | about 146 | 2 | none if the look holds (S1) | DERIVED |
| KL 2500 LED (1.83x) at 4.4 s | about 27 | 350 | about 155 | 3 | none; colour (entry 03) | DERIVED |
| Step 34 (every second plane) at 8 s | 48.2 (rungs on every kept plane) | 175 to 235 | 141 to 189 | 2 to 3 | third pass, placement pinned: finest band kept 0.999 / 0.987 (even / odd, restoration off), no loss midway between planes; noise power x1.9 in smooth tones (section 10.9) | MEASURED |
| Step 51 (every third plane) at 8 s | about 41.9 | 117 to 157 | about 82 to 110 | 2 | not tested with the placement pinned (the engine's parity switch has no every-third); the optics predict about 3 % of fine-band power (the review) | DERIVED |
| Rungs on every 4th plane instead of every 2nd | 38.8 | 350 | 226 | 4 | glints between rung planes borrow a farther rung (not measured) | DERIVED |
| Twice the light and step 34 | about 30 (rungs on every kept plane), or 25 (rungs on every second kept plane) | 175 | about 88, or 73 | 2, or **1** | as the two rows | DERIVED |

So one held night for a whole close-up needs two of the levers together; light is the only one that costs
nothing in the picture, and the step is the only one that costs nothing to buy. The rows marked DERIVED use
the cadence `4 T + 3.1 s` (MEASURED from 0.4 to 8 s) and tonight's rung timings.

**The held-chunk scheme's seams** (entry 01). Night 11 has no stack that crosses a hold. What a seam could
carry: (1) placement: tonight's groups at one plane wandered 0.3 photosite over the hour and the furnace
phase moved them 0.15 (MEASURED), well inside what the pairwise alignment solves; (2) the lamp: hold 2 began
after a re-light and its light differed by +20 % at the same plane (1,416 DN in the product stack at 60,680,
1,698 DN in `C` an hour later; MEASURED), so a chunk boundary with a re-light is a level step the fold must
not see (P1, per-plane level, is stopped); (3) focus: the held set's detail drifted 2 % in an hour at one
lens position (placebo above). The test that would show a seam: one 64-plane slab shot as two chunks (planes
1 to 32 in one hold, release, 20 minutes of heat, a fresh hold with its settle, planes 33 to 64), against the
same slab shot in one hold the same night, lamp never switched; render both; compare the planes' placements
across 32/33 (`STREHL_PLACEMENT_CHECK`), the per-plane level step there against neighbouring steps, and native
crops across the depth of planes 30 to 35. Cost: about 2 x 45 minutes of capture and one extra settle.

### 10.3 Corrections to the first-cut entries (made in place above, summarised here)

- **01** stands, with a smaller gain: the furnace keeps 0.85 of B2 at 2.83x (not 0.43), so held chunks
  buy about x1.18 of B2 signal power on the planes shot unheld today. Depth coverage (entry 06), not the
  hold's sharpness, is the first-order reason to structure a close-up across holds.
- **02** is MEASURED now for the noise half (E-R4); the net (is half the SNR visible) still has no
  rendered pair.
- **03** is reconciled with qh-raw (section 10.6) and gains a stronger reason, the lamp's own
  unsteadiness (entry 07).
- **04** is withdrawn: no ring-down after an approach or a move at 2.83x tonight. Moved to the negatives.
- **05** is corrected by tonight's `F`: 1/125 s is not flat on this lamp (0.63 %); the only flat short
  rung is 1/8 s.

### 10.4 New entries

### qh-capture-06: A whole close-up does not fit one night; plan it to fit
- Where: capture (planner, host), rig (light)
- What is lost today: most of the close-up subject lies outside what one night can shoot. Tonight's
  64-plane slab (1,071 focus units of about 5,900) covers 18 % of the weevil's depth; a reviewer found
  the slab clean at native scale and noise not its limit, so depth, not sharpness or noise, is what the
  close-up picture lacks.
- Evidence: MEASURED: 41.9 s a plane and its breakdown (section 10.2, `timeline.py`); the in-focus range
  (day 10's pass, tonight's sweeps); the hold's 90-minute cap and 15-minute settle (rig-day10.md,
  rig-night11.md); 128.7 minutes of heating off on night 11 against the lane's 170. DERIVED: the levers
  table (cadence `4 T + 3.1 s` and tonight's rung times). MEASURED, the step lever: night 11's product
  stack rendered as shot and as every second and every third plane (`subset.py`, `render.py`, candidate
  19 at the desktop's settings; masters `9c4616c7...` (equal to qh-atlas's render of the same capture),
  `996d5894...`, `4b4fd22e...`); `stepcmp.py`, [n11/stepcmp.txt](qh-capture/n11/stepcmp.txt): on the 165
  detailed tiles the arms keep 0.91 (step 34) and 0.87 (step 51) of the step-17 render's finest band
  (sigma 0.5/1 px), 0.97 and 0.95 of the next, 0.99 and 0.98 of the coarse, with the finest band's power
  at 1.01 and 1.09 of the step-17 render's; the control blur of 0.7 px reads 0.73 and power 0.57 (a real
  blur lowers both). Native crops, 384 px, of the four places that differ most:
  [owner-pairs/](qh-capture/owner-pairs/captions.txt).
- Cause: 8 s at f/8 and 2.83x (the lamp's light) and a step of 17 (0.14 of the measured sharp depth of
  121 to 126 units) multiply to 245 minutes; the hold cap and the house's heat budget divide the night.
- Proposed fix: (a) the planner states coverage against the night: "350 planes, 4 h 5 min, needs 4 holds;
  tonight's heating budget covers 2", and offers the levers that keep the picture, in order: more light
  (S1, then a source), the step from the measured sharp depth (step 34 is about a quarter of the
  close-up's 121 to 126 units instead of a seventh; tonight it kept 0.91 of the finest band and all its
  power), offered once the owner has looked at the pairs, rungs every 4th plane where the census allows;
  (b) entry 01's held chunks to spread a stack over holds within one night's budget, or over two nights
  with the lens and stage untouched (the second night resumes at the next plane; the same seam test
  applies). Files: `crates/strehl-ui/src/capture-plan*.rs` (the plan view),
  `crates/strehl-capture/src/hold.rs`, `worker.rs`.
- Expected gain: the whole subject in focus instead of a fifth of it, at the close-up; with twice the
  light and step 34, one held night (about 73 to 88 minutes of shooting).
- Cost and risks: a coarser step loses fine detail between planes (tonight 9 % of the finest band at step
  34 and 13 % at step 51 differ from the step-17 render, with no loss of fine-band power; the metric
  reads a different but equally sharp plane's detail as loss, so these are upper bounds on what is lost);
  more light needs the owner's hands or money; chunks carry seams (section 10.2).
- Control: the subset renders (every 2nd and 3rd plane of the same capture) against the full slab, same
  build and settings; a flat ground region as the null for the detail metric.
- Known ground: C2 (the step from the through-focus width), the step pair of night 7 (step 12 against 8
  at life size: 1.2 to 2.0 % of the mid band), tiled capture (parked). New: the close-up's own budget,
  and that depth, not noise, limits the close-up picture.
- Confidence: high for the arithmetic (MEASURED times); medium for the step lever.

- **Third pass (section 10.9):** the second pass's step figures (0.91, 0.87) priced the subsets' own
  alignment and restoration, not the step (the review). With the placement pinned inside the full
  stack, step 34 keeps 0.999 and 0.987 of the finest band (restoration off), the even and odd arms
  agree 0.985, and nothing shows at the club or the body at native scale; the cost is noise power x1.9
  in smooth tones. Step 34 is recommended; step 51 untested (optics predict about 3 % of fine-band
  power). The subject may reach 54,082 (the review), so a whole close-up is 350 to 470 planes.
### qh-capture-07: The lamp was unsteady for a whole hold after a re-light, and its light follows its own power
- Where: rig (lamp), capture (host's in-flight check), calibration (lamp check off by default)
- What is lost today: within a four-shot group the members received light up to 12 % apart (17 % in
  `E-R4`); brighter is bluer (R/G -0.09, B/G +0.11 per unit of level, MEASURED), so a group's members
  carry a colour difference of about 1 % per 10 % of level that a scalar member gain does not remove. In
  the product stack 13 of 64 base groups have members over 2 % apart (the reviewer's 11), in five
  episodes; in hold 2 (after the darks re-lit the lamp) the median group spread was 2 to 5 % for the
  whole hour.
- Evidence: MEASURED, `levels.py` (each RAW's whole-area mean per colour, which a sensor shift does not
  change) on every RAW of `product`, `C`, `C2`, `E-R4`, `G`;
  [n11/levels-C8.tsv](qh-capture/n11/levels-C8.tsv),
  [n11/levels-product.tsv](qh-capture/n11/levels-product.tsv), `alllamp.py`, `prodlamp.py`:

  | Set (hold) | Lamp plug | Groups | Member spread, median | Max | Over 2 % |
  | --- | --- | --- | --- | --- | --- |
  | product (1) | 172.4 to 181.6 W | 64 base | 0.96 % | 9.6 % | 13 |
  | C 8 s (2) | 196.3 to 200.0 W | 16 | 3.74 % | 12.8 % | 11 |
  | C 1 s (2) | 195.6 to 198.2 W | 8 | 0.92 % | 3.2 % | 2 |
  | C2 (2) | 199.1 to 200.9 W | 6 | 2.14 % | 9.5 % | 3 |
  | E-R4 (2) | 190.3 to 201.4 W | 12 | 4.72 % | 17.6 % | 10 |
  | G, furnace (none) | 192.9 to 199.1 W | 6 | 5.07 % | 11.2 % | 5 |

  In the product stack the spread grows with the shot's place in the group (members 2, 3, 4 against member 1:
  0.85, 1.85, 2.35 % rms), as a level that wanders through a 35-second group would; its episodes sit where the
  plug's power stepped from 181 to 173 W (03:08 to 03:14). In `C` the group's mean level follows the plug's
  power (correlation 0.92, slope 4.4 in logs) and not the mains (voltage 117.4 to 119.1 V, correlation 0.10).
  At the same plane (60,680) the light was 1,416 DN at 172 W in hold 1 and 1,698 DN at 198 W in hold 2 (+20 %
  for +15 % of power). qh-raw read the same set independently: 3.18 % rms frame to frame, range -12 to +3 %.
- Cause: shown as far as this: the lamp's light changes with the lamp's own power draw, which the mains
  do not explain; the unsteady hold began 25 minutes after the lamp was cut and re-lit for the darks and
  stayed unsteady for the hour. The frontier saw the same twice (1.7 % after a re-light; a 1.5-hour
  episode with no re-light). That the KL 1500's regulation or an ageing lamp is the source is ARGUED (the
  maker's lamp life is about 50 hours at step 6, 150 at step 5; the owner's step is not recorded).
- Proposed fix, in order of cost:
  1. Never cut the lamp inside a session that will shoot again (darks by a lens cap or with managed power
     only switching the lamp's output, not its plug). Tonight's re-light preceded the unsteady hour.
  2. Turn on the calibration's lamp check (frontier C5 step 1, built, off): 20 frames before a stack, "not
     steady" over 0.5 % rms. Tonight's hold 2 would read about 3 % and be flagged.
  3. In flight, the PC's follow check already fits each group's member gains (the `pixel-shift` report's
     `gains`); flag a group whose members differ by more than 2 % and retake it once when they differ by more
     than 5 % (tonight: 5 of 64 product groups, 3 minutes under the hold). The camera shoots electronically:
     a retake costs time, not shutter wear.
  4. Log the plug's power at its polling rate with each exposure's start and end (today one reading a group,
     up to 4 s old), so a group's light can be judged without decoding.
  5. A regulated (DC) LED source (entry 03).
- Expected gain: groups' members within 2 % instead of up to 12 to 17 %; colour difference between
  members under 0.2 % instead of about 1 %. Whether the present spread shows in a picture is not shown
  (the fold divides scalar member gains out: `merge_cmd.rs`, `inv: m.gains`, VERIFIED by reading, not
  traced); what remains after that is the colour shift and the gate's decisions. The render log flags one consequence: the highlight fusion refused the exposure ratio of planes 7 and 8 (member 1 of the 1.3 s rung at 60,102 read 18 % low, one frame) and left them on the base exposure. **Third pass:** the review (`impl/qh-review-capture`, `reviews/qh-capture.md`) looked: those planes are the sharpest in 2,437 of 235,224 depth cells, their highlights are not capped in the master, and a native crop shows no coloured glint; the fold draws them from fused neighbouring planes (ARGUED). Not seen in the picture.
- Cost and risks: 20 frames (about 40 s at 0.4 s) before a stack; retakes under the hold; a retake rule
  that fires on most groups in an hour like hold 2 (then the check before the stack is the remedy).
- Control: the whole-area mean is shift-invariant (members shifted by a photosite read the same mean on a
  steady lamp: the 1 s set in the same hold reads 0.92 % median); the colour slope is measured on the
  same frames; the plug correlation is against a placebo of mains voltage (0.10).
- Known ground: frontier C5 (lamp steadiness, built off), qh-raw-01 (planes up to 7 % dark in owner
  stacks, P1 stopped). New: the light follows the lamp's power, not the mains; the unsteady hour after a
  re-light; the in-flight gain check and retake rule.
- Confidence: high that the light moved (two independent readings, qh-raw and this lane); medium for the
  cause; low for the picture cost (not rendered).

### qh-capture-08: The calibration's survey at the close-up is planned at a 45-unit width and runs out of time
- Where: desktop (calibration)
- What is lost today: the first calibration at a new magnification can fail ("The survey did not finish
  in time"), as tonight's did at 893 s, so no Accept is possible and the plan falls back to an older one.
- Evidence: MEASURED from the failed survey's journal (`timeline.py`,
  [n11/survey-groups.tsv](qh-capture/n11/survey-groups.tsv)): 300 single RAWs at 208 positions, 177 of
  them 45 units apart, a cluster of 25 at 9 units, 208 frames at 1.3 s (2.80 s each from intent to
  buffered) and 92 at 1/25 s (1.55 s each); **817 s** from the first to the last frame. VERIFIED by
  reading: the grid's spacing is `w0`, the lens memory's width at the position or, with none,
  `DEFAULT_DEPTH` = 45 units (`capture-workspace.rs`, `LensMemory::seed`; `capture-measure.rs`); the grid
  runs from the range's start less 3 `w0` to its end plus 2 `w0`, a long frame at every position and a
  short one at every second, plus the cluster (`survey_grid`); `plan_survey` fits only the shutter to the
  limit and only behind the exposure rule's switch (`plan.exposure`, off by default), so as shipped the
  frame count is never fitted. The close-up's sharp width is 121 to 126 units (day 10, night 9), so the
  grid is 2.8 times denser than its own rule asks. Day 10's survey (158 longs over a range 2,000 units
  shorter) took 225 frames and passed; tonight's sweep found detail down to about 54,100, which added the
  75 frames.
- Cause: shown: the close-up position has no lens-memory entry (the lens memory read at 01:40 held widths
  for positions 20,000 to 32,000 only; the rig lane's test desktops run on scratch copies of it), so the
  survey uses 45 units.
- Proposed fix: (a) take `w0` from the sweep where the lens memory has nothing: the sweep's own tiles
  show how many 187.5-unit sweep positions a detail stays sharp over, a bound good to a factor of two,
  and the survey's cluster then measures the width properly; or scale the default with the lens
  position's magnification. (b) Fit the frame count, not only the shutter, to the limit whatever the
  exposure rule's switch (thin the long frames to every `w0` of the nearest known width; keep the
  cluster). (c) Write the width learnt by a pass into the lens memory even when a later stage fails.
- Expected gain: at `w0` = 126 the same grid is about 69 long, 35 short and 25 cluster frames, **129
  frames, about 320 s**, inside the 360-second limit with the shutters as they are (DERIVED). The
  calibration finishes at the close-up on the first try, in a third of the time.
- Cost and risks: a wrong bound from the sweep under-samples the survey's depth census; the cluster still
  measures the width, so the step is unaffected.
- Control: replay the night 11 sweep's facts through `survey_grid` with `w0` = 45 (must give 300 frames)
  and 126 (about 129), a unit test; then one close-up pass on the rig.
- Known ground: the review's finding (the desktop's fixed 360 s, doubled for two shutters; `plan_survey`
  fits only the shutter); spec 4.2 of the calibration spec. New: the 45-unit default as the reason the
  frame count tripled, and the smallest survey that still does the spec's job.
- Confidence: high (journal and code agree).

- **Third pass, corrected by the review (`impl/qh-review-capture`, `reviews/qh-capture.md`):** the survey's limit is **720 s plus the warm-up** for a two-shutter
  survey (`capture-workspace.rs` 1361, 1410 to 1415), not 360 s; 817 s of frames exceeds it. And the survey
  never recognises its own cluster (`survey-cmd.rs`, `dense_run`: the grid's long frames fall inside the
  cluster's window and break the run), so the width is read from every long frame; day 10's survey says so
  ("every long position (no dense cluster)"). At `w0` = 126 the width would come from about one frame a
  width, so "the cluster still measures the width, so the step is unaffected" is wrong, and fix (c) is
  moot (the width is written to the lens memory as soon as the survey measures it). Restated fix: (a) make
  the survey's dense cluster count (exclude grid frames inside the cluster window from the run test, or
  offset the cluster between grid positions), so the width comes from frames 0.2 `w0` apart; (b) seed `w0`
  for an unknown magnification from the sweep, and keep the grid at no less than four long frames a
  measured width once the cluster has measured it, or take two passes (the cluster first, the grid at the
  width it measured); (c) fit the frame count to the real limit (720 s plus warm-up) whatever the exposure
  rule's switch. At a grid `w0` of 126 with a working cluster the survey is about 129 frames, 320 s.
### qh-capture-09: The reactive highlight rung depends on the PC's check and takes one step only
- Where: host (capture), PC (follow check)
- What is lost today: a specular brighter than the shortest rung is clipped in one colour first and
  renders as a violet patch inside a white highlight (the atlas review's entry 06 on the green-gold
  scarab of 2026-12-05).
- Evidence: MEASURED from the journals: the 12-05 capture (`stack-1796516720085-650`) planned one rung,
  1/15 s every 2nd plane, and no reactive rung (its plan has no `react` or `shorter`); the specular there
  is 2 to 4 times that render's ceiling (the review), 1 to 2 stops beyond the rung. The owner's later
  ladder capture (`-1796555766941-2293`) had a fixed second rung at 1/125 s on every ladder plane, and
  shows the true green-white highlight. Since then the reactive rung exists; in the owner's library it
  has never fired: of the four stacks planned with `react`, three logged "error correction went off: the
  PC is not checking" and took no reactive group, and the butterfly logged no reaction at all. On night
  11, with the PC checking, it fired on 32 of 32 ladder planes. VERIFIED by reading `worker.rs`
  (`due_reactions`, `react_shutter`, `REACT_MIN_SITES` = 64) and `highlight-fusion.rs` (`pinned_sites`: a
  2 x 2 quad of member 1 counts when any of its colours is at or over 0.9 of the container's pin, inside
  the subject): the count is already per colour (any colour), the trigger is 64 quads a plane, the answer
  comes from the PC, and the reaction is one group about two stops shorter, once a plane.
- Cause: so today's logic would protect a capture like 12-05's only while the PC checks; it would not
  protect a specular more than two stops past the reactive rung, nor one smaller than 64 quads on its
  plane (the 12-05 patch was 142 photosites, about 35 quads, though other glints on the plane add to the
  count).
- Proposed fix: (a) count pinned quads on the host from member 1 of the shortest group (a scan of one RAW
  already in the Pi's memory), so the reaction never waits on the PC; (b) after a reactive group, count
  it again and take one more group two stops shorter while 16 or more quads stay pinned, up to the
  camera's shortest shutter or two extra rungs; (c) keep the colour rule (any colour at the pin), which
  is right.
- Expected gain: speculars up to 4 stops past the shortest planned rung held unclipped in every colour,
  with or without the PC. Cost in frames: one or two 4-RAW groups on the planes where a glint still clips
  (tonight the first reactive rung cost 137 s of 2,683, 5 %; a second fires only where the first still
  pins).
- Cost and risks: Pi CPU for one scan a ladder plane; more RAWs on glint-rich planes. Short rungs sit on
  the lamp's ripple (entry 05): a second rung at 1/32 s or shorter carries 0.3 to 3 % row bands.
- Control: replay the night 11 product stack's reactive groups through the counter (they must read under
  16 where the fusion left no pinned site); a planted clipped specular in a test frame must fire the
  second rung.
- Known ground: survey N16 (the reactive rung), SH X5 (the pinned cue), the atlas review's entry 06. New:
  the dependence on the PC and the evidence that it never fired in the owner's own stacks; the iterated
  rung.
- Confidence: high for the dependence (journals and code); medium for the iterated rule (not run).

- **Third pass: REFUTED as stated, by the review (`impl/qh-review-capture`, `reviews/qh-capture.md`).** Night 11's 1/8 s groups were the plan's fixed second rung
  (`shorter`), not reactions: the product journal has no `highlight_reaction` event, so "fired on 32 of 32"
  is wrong. The four library stacks that logged "the PC is not checking" were agents' scripted rig runs
  with no desktop following; the owner's own react stack (`stack-1796590004308-2293`) was checked by the PC
  and took no reaction because no check reached 64 pinned quads. So the dependence on the PC is not a loss
  in the owner's stacks. What survives: on the 12-05 scarab (no `shorter`, no `react`) lane qh-raw measured
  400 to 430 green sites pinned in the 1/15 s rung at the patch, green about 5.8 times that rung's full
  scale (qh-raw entry 03). A reaction two stops shorter (1/60 s) would hold up to 4 times the rung's scale:
  short of 5.8, so one reactive step would still clip that green; a second step (1/250 s, 16 times) would
  hold it. Whether 400 to 430 sites make 64 quads on their plane (they would if spread over about 100
  quads or more) is not checked. So the surviving idea is the iterated rung (a second reaction while the
  first still pins), untested; counting on the host is not needed for the owner's way of working.
### 10.5 The furnace at 2.83x: the measured worth of the hold

`G-R5-furnace` (6 groups at 60,680, 8 s, the furnace running at every read) against the held 8 s groups:

- Fine detail: B2 kept **0.85 +- 0.06** against `E-R4`'s held 8 s groups (the nearest in time, 04:49 to
  04:56), B1 0.93 +- 0.06; 0.75 +- 0.08 against `C` (04:14 to 04:23), which the held placebo shows had
  itself drifted by 2 to 5 % in the hour. MEASURED, `stillness compare`.
- Placement: each group's first shot lands within 0.25 photosite of the held groups' (y moved +0.10 to
  +0.15 photosite when the furnace ran); inside a group the largest member's drift is 0.51 photosite
  (median) against 0.43 (`C`) and 0.31 (`E-R4`'s 8 s groups). MEASURED.
- So the hold is worth about 15 % of mid-band signal power at 2.83x on this stand (7 to 10 % at life
  size). It is not worth shortening the exposure for (entry 02), and it is worth keeping a close-up
  inside holds (entry 01). The scaled prediction of the first cut (0.43) is refuted. **Third pass,
  corrected by the review:** per group, 0.546 at the furnace's start and 0.87 to 0.91 while it runs,
  against a held trend of -0.18 % a minute; a running furnace keeps about 0.91 of B2, a start about 0.55
  (n = 1). See entry 01.

### 10.6 Entry 03 against qh-raw's negative: what each measured

- qh-raw measured **developed luminance noise at equal green level**: through the camera's colour matrix,
  a daylight-balanced source changes luminance noise by -2 % and moves chroma noise from blue to red
  (blue -23 %, red +21 %). That is the source's **colour** alone, with the exposure re-set to the same
  green.
- This lane's first cut stated **raw electrons a second per colour** for a brighter source: +0.87 stop
  overall from the maker's lumens, of which +0.54 stop in blue and -0.47 in red comes from the colour.
  The colour part is qh-raw's -2 % in luminance noise; the rest is quantity of light.
- What a new source would and would not do for the owner's pictures:
  - Luminance noise: from the colour, 2 % (qh-raw); from 1.83 times the light at equal time, 1.83 times the
    photons, about 26 % lower noise in amplitude (DERIVED). The close-up's slab is not noise-limited (the
    reviewer), so this buys time, not visible grain.
  - Exposure time: at equal light per depth, 8 s -> 4.4 s; a whole close-up 245 -> about 155 minutes of
    shooting (section 10.2).
  - Colour noise in blue: -23 % (qh-raw), red +21 %.
  - Steadiness: the lamp's 120 Hz ripple (0.6 to 3.3 % row bands on rungs under 1/8 s, MEASURED) and its
    level wander (entry 07) gone, if the maker's "ripple free DC" holds (MAKER claim, not measured here).
  - Heat at the subject: not measured; a fibre source already keeps the lamp's heat away; the LED unit draws
    less (the KL 1600 LED under 40 W against the KL 1500's 170 to 200 W at the plug), and LEDs emit almost no
    infrared, so less heat reaches the subject (ARGUED).
- So entry 03's reason is now chiefly quantity and steadiness, not colour; its "+1.4 stop in blue" stands
  as a raw figure but does not translate into luminance noise.

### 10.7 Optics and the ground at the close-up

- **The aperture compare at the close-up** ran once, on day 10 (rig-day10.md A5): "f/8: finest detail
  x1.23 over f/5.6; f/11 not judged (1 tiles)". It would choose f/8 again; f/11 was never judged at the
  close-up (one tile). Tonight's pass failed before its compare (entry 08). With the measured green
  cutoff 0.452 cycles/px at f/8 and detail ending at 0.7 of it, f/11 would move the cutoff to about 0.33
  cycles/px, near where f/8's detail ends now (DERIVED), so f/11 is unlikely to win; one judged compare
  would settle it.
- **The ground at the close-up** (product frame 317, plane 60,663, 8 s; `glare.py`,
  [n11/glare-product-317.txt](qh-capture/n11/glare-product-317.txt)): far from the subject the ground
  reads 7.4 to 12 DN (3 to 4 e-/s; 0.55 to 0.7 % of the subject's median), against the dark set's 0.25 to
  0.48 DN at 8 s: the ground is lit, at 20 to 40 times the dark level, a smaller share of the subject
  than at life size (0.8 to 1.3 %). Near the subject the rise is the subject's own defocused light (the
  antenna and legs lie out of focus over it). Glare is still not separable without session S3.

### 10.8 Sessions needing the owner, in order (changed by tonight)

1. **S1, the light as it stands** (now first): read the lamp's step and aperture, measure the guides, and
   try 0.7 of their distance. Tonight shows the lamp both dim (entry 06's first lever) and unsteady (entry
   07); its step decides whether the lamp is near the end of its life.
2. **S3, stray light**: unchanged.
3. **S2, the sheen pair**: unchanged.
4. **S4, a colour target**: unchanged; now also the control for a source change (entry 03).
5. **S5, a second light direction**: unchanged.

### 10.9 Third pass: the step with the placement pinned, and focus drift (from 06:10)

After the review (`impl/qh-review-capture`, `reviews/qh-capture.md`), which reproduced the second pass's
0.91 and 0.87 but showed they did not depend on where a surface's sharpest plane falls between the arm's
planes, and saw the self-aligned step-34 subset softer than step 17 at the antenna club while step 51 was
not.

**The route.** The engine has an experiment switch for exactly this: `STREHL_FRAME_PARITY=even|odd|A-B`
(`merge_cmd.rs`, `frame_parity_keeps`): the alignment solves every plane, the fold takes only the kept
ones. With the full render's cache (its warp map) copied into each arm (`render.py`, `CACHE_FROM`), every
arm reads `alignment: ON (sidecar), reference frame 32, 64 placed / 0 refused` and `folded: 32 / 64`
(VERIFIED in the logs); the arms sit at (0, 0) px against the full render. Step 51 needs every third plane,
which the switch does not offer (even, odd or a contiguous range only), so step 51 was not re-tested; the
review's through-focus fit predicts it keeps 0.967 of fine-band power (0.904 midway).

**Arms** (candidate 19, desktop settings, `STREHL_READ_AHEAD_MB=2048`): step 17 (`n11-p17`, master
`9c4616c7...`, equal to the first render and to qh-atlas's), step 34 even (`n11-p34e`), step 34 odd
(`n11-p34o`); and the same three with `STREHL_OPTICAL_RESTORE=off` (`-nr`), because each render fits its own
restoration cutoff. `stepclean.py`, [n11/stepclean.txt](qh-capture/n11/stepclean.txt) and
[n11/stepclean-norestore.txt](qh-capture/n11/stepclean-norestore.txt), on 24,000 detailed 16 px cells
classed by the full render's depth map:

| Arm | Restoration | Finest band kept: on a plane / midway | Midway minus on | Mid band kept | Smooth tones, finest-band power |
| --- | --- | --- | --- | --- | --- |
| step 34 even | off | 0.998 / 0.999 | +0.001 | 1.002 | 1.89 |
| step 34 odd | off | 0.986 / 0.991 | +0.005 | 0.991 | 1.88 |
| step 34 even | on (default) | 0.914 / 0.923 | +0.008 | 0.948 | 1.89 |
| step 34 odd | on (default) | 0.924 / 0.919 | -0.006 | 0.949 | 1.88 |

- **Control.** The two step-34 arms share no plane: on detailed cells they correlate 0.985 in the finest
  band (0.994, 0.998 in the next two) with the restoration off; on smooth cells 0.03 (noise). The full
  render against itself reads 1.000; a 0.7 px blur of it reads 0.73 (second pass). No class difference
  between "on a plane" and "midway" in any arm (within 0.01), so the optics lose under about 1 % of the
  finest band at step 34 here, as the review's through-focus width predicted (0.985).
- **Why the default arms read 0.92.** Each render fits its own restoration: the full stack fits a green
  cutoff of 0.460 cycles/px, the step-34 arms 0.424 and 0.416 (logs: "G: cutoff ..."), and their designed
  rise is 5.9 and 6.2 against 4.15; with fewer planes the restoration restores a little less. With the
  restoration off the step costs nothing measurable. So at step 34 the restoration should use the cutoff
  the full depth measures (a stored cutoff from the calibration or a fuller stack), or the difference is a
  few per cent of restored fine detail; not tested.
- **Noise.** Half the planes average less: the finest band's power in smooth tones is 1.88 to 1.89 times
  step 17's (amplitude x1.37), restoration on or off. That is the step's whole measured cost.
- **Seen at native scale** ([owner-pairs/pinned/](qh-capture/owner-pairs/pinned/captions.txt), 384 px,
  result.tiff top byte, step 17 | step 34 even | step 34 odd): at the antenna club (origins (1500, 1450) and
  (2112, 1472), the review's places) and on the body (5880, 4600), the pinned step-34 arms look the same as
  step 17 to me; a 2x zoom check of the club (not an owner pair) shows the self-aligned step-34 subset
  softer and the pinned arms not. The club's softening was the subset's own alignment (note for lane
  qh-shadow: `C:\strehl-scratch\impl\qh\qh-capture-subset-alignment.md`).
- **The answer.** Step 34 can be recommended at the close-up on this evidence: no measurable loss of
  detail with the placement held, at the cost of noise power x1.9 in smooth tones (x1.37 in amplitude).
  Step 51 is not tested; the optics predict about 3 % of fine-band power. Minutes for a whole close-up of
  350 to 470 planes at step 17 (245 to 328 minutes at 41.9 s a plane): at step 34, 175 to 235 planes, 141
  to 189 minutes with the highlight rungs kept on every kept plane (48.2 s a plane) or 122 to 164 minutes
  with rungs on every second kept plane; **saves 104 to 164 minutes**, and 2 to 3 holds instead of 4 to 5.
  Confidence: medium-high (one subject, one slab; the step's optics measured, the noise cost not judged by
  the owner).

**Focus drift** (`drift.py`, [n11/drift-held26.txt](qh-capture/n11/drift-held26.txt), [n11/drift.txt](qh-capture/n11/drift.txt)).
Each tile's through-focus curve from the product stack's 64 base groups (`stillness powers`, B2, a Gaussian
fit around its peak; 370 tiles fit, sigma median 58 lens units) predicts how its detail at 60,680 moves if
the focus drifts: tiles in front of 60,680 and behind it move in opposite directions, while a blur lowers
all alike.
- Over the 26 held 8 s groups at 60,680 (C, C2 and E-R4's 8 s groups, 41 minutes): tiles whose peak lies
  in front of 60,680 gain 0.34 % a minute, those behind lose 0.18 % a minute; the fit gives a drift of
  **-0.092 +- 0.010 lens units a minute** (5.5 units an hour) and a common term of +0.07 +- 0.03 % a minute;
  the placebo with the tiles shuffled reads 0.000 +- 0.018, so the drift is 5 sd from it (MEASURED). C alone
  (9 minutes) is too short to see it (v +0.005 +- 0.025).
- So the review's -0.18 % a minute is a slow drift of focus against the subject (lens or specimen; not
  separated), not motion. Within the product stack (45 minutes) a surface is sampled once, so its sharpest
  plane cannot be seen to creep there; at this rate the stack's depth scale moves about 4 units in 45
  minutes (a quarter of a step).
- For a close-up shot over 4 hours: about 22 lens units of drift (1.3 steps at step 17, a sixth of the sharp
  depth): the planes still sample every depth (the step stays under the sharp depth); the depth scale is
  compressed or stretched by under 0.5 %. At a chunk seam after a 35-minute pause, about 3 units (a fifth of
  a step) of offset: no gap and no step a fold would see. Between two nights the drift is unknown (the
  camera cools; the lens returns within 1 to 2 units of a position, frontier measurement), so a second
  night should overlap the first by a few planes. ARGUED from the measured rate.
