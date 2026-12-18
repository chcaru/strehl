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

**Second pass (rig night 11).** The unsteady light is the lamp's whole-frame output (3.2 % rms at 8 s
over nine minutes at one plane, dips to -12 %, a slight colour shift with it); the engine's member gains
are that light and the four-shot assembly divides them out; the plane-to-plane part is left, but no seam
was seen where it was worst, so entry 01 is now a capture-guidance line. The light's dips coincide with
the repeat set's two one-shot fall-backs (a measurement failure, with a code-level cause and a fix), not
with the members' off-grid placement, which grows with group time (motion). New entry 03: the violet
patches in white highlights are green still clipped in the shortest rung (RAW values read); a two-stop
reaction would not have caught that spot, an overflow-sized one would. Negatives: tonight's darks (no
level drift with heat; the ground's colour specks are not the hot sites, so no dark map), the second
conversion gain (a tenth of a stop only under 50 e-), ripple bands (none at the rungs used, measured by
a statistic that now passes a planted band), blue linear to the container maximum.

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

### qh-raw-01: unsteady lamp light: divided out inside a group, not between planes, not seen in a picture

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

- **Amended in the second pass (rig night 11, 05:15 onward), which changes this entry's weight.** What
  the light does, and what the engine does with it, are now measured; the entry becomes a guidance line
  for the capture plus P1 as it stands, because nothing was seen in a finished picture.
  - *It is the lamp's whole-frame output.* `C` (16 four-shot groups at 8 s at one plane, under the hold,
    04:14 to 04:23; `python series.py`, `python series_an.py`,
    [qh-raw/series-C-analysis.txt](qh-raw/series-C-analysis.txt)): each frame's level over its member's
    median reads 3.18 % rms, from -12.2 % to +2.7 %, frame-to-frame steps 2.65 % rms (lag-1 correlation
    0.66); the four members of one group spread up to 11.9 % (group 10). It is one gain for the whole
    frame: after it, the 6 x 6 regions differ by 0.18 % rms (largest 1.07 %), every region's gain
    follows the frame's (correlation 1.000), the whole-frame mean and the lit mean agree (1.000). The
    colour moves a little with it, the same way as on 2026-12-10: R/G -0.09 and B/G +0.11 per unit of
    level (brighter is bluer). The 1 s groups that followed read 1.51 % rms (to -5.2 %). A moving
    reflection or shadow is excluded (no spatial pattern), and so is an artefact of the gain estimate
    (below). MEASURED. (This lane's whole-frame phase correlation of same-member frames read almost no
    drift; that estimator locks on the sensor's fixed pattern, which sits still, so it is withdrawn. The
    review of qh-compute measured the scene's drift over the run at 2.3 to 3.4 px.)
  - *The engine's member gains are this light.* On the night-11 close-up (`product`, 64 groups), the
    gains the engine journalled (`result.four-shot-groups.json` of lane qh-atlas's render `n11-decode8`)
    against the whole-frame flux ratios read from the RAWs here: correlation 0.9996, rms difference
    0.058 %. 12 of 64 groups spread more than 2 %, worst 10.06 %; members 2 / 3 / 4 sit 0.85 / 1.85 /
    2.35 % rms from member 1 (the later the shot, the farther, as the reviewer found); spatial residual
    within groups 0.20 % rms; colour slopes R/G -0.091, B/G +0.103. MEASURED.
  - *What the engine does with them.* VERIFIED by reading: `pixel_shift::Fit::gain` is member flux over
    member 1's on block luma (`strehl-core/src/pixel-shift.rs` 596); the four-shot gather divides every
    member's samples by its gain before assembly (`align_cmd.rs` `measured_rows`, 4541-4565, `inv[j]`),
    one scalar for all colours; the device path does the same (`strehl-gpu` `RawGroup::inv`, "each
    member's (1 / exposure gain)", lib.rs 1038). So the change of light inside a group is corrected in
    full for luminance. What it leaves is the colour shift, about a tenth of the level change (1 % of
    R/G for a 10 % dip), which differs between the members that deliver red, green and blue at a site: a
    period-2 colour pattern of at most 1 %. Colour carry then rebuilds red and blue as green plus their
    difference smoothed by a Gaussian of 1 px, which passes 0.7 % of a period-2 pattern (exp(-2 pi^2
    sigma^2 f^2) at f = 0.5): about 0.007 % is left (DERIVED). Nothing corrects the level from plane to
    plane (P1 stopped): on the close-up member 1's level over its 9-plane median reads 1.52 % rms, worst
    -6.92 % (plane 26), with 27, 31, 32, 33 at +4.3, -5.0, +4.5, -4.0 %: one block of planes 25 to 33,
    like the harlequin's block at 70 to 82.
  - *What reaches the picture: not seen.* Where planes 26 and 27 (inputs 11 % apart) and 31 and 32 meet
    on the close-up's master, no seam is visible at native scale
    ([qh-raw/owner-pairs/q09-plane-level-n11-4112-5216-400-T1.png](qh-raw/owner-pairs/q09-plane-level-n11-4112-5216-400-T1.png),
    origin (4112, 5216), 400 px, transform in `captions.txt`). A measurement of the step along depth
    boundaries (`leveltransfer.py`, [qh-raw/leveltransfer-n11.txt](qh-raw/leveltransfer-n11.txt)) had no
    power: calm boundaries already spread 38 % (IQR) because a defocused neighbour is a poor model of
    the in-focus tone, and the plane-level regression read -0.10 against a placebo of -0.14 +- 0.26. The
    photometric lane's planted transfer (a third to a thirtieth) remains the only number; on textured
    cuticle a 0.2 to 2 % step is under what the eye finds. MEASURED (not seen) / DERIVED (size).
  - *So:* the fix that is worth its cost is the capture-side guidance (the calibration's lamp check, and
    a line from the follower when the light is unsteady, as above); P1 stays stopped until a render pair
    on smooth tone shows a step. Confidence that the light varies: high. Confidence that it shows: low.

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
  | night-11 close-up, under the hold (`1797591159745`, second pass) | 60000-61071 | 8 | 17 | +37 to +39 (+2.2) | 0.949 (0.871) | +12 to +17 | +0.03 |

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


### qh-raw-03: violet inside white highlights is green still clipped in the shortest rung

- Where: capture (the highlight ladder's reactive rung) and engine (the hand-over)
- What is lost today: where a specular is bright enough to clip green even in the shortest rung, the
  fused site takes the rung's pinned green beside unpinned red and blue, so green is too low there and
  the highlight renders pink to violet instead of white or green-white. Lane qh-atlas's entry 06 shows
  it at native scale on the green-gold scarab of 2026-12-05 (its pairs `owner-pairs/r6-*`); this entry
  gives the RAW values and the rule.
- Evidence: MEASURED. `python patchraw.py RUN 4873 4833 128 OUT.tsv` (member 1 of every group, a 128 x
  128 window centred on the patch the atlas review gives at master (4849, 4809), box 49; the master has
  the active area's geometry), [qh-raw/patch-raw-summary.txt](qh-raw/patch-raw-summary.txt). The spot is
  sharpest at planes 104 to 108 in both captures. Per colour lattice (4096 sites each) near focus:
  - 2026-12-05 (`stack-1796516720085-650`, 0.4 s base, one rung at 1/15 s): the base pins 990 to 1060
    red, 1545 to 1720 green and 740 to 780 blue sites; the 1/15 s rung still pins **400 to 430 green**
    sites against 98 to 127 red and 11 to 29 blue.
  - 2026-12-06 (`stack-1796555766941-2293`, the same subject with a 1/125 s rung as well): the 1/15 s
    rung pins the same (439 to 481 green, 109 to 144 red, 12 to 39 blue); the 1/125 s rung pins none
    (green at most 8,900 to 11,500 raw, red 4,300 to 5,400, blue 3,200 to 3,700).
  - So at its brightest the spot's green reaches about 6 times the 1/15 s rung's full scale (11,500 -
    512 raw at 1/125 s, times 8.3: 2.5 stops past it), red about 2.6 times and blue about 1.7 times.
    Where all three clip the site is a white plateau; where green alone does, it is violet. A rung two
    stops shorter than 1/15 s would leave green at about 1.4 times full scale and red and blue under it:
    green alone clipped, the violet case. The engine's own report on the atlas renders says the same:
    `companion_near_pin` up to 32,903 sites on 152 of 155 fused frames of 2026-12-05, at most 1 on the
    2026-12-06 ladder, 0 on the night-11 close-up (`highlight-report.jsonl`, lane qh-atlas).
  - The hand-over (VERIFIED by reading `highlight-fusion.rs`, module notes): a site switches when any
    colour of the base nears the pin, "all colours of a site switch together", and takes the companion's
    own sample times the ratio, pinned or not; the render's summary counts sites near the companion's
    pin but nothing acts on them.
- Cause: green over the shortest rung's full scale while red and blue are not (MEASURED at the spot);
  violet follows from the hand-over taking the pinned green (VERIFIED by reading; the atlas review's
  "fusion repairs most of it and leaves the rims where its companion is itself pinned" agrees).
- Proposed fix:
  - Capture (the rule that would have caught it): today the host reacts once a plane, when the shortest
    group still pins 64 sites in any colour (`worker.rs` `REACT_MIN_SITES`, `react_shutter`: the shutter
    about two stops shorter). On this spot two stops (1/60 s) would still pin green alone (above). Make
    the reactive rung's length follow the overflow: from the shortest rung's unpinned colours at its
    pinned quads (here red and blue) and the subject's colour ratio where nothing pins, estimate the
    clipped colour's true level and take the offered shutter that puts it under 0.8 of full scale; or
    react again on the next plane until the shortest group pins fewer than 64 sites. Off by default
    (`highlight.react_rule = overflow`), measured on a glinting subject.
  - Engine: where the companion's own colour is pinned at a switched site, do not take it; rebuild that
    colour from the unpinned colours of the same site and the hue of the nearest site where no colour
    pins (or at least name the share of such sites in the Checks row: "highlights still clipped in the
    shortest rung at N sites; colour there is not true"). Behind `STREHL_HIGHLIGHT_PINNED_HUE`, off.
- Expected gain: the violet patch gone where one further rung brings green under the pin (shown by the
  owner's own 2026-12-06 ladder, which has no patch there: lane qh-atlas's review measured green above
  red and blue across it). The engine-only arm is UNVERIFIED.
- Cost and risks: a reactive rung costs one short group (4 x T + 3.1 s, about 3.2 s at 1/60 s) on the
  planes that pin; the engine arm invents a hue where nothing measured it (bounded to sites the
  companion pins).
- Control: the same spot in the 1/125 s rung pins nothing and the master made with it has no patch; red
  and blue at the spot are under the pin in the 1/15 s rung, so the patch is not a ratio error.
- Known ground: qh-atlas-06 and its review (cause narrowed to clipping, RAW values not read); survey
  N16's reaction (built, once a plane, two stops). New: the per-colour RAW values, the 2.5-stop
  overflow, and that a two-stop reaction would not have been enough here.
- Confidence: high for the mechanism at this spot; medium that the overflow rule is the right capture
  fix (one subject).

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

## Second pass: rig night 11 (05:15 onward)

Inputs: `C:\strehl-scratch\impl\rig\caps\night11\` (read-only), the rig lane's record, lane qh-atlas's
fresh renders (read-only) and the review of qh-compute's repeat-set check, built on rather than
repeated. Every script below restores one RAW at a time into scratch and deletes it.

### The repeat set `C`: noise, placement, slips and fall-backs

- **Noise against the model, across groups (like quantities). MEASURED.** Same member of consecutive
  groups, `python noisemodel.py` ([qh-raw/noisemodel-night11-C.txt](qh-raw/noisemodel-night11-C.txt);
  planted pairs read 0.994 to 1.004). 8 s, 32 pairs: green 1.01 to 1.03 of the model from 100 DN up,
  1.09 to 1.18 under 50 DN (the 8 s readout's extra read noise, below); red 1.00 to 1.02; blue 0.94 to
  0.96. 1 s, 16 pairs: green 0.99 from 200 DN up, 0.88 to 0.93 under 100 DN, blue 0.79 to 0.91. The
  review's single-RAW figures (0.90 to 0.99 on flat tiles) agree. Across 16 groups and 9 minutes nothing
  beyond the model on flat tone; the review's excess on textured tiles is scene change between
  exposures, not sensor noise.
- **Why the members miss the grid: time, not the sensor's shift. MEASURED.** Member positions by the
  engine's own windows estimator (`strehl-cli pixel-shift --all-groups --json`, scratch `LOCALAPPDATA`
  and `STREHL_WARPMAP`, capture folder unchanged; logs `ps-*.log` in scratch, summary
  [qh-raw/lightmotion-C-8s.txt](qh-raw/lightmotion-C-8s.txt),
  [qh-raw/lightmotion-C-1s.txt](qh-raw/lightmotion-C-1s.txt)). Off-grid distance of members 2 to 4 from
  the nominal (0, -1), (1, -1), (1, 0) photosites: at 8 s (a group takes 35 s) median 0.27 photosite,
  0.04 to 0.93; at 1 s (7 s a group) median 0.13, and 0.01 to 0.22 in six of eight groups. The sensor
  can land within 0.1 photosite: the 1 s groups 1, 4 and 5 show it. What the 8 s groups add is the
  scene's movement over the longer group; at 1 s two groups (3 and 7) jumped 0.5 to 1.2 photosite,
  single events. So the off-grid placement is mostly motion during the group (the review's drift of 2.3
  to 3.4 px over 9.6 min is 0.14 to 0.20 px in 35 s, plus events), and the shorter the group the closer
  the members sit. ARGUED from MEASURED (two exposures, one night).
- **The whole-photosite "slips" are members that landed near half-way. MEASURED.** Groups 1, 12 and 16
  at 8 s: a member 0.58 to 0.93 photosite off its place, rounded to the wrong whole photosite (for
  example group 1's member 4 at (0.35, -0.14) against (1, 0)). Their light changed little (1.4 to 5.5
  %). They go with placement, not light.
- **The two one-shot fall-backs go with the light. MEASURED; cause ARGUED.** Groups 9 and 10 ("offsets
  unmeasurable", windows "fewer than five registered, and they disagree") are the two groups with the
  largest change of light inside them (members down 3.8 to 8.2 % and 5.0 to 12.0 % against member 1);
  their members sat only 0.12 to 0.29 photosite off the grid. That the two fall-backs are the top two of
  16 by light change has a chance of 1 in 120. Over all groups the rank correlation of light change with
  placement is +0.10 (placebo +0.00 +- 0.26), so light does not move members; it spoils their
  measurement. Read in the code: the group check's Lucas-Kanade fit (`strehl-core/src/pixel-shift.rs`,
  `normal`: `e = kk - c`) solves the shift with no gain term, so a member 10 % darker leaves a residual
  of about a tenth of the scene in every block, which the fit's attenuation estimate (`lx = 1 -
  grad_noise / gradient energy`) reads as noise and drives towards zero ("too little scene structure").
  The windows estimator fits gain beside the position, but its windows then disagree (the iterated
  estimator was planted at constant gain, by its notes). A plane folded as one shot, or rebuilt, carries
  1.04 to 3.3 times an assembled plane's noise there (P4's record). Fix (proposed, untested): divide
  member 2 to 4's block luma by the measured gain before the shift fit (the gain is already in the same
  sums, `a[5] / a[6]`), and plant a 10 % gain step in the windows estimator's sweep. Confidence medium:
  two events, one night.
- **The light's time series.** In entry 01 (amended): 3.2 % rms at 8 s, dips to -12 %, whole-frame, a
  slight colour shift with it.

### Darks early and warm (`D-early` 01:53, `D` 03:39 after the close-up stack)

`python darks2.py` ([qh-raw/darks2-night11.tsv](qh-raw/darks2-night11.tsv)), `python rtssites.py`.
MEASURED.

| Set | 8 s dark level R / G / B, DN | median per-site sd, DN | rms sd | sites >= 20 DN | >= 50 | >= 200 |
| --- | --- | --- | --- | --- | --- | --- |
| early (camera on 16 min) | 0.36 / 0.37 / 0.36 | 1.37 | 1.59 | 43 | 22 | 1 |
| warm (after the 45-minute close-up) | 0.34 / 0.33 / 0.37 | 1.47 | 1.66 | 1,800 | 34 | 1 |

- The dark level does not move with the camera's heat (0.20 to 0.44 DN at every time, early and warm).
- Every early hot site (>= 20 DN at 8 s) is hot when warm; warmth adds a population just over 20 DN
  (1,757 new sites, median excess 21.2, 90th percentile 24.2 DN; spread evenly over the sensor; 28 of
  1,800 also over 10 DN at 1 s). Per-site noise at 8 s rises 7 % (bulk) with heat.
- ISO 320 at 2.5 s, warm: rms sd 3.96 DN (bulk 3.14), 4,575 sites over 20 DN.
- **The single-pixel colour specks on the close-up's unkeyed ground are not these sites.** `python
  specks.py` on lane qh-atlas's fresh master `n11-decode8`
  ([qh-raw/specks-n11-warm8s-20dn-K40-150.txt](qh-raw/specks-n11-warm8s-20dn-K40-150.txt),
  [qh-raw/specks-n11-noisy.txt](qh-raw/specks-n11-noisy.txt)): specks found on the ground (40 % of the
  frame) as pixels 40 times the ground's robust noise over their 5 x 5 median (11,743 in all three
  colours; 2,805 at 150 times). Of the 768 warm hot sites (>= 20 DN) on the ground, 0.4 % have a speck
  within 4 px (placebo, the list shifted 40 to 90 px: 0.6 +- 0.4 %), 6.5 % within 12 px (placebo 4.6 +-
  1.1 %). The swinging sites of the same darks (per-site sd >= 8 DN: 19,822 on the ground; >= 12 DN:
  1,244) do no better (0.4 / 0.5 % within 3 px against 0.3 / 0.4 % placebo). The orientation crop
  (corner (9248, 0), 256 px, ground scaled up, hot sites circled) shows clusters and diagonal trails
  that miss the circles. So a dark map by shutter time would remove at most about 1 % of the specks:
  **not an opportunity** (negative). They match P2's description (single-frame hits and the fold
  electing noise on empty ground, drawn into trails as placement moves; ARGUED, not traced here), which
  the ground key hides. The engine has no hot-site handling on by default (`STREHL_DEFECT` off; VERIFIED
  by reading `merge_cmd.rs` 10140-10152).

### ISO: the second conversion gain and what it would buy (`E`)

`python ptc.py` on same-member pairs of the interleaved set
([qh-raw/ptc-night11-E.txt](qh-raw/ptc-night11-E.txt)), read noise from tonight's darks. MEASURED.

| ISO | gain DN/e- | read noise, e- (dark rms / bulk; or flat intercept) | full scale, e- | headroom against ISO 100 |
| --- | --- | --- | --- | --- |
| 100 | 0.410 | 3.27 / 2.78 (darks, 1 to 2.5 s) | 38,700 | 0 |
| 320 | 1.296 | 3.05 / 2.42 (darks, 2.5 s) | 12,200 | -1.66 stops |
| 400 | 1.641 | 1.22 (flat intercept) | 9,670 | -2.0 stops |
| 800 | 3.286 | 1.36 (flat intercept) | 4,830 | -3.0 stops |

- The gain is proportional to ISO throughout (1.296 / 0.410 = 3.16; 1.641 / 1.296 = 1.27); the read
  noise in electrons falls between ISO 320 and 400, from about 3 to about 1.3 e-. The step is there, as
  known.
- **What it would buy on the close-up: nothing visible.** The night-11 close-up at 8 s holds its
  subject's median green at 5,500 e- and the 10th percentile of its subject tiles at 3,300 e- (green),
  1,330 e- (red and blue) (`stackscan.py`, `out\n11-product`). At equal exposure time, ISO 400 against
  ISO 100 lowers the noise of a 1,330 e- tone by 0.3 % (sqrt(1,330 + 3.3^2) / sqrt(1,330 + 1.3^2)),
  0.005 stop; of a 100 e- tone by 4 %, 0.06 stop; it gains a tenth of a stop only under about 50 e-,
  which on this subject is the ground. It costs 2 stops at the top, which the ladder would have to
  carry. ISO 320 against 100 at 2.5 s: under 1.5 % in noise at 50 e-, and 1.66 stops lost. **Negative**
  (DERIVED from MEASURED); C1's reading ("read noise matters only for tones under about 50 electrons")
  stands.

### Ripple banding in short exposures (`F`), with a statistic that passes its controls

`python banding2.py` ([qh-raw/banding2-night11-F.tsv](qh-raw/banding2-night11-F.tsv)). Scene removed by
the mean of the 1/8 s frames of the same member; per green-lattice row over a fixed lit mask, a cubic
over rows removed, then the best sinusoid between 10 and 14.5 cycles per frame height (null: 20 to 30).
Controls, run first: a flat 1/8 s frame against the others reads 0.085 % (null 0.051); the same frame
with a planted 0.500 % band at 12.1 cycles reads **0.507 % at 12.22**. MEASURED, peak amplitude in % of
the level, 16 frames each:

| Shutter | Ripple periods (120 Hz) | Band, median (p10 to p90) | Frequency | Null |
| --- | --- | --- | --- | --- |
| 1/8 | 15 | 0.02 % (0.02 to 0.04): none | - | 0.02 % |
| 1/25 | 4.8 | 0.27 % (0.23 to 0.32) | 12.1 | 0.08 % |
| 1/30 | 4.0 | 0.32 % (0.29 to 0.36) | 12.1 | 0.10 % |
| 1/50 | 2.4 | 0.66 % (0.57 to 0.70) | 12.1 | 0.15 % |
| 1/60 | 2.0 | 0.35 % (0.29 to 0.46) | 12.1 | 0.18 % |
| 1/100 | 1.2 | 0.83 % (0.62 to 0.92) | 12.0 | 0.27 % |
| 1/125 | 0.96 | 0.63 % (0.46 to 0.74) | 10.1 | 0.32 % |
| 1/250 | 0.48 | 3.3 % (2.9 to 3.5) | 12.0 | 0.60 % |

- The line sits at 12.0 to 12.1 cycles per frame height (the readout in about 101 ms, as the photometric
  lane found). Nominal whole periods (1/30, 1/60) still band, as expected if the camera's times are 1/32
  and 1/64 s.
- **For the ladder:** tonight's rungs, 1.3 s and the reactive 1/8 s, carry no band (1/8 s: 0.02 %, at
  the null). A reaction two stops shorter than 1/8 s (1/30 s) would carry about 0.3 %, 1/60 s about 0.35
  %, 1/125 s about 0.6 %, 1/250 s 3 %. The hand-over takes a rung only at sites where the base clips
  (inside glints, at 0.75 to 0.9 of the pin), and its gate allows 3 %: a band under 1 % inside a glint
  core is not visible (ARGUED; not looked for in a picture). Under 1/125 s a rung's bands would matter.
  C5's rung rule (`rung_rule`, off) covers it; nothing new beyond the measured table.

### Blue near the top codes

`python linearity.py` ([qh-raw/linearity-s2555-p107.txt](qh-raw/linearity-s2555-p107.txt),
[qh-raw/linearity-s23060-p109.txt](qh-raw/linearity-s23060-p109.txt)). MEASURED. On the 2026-11-29
close-up (2.5 s base against its 1/60 s rung, plane 109) blue reads 0.998 (12,000 to 14,000), 1.000
(14,000 to 14,848), 0.997 (14,848 to 15,400) and 0.994 (15,400 to 15,871 DN above black) of its
mid-level ratio, with 61 to 101 blocks per bin; green 0.995 to 1.000 over the same bins. On the green
scarab ladder (0.4 s against 1/15 s, plane 107) blue reads 1.002 and 0.997 up to 14,000. **Blue is
linear within 0.6 % to the container maximum.** Negative.

### Red's focus behind green's on tonight's close-up

`python axialband.py` and `peakcheck.py` on all 64 planes of `product`
([qh-raw/axialband-n11-product.txt](qh-raw/axialband-n11-product.txt)); a table and a 3 x 3 field map
for lane qh-shadow are at `C:\strehl-scratch\impl\qh\qh-raw-axial-product.md`. Red +2.2 planes (+37 to
+39 units) behind green in all three bands by both estimators (filtered), blue +0.8 (+13 to +17); red
keeps 0.949 of its mid band at green's plane (p10 0.871). Added to entry 02's table. The lane's
estimator without its significance filter reads lower here (few textured tiles in range); the filtered
reading agrees with the port of the engine's.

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
- Second pass: `series.py`, `series_an.py`, `series-C-analysis.txt`, `lightmotion.py`,
  `lightmotion-C-*.txt`, `pixelshift-C-*.txt`, `noisemodel-night11-C.txt` (set C); `leveltransfer.py`,
  `leveltransfer-n11.txt`, `owner-pairs/` with `captions.txt` (entry 01); `patchraw.py`,
  `patch-s0650.tsv`, `patch-s2555.tsv`, `patch-raw-summary.txt` (entry 03); `darks2.py`,
  `darks2-night11.tsv`, `rtssites.py`, `rtssites-warm-8s.txt`, `specks.py`, `specks-*.txt` (darks and
  specks); `ptc.py`, `ptc-night11-E.txt` (ISO); `banding2.py`, `banding2-night11-F.tsv` (ripple);
  `linearity-s2555-p107.txt`, `linearity-s23060-p109.txt` (blue); `axialband-n11-product.txt`; the table
  for qh-shadow is `C:\strehl-scratch\impl\qh\qh-raw-axial-product.md`.

Kept outside git, in `C:\strehl-scratch\impl\qh-raw\`: `out\<stack>\` (per-frame CSV, per-tile energy
and level arrays, masks and `summary.json` for every scanned stack, about 230 MB), `axial\*.npz` (band
energies, about 90 MB), the scan logs, and the second pass's `p2\` (series CSVs, dark hot-site and
noisy-site lists, pixel-shift JSON). No restored RAW is left on disk. The codec tool built for the
reader (`target\`, 113 MB) is deleted at the end of the lane.
