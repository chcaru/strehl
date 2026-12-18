# Lane qh-raw: what the RAWs of existing stacks say about the capture

Quality hunt of 2026-12-18, lane `qh-raw`, branch `impl/qh-raw` from `a9f1e46c7`. Territory: the
captured data, plane by plane and frame by frame, before any fusion. Brief: [README.md](README.md).
Scripts and small tables are in [qh-raw/](qh-raw/). Nothing in the product was changed, rendered or
installed.

## In one paragraph

The capture is sound where this lane could look, and several clean results are new: the frames are true
14-bit at every exposure the owner uses, linear to the container maximum, and the injected noise model
matches the temporal noise of repeated frames in like quantities wherever the subject sits, at 1 s, 3.2
s and (tonight's frames) 8 s. The camera changes its readout between 5 and 8 s (dark noise 46 % higher
in variance and white instead of slightly correlated), which costs nothing on the subject, and it does
not remove hot sites at long exposures. Two things in the RAWs are worth an implementer's time, neither
large: (1) two of the nine owner stacks scanned were shot through unsteady light, single planes 5 to 7 %
off their neighbours, while the plane-level correction (P1) is stopped and the lamp check before a stack
is off by default; (2) axial colour is a close-focus effect, red sharpest 23 to 54 focus units (two to
four planes) behind green from focus 50 000 on, in the four-shot path that cannot correct it, with a
measured ceiling of 4 to 13 % of red's mid-band amplitude (18 % of its fine band on the PLA test at the
closest focus). Blue sits 1 to 3 stops under green under the halogen, but a bluer light would change
luminance noise by 2 % (DERIVED), so that is recorded as a negative.

## Inputs, reader and method

- **Captures** (read-only, `D:\StrehlCaptures` and `C:\strehl-scratch\frontier\caps`): the inventory of
  all 157 runs is [qh-raw/inventory.tsv](qh-raw/inventory.tsv) (`inventory.py`, from each run's
  manifest, journal and `result.json`). The scanned stacks are in the table below. The owner's runs
  after 2026-12-10 are no longer on disk; rig day 10's records (`C:\strehl-scratch\impl\rig\caps\day10`)
  carry journals only.
- **Reader, VERIFIED.** `strehl-raw-archive restore` (the codec crate's own tool, built in scratch at
  `a9f1e46c7`, `cargo build --locked --release -p strehl-raw-codec --bin strehl-raw-archive`, exit 0)
  writes the exact original ARW, checked against the archive's SHA-256 on every restore.
  `qh-raw/rawio.py` reads the CFA strip by a direct TIFF walk (IFD0, SubIFD with photometric 32803,
  compression 1, 14 bits, 9600 x 6376, black 512 per channel from tag 0x7310, crop 9504 x 6336 at (32,
  20)). Against LibRaw (rawpy 0.27, `raw_image` and `raw_image_visible` copied inside the context) on
  `frame-000001` of `stack-1796648455445-2293`: the full strip and the visible area are bit-identical.
  Every restored file is deleted once its numbers are taken.
- **Statistics** are over the active area only, per colour lattice (R, G1, G2, B, each 4752 x 3168),
  black subtracted. Subject and ground masks come from the brightest of three base frames (first,
  middle, last plane), binned 16 x 16 lattice px: subject over 5 % of the frame's 99.5th percentile,
  ground under 1 %. Focus measures are per 64 x 64 lattice tile (128 sensor px), on each colour's own
  lattice, with the noise bias of the measure removed under the profile's model (g = 0.404 DN/e-, RN =
  1.334 DN at ISO 100).
- **Scanner** `qh-raw/stackscan.py` (one Python process, under 2 GB), analysis `qh-raw/analyze.py`,
  table `qh-raw/table.py`; per-band colour focus `qh-raw/axialband.py`. Environment: Windows 11, Python
  3.12.10, numpy 2.4.4, scipy 1.17.1, rawpy 0.27.0.

## Per-stack numbers

