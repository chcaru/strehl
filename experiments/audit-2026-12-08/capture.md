# Audit 2026-12-08, capture lane: what the RAWs carry, and what limits it

**Status:** reported (lane audit-capture-2026-12-08). Author-run; no independent review.
**Commits:** see `git log -- experiments/audit-2026-12-08/capture.md`.
**Question:** of the detail the optics deliver to the sensor, how much do the RAWs carry, and
which factor caps it, at each kind of spot on real subjects; and what the best four-shot group
holds at each spot, as the reference for the merge lane.
**Answer in one paragraph:** on these stacks the capture loses almost nothing to focus sampling
(the step is 5 to 10 times finer than the finest band's through-focus width), almost nothing to
noise or motion in B1 and B2 at life size, and loses the finest band (B3, 0.30-0.50 cy/px) to three
things in this order: **the optics and the aperture** (a perfect lens at f/8 passes 0.1 % of B3
power, at f/5.6 2.8 %; measured signal on the f/8 butterfly ends near 0.44 cy/px), **noise** (one
group's B3 signal-to-noise power is about 1 at closest focus and 3.3 at life size; dark tones keep
under half of B3 even after averaging the planes that hold it), and **sway between and within
the four members** (between members a stack average of 7 % of B3 on the butterfly and 12 % at
closest focus, 1 % on the still life-size weevil; inside the exposure, at closest focus well-placed
1 s groups keep 0.71 of B2 and 0.53 of B3 against 1/4 s ones, so the 1/4 s groups themselves
probably lose a sizeable part of B3 to motion).

## The shared unit (adopted by the merge lane)

Defined in code in [`capture/bands.py`](capture/bands.py); import it rather than re-implementing.

- **Tiles:** 256 x 256 photosites of the active area (9504 x 6336), tile (j, i) = rows 256 j to
  256 j + 255, columns 256 i to 256 i + 255; 24 x 37 tiles. A frame's tile and the master's tile
  with the same index see the same patch to within breathing and drift (a few px against 256).
- **Bands** (radial, cycles per photosite): **B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50**; bins within
  1.5 bins of either axis are left out (row and column banding). A fine profile in 0.02 cy/px rings
  from 0.02 to 0.50 is kept beside them.
- **Contrast power:** tile mean removed, Hann window, power summed over the band, divided by window
  energy x samples x mean squared: the variance of (image / tile mean) in the band. Independent of
  exposure and gain.
- **Signal** = the real cross-spectrum of two images of the same sites with independent noise:
  for a four-shot group, green-from-the-G1-member against green-from-the-G2-member at every site
  (`assemble_greens`, `pair_powers`); for a single RAW, its two green lattices de-phased by their
  diagonal offset (`lattice_powers`, B1 and B2 below 0.25 only). **Noise** = mean auto power minus
  signal (it also holds any power the two greens do not share). A master has only its auto power.
- **Greens only.** Tiles with a clipped sample in a group are left out of that group's statistics.

## Material, build and commands

| Subject | Stack | Aperture, exposure | Planes, step | Measured |
| --- | --- | --- | --- | --- |
| Butterfly, life size or a little under | `stack-1796648455445-2293` | f/8, 1 s base; 1/10 and 1/100 s tiers on odd planes | 99, 8 units | every group (199) |
| Green scarab | `stack-1796268703331-23913` | f/5.6, 2.5 s base; 1/30 s tier on odd planes | 182, 7 units | every 4th plane (94 groups) |
| Weevil pronotum, closest focus (2.83x) | `stack-1795476520452-8651` | f/5.6, 1/4 s | 153, 13 units | every 2nd plane (97 groups, retakes included) |
| Same patch, 1 s attempt | `stack-1795478933629-8651` | f/5.6, 1 s | 24, 13 units | every group (95) |
| Whole weevil, life size | `stack-1795460665629-8651` | f/5.6, 1/4 s | 199, 7 units | every 3rd plane (70 groups) |

All D:\StrehlCaptures, read only: archived RAWs were restored into the lane's scratch with the
receiver's `strehl-raw-archive.exe`, decoded with rawpy 0.27.0 (`raw_image_visible` copied inside the
context, cropped to the 9504 x 6336 active area, black 512 removed), and deleted. No strehl render
and no strehl build was used; the installed CLI (`strehl-cli.exe`, build `desktop-e3df43446295b963`)
was run only for `run-report` and a three-group `pixel-shift` check (cross-check of the member
sequence), with `STREHL_CACHE_DIR` and `STREHL_WARPMAP` in scratch. Python 3.12, numpy 2.4.4,
scipy 1.17.1, scikit-image 0.26.0.

