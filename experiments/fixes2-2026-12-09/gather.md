# Fix round 2 of 2026-12-09, gather lane: a sharper gather away from glints

Ledger row `fix2-gather-2026-12-09`. Owned paths: this file, [gather/](gather/), the switch values
`STREHL_GATHER_KERNEL=keys-1.0-glint|keys-1.0-glint-mean4` (branch `fix2/gather`). Status:
**stopped** (not a candidate default: B3 -3.7 % on the scarab at matched noise; section 4). Code
stays on the branch, default off.

The owner's ask: "a sharper alignment kernel, used away from glints only". The first round's gather
lane ([../fixes-2026-12-09/gather.md](../fixes-2026-12-09/gather.md)) measured that Keys a = -1
(the same four taps as Catmull-Rom) keeps about 7 % more B3 detail at matched noise after
restoration on the butterfly, but multiplies the dark holes beside glints 17x and reads 8 % worse
in B2 at matched ground noise; it stopped under its stop rule.

## 1. Design

**What marks "near a glint": the sample's own 16 taps.** A gathered value rings to black beside a
glint only through the cubic's negative lobe, so only a glint inside the kernel's support (the
4 x 4 taps, two photosites each way) can put a hole at that sample; a glint farther away cannot
reach it through the gather. The rest of the ringing the masters show (the restoration's) is the
same for every gather kernel. So the test reads nothing beyond what the gather reads already: no
mask, no extra pass, no per-frame work, nothing on the thread that feeds the device, and the CPU and
the device evaluate it identically.

**The rule** (`strehl_core::align::glint_keys_a`, device `glint_a` in `fold.wgsl`). `hi` = the
brightest of the 16 taps; the local level `lo` = the smallest of the four nearest taps (the cell the
sample falls in; `keys-1.0-glint`) or their mean (`keys-1.0-glint-mean4`). A glint of height `hi`
pulls a sample of level `lo` down by up to about 0.148 `hi` with Keys a = -1 and 0.074 `hi` with
Catmull-Rom (the 2-D negative lobes), so the sharper kernel is safe only while `hi` is within a few
times `lo`. `n` = the number of ramp ratios `t_i` (geometric from 2 to 8, eight bin centres
`2 * 4^((i + 1/2) / 8)`: 2.18 ... 7.34) with `hi > lo * t_i`; the sample is gathered with Keys'
cubic at `a = -1 + n / 16`. So: `a = -1` where the brightest tap is within about twice the level,
Catmull-Rom's `a = -1/2` beside anything 7.3 or more times the level, and eight steps of 1/16 in
between (a smooth transition: Keys' weights are linear in `a`, a step moves each weight by at most
0.016). A level at or below black (noise on a dark ground or in the darkest subject) gives
Catmull-Rom: there is no level to be sharper against, and the sharper kernel would only lift noise.
The rule is scale-free (ratios, not a fraction of clip), so it marks a glint the same way in a base
frame, in a highlight companion (whose values are in base units, far above clip) and in an
underexposed stack; it needs no noise estimate and no other stage's mask. Every operation is exact
(min, max, sums in a fixed order, correctly rounded products, compares, a multiple of 1/16); the
ramp's f32 literals are the same in both places.

Considered and not used: a fraction of the clip level (misses glints in underexposed stacks and is
meaningless for the companion's units); the glint layer's mask (made after the fold, from the
election; the gather runs before it); the 16 taps' smallest value as the level (the prototype keeps
3-42 % of keys-1.0's B3 power gain on the butterfly, ramps 2:8 to 6:24: it reads textured cells as
glints); a hull clamp (the first round's `keys-1.0-hull4`: binds in texture as much as at glints,
+2-5 % B3 at matched noise).

**Where it applies.** As the first round's switch: the assembled pixel-shift group's gather
(native sites, carried channels, the colour-component green share) and the highlight companion's
pull; demosaiced frames, demoted planes and the gate floor's probe keep Catmull-Rom.

**Prototype (DERIVED, proxy).** [gather/proto.py](gather/proto.py) gathers a linear master's green
(standing in for an assembled channel plane) at the assembly's drifting sub-pixel phase (coverage
scale 0.9932) with each kernel and counts dark ring pixels beside glints as the first round's
`arms.py` does (no restoration). Owner masters, read-only: butterfly
`strehl-1796662060204-26336-0`, green scarab `strehl-1796501579584-8236-0`, life-size weevil
`strehl-1796502948836-8236-1`. B3 power over Catmull-Rom on the bright half of 64 px tiles, dark
ring px:

