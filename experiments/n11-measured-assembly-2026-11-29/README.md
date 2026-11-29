# N11: every pixel-shift group assembled from where its members were measured

Survey item N11 (`docs/proposals/2026-11-improvement-opportunities.md`, section 5.4), built
behind a default-off switch and measured. Ledger row: `n11-measured-assembly-2026-11-29` in
`docs/agents/milestone-ledger.md`. Builds on the Q26 records
(`experiments/q26-demoted-members-2026-11-28/`, `experiments/q26-demoted-noise-2026-11-28/`).

## Summary

- **Built** (`STREHL_PIXEL_SHIFT_ASSEMBLY`, default `gated`: nothing changes): every pixel-shift
  group of two or more members rebuilt on member 1's grid from where each member was measured
  (whole-frame fit plus a measured affine field), green by a near-sample mean corrected to
  second order, red and blue as colour differences, a robustness weight per member and tile,
  handed to both folds as a virtual four-shot group, the plane gated at its own noise. Values
  `measured` (every group), `refused` (only what the default does not assemble), `negate`
  (placebo), `measured-unscaled` (diagnostic). One computation for clean, swayed, slipped,
  incomplete and sixteen-shot groups (unit tests on known truth for each).
- **Default unchanged (VERIFIED):** master and photograph byte-identical to the reference
  build, GPU and CPU fold, two stacks, and for the committed code.
- **The stack it is for (MEASURED, s29: 216 planes, error correction off, the default gate
  refuses 106 groups):** N11 assembles 213 (3 cannot be placed). With the optical restoration
  off in both arms (so it cannot refit): plain-ground noise power 0.19-0.43 of the default
  (high-pass SD 0.497), subject signal 0.96-1.04, finest-band subject S/N 1.84/1.94/2.24 ->
  4.09/4.00/4.46 (R/G/B). With the restoration on (the product): `measured` finest S/N 3.99/
  3.81/4.29, `refused` 3.35/3.29/3.61, against Q26 `fold` 2.52/2.69/2.96 and `relative`
  2.09/1.83/2.02; ground high-pass SD 0.497 / 0.458 / 0.619 / 0.531. The placebo scores worse
  on the subject (see below).
- **A clean stack (s26, no refused group):** `measured` changes the full render little (subject
  band power 1.01-1.06 of the default) but the half-stack instrument reads ground noise +3-13 %
  and subject signal 0.84-0.94 (unresolved, below); `refused` does nothing there (no group to
  take).
- **Recommendation: (b) an optional per-stack toggle, `refused`**, for stacks with refused
  groups (no error correction, a walking household, slips), off for clean ones; a default-on
  candidate only after rule 51's timings, a second subject with refused groups inside the
  subject, and the open items below. Not `measured` (no gain on clean groups, and it costs on
  every plane).
- Two highlight defects were found by the per-group instrument and fixed before the final
  renders (below).

## What was built

Switch `STREHL_PIXEL_SHIFT_ASSEMBLY` (declared in `scripts/check-defaults.py`), read only
under `STREHL_PIXEL_SHIFT=remosaic` (or `remosaic-ungated`); the `member1` arm ignores it.

| Value | What it does |
| --- | --- |
| `gated` (unset, empty; the default) | Nothing: the four-shot gate decides, a refused group folds as member 1, an incomplete group as its first durable member, a sixteen-shot group is not assembled. |
| `measured` | Every group of two or more members is rebuilt from measured positions, passing or not. |
| `refused` | Only the groups the default would not assemble (refused by the gate, incomplete, other than four members); passing groups take the default assembly. |
| `negate` | Placebo: `measured` with every member's residual (and field) reversed. |

