# Fix round 2026-12-09, gather lane: a sharper gather for four-shot assembly

Ledger row `fix-gather-2026-12-09`. Owned paths: this file, [gather/](gather/), the switch
`STREHL_GATHER_KERNEL`. Status: **in progress** (author-run; the review lane checks the candidate).

## Question

The audit (row 5) DERIVED that the banded Catmull-Rom gather keeps about three quarters of B3
(0.30-0.50 cy/photosite) amplitude at random sub-pixel positions and that Lanczos-3 would keep about
10 % more; `--resampler lanczos3` refuses four-shot stacks. The review lane (row 5) corrected the size
to 12-16 % of B3 on a realistic falling spectrum and pointed at prior art (BUILD-SHARP, a null; the
restoration's fitted cutoff absorbs the gather) and asked for scoring on the default (restored)
master at matched ground noise, a phase-0 control, and ringing at glints.

## Kernel table (DERIVED, `python gather/kernels.py`)

2-D separable transfer, x and y phases uniform and independent, the audit's radial bands (axis bins
out) on a 256 grid. `amp` = sqrt(E|h|^2) (white noise passes the same factor, so per-frequency SNR is
unchanged by any linear gather); `coh` = band mean of |E Re h| (what frames at independent phases
keep in common); `neg` = most negative 2-D weight (a unit glint on black reads this beside it).

| Kernel | taps | B1 amp | B2 amp | B3 amp / coh | neg lobe |
| --- | --- | --- | --- | --- | --- |
| Catmull-Rom (Keys a = -1/2, default) | 4 | 0.997 | 0.960 | 0.793 / 0.745 | -0.074 |
| Keys a = -3/4 | 4 | 1.013 | 1.008 | 0.844 / 0.804 | -0.111 |
| Keys a = -1 | 4 | 1.030 | 1.060 | 0.901 / 0.865 | -0.148 |
| Keys 6-point | 6 | 0.999 | 0.982 | 0.833 / 0.795 | -0.105 |
| Lanczos-2 | 4 | 0.997 | 0.961 | 0.798 / 0.750 | -0.085 |
| Lanczos-3 | 6 | 1.002 | 1.012 | 0.897 / 0.868 | -0.148 |

Keys a = -1 keeps Lanczos-3's B3 with Catmull-Rom's four taps and support (only the weights change,
so the gather's cost, row windows and device support are unchanged) and the same negative lobe; it
lifts B2 by 6 %. Lanczos-3 would need 36 taps instead of 16 and a support of 3 in every row/column
window, the device gather and the highlight companion pull.

**By phase (DERIVED).** The coverage scale (0.9932 on the butterfly) and each plane's breathing make
the sub-pixel phase drift across the frame with a period of about 150 px, so the loss is a
sharpness modulation, not a uniform blur: B3 amplitude (uniform / f^-2 weighted) at phase
(0,0), (0.5,0), (0.5,0.5):

| Kernel | (0, 0) | (0.5, 0) | (0.5, 0.5) |
| --- | --- | --- | --- |
| Catmull-Rom | 1.00 | 0.79 / 0.81 | 0.56 / 0.60 |
| Keys a = -3/4 | 1.00 | 0.85 / 0.87 | 0.66 / 0.72 |
| Keys a = -1 | 1.00 | 0.91 / 0.93 | 0.78 / 0.84 |
| Lanczos-3 | 1.00 | 0.90 / 0.92 | 0.78 / 0.83 |

A global restoration can undo the mean loss but not this modulation.

## The switch

`STREHL_GATHER_KERNEL=catmull-rom|keys-0.75|keys-1.0` (default `catmull-rom`): the four-tap cubic of
an assembled pixel-shift group's gather (frame, carried channels, the colour-component green share
and the highlight companion); demosaiced frames, demoted planes and the gate floor's probe keep
Catmull-Rom. CPU: `strehl_core::align::GatherCubic` and `gather_rows_cubic_checked` (Catmull-Rom
through it is the old row kernel bit for bit, tested); device: `cubic_weights` in `fold.wgsl` with
the same constants and operation order, selected per dispatch (`RawGroup::cubic`). The banner says
when a non-default kernel gathers.

