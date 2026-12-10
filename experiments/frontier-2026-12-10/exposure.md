# Frontier 2026-12-10, exposure lane: photon budget, sensor model and the capture plan

Ledger row `frontier-exposure-2026-12-10`. Root-run. Status: **in progress** (numbers are written as
they are measured; the plan section comes last).

## 1. Sensor model, measured tonight (MEASURED, `exposure/ptc.py`, results in `exposure/results/`)

Subject fully defocused (focus 23055, the scarab 33000 units away: a smooth green field, 0 to 13000 DN),
f/8, single RAWs, six frames per exposure, consecutive pairs; darks with the lamp off, four frames per
exposure. Camera on 10 to 15 minutes. Plant: a synthetic Poisson + Gaussian pair (gain 0.41, read 1.35,
3 % lamp step) reads gain 0.4123, read 1.55 (the intercept of a flat-field fit is not a good read-noise
estimate; the darks are).

| ISO | gain, DN/e- (G1 / G2) | temporal sd of a dark site, DN (rms over sites, four frames) | read noise, e- (rms) |
| --- | --- | --- | --- |
| 100 | 0.400 / 0.400 (3.2 s), 0.396 (0.8 s) | 1.31-1.35 | 3.3 (bulk of sites 2.8: veil.md 2.4, twelve frames) |
| 320 | 1.287 / 1.287 (1 s), 1.295 (0.25 s) | 3.83 | 2.98 |
| 400 | 1.645 (interpolated) | 2.30 | **1.40** |
| 500 | 2.056 (interpolated) | 2.86 | 1.39 |
| 640 | 2.632 (interpolated) | 3.58 | 1.36 |
| 800 | 3.286 / 3.286 (0.4 s), 3.296 (0.1 s) | 4.29 | 1.30 |
| 3200 | 13.16 / 13.16 (0.1 s) | 15.9 | 1.21 |

- Gain follows the ISO number (0.00400 DN/e- per ISO unit at ISO 100 and 320, 0.00411 at ISO 800 and
  3200; ISO 400 to 640 take the latter); the engine's profile value 0.404 at ISO 100 agrees.
- **The low-noise conversion gain switches on between ISO 320 and ISO 400.** A dark site's noise FALLS
  from 3.83 DN at ISO 320 to 2.30 DN at ISO 400 (04:28, `dark-iso400/500/640`): 3.0 electrons against 1.4.
  From ISO 400 up it stays at 1.2 to 1.4 e-. Consequence: ISO 125-320 only give away highlight headroom;
  the useful settings are ISO 100 (most headroom) and ISO 400 (the first of the low-noise range, two
  stops of headroom less).
- Correction. The first version of this table carried a "robust" column (a median absolute deviation
  of frame differences) and quoted 2.62 / 2.45 / 0.96 / 0.88 e- from it. On integer data that statistic
  moves in steps of 1.05 DN (it read 3.15 DN at ISO 320 and at ISO 800 alike); it is withdrawn. The rms
  values include the heavy tail of swinging sites (1.1 % of sites, 27 % of the variance at ISO 100:
  veil.md 2.4), so the bulk of sites is about 15 % quieter than the table at ISO 100. The first version
  also said the switch lay "between 320 and 800, not searched"; it is searched now. Lanes that quote
  "2.6 e- at ISO 100, 0.96 e- at ISO 800" quote the withdrawn column: the conclusions they draw (ISO
  100 as base, the low-noise range for starved tones only) do not change.
- Dark level after black subtraction: +0.15 to +0.45 DN, the same left and right; no offset to correct.
- Hot sites (G1, of 15.2 M): over 50 DN: 3 (ISO 100, 3.2 s), 1 (1 s, 0.4 s), 44 (ISO 800, 0.4 s); over
  500 DN: 1. Not a picture problem on a camera 15 minutes on.
- Row structure: per-frame row offsets 0.17-0.22 DN rms at ISO 100 (white expectation 0.02), 0.46-0.65 DN
  at ISO 320/800, 1.2 DN at ISO 3200: about 15-20 % of one site's read noise, coherent along the row.
  Fixed row pattern 0.08 DN, fixed column pattern 0.03-0.04 DN at ISO 100.