Code: `crates/strehl-cli/src/measured-assembly.rs` (new), wired in
`pixel-shift-cmd.rs` (`StackGroups`: `extra_groups`, `prepare_extra`, `keep_for_assembly`,
`assemble_measured`, `assembles_measured`), `merge_cmd.rs` (three call sites: after
`fold_demoted` on the decoder, the whole-decode redirect of row decodes, prefetch of extra
members), `demoted-noise.rs` (`frame_model` consults the plane's own variance scale first).
Probe for loose groups: `probe.rs` (`cargo run --release -p strehl-cli --example n11-probe`).

### The assembly (one computation for any burst)

1. **Placement.** Each member's whole-frame fit (`pixel_shift::register`: integer offset plus
   sub-photosite residual, gain), the same numbers the gate uses (from the group journal for
   four-shot groups; measured on the decoder for incomplete and sixteen-shot groups). Plus a
   **placement field**: each member registered on a 4 x 3 grid of tiles
   (`Reference::new_in`, every fourth position), a robust least-squares affine field fitted to
   the tiles' shifts less the whole-frame shift, kept only where it lowers the tiles' rms
   disagreement by 0.02 px or more; taken as constant over 128 px blocks (it moves a member by
   about 0.006 px across one). A member is placed when its fit's structure factor exceeds 0.8,
   its residual and gain are finite and it lies within 3 photosites; member 1 (the stacked
   frame) is the reference.
2. **Stencils.** On member 1's photosite grid, per CFA parity, every placed member's samples
   of a colour within two photosites, at their measured positions, build one linear stencil:
   the near samples' Gaussian mean (0.3 px; only samples within 0.75 px when any are) moved to
   the site by a local polynomial fitted over a wider kernel (green: quadratic, 0.7 px; colour
   differences: linear, 0.8 px; ridge 0.02); coefficients under 0.2 % of the largest are
   dropped and the rest rescaled to sum to one. A clean group's two greens on a site give their
   mean (variance 0.5 of a sample, as the default); a swayed member is corrected to second order
   with the curvature from every member's greens; a missing parity is interpolated. Red and
   blue are rebuilt as colour differences (red less the rebuilt green at the red sample's
   measured position, bilinear), so a slipped member's missing red or blue is filled along
   green's detail. Tiles whose member weights are all 1 share their 128 px block's stencils.
3. **Robustness.** Per member and 32 px tile: each member's greens (every eighth row) against
   the other members' estimate at the same scene point by the same stencils, in units of the
   injected model's variance (`chi`). Two rounds (the second weights the others by the first).
   Weight 1 below twice the tile's median member (median clamped to 1-2 noise units, so a tile
   where most members are wrong still refuses them), 0 at four times, minimum over the 3 x 3
   tiles. Member 1 keeps weight 1.
4. **Hand-over.** The rebuilt colours are written back, in place, as a virtual four-shot group
   at offsets (0,0), (1,0), (1,1), (0,1), gains 1, no residual: virtual member 1 replaces the
   frame's samples, members 2-4 the members' buffers. The default gather (CPU
   `measured_rows`, GPU `assemble`) reads back exactly the rebuilt colours at every site, so
   both folds, highlight fusion, the carried colour and the depth pass need no change. Storage
   stays u16: green is split over its two virtual samples (their mean keeps half a DN), red and
   blue round to a DN (1/12 DN^2 against the A7CR's 1.78 DN^2 read variance at ISO 100,
   DERIVED). A colour whose stencil leans (coefficient 0.02 or more) on a pinned sample (the
   raw container's maximum less 2, highlight fusion's test) is written pinned (16383); computed
   values stay under the pin. Samples between the model's white level (15360) and the pin are
   data and are used.
   Bands of 16 rows are computed top to bottom and each band's writes wait until the next band
   has been computed, so no member sample is read after it was overwritten (reach under 9 rows).
5. **Noise.** Each rebuilt green is a linear combination of samples; its variance is
   `sum c^2` single-sample variances. The frame's mean of that over an assembled plane's (0.5)
   is recorded per frame, and `demoted_noise::frame_model` scales the one injected model by it
   (`NoiseModel::with_variance_scale`; times 0.5 under `STREHL_DEMOTED_NOISE=model`), on both
   folds. A frame-wide scale, not a per-site map (the fold takes one model a frame).

