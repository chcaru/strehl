# Lane c4-pair: is f/7.1 better than f/8 as a finished picture today (plan item C4, rig day 8)

Analysis lane, 2026-12-16 (evening, 18:14 to 19:10). Worktree `C:\strehl-scratch\impl\wt\c4-pair`, branch
`impl/c4-pair`, from main fc52adab2. Ledger row `frontier-impl-c4-pair-2026-12-16`. No product code changed. One
evidence tool changed: `crates/strehl-edit/examples/step-pair-develop.rs` gained a `baseline` mode (it prints a
master's display placement as the JSON its `export` mode takes; the other modes are unchanged). Scripts, results and
crops are in [c4-pair/](c4-pair/). **Reviewed:** [reviews/c4-pair.md](reviews/c4-pair.md) (`impl/review-c4-pair`
6c8ddd87e). Its eight corrections are applied in place below (struck text kept beside each, marked "(review N)");
the reviewed answer is in "After the review" at the end.

## The answer

- **No. As a finished picture today f/7.1 is not better than f/8: ~~it carries slightly less fine detail~~ it
  carries no more detail: about 4 % less in the mid band after restoration, the same in the fine band** (review 2).
  ~~At native size, as the product makes them, G2 (f/7.1) carries 0.913 [0.909, 0.917] of G1's (f/8) coherent
  detail in the mid band B2 and 0.952 in the fine band B3, against a null (G3, f/8 again) of 1.000 [0.996, 1.003]
  and 0.989. Through the other f/8 arm the same: 0.916 and 0.960.~~ **At native size, at equal brightness (as the
  product's own placement shows it), G2 carries 0.961 [0.956, 0.966] of G1's coherent detail in B2 and 1.001 in B3,
  against a null of 1.002 and 0.992; through the other f/8 arm 0.960 and 1.009. Without the level correction the
  measure reads 0.913, of which 0.952 is the exposure** (review 1). MEASURED.
- ~~The loss is there before the restoration (restoration off: B2 0.937, null 0.997), with the restoration made
  equal (B2 0.908, null 1.005), and in two adjacent planes alone (B2 0.929 to 0.967, null 0.984 to 1.022).~~ **At
  equal level: restoration off B2 0.985 (null 1.001); with G1's fit given 0.955 (null 1.006; not equal, G2's blend
  transfer is its own); in two adjacent planes 0.985 to 0.998 (null 0.991 to 0.998), and B3 there 0.987 to 1.034
  (null 0.958 to 0.971): no loss in the frames** (review 3). At the owner's
  Web size it shrinks to 1 to 3 % below the null. Nothing is visible at native size in my crops. MEASURED (numbers),
  ARGUED (the eye).
- **Noise could not be compared reliably.** Every noise measure I had reads the two f/8 captures 13 to 28 % apart
  (flat places) or 1.5 times apart in amplitude (the dark ground). On those measures f/7.1 reads 8 to 26 % less
  noisy than G1 and lower still than G3; I do not claim it (see "Noise").
- ~~This contradicts the calibration's sensor reading (f/7.1 1.16 to 1.80 times f/8's contrast from 0.27 to 0.33
  cycles/px). I did not find why.~~ **Partly explained: most of the lane's deficit is exposure, and single frames
  at best focus are equal at f/7.1 in the mid band (0.992, null 0.999) and about 5 % ahead in the fine band (1.045,
  null 0.987); that is the calibration's direction but not its size (16 to 80 %)** (review 6). The arms differ in
  ways I did not test (below, "What differs between the arms").

## Inputs