| stack | planes | base s | step u | min | G p50 DN | G p99 max DN | stops free at p99 max | R/G, B/G stops | e- at tile p10 G / B | G clip % max | plane level rms % | members vs m1 rms % (max of 3) | G FWHM planes | peak at first 2 / last 2 % | R peak - G (planes) | B peak - G | null G1-G2 | R amp kept med / p10 | B amp kept | rung planes with base pinned / rung groups | ground G1 shortest tier first -> last fifth DN |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| weevil-life-size-11-23 | 199 | 0.25 | 7 | 21 | 435 | 2127 | 2.80 | -1.52 / -1.24 | 679 / 292 | 0.001 | 0.17 | - | 9.0 | 0.0 / 0.0 | +0.95 (+7 u, n 968) | +1.10 (+8 u, n 969) | +0.01 | 0.969 / 0.846 | 0.965 / 0.866 | - | base@0.25: 2.24 -> 2.39 |
| weevil-closest-11-23-descending | 153 | 0.25 | 13 | 22 | 241 | 889 | 4.06 | -1.65 / -1.28 | 317 / 125 | 0.000 | 0.34 | - | 10.0 | 7.7 / 3.9 | -2.01 (-26 u, n 767) | -0.60 (-8 u, n 776) | +0.07 | 0.913 / 0.602 | 0.976 / 0.839 | - | base@0.25: 2.37 -> 1.90 |
| scarab-11-15 | 196 | 0.6 | 8 | 53 | 3691 | 7204 | 1.04 | -0.99 / -1.30 | 4728 / 1938 | 0.000 | 0.10 | - | 17.0 | 1.9 / 0.0 | +2.98 (+24 u, n 2920) | +1.88 (+15 u, n 2736) | -0.00 | 0.959 / 0.910 | 0.977 / 0.938 | - | base@0.6: 18.05 -> 25.85 |
| closeup-scarab-1s-11-28 | 216 | 1 | 14 | 47 | 562 | 15871 | -0.10 | -1.84 / -1.07 | 5082 / 2016 | 5.110 | 0.09 | 0.21 | 12.0 | 0.0 / 1.7 | +1.58 (+22 u, n 165) | +1.00 (+14 u, n 164) | +0.01 | 0.951 / 0.820 | 0.983 / 0.929 | 0.0166667 s: 108/108 | highlight@0.0166667: 0.88 -> 0.95 |
| closeup-scarab-2.5s-11-29 | 216 | 2.5 | 14 | 55 | 751 | 15871 | -0.10 | -1.47 / -1.06 | 6065 / 2739 | 8.865 | 0.86 | 0.80 | 12.0 | 0.0 / 0.7 | +2.00 (+28 u, n 271) | +0.84 (+12 u, n 270) | -0.04 | 0.930 / 0.790 | 0.983 / 0.929 | 0.0166667 s: 108/108 | highlight@0.0166667: 0.59 -> 0.62 |
| granulate-scarab-12-02 | 182 | 2.5 | 7 | 49 | 1030 | 15871 | -0.10 | -0.82 / -2.84 | 1802 / 227 | 1.567 | 0.25 | 0.34 | 11.0 | 0.0 / 0.0 | +0.63 (+4 u, n 596) | +0.07 (+1 u, n 595) | +0.01 | 0.993 / 0.961 | 1.000 / 0.929 | 0.0333333 s: 61/91 | highlight@0.0333333: 0.36 -> 0.38 |
| green-scarab-12-05 | 135 | 0.4 | 6 | 16 | 692 | 15871 | -0.10 | -1.35 / -1.98 | 1422 / 355 | 1.392 | 0.22 | 0.30 | 8.0 | 0.0 / 0.0 | +1.01 (+6 u, n 358) | +0.99 (+6 u, n 341) | +0.00 | 0.976 / 0.923 | 0.974 / 0.914 | 0.0666667 s: 68/68 | highlight@0.0666667: 0.47 -> 0.54 |
| green-scarab-ladder-12-06 | 135 | 0.4 | 6 | 20 | 694 | 15871 | -0.10 | -1.36 / -1.99 | 1460 / 362 | 1.432 | 1.50 | 3.06 | 8.0 | 0.0 / 0.0 | +1.02 (+6 u, n 344) | +1.05 (+6 u, n 324) | -0.05 | 0.970 / 0.917 | 0.967 / 0.914 | 0.0666667 s: 68/68; 0.008 s: 68/68 | highlight@0.008: 0.27 -> 0.27 |
| butterfly-f8-12-07 | 99 | 1 | 8 | 19 | 1541 | 15778 | -0.09 | -0.58 / -1.87 | 2819 / 835 | 1.117 | 0.19 | 0.17 | 8.0 | 0.0 / 0.0 | +0.75 (+6 u, n 1866) | +0.71 (+6 u, n 1865) | -0.00 | 0.988 / 0.960 | 0.984 / 0.917 | 0.1 s: 50/50; 0.01 s: 50/50 | highlight@0.01: 0.31 -> 0.32 |
| test-pla-razor-12-09 | 31 | 0.5 | 13 | 5 | 149 | 1372 | 3.44 | -1.05 / -1.17 | 329 / 143 | 0.000 | 0.32 | 0.20 | 10.0 | 0.0 / 0.1 | +4.15 (+54 u, n 1389) | +1.12 (+15 u, n 3278) | +0.00 | 0.823 / 0.771 | 0.978 / 0.940 | 0.05 s: 0/16; 0.005 s: 0/16 | highlight@0.005: 0.26 -> 0.22 |
| test-product-head-12-10 | 52 | 2 | 20 | 12 | 2196 | 3082 | 2.27 | -1.70 / -2.18 | 3008 / 744 | 0.000 | 0.12 | 0.14 | 10.0 | 11.5 / 25.1 | +1.85 (+37 u, n 136) | +0.30 (+6 u, n 142) | -0.10 | 0.924 / 0.790 | 1.000 / 0.972 | 0.2 s: 0/26 | highlight@0.2: 0.31 -> 0.37 |