Each colour is pinned on its own samples: where green leans on a pinned sample, red and blue
are rebuilt from their own samples by the same stencil (its coefficients sum to one) instead
of through green.

Not touched: highlight companions (a demoted companion is still its member 1),
`STREHL_SELF_FLAT` (not supported together: it would flatten virtual samples with member 1's
pattern), `crates/strehl-ui`, capture code. `STREHL_DEMOTED_MEMBERS` does nothing for a group
N11 assembles (N11 takes it first).

## Evidence

Builds, release, `STREHL_BUILD_ID=n11-identity` for both: reference `strehl-ref.exe` from
`cc05cc708` (sha256 `d4d7d186...b158`, built in this worktree before any edit); N11
`strehl-n11.exe` from `cc05cc708` plus this change (sha256 `c024a675...3c2e`, the build every
N11 render below comes from). Host: shared with two other agents rendering under a common lock,
so **no wall time here is evidence**. Captures read only; every render had its own
`STREHL_CACHE_DIR` under `C:\strehl-scratch\n11-out` (renders by the Q26 records'
`render-one.py`, the harness's command and environment; `score.py` runs the harness with
`--reuse`).

Stacks: **s29** `D:\StrehlCaptures\stack-1795947971615-23060` (2026-11-29 02:27-03:23, the
re-staged dragonfly wing, 216 four-shot planes at 2.5 s, error correction off: no retakes);
**s28** `stack-1795860804269-14989` (2026-11-28, same staging, 216 planes, retakes taken, 10
demoted); **s26** `stack-1795713444768-14989` (2026-11-26 dragonfly, 151 planes, none
demoted). Lab groups: `D:\StrehlCaptures\opportunities-2026-11-28` b-12..15 (four-shot, 2.5 s)
and b-16..31 (sixteen-shot, 2.5 s), loose files without a journal, through `probe.rs`.

### Unit tests (VERIFIED)