| Proxy | Catmull-Rom | keys-1.0 | glint (lo4, 2:8) | glint-mean4 (2:8) |
| --- | --- | --- | --- | --- |
| butterfly | 1.000 / 63 | 1.355 / 473 | 1.259 / 63 | 1.285 / 65 |
| scarab | 1.000 / 3102 | 1.338 / 5328 | 1.216 / 3107 | 1.263 / 3159 |
| life-size weevil | 1.000 / 806 | 1.290 / 1244 | 1.198 / 807 | 1.236 / 821 |

keys-1.0's proxy gain on the butterfly (1.355x B3 power) matches the first round's measured
fold-only 1.331x, so the proxy's phase model holds. The lo4 rule holds ring pixels at Catmull-Rom's
count and keeps 64-73 % of keys-1.0's pre-restoration B3 power gain; mean4 keeps 78-81 % for 2-3 %
more ring pixels. Ramps 1.5:6 to 6:24 trade the two as expected (`--ramps`). Both forms were built.

## 2. A defect in the first round's device code

The first round's `fold.wgsl` declared a helper `fn hull(...)` beside the existing entry point
`hull`; WGSL has no overloading, so the shader does not compile (VERIFIED: the new device-free test
`the_fold_shader_compiles_without_a_device` fails on `b1c64f3db`'s shader with "redefinition of
`hull`" and passes on this branch's). Under `STREHL_GPU_FOLD=auto` the CLI then folds on the CPU
with a one-line note, so every first-round render ran the CPU fold and its "GPU and CPU fold
byte-identical with keys-1.0 / hull / hull4 on" compared the CPU fold with itself. Its numbers stand
(the CPU fold is the reference); its device kernels had never run. The strehl-gpu tests that would
have exercised the device are `#[ignore]` without a GPU, which is why the default test run passed.
This branch renames the helper (`cubic_hull`), factors the two 16-tap device pulls into one
`cubic_pull` (kernel 0 reads and adds exactly as before) and computes the hull ranges only for the
hull kernels (the first round's code computed them for every kernel, the default included).

## 3. Results

**Identities.** Worktree `C:\strehl-wt\gather2`, branch `fix2/gather` from `967da548c` (the first
round's `b1c64f3db` cherry-picked, then this lane's commit). Release builds
`cargo build --release --locked -j 8 -p strehl-cli --bin strehl`, NASM as the protocol says,
`CARGO_TARGET_DIR=C:\strehl-scratch\sw\fix2-gather`: `strehl-g1.exe` (this lane's kernels plus the
audit's default-off `STREHL_AUDIT_COVER_MAP` patch `c7de294ab` in the working tree, for the single
planes only; never committed) for every render below, and `strehl-final.exe` (the committed branch)
for the identity checks. Renders through [gather/render.py](gather/render.py) and
[gather/batch.sh](gather/batch.sh) (the first round's driver: desktop environment, GPU fold auto, a
private `STREHL_CACHE_DIR` per capture and per kernel, so each kernel arm solves its own map; one
render per hold of render.lock), queue `C:\strehl-scratch\sw\fix2-gather\q\q1.txt`. Captures
(read-only; listings hashed before and after): butterfly `stack-1796648455445-2293`, green scarab
`stack-1796268703331-23913`, close weevil `stack-1795476520452-8651`; tiles, planes and pairs are
the audit's (`experiments/audit-2026-12-08/merge/results/<subject>-tiles.json`).

**Switch off is the current default's bytes (VERIFIED).** `strehl-g1.exe` without the switch renders
the butterfly `3b5c42fe67c6`, scarab `7b7dcaf45b40` and close weevil `769d42ffb5b3`: the edges lane's
hashes for the same defaults (`experiments/fixes-2026-12-09/edges.md`, gate 1, now main's default).
Fold-only butterfly `eafc98aafa53` and the single planes (`bfly-p18 71b5ffd68f00`,
`bfly-p19 bcaed214a13b`, ...) are the audit's hashes. Every render's log says
`gpu fold : ON ... bit-identical to the CPU fold` (the device self-test passed on the new shader).

**keys-1.0 reproduces the first round on current main (VERIFIED):** butterfly default subject B3
power 1.331x Catmull-Rom's, 623 dark ring pixels against 35 (the first round: 1.331, 623 / 36); B3
gain at matched U +7.8 % [+4.9, +10.7] (the same).

### 3.1 Butterfly

`arms.py` (absolute band power, ratio to Catmull-Rom on the audit's 82 subject / 50 ground tiles;
plants blur / noise / self behave as documented) and dark ring pixels (`arms.py`'s definition:
ring 1-3 px around glints at least 0.5 of the 99.99th percentile, dark at most 0.25 of the 9 x 9
median of the Catmull-Rom arm):

| Arm | subject B1 / B2 / B3 power | ground B1 / B2 / B3 power | dark ring px |
| --- | --- | --- | --- |
| fold only: Catmull-Rom | 1 | 1 | 49 |
| fold only: keys-1.0 | 1.044 / 1.188 / 1.331 | 0.983 / 1.120 / 1.334 | 310 |
| fold only: keys-1.0-glint | 1.055 / 1.122 / **1.209** | 1.014 / 1.031 / **1.093** | **50** |
| default: Catmull-Rom (0.67 px) | 1 | 1 | 35 |
| default: Catmull-Rom at 0.60 px | 1.016 / 1.025 / 1.063 | 0.978 / 0.992 / 0.966 | 65 |
| default: keys-1.0 (0.70 px) | 1.066 / 1.214 / 1.331 | 0.991 / 1.140 / 1.387 | 623 |
| default: keys-1.0-glint (0.70 px) | 1.075 / 1.146 / 1.226 | 1.030 / 1.046 / 1.112 | 45 |
| default: keys-1.0-glint-mean4 (0.70 px) | 1.082 / 1.179 / 1.266 | 1.012 / 1.084 / 1.293 | 62 |

- **The gather itself adds no ring (MEASURED):** fold only, the glint arm has 50 dark ring pixels
  against Catmull-Rom's 49 (zeros 15 against 13; keys-1.0 310 and 53), while keeping 63 % of
  keys-1.0's B3 power gain on the subject (the proxy predicted 73 %).
- **It is no longer SNR-neutral subject against ground:** it gathers the dark ground mostly with
  Catmull-Rom (the four nearest taps hold a value at or below black), so the ground's B3 moves 1.09x
  where the subject's moves 1.21x (keys-1.0: 1.33x both).

### 3.2 Matched noise: the restoration frontier (MEASURED)

As the first round: the audit's `merge/bt.py` through [gather/btcfg.py](gather/btcfg.py) (detail
transfer T of each master against the two RAW planes either side of each tile's focus, U = master
power that is not the planes' detail in plane-noise units, ground P_M / N on the ground tiles), then
[gather/frontier.py](gather/frontier.py) (paired bootstrap over tiles, 2000 draws, 90 %): Catmull-Rom's
frontier is the straight line through its default and a sharper restoration target (butterfly 0.67 ->
0.60 px; scarab and close weevil 0.70 -> 0.63 px, the default there being the widest target), and an
arm's gain is its T over the frontier's T at the arm's own noise. Single planes rendered alone through
the stack's own map at its full coverage, Catmull-Rom, restoration off ([gather/planes.sh](gather/planes.sh)),
the audit's 12 / 17 / 17 planes. Controls (`summarize.py`, every subject): the blur plant lowers T in
every band (butterfly B3 1.215 -> 1.045), the noise plant raises U and leaves T (B3 U 0.61 -> 1.61),
the blend plant lowers T, the self plant reads U about 0, and the ground carries no common signal (B3
S / N 0.005 / 0.018 / ...).

| Subject (tiles) | Arm | B3 at matched U | B2 at matched U | T B3 / U B3 | ground B3 / B2 P_M / N |
| --- | --- | --- | --- | --- | --- |
| butterfly (81) | Catmull-Rom 0.67 | | | 1.215 / 0.61 | 0.105 / 0.141 |
| | Catmull-Rom 0.60 | | | 1.445 / 1.12 | 0.108 / 0.141 |
| | keys-1.0 | +7.8 % [+4.9, +10.7] | +3.1 % [+0.1, +7.1] | 1.409 / 0.81 | 0.143 / 0.204 |
| | **keys-1.0-glint** | **+7.2 % [+4.9, +9.7]** | **+4.2 % [+1.6, +8.2]** | 1.378 / 0.76 | 0.102 / 0.137 |
| | keys-1.0-glint-mean4 | +7.4 % [+4.7, +10.2] | +3.7 % [+0.9, +7.7] | 1.390 / 0.78 | 0.133 / 0.186 |
| scarab (20) | Catmull-Rom 0.70 | | | 1.631 / 4.49 | 0.198 / 0.348 |
| | Catmull-Rom 0.63 | | | 1.919 / 6.14 | 0.209 / 0.331 |
| | keys-1.0 | -3.2 % [-8.6, +1.6] | +0.1 % [-1.2, +1.5] | 1.815 / 5.90 | 0.236 / 0.483 |
| | **keys-1.0-glint** | **-3.7 % [-7.3, -0.7]** | **+0.0 % [-0.7, +0.9]** | 1.808 / 5.91 | 0.172 / 0.304 |
| | keys-1.0-glint-mean4 | -4.2 % [-8.4, -0.7] | -0.0 % [-0.9, +1.1] | 1.868 / 6.32 | 0.225 / 0.442 |
| close weevil (21) | Catmull-Rom 0.70 | | | 0.758 / 2.40 | 0.082 / 0.117 |
| | Catmull-Rom 0.63 | | | 0.782 / 3.07 | 0.084 / 0.119 |
| | keys-1.0 | +7.9 % [-1.3, +13.2] | +6.7 % [+2.6, +9.4] | 0.859 / 3.48 | 0.137 / 0.150 |
| | **keys-1.0-glint** | **+5.9 % [-2.1, +10.9]** | **+5.6 % [+2.4, +7.8]** | 0.841 / 3.45 | 0.080 / 0.128 |
| | keys-1.0-glint-mean4 | +6.7 % [-1.9, +12.1] | +5.7 % [+2.3, +8.4] | 0.848 / 3.46 | 0.128 / 0.154 |

Caveats, as in the first round: the scarab's B3 is noise-heavy (bias N / 2S = 0.31 against 0.09 on
the butterfly and 0.05 on the close weevil) and its default target is already beyond the Detail
budget; the close weevil's frontier is nearly flat (T 0.758 -> 0.782), so a small T difference reads
as a large gain and the interval is wide. The planes are the audit's bytes and the def rows move
from the audit's only by the restoration noise gate (butterfly B3 T 1.219 -> 1.215).

- **The glint rule costs almost none of keys-1.0's matched-noise gain** where keys-1.0 has one
  (butterfly 7.2 against 7.8 %, close weevil 5.9 against 7.9 %, both B3), and on the butterfly it
  gains more in B2 (+4.2 against +3.1 %): the sharper kernel was only ever buying detail away from
  glints and off the dark ground.
- **It does not rescue the scarab**, where keys-1.0 itself loses to the restoration's own sharpening
  at matched subject noise (-3.2 %; round 1 -3.2 %): on a noise-heavy B3 the measured-noise Wiener
  restoration is the more efficient sharpener, and a fixed kernel lobe cannot beat it there.

### 3.3 Rings beside glints (MEASURED)

`arms.py`'s count is a threshold count (dark = at most 0.25 of the Catmull-Rom arm's 9 x 9 median), so
any sharper rendering pushes pixels sitting just above 0.25 across it. [gather/ringdepth.py](gather/ringdepth.py)
splits it by depth, [gather/holediff.py](gather/holediff.py) says which pixels change:

| Subject | Arm | dark <= 0.25 | <= 0.15 | <= 0.10 | <= 0.05 | deficit |
| --- | --- | --- | --- | --- | --- | --- |
| butterfly | Catmull-Rom 0.67 | 33 | 8 | 4 | 3 | 3.19 |
| | Catmull-Rom 0.60 | 62 | 10 | 6 | 5 | 4.63 |
| | keys-1.0 | 615 | 214 | 131 | 78 | 65.85 |
| | **keys-1.0-glint** | **42** | **9** | **5** | **4** | **3.50** |
| | keys-1.0-glint-mean4 | 59 | 8 | 5 | 5 | 4.20 |
| scarab | Catmull-Rom 0.70 | 741 | 185 | 75 | 26 | 53.52 |
| | Catmull-Rom 0.63 | 946 | 239 | 90 | 26 | 67.87 |
| | keys-1.0 | 2231 | 833 | 451 | 245 | 257.33 |
| | **keys-1.0-glint** | **883** | **225** | **78** | **27** | **62.78** |
| | keys-1.0-glint-mean4 | 1007 | 256 | 91 | 30 | 72.32 |
| close weevil | Catmull-Rom 0.70 | 29 | 26 | 24 | 21 | 38.71 |
| | Catmull-Rom 0.63 | 32 | 28 | 27 | 24 | 46.11 |
| | keys-1.0 | 47 | 38 | 33 | 28 | 77.87 |
| | **keys-1.0-glint** | **36** | **28** | **24** | **23** | **43.18** |
| | keys-1.0-glint-mean4 | 36 | 31 | 24 | 23 | 47.37 |

(The deficit is the ring's summed darkness below a quarter of the local median, in units of that
median.) Fold only on the butterfly the glint gather adds none (50 against 49 at <= 0.25).

- **Deep notches are Catmull-Rom's:** at <= 0.10 of the local median the glint arm has 5 / 78 / 24
  against Catmull-Rom's 4 / 75 / 24 (keys-1.0: 131 / 451 / 33). The owner's "rings no worse than
  Catmull-Rom's" holds for the holes keys-1.0 made (VERIFIED visually at 6x:
  `bfly-hole-x6087-y1871-zoom.png`, panels Catmull-Rom, glint, glint-mean4, keys-1.0).