Run identities: weevil `stack-1795460665629-8651` and `stack-1795476520452-8651` (its focus runs
downward, so its plane offsets carry the opposite sign; in focus units red trails green as everywhere
else), scarab 11-15 `stack-1794786793543-11226`, close-ups `stack-1795860804269-14989` and
`stack-1795947971615-23060`, granulate scarab `stack-1796268703331-23913`, green scarab
`stack-1796516720085-650` and its ladder `stack-1796555766941-2293`, butterfly
`stack-1796648455445-2293`, all in `D:\StrehlCaptures`; the two rig tests are `stack-1796815577662-6379`
(hand-set exposure, PLA and a razor) and `C:\strehl-scratch\frontier\caps\stack-1796903300319-8919`
(hand-set, a slab of the head by design). The ISO 800 and 3200 rig tests of 2026-12-09 were scanned and
left out (16 planes each, a ladder test). The fine-band offsets in this table come from `analyze.py`'s
stricter tile filter and read lower than `axialband.py` at close focus (for example +28 against +42
units on the 2.5 s close-up); entry 02 uses the latter, checked against a port of the engine's own
estimator.

Columns. Base member 1 of every plane unless said. *G p50 / p99 max*: the subject's median green and the
largest per-plane 99th percentile, DN above black (usable range 14848, container 15871). *Stops free*:
log2(14848 / p99 max). *R/G, B/G*: the subject medians' ratio in stops. *e- at tile p10*: the 10th
percentile over subject tiles of each tile's brightest level, in electrons, green and blue. *G clip %*:
share of subject samples at or over 15360 raw on the worst plane. *Plane level rms*: the whole-frame
green mean over its 9-plane running median (flux is conserved by defocus), in %. *G FWHM*: through-focus
width at half height of the fine-band energy, in planes. *Peak at ends*: share of subject tiles whose
green peak lies in the first or last two planes. *R/B peak - G*: median offset of the colour's fine-band
peak from green's, in planes and focus units; *null*: G1 against G2. *Amp kept*: the colour's fine-band
amplitude at green's peak plane over its own peak, median and 10th percentile.

## Entries

### qh-raw-01: an owner stack shot through an unsettled lamp, planes up to 7 % dark, nothing corrects it

- Where: capture (lamp check) and engine (plane level)
- What is lost today: in the green scarab's highlight-ladder stack of 2026-12-06 03:16
  (`stack-1796555766941-2293`, 135 planes, 0.4 s, 1/15 and 1/125 s rungs), single planes are 4 to 7 %
  darker than their neighbours and the members of one group differ by up to 8 %. The merge applies no
  per-plane gain, so where such a plane wins the election the master carries a tone step at the
  election's boundary. The photometric lane measured that a plane's level reaches the master at a third
  to a thirtieth of its size, so these planes would leave steps of about 0.2 to 2.4 % of local tone.
- Evidence: MEASURED. `python stackscan.py D:/StrehlCaptures/stack-1796555766941-2293 --hl
  --members-every 10 OUT; python analyze.py OUT`; series in
  [qh-raw/plane-level-s2555.tsv](qh-raw/plane-level-s2555.tsv). Whole-frame green mean of member 1 over
  its 9-plane running median: 1.50 % rms, 16 of 135 planes more than 2 % off, 37 more than 1 %, the
  largest -7.1 % (plane 19), -5.8 % (95), -5.0 % (21), -4.9 % (121, 6). A second owner stack, the
  close-up scarab of 2026-11-29 02:26 (`stack-1795947971615-23060`, 216 planes, 2.5 s), reads 0.86 %
  rms, 15 planes more than 2 % off, the largest +5.1 % (plane 64), left and right halves correlated
  0.94. The other seven owner stacks read 0.09 to 0.34 % (table), in line with photometric.md's 0.26 to
  0.31 % for the same kind of stack. The dips are the light, not the scene: the left and right halves of
  the frame move together (correlation 0.99 over planes, 0.76 to 0.79 on calm stacks), and inside one
  group at one focus the four members move as much (members 2 to 4 against member 1: 1.9 / 2.4 / 3.1 %
  rms over 14 groups, largest 8.1 %; 0.09 to 0.34 % on the calm stacks). Around plane 19 (`python
  dipcheck.py ... 18 19 20`, [qh-raw/dipcheck-s2555-p18-20.txt](qh-raw/dipcheck-s2555-p18-20.txt)):
  member 1 of planes 18, 19, 20 reads 174.7, 167.0, 179.8 DN, and plane 18's own members 174.7, 169.4,
  167.4, 167.8; the 1/15 s rung of plane 19 spreads 36.1 to 37.8 DN over its members (4.6 %).
- Cause: the light varied by several percent over seconds during this stack (MEASURED). Lamp or supply
  is not separated (UNVERIFIED); the frontier round saw the same kind of episode on 2026-12-10 (1 to 2.6
  % rms for 90 minutes, cause open; 1.7 % after a re-light).
- Proposed fix: two parts, both built and off. (a) Capture: turn on the lamp check in the calibration
  (`capture-lamp.json` `check_in_calibration`, false today; about twenty frames, 40 s) and, new, repeat
  it as a cheap reading from the stack itself: the follower (`follow-cmd.rs`) already decodes every
  group and journals its member gains, so member 1's whole-frame level per plane is free; detrended by a
  9-plane running median (the statistic used here), with `lamp-check-cmd.rs`'s `steadiness` over a
  sliding window, it would say in the capture's line when the light is unsteady ("planes N..M vary by X
  %"), so the owner can pause or retake those planes. Today `lamp-check` assumes identical frames and
  cannot read a focus stack. (b) Engine: P1 (`STREHL_PLANE_LEVEL=wander`, on branch
  `impl/matched-fusion` 3dc8bcaa9, not merged) divides out each plane's level; the four-shot assembly
  already divides member flux within a group.