`cargo test --locked --release -p strehl-cli --lib measured_assembly` (16) and `... --lib n11`
(5): all pass; output in `results/unit-tests.txt`. Synthetic groups: a band-limited scene
(cosines to 0.55 cycles/px under a 0.72 px Gaussian blur, the rig's 1.7 px FWHM), the injected
model's noise, 192 x 160 photosites; mean square error per colour against the truth, sites 6
or more from the edge.

| Case (the failing input for the default) | N11 R, G, B | Comparison R, G, B |
| --- | --- | --- |
| Clean, noise-free, exact offsets | 0.084, 0.084, 0.084 (rounding) | green variance 0.500 of a sample, as the default |
| Swayed 0.1-0.3 px, noise-free | 449, 577, 799 | default with first-order compensation 659, 783, 1123; integer offsets only 1291, 12409, 2243 |
| A member slipped a whole photosite (parities not covered) | 638, 1037, 888 | member 1 alone (what the default folds) 6849, 5002, 5640 |
| A member missing (three files) | 732, 1172, 966 | member 1 alone 7879, 4627, 6225 |
| Sixteen members on the half-photosite lattice | 292, 821, 434; green variance 0.133 | its four-shot subset 772, 781, 995; 0.500 |
| One member moved 3 px over a patch (inside the patch) | 734, 1091, 954 (weight of the moved member 0.17) | unweighted 20626, 42090, 37763; the group without that member 734, 1091, 954 |
| Placebos on a swayed noisy group | measured 1147, 1409, 1685 | residuals reversed 3393, 10727, 5515; placements shuffled 3393, 10727, 5515 (both refused to member 1 by the weight) |
| A member rotated and scaled (0.4 px field) | placed by its field 950, 1021, 1317 | by its whole-frame shift 1098, 1140, 1540 |

Also: the noise a plane carries is the noise it is gated at (flat field, measured green
variance over a sample against `green_factor`: 0.504 / 0.500 clean, 0.755 / 0.750 three
members, 0.524 / 0.520 swayed); a highlight above 95 % of the model's range but under the
container's pin keeps its value; a pinned green leaves red and blue their values; clipped
(pinned) scene areas come back pinned and nothing 3 px outside them does; a group with nothing
placed is left untouched; the affine fit reads a planted field back; the kernel widths are
within 15 % of the best of 27 combinations on known truth. `pixel_shift_cmd` (5): off changes
nothing (no members kept, no park, no redirect, no banner line); `refused` decodes a demoted
group's members and redirects its row decodes; kept members become a virtual group at the
canonical offsets, gains 1, no residual, once; `measured` takes passing groups and `refused`
does not; the extra groups are exactly the incomplete and other-sized ones, at the paths the
stack folds.

Whole `strehl-cli` lib suite: 390 passed, 13 failed, 21 ignored on an intermediate build; the
13 are the fixture-dependent M194f/M194g private and independent controls and the
native-green-probe / parallel-writeback controls, the set the Q26 record lists, none in a
module this change touches (ARGUED, not rerun on the reference). Clippy (`--lib --tests
--example n11-probe --no-deps`): no finding in the changed files. rustfmt: `measured-assembly.rs`,
`pixel-shift-cmd.rs`, `demoted-noise.rs` and `probe.rs` clean (the latter three were clean
before); `merge_cmd.rs` and `lib.rs` were not clean before and were not formatted.
`scripts/check-defaults.py`: 0 undeclared; fails only on `STREHL_RESTORE`, as before.

### Default output byte-identical (VERIFIED)

| Render | Master sha256 | Photograph sha256 |
| --- | --- | --- |
| s28 reference, GPU fold | `1ea84c2f12c8c5a2...` | `d99c05febeac7ecc...` |
| s28 reference, CPU fold (`STREHL_GPU_FOLD=off`) | `1ea84c2f12c8c5a2...` | `d99c05febeac7ecc...` |
| s28 N11 build, GPU fold | `1ea84c2f12c8c5a2...` | `d99c05febeac7ecc...` |
| s28 N11 build, CPU fold | `1ea84c2f12c8c5a2...` | `d99c05febeac7ecc...` |
| s29 reference, GPU fold | `bf8bdf1e1924e8b3...` | `16dcd558e1039255...` |
| s29 N11 build, GPU fold, `STREHL_DEPTH_MAP=on` | `bf8bdf1e1924e8b3...` | `16dcd558e1039255...` |

| s28 committed code (`strehl-n11-diag.exe`, `356e299e...ac58`), GPU fold | `1ea84c2f12c8c5a2...` | `d99c05febeac7ecc...` |
| s28 committed code, CPU fold | `1ea84c2f12c8c5a2...` | `d99c05febeac7ecc...` |

The s28 master is the Q26 records' default master. The "N11 build" rows came from an earlier
build of this change (before the highlight fixes below); the last two from the committed code.
The committed code (which only adds the diagnostic value `measured-unscaled` to the evidence
build) also reproduces the evidence build's `measured` master on s26 byte for byte
(`285acafede2911bf...`, both builds), so every N11 render below stands for the committed code.

### Loose lab groups through the probe (MEASURED)

`n11-probe` on the four-shot group b-12..15 and the sixteen-shot group b-16..31, crops at
(4288, 3568) in-focus veins, (3568, 2848) glints, (4608, 288) plain ground and (3168, 5008)
fine membrane, 384 px (`lab-crops.py`; PNGs in `crops/`, arms left to right as named there,
one display transform per crop). The four-shot group is itself a slipped group (offsets
(0,-1), (1,-1), (1,1): the gate would refuse it). Fits, fields and each arm's line in
`results/lab*-*`.

| Group | Arm | Members placed, weights | Green variance (of a sample) | Ground high-pass SD R, G, B |
| --- | --- | --- | --- | --- |
| four-shot (slipped) | N11 | 3 of 3, 1.00 | 0.566 | 4.43, 2.92, 5.99 |
| | member 1 alone (the default for it) | | 1 | 4.92, 3.83, 5.62 |
| sixteen-shot | N11, all 16 | 15 of 15, 0.98-1.00 | 0.129 | 2.51, 1.40, 3.44 |
| | N11, a covering four (files 0, 1, 2, 4) | 3 of 3, 1.00 | 0.522 | 4.86, 2.80, 6.64 |
| | default assembly of those four | | 0.5 | 4.98, 2.76, 6.88 |

The placebo matches N11 on the ground crop (4.43, 2.91, 6.00; 2.51, 1.39, 3.43): flat ground
cannot see placement. Every member of both lab groups carries a measured field of 0.11-0.67 px
at the frame's corners (affine terms of order 1e-5 to 6e-5: a scale and a rotation shared by
all sixteen members, `results/lab16-fits.json`), which a whole-frame shift leaves in place.
By eye at the crops' transform: N11 on the slipped group is crisper and quieter than member 1;
the sixteen-shot N11 is quieter than its four-shot subset with no zipper, doubling or colour
moire (UNVERIFIED beyond that inspection).

