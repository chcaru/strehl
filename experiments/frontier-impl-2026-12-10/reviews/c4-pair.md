# Review of lane c4-pair: is f/7.1 better than f/8 as a finished picture today?

Independent review of [c4-pair.md](../c4-pair.md) at 52df8704c (plan item C4; rig day 8's G1 f/8, G2 f/7.1, G3
f/8, [rig-day8.md](../rig-day8.md)). Worktree `C:\strehl-scratch\impl\wt\review-c4-pair`, branch
`impl/review-c4-pair`. No product code changed, no build, no render. Scripts, results and crops in
[c4-pair/](c4-pair/). Every number below rests on the lane's kept masters and pairs (read only, in
`C:\strehl-scratch\impl\c4-pair\`) or on the captures' RAWs (read only), as said in each place.

## Verdict: what may be said to the owner

- **Keep f/8. f/7.1 is not better today, but the lane's loss is about twice the real one, and its cause is
  not the lens.** About half of the lane's 9 % is light: G2 received 4.7 % less light than G1, and the
  lane's measure g is linear in the picture's level, so it reads that as lost detail. The product's own
  display placement lifts G2 back to the same brightness. MEASURED.
- **At equal brightness, as the product makes it**, the f/7.1 picture carries about **4 % less mid-band
  detail** (B2 0.961 [0.956, 0.966] through G3; 0.960 against G3 through G1; null 1.002) and **the same fine
  detail** (B3 1.001 and 1.009; null 0.992). Not visible at native size; at Web size 1.5 % (the lane's own
  "own placement" row). MEASURED.
- **The f/7.1 frames are not less sharp.** In two adjacent planes the level-corrected mid band is equal to
  the null within 1 % and the fine band reads 2 to 8 % above it; single RAW frames at best focus agree (B2
  0.992, null 0.999; B3 1.045, null 0.987; section 3). The 4 % arises in the fold (about 1.5 %,
  restoration off) and in the restoration (about 2.5 %:
  its per-capture fit read G2's system as sharper than G1's and gave it less gain). MEASURED / DERIVED.
- **Not established as an aperture effect.** One f/7.1 capture and one f/8 repeat. Step-pair's review found
  the restoration moving B2 by up to 9 % between two captures given the same fit; 4 % is inside that. Say to
  the owner: "f/7.1 gave no gain; at equal brightness it was a few per cent softer in the mid band after
  restoration, which is within what two captures at the same aperture can differ by. f/8 stays."

## What I ran

All in [c4-pair/scripts/](c4-pair/scripts/); results in [c4-pair/results/](c4-pair/results/). Commands with
`python -I` from the scripts folder; exit 0 for each.

- **Reproduction with the lane's own scripts** (`c4rep.py`, `c4an.py`, `an.py` copied unchanged; reports
  written to my results): `c4rep.py rig rigG1 rigG2 rigG3` and `c4rep.py off G1-off G2-off G3-off`. Both
  JSON reports are identical to the lane's (`a == b` True; `results/lane-repro-*.log`): B2 0.913 [0.909,
  0.917], null 1.000 [0.996, 1.003]; restoration off 0.937, null 0.997. VERIFIED.
- **Reproduction by my own code** (`rv.py mine`): my own affine (512 px skimage phase correlation, least
  squares), my own per-tile registration (skimage `phase_cross_correlation`, 96 px window, upsample 50), my
  own spectra; the lane's detail tiles. g(G2 : G1 | G3) B2 **0.914** [0.910, 0.918], null 1.002 [0.999,
  1.005]. VERIFIED (`results/mine.log`).
- `rv.py levelg` (level-normalised gain and two registration-free measures, every set the lane rendered),
  `rv.py plants` (eight planted arms on G1, each through G3 and G2), `rv.py subreg` (within-tile
  misregistration), `rawsharp.py` (single RAW frames), `crops.py`. Definitions and failing inputs are in each
  script's header, fixed before its numbers were computed.
- My pair of G1 itself through the plants' code path reproduces the lane's C values exactly (max relative
  difference 0.0 in every band). VERIFIED (`results/plants.log`).

## 1. Is the estimator fair to the odd one out?

**Level.** g = C(Z, X) / C(Z, Y) is linear in X's level. Planted: G1 x 0.953 reads g **0.953** in every
band, through either probe. MEASURED. The masters' own tile means (Hann-weighted, each tile where the lane's
field placed it) give G2 / G1 **0.952** over the detail tiles, G3 / G1 0.998; the lane's RAW levels gave
0.953 and 1.003. So most of what g reports for G2 is the exposure. Dividing each tile's g by its level
ratio (gn):

| Detail tiles, median gn | f/7.1 over f/8 (via G3) | null | f/7.1 over repeat (via G1) |
| --- | --- | --- | --- |
| As made (rig), B1 / B2 / B3 | 0.987 / **0.961** / 1.001 | 1.014 / 1.002 / 0.992 | 0.974 / 0.960 / 1.009 |
| Restoration made "equal" (fitG1) | 0.991 / 0.955 / 0.965 | 1.019 / 1.006 / 0.985 | 0.973 / 0.951 / 0.979 |
| Restoration off | 1.002 / **0.985** / 1.004 | 1.010 / 1.001 / 0.977 | 0.992 / 0.985 / 1.023 |
| Base groups only, off | 1.006 / 0.990 / 1.005 | 1.008 / 1.000 / 0.969 | 0.997 / 0.991 / 1.036 |
| Two planes 10-11 / 16-17 / 22-23, B2 | 0.991 / 0.998 / 0.985 | 0.998 / 0.992 / 0.991 | 0.990 / 1.003 / 0.988 |
| The same, B3 | 0.987 / 1.034 / 1.002 | 0.971 / 0.958 / 0.961 | 1.023 / 1.071 / 1.036 |

B2 interval as made [0.956, 0.966]; restoration off [0.980, 0.990]. `results/levelg.json`. MEASURED.

**Misregistration and scale, planted** (on G1, through G3; through G2 the same to 0.001):

| Plant | g B2 | g B3 | A B2 (power, below) |
| --- | --- | --- | --- |
| Gaussian blur 0.3 px (the lane's control) | 0.932 | 0.818 | 0.932 |
| Uniform shift 0.3 px, cubic resampling (control for the resampler) | 0.996 | 0.963 | 0.997 |
| Local warp 0.3 px rms, correlation 4 px | 0.973 | 0.911 | 0.999 |
| Local warp 0.3 px rms, correlation 8 px | 0.981 | 0.933 | 0.998 |
| Local warp 0.15 px rms, correlation 8 px | 0.995 | 0.982 | 0.999 |
| Local warp 0.3 px rms, correlation 32 px | 0.995 | 0.969 | 0.998 |
| Scale x1.0005 about the centre | 0.997 | 0.955 | 0.996 |

- g does read sub-tile misregistration as lost detail: 1.5 to 2.4 % of B2 for 0.3 px at 4 to 8 px. Tile-scale
  warps and a 0.05 % scale change are taken out by the placement (they read as the resampler alone). MEASURED.
- **The real pairs.** Quadrant shifts (32 px) about each detail tile's own mean, after the lane's placement,
  rms per component: G2 on G1 **0.107 px**, G3 on G1 0.129, G2 on G3 0.149; the planted 0.3 px warp at 8 px
  raises 0.132 to 0.207. Restoration off the same (0.107, 0.129, 0.149). The fitted affine: G2 against G1
  scales by under 0.006 %, G3 against G1 by 0.06 %. G2 registers on G1 better than G3 does, so through G1
  misregistration favours G2 slightly and through G3 slightly penalises it; the two readings agree (0.961,
  0.960), which bounds the effect at about 0.5 %. MEASURED (`results/subreg.json`) / DERIVED.

## 2. Measures that need no coherence with an f/8 picture

- **A (power, registration-free):** sqrt(P_X / P_Y) / L per tile. Fails on: noise (raises the noisier arm),
  sharpening; immune to local warps (table above). As made, B2 **0.971** (null 1.010), B3 1.022 (null 1.014);
  restoration off B2 0.995 (null 1.009), B3 1.026 (null 0.998). MEASURED.
- **K (spectral shape inside each tile):** sqrt of the B2 / B1 (or B3 / B1) power ratio of X over Y; free of
  level and registration. Fails on noise and sharpening as A, and is blind to a loss shared by B1. Planted
  0.3 px blur reads 0.948 (B2). As made B2 0.983 (null 0.994), B3 **1.036** (null 0.995); off B3 1.023 (null
  0.983). MEASURED.
- **They agree with gn:** f/7.1 is a little lower in B2 as made (1 to 4 % below the null) and not lower in
  B3; with the restoration off B2 is within 1.5 % and B3 a little higher. None of them supports "f/7.1
  slightly less fine detail" (the lane's B3 0.952 is the level). MEASURED.

## 3. The frames themselves (RAW)

`rawsharp.py frames`, `noise`, `report` (method and failing inputs in its header): member 1 of each of the 31
base groups per arm, restored by `strehl-raw-archive restore` (the rig-day2 worktree's release build, which
verifies every original byte; restored files deleted at once), rawpy with `raw_image_visible` copied inside
the context, active area, black per site; the green quincunx filled by the 4-neighbour mean (one fixed
linear filter for every frame); the lane's detail tiles placed in each frame by an affine against G1's
master. Per tile: best focus = the plane of largest level-normalised B2 power, refined by a parabola;
temporal noise from member 1 minus member 3 (the pixel-shift partner that puts its green sites on the same
scene points; found by residual on plane 16, the same member and offset in all three arms), on flat and
ground tiles, fitted against level and subtracted.

- **Decode check:** per-plane G2 / G1 and G3 / G1 levels from this decode differ from the lane's own
  restore and decode by at most 0.0013 and 0.0022. VERIFIED. Noise is 0.2 % of the best-focus B2 power and
  1.5 % of B3 in every arm. MEASURED.
- **Control:** G1's own frames with a planted 0.3 px Gaussian read B2 0.933, B3 0.807 through the whole
  chain (the lane's master-level plant read 0.932, 0.818). MEASURED.

| Single frames at best focus, 1 845 tiles, at equal level | B1 | B2 [5-95 %] | B3 (indicative) |
| --- | --- | --- | --- |
| G2 f/7.1 over G1 f/8 | 0.996 | **0.992** [0.986, 0.996] | **1.045** |
| null, G3 over G1 | 1.002 | 0.999 [0.997, 1.001] | 0.987 |
| G2 over G3 | 0.993 | 0.991 [0.987, 0.995] | 1.063 |

- **A single f/7.1 frame is not less sharp than an f/8 frame on the sensor.** Mid band within 1 % (0.8 %
  under; the null 0.1 %); fine band 5 to 6 % higher, against the null's 1.3 % under. B3 here lies partly
  outside the green quincunx's alias-free region, so read it as a direction. MEASURED.
- **Against the two older readings:** the RAWs support "f/7.1 at least equal to f/8, a little ahead in the
  finest band", as the older plan text said, but **not the calibration's 1.16 to 1.80** at 0.27 to 0.33
  cycles/px: a few per cent, not tens. They contradict the lane's "two adjacent planes alone" loss, which was
  the exposure (section 1). Nothing here bears on f/8 against f/5.6 (x1.24), which was not shot. MEASURED /
  DERIVED.

## 4. The confounds: light, lamp, warm-up, focus

- **Light is the largest confound and it was in the headline.** G2 / G1 in the RAWs 0.953 per plane (0.923 to
  0.993; by thirds of the run 0.955, 0.953, 0.945, about 1 % in 12 minutes, while G3 / G1 goes 0.988, 1.004,
  1.017; the lane's `levels.json`), the same in the masters (0.952). The lamp's own power, logged per
  group: G1 178.6 W, G2 **177.3 W**, G3 178.3
  W (sd under 0.9 W; G2's first group, 35 s after lighting, 177.7 W). A 0.7 % lower draw cannot make 4.7 %
  less light, and there is no warm-up course in G2's levels; the cause (the aperture's real setting at
  f/7.1, the shutter, the lamp) is UNVERIFIED. The settings predicted 1.016; G2 is 0.94 of that, about a
  tenth of a stop. MEASURED (`results/raw-lamp.json`).
- **Focus and drift:** from the RAW best-focus planes, G2 sits +1.3 units from G1 (by thirds of the band +2.6,
  +1.6, +0.7) and G3 +1.7 (+2.9, +2.2, +0.9); G2 against G3 -0.5 in every third. So G1 is the one that moves,
  by under half a step, and G2 shows no focus course of its own. Sharpness by third of the run, G2 / G1 at
  best focus: 0.992, 0.995, 0.988 (null 1.002, 1.000, 0.997): no warm-up course. MEASURED
  (`results/rawsharp.json`).
- **The kept hold and camera warm-up** cannot be separated from the aperture with one capture; nothing in
  the levels, registration or per-third sharpness shows a G2-only course along its run. ARGUED.

## 5. The null

- Level-normalised, G3 against G1 agrees in B2 within 1 % in every set (0.991 to 1.006), but in B3 it reads
  0.958 to 0.992 (two planes 0.958 to 0.971). So the f/8 repeat's own spread is about 1 % in B2 and up to 4 %
  in B3. MEASURED.
- The bootstrap interval ([0.996, 1.003]) is tile sampling only. It says nothing about capture-to-capture
  spread, which one repeat cannot give. Step-pair's review measured 8.9 % of B2 between two step-8 captures
  given the same cutoff and target (blend transfer and Wiener noise per capture). Here the as-made null
  happens to be 1.002 although G3's fitted cutoff is 8.6 % above G1's (its target 0.60 against 0.64 roughly
  compensates). So 0.961 against 1.002 is not a fair judgement of an aperture effect as made. With the
  restoration off, 0.985 against 1.001 is a better-founded 1.5 %, still from one capture each. ARGUED.

## 6. The restoration

- **It measured its own fit for G2; nothing was carried from f/8.** G2's log: 32 in-focus tiles measured on
  its own merged planes ("judged on the merged planes instead"), cutoffs 0.685 / 0.768 / 0.884, "stored for
  stacks that cannot measure it" (a store, not a stored fit used), target 0.58 px chosen by the noise budget.
  VERIFIED (`render/rigG2/log.txt` lines 1617 to 1657).
- **But it under-served G2.** Its system estimate at 0.2 / 0.3 cycles/px read G2 at 0.58 / 0.41 against G1's
  0.53 / 0.36 (G3 0.56 / 0.39): 9 to 14 % sharper. The pictures with the restoration off say G2 is 1.5 % less
  in B2. So it gave G2 less gain: delivered signal amplitude at 0.2-0.3 cycles/px x1.25 against G1's x1.28
  and G3's x1.29 (logs). 0.985 x 1.25 / 1.28 = 0.962 against the measured 0.961. DERIVED. The fit's
  capture-to-capture error (G3 against G1, both f/8: 6 to 8 % in the system estimate) is as large as the
  f-number's expected effect, so the restoration cannot rank these apertures as installed.
- **"Restoration made equal" was not equal** (as step-pair's review found): with G1's cutoff and target
  given, G2's blend transfer was still its own (0.92 against G1's 0.89), so its designed gain stayed lower
  (0.71 / 0.55 against 0.71 / 0.53 at 0.2), and gn falls to 0.955. VERIFIED (lane's
  `render-restoration-lines.txt`) / DERIVED.

## 7. The pictures

Strips G1 | G2 | G3, 256 px native, the centre 96 px at 3x by pixel repetition, linear masters, one gain
per place, sRGB curve, 8 bits; G2 and G3 placed on G1 by the lane's field (whole pixels). Two versions of
each: one transform for all three panels (`one`), and each panel's gain divided by its level ratio (`level`,
what the product's placement does). Places by the rule in `crops.py` (fixed before any strip was made):
null gn in 0.95 to 1.05; among the top quarter of detail tiles, the 10th percentile and the median of f/7.1's
gn; the glint tile with the lowest gn. Origins in [crops.json](c4-pair/crops/crops.json).

- At native size the three panels look alike at every place; in `one`, G2 is a shade darker (the level).
  At 3x, `level`, I cannot pick G2 out at the low place (gn 0.907) or the typical place (0.962); at the glint
  place (gn 0.759) the cores look the same size and colour. ARGUED.
- The lane's crops show what its numbers really measure: G2 darker under G1's placement, nothing else at
  native size. Its 3x "doubled orange glint" in G2 is visible in its worst strip; one place. ARGUED.

## 8. The reach of the conclusion, and what would settle it

- **May be said:** on this weevil, this band, crossed polarisers: f/7.1 gave no gain over f/8; at equal
  brightness the finished picture is about 4 % softer in the mid band and equal in the fine band, invisible
  at native and Web size; f/8 stays the default. The frames show no optical loss at f/7.1, only a small
  fine-band gain (about 5 %) that the fold and the restoration do not carry into the picture.
- **May not be said:** that f/7.1 "carries slightly less fine detail" (B3 is equal or higher once level is
  taken out), that the loss is "there before the restoration" at 6 % or "in two adjacent planes alone" (both
  were the exposure), or that the lens is worse at f/7.1.
- **What would settle it:** one session, lamp lit 30 minutes first, order f/8, f/7.1, f/7.1, f/8 (two of each,
  so each aperture has its own repeat), the f/7.1 exposure set so its RAW level matches f/8 within 1 % (check
  member 1 of plane 1 before the run), on a band and subject with more fine glints. Read restoration-off
  pictures and single frames first; read as-made pictures with each capture's own placement. A second subject
  if the frames differ.

## Errors in the lane's record, with corrected text

1. *"At native size, as the product makes them, G2 (f/7.1) carries 0.913 [0.909, 0.917] of G1's (f/8)
   coherent detail in the mid band B2 and 0.952 in the fine band B3"* (The answer). g is read on linear
   masters with no level correction, and G2 received 4.7 % less light. Read: "At native size, at equal
   brightness (as the product's own placement shows it), G2 carries 0.961 [0.956, 0.966] of G1's coherent
   detail in B2 and 1.001 in B3, against a null of 1.002 and 0.992; through the other f/8 arm 0.960 and
   1.009. Without the level correction the measure reads 0.913, of which 0.952 is the exposure." MEASURED.
2. *"it carries slightly less fine detail"* (heading of The answer). Read: "it carries no more detail: about
   4 % less in the mid band after restoration, the same in the fine band." MEASURED.
3. *"The loss is there before the restoration (restoration off: B2 0.937, null 0.997), with the restoration
   made equal (B2 0.908, null 1.005), and in two adjacent planes alone (B2 0.929 to 0.967, null 0.984 to
   1.022)."* Read: "At equal level: restoration off B2 0.985 (null 1.001); with G1's fit given 0.955 (null
   1.006; not equal, G2's blend transfer is its own); in two adjacent planes 0.985 to 0.998 (null 0.991 to
   0.998), and B3 there 0.987 to 1.034 (null 0.958 to 0.971): no loss in the frames." MEASURED.
4. *"So f/7.1's frames carry about 5 to 7 % less B2 than f/8's even inside one focus slice; the restoration
   then widens it to about 9 %."* (section 3). Read: "Inside one focus slice f/7.1's frames carry the same B2
   as f/8's within 1 % at equal level; the whole fold leaves 1.5 %, and the restoration, which read G2 as
   sharper and gave it 2.3 % less gain, widens it to about 4 %." MEASURED / DERIVED.
5. *"g sees a loss of the size reported: the 0.3 px blur reads 0.932 in B2, less than f/7.1's deficit
   (0.913)."* (Controls). Add: "g is linear in level (planted x0.953 reads 0.953) and reads a 0.3 px
   sub-tile misregistration as 1.5 to 2.4 % of B2; at equal level f/7.1's deficit (0.961) is about that of a
   0.2 px blur (0.969)." MEASURED.
6. *"This contradicts the calibration's sensor reading (f/7.1 1.16 to 1.80 times f/8's contrast from 0.27 to
   0.33 cycles/px). I did not find why."* Read: "Partly explained: most of the lane's deficit is exposure, and
   single frames at best focus are equal at f/7.1 in the mid band (0.992, null 0.999) and about 5 % ahead in
   the fine band (1.045, null 0.987); that is the calibration's direction but not its size (16 to 80 %)."
   MEASURED.
7. *"On the developed full-size pictures (one transform), the median B2 power of detail tiles: G2 0.912"*
   (section 2). This is a power ratio, and 0.952^2 = 0.906 is the level alone. Read: "G2 0.912 of G1's B2
   power under one transform, which its 4.7 % lower level accounts for (0.906)." DERIVED.
8. *"Placement: G2 places on G1 better than G3 does"* is right; add "and inside tiles too (quadrant
   scatter 0.107 against 0.129 px); misregistration does not explain G2's reading." MEASURED.

## Applied

Read by diff, record only (52df8704c..72743d384 on `impl/c4-pair`: `c4-pair.md`, `scripts/plants2.py`,
`results/reports-3.log`; no renders).

- **All eight corrections are applied as written**, struck text kept, each marked "(review N)": 1 to 6 word
  for word, 7 and 8 in shorter words with the same content. The lane disputes none. VERIFIED.
- **"After the review" says no more than the verdict allows.** It keeps "not an aperture effect established
  on one f/7.1 capture", keeps noise undecided and the light shortfall unexplained. The lane's second level
  correction (by its RAW level ratios) gives as made 0.958 (null 0.997), restoration off 0.983 (null 0.994),
  two planes 0.983 to 0.997: within 0.006 of mine. DERIVED.
- **Its warp plant does not change my bound.** Its warp is 0.3 px rms per component (0.42 px in total); mine
  was 0.3 px in total (0.21 per component). The cost scales with the square of the displacement: 1.5 % x
  (0.42 / 0.3)^2 = 2.9 %, against its 3.5 % beyond the resampler (3.9 % from 1). The same instrument. My
  bound of about 0.5 % on the real pairs did not come from a plant size; it came from the measured quadrant
  scatter (G2 on G3 0.149 against G1 on G3 0.132 px) and from the two f/8 references agreeing (0.961 and
  0.960). DERIVED.
- **Three small overstatements, none worth a round:**
  1. "the real pairs' within-tile scatter is a third of it" compares my quadrant scatter (which includes
     noise and underreads a smooth warp: my 0.21 px plant raised it only from 0.132 to 0.207) with its plant's
     field rms. These are not like quantities. And "so it cannot favour G3" should read "so it cannot explain
     G2's lower reading".
  2. "rules out the lamp's draw as its cause" holds for the draw only. The lamp's light output was not
     measured.
  3. Sections 2 and 5 (brightness thirds, glints, depth phase, tail, thirds of the band) still quote g without
     the level correction, and unlike section 3 they carry no note saying so. Their relative pattern stands;
     their levels are about 0.95 low.
- One formatting slip: the rewritten last paragraph of "What differs between the arms" runs to about 190
  columns.

## What I did not check

- No render: nothing here re-makes a picture with G2's level matched at capture, or with the restoration
  given G1's blend transfer. The level correction is applied to the measure, not the picture.
- The noise comparison (the lane's section 4) beyond what the RAW frames give; HDR, prints, other looks.
- Why G2 got 4.7 % less light.
- Web size: I relied on the lane's own-placement rows (0.997 against the null's 1.012 in B2).

## Files

- [scripts/](c4-pair/scripts/): `an.py`, `c4an.py`, `c4rep.py` (the lane's, unchanged), `rv.py`,
  `rawsharp.py`, `crops.py`.
- [results/](c4-pair/results/): `lane-repro-rig.log`, `lane-repro-off.log`, `report-rig.json`,
  `report-off.json` (the reproductions), `levelg.json` and `.log`, `plants.json` and `.log`, `subreg.json` and
  `.log`, `mine.json` and `.log`, `rawsharp.json` and `.log`, `raw-lamp.json`, `crops.log`.
- [crops/](c4-pair/crops/): three places, `one` and `level`, native and 3x; `crops.json`.