| What | Identity |
| --- | --- |
| Captures (read only; windows and cuts by hard link into scratch) | `C:\strehl-scratch\impl\rig\caps\day8\`: G1 f/8 `stack-1797456971587-91147`, G2 f/7.1 `stack-1797458847623-91147`, G3 f/8 `stack-1797460384426-91147`; band 24 175 to 24 415, step 8, 31 planes, 252 RAWs each ([rig-day8.md](rig-day8.md)) |
| Plans | identical except the exposure codes; the same subject outline (`plan.subject`, SHA-256 of its JSON `357cd8866236…` in all three) |
| The rig lane's masters (read only, hard-linked) | G1 `c0b7d317…`, G2 `f612ecb4…`, G3 `b941fa77…`: VERIFIED by SHA-256 against `rig-day8/render/renders.txt`; logs read "strehl 0.1.0-alpha.6 (desktop-273690463d57a228)", seeded with the owner's store copy, every render setting at its default |
| This lane's renders | `C:\strehl-scratch\impl\integration\c16\package\strehl-cli.exe`, SHA-256 `1c788863…f94f` (the same as step-pair's), same build line; [render.py](c4-pair/scripts/render.py) |
| Reproduction | my G1 render with the rig lane's seed store, the memory switches and a scratch LOCALAPPDATA gave `c0b7d317…`, the rig lane's G1 master, byte for byte. VERIFIED |
| Development | the owner's weevil look as lane step-pair kept it (`step-pair/results/look-fitted-on-F1.json`), its spatial look fitted again on G1's master ([look-fitted-on-G1.json](c4-pair/results/look-fitted-on-G1.json)), G1's display placement ([baseline-G1.json](c4-pair/results/baseline-G1.json)) for every arm unless "own" |
| Tools built | `step-pair-develop` (release, `--locked`, 78 "Compiling" lines) and `strehl-raw-archive` (release, `--locked`) in this worktree; logs in [results/](c4-pair/results/) |

### The restoration each render used (the product's own fit, from the logs)

| Arm | Usable tiles | Cutoffs R/G/B | Target | Designed rise |
| --- | --- | --- | --- | --- |
| G1 | 29 | 0.621 / 0.696 / 0.801 | 0.64 px | x1.62 |
| G2 | 32 | 0.685 / 0.768 / 0.884 | 0.58 px | x1.67 |
| G3 | 32 | 0.674 / 0.756 / 0.870 | 0.60 px | x1.64 |

Clip level: each fit judged at the fused exposures' ceiling ("near clipping = over 0.8 of a fused exposure's
ceiling" in all three logs). The two f/8 captures' fitted green cutoffs differ by 8.6 % (0.696 against 0.756): the fit
alone moves as much between repeats as the f-number should move it (8 / 7.1 = 1.127).

## RAW levels first (MEASURED)

[levels.py](c4-pair/scripts/levels.py): member 1 of every group restored and decoded (rawpy), green sites, 64 x 64
blocks well exposed and unclipped in all arms, median block ratio per plane. [levels.log](c4-pair/results/levels.log).

| Ratio (median over planes; range) | Base groups (31 planes) | 0.5 s / 0.4 s groups (16) | 1/40 s / 1/50 s groups (16) |
| --- | --- | --- | --- |
| G2 / G1 | 0.953 (0.923 to 0.993) | 0.954 | 0.954 |
| G3 / G1 | 1.003 (0.924 to 1.032) | 1.003 | 1.001 |

- G2 received **4.7 % less light than G1**, the same in every tier: at the edge of "equal within a few per cent".
  The shutter and f-number ratio predicts 0.8 x (8 / 7.1)^2 = 1.016 (DERIVED), so G2 is 6 % under what the settings
  promise. Small for shot noise (about 2.4 % in signal-to-noise). The product's own display
  placement makes up the level: G2's white is placed at 1.0229 against G1's 1.0695 (logs).
- G3 against G1 is level overall; G3's first plane reads 7.6 % under G1's (lamp lit 15.8 min at G3's first exposure,
  31.0 min at G1's). Lamp: G1 31 to 45 min, G2 0.6 to 12.6 min, G3 16 to 30 min over the base groups.

## Memory switches (the first render task; MEASURED)

On G1's planes 1 to 16 with their groups (128 RAWs, product settings, the rig lane's seed store), one run each:

| Render | Master | Available at start | Lowest available | Peak private |
| --- | --- | --- | --- | --- |
| defaults | `dd376dff6934a077…` | 33.3 GB | 13.5 GB | 34.0 GB |
| `STREHL_DECODE_THREADS=4 STREHL_READ_AHEAD_MB=1024 STREHL_PYRAMID_WORKERS=2` | `dd376dff6934a077…` | 34.1 GB | 21.0 GB | 28.6 GB |

Byte-identical (`results/memsw.txt`). Commands: `python -I scripts/render.py G1w16-def <cli> <arm> STORE_IN=… CHOICES_IN=…`
and the same with `MEMSW=1` (through [batch.py](c4-pair/scripts/batch.py) and [queue1.txt](c4-pair/scripts/queue1.txt)).
Every later render used the switches. On the root's ruling (18:2x) full renders with the switches could start at
33 GB; the first full render (G1-rep) kept 19.2 GB at its lowest (peak private 29.4 GB), so the 33 GB floor stood
for the rest (`results/fullfloor.txt`). No timings were taken.

## Renders (all MEASURED; GPU fold; every input folder's listing unchanged)

| Render | RAWs | Settings beyond the product's | Start / lowest available (GB) | Peak private (GB) | Master |
| --- | --- | --- | --- | --- | --- |
| G1-rep | 252 | switches, seed store | 34.5 / 19.2 | 29.4 | `c0b7d317…` (= rig) |
| G1-off, G2-off, G3-off | 252 | `STREHL_OPTICAL_RESTORE=off` | 34.0-33.6 / 22.0-22.6 | 29.1-29.2 | `8785e757…`, `6bf9b3b8…`, `1eae8200…` |
| G2-fitG1, G3-fitG1 | 252 | G1's cutoffs and target given | 33.7, 34.0 / 18.6, 17.8 | 29.6 | `cdf3d60e…`, `bb010c43…` |
| G1-fitG2 | 252 | G2's cutoffs and target given | 33.5 / 19.9 | 29.4 | `09fee265…` |
| G1base-off, G2base-off, G3base-off | 124 | base groups only, restoration off | 33.9-33.2 / 26.1-27.6 | 20.8-21.2 | `3bcd5385…`, `0461fd3b…`, `73fe24df…` |
| G1k2 | 192 | G1 thinned to step 16 (planes 1, 3, ..., 31 with their groups) | 34.6 / 19.3 | 31.8 | `55818103…` |
| G1k2base-off | 64 | the same, base only, restoration off | 34.1 / 27.4 | 20.8 | `c5116c6f…` |
| G1p, G2p, G3p at planes 10-11, 16-17, 22-23 | 8 each | two adjacent planes, base only, restoration off | 33.5-34.6 / 28.6-30.1 | 17.7-18.1 | [renders.txt](c4-pair/results/renders.txt) |

Full hashes, flags and idle readings in [renders.txt](c4-pair/results/renders.txt); the restoration lines in
[render-restoration-lines.txt](c4-pair/results/render-restoration-lines.txt). Every render started with the owner
away (idle 28 598 to 29 480 s, Wow not running), no quiet flag, one at a time under `gpu.lock`, an empty private
cache (seeded with the rig lane's store copy where named) and a scratch LOCALAPPDATA. **Departure from the brief:**
`STREHL_WARPMAP` was not set. In `stack` it names an existing sidecar to LOAD (`merge_cmd.rs`,
`alignment_for_observed`), so a fresh path would fail; the private cache isolates the solve instead, as in step-pair.
Two refusals at 18:16 (available 32.7 and 32.4 GB, under 33) ran nothing.

## Method, with every choice

All in [c4an.py](c4-pair/scripts/c4an.py) and [c4rep.py](c4-pair/scripts/c4rep.py); placement and spectra are lane
step-pair's `an.py`, copied unchanged.

- **Tiles, fixed on G1's master before any pair was read:** 64 px Hann tiles on a 32 px grid; focus from G1's depth
  map at least 48 units inside the band (24 223 to 24 367); B2 power over 100 x the level-dependent floor; at least
  75 % above the look's dark key. 1 767 detail tiles (588 / 590 / 589 by brightness third of their brightest
  sample), 97 glint tiles (the brightest 5 %); flat tiles for noise (B2 under 3 x floor, subject, visible; 1 247 per
  level third, all out of the band's focus) and 5 368 ground tiles. [select.json](c4-pair/results/select.json).
- **Placement:** an.py's affine field, local field and per-tile refinement. Affine residual about 1 px between
  captures (the stands differ), local scatter 0.12 to 0.23 px, refinement p90 0.18 to 0.30 px (pair JSONs in
  [results/pairs/](c4-pair/results/pairs/)): G2 on G1 0.128 px scatter, G3 on G1 0.178, G2 on G3 0.231, **and
  inside tiles too (quadrant scatter 0.107 against 0.129 px); misregistration does not explain G2's reading**
  (review 8).
- **The detail measure, coherent gain through a probe:** g(X : Y | Z) = Re sum C(Z, X) / Re sum C(Z, Y) over a band,
  per tile, with Z an independent third capture. Its expected value is the ratio of X's and Y's transfer of the
  scene; the noise of all three averages out of C. Read as the median of per-tile ratios with a 5 to 95 % block
  bootstrap (512 px blocks, 400 draws). With three captures every arm is read through another: f/7.1 over f/8
  through the repeat, the null (repeat over f/8) through f/7.1, and f/7.1 over the repeat through f/8.
  **Fooled UP** by any gain on X (sharpening, a stronger restoration); **fooled DOWN** by X's misplacement on Z and
  by detail Z does not carry. Bands in cycles per master px: B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.41.
- **Noise:** B3 and B4 (0.41-0.50) power on flat and ground tiles, each arm's own. **Fooled UP** by structure left in
  "flat" tiles; flat tiles here lie on the soft, out-of-focus parts of the weevil, whose blur changes with the
  aperture, so this measure can move with the f-number itself. Also a coherent fraction on the detail tiles:
  S_X = C(X, Y) C(X, Z) / C(Y, Z), the share of X's power the other two carry. Fooled DOWN for an arm that
  differs from the other two for any reason.
- **Detail at equal noise:** Q = g^2 x N_Y / N_X per band, N from each arm's flat-tile noise against level. A linear
  filter cannot move Q (control below).

## Controls first (MEASURED; [reports.log](c4-pair/results/reports.log))

| Input | Expected | g B2 | g B3 | Q B2 | Noise flat-mid B3 |
| --- | --- | --- | --- | --- | --- |
| G1 blurred 0.2 px (Fourier Gaussian) | g at the Gaussian's transfer; Q 1 | 0.969 | 0.915 | 0.995 | 0.82 |
| G1 blurred 0.3 px | the same | 0.932 | 0.818 | 0.998 | 0.66 |
| G1 + white noise (sd 0.00088, B3 power of flat-mid doubled) | g 1; Q down; noise up | 1.000 | 1.000 | 0.558 | 1.95 |
| G2 sharpened (unsharp mask r 2.0 px, amount 0.06) toward G1's band energy | g up; Q unchanged | 0.964 (G2 0.913) | 1.009 (0.952) | 1.095 (G2 1.094) | 0.82 (G2 0.74) |
| G1 thinned to step 16, as the product renders it | a loss, if step 16 costs here | 1.014 | 1.004 | 1.019 | 0.97 |
| the same, base only, restoration off | the same | 0.994 | 0.988 | 0.953 | 1.01 |

- g sees a loss of the size reported: the 0.3 px blur reads 0.932 in B2, less than f/7.1's deficit (0.913). **g is
  linear in level (planted x0.953 reads 0.953) and reads a 0.3 px sub-tile misregistration as 1.5 to 2.4 % of B2;
  at equal level f/7.1's deficit (0.961) is about that of a 0.2 px blur (0.969)** (review 5; the plants are
  repeated by this lane in "After the review"). Q is
  blind to blur and to sharpening (0.995 to 1.001; the unsharp mask leaves G2's Q as it was) and sees added noise
  (0.558). The noise measure sees doubled noise (1.95).
- **The planned "known bad" arm was not bad:** step 16 against step 8 costs 0.6 % of B2 with the restoration off,
  and as installed its own restoration (target 0.65 px, cutoff 0.648) puts it 1.4 % above G1. The depth of field
  here (57.5 units by the calibration) is far deeper than 16. So no coarser-step plant of the size reported exists
  on this band; the blur plants stand in.
- The unsharp mask search ended at its grid's edge (radius 2.0 px) and could not match B2 and B3 at once (wanted
  power x1.18 / x1.06, got x1.12 / x1.12; [rigG2-usm-fit.json](c4-pair/results/rigG2-usm-fit.json)). Its rows
  read through G2 as probe share G2's noise and are not used.

## Results

### 1. The null (G3 against G1, both f/8)

- Detail: g B2 1.000 [0.996, 1.003], B3 0.989 as installed; restoration off 0.997 and 0.971; with G1's fit given to
  G3 1.005 and 0.983. Its 10th percentile 0.903 (B2). Web size 1.013. MEASURED.
- Limits: a fresh hold after 13 minutes of furnace (G1: a fresh hold), stand 2 against G1's, lamp 16 to 30 minutes
  against 31 to 45, the camera powered 24 s before G3's Start against 932 s for G1. Focus offset between the depth
  maps: G3 -0.4 units median (6.6 early in the band), G2 +1.4 ([depth-offset.json](c4-pair/results/depth-offset.json)).
- Noise: G3 reads 1.13 to 1.28 times G1's on flat tiles and 2.8 times in ground B3 power (pixel-difference sd
  0.000040 against 0.000027). So **the null for noise is 13 to 28 %**, larger than any noise difference read below.

### 2. Finished pictures as the product makes them (each capture's own fit; native size)

| Detail tiles, median [5-95 %] | B1 | B2 | B3 | B2 10th pct |
| --- | --- | --- | --- | --- |
| f/7.1 over f/8, through the repeat | 0.937 | 0.913 [0.909, 0.917] | 0.952 | 0.813 |
| null: repeat over f/8, through f/7.1 | 1.012 | 1.000 [0.996, 1.003] | 0.989 | 0.903 |
| f/7.1 over the repeat, through f/8 | 0.927 | 0.916 [0.911, 0.919] | 0.960 | 0.839 |

By brightness third f/7.1 over f/8 reads 0.914 (dim), 0.914 (middle) and 0.910 (bright); glint tiles 0.913
[0.889, 0.939] B2 and 0.914 B3 (null 1.013, 0.989). MEASURED ([report-rig.json](c4-pair/results/report-rig.json)).

On the developed full-size pictures (one transform), the median B2 power of detail tiles: G2 0.912, G3 1.008 of G1's
(**a power ratio: G2's 4.7 % lower level accounts for it, 0.952^2 = 0.906**, review 7);
with each picture's own placement (the product's) G2 0.944 ([fullnoise json](c4-pair/results/fullnoise-rigG1-rigG2-rigG3-rigG2-own-rigG3-own.json)).

### 3. Restoration off: the optics and the fold alone

| Restoration off, detail tiles | B2 | B3 | B2 10th pct |
| --- | --- | --- | --- |
| whole captures: f/7.1 over f/8 / null / f/7.1 over repeat | 0.937 / 0.997 / 0.941 | 0.956 / 0.971 / 0.978 | 0.839 / 0.906 / 0.868 |
| base groups only: the same three | 0.942 / 1.000 / 0.942 | 0.956 / 0.970 / 0.986 | 0.888 / 0.946 / 0.899 |
| two adjacent planes, tiles within 12 units of them: f/7.1 over f/8 / null | 0.929, 0.934, 0.967 / 0.984, 1.007, 1.022 | 0.925, 0.967, 0.983 / 0.958, 0.970, 0.990 | |

The two-plane rows are planes 10-11 (232 tiles), 16-17 (256) and 22-23 (467): f/7.1 over the repeat 0.943, 0.929,
0.947. MEASURED ([report-off.json](c4-pair/results/report-off.json), [report-baseoff.json](c4-pair/results/report-baseoff.json),
[sensor.json](c4-pair/results/sensor.json)). ~~So f/7.1's frames carry about 5 to 7 % less B2 than f/8's even inside
one focus slice; the restoration then widens it to about 9 %.~~ **Inside one focus slice f/7.1's frames carry the
same B2 as f/8's within 1 % at equal level; the whole fold leaves 1.5 %, and the restoration, which read G2 as
sharper and gave it 2.3 % less gain, widens it to about 4 %** (review 4). All numbers in this table are without the
level correction.

### 4. Detail at equal noise

- **The restoration made equal** (G1's cutoffs and target given to G2 and G3): f/7.1 over f/8 B2 0.908 [0.904,
  0.912], B3 0.917; null 1.005, 0.983. The other way (G2's fit given to G1): G1 moves by +0.6 % in B2 and +3.9 % in
  B3, and G2 as made over that G1 reads 0.908 and 0.917. As before, a given fit leaves the blend transfer and Wiener
  noise per capture (step-pair review, section 1). MEASURED, without the level correction; at equal level 0.955
  (null 1.006), and not equal: G2's blend transfer stayed its own (0.92 against 0.89), so its gain stayed lower
  (review, section 6).
- **The unsharp-mask control, turned round** (f/7.1 is the one with less band energy here): G2 sharpened until it
  carries 0.964 of G1's B2 and 1.009 of its B3 has flat-tile noise 0.82 to 1.01 of G1's. So the sharpened f/7.1
  picture is not noisier than f/8 on that measure; but the measure's null is 13 to 28 %, so I cannot say it is
  quieter either. MEASURED / not decidable.
- **Q** (g^2 x noise ratio): f/7.1 over f/8 1.094 [1.069, 1.112] in B2; null 0.855; f/7.1 over the repeat 1.279.
  The null's 15 % departure from 1 comes from the noise term, so Q is not usable at this precision. MEASURED, not
  relied on.
- **Coherent fraction on the detail tiles (S / P, B2):** G1 0.986, G2 0.931, G3 0.947 as installed; restoration off
  0.998, 0.928, 0.945. G2 carries the largest share the other two do not. MEASURED; fooled down for whichever arm
  differs most, so it does not separate noise from a real difference.

### 5. Depth coverage at f/7.1 and the tail

- Thinner depth of field per plane with step 8 should show as a dip midway between G2's own planes. By the distance
  of a tile's surface to G2's nearest plane (its own depth map; 0 to 1/8, 1/8 to 1/4, 1/4 to 3/8 and 3/8 to 1/2
  of a step): B2 0.913, 0.915, 0.914, 0.911
  (null by G3's own map 1.003, 0.996, 0.996, 1.002). Flat: no sign of a depth-coverage loss. MEASURED; the depth
  map's fractional index is the limit (not checked against a plant).
- The tail: 10th percentile of g B2 0.813 against the null's 0.903; bright third 0.754 against 0.891; 1st percentile
  0.441 against 0.569 ([report-rig.json](c4-pair/results/report-rig.json)). The tail moves with the median (p10 / median 0.89 against
  0.90) except in the bright third (0.83 against 0.89): bright places lose a little more.
- By the third of the band (when in the run the plane was shot): f/7.1 over f/8 0.902, 0.902, 0.927 against the
  null's 0.990, 0.989, 1.010: about 9 points below the null in every third. Not a drift along G2's run.

### 6. Highlights and glints (MEASURED; [highlights.json](c4-pair/results/highlights.json))

| | G1 f/8 | G2 f/7.1 | G3 f/8 |
| --- | --- | --- | --- |
| Share of the band's tiles over the look's white (linear) | 0.312 % | 0.249 % | 0.312 % |
| Glint cores in the band (over 4 x white, connected) / samples | 126 / 676 | 111 / 616 | 125 / 693 |
| Core colour, median R/G, B/G (linear, after the colour matrix) | -0.127, 0.489 | -0.138, 0.448 | -0.135, 0.476 |
| Full-size export, subject samples with a channel at 65535 | 0.032 % | 0.024 % | 0.032 % |
| Samples with all three channels clipped | 0 | 0 | 0 |

G2's 20 % smaller over-white area and fewer cores fit its 4.7 % lower light (not tested further). Core colour: B/G
0.448 against 0.476 to 0.489 (slightly less blue); nothing at native size I could point to.

### 7. Web size (the owner's preset, 2 546 px; [web-one.json](c4-pair/results/web-one.json), [web-own.json](c4-pair/results/web-own.json))

| 100 Web detail tiles, median g | B1 | B2 | B3 |
| --- | --- | --- | --- |
| f/7.1 over f/8, one transform (G1's placement) | 0.981 | 0.979 | 0.963 |
| the same, each picture's own placement (as made) | 1.004 | 0.997 | 0.982 |
| null, one transform / own | 1.007 / 1.005 | 1.013 / 1.012 | 1.009 / 1.009 |
| f/7.1 over the repeat, one transform / own | 0.972 / 0.994 | 0.962 / 0.982 | 0.948 / 0.968 |

At Web size f/7.1 is 1.5 to 3.5 % under the null in B2; with the product's own placement (which lifts G2's level by
4.6 %) 1.5 %. No gain left at Web size.

### 8. What the eye sees (ARGUED)

One display transform for all panels: the product's SDR export, the weevil look fitted on G1, G1's display
placement, 16-bit codes / 257. Strips G1 | G2 | G3, 384 px native, labels burnt in, origins in
[crops.json](c4-pair/crops/crops.json); 3x enlargements of the central 128 px as an aid only. Places by rule
([c4crops.py](c4-pair/scripts/c4crops.py)): the most detailed tile, the brightest glint, the worst and best tiles by
g B2 where the null lies in 0.9 to 1.1 (worst 0.399, null 0.946; best 1.497, null 0.991), and night 7's two fixed
windows.

- **Night 7's windows land on the same features, shifted about 4 px down:** correlation of my G1 crop with
  step-pair's F1 panel 0.986 (texture) and 0.907 (glint) at offsets (4, -2) and (4, 0) px. VERIFIED
  ([night7-windows.json](c4-pair/results/night7-windows.json)).
- At native size the three panels look alike to me at every place; G2 is a shade darker (its 4.7 % lower light
  under G1's placement). At 3x, at the worst place, one small orange glint is doubled in G2 and single in G1 and
  G3; scale edges look the same.

For the owner (three):
- [worst-full-x7632-y3344-384px.png](c4-pair/crops/worst-full-x7632-y3344-384px.png) (and its
  [3x aid](c4-pair/crops/worst-zoom3x-x7760-y3472-128px.png))
- [texture-full-x6160-y3920-384px.png](c4-pair/crops/texture-full-x6160-y3920-384px.png)
- [n7-texture-full-x7952-y3408-384px.png](c4-pair/crops/n7-texture-full-x7952-y3408-384px.png)

## What differs between the arms (facts, not tested as causes)

- Light: G2 4.7 % under G1, 6 % under what the shutter and f-number promise.
- Lamp minutes at the first exposure: G1 31.0, G2 0.6 (lit 10 s before the warm-up ended), G3 15.8.
- Camera: G1 on 932 s at Start; G2 powered 73 s before Start and warmed 12.3 min; G3 24 s and 13.2 min.
- Heating: G2 44 min after the last furnace run, G1 and G3 15 min after.
- Restoration fits: G2's cutoffs 10 % above G1's, but G3's (f/8) are 8.6 % above G1's too.
- Placement: G2 places on G1 better than G3 does (scatter 0.128 against 0.178 px).
~~Any of these, or the lens at f/7.1 with the 2x converter, could explain why f/7.1's frames are not sharper.~~ The
review's single RAW frames show f/7.1's frames are not less sharp (mid band equal, fine band about 5 % ahead); the
first difference, the light, was the main part of the reading. The others were not tested. The calibration's f/7.1 reading came from another time and its own method; it was not repeated here.

## What one subject, one band and these captures cannot show

- One weevil, one band of 241 units in the near part of the subject, crossed polarisers, few glints, ISO 100.
- One f/7.1 capture: there is no second f/7.1 capture, so its own capture-to-capture spread is unknown; one f/8
  repeat gives the null.
- No noise comparison worth the name: spatial measures on this subject move 13 to 28 % between two f/8 captures.
  A temporal noise measure (two renders of disjoint frames) was not built.
- The two-plane renders are nearest to "the sensor" but are still four-shot assemblies with the fold over two planes.
- HDR renditions; other looks; prints.

## Isolation and machine

- Every render: inputs unchanged by listing (23 of 23 "input-unchanged True"); outputs, caches and LOCALAPPDATA in
  `C:\strehl-scratch\impl\c4-pair\`; nothing read or written in the owner's Strehl folders or the installed program
  folder. Arms are hard links. No desktop or receiver started; the rig, the Pi and port 8789 untouched.
- Builds: `cargo build --locked --release -p strehl-raw-codec --bin strehl-raw-archive` and `-p strehl-edit
  --example step-pair-develop`, `CARGO_BUILD_JOBS=4`, `CARGO_INCREMENTAL=0`, exit 0 each. For the changed example:
  `cargo fmt -p strehl-edit -- --check` exit 0; `cargo clippy --locked -p strehl-edit --example step-pair-develop
  --no-deps -- -D warnings` exit 0 ("Checking strehl-edit"; `results/clippy.log`).
- The GPU lock was taken for each render and released. No timings.

## Scratch kept for the review (rule 58)

`C:\strehl-scratch\impl\c4-pair\` (about 20 GB of real files; the arms are hard links): every master and log under
`render\`, the developed pictures under `dev\`, the selection and every pair under `an\`, the arms under `arms\`.
The sRGB `result.tiff` of my renders and the planted arrays were deleted (rebuilt by `c4an.py plants rigG1` and the
`usm` command). Reproduce: [queue1.txt](c4-pair/scripts/queue1.txt), [queue2.txt](c4-pair/scripts/queue2.txt) through
`batch.py`; [pairs-all.sh](c4-pair/scripts/pairs-all.sh); `c4rep.py`, `sensor.py`, `dev.py`, `c4crops.py` as in
[reports.log](c4-pair/results/reports.log) and [reports-2.log](c4-pair/results/reports-2.log).

## Files

- [scripts/](c4-pair/scripts/): `arm8.py` (windows, cuts and thinning of a product capture by hard link),
  `render.py` (the root's rules, watchdog, owner-back stop), `batch.py`, `queue1.txt`, `queue2.txt`, `levels.py`,
  `an.py` (step-pair's, unchanged), `c4an.py`, `c4rep.py`, `sensor.py`, `depthoff.py`, `dev.py`, `c4crops.py`,
  `pairs-all.sh`.
- [results/](c4-pair/results/): reports, levels, renders, memory, highlights, Web, depth offsets, selection, pair
  JSONs, the look and placement, build logs.
- [crops/](c4-pair/crops/): six native strips, six Web strips, six 3x aids, `crops.json`.

## After the review

Review: [reviews/c4-pair.md](reviews/c4-pair.md), `impl/review-c4-pair` 6c8ddd87e. It reproduced this record's rig and
restoration-off reports exactly with these scripts, and the headline with its own code (0.914, null 1.002), then
found that g is linear in the picture's level and that G2 received 4.7 % less light.

**The reviewed answer.** f/7.1 gave no gain over f/8 on this weevil and band. At equal brightness (what the
product's own display placement shows) the finished f/7.1 picture holds about 4 % less mid-band detail (B2 0.961
[0.956, 0.966], null 1.002) and the same fine detail (B3 1.001, null 0.992); invisible at native and Web size. The
frames are not less sharp: single RAW frames at best focus read B2 0.992 (null 0.999) and B3 1.045 (null 0.987). The
4 % comes from the fold (about 1.5 %) and from a restoration fit that read G2 as sharper and gave it less gain
(about 2.5 %), inside what two captures at one aperture can differ by. f/8 stays the default; this is not an
aperture effect established on one f/7.1 capture.

**The eight corrections, all applied in place above** (struck text kept beside each, marked "(review N)"): 1 the
headline at equal level, 0.961 and 1.001; 2 "no more detail", not "less fine detail"; 3 restoration off, the given
fit and the two planes at equal level; 4 the focus-slice sentence; 5 g is linear in level and reads sub-tile
misregistration; 6 the calibration contradiction partly explained; 7 the full-size power ratio is the level; 8
misregistration inside tiles favours G2. I dispute none of them.

**My own checks of the corrections (MEASURED, from kept files, no render;** [plants2.py](c4-pair/scripts/plants2.py),
[reports-3.log](c4-pair/results/reports-3.log)**):**

| Plant on G1's master, through G3 / through G2 | g B2 | g B3 |
| --- | --- | --- |
| level x 0.953 | 0.953 / 0.953 | 0.953 / 0.953 |
| uniform shift 0.3 px total, cubic resampling (the resampler alone) | 0.996 / 0.997 | 0.963 / 0.961 |
| smooth random warp 0.3 px rms per component, correlation 8 px, the same resampler | 0.961 / 0.964 | 0.876 / 0.877 |

- The level plant confirms the review's finding 1 exactly. My warp (0.3 px rms per component, 0.42 px in total) is
  at least as large as the review's "0.3 px rms" and costs 3.5 % of B2 beyond the resampler; the real pairs' within-tile scatter is a third
  of it and smaller for G2 than for G3 (review, section 1), so it cannot favour G3.
- **Level correction by a second route.** The review divides each tile's g by its own level ratio from the
  masters. Dividing instead by the RAW level ratios this record measured (G2 / G1 0.953, G3 / G1 1.003, whole run;
  per plane for the two-plane renders, [levels.json](c4-pair/results/levels.json)) gives: as made B2 0.958, null
  0.997, B3 0.999, null 0.986; restoration off B2 0.983, null 0.994; two planes 10-11, 16-17, 22-23: B2 0.992,
  0.997, 0.983 against null 1.000, 0.992, 0.991. DERIVED from MEASURED. The same as the review's within 0.006.
- **Where I add a word, not disagree:** the noise section stands as it was: undecided, because every spatial
  noise measure reads the two f/8 captures 13 to 28 % apart; the review did not re-measure noise in the pictures.
  The light shortfall (6 % under what the settings promise) remains unexplained; the review's lamp log (177.3 W
  against 178.6 W) rules out the lamp's draw as its cause.
- The crops for the owner still stand as places, but under G1's placement G2 is a shade darker; the review's
  `level` strips (each panel at its own level) are the fairer view for the eye
  ([reviews/c4-pair/crops/](reviews/c4-pair/crops/)).

**What would settle it** (the review's section 8, which I share): one session with the lamp lit 30 minutes first,
f/8, f/7.1, f/7.1, f/8, the f/7.1 RAW level matched within 1 % before the run, restoration-off pictures and single
frames read first.