- **The threshold count rises 19-29 %** (butterfly 33 -> 42, scarab 741 -> 883, close weevil 29 ->
  36), and `holediff.py` says what these are (butterfly, scarab): pixels Catmull-Rom already draws at
  0.25-0.32 of the local median (interquartile), made 10-17 % darker (median arm / Catmull-Rom 0.91
  butterfly, 0.83 scarab), 92-95 % of them 1.5-4 px from the glint and more than half of the scarab's
  (57 %) beyond 2.5 px, past the gather's two-photosite reach. That is the signature of a sharper
  rendering, not of the gather's lobe: Catmull-Rom restored to 0.60 / 0.63 px moves the same kind of
  pixels the same way (ratio 0.90, same distances) and more of them (65 / 946 / 32). The glint arm's
  restoration re-fits to the sharper gather (0.70 px against Catmull-Rom's 0.67 on the butterfly).
- **mean4** keeps a little more texture gain but more darkening (deficit above the lo4 form on every
  subject, scarab 1007 / 72.3); lo4 is the better form.

### 3.4 B2 at matched ground noise: explained, and avoided

The first round read keys-1.0's B2 8 % worse at matched ground noise and ARGUED a cause (gathered
values clamped at zero on a black ground, bending the noise). Two findings:

- **The clamp is not the cause (DERIVED).** [gather/groundsim.py](gather/groundsim.py) gathers white
  noise near black at the assembly's drifting phase with each kernel, rounds and clamps at zero as the
  CFA writeback does, and averages 8 frames: keys-1.0 / Catmull-Rom band power is 1.10 / 1.21 / 1.28
  (B1 / B2 / B3) clamped at mu = 0 against 1.07 / 1.22 / 1.29 unclamped, and the clamp's effect
  vanishes by mu = 2 sd. It cannot make the first round's ground B1 1.36x.
