# glint-ship lane: the glint layer's restoration, its cost cut keeping pixels, rule 51 timings

Lane brief (root, 2026-12-08): pick the layer's restoration between `on` and `split` with glint size
and the rims lane's frame-anchored gate; cut the layer's cost while keeping its pixels (restore only
where the mask reads, make the CPU fold's per-frame work proportional and off the fold thread); time
it under rule 51 on the scarab and the f/8 butterfly. `DEFAULT_ON` stays `false` in every commit;
the root flips it.

## Verdict

- **Restoration: `split` at its default cap 4** (`STREHL_GLINT_LAYER_RESTORE=split`). It has the
  smallest glint size of the arms that keep the fine band (1.164 on the scarab, against `on` 1.230
  and cap 8 1.172). It passes the frame-anchored gate on the scarab and the wing with that run's
  instrument checks passing, and it passes gs3b's gates that still apply.
- **The cut keeps every pixel.** On both folds the masters equal the uncut code's and the published
  hashes bit for bit (section 3).
- **Timings:** Off against `split4` (cut), the same build, medians: the layer costs **+2.0 % to +4.4 %**
  on both subjects, both folds, first and later render. The cut took the scarab's later render
  from +6.9 % to +4.0 % on the GPU fold and from +6.0 % to +2.9 % on the CPU fold (section 4).
- **Recommendation: within the owner's 5 % rule on every measured cell, the root can flip
  `DEFAULT_ON` with `RESTORE=split` (cap 4) as the layer's default restoration.** Two things go with
  the flip. `STREHL_GLINT_LAYER_RESTORE`'s default becomes `split`; it is `on` today, and every
  timed layer arm here set `split` explicitly. Byte-freeze must be rerun in that commit, and any row whose
  stack has glints re-baselined. The weakest evidence is the wing's `all` sample, which
  needed a post-hoc exclusion (section 1); the wing's `w` sample passes without one.

## Setup

- Worktree `C:\strehl-wt\glint-ship` on `sw/glint-ship` from `c570887ca`.
- Builds: `cargo build --release --locked -j 8 -p strehl-cli`, "Compiling strehl-cli" seen, exit 0
  each time. Four builds, all from this lane's tree:

  | Build | sha256 | What |
  | --- | --- | --- |
  | 1 | `0ef806d9931f` | the cut, first version (list 1) |
  | 2 | `9bcf135d34de` | + step traces in the carried restoration (lists 2, 3) |
  | 3 | not used for results | + the layer's tiles restored beside the picture's channel |
  | 4 | `80d9d6c61661` | build 3 after rustfmt and clippy fixes; the committed code (`e15597ef9`); lists 4 and all timings |

- Renders: [glint-ship/render.py](glint-ship/render.py), the rims harness. Every `STREHL_*`
  cleared, then `STREHL_PIXEL_SHIFT=remosaic`, a private `STREHL_CACHE_DIR` per capture, 32 rayon
  and pyramid workers. [glint-ship/batch.sh](glint-ship/batch.sh) took `render.lock` for each
  render (one render per hold) and waited while `host-quiet.lock` was held. 134 renders, all exit 0 (plus the timed runs, section 4)
  ([results/renders.txt](glint-ship/results/renders.txt), lists in
  [results/](glint-ship/results/)). None while the owner was gaming.
- Arms: `off` = `STREHL_GLINT_LAYER=off`; `on` = `=depth`, `RESTORE=on`; `split4` = `=depth`,
  `RESTORE=split` (cap 4, the default); `split8` = `split` with `STREHL_GLINT_LAYER_SPLIT_CAP=8`.
  `-uncut` adds `STREHL_GLINT_LAYER_CUT=off`; `-cpu` adds `STREHL_GPU_FOLD=off`.
- Subjects: scarab S1 `stack-1796268703331-23913`; dragonfly wing `stack-1795713444768-14989`;
  weevil `stack-1795460665629-8651`; f/8 butterfly `stack-1796648455445-2293`.

## 1. Choosing the restoration

### Glint size (transferred, VERIFIED by hash)

gs3c's instrument (`software-round-2026-12-07/gs3c.md` section 4) measured the render's glint size
over the single frame's at the glint's own focus. This lane's masters equal the masters it measured
(`off` `f60451b2f063`, `on` `1f5b2aefab62`, `split4` `350c6dd9c412`), so its figures are these
renders' figures:

| Arm | Glint size over own focus, S1 (IQR) |
| --- | --- |
| off | 1.921 (0.93-3.96) |
| `on` | 1.230 (1.06-1.60) |
| `split4` | **1.164** (1.02-1.50) |
| `split8` | 1.172 (1.02-1.51) (ARGUED to transfer: same code path, cap 8; this lane's `split8` hash `ff2f368dec20` was not published before) |

`split` at cap 2 reads 1.105 but loses the fine band (gs3c), so it was not a candidate.

### Frame-anchored gate (rims section 7), MEASURED

`rims/anchor.py` and `rims/summarize.py`, configs from `rims/mkcfg.py` with the rims tile sets
(`s1-tiles-wide.json`, `s26-tiles-wide.json`, `s26-tiles-all.json` with `focus: joint`,
`plants: false`). Frames rendered here (111 single frames, `STREHL_ONLY_FRAME=k
STREHL_OPTICAL_RESTORE=off STREHL_GLINT_LAYER=off`: S1 113-154, wing 41-109). Ratios are arm over
off, sums over tiles, 90 % bootstrap over tiles. Full output in
[results/](glint-ship/results/) (`s1-w.txt`, `s26-w.txt`, `s26-all.txt`).

| Subject (tiles) | Class | `on` `E_exp` / `E_res` | `split4` `E_exp` [90 % CI] / `E_res` | `split8` `E_exp` / `E_res` |
| --- | --- | --- | --- | --- |
| S1, `w` (1,516) | core (506) | 1.814 / 0.404 | **1.808** [1.739, 1.886] / 0.395 | 1.790 / 0.399 |
| | ring | 1.208 / 0.688 | **1.190** [1.177, 1.201] / 0.692 | 1.201 / 0.691 |
| Wing, `w` (2,902) | core (196) | 1.138 / 0.439 | **1.145** [1.092, 1.201] / 0.467 | 1.153 / 0.461 |
| | ring | 1.004 / 0.883 | **1.005** [1.002, 1.008] / 0.889 | 1.004 / 0.884 |
| Wing, `all` (3,304; 13 left out, below) | core (261) | 1.107 / 0.394 | **1.105** [1.048, 1.164] / 0.406 | 1.112 / 0.404 |
| | ring | 1.004 / 0.860 | **1.004** [0.999, 1.009] / 0.859 | 1.004 / 0.859 |

Every arm passes (`E_exp` at least 0.98, `E_res` at most 1.02) on every sample.

Instrument checks, the same runs (MEASURED):

| Check | S1 core / ring | Wing `w` core / ring | Requirement |
| --- | --- | --- | --- |
| `off+blur0.1` `E_exp` | 0.940 / 0.972 | 0.937 / 0.973 | below 0.98: **fails, as it must** |
| `off+rims-rand` `E_exp` (`E_tot`) | 1.007 (1.018) / 1.006 (1.047) | 1.016 (1.049) / 1.016 (1.166) | 0.98-1.03 while `E_tot` rises: **passes** |
| on/off at d = 0 against d = -1 / +1 | 1.814 against 1.839 / 1.790; ring 1.208 against 1.200 / 1.205 | core 1.138 against 1.132 / 1.141; ring 1.004 against 1.003 / 1.005 | no fall over 0.02 |

The S1 core falls 0.024 at d = +1 (1.3 % relative), at the edge of rims' "0.02"; it rises at
d = -1. The ring and the wing are within 0.01. These are `on`'s probes (anchor.py probes `on`).

The wing `all` run needed one correction. Read as summarize.py prints it, its ring reads
`E_exp` 1.31 for every arm, with off's explained share at 1.91 of its total. A share above 1
cannot come from a sound cross-validated fit. Thirteen ring tiles carry fits that blew up on the
other fold; the worst reads `E_exp` 1,274 against `E_tot` 2.9. Joint focus picks the frame with
the largest explained share, so it picks these blown fits. [glint-ship/robust.py](glint-ship/robust.py)
leaves out tiles where off's or `on`'s `E_exp` exceeds 1.5 x `E_tot`. The rule is symmetric in the
arms but was set after seeing the data (ARGUED). The table above uses it for `all`; on S1 and wing
`w` it changes nothing beyond 0.004 ([results/*-robust.txt](glint-ship/results/)). With it, the
wing reproduces rims' `all` figures (rims: `on` core 1.114, ring 1.002; `split4` 1.111 / 1.000).
This run has 3,304 tiles where rims had 3,670, because mkcfg keeps tiles whose focus is a rendered
frame. Rims did not record why its `all` run held the other 366.

### gs3b's gates that still apply, MEASURED ([results/gates/](glint-ship/results/gates/))

`gates.sh`: `pasted.py` at 10 x and 4 x, `identity.py` (linear), `srgb-identity.py`,
`region-stats.py` (GS5), and for reference the old display fine-band gate:

| Subject, arm | Ghost blocks 10 x / 4 x | Differing outside the mask, linear / sRGB | GS5 | Old gate core / ring |
| --- | --- | --- | --- | --- |
| S1 `on` | 0 / 2 | 0 / 0 | 0.897 | 1.089 / 0.969 |
| S1 `split4` | 0 / 2 | 0 / 0 | 0.906 | 1.089 / 0.962 |
| S1 `split8` | 0 / 2 | 0 / 0 | 0.902 | 1.084 / 0.967 |
| Wing `on` | 0 / 0 | 0 / 0 | 0.989 | 0.963 / 0.985 |
| Wing `split4` | 0 / 0 | 0 / 0 | 1.004 | 0.963 / 0.985 |
| Wing `split8` | 0 / 0 | 0 / 0 | 0.997 | 0.972 / 0.984 |
| **Weevil `split4`** | 0 / 0 | 0 / 0 | **0.999** (gate 0.98) | 0.931 / 0.992 |
| f/8 butterfly `split4` | 0 / 0 | 0 / 0 | 0.964 | 1.003 / 1.035 |

- The scarab's two 4 x blocks (512 px) are present in every arm. They sit at x 5984 y 2368 and
  x 4192 y 1888, where the arm reads 0.35 and 0.02 against off's 0.07 and -0.004.
- GS5 is a gate on the non-specular weevil only, which passes at 0.999. The scarab and butterfly
  figures are the glint regions' changed detail; these are what the anchored gate re-reads.
- The weevil's layer covers 4.1 % of the picture (2,470 core samples).

### Choice

`split4` against `on`: glint size 1.164 against 1.230. The anchored gate is equal within its
intervals (S1 ring 1.190 against 1.208, both far above 0.98). Every ghost and identity gate is the
same. `split8` buys back 0.011 of S1 ring `E_exp` for 0.008 of glint size, with nothing else gained.
So the choice is `split` at its default cap, 4: the smallest glints that pass everything.

## 2. The cost cut (`STREHL_GLINT_LAYER_CUT`, default on, `off` the control)

Where gs3b's layer spent its time, from the brief and this lane's traces: the fold thread's per-frame
noise-variance pass (CPU fold, about 80 ms a frame) and the restoration of the layer's rows, three
channels of whole rows after the fold. What changed (code: `glint-layer.rs`, `optical-restore.rs`
in both crates, `colour-carry.rs`, `axial-colour.rs`, `merge_cmd.rs`):

1. **CPU fold, prepared off the fold thread.** `FramePrep::prepare`, on the decoder threads, makes
   the frame's cell weights (`frame_cells`: noise-variance cells, the power-4 excess weight) and a
   skip map. A cell is skipped when its 3 x 3 neighbourhood weighs exactly 0 and its plane samples
   are finite. The fold thread then adds in one pass per row (`add_cells`), skipping those runs.
   ARGUED identical: a skipped sample adds `0 * x` to the numerator and 0 to the denominator, and
   with `x` finite both sums stay unchanged (`+0` never turns a sum `-0`). NaN samples are never
   skipped, so they still reach the totals. Unit test
   `adding_prepared_weights_equals_adding_the_frame` checks this bit for bit, NaNs included. The
   GPU fold is unchanged: the device still sums.
2. **After the fold, only the 64 px tiles the mask reads.** The reach of each filter is DERIVED from
   the code and then tested:
   - GR1's carried restoration: the convolution reaches at most 32 px (`MAX_RADIUS`), so the capped
     part is needed one tile out. The body level is bilinear between 32 px block medians, each the
     largest of its 3 x 3 blocks, so the medians are needed two tiles out. Everything is indexed on
     the whole image's grids, so the sums are the whole image's sums. The paths are
     `carry_where`, `body_blocks_where` and `core::convolve_where`.
   - The chroma smoothing (`smooth_chroma_where`), the ring's low-pass excess and the separable blur
     (`blur_where`): per-pixel sums in tap order with clamped edges, the same at a pixel whether
     or not its neighbours are computed.
   - The split's body level (`body_blocks_where` near the mask).
   - The layer's tiles are restored on the CPU, beside the picture's channel (`rayon::join`); the
     picture's convolution is on the device. Running the tiles' convolution on the device instead
     took 205-244 ms a channel, against about 230 ms on the CPU beside the picture (build 2 and 4
     traces, host not quiet). The CPU path also keeps the device's sequence of convolutions as it was.
   - Unit tests, each against the whole-image path bit for bit:
     `the_carried_restoration_at_its_tiles_equals_the_whole_images`,
     `the_chroma_smoothing_at_its_tiles_equals_the_whole_images`, and the sparse arm of
     `tiled_convolution_equals_the_row_sweep`.
3. Traces: two fold-trace steps (`glint layer: frame weights (prep)`, `glint layer: add (fold
   thread)`) and `glint trace` / `restore trace` phase lines under `STREHL_FOLD_TRACE=1`.

## 3. Identity (VERIFIED, sha256 of the linear masters)

| Capture, arm | Published | GPU fold, cut | GPU fold, `CUT=off` | CPU fold, cut | CPU fold, `CUT=off` |
| --- | --- | --- | --- | --- | --- |
| S1 `split4` | `350c6dd9c412` | same (builds 1, 2, 4) | same | same (build 2) | same (build 2) |
| S1 `on` | `1f5b2aefab62` | same | same | | |
| S1 off | `f60451b2f063` | same | | | |
| Wing `split4` | `7344f92bdd88` | same (builds 1, 4) | same | same (build 4) | |
| Wing `on` | `1ec01d7f1217` | same | same | | |
| Wing off | `10389f5ef050` | same | | | |
| f/8 butterfly `split4` | `1ec38ca1bbcb` | same (build 4) | | same (build 4) | |
| f/8 butterfly off | `3186746478f6` | same | | | |

The published hashes are gs3b's and rims' (uncut code). gs3b verified the uncut CPU fold equal to
its GPU fold on the wing and S2. The timed runs (section 4) hash every master as well.

Fold-thread work on the CPU fold, S1 `split4` (build 2, host NOT quiet: other renders and
analysis ran, so only the ratio is informative): `glint layer: add (fold thread)` 79.7 ms a frame
uncut against 19.2 ms cut, over 182 frames. The weights moved to the decoder threads take 20.2 ms a
frame there (`glint layer: frame weights (prep)`).

## 4. Rule 51 timings

Harness [glint-ship/time-ship.py](glint-ship/time-ship.py) with build 4 (`80d9d6c61661`,
the committed code). Every `STREHL_*` cleared, then `STREHL_PIXEL_SHIFT=remosaic`,
`STREHL_FOLD_TRACE=1`, a private `STREHL_CACHE_DIR`, 32 rayon and pyramid workers; `STREHL_GPU_FOLD=off`
for the CPU fold. "Later": the cache warmed by one untimed render first. "First": the cache
directory deleted before every run (no alignment map, journals or decoded planes). Arms
interleaved ABBA within a set. Each run held `host-quiet.lock` (atomic create): five holds of
18.7-28.4 min, each starting at least 25 min after the lock was last held by anyone, with
`next-slot.txt` shared with the plan lane. Before each run the harness required no cargo, rustc,
other strehl (the installed capture receiver excepted) or working Python, no `owner-gaming.txt`,
and no Wow.exe within 5 min. Masters were hashed and deleted. Records:
[results/timings.jsonl](glint-ship/results/timings.jsonl) (traces trimmed to the fold, glint and
restore lines), [results/timing-summary.md](glint-ship/results/timing-summary.md) (from
[glint-ship/summarize-timings.py](glint-ship/summarize-timings.py)), and the harness's events in
[results/timing-harness.log](glint-ship/results/timing-harness.log).

**Windows Update ran during the 13:24 hold.** wuaucltcore.exe was at 1500 % of a core before one
run, with TiWorker.exe, TrustedInstaller.exe and the update service's svchost. The lane stopped the
harness and discarded the five runs of that hold
([results/timing-discarded.txt](glint-ship/results/timing-discarded.txt)). It then added a load
gate: total CPU over 3 s at most 3 %, no process at 20 % of a core or more, both held for 5 min
before a timed run. The sets were rerun with [plan 2](glint-ship/results/timing-plan2.json). The gate
also checks after each run, and once flagged a run (`butterfly-cpu-first-off-r2`, 3.2 % total, no
process listed) from the first 3 s after the run's own exit. That run is kept: 206.4 s against
207.0 and 207.6 (ARGUED: the run's own exit). The butterfly's last CPU-fold first-render `on` run
was not taken: it would have waited about an hour behind the plan lane's hold. Its two runs agree
within 0.1 s.

### Wall times (MEASURED; host CPU load over the 3 s before each run 0.8-2.8 %)

| Subject | Fold | Render | off (s) | `split4` (s) | Against off | `split4`, `CUT=off` (s) | Against off |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Scarab S1 | GPU | later | 32.8 (33.9, 32.4, 32.8) | 34.1 (34.1, 34.2, 33.9) | **+1.3 s, +4.0 %** | 35.0 (34.8, 35.3, 35.0) | +2.3 s, +6.9 % |
| | CPU | later | 207.2 (208.7, 206.4, 207.2) | 213.3 (214.6, 212.8, 213.3) | **+6.1 s, +2.9 %** | 219.5 (219.1, 219.6, 219.5) | +12.4 s, +6.0 % |
| | GPU | first | 56.5 (56.5, 56.1, 56.7) | 57.8 (58.1, 57.8, 57.8) | **+1.3 s, +2.3 %** | | |
| | CPU | first | 251.7 (253.3, 251.6, 251.7) | 257.6 (257.6, 257.3, 258.0) | **+5.9 s, +2.3 %** | | |
| f/8 butterfly | GPU | later | 50.8 (50.8, 51.3, 50.1) | 53.0 (52.5, 53.0, 53.2) | **+2.2 s, +4.4 %** | | |
| | CPU | later | 169.2 (172.0, 169.1, 169.2) | 173.5 (173.4, 173.5, 173.6, 173.0) | **+4.3 s, +2.5 %** | | |
| | GPU | first | 74.0 (73.2, 74.6, 74.0) | 75.4 (75.4, 75.5, 75.3) | **+1.5 s, +2.0 %** | | |
| | CPU | first | 207.0 (207.0, 207.6, 206.4) | 212.8 (212.9, 212.8; two runs) | **+5.8 s, +2.8 %** | | |

Every master's hash is its arm's published hash (off `f60451b2f063` / `3186746478f6`, `split4`
`350c6dd9c412` / `1ec38ca1bbcb`), the `CUT=off` arm's included, on both folds.

The butterfly's CPU-fold later off runs are 172.0 before the Windows Update and 169.1 and 169.2
after it; the `on` runs are 173.0-173.6 throughout. Against the earlier run alone, the cost is
+0.9 %. The table uses the median.

### Where the remaining cost is (trace medians, ms; [results/timing-summary.md](glint-ship/results/timing-summary.md))

Scarab, later render:

| Phase | GPU off | GPU `split4` | GPU `CUT=off` | CPU off | CPU `split4` | CPU `CUT=off` |
| --- | --- | --- | --- | --- | --- | --- |
| fold (the `folded` line) | 21,100 | 21,000 | 21,300 | 181,900 | 187,000 | 191,900 |
| fold thread: layer add (182 frames) | | | | | 3,440 | 14,270 |
| decoder threads: layer weights | | | | | 3,570 | |
| device totals read back | | 234 | 241 | | | |
| mask | | 186 | 110 | | 89 | 204 |
| ring low-pass excess | | 243 | 471 | | 301 | 323 |
| three channels' restoration (the layer's tiles beside the picture's) | 1,099 | 1,570 | 1,052 + 1,044 | 1,992 | 2,532 | 1,884 + 1,910 |
| chroma smoothing | | 76 | 144 | | 77 | 144 |
| write | 799 | 797 | 955 | 753 | 759 | 864 |

- **GPU fold:** what is left of the +1.3 s is after the fold: the totals' readback (0.23 s), the
  mask (0.19 s), the ring's low-pass (0.24 s), the layer's tiles beside the picture's channels
  (+0.47 s), and the split, chroma smoothing and blend (about 0.2 s). The fold itself is unchanged
  (21.0-21.3 s).
- **CPU fold:** the fold thread's add fell from 14.3 s to 3.4 s (78 ms to 19 ms a frame). The frame
  weights, 3.6 s, moved to the decoder threads. The fold still ends 5.1 s later than off's, against
  10.0 s uncut. After the fold the layer costs about 1.4 s, as on the GPU fold.
- Remaining candidates, not built (ARGUED from the traces): the device's totals read back at 0.23 s
  could be read on the device's own mask pass; on the CPU fold, the add's runs could be found from
  the skip map once a frame instead of per row. Neither is needed for the 5 % rule.

## 5. Native crops (`C:\strehl-scratch\sw\shared\glint-ship\`)

`review/crops.py`: 1:1, no resampling, one display transform for each image (white as named,
sRGB curve). Panels: off, `split4`, the mask. Origins and sizes are master px:

- `s1-pronotum-x7350-y3050-200px-w1.3.png` (luminance) and `-rgb-w1.3.png`: off's rimmed discs
  are compact glints in `split4`.
- `s26-wing-glare-x5880-y2780-260px-rgb-w0.7.png`: the membrane equals off; only the masked
  glints differ (the glare's white speckle at the top is smoother).
- `bf-glints-x5600-y800-200px-rgb-w1.84.png` and `-w1.84.png` (the butterfly's densest core
  area): scales' glints tighter, the rest equal.

## 6. Build and test checks

- `cargo test --release --locked -j 8 -p strehl-core --lib tiled_convolution`: 1 passed.
  `-p strehl-cli --lib -- glint_layer the_carried_restoration the_chroma_smoothing
  optical_restore colour_carry axial_colour`: 41 passed. Both on the final tree, with "Compiling"
  seen.
- Byte-freeze: `cargo test --release --locked -j 8 -p strehl-cli --test byte-freeze` on the final
  tree: 5 passed, including the render arm (78.5 s). Nothing moved; the layer is off by default.
  Its render ran without taking `render.lock` (a slip).
- `cargo clippy --locked -j 8 -p strehl-cli -p strehl-core --all-targets --no-deps`: exit 101, from
  the pre-existing `native-cfa-develop` example (`missing field body`). No finding in this lane's
  lines after the fixes (`is_multiple_of`, `as_chunks`, an iterator loop, a type alias in a
  test). The other findings are pre-existing (`restore.rs`, `image_out.rs`, `merge_cmd.rs` and
  others).
- rustfmt on this lane's hunks only (`opportunities-impl-2026-12-05/analysis/fmt-mine.py`): 0 in
  every touched file. The files were not rustfmt-clean before.
- `scripts/check-defaults.py`: `STREHL_GLINT_LAYER_CUT` declared (control, default on). The
  script exits 1 on the pre-existing `STREHL_RESTORE` row, as it does at `c570887ca`.

## Commands

From `C:\strehl-scratch\sw\glint-ship`, `G=experiments/round-2026-12-08/glint-ship`,
`R=experiments/round-2026-12-08/rims`:

- Renders: `bash $G/batch.sh lists/list<N>.txt` (lists in [results/](glint-ship/results/))
- Gates: `bash $G/gates.sh <off tag> <arm tag>`
- Anchored gate: `python $R/mkcfg.py <out> s1 $R/results/s1-tiles-wide.json s1-cfg-w.json off on split4 split8`, then `python $R/anchor.py s1-cfg-w.json s1-w.json` and `python $R/summarize.py s1-w.json core ring ring_edge ring_disc ring_clear core_edge core_other` (the same for s26 `w` and `all`; `all` sets `focus: joint`, `plants: false`); `python $G/robust.py <result.json>`
- Crops: `python experiments/software-round-2026-12-07/review/crops.py <png> <x> <y> <size> off=<master> split4=<master> --mask=<split4 dump> --white=<w> [--rgb]`
- Timings: `python $G/time-ship.py --cli=bin/strehl-ship4.exe --plan=timing/plan.json` ([results/timing-plan.json](glint-ship/results/timing-plan.json))