**The dark sensor has a pattern the frames share, and it keeps for hours (MEASURED, `exposure/dsnu.py`).**
Twelve lamp-off frames at ISO 100 and 2.5 s (`dark4-iso100`, 04:30), split into odd and even frames:
the covariance over photosites of the two half-means, after a 33 x 33 high-pass, is the variance of what
the frames share. It is 0.118 to 0.130 DN^2: a pattern of 0.34 to 0.36 DN rms per photosite (0.85 to
0.90 e-), 6 to 7 % of one frame's read-noise power (temporal sd 1.30 to 1.39 DN in this unit, which
keeps the swinging sites under 20 DN). The four 3.2 s darks of 01:50 give 0.30 to 0.32 DN. Between the
two sets, 2.7 hours and a warmer camera apart, the covariance of the mean frames is 0.106 to 0.120 DN^2:
the same pattern, undiminished. Control: one half shifted by 16 photosites reads 0.000 to 0.004 DN^2.
So a dark map stored per ISO would still fit hours later (days, and other temperatures, UNVERIFIED). One
frame does not show it; a sum of planes does: the fusion lane's ground reads 2.6 / 2.0 / 1.2 times the
white-noise prediction after sixteen planes (fusion.md 3.6). Plan item P5.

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
gain"; pixel-shift assembly does divide out each member's flux within a group). See photometric.md.

**The wander follows switching the lamp on (MEASURED, three more series; cause ARGUED).** The lamp's
history tonight, from the driver's log: on at 01:37; off 01:49 to 01:51 for the darks; on until 04:28;
off 04:28:29 to 04:30:17 for more darks; on again.

| Series | When | Lamp on since | Level over median | rms | Neighbour step, rms (largest) | Lag-1 correlation |
| --- | --- | --- | --- | --- | --- | --- |
| `lamp-series` | 02:16 | 01:51 (25 min) | 0.948-1.025 | 1.9 % | 1.1 % (3.8 %) | 0.83 |
| `lamp-series-2` | 04:15 | 01:51 (2.4 h) | 0.998-1.002 | 0.10 % | 0.06 % (0.16 %) | 0.84 |
| `lamp-series-3` | 04:30 | 04:30:17 (0 min) | 0.961-1.029 | 1.7 % | 1.9 % (6.2 %) | 0.36 |
| `lamp-series-4` | 04:38 | 04:30:17 (7.5 min) | 0.994-1.005 | 0.24 % | 0.15 % (0.41 %) | 0.81 |
PENDING(lamp-series-5 to -7: 04:55, 05:10, 05:30, the lamp left on)

The photometric lane dated the end of the first unstable period at 03:19 from the dense stacks' own
levels (plane-to-plane wander 0.9-1.8 % before, 0.11-0.27 % after): 88 minutes after the lamp was re-lit
at 01:51. The second unstable period began the moment the lamp was re-lit at 04:30, after 1.8 minutes
off, with the heater still off and nothing else changed. So the instability belongs to the lamp (or its
plug) after a switch-on, here both times a short off-on cycle while warm; it is not the heater, not the
aperture, not the camera. Earlier guesses in this record's drafts (an appliance on the same circuit) are
withdrawn. Colour moves a little with it (R/G 0.21 % rms). The product stacks of 2 to 9 December wander
0.26-0.74 % (photometric.md 2): those were lit from cold by managed power at the start of each capture.

Consequences: (1) do not cycle the lamp during a session: a dark frame is better taken with the lens
capped or by an exposure the lamp cannot reach than by switching the lamp; (2) managed power, which
lights the lamp for each capture, puts every stack inside the unstable period; (3) the steadiness of the
lamp is cheap to measure (twenty identical frames of anything defocused) and belongs in the calibration.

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

### 2d. The furnace is the disturbance (MEASURED, `rig/furnace.py`, `rig/furnace_an.py`, `results-furnace.json`)

Sections 2a and 2b compare "house awake, heater on" with "house asleep, heater off" and cannot say which
of the two matters. Two more series separate them, both with the house asleep.

**Series C (04:34-04:38), a failed design, kept for what it shows.** The heater was restored after two
hours off, the furnace started, and after a two-minute wait three series ran in the order 0.4 s, 1 s,
3.2 s. The furnace stopped at some time during them (the house reached its set point within about four
minutes; state 1 at 04:34:35, state 0 at 04:37:13), so the 3.2 s series, the one that matters, has no
known furnace state. Blur inside one exposure against the series' own 0.4 s frames (single member):
1 s 1.023 / 1.090 (B1 / B2), 3.2 s 1.023 / 1.096. The 0.4 s frames, the only ones surely taken with the
furnace running, hold the LEAST detail, where every other night's series has them hold the most. Not a
measurement of anything; the reason series D was made.