- **It was the restoration amplifying the sharper gather's ground noise (MEASURED on current main).**
  Since this morning the restoration's noise gate (edges lane, now default) leaves the ground at its
  fold-only noise: keys-1.0's restored ground B1 power is 0.991x Catmull-Rom's (the first round, before
  the gate: 1.36x), equal to its fold-only 0.983x. What remains on the ground is the sharper gather's
  own noise lift (fold only B2 1.12x, B3 1.33x power), which the gate passes through.
- **Consequence for the instrument:** with the gate the ground no longer moves along Catmull-Rom's
  restoration frontier (B3 0.105 -> 0.108, B2 0.141 -> 0.141 from 0.67 to 0.60 px on the butterfly), so
  "gain at matched ground noise" by interpolation along that line is undefined (`frontier.py` prints
  numbers with intervals spanning hundreds of per cent); it is not reported. Read directly instead.
- **The glint arm avoids it (MEASURED):** it gathers the dark ground with Catmull-Rom (the four nearest
  taps sit at or below black), so its ground noise is at or below Catmull-Rom's default on every subject
  (butterfly B3 / B2 0.102 / 0.137 against 0.105 / 0.141; scarab 0.172 / 0.304 against 0.198 / 0.348)
  while its subject T is higher. keys-1.0 and the mean4 form raise it (butterfly B2 0.204 and 0.186).

