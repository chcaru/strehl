# Frontier 2026-12-10, exposure lane: photon budget, sensor model and the capture plan

Ledger row `frontier-exposure-2026-12-10`. Root-run. Status: **in progress** (numbers are written as
they are measured; the plan section comes last).

## 1. Sensor model, measured tonight (MEASURED, `exposure/ptc.py`, results in `exposure/results/`)

Subject fully defocused (focus 23055, the scarab 33000 units away: a smooth green field, 0 to 13000 DN),
f/8, single RAWs, six frames per exposure, consecutive pairs; darks with the lamp off, four frames per
exposure. Camera on 10 to 15 minutes. Plant: a synthetic Poisson + Gaussian pair (gain 0.41, read 1.35,
3 % lamp step) reads gain 0.4123, read 1.55 (the intercept of a flat-field fit is not a good read-noise
estimate; the darks are).

| ISO | gain, DN/e- (G1 / G2) | read noise from darks, DN (rms / robust) | read noise, e- (robust) |
| --- | --- | --- | --- |
| 100 | 0.400 / 0.400 (3.2 s), 0.396 (0.8 s) | 1.31-1.35 / 1.05 | 2.62 |
| 320 | 1.287 / 1.287 (1 s), 1.295 (0.25 s) | 3.83 / 3.15 | 2.45 |
| 800 | 3.286 / 3.286 (0.4 s), 3.296 (0.1 s) | 4.29 / 3.15 | 0.96 |
| 3200 | 13.16 / 13.16 (0.1 s) | 15.9 / 11.5 | 0.88 |

- Gain follows the ISO number (0.00400 to 0.00411 DN/e- per ISO unit); the engine's profile value 0.404 at
  ISO 100 agrees.
- **The low-noise conversion gain is not on at ISO 320 on this body in this mode; it is on at ISO 800.**
  ISO 100 and ISO 320 have the same read noise in electrons (2.5-2.6 e-), ISO 800 and 3200 about 0.9 e-.
  (The switch point between 320 and 800 was not searched; ISO 400, 500, 640 are the candidates.)
  Consequence: ISO 125-320 only give away highlight headroom; the useful settings are ISO 100 (most
  headroom) and the first ISO of the low-noise range (least read noise).
- Dark level after black subtraction: +0.15 to +0.45 DN, the same left and right; no offset to correct.
- Hot sites (G1, of 15.2 M): over 50 DN: 3 (ISO 100, 3.2 s), 1 (1 s, 0.4 s), 44 (ISO 800, 0.4 s); over
  500 DN: 1. Not a picture problem on a camera 15 minutes on.
- Row structure: per-frame row offsets 0.17-0.22 DN rms at ISO 100 (white expectation 0.02), 0.46-0.65 DN
  at ISO 320/800, 1.2 DN at ISO 3200: about 15-20 % of one site's read noise, coherent along the row.
  Fixed row pattern 0.08 DN, fixed column pattern 0.03-0.04 DN at ISO 100.

**No sensor-halves step.** 30 consecutive pairs of the smooth field: the ratio of the left half to the right
half of the sensor agrees to 2e-4 or better in every pair, and the step across the centre columns reads
1.0000 +- 0.0002 (controls at the quarter columns the same). The "left/right step of up to 2.7 %" in
`fixes2-2026-12-09/longbase.md` was scene content moving between frames, not the sensor. That item is
closed.