## Results

Identities. Worktree `C:\strehl-wt\gather` (branch `fix/gather` from `dca4e743a`), release builds
with `cargo build --release --locked -j 8 -p strehl-cli --bin strehl`, NASM as the protocol says:
`strehl-k1.exe` (the switch; masters) and `strehl-gather.exe` (the switch plus the audit's
default-off `STREHL_AUDIT_COVER_MAP` patch `c7de294ab`, branch only; single planes). Renders through
[gather/render.py](gather/render.py) (the audit's driver: desktop environment, GPU fold auto, a private
`STREHL_CACHE_DIR` per capture and kernel arm, render.lock held), outputs in
`C:\strehl-scratch\sw\gather\out\<tag>`. Kernel arms solve their own maps: the butterfly's two
sidecars are byte-identical across the arms (`cmp`), so arms differ only by the gather.

**Switch off is the old pixels (VERIFIED).** `strehl-k1.exe` without the switch renders the butterfly
default master `1ec38ca1...8123` and fold-only master `eafc98aa...5343`, the audit's hashes for the
same commands (`experiments/audit-2026-12-08/merge/results/master-hashes.txt`).

### 1. The loss at the positions the assembly samples (MEASURED, butterfly)

Plane 49 (the reference, identity placement) rendered alone through a planted map
(`audit-2026-12-08/merge/mkmap.py`, every other plane refused), restoration off, CA refinement reused
from the default render, once with the full map's coverage scale (0.9932, `STREHL_AUDIT_COVER_MAP`) and
once with its own (0.9981): `bfly-p49-cr` / `bfly-p49-k1` and `bfly-p49z-cr` / `bfly-p49z-k1`
(`STREHL_GATHER_KERNEL=keys-1.0`). A plane folded alone is its own gather. `python gather/phase.py
<map> 49 <cover> <cr master> <k1 master> --bins=6 --min-power=0.3 --offset=0.5`: 32 px blocks (the
brightest 70 %), B3 power of each arm, binned by the block centre's predicted source phase.

- **Instrument controls.** (a) The ratio keys-1.0 / Catmull-Rom per block cancels content; the
  absolute per-bin power of one arm does not (its B1, where the kernels are flat, still varies 0.56-1
  across bins: content, so the absolute reading is not used). (b) Phase origin: with the source
  position as modelled the per-bin ratio anti-correlates with the prediction (B3 r = -0.95); shifted by
  half a photosite it correlates (r = +0.98 B3, +0.996 B2; offsets 0 / 0.25 / 0.5 tried, 0.5 fitted, its
  cause not isolated: ARGUED a half-photosite convention between the master's pixel index and the
  source coordinate). (c) Two coverage scales (periods 147 and 526 px, different blocks in each bin)
  give the same per-phase table, so it is phase, not content.
- **Phase-0 control passes:** at phase (0, 0) the two kernels agree (B3 ratio 0.996 and 1.010).
- **The model of positions holds.** Per-bin keys-1.0 / Catmull-Rom B3 power (rows phase y 0 -> 0.5,
  columns phase x), cover 0.9932; prediction (uniform band weight) below:

  | | 0.04 | 0.13 | 0.21 | 0.29 | 0.38 | 0.46 |
  | --- | --- | --- | --- | --- | --- | --- |
  | 0.04 | 0.996 | 1.059 | 1.090 | 1.179 | 1.237 | 1.292 |
  | 0.21 | 1.125 | 1.146 | 1.264 | 1.256 | 1.411 | 1.371 |
  | 0.46 | 1.258 | 1.294 | 1.399 | 1.500 | 1.616 | 1.631 |
  | predicted 0.04 / 0.21 / 0.46 rows | 1.009-1.316 | | 1.103-1.477 | | | 1.316-1.942 |

  Frame average: keys-1.0 keeps **1.278x the B3 power (1.131x amplitude)** and 1.125x B2 power
  (1.062x) of Catmull-Rom on this plane; DERIVED on any band spectrum f^0..f^-6: 1.29-1.31x B3 power.
  The prediction's corners run high because real B3 signal is concentrated at the band's low edge.
