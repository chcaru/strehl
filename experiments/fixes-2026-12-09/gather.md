# Fix round 2026-12-09, gather lane: a sharper gather for four-shot assembly

Ledger row `fix-gather-2026-12-09`. Owned paths: this file, [gather/](gather/), the switch
`STREHL_GATHER_KERNEL` (on branch `fix/gather-kernel`). Status: **stopped under the stop rule**
(author-run, 2026-12-09): the gather's loss is measured; no sharper gather keeps measurably more B3
after restoration on every subject without more ringing at glints (section 5). No candidate default.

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

`STREHL_GATHER_KERNEL=catmull-rom|keys-0.75|keys-1.0|keys-1.0-hull|keys-1.0-hull4` (default
`catmull-rom`; the last two clamp the keys-1.0 sum to the range of its 16 taps / its 4 nearest taps,
section 3): the four-tap cubic of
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
default-off `STREHL_AUDIT_COVER_MAP` patch `c7de294ab`, branch only; single planes), then
`strehl-hull.exe` and `strehl-hull4.exe` as the clamped forms were added (each renders the earlier
kernels' bytes: `bfly-k1-def-cpu` from `strehl-hull.exe` matches `bfly-k1-def` from `strehl-k1.exe`),
and `strehl-final.exe` (the branch code rebased on `1dbc7cb27`, for the checks). Renders through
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
- **On the full masters** (`--depth=<default render's result.depth.tif>`: each block takes the
  placement of its in-focus plane from the depth map; blocks whose cells span more than one plane are
  skipped): keys-1.0 / Catmull-Rom B3 power 1.365 fold only and 1.354 restored against 1.348 predicted;
  per-bin correlation with the prediction 0.44-0.46 (weaker than on one plane: many planes and an
  uncertain in-focus plane per block). So the model also holds where the fold mixes planes.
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

The same with a paired bootstrap over tiles (`python gather/frontier.py <bt out> def def-s060 <arms>`,
2000 draws, 90 %; subject and ground tiles resampled, every arm on the same draw; the inner-four-tap
clamp `keys-1.0-hull4` added from a second bt run on the same tiles and planes, merged by tile):

| Arm | B3 gain at matched U | at matched ground | B2 gain at matched U | at matched ground |
| --- | --- | --- | --- | --- |
| keys-1.0 | +7.8 % [+4.9, +10.7] | +6.7 % [+3.9, +9.3] | +2.7 % [-0.4, +6.8] | -8.2 % [-14.3, -4.5] |
| keys-1.0-hull | +3.9 % [+1.4, +6.3] | +5.1 % [+2.5, +7.8] | +1.7 % [-0.8, +4.8] | -7.4 % [-14.0, -3.8] |
| keys-1.0-hull4 | +3.3 % [+0.8, +5.8] | +5.0 % [+2.2, +7.3] | +1.2 % [-1.2, +4.3] | -9.1 % [-15.5, -5.3] |

So the gain is real after restoration but small: **about 7 % B3 detail amplitude at matched noise for
keys-1.0 and 3-5 % for the clamped forms** (MEASURED on one subject; the frontier is a straight-line
interpolation between two Catmull-Rom points). In B2 there is no gain on the subject, and on the dark
ground the kernels cost B2 noise that the restoration's target does not (ground B1 power rises 1.36x
under keys-1.0 although the kernels are flat there: the ground sits at black, where gathered values are
clamped at zero, so the ground is a bent noise instrument for a kernel with bigger negative lobes;
ARGUED). The kernel is a different sharpening shape, not a free lunch. It is much less than the fold-only 13 % amplitude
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
`b251aa3b...35df`; `bfly-hull4-def` and `-cpu` both `b92b5595...24a7`.

**The clamped forms.** `keys-1.0-hull` clamps each gathered value to the range of its 16 taps;
`keys-1.0-hull4` to the range of the four nearest (the cell the position falls in), the tighter and
usual anti-ringing clamp. Both are nonlinear only where they bind. On the butterfly default: dark ring
pixels 119 (hull) and 75 (hull4) against 36 (Catmull-Rom) and 66 (Catmull-Rom sharpened to the same
ground noise); matched-noise B3 gain +3-5 % (table above).

### 4. Three more subjects (MEASURED)