## 4. Verdict: stopped under the stop rule

The stop rule: a candidate keeps at least about 3 % B3 at matched noise on every subject, with ring
counts no worse than Catmull-Rom's and B2 not worse beyond its interval.

| Subject | B3 at matched U | B2 at matched U | deep ring px (<= 0.10) vs Catmull-Rom | dark ring px (<= 0.25) vs Catmull-Rom |
| --- | --- | --- | --- | --- |
| butterfly | +7.2 % [+4.9, +9.7] | +4.2 % [+1.6, +8.2] | 5 vs 4 | 42 vs 33 (Catmull-Rom at 0.60 px: 62) |
| scarab | **-3.7 % [-7.3, -0.7]** | +0.0 % [-0.7, +0.9] | 78 vs 75 | 883 vs 741 (0.63 px: 946) |
| close weevil | +5.9 % [-2.1, +10.9] | +5.6 % [+2.4, +7.8] | 24 vs 24 | 36 vs 29 (0.63 px: 32) |

- **B3 fails on the scarab** (its interval excludes +3 %, and zero), so `keys-1.0-glint` is **not a
  candidate default**; the mean4 form fails the same way (-4.2 %).
- **Rings: the glint rule does what the owner asked of it.** keys-1.0's notches beside glints are gone
  (deep notches at Catmull-Rom's count on every subject; fold only, the gather adds no dark ring pixel
  at all); the threshold count's 19-29 % rise is marginal pixels darkened by the sharper restored
  rendering, fewer than Catmull-Rom sharpened to its frontier's next point makes (section 3.3).