### One real group at a time (MEASURED, s29)

`group-spectra.py` on a 4096 x 3072 central crop of three s29 groups through the probe: green
power per band on the fifth of 256 px tiles with the most fine-band power in the default
assembly, and on the darkest fifth, each arm over the default; tiles with any sample over
13,000 DN are left out (highlights). `results/group-spectra-plane*.json`.

| Group | Green variance | N11 detail tiles, 5 bands | N11 dark tiles | Placebo detail tiles |
| --- | --- | --- | --- | --- |
| plane 107 (passes; residuals to 0.25 px) | 0.511 | 1.00 1.00 1.01 1.02 1.02 | 1.00 1.01 1.01 1.01 1.01 | 1.00 1.00 1.00 1.01 1.01 |
| plane 109 (passes; sway to 0.58 px) | 0.605 | 1.00 1.02 1.13 1.16 1.15 | 1.00 1.06 1.13 1.14 1.15 | 1.00 1.03 1.12 1.15 1.18 |
| plane 104 (refused: local 0.52 px) | 0.519 | 1.00 1.00 1.02 1.00 1.00 | 1.00 1.02 1.05 1.04 1.03 | 1.00 0.99 1.00 0.99 1.00 |

On a clean group N11 is the default within 2 %. Where members sat unequally far from the
sites (plane 109) N11 carries 13-15 % more fine-band noise: its near kernel weights the two
greens by distance where the default averages them equally (variance 0.605 against 0.5); the
plane is gated at that noise (scale 1.21). This instrument cannot see 0.1-0.6 px of
misplacement at this aperture (the placebo reads the same), as the code's own notes record for
the scarab (N_eff about 12: 0.1-0.3 px cost nothing measurable).

**Two defects this instrument found, fixed before the renders below.** (1) A first build took
the witness's "may be clipped" margin (95 % of black-to-white) as clipped and wrote such
sites at the white level: bright but unclipped out-of-focus glints became flat blobs, and the
detail tiles read 1.5-2.8 times the default's power. Now only a sample pinned at the raw
container's maximum (highlight fusion's test) is unusable, and such sites are written pinned.
(2) Red and blue were rebuilt only through green, so a pinned green made the whole site
pinned: a cyan glint the default keeps came out flat grey where no companion replaced it.
Each colour is now pinned on its own samples. Both have a failing-input unit test
(`a_bright_unpinned_highlight_keeps_its_value`, `a_pinned_green_leaves_red_and_blue_their_values`);
`crops/plane107-glint.png` shows the glint tile after the fix (default, N11, placebo, member 1).

### The stacks (MEASURED, GPU fold)

`python score.py STACK DEFAULT_DIR ARM_DIR SWITCH` (the harness `scripts/second-subject.py
--reuse` on renders by `render-one.py`, plus `ground` reads on the full and half masters and
the log's counts); `python tables.py ARM_DIR ...`. Reports per arm in `results/harness-*`. The
flat-ground control passed in every band and channel of every arm. Switch over default,
medians over tiles; green unless stated.

**s29, the default gate's verdicts** (reference build, `strehl pixel-shift`,
`results/s29-pixel-shift-checker.log`): 110 of 216 groups pass; 70 refused for a whole-photosite
slip, 35 for local disagreement over 0.51 px, 1 for pair misregistration. In the default
render all 106 fold as member 1 alone.

