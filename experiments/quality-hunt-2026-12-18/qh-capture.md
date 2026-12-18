# qh-capture: frontier capture (quality hunt, 2026-12-18)

Lane `qh-capture`, branch `impl/qh-capture`. Research only: nothing built into the product, nothing
installed, the rig not touched. Scripts and small tables under [qh-capture/](qh-capture/). Evidence labels:
MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED. MAKER marks a figure published by a manufacturer; 3RD a
third party's measurement; FORUM a user's claim (web research, 2026-12-18; sources in section 9).

Status at hand-back: first cut, written before tonight's captures (rig night 11) exist. Every place that
waits on them says so. The rig requests are in `C:\strehl-scratch\impl\qh\rig-requests.md`, section "From
lane qh-capture".

## 1. Summary

The close-up (2.83x, f/8) is a different capture from the life-size one. Its light is about eight times
dimmer per photosite, so the planner's full exposure is 8 s, and the full-depth plan of 2026-12-17 is 351
planes and 251 minutes. The heating hold ends after 90 minutes, so about two thirds of such a stack is
shot with the furnace free to run. At life size a running furnace costs a tenth of the mid band; the sway
the house drives is 2.8 times larger in pixels at the close-up, so there it may cost far more (DERIVED;
tonight's request R5 measures it). The lane's findings, ranked:

| Id | Finding | Gain | Label | Confidence |
| --- | --- | --- | --- | --- |
| [01](#qh-capture-01-the-close-up-outlasts-the-heating-hold-shoot-it-in-held-chunks) | The close-up outlasts the hold by 2.5 times; shoot it in held chunks | up to 1.7x mid-band SNR power on 64-70 % of planes; costs +105 min | MEASURED plan, DERIVED gain | medium |
| [02](#qh-capture-02-at-the-close-up-a-higher-iso-or-a-shorter-shutter-buys-only-time) | A higher ISO or shorter shutter at the close-up buys only time; light lost costs more than the furnace | keeps 1.0 against 0.20-0.24 SNR power; detail end 22-36 % higher in frequency than at a quarter of the light | DERIVED on MEASURED inputs | medium-high |
| [03](#qh-capture-03-more-light-at-the-source-an-led-fibre-source-on-the-same-guides) | More light at the source: an LED fibre source on the same guides | +0.9 stop green, +1.4 blue; close-up 266 -> about 174 min; ripple and wander gone | MAKER + MEASURED + DERIVED | medium |
| [04](#qh-capture-04-the-first-plane-after-the-approach-may-need-a-longer-wait) | The first plane after the approach may need a longer wait | one plane a stack (2-4 % of its first member) | MEASURED once | low |
| [05](#qh-capture-05-short-rungs-under-the-lamps-ripple-the-rule-cannot-reach-below-1120-s) | Short rungs under the lamp's ripple: the rung rule cannot reach below 1/120 s | 0.8-1.7 % row bands removed from reactive rungs | DERIVED on MEASURED ripple | medium (defect), low (visible) |

Counts: 5 entries, 10 negatives (section 6), 9 ideas not tested (section 8), 5 proposed sessions
(section 7).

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
  offers held chunks (entry 01) when the reason is the hold. Files: `crates/strehl-ui/src/capture-measure.rs`.
- Expected gain: for stacks the owner would otherwise shorten: 4 to 8 times the light; detail end +22 to
  +36 % in frequency against a quarter of the light, +38 to +86 % against an eighth (DERIVED; the flat
  spectrum is the upper figure; restoration and aberrations not modelled).
- Cost and risks: a longer stack. The risk is motion inside long frames at 2.83x, measured large before
  the hold existed (2026-11-23: 1 s kept 0.65 to 0.82 of fine signal against 1/4 s). R4 tonight re-measures
  it under the hold.
- Control: R4 tonight (section 3, "Its check"). The noise ratio between 2 s and 8 s must read about 4; if
  the 8 s arm loses more than 4 % of mid band to motion, the rule needs a stillness cap at 2.83x (C1 step
  5 has the mechanism).
- Known ground: C1 (base ISO, longest shutter), DI List 3 ("ISO in place of exposure: SNR 12.1 vs 11.0");
  close-tile note (1 s at closest focus). New: the close-up's own numbers and the hold as the reason a
  user shortens.
- Confidence: medium-high for the noise side (measured inputs, standard model); medium for the net,
  until R4.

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

## 9. What waits on tonight, what was not looked at, what is kept

**Waits on rig night 11** (`C:\strehl-scratch\impl\rig\caps\night11\`, empty at 01:50): R2 (the Start's
ring-down, entry 04), R3 (darks from 1 s to 8 s, idea 2), R4 (the interleaved ISO set, section 3's check
and entry 02), R5 (the furnace at 2.83x, entry 01), the flicker groups (entry 05), and the repeat set
(idea 1). R1 was withdrawn (known ground).

**Not looked at:** the lamp's heat on the specimen; the camera's thermal drift beyond the records; the
host's retake policy; sixteen-shot capture (the engine has no assembly); the light's angle and diffusion
(survey 1 R10).

**Kept on disk:** `C:\strehl-scratch\impl\qh-capture\` (1.7 MB: quick-look PNGs and message files). The
restored RAWs (about 2.4 GB) were deleted at hand-back; the scripts restore them again from the library.
Nothing was written to `D:\StrehlCaptures`; the census restored each RAW to a scratch folder and deleted it.

**Sources (web, 2026-12-18).** Schott KL 1500 LCD datasheet (galvoptics.co.uk) and manual
(manualzilla.com/doc/6139578); KL 2500 LED sheets (media.schott.com; medicaltools.se kl2500led); KL 1600
LED sheet (assets.fishersci.com); Edmund Optics XP42 film page; Breakthrough X4 (glazerscamera.com);
Sony help guide ILCE-7CR (helpguide.sony.net/ilc/2370: pixel shift, shutter type, long exposure NR);
Sony support article 00229990 (14-bit limits); Kasson, a7R IV silent shutter speed and full well
(blog.kasson.com); PetaPixel 2019-09-16 (a7R IV star eater); DPReview forum thread 4738227 (A7R V);
Ma et al. 2007, EGSR (vgl.ict.usc.edu).