Same arms and instruments: the scarab (`stack-1796268703331-23913`) and the close weevil
(`stack-1795476520452-8651`) with the audit's tiles and 17 single planes each (rendered as for the
butterfly, [gather/planes.sh](gather/planes.sh)), the Catmull-Rom frontier through the default target
(0.70 px on both) and 0.63 px; the life-size weevil (`stack-1795460665629-8651`, no audit tiles) with
tiles chosen by the audit's `merge/tiles.py` on its default render (10 subject, 491 ground tiles) and
`arms.py` only (no planes). Kernel arms' maps are byte-identical to the Catmull-Rom arm's (scarab,
`md5sum`).

Matched-noise B3 gain over Catmull-Rom's frontier (`frontier.py`, paired bootstrap, 90 %):

| Subject (tiles) | Arm | at matched U | at matched ground | B2 at matched U |
| --- | --- | --- | --- | --- |
| butterfly (81) | keys-1.0 | +7.8 % [+4.9, +10.7] | +6.7 % [+3.9, +9.3] | +2.7 % [-0.4, +6.8] |
| | keys-1.0-hull | +3.9 % [+1.4, +6.3] | +5.1 % [+2.5, +7.8] | +1.7 % [-0.8, +4.8] |
| | keys-1.0-hull4 | +3.3 % [+0.8, +5.8] | +5.0 % [+2.2, +7.3] | +1.2 % [-1.2, +4.3] |
| scarab (20) | keys-1.0 | -3.2 % [-8.6, +1.6] | +8.2 % [+4.5, +10.8] | +0.1 % [-1.2, +1.5] |
| | keys-1.0-hull | -3.1 % [-7.1, +0.5] | +6.3 % [+2.5, +8.9] | -0.4 % [-1.5, +0.8] |
| | keys-1.0-hull4 | -3.8 % [-7.8, -0.4] | +7.7 % [+3.9, +10.0] | -0.8 % [-2.0, +0.5] |
| close weevil (21) | keys-1.0 | +7.4 % [-0.7, +12.2] | +9.3 % [+2.6, +15.0] | +5.9 % [+1.5, +8.6] |
| | keys-1.0-hull | +3.2 % [-3.0, +6.1] | +4.9 % [+0.9, +8.5] | +5.3 % [+1.7, +7.0] |
| | keys-1.0-hull4 | +2.1 % [-4.1, +4.6] | +3.7 % [-0.2, +7.0] | +4.8 % [+1.2, +6.4] |

Caveats: the scarab's B3 is noise-heavy (bias N / 2S = 0.31 against 0.09 on the butterfly); the close
weevil's frontier is nearly flat (T 0.764 -> 0.798 from 0.70 to 0.63 px), so a small T difference
reads as a large gain there; the ground reading is bent near black (section 3), and it is the instrument
that favours the kernels on every subject.

Fold only and ringing (`arms.py`, `holes.py`; dark ring pixels beside glints):

| Subject | keys-1.0 / Catmull-Rom fold only: subject B3 / ground B3 power | dark ring px: Catmull-Rom / keys-1.0 / hull / hull4 (default arms) |
| --- | --- | --- |
| butterfly | 1.331 / 1.334 | 36 / 623 / 119 / 75 |
| scarab | 1.366 / 1.181 | 751 / 2254 / 1500 / 1352 |
| close weevil | 1.318 / 1.196 | 29 / 48 / 48 / 45 |
| life-size weevil | 1.346 / 1.227 | 138 / 482 / 369 / 289 |

Crops (native strips at 192 px, x1 and x8 gain, one display transform):
`C:\strehl-scratch\sw\shared\gather\bfly-glint-x{6012-y1795,7124-y2487,5026-y3232}[-g8]-strip.png`
(Catmull-Rom, keys-1.0, hull); 6x pixel-replicated zooms of the cells with the most keys-1.0 holes,
for inspection only: `bfly-hole-*-zoom.png`, `scarab-hole-*-zoom.png` (Catmull-Rom, hull or hull4,
keys-1.0). On the butterfly keys-1.0 puts black-blue notches on the dark side of bright scales that
the other two do not; on the scarab the three are indistinguishable at 6x.

