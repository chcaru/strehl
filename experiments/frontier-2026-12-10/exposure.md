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

### 2b. House asleep, heater off (after 02:30)

(to come)