**Series D (04:41:55-04:49:53): one continuous series through a furnace start.** 30 four-shot groups at
3.2 s, ISO 100, f/8, focus 56500, 15.8 s a group. Heater off for the first ten groups; restored to its
found mode at +163 s; the thermostat reported the furnace running from 04:44:41 to the end (read every
6 s). Unit: single-member signal power (the cross-spectrum of one member's two green lattices, 45 tiles),
each group over the series' mean.

| Segment | Groups | B1 | B2 |
| --- | --- | --- | --- |
| Furnace off, groups 0 to 2 (just after a 33,000-unit focus move) | 3 | 0.992, 1.004, 1.007 | 0.977, 1.019, 1.033 |
| Furnace off, groups 3 to 9 (settled) | 7 | 1.0165 +- 0.0014 | 1.068 +- 0.005 |
| Furnace on, first six groups (95 s) | 6 | 0.982 +- 0.005 | 0.940 +- 0.019 |
| Furnace on, later | 13 | 0.998 +- 0.003 | 0.986 +- 0.012 |
| **Furnace on over furnace off (settled)**: first six / later / all nineteen | | **0.966 / 0.982 / 0.977** | **0.881 / 0.924 / 0.910** |

The step is at the furnace's start, not before it (group 9: 1.072, group 11: 0.919, group 12: 0.858 in
B2), and the furnace-on groups scatter more (sd of a group 4.7 % against 3.3 % in B2; single groups at
0.86 and 0.89). With all ten furnace-off groups as the reference the ratio is 0.9815 +- 0.0041 (B1) and
0.925 +- 0.014 (B2). The largest residual of a member from its nominal place does not change (median
0.27 px off, 0.22 px on).

**Reading.** A 3.2 s exposure loses 2 % of B1 and 8 to 9 % of B2 signal power while the furnace runs,
more in its first minute and a half. That is the whole of the difference between sections 2a and 2b
(awake with the heater in its normal mode against asleep with it off: 0.977 / 0.927 at 3.2 s). People
moving about the house are not needed to explain it. How it can be fooled: one furnace start on one
night; the furnace-on groups all follow the furnace-off groups (a slow drift of focus would also lower
them, but the furnace-off groups rise, they do not fall, and the change is a step); whether the furnace
was running during series A was not recorded.