```text
python capture/measure_stack.py <stack> <scratch>/m/<name> [--every N] --workers 4
python capture/analyse.py <scratch>/m/<name> <label> <f-number> capture/results/<name>.json \
    --reference capture/results/<name>-reference.json [--stack-step <units>]
python capture/summary.py capture/results/*.json            # the tables below
python capture/highlight_spots.py <scratch>/m/<name> capture/results/<name>-highlights.json
python capture/compare_exposure.py <scratch>/m/weevil-close <scratch>/m/weevil-close-1s \
    capture/results/weevil-close-1s-vs-quarter.json
python capture/noise_bias.py <scratch>/m/butterfly ; python capture/noise_model_check.py capture/results/*-reference.json
```

## Method

Per four-shot group (`measure_stack.py`): decode the four members; place them with the A7CR's fixed
sequence (member m's photosite q sees member 0's q + s_m, s = (0,0), (1,0), (1,-1), (0,-1));
measure each member's sub-photosite residual against member 0 (`register.py`: Lucas-Kanade on each
green lattice, smoothed by a Gaussian of 1 lattice sample per 2-D plane, globally and on a 9 x 6 grid
of 1024 px regions); assemble two full-resolution greens with no residual correction (the nominal
assembly: what the RAWs hold before any engine work); compute the per-tile powers above, plus the
same for member 0's own two green lattices.

Per stack (`analyse.py`): one base group per plane (the last taken, so a retake supersedes); per
tile and band a Gaussian-plus-constant through-focus fit of the signal over the planes where the
tile has no clipped sample. **The best-frame reference** is the base group nearest the tile's B1
peak: it is chosen on B1, and B2/B3 are read at that group, so the fine bands are not selected on
their own noise (a per-band argmax over planes would be, and is not used). Subject tiles: valid B1
fit with peak power above 8x one group's B1 noise, width 1.5 to 40 steps, peak inside the run, and
an unclipped group within W1/4 of the peak. Losses are fractions of signal power kept, per band.

## Controls (run before the metrics were used)

All MEASURED, commands above, butterfly unless named.