**The lamp's brightness moves frame to frame.** Whole-frame ratio of consecutive frames, by exposure:
3.2 s: 1.017, 0.996, 0.994, 0.999, 0.994; 1 s: 0.997, 0.996, 0.988, 0.999, 1.007; 0.4 s: 0.980, 1.015,
1.003, 0.981, 0.989; 0.1 s: 0.994, 1.014, 0.986, 0.987, 0.995 (ISO 800) and 0.998-1.001 (ISO 3200).
About 1 % rms, up to 2 %, at every shutter time, uniform over the field to 1e-4 at 0.4 s and longer; at
0.1 s the top and bottom halves differ by up to 0.23 % (the electronic shutter's readout against the
lamp's ripple). A 60-frame series (0.4 s, ISO 800, one frame every 2 s for 120 s, `exposure/lamp.py`, tag
`lamp-series`): level over its median 0.948 to 1.025, rms 1.9 %, neighbouring frames differ by 1.1 % rms
(largest 3.8 %), lag-1 autocorrelation 0.83: a slow wander of several percent over tens of seconds with a
1 % jitter on top. Colour barely follows (R/G 0.19 % rms, -0.10 % per +1 % of level; B/G 0.17 % rms,
+0.09 %), left/right 0.015 % rms, top/bottom 0.09 % rms. Between consecutive four-shot groups at one
focus position the group mean moved by up to +6.3 % (0.4 s) and -5.9 % (1 s) inside one minute, uniform
over the tiles to 0.1-0.25 %. The default merge applies no per-frame gain (`merge_cmd.rs`: "not applied : photometric
gain"; pixel-shift assembly does divide out each member's flux within a group). See section 4.

## 2. Stillness by shutter time (MEASURED, `rig/still.py`)

Four-shot groups at one focus position (56500, head of the scarab, f/8), six groups per setting, the
exposures matched in DN (ISO 3200 at 0.1 s, 800 at 0.4 s, 320 at 1 s, 100 at 3.2 s). Unit: the audit's
(256 px tiles, B1/B2/B3, signal = cross-spectrum of the two greens of a nominally assembled group, so
member misplacement counts as loss and can drive B3 negative: the zipper). Tiles chosen on the 1 s series.

### 2a. House awake, heater running (02:01-02:05)

| setting | B1 kept | B2 kept | B3 kept | one-group SNR B1 / B2 / B3 | member rms y / x, px | worst member, px |
| --- | --- | --- | --- | --- | --- | --- |
| 0.1 s ISO 3200 | 1.010 | 1.028 | 1.05 | 28 / 6.0 / 0.11 | 0.069 / 0.042 | 0.14 |
| 0.4 s ISO 800 (reference) | 1 | 1 | 1 | 113 / 21.7 / 0.36 | 0.093 / 0.068 | 0.17 |
| 1 s ISO 320 | 0.981 | 0.936 | -0.21 | 267 / 38 / 0.21 | 0.205 / 0.062 | 0.71 |
| 3.2 s ISO 100 | 0.975 | 0.914 | 0.56 | 765 / 93 / 1.20 | 0.140 / 0.082 | 0.37 |

31 tiles; control (reference odd against even groups) 1.000 / 1.001 / 0.951.

Reading: with the house awake a 3.2 s exposure loses 9 % of B2 power against 0.4 s (and 0.4 s loses 3 %
against 0.1 s), yet its one-group signal-to-noise is 4.3 times higher in B2 and 6.8 times in B1, because it
collects eight times the light. Blur costs percent; photons buy multiples.

### 2b. House asleep, heater off (02:30-02:38)

The same four settings (`results-stillB.json`, 33 tiles, control 0.996 / 0.979 / 0.73):

| setting | B1 kept | B2 kept | B3 kept | one-group SNR B1 / B2 / B3 | member rms y / x, px | worst member, px |
| --- | --- | --- | --- | --- | --- | --- |
| 0.1 s ISO 3200 | 1.003 | 1.010 | 1.10 | 27 / 6.6 / 0.15 | 0.062 / 0.050 | 0.16 |
| 0.4 s ISO 800 (reference) | 1 | 1 | 1 | 108 / 24 / 0.48 | 0.090 / 0.047 | 0.28 |
| 1 s ISO 320 | 0.997 | 0.996 | 1.06 | 263 / 52 / 1.09 | 0.078 / 0.059 | 0.19 |
| 3.2 s ISO 100 | 0.986 | 0.949 | 0.50 | 709 / 76 / 1.02 | 0.200 / 0.071 | 0.67 |

and the ISO 100 bracket at the same position (`results-skirt-f8.json`, two groups per shutter): 1/4 s B2
0.97 / 1.03, 1 s 0.98 / 1.00, 4 s 0.885 / 0.847 with members 0.33-0.39 px rms apart in y, 15 s 0.82 / 0.84
on the 4 tiles that do not clip (one group's members 3.4 px apart in x).

### 2c. Blur inside one exposure, separated from drift between members (`results-single-member.json`)

The tables above assemble a group nominally, so a member that drifted between exposures counts as loss;
the engine measures and compensates that. The blur inside one exposure is read from ONE member alone:
the cross-spectrum of its two green lattices (B1, and B2 below 0.25 cy/px), against the 0.4 s series,
same tiles. Mean over six groups, +- the standard error:

| shutter | house awake, heater running | house asleep, heater off |
| --- | --- | --- |
| 0.1 s | B1 0.998 +- 0.019, B2 0.997 +- 0.060 | 1.000 +- 0.002, 1.001 +- 0.007 |
| 0.4 s (reference) | 1 | 1 |
| 1 s | 0.992 +- 0.005, 0.987 +- 0.014 | 0.994 +- 0.001, 0.987 +- 0.001 |
| 3.2 s | **0.969 +- 0.004, 0.910 +- 0.014** | **0.992 +- 0.001, 0.982 +- 0.003** |
| 4 s (bracket, two groups) | | 0.990, 0.990; 0.975, 0.976 |
| 15 s (bracket, two groups, 4 tiles) | | 0.915, 0.911; 0.872, 0.854 |

(1/250 s to 1/15 s in the bracket read above 1: a few DN, where read noise shared between lattice
neighbours biases the estimator, capture.md's flat-ground control; not used.)

- **In a quiet house with the heater off an exposure of up to 4 s loses 2-2.5 % of mid-band power to
  motion** (an added blur of about 0.10-0.13 px rms, almost the same at 1 s, 3.2 s and 4 s: a small fast
  vibration, not a drift that grows with time). DERIVED for the finest band from that blur: about 5-10 %
  of B3 power at any shutter time from 1 s up.
- **With the house awake and the heater running, 3.2 s loses 9 %** (blur 0.24 px rms): the stillness of
  the night is worth more than a stop of shutter time, and it is the heater and the household, not the
  stand, that set it. One series each; the awake series ran 25 minutes earlier with the camera 25
  minutes on against 55 (warm-up drift is slow and would show between members, not inside a 3 s
  exposure: ARGUED).
- **Between members** the drift grows with the group's duration: members sit 0.06-0.09 px rms (y) apart
  in groups of 0.1-1 s exposures, 0.20 px at 3.2 s, 0.33-0.39 px at 4 s, and one 15 s group had a member
  3.4 px away. Long groups therefore depend on the assembly's measured member placement (already in the
  engine); the nominal-assembly columns of 2a/2b show what it costs without it.
- 15 s is past the knee even asleep (two groups, four tiles: weak evidence).

## 3. The capture plan as an optimisation (DERIVED; uses sections 1-2 and the fusion lane's bound)

**Symbols.** `e` electrons per second at a photosite for a tone at the working aperture; `T` shutter
time; `t_o` overhead per shot; `t_m` move and settle per plane; step `dz`; depth range `D`; planes
`n = D / dz`. A band's through-focus power curve has equivalent width `EW_b = 1.06 W_b / dz` planes
(fusion.md 1.1); a fold delivers a fraction `eta_b` of it (1 for a matched filter; fusion.md measures
the election at 0.3-0.5 in the finest band). Blur inside the exposure multiplies signal power by
`M_s(T)^2`. Read noise `r` electrons.

**Timing (MEASURED from the host's journals, `rig/cadence.py`, `rig/results-cadence.json`).** The period
between consecutive groups, focus move included (the lens moves during the previous group's last
transfer; the journal's focus, arm and hand-over phases total 0.1 s):

| Shutter | Four-shot group | Overhead (period - 4 T) | Shutter open |
| --- | --- | --- | --- |
| 0.1 s | 5.9-6.4 s | 5.5-6.0 s | 0.07 |
| 0.25 s | 5.65 s (product stacks of earlier rounds) | 4.65 s | 0.18 |
| 0.4 s | 4.9 s | 3.3 s | 0.32 |
| 0.5 s | 5.20 s (33 planes, step 6) | 3.20 s | 0.38 |
| 1 s | 7.13 s (121 planes, step 6); 7.2 s at one position | 3.13 s | 0.56 |
| 3.2 s | 15.8 s | 3.0 s | 0.81 |

From 0.4 s up a group costs `4 T + 3.1 s` (0.78 s a shot: about the time one 125 MB RAW takes to reach
the host); below, the camera's own sequence sets a floor near 5 s a group. A single RAW costs `T + 1.6 s`.
(An earlier draft of this section took the overhead from whole-run wall times, start-up included, as 4.0
to 4.7 s; the journal's figure replaces it.)

**Signal-to-noise of the stack in band b**, per scene point:

```text
SNR_b = eta_b * 1.06 (W_b / dz) * C_b^2 M_lens^2 M_s(T)^2 * (e T)^2 / (e T + r^2)
time  = (D / dz) * (4 T + 4 t_o + t_m)
SNR_b / time = [eta_b 1.06 W_b C_b^2 M_lens^2 / (4 D)] * e * M_s(T)^2 * d(T) / (1 + r^2 / (e T))
d(T) = T / (T + t_o + t_m / 4)        the duty cycle: the share of capture time the shutter is open
                                      (measured: t_o + t_m / 4 = 0.78 s from 0.4 s up)
```

Three consequences:

1. **The step cancels.** At a fixed shutter time, halving the step doubles the planes, the time and the
   signal-to-noise: detail per capture minute does not depend on the step, as long as the step still
   samples the finest band's through-focus curve (dz at most about W_B3 / 2) and the fold uses every
   plane (`eta` near 1). Planes are photons (fusion.md 1.2), no more and no less.
2. **The shutter time does not cancel: the duty cycle decides.** From the table: `d` = 0.18 at 1/4 s,
   0.32 at 0.4 s, 0.56 at 1 s, 0.72 at 2 s, 0.81 at 3.2 s, 0.84 at 4 s. At equal total capture time a
   3.2 s stack (with a proportionally coarser step) collects 1.45 times the light of a 1 s stack and
   4.5 times that of a 1/4 s stack. Against that stands only `M_s(T)^2`, measured in section 2 in
   percent. The same table prices the light: with a lamp eight times brighter the 3.2 s base becomes
   0.4 s and a fully exposed group takes 4.9 s instead of 15.8 s: 3.2 times faster, not 8. A flash
   (full exposure at a short sync time, where the camera's sequence floors a group at 5 to 6 s) would
   be about 2.8 times faster than the 3.2 s base, no faster than the brighter lamp, but free of sway
   and of the lamp's wander. Past that, only the 0.78 s a shot of overhead is left to win (why a 0.1 s
   group is slower than a 0.4 s one is not established).
3. **ISO.** With `e T` far above `r^2` (6.9 e-^2 at ISO 100, 0.9 at ISO 800) the ISO does nothing but
   move the clip. Only tones under about 30 electrons a frame gain from the low-noise range, and only
   when the shutter time is capped; ISO 125-320 are never right on this body (same read noise as ISO
   100, less headroom).

So the plan that maximises detail per minute is: **ISO 100, the longest shutter time the stillness of
the night allows, the coarsest step that still samples the finest band, highlight rungs for what the
long base clips, and a fold that uses every plane.** Today's product stacks sit at 1/4 s to 1 s and 5 to
10 planes per finest-band width: at the same capture time a 2.5-3.2 s base with a coarser step holds
1.4 to 4.5 times the light.