- Expected gain: tone steps of up to about 2 % removed in stacks shot in such an episode (DERIVED from
  the photometric lane's transfer, not shown in a render). On calm stacks nothing (P1 moved the product
  stack's master by 0.018 % rms).
- Cost and risks: (a) 40 s a calibration, and nothing during the stack (the follower's decode is already
  paid). (b) P1's measured cost and its review are in
  `experiments/frontier-impl-2026-12-10/matched-fusion.md`; it decodes member 1 of every plane once
  before the fold, which rule 51 must price.
- Control: the members of one group (same focus, seconds apart) carry the same variation as the planes,
  so the dips are not focus breathing or glints changing with focus; the calm stacks, scanned by the
  same code, read a tenth of it.
- Known ground: P1 was stopped ("a plane's level reaches the master at 1/3 to 1/30"; qh-ground row 167)
  after the product stack measured 0.144 % rms; C5's check was built off. Photometric.md section 2
  listed the December stacks at 0.26 to 0.74 % rms and did not include this one. New: an owner stack at
  1.5 % rms with 7 % planes and a second at 0.86 % with 5 % planes: two of the nine owner stacks scanned
  here (begun at 02:26 and 03:16; the calm close-up of 2026-11-28 began at 02:13, so the hour alone does
  not explain it).
- Confidence: medium. The level variation is certain (MEASURED two ways); its size in the finished
  picture is DERIVED. Raise it by rendering `stack-1796555766941-2293` with P1 off and `wander` (same
  build, GPU fold) and differencing the masters at planes 19 and 95's in-focus tiles; and by checking
  the owner's render of this stack for a step at those tiles (lane qh-atlas).

### qh-raw-02: axial colour is a close-focus effect, and the four-shot path cannot correct it

- Where: engine (four-shot colour carry)
- What is lost today: at the close-up focus range the lens brings red to focus 23 to 54 focus units
  behind green (blue 8 to 19), two to four planes at today's steps of 13 to 20. The four-shot default
  takes red and blue as green plus their difference from green smoothed at 1 px (`STREHL_CARRY_RGB`),
  elected on green, so the colour difference comes from a plane where red is out of focus: a red-cyan
  fringe on edges and slightly washed red detail. Axial-colour correction (`STREHL_AXIAL_CA`) is refused
  with colour carry and pixel-shift assembly, which is the owner's path.
- Evidence: MEASURED. `python axialband.py RUN OUT.npz` (base member 1 of every plane; band energies per
  64 x 64 lattice tile with the noise bias removed; offsets and amplitude kept at green's peak plane,
  median and 10th percentile; G2 against the green mean as a partial null), and the fine band from
  `analyze.py` with G1 against G2 as the null:

  | Stack (run) | Focus units | f | Step | Red offset, mid band, units (planes) | Red kept, mid band: median (p10) | Blue offset, units | Null G1-G2, planes |
  | --- | --- | --- | --- | --- | --- | --- | --- |
  | weevil life size (`1795460665629`) | 24482-25866 | 5.6 | 7 | +7 (+0.95), fine band | 0.969 (0.846), fine band | +8 | +0.01 |
  | granulate scarab (`-23913`) | 19475-20742 | 5.6 | 7 | +4 (+0.6), fine band | 0.993 (0.961), fine band | +1 | +0.01 |
  | butterfly (`-2293`, 12-07) | 22265-23045 | 8 | 8 | +6 (+0.74) | 0.994 (0.975) | +7 | 0.00 |
  | green scarab (`-650`) | 22621-23422 | 5.6 | 6 | +6 (+1.0), fine band | 0.976 (0.923), fine band | +6 | 0.00 |
  | scarab, 2026-11-15 (`1794786793543`) | 50300-51860 | 5.6 | 8 | +29 (+3.6) | 0.960 (0.938) | +17 to +19 | 0.00 |
  | product head (`1796903300319`) | 55760-56780 | 8 | 20 | +23 to +39 (+1.1 to +1.9) | 0.931 (0.808) | -3 to +4 | -0.03 to +0.04 |
  | close-up scarab 1 s (`-14989`) | 56870-59880 | 5.6 | 14 | +40 to +41 (+2.9) | 0.892 (0.800) | +15 to +16 | 0.00 |
  | close-up scarab 2.5 s (`-23060`) | 56870-59880 | 5.6 | 14 | +42 to +44 (+3.0 to +3.2) | 0.894 (0.796) | +16 to +17 | 0.00 |
  | coin, capture 3 (record, engine's own module) | 61050-61898 | 5.6 | 8 | +42 (+5.3 to +5.5) | 0.897 (one band) | +12 to +17 | -0.009 |
  | weevil at closest focus (`1795476520452`, focus run downward) | 62800-60830 | 5.6 | 13 | +30 to +33 (2.3 to 2.6) | 0.868 (dark subject, p10 not defined) | +8 to +10 | +0.03 |
  | PLA and razor, rig test (`1796815577662`) | 62505-62895 | 8 | 13 | +52 to +53 (+4.0) | 0.866 (0.841), 258 tiles | +13 to +14 | 0.00 |

  Two estimators on the same band energies (`python peakcheck.py`,
  [qh-raw/peakcheck.txt](qh-raw/peakcheck.txt)): this lane's (3-plane box, parabola through the maximum)
  and a port of the engine's (`axial-colour.rs` `peak`: two [1, 2, 1] smoothings, log-parabola over the
  run above 30 %). They agree within 2 units on every stack with texture across the field; on the
  product head (243 textured tiles of 2860) they spread from +22 to +39 units, which is the range given.
  Raw outputs: [axialband-s23060.txt](qh-raw/axialband-s23060.txt),
  [axialband-f8919.txt](qh-raw/axialband-f8919.txt), [axialband-s2293.txt](qh-raw/axialband-s2293.txt),
  [axialband-s14989.txt](qh-raw/axialband-s14989.txt),
  [axialband-s8651b.txt](qh-raw/axialband-s8651b.txt),
  [axialband-s6379-pla.txt](qh-raw/axialband-s6379-pla.txt),
  [axialband-c3-11226.txt](qh-raw/axialband-c3-11226.txt) (named for the scarab of 2026-11-15, which is
  not the record's capture 3: that was the coin). The red offset is 4 to 7 units below focus 26 000 on
  four subjects and 23 to 54 from 50 000 on (the lens's closest focus is near 63 487) on six; inside the
  close range it varies with the subject more than with focus (weevil 30 to 33, coin 42, close-up scarab
  40 to 44, PLA 52), as expected when a channel's effective wavelength follows the subject's spectrum
  (SYNTHESIS fact 1570). The product head at f/8 reads +23 to +39 with few textured tiles. Red trails on
  the outer field more than the centre (close-up: 1.87 planes inner, 2.25 outer in the fine band).
- Cause: longitudinal chromatic aberration of the lens with the converter, growing toward close focus
  (MEASURED as a function of focus position on six stacks and the coin record; the optical cause is
  ARGUED). In the default four-shot fold red and blue are elected on green (VERIFIED by reading
  `merge_cmd/colour-carry.rs`: "The election still runs on the same green luma").
- Proposed fix: let the colour-carry fold take the carried red and blue difference planes from the plane
  `k + d_c(x)`, with `d_c(x)` the offset field `merge_cmd/axial-colour.rs` already measures from every
  frame (red only where its kept amplitude is under 0.97, as that module's 1.03 rule does). Behind
  `STREHL_AXIAL_CA=on` with carry, default off until a rendered pair shows less fringe. Cheaper first
  step: measure the red offset field once per lens set-up and focus range, as the stored restoration
  fits are, and report it in the Checks row.
- Expected gain: red's mid band from 0.89 / 0.93 to about 1.0 of its own focus (f/5.6 / f/8 close-up),
  and a smaller coherent R-G fringe. On capture 3, a larger offset in planes, the single-shot correction
  cut that fringe by a further 7 points (33 % against 26 % for lateral alone). Here it is UNVERIFIED and
  expected smaller at f/8.
- Cost and risks: a second weight lookup per carried plane in the fold (rule 51: GPU and CPU fold
  timed); the earlier version that borrowed all of red lost 5 to 7 % of fine detail, which is why only
  the smoothed difference should move; misregistration between plane `k` and `k + d` (0.18 px between
  neighbours) adds fringe of its own.
- Control: G1 against G2 (and G2 against the green mean) read 0.00 to 0.04 planes on every stack,
  against 0.6 to 4.2 for red. The red offset in focus units is 4 to 9 times larger at close focus than
  at far focus, across eleven stacks of at least seven subjects and both apertures (no one subject was
  measured at both ends), as an optical cause predicts.
- Known ground: `STREHL_AXIAL_CA` built off, "opt-in until measured on more than one subject" (qh-ground
  row 145); axial colour v1 refuted for borrowing all of red; "a stack shot with a coarser focus step,
  or a lens with more axial colour, has more to gain; neither has been measured" (a7cr-full-potential).
  New: seven more stacks; the dependence on focus position (4 to 7 units below 26 000, 23 to 54 from 50
  000 on, the subject setting where in that range); and that the owner's four-shot path is the one that
  cannot use the fix.
- Confidence: medium for the offset and the amplitude (MEASURED, null run, two estimators, six close and
  four far stacks; the two close-ups of the same range, 1 s and 2.5 s a day apart, agree within 4
  units); low for the gain in the picture (not rendered). Raise it with a rendered pair on the close-up
  (today's default against the prototype), the R-G fringe measure of a7cr-full-potential on edges.


## Negatives (looked at, found clean)

- **Bit depth: true 14 bits at every exposure the owner uses (lead 1). MEASURED.** `python
  bitdepth-all.py` over eight runs from 2026-11-15 to 2026-12-10, the first member-1 frame of every tier
  (base 0.4 to 3.2 s, rungs 1/200 to 0.4 s, ISO 100, 800, 3200): SubIFD 14 bits, compression 1
  (uncompressed) in every file; odd codes 0.495 to 0.521 of green samples, codes divisible by four 0.240
  to 0.295; every code between the green 1st and 99th percentiles is used (for example 15843 of 15843,
  38 of 38 at 1/125 s). A 12-bit readout would read 0 odd codes, a lossy curve would leave gaps; neither
  occurs, including in the electronic shutter's short rungs. The mod-4 excess at the shortest rungs is
  the histogram's slope next to black (512 is divisible by four), not a missing bit. Table:
  [qh-raw/bitdepth-all.tsv](qh-raw/bitdepth-all.tsv).
- **Linear to the container maximum (lead 1). MEASURED.** `python linearity.py
  D:/StrehlCaptures/stack-1796648455445-2293 1`
  ([qh-raw/linearity-s2293-p1.txt](qh-raw/linearity-s2293-p1.txt)): rung over base in 8 x 8 blocks,
  binned by the base block's maximum, normalised to the 2000 to 8000 DN bins. 0.1 s against 1 s: 0.996
  to 1.000 from 500 DN to 15871 DN in every colour, including blocks whose maximum lies between the
  usable white (14848 above black) and the container's (15871); 12 127 base samples sit in 15360 to
  16382 raw, so the sensor does reach past 15360. The highlight fusion already pins at the container
  maximum (`CONTAINER_MAX_DN`), so there is no headroom to recover. Commanded against measured ratio:
  0.993 (0.1 s) and 0.988 to 0.990 (0.01 s), which the engine measures and does not assume
  (`exposure-ratio.rs`).
- **The injected noise model in like quantities (lead 8). MEASURED.** `python noisemodel.py
  C:/strehl-scratch/frontier/caps/stack-1796895967525-8919` (six single shots each at 3.2 s and 0.8 s,
  one position, defocused subject; disjoint consecutive pairs, the second frame scaled to the first per
  64 x 64 block, block variance of the difference over (1 + k^2), median over blocks against g S + RN^2
  with the profile's 0.404 DN/e- and 1.334 DN;
  [qh-raw/noisemodel-flat-iso100.txt](qh-raw/noisemodel-flat-iso100.txt)). Planted Poisson plus Gaussian
  pairs on the same means read 0.994 to 1.003 in every bin (the control). Green: 0.995 to 1.003 from
  1000 DN up, 0.975 to 0.987 from 200 to 1000, 0.92 to 0.96 from 50 to 200, 0.87 to 0.91 below 50, the
  same at 0.8 s and 3.2 s. Red 0.97 to 0.99 above 500 DN. Blue 0.81 to 0.91 (the filled rows and the
  camera's blue processing, known). So no exposure-time term is needed at 3.2 s, the model is right
  within 1.5 % in sigma above 500 DN and within 2.5 % from 100 DN, where the subjects' darker tiles sit
  (the 10th percentile of subject tiles is about 130 to 2450 DN on the owner's stacks), and 4 to 7 %
  high in sigma under 50 DN, which is the ground and the sites the rms read noise includes (the bulk of
  sites is 15 % quieter, veil.md 2.4). The frontier's "long planes 6 to 12 % noisier than photon
  statistics" is therefore not the sensor at one position. Tonight's lit ladder at the close-up
  (`D-early-LIT-not-dark`, same member of consecutive four-shot groups, eight pairs each;
  [qh-raw/noisemodel-night11-lit.txt](qh-raw/noisemodel-night11-lit.txt)) repeats this at 1 s (green
  0.86 to 0.88 under 50 DN, 0.96 to 1.00 from 200 DN) and extends it to 8 s: green 1.01 to 1.02 from 200
  DN up, 1.13 under 20 DN (the 8 s readout's extra read noise, below), blue 0.93 to 0.94 against 0.88 to
  0.89 at 1 s. So the model holds at 8 s within 1 % in sigma on the subject; the 8 s frames are not
  noisier than photon statistics by more than that at one position.
- **Blue two stops under green: changing the light would not help (lead 2). DERIVED.** Under the halogen
  the subject's blue median is 1.1 to 2.8 stops under green on every stack (table; it depends on the
  subject's colour). `python colournoise.py` ([qh-raw/colournoise.txt](qh-raw/colournoise.txt)): through
  the A7CR's colour matrix (LibRaw's `rgb_xyz_matrix`, rows normalised, dcraw convention), photon noise
  of one four-shot pixel (one R, two G, one B) at equal green level. Camera blue carries 22 to 30 % of
  the developed luminance variance. A daylight source (the camera's daylight multipliers) changes
  luminance sd by -2 % and moves the chroma noise from blue to red (blue sd -23 %, red +21 %). A cooling
  filter costs light in green, so at equal capture time it loses. Not worth a rig session for noise. (A
  colour target under the lamp is a separate, known item, qh-ground row 138.)
- **Black level and its drift (lead 7). MEASURED.** The ground at the shortest rung of each ladder
  (where the lamp adds under 0.15 DN) reads the black offset: +0.25 to +0.34 DN on the butterfly's 1/100
  s rung, rising 0.01 to 0.03 DN over 19 minutes (table, last column; on the other stacks the shortest
  rung's ground still holds some light). Tonight's darks read +0.20 to +0.39 DN (below); the darks of
  2026-12-10 +0.15 to +0.45. No offset to correct and no drift with warming that matters.
- **Tonight's darks: the camera reads differently at 8 s, but it does not touch the picture (lead 7).
  MEASURED** on rig night 11's `D-early` set (lamp off, ISO 100, four-shot groups at 59523, 01:52 to
  01:58; `python darks.py` and `python darkvar.py`,
  [qh-raw/darks-night11-early.txt](qh-raw/darks-night11-early.txt),
  [qh-raw/darkvar-night11-early.txt](qh-raw/darkvar-night11-early.txt)). Dark level +0.20 to +0.25 DN at
  1/100 s and +0.31 to +0.39 DN from 1 to 8 s, flat with time; row and column offsets of the mean frame
  0.04 to 0.06 and 0.02 DN rms. Per-site temporal variance (green, central 2048 x 2048, 8 or 16 frames):
  median 1.20 / 1.30 / 1.27 DN^2 at 1/100, 1 and 5 s and **1.90 DN^2 at 8 s** (+46 %); rms sd 1.31 to
  1.36 DN up to 5 s and 1.59 DN at 8 s. Up to 5 s the read noise is slightly correlated between
  neighbours (+0.066 along rows, +0.050 along columns, high over low quarter of the spectrum 0.83); at 8
  s it is white (+0.014, 0.000, 0.997). The camera changes its readout between 5 and 8 s. It is not a
  spatial filter on the picture: on the lit ladder shot at the same position just before
  (`D-early-LIT-not-dark`, `python litfilter.py`,
  [qh-raw/litfilter-night11.txt](qh-raw/litfilter-night11.txt)) the photon noise of noise-only blocks
  reads +0.004 to +0.015 neighbour correlation at 1, 2.5, 4, 5 and 8 s alike. Hot sites are not removed
  at long exposures (no "star eater"): over 50 DN, 0 / 5 / 14 / 14 / 22 sites at 1 / 2.5 / 4 / 5 / 8 s
  of 15 M; over 200 DN, at most 1. The seven sites over 20 DN at 1 s grow sublinearly (median 26, 53,
  56, 64, 78 DN). What it costs: at 8 s the extra 0.6 DN^2 is 1.5 % of the variance at 100 DN above
  black and 0.15 % at 1000 DN, so nothing on the subject; the injected model (1.334 DN) under-states the
  8 s dark floor by 16 % in sd, which only the keyed ground sees. A note for the camera profile (read
  noise by exposure time from 8 s) rather than a fix. Answers qh-capture's R3: no long-exposure
  filtering up to 8 s.
- **Lamp ripple in short rungs, plane wander on calm stacks, member gains, dark pattern, hot sites, the
  sensor-halves step, row noise:** measured in depth by the frontier round (photometric.md sections 2 to
  4, exposure.md section 1, veil.md) on stacks that include three of mine; this lane's own row statistic
  was scene-dominated (rung against base 1.4 to 1.7 % rms with period 110 to 140 rows, but base against
  base of the next plane 0.47 %, member 3 against member 1 0.93 %; `bandctl.py`), so it is not reported
  and the photometric lane's spectral line stands (0.34 % at 1/100 s, none at whole ripple periods).
- **The ends of the stack (lead 5).** On five of the nine owner stacks no subject tile has its green
  peak in the first or last two planes; on the two close-ups 0.7 and 1.7 % do, at the far end only, and
  on the scarab of 2026-11-15 1.9 % at the near end (table): a thin part of the subject runs past a
  marked end. The weevil at closest focus (2026-11-23) reads 7.7 and 3.9 %: it did not cover its
  subject, which is what the calibration built on 2026-11-27 now reports. The product test stack's 11.5
  / 25.1 % are by design (a slab of the head, frontier rig.md). Through-focus width of the finest band:
  8 to 11 planes at half height, so every stack samples each depth 8 to 11 times; no under-sampled depth
  (peak histograms in each `summary.json`). The calibration's running-past flags
  (`reaches_first`/`reaches_last`) cover the case.
- **Exposure use (lead 2).** On the six owner stacks shot with a ladder (from 2026-11-28) green reaches
  the clip on some plane (p99 within 0.1 stop of full scale) and 1.1 to 1.6 % of subject samples clip at
  the worst plane at life size, 5 to 9 % on the close-ups; the ladders catch them. The three earlier
  stacks without a ladder (2026-11-15 and 11-23) leave 1.0 to 4.1 stops free at their brightest plane's
  99th percentile. The subject's median green sits 2.0 to 5.9 stops under the clip. This is the audit's
  finding (2026-12-08: glints set the exposure) and C1's question; nothing new to add from the RAWs.
  Read noise binds on under 0.003 % of subject samples at ISO 100 (fact 241 stands).
- **Rungs that caught nothing.** The 1/30 s rung of the granulate scarab was taken on 30 of 91 planes
  whose base had fewer than 64 pinned samples (97 s of a 49-minute stack); on the other owner stacks
  every rung plane's base was pinned. Skipping unneeded rungs would save 0 to 3 % of capture time. Not
  worth a rule (the GRND round refused "highlight groups only where the glints are" on similar grounds).

## Ideas not tested

- **The strip outside the camera's crop.** The CFA strip is 9600 x 6376; the engine uses the camera's
  crop, 9504 x 6336 at (32, 20). The 32 columns on the left, the 64 on the right and the 20 and 20 rows
  above and below hold image (green up to the container maximum on the butterfly, `bitdepth.py`); LibRaw
  calls 9564 of the 9600 columns visible. About 1 % more width and 0.6 % more height. Test: a flat and a
  stack decoded with the margin kept; check the CFA phase, vignetting and the response pattern in the
  margin against the crop's edge, and whether the margin's last columns are real or the camera's
  padding.
- **The filled blue rows at 8 s.** Blue's temporal variance over the model is 0.93 to 0.94 at 8 s
  against 0.88 to 0.89 at 1 s (noise-only blocks). Whether P6's 520 filled rows keep their 0.59 factor
  at 8 s is not settled: a whole-row statistic (`filledrows.py`,
  [qh-raw/filledrows-night11-lit.txt](qh-raw/filledrows-night11-lit.txt)) reads 0.635 / 0.669 / 0.760 at
  1 / 5 / 8 s, but it includes scene motion between groups, which grows with the exposure and pulls the
  factor toward 1. Test: the same on noise-only blocks, or on a defocused flat at 8 s. Matters only if
  `STREHL_FILLED_SITES=noise` is turned on.
- **The dark pattern at 8 s.** The P5 dark map was measured at 2.5 and 3.2 s; tonight's 16 darks at 8 s
  (and the late set the rig lane may add) would give its scale at the close-up's shutter, with the
  readout change between 5 and 8 s in mind.
- **A stored axial-colour table per lens set-up.** The red offset depends on focus position (entry 02),
  so a table of offset against focus, measured once per lens and converter, would let the planner say
  how many planes red trails and let a carry-path correction work on short stacks. Test: the offset
  field on the night-11 close-up stack against the 2026-11-29 and 2026-12-10 close-up stacks at the same
  focus.
- **A light-steadiness line from the follower** (entry 01 part a): costs nothing at capture. Test:
  replay `strehl follow` on `stack-1796555766941-2293` with the level series printed; the dips at planes
  6, 19, 21, 95, 104 and 121 must be named and the calm stacks must raise no line.

## What was not looked at

- Settle after a focus move, the first member's sharpness, the residual shift between members and
  between planes and its trend: measured in depth by the frontier round (C3, P4, frame-blur, the
  stillness probe) and requested again tonight by qh-capture (R1, R2). Not repeated.
- The four-shot move's effect on hot sites in a stack (P2 covers transient hits and swinging sites; hot
  sites against exposure time are measured above on tonight's darks).
- Vignetting and the gain pattern from a flat: the frontier's flats were deleted except one defocused
  repeat set (`stack-1796895967525-8919`, used here for the noise model); the self-built flat
  (`STREHL_SELF_FLAT`) and its records are known ground.
- The owner's captures after 2026-12-10 (deleted) and rig night 11's (not yet captured at the time of
  this scan); rig day 10 has journals only.
- Plane-to-plane alignment, sharpness outliers by plane (frame-blur's detector covers smear), and the
  focus creep (survey 2).

## Files

In [qh-raw/](qh-raw/), all MIT/Apache-safe Python (numpy, scipy, rawpy; no GPL source opened):

- `rawio.py` (reader, restore, frame index), `inventory.py` and `inventory.tsv` (all runs).
- `bitdepth.py`, `bitdepth-all.py`, `bitdepth-all.tsv`; `linearity.py`, `linearity-s2293-p1.txt` (lead
  1).
- `stackscan.py`, `analyze.py`, `table.py`, `scan-all.sh`, `scan-more.sh`, `per-stack.md` (the table
  above; leads 2, 3, 5, 6, 7). `bandctl.py` (the banding control that failed, kept as the record of why
  the row statistic is not reported).
- `plane-level-s2555.tsv`, `dipcheck.py`, `dipcheck-s2555-p18-20.txt` (entry 01).
- `axialband.py`, `peakcheck.py`, `axialband-*.txt`, `peakcheck.txt` (entry 02).
- `noisemodel.py`, `noisemodel-flat-iso100.txt`, `noisemodel-night11-lit.txt` (lead 8).
- `darks.py`, `darkvar.py`, `litfilter.py`, `filledrows.py` and their `*-night11-*.txt` (tonight's darks
  and lit ladder).
- `colournoise.py`, `colournoise.txt` (the blue negative). `thumb.py` (orientation thumbnails, not kept
  in git).

Kept outside git, in `C:\strehl-scratch\impl\qh-raw\`: `out\<stack>\` (per-frame CSV, per-tile energy
and level arrays, masks and `summary.json` for every scanned stack, about 230 MB), `axial\*.npz` (band
energies, about 90 MB), the scan logs. No restored RAW is left on disk. The codec tool built for the
reader (`target\`, 113 MB) is deleted at the end of the lane.