| Arm (s29) | Planes from measured positions | Ground noise power, 5 bands | Subject noise | Subject signal | Finest S/N R, G, B (default 2.16, 2.28, 2.59) | Ground high-pass / half-difference SD |
| --- | --- | --- | --- | --- | --- | --- |
| N11 `measured` | 213 (110 passing, 103 refused; 3 not placed) | 0.494 0.290 0.258 0.261 0.296 | 1.94 1.59 1.52 1.26 1.00 | 1.17 1.27 1.26 1.34 1.50 | 3.99, 3.81, 4.29 | 0.497 / 0.552 |
| N11 `refused` | 103 (refused); 110 by the default | 0.483 0.266 0.238 0.256 0.352 | 2.03 1.67 1.57 1.35 1.18 | 1.11 1.15 1.16 1.26 1.56 | 3.35, 3.29, 3.61 | 0.458 / 0.551 |
| Q26 `STREHL_DEMOTED_MEMBERS=fold` | 106 folded as single-shot light | 0.472 0.267 0.262 0.270 0.308 | 0.89 0.94 0.93 0.84 0.76 | 0.99 0.97 0.93 0.89 0.89 | 2.52, 2.69, 2.96 | 0.619 / 0.593 |
| Q26 `STREHL_DEMOTED_NOISE=relative` | none | 0.181 0.230 0.240 0.226 0.239 | 2.40 2.14 1.73 1.26 0.93 | 1.01 0.99 0.95 0.89 0.87 | 2.09, 1.83, 2.02 | 0.531 / 0.490 |
| N11 `negate` (placebo) | 214 (2 not placed) | 0.351 0.180 0.149 0.141 0.166 | 1.21 1.26 1.21 1.03 0.95 | 1.01 0.99 0.92 0.89 0.94 | 2.33, 2.43, 2.61 | 0.416 / 0.457 |
| N11 `measured`, restoration off in both arms | 213 | 0.430 0.231 0.203 0.191 0.190 | 1.05 0.98 0.93 0.78 0.55 | 0.99 0.96 0.98 1.03 1.04 | 1.84 -> 4.09, 1.94 -> 4.00, 2.24 -> 4.46 | 0.497 / 0.523 |

- **The restoration refits on every render** (green cutoff 0.660 default, 0.600 `measured`,
  0.572 `refused`; target 0.54, 0.66, 0.68 px), so with it on the subject columns mix the
  assembly with a global refit (the Q26 records found the same). The restoration-off pair is
  the like-for-like comparison: subject signal unchanged within 4 %, subject noise down at the
  fine bands, finest S/N about doubled. ARGUED: the default's higher fitted cutoff partly comes
  from the 106 single-exposure planes (Malvar's estimates of the missing colours add aliased
  fine-band power), since `refused` (which leaves the 110 passing groups to the default) lowers
  it too.