**A second effect, seen by accident.** The first three groups after the long focus move read low (B2
0.977, 1.019, 1.033 against 1.068 settled): the stand or the lens takes about 45 s to settle after a
33,000-unit move. Stacks step by tens of units, so this is a matter for the first plane of a stack and
for calibration frames taken straight after a long move, not for the planes inside a stack. Not
measured: the settling after a stack-sized step.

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
3. **ISO.** With `e T` far above `r^2` (11 e-^2 at ISO 100, 2 at ISO 400) the ISO does nothing but
   move the clip. Only tones under about 50 electrons a frame gain from the low-noise range, which
   starts at ISO 400, and only when the shutter time is capped (the body would not clip at ISO 400
   anyway); ISO 125-320 are never right on this body (base ISO's read noise, less headroom).

So the plan that maximises detail per minute is: **ISO 100, the longest shutter time the stillness of
the night allows, the coarsest step that still samples the finest band, highlight rungs for what the
long base clips, and a fold that uses every plane.** Today's product stacks sit at 1/4 s to 1 s.

Correction (04:25 and 04:50, after the fusion lane's widths and its density table): an earlier version
of this paragraph said today's stacks hold 5 to 10 planes per finest-band width, so that a longer shutter
could always be paid for with a coarser step; a second version said the election gains little from
denser planes. Both were wrong. (1) The finest band's coherent width (the sigma of the amplitude's
through-focus curve) is 18 lens units on the butterfly at f/8 (focus near 22,600) and 43 to 67 units on
tonight's scarab head (focus near 56,500): a step of 8 on the former and of 20 on the latter are both
about 0.45 of it, the coarsest the election tolerates (fusion.md 3.3, 3.7, 5.9). So the product stacks
are stepped at the limit and the step cannot pay for the shutter. (2) Density is worth nearly what
light is worth under both estimators: each halving of the step buys the election 1.5 to 1.85 times and
a matched estimate 1.5 to 1.95 times in signal-to-noise power, from 48 units down to 6 (fusion.md 3.7).
So shutter time and plane count are close to one currency, light per unit of depth, and the shutter is
the cheaper one because every group pays the camera's 3.1 s: 3.2 s for 1 s gives 3.2 times the light
for 2.2 times the capture time; 3.2 times the planes at 1 s costs 3.2 times the time.

## 4. What two stacks hold: equal light, and equal time (MEASURED, `rig/planphotons.py`)

The unit is fold-free: per 256 px tile and band, the sum over planes of one member's signal contrast power
(the cross-spectrum of its two green lattices) over one plane's noise contrast power. It is what a matched
estimate can deliver from the stack (fusion.md 1.1); it counts light and the blur inside each exposure and
knows nothing of the fold or of member placement. Tiles: never clipped in either stack, lit, and holding
in-focus detail inside the span (45 of 888 on this subject).

**The estimator's noise term failed its control and was replaced.** The first version took the noise as
`auto - cross`, the tile's median over planes. The quarter-shutter pair is the control that can fail it
(the same light in four times the planes cannot read above 1): it read 1.07 / 1.38 / 1.35 in B1 / B2 / B3.
Cause, seen plane by plane on a tile: `auto - cross` rises at the tile's in-focus planes, 1.9-fold in
B1, 19-fold in B2, 8-fold in B3, where the sensor's noise cannot change. It holds the part of the scene
the two lattices do not share, and 40 to 50 % of this stack's planes carry signal. The noise now comes
from the sensor model of section 1 (`(e + r^2) / e^2`, `e` from the tile's level), checked against
`auto - cross` on each tile's defocused planes only: quarter shutter over full shutter 4.15 / 3.87 /
3.85 measured against 4.24 modelled. B3's signal term is weak for the same reason; B1 and B2 carry the
result. (The odd-against-even and half-the-planes controls, 0.98 and 0.51, pass for any estimator that
adds over planes and never tested this.)

### 4a. Equal light: 1 s on every fourth plane against 1/4 s on every plane

`dense-f8` (1 s, 121 planes, step 6) reduced to every fourth plane: 31 planes, 223 s of capture.
`dense-f8-quarter` (1/4 s, the same 121 positions): 569 s of capture. Median level 462 DN against 112 DN.

| | B1 | B2 | B3 |
| --- | --- | --- | --- |
| Quarter-shutter stack over the 1 s stack, what the stack holds | 0.96 [0.94, 0.98] | 0.97 [0.95, 0.98] | 1.00 [0.96, 1.05] |
| The same per capture second | 0.38 | 0.38 | 0.39 |

The same light holds the same detail whichever way it is cut into planes, to within 4 %, and the
short-shutter stack took 2.55 times as long to collect it (4.64 s a group at 1/4 s against 7.15 s at 1 s).
The model predicts 0.92 for the first row (the read noise is paid four times: 4 % of the variance at
112 DN against 1 %); the measurement sits 4 to 8 % above that, of which the 1 s frames' own blur accounts
for about 1 % (section 2c) and the rest is not explained. The planes-are-photons statement of fusion.md
1.2 is CONFIRMED at this precision for what the stack holds. What the shipping election makes of the two
stacks is a different question (it reads about two planes of either: fusion.md 3.7).

### 4b. Equal time: 1 s at step 6 against 3.2 s at step 13

`dense-f8` (1 s, 121 planes, 872 s of capture) against `dense-f8-long` (3.2 s, 56 planes over the same
depth, 890 s). Median level 452 DN against 1396 DN; 29 tiles.

| | B1 | B2 | B3 |
| --- | --- | --- | --- |
| Signal contrast power summed over planes, long over short (planes ratio 0.463) | 0.458 | 0.453 | 0.474 |
| So: signal per plane kept at 3.2 s against 1 s | 0.99 | 0.98 | 1.02 |
| Noise per plane, long over short: model 0.32; `auto - cross` on defocused planes | 0.34 | 0.36 | 0.36 |
| What the stack holds per capture second, long over short, model noise | 1.41 [1.39, 1.43] | 1.40 [1.39, 1.41] | 1.37 [1.35, 1.40] |
| The same with the measured defocused-plane noise | 1.33 | 1.24 | 1.22 |

The 3.2 s stack holds 1.2 to 1.4 times what the 1 s stack holds, in the same capture time. The duty
cycles predict 1.45 (0.81 against 0.56). The blur inside the longer exposure costs 1 to 2 % of the signal
per plane, as section 2c measured on single groups. The gap between the two noise figures is a part of
`auto - cross` that does not fall with the light (6 to 12 % of the sensor noise at 1400 DN): pixel
response differences between the two green lattices and what defocused planes still hold of the scene
would both do it; not separated here. CONFIRMED in what the stack holds; the sizes are MEASURED with the
noise term as stated.

**What this unit does not see, and the engine might lose.** It reads one member of each group, so it
is blind to how well a group's four shots are placed on each other. The fusion lane's route, which puts
the four shots on the nominal one-pixel grid, finds that above 0.2 cycles/px a 1 s plane of this
subject is limited by that placement, not by photons (the difference of the two green samples of a pixel
is 2.6 to 6.3 times the sensor noise from 0.20 to 0.35 cycles/px, against 1.4 to 2.2 at 1/4 s), and that
there four times the planes beat four times the exposure (fusion.md 3.7). The engine measures the
members' offsets and compensates them to first order; what that leaves is UNVERIFIED. On tonight's
product stack (2 s, 11.1 s a group) its gate refused 22 of 52 groups, 15 of them because two members
landed on the same photosite parity, and rebuilt all 22 from measured positions at 0.91 to 1.87 times
(median 1.07) the variance of an assembled plane (`rig.md`, product stack; the engine's log). So the
gain of a long shutter above 0.2 cycles/px rests on member placement, and that is the measurement the
plan asks for before the exposure rule changes (plan item P4).