- **B2 is not worse anywhere** (+4.2 / +0.0 / +5.6 % at matched U), and the first round's "-8 % at
  matched ground noise" is explained (the restoration amplifying a sharper gather's ground noise,
  removed since by the restoration noise gate) and avoided (the glint arm's ground is Catmull-Rom's,
  section 3.4).

So the glint-aware selection fixes keys-1.0's ringing at almost no cost to its gain, but the gain
itself is subject-dependent: real on the butterfly (and probably the close weevil), absent on the
noise-heavy scarab, where the restoration's own sharpening is the better use of the same noise. The
first round's conclusion stands with one correction: what limits the sharper gather is no longer its
ringing but the scarab's B3, where no linear kernel can beat the measured-noise restoration.

What would change it (not done, outside this lane's scope): a selection that also returns to
Catmull-Rom where the band is noise-limited would need the injected noise model at the gather (per
plane and level) and a per-cell signal estimate the gather does not have; the restoration already
holds both, so the place for a scarab-safe gain is the restoration's target, not the gather.

## 5. Expected cost (ARGUED; not timed)

Per gathered sample of an assembled group, with the switch on: one pass over the same 16 taps for
their largest value (cache-resident: the sum reads the same addresses), the four nearest taps' smallest
value, eight correctly rounded products and compares, and Keys' weights at a run-time `a` (the same
operations as keys-1.0's). CPU: a 16-float copy, 18 min/max, 8 compares on top of the 16
multiply-adds, plausibly 30-60 % more arithmetic in the gather's inner loop; device: the same in the
gather and the companion pull. Switched off the device evaluates two uniform branches per sample
(`k >= 5`, `k == 3 || k == 4`) and no longer computes the first round's hull ranges for every kernel;
the CPU default path is the old row kernel, unchanged. Wall times of single renders under other lanes'
load (not a timing): butterfly default 264 s (during a cargo build), glint 90.9 s, keys-1.0 85.7 s,
mean4 97.7 s; nothing gross. Rule 51's timing is owed only if a later lane revives it.

## 6. Checks

- **Device = CPU (VERIFIED):** butterfly default with `keys-1.0-glint`, GPU fold (log: `gpu fold : ON,
  NVIDIA GeForce RTX 5090 ... bit-identical to the CPU fold`) `51fc958c6575` and with
  `STREHL_GPU_FOLD=off` (log: `gpu fold : off (CPU fold ...)`) `51fc958c6575`; `keys-1.0-glint-mean4`
  `79776a4b98de` both ways. The first round's equivalent claim compared the CPU fold with itself
  (section 2).
- **The committed branch is the measured code (VERIFIED):** `strehl-final.exe` (branch head
  `a48782ff4`, no audit patch) renders the butterfly default `3b5c42fe67c6` and the glint arm
  `51fc958c6575`, the `strehl-g1.exe` bytes.
- **Byte-freeze, switch off (VERIFIED):** `STREHL_FREEZE_REQUIRE=1 cargo test --release --locked -j 8
  -p strehl-cli --test byte-freeze` on the branch, under render.lock ([gather/freeze.py](gather/freeze.py)):
  `Compiling strehl-cli`, 5 passed, exit 0.
- `cargo test --locked -j 8 -p strehl-core`: `Compiling strehl-core`; lib 865 passed, 0 failed, 6
  ignored; every other target passed (the new
  `glint_aware_gather_steps_from_keys_to_catmull_rom_beside_glints` and the extended
  `gather_cubic_kernels_keep_the_row_kernels_contract`, which checks every kernel's gather against the
  row kernel bit for bit, including values below black and glints).
- `cargo test --locked -p strehl-gpu`: the new `the_fold_shader_compiles_without_a_device` passes (it
  fails on `b1c64f3db`'s shader with "redefinition of `hull`"); the device tests, release,
  `--test-threads=1`: fold 5, group-check 3, group-check-faults 3, group-check-lost 1, convolve 1, all
  passed (run in parallel, group-check-faults lost 2 to tests sharing global slots; serial they pass).
- `cargo test --locked -p strehl-cli --lib`: 504 passed, 13 failed, 26 ignored: the same 13
  private-corpus / environment tests recorded failing before this round (`gatefloor` native probes,
  `m194f` / `m194g` bridges; edges.md section 6).
- clippy `-D warnings` on strehl-core, strehl-gpu and strehl-cli: 78 pre-existing findings, none on a
  changed line ([gather/mine.py](gather/mine.py) filters the findings to the diff's hunks); `cargo fmt
  -- --check`: clean on the changed files.
- Captures: the listings (name, size, mtime) of the four captures hash `a83775acf40c` before and after.

## 7. Crops

`C:\strehl-scratch\sw\shared\fix2-gather` ([gather/crops.py](gather/crops.py), the first round's
display: linear RGB over the default render's tone white, times the gain (x1 and x8), clipped, sRGB
curve, the same for every arm; 192 px native crops and side-by-side strips, arms Catmull-Rom / keys-1.0-glint / keys-1.0): glints at butterfly
(6015, 1799), (7125, 2482); scarab (2603, 4399), (5969, 3386); close weevil (5253, 4468); fine texture
at butterfly (1056, 32), scarab (4640, 2592), close weevil (9376, 416). The `*-hole-*-zoom.png` files
are 6x nearest-neighbour enlargements around the deepest keys-1.0 notches, for inspection only (not
native). Read: keys-1.0's black notches beside glints are absent in the glint arm, which looks like
Catmull-Rom there and like keys-1.0 in the texture strips.

## 8. Open

- The rule stays on `fix2/gather`, default off; not merged to main (not a candidate).
- The shader defect fix (section 2) matters only to whoever revives `STREHL_GATHER_KERNEL`; the
  shipped default never used the broken helper. The shader-compiles test is worth keeping with any
  future fold.wgsl change (it is on the branch only).
- A scarab-safe sharpening gain belongs in the restoration target (which holds the noise model), not
  in the gather; not attempted here.
- Rule 51 timing owed if revived.