- The full masters agree with the half-stack instrument where it can be checked
  (`full-bands.py`, the harness's subject tiles, `results/full-bands-*.json`): restoration off,
  N11's subject band power over the default's 0.99, 0.97, 0.98, 1.00, 0.89 (the finest band is
  the single exposures' noise gone).
- The ground falls with every arm that stops 106 single-exposure planes winning it (the Q26
  mechanism); N11 also adds their light, and its ground is lower than `fold`'s. What fools the
  ground read: any loss of fine detail lowers it as well; the placebo improves it as much as
  N11 does (light per plane, not placement).
- Robustness and placement on s29 (`measured`): member weights median 1.00, 10th percentile
  0.99, minimum 0.81; variance scale median 1.04 (0.89-1.98); field at the corners median
  0.17 px, 90th percentile 0.41, maximum 2.67 px (one member of frame 32; 12 members over
  0.8 px, all in refused groups). Not placed: frame 63 (a 5 % exposure jump and 9.9 px local
  disagreement), frame 84 (fits under the structure floor), frame 202 (all three members at the
  search's edge: member 1 itself slipped).
- **Placebo** (`negate`, residuals and fields reversed, the final build): finest S/N
  2.33/2.43/2.61 against N11 `measured`'s 3.99/3.81/4.29 (default 2.16/2.28/2.59); subject
  signal 1.01 0.99 0.92 0.89 0.94 against N11's 1.17-1.50; subject noise 0.95-1.26; member
  weights median 0.95, 10th percentile 0.87, minimum 0.60 (the robustness weight sees the
  misplacement); two groups not placed. Its plain ground improves like N11's (high-pass SD
  0.416, half-difference 0.457): the ground cannot see placement, the subject can.
  `results/harness-s29-negate-*`.
- Crops (`master-crops.py`, linear masters, one transform per crop, 256 px, unresampled;
  default, `measured`, `refused`, `negate`, `fold` left to right; `results/s29-crops.txt`):
  four subject cells where demoted planes are in focus (picked by the Q26 `crops.py` logic on
  the default's depth map) and plain ground at (4000, 480). By eye: no ghosting, doubled
  edges, zipper or colour moire from N11; the glint at (6456, 1576), which an earlier build
  turned grey, matches the default; the ground's fine speckle is lower in every arm that adds
  light (UNVERIFIED beyond that inspection).

**s26, a clean stack** (151 groups, all passing; the restoration uses the same stored fit in
both arms, so it does not refit here). `results/harness-s26-*`, `results/full-bands-s26-*`.

| Arm (s26) | Ground noise power | Subject noise | Subject signal | Finest S/N R, G, B (default 26.91, 26.97, 26.65) | Ground high-pass / half-difference SD | Full-master subject power |
| --- | --- | --- | --- | --- | --- | --- |
| N11 `measured` | 1.026 1.029 1.054 1.058 1.051 | 1.90 1.46 1.13 0.99 0.93 | 0.94 0.90 0.89 0.89 0.89 | 26.67, 25.82, 26.03 | 1.075 / 1.005 | 1.01 1.02 1.02 1.03 1.06 |
| `measured-unscaled` (no per-frame scale) | 1.038 0.999 1.026 1.068 1.135 | 0.94 0.83 0.84 0.87 0.93 | 0.90 0.84 0.83 0.84 0.87 | 26.85, 26.44, 26.15 | 1.094 / 1.019 | 1.01 1.02 1.02 1.03 1.06 |

On clean groups N11 brings nothing the default lacks: the full render carries 1-6 % more
subject band power, but the halves agree less (half-stack signal 0.84-0.94, ground +3-13 %).
The per-frame variance scale is what raised the coarse-band subject "noise" to 1.9 (without it
0.94): it changes the election between neighbouring planes (weights go as about the eighth
power of the excess over the floor). The remaining half-stack difference is UNRESOLVED;
candidates, not tested: each plane's own placement field (median 0.12 px at the corners here)
and the near kernel's unequal weights on swayed members (more noise per plane, plane 109
above). The `refused` arm does not touch such stacks.

**s28** (10 refused groups): the `refused` arm was not completed (owed). Its CPU-fold render
ran (`results/log-s28-refused-cpu-switch.log`): all 10 refused groups (frames 7, 23, 26, 27, 74,
76, 78, 80, 92, 134) assembled from measured positions through the CPU fold. **GPU against CPU
fold byte for byte under N11: UNVERIFIED (owed)**; by construction both folds read the same
virtual group through their unchanged assembly (the default path's agreement is VERIFIED
above).

## Limits and open items

- One subject (two stagings of one dragonfly wing, and the 2026-11-26 wing); author-run, not
  independently reviewed.
- Owed: s28 `refused` through the harness; GPU-vs-CPU fold identity under N11; a second
  subject with refused groups inside the subject.
- The field: one member at 2.67 px at a corner (frame 32) is implausible for rigid sway; a
  plausibility cap (refuse fields over about 1 px, or fall back to the translation) is not
  built. The robustness weight limits that member (0.81).
- Swayed members: the near kernel weights the two greens by distance, so a group whose members
  sit unequally far from the sites carries up to 1.2x an assembled plane's noise while the
  misplacement it corrects costs nothing measurable at this aperture. A flatter near weight
  (or the default's equal mean within 0.3 px) is worth testing.
- The per-frame variance scale is a frame mean of `sum c^2`; it moves the election (s26), and a
  scalar cannot carry the spectral shape of the stencils' noise. Measuring each plane's band
  floors through its stencils (the Q26 noise record's first open item) is the principled fix.
- Highlights: a pinned site is written pinned in that colour only; sites near pinned samples
  (coefficient 0.02 or more) are pinned too, so pinned areas grow by up to about two photosites
  before highlight fusion replaces them.
- `STREHL_SELF_FLAT` together with N11 is not supported (not refused either).

## Cost and the timing protocol (rule 51; no timing here is evidence)

Off: `StackGroups::discover` reads the switch once and keeps no extra groups; per frame one
enum test in `prepare_with`, an immediate return from `assemble_measured`, one more boolean in
the row-decode redirect and a lookup in an empty map in prefetch; `recorded_scale` returns
before taking a lock. Nothing else runs.

On, per plane it takes, all on the decoding thread (under decode-ahead on its one-thread
pool, `on_one_thread`), nothing on the thread that feeds the device, nothing per site sorted:
members 2-4 decoded (for a refused group the default decodes none), the group measurement
(journaled, as the default's), the placement field (12 tile registrations per member, once per
process), the robustness check (two passes on every eighth row), the green pass, the colour
pass and the write-back; the device then stages the virtual group exactly as a default group.
It runs again for every pass that decodes the frame (the lateral-colour preview and the main
fold), and the restoration's reference rows of such a frame are decoded whole. Development
profile on one four-shot group, one thread, a loaded machine (UNVERIFIED as a timing): about
1-2 s for the field and 5 s for the assembly. Orientation only (shared machine, not
evidence): the s29 full render took 86 s by default and 235-277 s under `measured`.

Protocol for the orchestrator, on an idle machine, the committed build, `STREHL_PIXEL_SHIFT=
remosaic`, `STREHL_FOLD_TRACE=1`, a fresh `STREHL_CACHE_DIR` per render (or the same warm group
journal for every arm; say which), both folds (`STREHL_GPU_FOLD` unset and `off`), each
render's wall time, trace and host load:

1. **Typical:** s28 `stack-1795860804269-14989` (10 refused groups): switch unset against
   `refused`. Expected: the cost of 10 planes' assembly (`Group` step on the decoders).
2. **Triggers everywhere:** s29 `stack-1795947971615-23060` under `refused` (106 planes) and
   under `measured` (216 planes, every group), against unset.
3. **Off costs nothing:** s26 `stack-1795713444768-14989` unset against `refused` (no refused
   group: N11 does nothing; the outputs must also be byte-identical, DERIVED, not run).
4. Report the `Group` step's share; if decoding becomes the fold's bottleneck under
   `refused` on s29, the next optimisations are SIMD stencil evaluation, sharing the rebuilt
   group between the preview and the main pass, and journaling the field.

## Files

`probe.rs` (the loose-group probe, `[[example]] n11-probe`), `group-files.py` (a plane's base
group from the journal), `group-spectra.py`, `group-detail-crop.py`, `lab-crops.py`,
`master-crops.py`, `full-bands.py`, `score.py`, `tables.py`; `results/` (harness reports and
scores per arm, full-band reads, group spectra, lab fits and lines, unit-test output, the
checker's log of s29, selected render logs); `crops/` (lab and s29 panels, the glint tile).
Renders, TIFFs, caches and the target directory were deleted.
