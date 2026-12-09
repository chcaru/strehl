# Edges lane (fix round 2026-12-09): restoration at depth edges, restoration's noise budget

Ledger row `fix-edges-2026-12-09`. Owned paths: this file, [edges/](edges/) and the code named
below. Status: **author-run; the review lane's phase-2 check is owed.**

## Outcome

1. **No loss at depth edges to fix (stop rule applied).** Scored against the best RAW four-shot
   group (the review's `review/fold_rawref.py`), with tile means compared first and one gain per
   tile shared by every arm, the default master keeps **more** B1 and B2 than fold-only on the
   tiles that straddle depth, on all four subjects (table 1). The audit's pair-83 drop
   (B3 0.70 against 0.82) is real but local: **one in-focus glint streak** that the **glint
   layer** draws about 1 px wider (it averages several near-focus frames), not a restoration
   PSF mismatch at a depth step. No depth-aware restoration was built.
2. **Noise budget built: `STREHL_RESTORE_NOISE_GATE` (default off).** The restoration's increment
   is kept per sample only as far as it exceeds what one frame's noise (the injected model) would
   add. On the close weevil's ground it takes the restoration's noise amplification from
   1.38 / 1.61 / 1.93 x (B1 / B2 / B3 power against fold-only) to 1.01 / 1.01 / 1.00 at
   `lambda` 1, at a cost of 0.5-1.5 % of B1 / B2 amplitude on subject tiles (table 2).
   Candidate default; see [Recommendation](#recommendation).
3. **Glint layer: a separate question (UNSETTLED, recorded for a later lane).** On depth-pure
   tiles too, the default has less B2 power than glint-layer-off (close weevil -4 %, scarab -6 %,
   butterfly and life-size weevil about 0); on the scarab part of that power is the election's
   dark-cored glints, which the layer removes on purpose. Taking the layer's fine detail from the
   election (an experiment patch, [edges/glint-fine.patch](edges/glint-fine.patch), not merged)
   restores the close weevil's glint width; see [Glint layer](#glint-layer-fine-detail).

## Identities

- Worktree `C:\strehl-wt\edges` on `fix/edges` from `dca4e743a`, rebased on `9a4199b03`.
  Built `cargo build --release --locked -j 8 -p strehl-cli` ("Compiling strehl-cli" seen, exit 0),
  `CARGO_TARGET_DIR` in lane scratch, `NASM` set.
  - `bin/strehl-edges.exe` `strehl 0.1.0-alpha.6 (dca4e743aade)`, sha256 `A770A914649A` (baseline).
  - `bin/strehl-edges-cov.exe` sha256 `B66EA0827B4F`: the same tree with the audit's default-off
    `STREHL_AUDIT_COVER_MAP` (commit `c7de294ab`, branch `audit/merge`) applied for that build only
    (single planes on the full render's lattice).
  - `bin/strehl-edges2.exe` sha256 `E336A2634763`: uncommitted tree with the gate and the fine-detail
    experiment (the arms `gate*`, `fine*` below).
  - `bin/strehl-edges3.exe` `strehl 0.1.0-alpha.6 (7d12aa8e76a3)`, sha256 `F7D95E6A6520`: the
    committed gate on `9a4199b03` (checks, identity and timings).
- Settings: the audit merge lane's render environment ([edges/render.py](edges/render.py)); renders
  under `C:\strehl-scratch\sw\edges\out\<tag>`, one per hold of `render.lock`; private
  `STREHL_CACHE_DIR`, warp maps isolated.
- Reproduction (VERIFIED, sha256 of the linear master equal to the audit's): close weevil
  `def` `1e6868780aaf`, `noG` (`STREHL_GLINT_LAYER=off`) `2931265827e8`, `noR`
  (`STREHL_OPTICAL_RESTORE=off`) `6ea5941140cf`; planes 83, 84, 75 `2d65b1d8b97e`, `2be2e7482bfa`,
  `92d8f73d7847`; butterfly `def` `1ec38ca1bbcb`. Placebo (VERIFIED): `edges2` with both new
  switches explicitly off renders `1e6868780aaf`, the default's bytes.
- Fold-only RAW-reference reproduction (VERIFIED): butterfly `noR` depth-pure 1.000 / 0.977 / 0.879
  and scarab `noR` 1.058 / 1.068 / 0.979, the review's own row-2 figures (1.000 / 0.977 / 0.88,
  1.058 / 1.068 / 0.98).
- Other masters (sha256 prefix): `wclose-gUnres` (`STREHL_GLINT_LAYER_RESTORE=off`) `936746f3f256`,
  `wclose-fine` `e81753063c1f`, `wclose-fine3` `e2d6b92b076c`, `wclose-gate1` `769d42ffb5b3`,
  `wclose-gate05` `150b72c93412`, `wclose-gate2` `e0f5275b62e1`; butterfly `noG` `3186746478f6`,
  `noR` `eafc98aafa53`, `fine` `3c85b3cffff9`; scarab `def` `350c6dd9c412`, `noG` `f60451b2f063`,
  `noR` `56b094fc5802`, `fine` `f3b5cfa4dd80`; life-size weevil `def` `3558eff305e1`, `noG`
  `557ca8a77461`, `noR` `c9692c7a94a2`.

## 1. Where the pair-83 loss comes from

Commands: [edges/bt.py](edges/bt.py) (the audit's instrument, green planes) on the audit's pair-83
and pair-75 tiles plus its 60 ground tiles, [edges/summ.py](edges/summ.py) `--norm=noR` (every arm
in the fold-only arm's tile-mean units: one gain per tile, review row 9 (1)-(2)),
[edges/where.py](edges/where.py) (pixels where two arms differ by more than 1 % of the tile mean,
and the T change inside and outside them), [edges/crops.py](edges/crops.py).

| Close weevil, pair 83 (4 tiles), B3 T | def | noG | noR | gUnres |
| --- | --- | --- | --- | --- |
| own tile means (audit) | 0.695 | 0.800 | 0.823 | 0.706 |
| fold-only tile means for all arms | 0.713 | 0.825 | 0.823 | 0.711 |

- MEASURED: the tile-mean artefact the review suspected moves T by 0.02, not 0.11. The glint layer
  (def against noG) costs 0.11; restoration (noG against noR) about 0; the glint layer's own
  restoration (gUnres) does not matter.
- MEASURED (where.py, tile 5504, 2176, which carries 1.04e3 of the pair's S): the loss sits on one
  in-focus glint streak near (5593, 2225), depth cells 82-85, smooth depth (not a step). Inside the
  changed pixels (35 % of the tile) T falls 0.112; outside 0.002. The default draws the streak about
  1 px wider than plane 83 (profile right flank 0.205 / 0.077 against 0.137 / 0.038; noG
  0.117 / 0.027). The layer is a weighted mean of frames whose glint energy is high; planes 82-85
  all qualify and sit about 0.3 px apart after placement, so their mean is broader. Restoration
  adds a further 0.033 at the same streak (the carried peak stays unfiltered while its flank is
  sharpened). Crops: `C:\strehl-scratch\sw\shared\edges\wclose-glint-x5560-y2196-*.png`.
- The second-heaviest tile (5376, 2304) loses at a glint cluster too (def 0.618, noG 0.721,
  noR 0.741); `fine` does not recover it (0.624).

## 2. Against the RAW reference (review row 9 (1)-(4))

Command per arm: `python review/fold_rawref.py <master> <S4 in-focus warp map> <log>
<capture reference json> <out> --matrix <decoder_matrix.py npy>`; then
[edges/rrsumm.py](edges/rrsumm.py) `<tag> <reference> noR <arms>`: tiles split by the RAW B1
through-focus width into terciles (as `review/rawref_strata.py`); `T_c` contrast-normalised by the
arm's own tile mean, `T_n` by the fold-only arm's tile mean (one gain per tile shared by all arms).
Medians. B3 is auto power and contains each master's noise, so it rises with noise.

Table 1, `T_n` B1 / B2 / B3 (tile mean arm / fold-only in the first column):

| Subject, stratum | mean | noR (fold only) | noG (restored, no glint layer) | def |
| --- | --- | --- | --- | --- |
| close weevil, depth-pure (67) | 1.019 | 0.987 / 0.965 / 0.970 | 1.083 / 1.077 / 1.161 | 1.086 / 1.030 / 1.080 |
| close weevil, straddling (64) | 1.014 | 1.129 / 1.185 / 1.172 | 1.271 / 1.403 / 1.484 | 1.265 / 1.396 / 1.452 |
| butterfly, depth-pure (61) | 1.012 | 1.000 / 0.977 / 0.879 | 1.154 / 1.191 / 1.087 | 1.154 / 1.191 / 1.087 |
| butterfly, straddling (61) | 1.014 | 1.115 / 1.231 / 1.186 | 1.285 / 1.490 / 1.446 | 1.288 / 1.509 / 1.446 |
| scarab, depth-pure (43) | 1.055 | 1.058 / 1.068 / 0.979 | 1.438 / 1.523 / 1.332 | 1.414 / 1.424 / 1.184 |
| scarab, straddling (43) | 1.075 | 1.196 / 1.342 / 1.399 | 1.782 / 2.180 / 1.957 | 1.661 / 2.035 / 1.794 |
| life-size weevil, depth-pure (90) | 1.010 | 1.018 / 0.997 / 0.853 | 1.127 / 1.193 / 1.063 | 1.129 / 1.193 / 1.062 |
| life-size weevil, straddling (89) | 1.008 | 1.118 / 1.197 / 1.109 | 1.232 / 1.425 / 1.360 | 1.234 / 1.412 / 1.345 |

- MEASURED: restoration raises B1 and B2 on straddling tiles as much as on depth-pure ones, on all
  four subjects; nothing is lost at depth edges against what the frames hold. The default's
  tile mean is 1-8 % above fold-only (glint light), which per-tile contrast T divides out; with the
  shared gain the ordering is unchanged.
- MEASURED: the glint layer's cost is not edge-specific: weevil depth-pure B2 1.077 -> 1.030,
  scarab depth-pure 1.523 -> 1.424 and straddling 2.180 -> 2.035, life-size weevil straddling
  1.425 -> 1.412, butterfly none. Whether the power
  it removes is detail or the election's glint artefacts the layer exists to remove is not settled
  by auto power (UNVERIFIED either way).
- (4) Refused tiles: the restoration's "refused near clipping" tiles are measurement tiles of its
  cutoff fit only; the filter runs on every sample (with the highlight guard or glint carry), so no
  picture region escapes restoration by refusal (code: `optical-restore.rs` restore()).
- Per the review, U is not used as a seam measure.

## 3. The noise gate

`STREHL_RESTORE_NOISE_GATE=off|on|<lambda 0.25-16>` (default off; `on` = 1),
`STREHL_RESTORE_NOISE_GATE_SIGMA` (window, default 2 px). In the square-root domain the filter's
increment `d = K r - r` is kept as `k d` with `k = clamp(1 - lambda P_K E_n / E_d, 0, 1)`: `E_d` the
local (Gaussian) mean of `d^2`, `E_n` the local mean of one frame's variance from the **injected**
noise model (`set_noise`, the fold's `NoiseModel`; rule 3) carried into the square-root domain
(`scale (g s + f^2) / (4 (s + offset))`), `P_K = sum (K - delta)^2` the kernel's white-noise power.
One frame's variance bounds the merged sample's, so the gate leans towards leaving samples alone.
The glint layer's rows take the picture's weights; carried glint excess is untouched. Code:
`crates/strehl-cli/src/merge_cmd/optical-restore.rs` (`noise_gate`, `gate_weights`,
`increment_power`, `set_noise`), call site `merge_cmd.rs`. Unit tests: the identity kernel adds no
noise power; noise-sized increments are dropped and detail-sized increments kept (k > 0.9).

Table 2, close weevil. Ground: [edges/grnd.py](edges/grnd.py), 409 ground tiles (128 px, green mean
under 0.005 of the 90th percentile of tile means), median band power against fold-only. Subject:
RAW reference `T_n` as table 1.

| arm | ground B1 / B2 / B3 power | depth-pure B1 / B2 | straddling B1 / B2 | all B1 / B2 |
| --- | --- | --- | --- | --- |
| noR (fold only) | 1 / 1 / 1 | 0.987 / 0.965 | 1.129 / 1.185 | 1.032 / 1.029 |
| def | 1.375 / 1.612 / 1.928 | 1.086 / 1.030 | 1.265 / 1.396 | 1.155 / 1.150 |
| gate 0.5 | 1.064 / 1.092 / 1.077 | 1.086 / 1.029 | 1.259 / 1.387 | 1.151 / 1.146 |
| gate 1 | 1.009 / 1.009 / 1.002 | 1.085 / 1.028 | 1.251 / 1.371 | 1.149 / 1.142 |
| gate 2 | 1.000 / 1.000 / 1.000 | 1.083 / 1.027 | 1.240 / 1.342 | 1.143 / 1.134 |

- Flat-ROI control first (MEASURED): the restoration multiplies ground noise power by 1.4-1.9 on
  the weevil; with the gate at 1 the ground is the fold-only ground to 1 %. The bt.py ground tiles
  agree (median P_M / N B3: noR 0.082, def 0.159, gate1 0.082).
- Detail (MEASURED): B1 (noise-free at this SNR) on straddling tiles keeps 1.251 of the restored
  1.265 (gate 1), i.e. 90 % of the restoration's B1 gain there; depth-pure tiles lose 0.1 %. The
  noise-free cross-power of bt.py on the pair tiles: pooled B3 T 0.745 (gate 1) against 0.748; the
  weakest tile (pair 75, S 6.9) 0.965 against 1.007 (noR 0.787).
- The gate's log (gate 1): mean weight R 0.040, G 0.171, B 0.087; G under 0.1 on 75 % of samples,
  over 0.9 on 4.4 %. The weevil frame is mostly ground and smooth defocus.
- Native crops (VERIFIED by eye, same display transform):
  `wclose-ground-x896-y640-noR-def-gate1-gate05-x2.png` (ground, white 0.00024),
  `wclose-detail-x4992-y2816-noR-def-gate1-gate05-x2.png` (scales; no visible difference between
  def and the gate arms).

Table 3, the gate at 1 on the other subjects (same instruments; ground tiles: butterfly 142, scarab
505, life-size weevil 1758):

| Subject | ground power def -> gate 1 (B1 / B2 / B3) | depth-pure B1 / B2 def -> gate 1 | straddling B1 / B2 def -> gate 1 | mean G weight |
| --- | --- | --- | --- | --- |
| butterfly | 1.317 / 1.496 / 1.535 -> 1.005 / 1.003 / 1.001 | 1.154 / 1.191 -> 1.150 / 1.186 | 1.288 / 1.509 -> 1.286 / 1.505 | 0.809 |
| scarab | 2.608 / 3.047 / 1.458 -> 1.256 / 1.229 / 1.070 | 1.414 / 1.424 -> 1.414 / 1.420 | 1.661 / 2.035 -> 1.659 / 2.032 | 0.274 |
| life-size weevil | 1.261 / 1.466 / 1.537 -> 1.041 / 1.051 / 1.042 | 1.129 / 1.193 -> 1.127 / 1.189 | 1.234 / 1.412 -> 1.230 / 1.411 | 0.286 |

- MEASURED: on the butterfly, scarab and life-size weevil the gate costs at most 0.5 % of B1 / B2
  amplitude on any stratum (scarab middle B2 1.1 %) and removes the restoration's ground noise
  excess: butterfly 99 %, life-size weevil 84-92 %, scarab 84 / 89 / 85 % (B1 / B2 / B3; its ground
  carries specks the restoration sharpens, see the crop). Life-size weevil gate 1 `75eed9c8198d`. The close weevil, mostly smooth defocus, pays most (1.1 % of straddling B1).
- Crop: `scarab-ground-x512-y2048-noR-def-gate1-x2.png` (white 0.00041; the default sharpens the
  ground's specks and grain, the gate's ground matches fold-only).
- Identity (VERIFIED): the committed build (`edges3`) renders `wclose-gate1` to `769d42ffb5b3`, the
  same bytes as the experiment build; butterfly gate 1 `3b5c42fe67c6`, scarab gate 1 `7b7dcaf45b40`.

## Glint layer: fine detail

The experiment (`STREHL_GLINT_LAYER_FINE=election`, `_FINE_SIGMA` default 1.5 px; patch
[edges/glint-fine.patch](edges/glint-fine.patch) against `dca4e743a`, applies cleanly; built into
`edges2` only): wherever the glint layer is read, its value becomes `p - blur(p - L)`, the layer's
low-pass with the election's fine detail. Not merged: it is a glint-layer change, outside this
lane's edges question, and auto power cannot tell detail from the artefacts the layer exists to
remove.

| `T_n` B1 / B2 / B3 | noG | def | fine |
| --- | --- | --- | --- |
| close weevil, depth-pure | 1.083 / 1.077 / 1.161 | 1.086 / 1.030 / 1.080 | 1.086 / 1.059 / 1.143 |
| close weevil, straddling | 1.271 / 1.403 / 1.484 | 1.265 / 1.396 / 1.452 | 1.266 / 1.397 / 1.490 |
| scarab, depth-pure | 1.438 / 1.523 / 1.332 | 1.414 / 1.424 / 1.184 | 1.403 / 1.419 / 1.239 |
| scarab, straddling | 1.782 / 2.180 / 1.957 | 1.661 / 2.035 / 1.794 | 1.670 / 2.074 / 1.909 |
| butterfly, straddling | 1.285 / 1.490 / 1.446 | 1.288 / 1.509 / 1.446 | 1.285 / 1.498 / 1.446 |

- MEASURED: on the close weevil's pair 83, the heaviest tile's B3 T rises 0.731 -> 0.942 (noG 0.865)
  and the crop shows the glint streak at plane 83's width
  (`wclose-glint-x5560-y2196-def-noG-fine-p83-p84-x6.png`); the second tile is not recovered
  (0.618 -> 0.624). `fine3` (sigma 3) is within 0.01 of `fine`.
- ARGUED from crops: on the scarab the power `noG` keeps over the default is in part the election's
  dark-cored glints, which the layer fills (`scarab-glint-x4272-y2440-noG-def-fine-x4.png`,
  `scarab-glint-x6180-y2930-noG-def-fine-x4.png`); `fine` looks like the default with slightly
  crisper cores. So the glint layer's B2 "cost" on the scarab is not established as a loss.
- Lead for a later lane: score the glint layer with an estimator that separates a glint's width from
  its core artefacts (for example a profile across in-focus glints against the plane of best focus),
  then decide on `fine`. `STREHL_GLINT_LAYER_POWER` (the frame weights' exponent) cannot sharpen the
  layer further: it accepts 1 to 4 and the default is already 4 (`wclose-pow8` refused, exit 1).

## Checks

On the committed tree (`7d12aa8e7` on `9a4199b03`), `CARGO_TARGET_DIR` in lane scratch, `-j 8`:

- Byte-freeze (VERIFIED): `STREHL_FREEZE_REQUIRE=1 cargo test --release --locked -p strehl-cli
  --test byte-freeze` under `render.lock`: "Compiling strehl-cli" seen, 5 passed, 0 failed, exit 0.
- GPU / CPU fold (VERIFIED, close weevil, `edges3`): switch off, GPU `1e6868780aaf` and
  `STREHL_GPU_FOLD=off` `1e6868780aaf` (= the baseline default); gate 1, GPU `769d42ffb5b3` and CPU
  `769d42ffb5b3`.
- `cargo test --locked -p strehl-cli --lib`: 499 passed, 13 failed, 26 ignored (exit 101). The 13 are
  the private-corpus and fixture tests recorded as failing before this round (`gatefloor` native
  probes, `m194f` / `m194g` bridges; exposure.md, software-round-2026-12-07/fixes.md); the two new
  tests (`the_identity_kernel_adds_no_noise_and_a_sharpener_does`,
  `the_noise_gate_drops_noise_sized_increments_and_keeps_detail`) and every `optical_restore` test
  pass.
- `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings`: 37 errors, the same
  count the exposure lane recorded, all in files or lines this change does not touch (`image_out.rs`,
  `merge_cmd.rs` 2363 / 3833 / 5134, experiment sources; none in `optical-restore.rs`).
- rustfmt on my hunks: `experiments/opportunities-impl-2026-12-05/analysis/fmt-mine.py` reports 0
  hunks in my changes (pre-existing hunks elsewhere left alone).
- `python scripts/check-defaults.py`: the two new switches declared (`control`, default off); the
  run fails exactly as before (14 undeclared, 1 quality switch off), no new failure.

## Timings

**OWED, not run.** The rig lane holds `rig.lock` from 02:30 for its night, so no host-quiet run can
start (the finish lane's are owed for the same reason). A first attempt at 02:22 was stopped and
discarded: another lane's `cargo test -p strehl-core` (about 22 cores) and a release build ran
during the hold. Indication only (UNVERIFIED, contended host): the restoration phase read
2.0-2.2 s with the gate off and 2.4-2.8 s with it on, of 20-30 s renders.

To run (a build of main with this change; takes `host-quiet.lock` through `next-slot.txt`, waits
for an idle host before each render, renders each capture once unscored to fill the caches, stops
at 27 min):

```
python experiments/fixes-2026-12-09/edges/timing.py <strehl.exe> 3 \
  "wgpu-off=<close weevil>" "wgpu-on=<close weevil>|STREHL_RESTORE_NOISE_GATE=1" \
  "wcpu-off=<close weevil>|STREHL_GPU_FOLD=off" \
  "wcpu-on=<close weevil>|STREHL_GPU_FOLD=off|STREHL_RESTORE_NOISE_GATE=1" \
  "bgpu-off=<butterfly>" "bgpu-on=<butterfly>|STREHL_RESTORE_NOISE_GATE=1"
```

with `<close weevil>` = `D:/StrehlCaptures/stack-1795476520452-8651` and `<butterfly>` =
`D:/StrehlCaptures/stack-1796648455445-2293`; results in `C:/strehl-scratch/sw/edges/timing/`
(each render's wall, `total`, restoration phase, host load and fold trace log). The gate runs
everywhere restoration runs, so the close weevil (153 frames) is also the "triggers it everywhere"
case.

## Recommendation

- **Depth edges:** nothing to change. Record the audit's row 9 as REFUTED as a restoration loss
  (against the RAW reference the restored master holds more B1 / B2 than fold-only on straddling
  tiles on four subjects); the pair-83 drop is the glint layer widening one in-focus glint.
- **`STREHL_RESTORE_NOISE_GATE=on` (lambda 1) as the candidate default**, pending the review
  lane's check and the timings above. It takes the restoration's ground noise back to the
  fold-only level (butterfly, close weevil) or most of the way (84-92 %: scarab, life-size weevil),
  which serves the black-ground requirement, at 0-1.1 % of B1 / B2 amplitude on subject tiles.
  `0.5` is the softer choice (close weevil ground 1.06-1.09 x, straddling B1 -0.5 %). It must
  stay off if its cost breaks the 5 % rule; the work is two Gaussian blurs and a pass per channel
  on the CPU, and with the glint layer present the picture's channel and the layer's tiles run one
  after the other instead of side by side.
- Flipping it moves every restored (pixel-shift) render; any byte-freeze row that restores would
  need the root's re-baseline (UNVERIFIED whether one does).