| Control | Input that must fail or pass | Result |
| --- | --- | --- |
| Planted Gaussian blur, 1 px, both greens | each 0.02 cy/px ring must lose exp(-(2 pi f)^2) | 0.9698 / 0.7349 / 0.4172 / 0.1780 / 0.0578 / 0.0140 at 0.03 to 0.33 cy/px against 0.9651 / 0.7263 / 0.4114 / 0.1753 / 0.0562 / 0.0136 |
| Planted 0.3 px vertical shift of one green | must cost the fine bands, and in the vertical-detail wedge | B1 0.992, B2 0.959, B3 0.873; B3 vertical wedge 0.804, horizontal 0.948 |
| Placebo: green_b taken one tile away | cross / auto must be 0 | within +-0.018 in every ring |
| Planted sub-photosite member shift (LK) | (0.30, -0.20), (0.50, 0), (0.10, 0.50) px | read (0.313, -0.212), (0.514, -0.001), (0.106, 0.515): 3 % scale bias, no sign error (a first version had one; this control caught it) |
| Pair vs lattice estimator, B1 | must agree where both apply | pair / lattice 1.008 (butterfly), 1.023 (scarab), 1.000 (weevil close), ratio of sums over subject tiles |
| Flat ground (60 darkest tiles, about 10 DN) | cross must read 0 | **fails, understood:** +26 % of the noise at 0.02 cy/px falling to 0 at 0.27 and -7 % above 0.34, in both estimators. Low rings: faint real light (the ground's veil). High rings: diagonal-neighbour photosites of one member share read noise (fitted correlation 0.31 of the read variance, `noise_bias.py`), which the cross-spectrum turns into +-J0(2 pi f sqrt 2). Predicted bias at 30 DN: +3 % / +1 % / -1.3 % of the noise in B1/B2/B3; at 300 DN: 0.4 % / 0.1 % / -0.15 % |
| Noise against the injected model (0.404 DN/e, 1.334 DN read) | must be near 1 | B1 0.86 to 1.18 (medians, three stacks); B2 0.88 to 1.42 and B3 1.12 to 2.34: above 1 where the two greens do not share all their signal (member misregistration, G1/G2 imbalance on high-contrast coloured edges). "Noise" at B2/B3 is therefore an upper bound on noise |
| Through-focus width against prior work | scarab B1 (0.06-0.15) width at f/5.6 | 65 units here; survey 2 measured 68 +- 4 and 71 +- 3 on the same subject (VERIFIED replication, different estimator and planes) |

What can fool the metrics, and what was done: clipped glints share broadband power (tiles with a
clipped sample are out); unclipped glints are real signal and make the scarab's B3 mostly glint
(its signal/auto is still 0.67 at 0.48 cy/px); short groups at a few DN are read-noise-correlation
biased (the 1/100 s and 1/30 s tiers read 1.1 to 1.2 in B1, so they are not used for sway); the
contrast unit divides by the tile mean squared, which a tenth of a DN of black error moves at a few
DN (tier comparisons use one exposure ratio per group, read on the group's bright tiles).

## Loss tables per subject

Fractions of signal power kept (1 = no loss), medians over in-focus subject tiles; B1 / B2 / B3.

| Factor | Butterfly f/8, 1 s | Scarab f/5.6, 2.5 s | Weevil 1x f/5.6, 1/4 s | Weevil 2.83x f/5.6, 1/4 s | Label |
| --- | --- | --- | --- | --- | --- |
| Through-focus FWHM, units (planes) | 79 / 52 / 43 (9.9 / 6.5 / 5.4) | 65 / 51 / 44 (9.2 / 7.3 / 6.3) | 74 / 55 / 42 (10.5 / 7.8 / 6.0) | 172 / 130 / 85 (13 / 10 / 6.5) | MEASURED |
| Focus sampling, worst spot (peak half a step from a plane) | 0.993 / 0.984 / 0.976 | 0.992 / 0.987 / 0.983 | 0.994 / 0.989 / 0.981 | 0.996 / 0.993 / 0.984 | DERIVED from the widths |
| Member placement, stack average against groups placed within 0.1 px | 0.996 / 0.994 / **0.93** | 0.996 / 0.993 / 1.00 | 1.00 / 0.998 / 0.99 | 0.992 / 0.990 / **0.88** | MEASURED |
| Member placement, groups 0.20-0.35 px out against within 0.1 px | 0.98 / 0.98 / **0.78** | (2 groups) | (none) | 0.99 / 0.98 / **0.78** | MEASURED |
| Motion inside the exposure | 0.1 s / 1 s: 1.000 +- 0.003 / 1.005 +- 0.006 / (noise) | not measurable (1/30 s tier at 1 DN) | not measured | 1 s / 1/4 s, 1 s groups placed within 0.3 px: 0.87 +- 0.03 / **0.71 +- 0.03** / **0.53 +- 0.06**; placebo 0.98 / 0.985 / 0.76 +- 0.11 | MEASURED |
| Noise, one group, S/(S+N) | 0.999 / 0.988 / **0.77** | 0.999 / 0.986 / **0.77** | 0.999 / 0.988 / **0.80** | 0.999 / 0.982 / **0.49** | MEASURED |
| Noise, averaging the groups within half the band's width | 1.00 / 0.999 / 0.95 | 1.00 / 0.99 / 0.86 | 1.00 / 0.995 / 0.89 | 1.00 / 0.996 / **0.73** | DERIVED (what a merge could reach) |
| SNR of one group (signal / noise power) | 1133 / 85 / 3.3 | 1076 / 71 / 3.3 | 1377 / 83 / 3.9 | 1215 / 56 / 0.96 | MEASURED |
| Vertical / horizontal detail (ratio of sums) | 0.91 / 1.07 / 1.19 | 0.77 / 0.89 / 0.84 | 1.02 / 0.95 / 0.85 | 0.82 / 0.73 / 0.63 | MEASURED (subject-dependent) |
| Pixel aperture (sinc^2, band average) | 0.96 / 0.84 / 0.57 | same | same | same | DERIVED, inherent |
| Perfect lens at the working aperture (diffraction MTF^2, band average) | 0.42 / 0.09 / 0.001 at N_eff 18.7 | 0.56 / 0.23 / 0.028 at N_eff 13.1 | as scarab | 0.60 / 0.29 / 0.054 at N_eff 11.6 | DERIVED; N_eff see below |

The same weevil at closest focus has 0.80 / 0.77 / 0.74 of its life-size ratio of vertical to
horizontal detail: the direction of the closest-focus sway (ARGUED: the subject's structure is seen
at different scales in the two stacks). The 1 s / 1/4 s comparison uses each 1/4 s tile's own
through-focus fit at the 1 s group's focus (one creep offset for the whole 1 s stack, fitted on B1:
0 units); the placebo fits odd planes of the 1/4 s stack and tests the even ones. With all 24 kept
1 s groups (placement included) B1 / B2 read 0.87 / 0.69.

Member placement in pixels (MEASURED, residual of each member about its group's mean):

| | rms y / x, px | worst member p50 / p90 / max, px | field inside a member pair, rms y / x |
| --- | --- | --- | --- |
| Butterfly 1 s | 0.103 / 0.041 | 0.125 / 0.24 / 0.38 | 0.030 / 0.021 |
| Butterfly 0.1 s, 0.01 s | 0.088 / 0.043; 0.083 / 0.051 | 0.105 / 0.19 / 0.36; 0.107 / 0.18 / 0.24 | 0.043 / 0.037; 0.103 / 0.063 |
| Scarab 2.5 s | 0.084 / 0.041 | 0.092 / 0.19 / 0.38 | 0.139 / 0.135 |
| Scarab 1/30 s | 0.048 / 0.044 | 0.080 / 0.11 / 0.15 | 0.290 / 0.122 |
| Weevil 1x, 1/4 s | 0.050 / 0.038 | 0.069 / 0.115 / 0.23 | (not reliable: few textured regions) |
| Weevil 2.83x, 1/4 s | **0.169 / 0.076** | 0.178 / 0.36 / 0.73 | 0.033 / 0.017 |

Motion is mostly along the picture's vertical axis everywhere (y about twice x), and three times
as large at closest focus as at life size on the same weevil (0.169 against 0.050 px rms), as the
stillness test of 2026-11-23 found. Short exposures
have the larger field term (rows displaced against each other by the electronic shutter's readout,
survey 2 section 3.2); long exposures average it out. The two green lattices agree on every residual
to 0.0006-0.007 px rms.

**The zipper signature.** In the nominal assembly, misplaced members turn the cross power near
Nyquist negative. Cross/auto in 0.42-0.50 cy/px over bright tiles of base groups, by worst member
offset 0-0.1 / 0.1-0.2 / 0.2-0.35 / over 0.35 px (MEASURED, `zipper_dose.py`): weevil 2.83x +0.009 /
-0.044 / -0.168 / -0.299; butterfly -0.054 / -0.140 / -0.305 / -0.425; scarab +0.202 / +0.017 /
-0.046 / -0.273; weevil 1x +0.107 / +0.067 / -0.006 (one group). Monotonic in all four. That is the
pixel-shift zipper: anti-correlated near-Nyquist power that the merge's sub-photosite compensation
can partly remove (the merge lane's question). It also means the B3 "signal" of a badly placed group
is a lower bound.

### Kinds of spot

Strata of in-focus subject tiles by tone (thirds of tile mean level), B1 texture and through-focus
width (`spots` in each results JSON). Only tone changes the budget materially:

| B3, by tone (low / mid / high third) | Butterfly | Scarab | Weevil 1x | Weevil 2.83x |
| --- | --- | --- | --- | --- |
| tile mean, DN | 162 / 307 / 1052 | 24 / 65 / 151 | 82 / 258 / 585 | 118 / 242 / 322 |
| SNR one group | 2.0 / 4.8 / 2.9 | 0.84 / 4.5 / 4.7 | 1.8 / 4.4 / 6.6 | 0.29 / 1.2 / 1.0 |
| kept, one group | 0.67 / 0.83 / 0.74 | 0.45 / 0.82 / 0.82 | 0.64 / 0.81 / 0.87 | 0.22 / 0.55 / 0.51 |
| kept, groups within W/2 averaged (DERIVED) | 0.92 / 0.96 / 0.95 | 0.55 / 0.88 / 0.91 | 0.80 / 0.91 / 0.93 | 0.48 / 0.82 / 0.81 |

B2 stays at 0.93 or better in every stratum (one group); B1 at 0.995 or better.

**Highlight spots** (tiles whose base group clips; `highlight_spots.py`): the butterfly's 1/10 s
tier holds them at SNR 1700 / 131 / 4.8 (B1/B2/B3, one group, tile level 180 DN); its 1/100 s tier
at 229 / 28 / 1.8 (18 DN). The scarab's 1/30 s tier at 685 / 92 / 11 (tile level 10 DN; its B1 and
B2 carry the read-noise bias above). Base groups clip somewhere in 97 % (butterfly), 56 % (scarab), 33 % (weevil 1x)
and 15 % (weevil 2.83x) of lit tiles, but only 0.45 %, 0.012 %, 0.0001 % and 0.0001 % of lit samples
per plane.

**Exposure.** In-focus subject tiles sit 5.7 (butterfly), 7.9 (scarab), 6.0 (weevil 1x) and 6.0
(weevil 2.83x) stops under the clip at their mean, and 1.6, 2.1, 1.3 and 1.0 stops at their
brightest sample: the glints set
the exposure, the body is far down.

### Optics: what the lens and aperture pass

- MEASURED (weevil 1x, f/5.6): signal / auto is still 0.48 at 0.48-0.50 cy/px, so at f/5.6 and life
  size there is real B3 signal up to the four-shot Nyquist.
- MEASURED (butterfly, f/8): signal / auto power by ring at the chosen planes is 0.91 at 0.30, 0.76 at
  0.36, 0.51 at 0.40, 0.32 at 0.42, 0.14 at 0.44 and 0.07 at 0.46-0.50 cy/px. The signal ends near
  0.44 cy/px, above the 0.37 that N_eff = 18.7 (13.1 x 8/5.6) would allow, so **at the butterfly's
  magnification N_eff at f/8 is about 15 or less**; the bellows factor is smaller there than on
  the scarab where 13.1 at f/5.6 was measured (ARGUED; the magnification of each stack was not
  measured). The engine's stored restoration cutoffs (0.74-0.78 at f/5.6 mid-focus, 0.588 at closest
  focus, `optical-cutoffs.rs`) do not match a physical cutoff in these units; UNVERIFIED which unit
  they use.
- DERIVED from survey 2 section 3.4 (scarab, f/5.6 to f/11 sweeps): if f/11 were a perfect lens,
  the lens wide open holds at most (0.35 / 0.70)^2 = **0.25 of a perfect lens's power at 0.125 cy/px**,
  and at f/8 at most (0.43 / 0.56)^2 = **0.58**. It is a bound in one direction only, on one subject
  whose glints may supply part of the stop-down gain; the lens-or-subject question is open (rig
  request R1).
- DERIVED: a perfect lens's B3 power is 2.8 % at f/5.6 and 0.1 % at f/8 (N_eff 13.1 and 18.7); at
  N_eff 15, 1.0 %. **Above 0.3 cy/px the aperture, not the capture's handling, decides what exists.**
  16-shot pixel shift would sample past 0.5 cy/px, where at f/8 there is nothing to sample (ARGUED).

### Drift, creep and group integrity

- Focus creep (survey 2: 0.25 units a minute) over the butterfly's 19 minutes is about 5 units, 0.6
  of a step and 12 % of B3's through-focus width, spread evenly over the run: it stretches the plane
  grid, it opens no gap (DERIVED). The butterfly began with the camera on for 41 minutes, past the
  six-minute warm-up constant; the older stacks do not record it.
- Whole-photosite slips: none found by the luma check against the fixed sequence on in-focus planes;
  groups with a member residual over 0.5 px against member 0: 3 of 99 (butterfly), 1 of 48
  (scarab), 23 of 97 (weevil 2.83x, retakes included).
- The luma correlation used to find the integer sequence pins at (0, 0) or wanders on defocused
  planes (fixed pattern dominates); the sequence is fixed by the camera, so it is applied, and the
  residual is measured. VERIFIED on in-focus planes of all five stacks and against the product's
  `pixel-shift` check on three scarab groups.

## The best the frames hold, per spot (for the merge lane)

`capture/results/<subject>-reference.json`, one entry per in-focus subject tile:
`j, i` (tile index), `z0` (B1 through-focus peak, commanded units), `plane` and `group` (the base
group nearest z0, unclipped), `level_DN`, `signal` and `noise` (B1, B2, B3 of that one group, contrast
power), `peak_fit` (the fitted through-focus peak per band; null where the fit failed),
`fwhm_units`, `n_groups` (groups within half the band's width: what a merge can average). Files:
butterfly-f8, scarab, weevil-close, weevil-life (weevil-close-1s too, though only a few tiles have
their peak inside its 24 planes).

Its biases, stated: (1) the group is chosen on B1, so B1 is mildly selected (B2/B3 are not);
(2) nominal assembly, no sub-photosite correction, so B3 of a badly placed group is low (the zipper);
a master that corrects placement can legitimately exceed it; (3) one group, so its noise is one
group's; (4) tiles with clipped samples near their peak are absent, so glint-heavy spots are
under-represented; (5) the merge lane's own reference is the engine's single-plane render (gather,
assembly, compensation); the difference between the two at a tile is the engine's per-plane loss.

## Ranked conclusions

1. **The aperture and lens set the ceiling above 0.3 cy/px** (DERIVED and MEASURED above). At f/8 a
   perfect lens passes 0.1-1 % of B3 power; measured signal on the f/8 butterfly ends near 0.44 cy/px.
   At f/5.6 and life size the weevil still carries B3 signal to 0.5 cy/px (signal/auto 0.48 at the
   top ring), so the f/8 default trades B3 for the 12-35 % gain at 0.06-0.25 cy/px that survey 2
   measured on the scarab. Whether that gain is the lens or the scarab's glints is still open; it
   decides which aperture keeps more detail overall (R1).
2. **Noise is the largest measured loss inside the capture, in B3 and in dark tones.** One group keeps
   0.77 of B3 at life size and 0.49 at closest focus; dark-tone tiles keep 0.22-0.67; even averaging
   every group within the band's width leaves 0.73 at closest focus and 0.48-0.55 in dark tones
   (MEASURED / DERIVED). The body sits 6-8 stops under the clip because glints set the exposure; the
   highlight tiers exist so the base exposure need not protect the glints.
3. **Sway at closest focus.** Between members: 12 % of B3 on the stack average, 22 % for the worst
   quarter of groups (MEASURED). Inside the exposure: well-placed 1 s groups keep 0.71 of B2 and
   0.53 of B3 against 1/4 s groups (placebo 0.985 and 0.76; MEASURED), an extra blur of about
   0.4 px rms. If the blur variance grows with exposure time like a random walk, the 1/4 s groups
   themselves keep about 0.90 of B2 and 0.72 of B3 against a frozen exposure (ARGUED; a 2.6 Hz
   oscillation, as the stillness test suggested, would make 1/4 s worse). Settled only by R2.
   The same weevil at life size moves a third as much (0.05 px rms) and loses about 1 % of B3
   between members.
4. **Sway at life size is small:** members 0.05-0.10 px rms (y), 1 % (weevil 1x) to 7 % (butterfly)
   of B3 between members, nothing measurable inside a 1 s exposure (0.1 s / 1 s = 1.000 +- 0.003 in B1,
   1.005 +- 0.006 in B2).
5. **Focus sampling costs nothing measurable** (at most 2.4 % of B3 at the worst spot, 0.3-1 % on
   average); the stacks sample focus 5-10 times finer than B3's width. Doubling the step would keep
   about 0.91-0.94 of B3 at the worst spot (DERIVED): a time lever, and less time for drift and heat.
6. **Clipping is confined to glints** (0.0001-0.45 % of lit samples per plane) and the tiers carry it;
   no detail-band loss was attributable to it beyond the tiers' own noise.

## Rig requests (for the root's rig night)

- **R1, the lens or the subject (survey 2 V1, sharpened).** A matte fine-texture target (fine matte
  watercolour paper or 1000-grit abrasive paper, with a razor-blade edge in the same field), lit as
  the scarab was. Four-shot groups, ISO 100, exposure compensating the aperture, through-focus sweeps
  of 30 positions 6 units apart around best focus at f/5.6, 6.3, 7.1, 8 and 11, then f/5.6 again;
  once at the scarab's framing and once at closest focus; then the same at the scarab's framing with
  the 2x converter off (lens alone, nearest equal framing). About 40 minutes. Settles: whether the
  stop-down gain is the lens or the glints; N_eff against magnification; what B3 holds at f/5.6.
- **R2, motion inside the exposure at closest focus.** The weevil pronotum at closest focus, camera
  warmed 30 minutes, desktop not stacking. At each of three focus positions inside the in-focus
  range, ten alternating pairs of four-shot groups: 1/4 s ISO 100 and 1/30 s ISO 800 (same light).
  About 10 minutes. Gives the B2/B3 lost inside a 1/4 s exposure directly, as the butterfly's 1/10 s
  tier did at life size.
- **R3, more light at closest focus.** One close-tile stack at 1/4 s with the lamps moved for +1 to
  +2 stops on the body (glints may clip; keep the highlight tier on). Measures the B3 gain from
  exposure alone (expected from the SNR above: one-group B3 kept 0.49 to about 0.66 at +1 stop).

## Not settled

- Lens against subject for the aperture effect; N_eff per stack (magnification not measured).
- Motion inside a 1/4 s exposure at closest focus (only the 1 s / 1/4 s difference is measured).
- The noise excess at B2/B3 over the model on high-contrast tiles (misregistration or G1/G2
  imbalance; not separated).
- The scarab's B3 is mostly glints; its placement result (no loss) may not transfer to texture.
- Whether the merge's sub-photosite compensation removes the zipper loss (merge lane).
- No independent review; the 1 s / 1/4 s comparison rests on one 24-plane partial stack (16 groups
  placed within 0.3 px, 47 tiles) and one offset fit between stacks (delta 0 units).

## Files

- `capture/bands.py` (shared unit), `common.py`, `register.py`, `measure_stack.py`, `analyse.py`,
  `summary.py`, `compare_exposure.py`, `compare_refs.py`, `highlight_spots.py`, `noise_bias.py`, `zipper_dose.py`,
  `noise_model_check.py`, `probe_group.py`, `probe_ground.py`, `crops.py`.
- `capture/results/`: per-subject budgets (`<subject>.json`), references (`<subject>-reference.json`),
  highlight spots, the 1 s / 1/4 s comparison.
- Native crops (identical display transform, origins in the file names and below) in
  `C:\strehl-scratch\sw\shared\audit-capture\`: butterfly tile (16, 15), plane 59, 200 px at
  (4124, 3868), 1 s / 0.1 s / 0.01 s groups; weevil 2.83x tile (13, 19), 200 px at (3356, 4892), a
  group placed within 0.08 px against one 0.50 px out. The weevil life-size stack's regional member field
(1.2 px rms) is an artefact of regions with little texture and is not used.