- **So the Catmull-Rom loss is (DERIVED from the now-validated model):** B3 rms amplitude 0.79-0.85 of
  what a phase-0 gather keeps (uniform to f^-6 weighting), i.e. 15-21 %, not "about a quarter"; it is
  not uniform: a checker of ~150 px period (the coverage scale) runs from 1.00 to 0.56-0.60 at phase
  (0.5, 0.5). keys-1.0 narrows it to 1.00 to 0.78-0.84.

### 2. Fold only and default, butterfly (MEASURED)

`python gather/arms.py bfly <audit tiles> <ref arm> <arm>`: absolute band power per tile, pooled ratio
to the Catmull-Rom arm, 90 % bootstrap; 82 subject tiles, 50 ground tiles (the audit's).

| Arms | subject B1 / B2 / B3 power | ground B3 power (noise) | zero / dark ring px beside glints |
| --- | --- | --- | --- |
| fold only: keys-1.0 / Catmull-Rom | 1.044 / 1.188 / **1.331** [1.307, 1.355] | **1.334** [1.282, 1.459] | 13 -> 53 / 49 -> 310 |
| default (restored): keys-1.0 / Catmull-Rom | 1.066 / 1.214 / **1.331** [1.302, 1.359] | **1.374** [1.337, 1.433] | 3 -> 46 / 36 -> 623 |
| plant blur 0.4 px (control) | 0.968 / 0.882 / 0.737 | 0.721 | |
| plant noise, ground B3 sd (control) | 1.000 / 1.000 / 1.000 | 1.444 | |

Glints: green at least 0.5 of the 99.99th percentile (32,839 px); ring 1-3 px around them; dark =
green at most 0.25 of the 9 x 9 local median of the Catmull-Rom arm. Crops (native, one display
transform, x1 and x8 gain): `C:\strehl-scratch\sw\shared\gather\bfly-glint-*-strip.png` (def, k1-def,
noR, k1-noR).

- **Fold only:** the gather raises subject B3 and ground noise by the same 1.33x: per-frequency SNR is
  unchanged, as for any linear filter (MEASURED; the restoration has the same information either way).
- **Default:** the restoration re-fits to the sharper gather (G cutoff 0.616 against 0.632, blend
  transfer at 0.4 cy/px 0.92 against 0.96, 43 against 53 measured tiles because more tiles read as
  near-clipping, the Detail budget picks target sigma 0.70 px against 0.67) and the restored master
  carries 1.33x subject B3 power at 1.37x ground noise power: no SNR gain at the default; it looks like
  a slightly stronger sharpening. Dark holes beside glints rise 17x.

### 3. At matched noise: the restoration target swept (MEASURED, butterfly)

The review's question: does the gain survive the restoration at matched ground noise? Arms with the
restoration target forced (`STREHL_OPTICAL_RESTORE_SIGMA`; the default lets the Detail budget pick it):
Catmull-Rom at 0.60 / 0.67 (its default) / 0.75 px, keys-1.0 at 0.60 / 0.67 / 0.70 (its default). Two
instruments:

- `arms.py` (absolute band power, ratio to the Catmull-Rom default; it cannot separate signal from
  noise on the subject, so it is used for the ground's noise and the hole count only);
- the audit's `merge/bt.py` through [gather/btcfg.py](gather/btcfg.py) (config from the audit's tiles,
  this lane's renders): the detail transfer **T** of each master against the two RAW planes either
  side of each tile's focus (independent noise, so T is detail, with a bias of at most N / 2S = 0.09
  in B3 if a master copied one plane's noise), **U** (master power that is not the planes' detail, in
  units of one plane's noise) and on the 50 ground tiles **P_M / N** (master noise in plane-noise
  units). Planes 14-35 (the tiles' pairs) rendered alone through the stack's own map with the full
  map's coverage (`STREHL_AUDIT_COVER_MAP`), Catmull-Rom. Controls as the audit's: the def and noR rows
  reproduce the audit's `bfly-bt-summary.txt` to the last digit (T B3 1.219 and 0.961; VERIFIED);
  blur, noise, blend and self plants move T / U as documented there.

B3 (0.30-0.50 cy/px), 81 subject tiles, 90 % bootstrap:

| Arm | target sigma | T [90 %] | U | ground P_M / N | dark ring px |
| --- | --- | --- | --- | --- | --- |
| Catmull-Rom | 0.75 | 0.999 [0.973, 1.029] | 0.41 | 0.097 | 25 |
| Catmull-Rom (default) | 0.67 | 1.219 [1.189, 1.254] | 0.61 | 0.159 | 36 |
| Catmull-Rom | 0.60 | 1.463 [1.423, 1.508] | 1.15 | 0.280 | 66 |
| keys-1.0 (its default) | 0.70 | 1.413 [1.377, 1.447] | 0.81 | 0.210 | 623 |
| keys-1.0 | 0.67 | 1.533 [1.490, 1.571] | 1.04 | 0.269 | 701 |
| keys-1.0 | 0.60 | 1.837 [1.789, 1.888] | 2.08 | 0.483 | 971 |
| keys-1.0-hull (default) | auto | 1.350 [1.310, 1.388] | 0.79 | 0.191 | 119 |

Catmull-Rom's frontier interpolated linearly between its 0.67 and 0.60 points, at the kernel arm's
ground noise / U (DERIVED from the rows above):

| Arm | T | Catmull-Rom T at the same ground noise | at the same U |
| --- | --- | --- | --- |
| keys-1.0 default | 1.413 | 1.322 (+6.9 %) | 1.309 (+7.9 %) |
| keys-1.0 at 0.67 | 1.533 | 1.441 (+6.4 %) | 1.413 (+8.5 %) |
| keys-1.0-hull default | 1.350 | 1.284 (+5.1 %) | 1.300 (+3.8 %) |

So the gain is real after restoration but small: **about 7 % B3 detail amplitude at matched noise for
keys-1.0 and 4-5 % for the hull-clamped form** (MEASURED on one subject; the frontier is a straight-line
interpolation between two Catmull-Rom points). It is much less than the fold-only 13 % amplitude
(1.33x power) because the restoration re-fits to the sharper system and the gather's gain is
SNR-neutral per frequency; what survives is ARGUED to be the phase modulation a global restoration
cannot undo (section 1). `arms.py`'s absolute power read the gain as larger (subject B3 power 1.33 at
ground 1.37 against Catmull-Rom's 1.06 at 1.32); it cannot tell restored noise on the bright subject
from detail, so it is not used for the frontier.

**Ringing.** Dark ring pixels beside glints (definition above) rise 17x with keys-1.0 (36 -> 623) and
3.3x with the hull clamp (119); sharpening Catmull-Rom's restoration to the same ground noise (0.60)
gives 66. `python gather/holes.py bfly def hull-def k1-def` ranks 64 px cells by keys-1.0's holes and
writes 6x pixel-replicated crops: `C:\strehl-scratch\sw\shared\gather\bfly-hole-x*-zoom.png` (def,
hull, keys-1.0). keys-1.0 puts 1-2 px black notches on the dark side of bright scale edges, visible at
6x and, ARGUED, at 1:1 on a glint-heavy subject; the hull clamp leaves smaller, fewer notches.

**GPU and CPU fold agree with the switch on (VERIFIED):** `bfly-k1-def` (GPU) and `bfly-k1-def-cpu`
(`STREHL_GPU_FOLD=off`) are both `11e29ff1...2306`; `bfly-hull-def` and `bfly-hull-def-cpu` are both
`b251aa3b...35df`.

(in progress: inner-four-tap clamp `keys-1.0-hull4`, three more subjects, cost)