**Placebo / flat control.** Switch off is byte-identical to the audit's renders (a null arm with no
effect at all); a single plane at phase (0, 0) reads the same through both kernels (0.996 / 1.010,
section 1); the ground tiles carry no common signal (bt S / N 0.005-0.020 in B3). The plants (blur 0.4
px, noise, blend, self) move T and U as the audit documents on every subject.

### 5. Verdict: stopped under the stop rule

No candidate keeps measurably more B3, on every subject, without more ringing:

- **keys-1.0** keeps the most (B3 +7-8 % amplitude at matched subject noise on the butterfly and the
  close weevil) but not on the scarab (-3 %), and it multiplies the dark ring pixels beside glints by
  1.7-17x, visibly on the butterfly. It fails the ringing condition.
- **keys-1.0-hull4** (the ring-safe form) holds ringing to 1.6-2.1x Catmull-Rom's (Catmull-Rom
  sharpened to the same ground noise reaches 1.8x on the butterfly), but its matched-noise B3 gain is
  +3.3 %, -3.8 % and +2.1 % on the three subjects with planes: not measurable as a gain. **keys-1.0-hull**
  is the same within noise.
- Lanczos-3 was not built: its DERIVED B3 is keys-1.0's (0.897 against 0.901) at 2.25x the taps, so it
  would carry keys-1.0's ringing at more cost.

Why: a linear gather does not change per-frequency SNR (MEASURED fold only: subject and ground rise
together), and the restoration re-fits to whichever gather it is given (it picks a softer target,
0.70 against 0.67 px, on the butterfly). What survives is the phase modulation a global restoration
cannot undo; it is worth a few per cent of B3 amplitude, below what the scarab's noise and the glints'
ringing allow. The review's expectation (prior art: BUILD-SHARP and STREHL_OPTICAL_RESTORE_GATHER near
null) holds. No candidate default, so no rule-51 timing was run; the kernels cost the same 16 taps as
Catmull-Rom (ARGUED), the clamps add 16 or 4 min/max per sample.

What the audit's row 5 should now read: the Catmull-Rom gather costs 15-21 % of B3 amplitude before
restoration (DERIVED, model validated by MEASURED per-phase ratios), not about a quarter, and a
sharper four-tap kernel recovers about 13 % of it before restoration but only 0-8 % after, at matched
noise, subject-dependent.

## Code and checks

The switch is on branch **`fix/gather-kernel`** (`b1c64f3db`, on top of `1dbc7cb27`), not on main: the
lane stopped, and the device gather as written computes the clamp ranges for every kernel, so its
default path would need a guard and a rule-51 timing before it could ship. Checks on that code:

- `cargo test --locked -j 8 -p strehl-core`: every target passed, 0 failed (lib 864 passed, 6
  ignored; the new `gather_cubic_kernels_keep_the_row_kernels_contract` checks names, the Keys closed
  form, Catmull-Rom bit identity with the old row kernel and a cell-by-cell bit-exact gather for every
  kernel); `-p strehl-gpu` passed; `-p strehl-cli --lib --bins --tests`: 503 passed, 13 failed, all
  private-corpus or environment-dependent (`m194f`/`m194g` controls, `native-green-probe`; other lanes'
  runs leave the same retained temp dirs). The `native-cfa-develop` example does not compile on
  `origin/main` either (`image_out::Tone` lacks `body`).
- clippy: the three crates carry pre-existing findings that fail `-D warnings` without this change;
  `clippy --message-format=short` reports 96 findings, none in the changed lines.
- fmt-mine: 0 hunks in my changes in every touched file.
- Byte-freeze (VERIFIED): `STREHL_FREEZE_REQUIRE=1 cargo test --release --locked -j 8 -p strehl-cli
  --test byte-freeze` under render.lock, "Compiling strehl-cli" seen, 5 passed, exit 0.
- GPU / CPU fold (VERIFIED): with the switch off the final build (`strehl-final.exe`, the branch code
  on `1dbc7cb27`) renders the butterfly default `1ec38ca1...8123` on both folds (the audit's hash);
  with it on, see section 3.
- `scripts/check-defaults.py`: `STREHL_GATHER_KERNEL` declared (control, default catmull-rom,
  verified measured); the same 14 undeclared + 1 quality-off failures as before.
