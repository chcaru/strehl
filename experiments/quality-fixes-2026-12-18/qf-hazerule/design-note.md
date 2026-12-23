# Relative evidence in the fold: design note (lane qf-hazerule, Stage 0)

**Status, 2026-12-22: the design is decided: option C as "sliding slots", 2 nodes per octave first. A is
the fallback, B is out.** Nothing is built. The replay test comes first; its pass lines are in
`expected-before-stage-0b.txt`.

Written on 2026-12-22, by reading and arithmetic only. Read at main `f3b9660e6`. Nothing was built,
rendered or run on crops. The review's record was read in `C:\strehl-scratch\impl\wt\qf-review-haze`.

## Recommendation

**Build option C, in a changed form ("sliding slots").** The form in the brief (eight fixed buckets)
does not work: the greatest evidence M runs over about 15 octaves on the crops (0.12 to 3504 floors,
MEASURED by qf-haze, `tables/relprobe-to0.txt`), so eight buckets would be two octaves wide, and g
changes by 2^32 across one. The changed form needs 7 slots, because only r between 1/4 and 1 needs
resolving.

- No extra file read, no pass, no cache, no key. Every plane counts, first and later render alike.
- About +0.9 GB on the device and 1 to 2 % more device time per plane (both DERIVED).
- It is an approximation of g, never of M. **Test that first, in the review's replay, before any Rust**
  (last section). It needs no build.

## The slots

At levels 2 to the base, e is the level-0 evidence reduced to that grid (a chain of its own). Beside
today's `num`, `den` and `usum`, which stay untouched, keep per place:

- `M`, the running greatest e (one f32).
- Six live nodes and one tail. A slot holds 13 floats: `sum w` and `sum w L` for the 12 colour planes.
- Nodes are fixed values of e: 1 and 1.5 times each power of two. The node under e is `bits(e) >> 22`,
  an exact integer step on both folds. Live nodes run from the one above M to at least two octaves under
  it.
- A plane's weight is split between the two nodes round its e: `th = (e - lo) / (hi - lo)` to the upper,
  `1 - th` to the lower. So the g applied is a straight line between nodes: continuous, no step at a
  bucket edge.
- When M rises past a node, the nodes that leave the window are added to the tail and cleared. The nodes
  are absolute, so the result does not depend on the order of planes, beyond f32 rounding.
- At the finish M is known: `g(node) = min(1, node / M / r0)^(k t)`, `t` from M over the floor as in the
  replay. The tail counts as r = 1/16. Then `num = sum g S`, `den = sum g S`. Where t = 0, today's `num`
  and `den` are used, so those places are today's bits.
- k, r0 and the ramp act only at the finish. The levels are chosen in the fold.

What it does to g (DERIVED, k 16, r0 0.5):

| Nodes per octave | Slots | r0 acts as | log2 g at r 0.07 / 0.11 / 0.2 (exact -45 / -35 / -21) |
| --- | --- | --- | --- |
| 2 | 7 | 0.40 to 0.53 | -48 / -48 / -21 to -16 |
| 4 | 11 | 0.46 to 0.52 | -48 / -48 / -48 to -19 |

The review passed r0 at 0.35, 0.5 and 0.8, so both lie inside the tested span. The far planes of the
lost blocks have r of 0.02 to 0.07 in the middle and 0.20 at the 95th percentile on r0 (MEASURED by
qf-haze).

## Costs

Base: 61 MP four-shot, plane 4752 x 3168, 12 planes, two half-stacks: 8734 MiB on the device today, of
which one accumulator is about 3600 (MEASURED total, render log). Times: night 11, 64 planes, candidate
22: later render 18.8 to 19.4 s with a main fold of about 12.8 s; first render 45.5 s (MEASURED,
`integration.md` 1172 to 1181). All other figures are DERIVED unless marked.

| | A: reference pass | B: from existing work | C: sliding slots |
| --- | --- | --- | --- |
| Device memory | +5 MiB (M at levels 2 to base) | +5 MiB | **+880 MiB (+10 %)**; 4 nodes per octave: +1378 (+16 %) |
| Later render | every 2nd +6.4 s (+34 %); every 3rd +4.4 s (+23 %); about 0 if M is kept under a key | about 0 with a kept map; else as A | **about +0.2 s (+1 %)** |
| First render | +4.4 to 6.4 s (+10 to 14 %) | small if the alignment is solved then; as A if it is already cached | **about +0.2 s (under 1 %)** |
| Extra reads | 1/2 or 1/3 of the main pass; beetle 7.7 or 5.1 of 15.3 GB | none, or as A | **none** |
| CPU fold | decodes and gathers those planes again: under 211 s on 421 s (ceiling; real cost UNVERIFIED) | as the device | under +7 % of the accumulate step, +0.46 GB per accumulator |
| Bit-equal folds | yes | yes | yes, with new kernels mirrored |
| Off costs | no pass | no map | 16-byte stand-in buffer, no dispatch |
| Main risk | misses the sharp plane; stale key | wrong quantity, not placed | g is approximate; memory |

The arithmetic:

- **C, memory.** Levels 2 to 7 hold 1,254,377 places. A slot is 13 x 4 bytes x that = 62.2 MiB. Seven
  slots and M: 440 MiB per half, 880 for two. It cannot go into the present accumulator banks: only
  about 497 MiB is free there and regions may not straddle. So it gets its own buffer (new binding 12),
  as the glint layer did. The gain maps (33 MiB) fit in the luma pyramid, free after the fold. The
  brief's form (8 buckets, two moments) is 995 MiB per half.
- **C, time.** Today's accumulate touches 502 M floats a plane and takes 4.0 of 27.7 ms of kernels
  (MEASURED, performance plan 3, section 3.6). The slots add 34 M, 6.7 %: 0.3 ms, 0.6 if scattered
  access doubles it. The fold waits mostly for decoding, so little of that reaches the wall. The rest is
  the finish: M read back (10 MiB), gain maps made on the host and sent up three times (100 MiB).
- **A, time.** The main fold runs at 0.20 s a plane (12.8 s / 64), bound by decoding and upload, which a
  reference pass needs in full: 32 or 22 planes. The first render's group checks are only moved forward
  by the journal (ARGUED). Reading member 1 alone would cost a quarter, but is another quantity: more
  noise, no highlight fusion. The review shows a factor of two in the noise scale loses the flakes
  (0.67).

## Why not A or B

- **B has no pass to use.** Before the main fold the program reads every plane only in the alignment,
  and only when no map is cached. That is member 1's green luma, not yet placed, not assembled, not
  fused. The preview folds every 8th plane, which the review rejects. The depth energies, the member-1
  plan and highlight planning all run during the main fold. M from an earlier render's fold would make
  the first and second pictures differ.
- **A is the fallback.** It gives the exact g. Its best form is every 2nd plane, with M kept on disk (5
  MB) under a key like `member_plan::refinement_key`. Its costs are a third more time on an uncached
  render and a key that must name everything the evidence depends on.
- **Also refused:** every plane's coarse bands on the device until M is known (7.0 GB, an aligned-frame
  volume); a power of the plane's own evidence with no reference (the lane measured that P1 and P3 miss
  each other).

## Points that were open, and the root's answers

The text below is as it was put. Answers: (1) the replay chooses the levels, and 2 to 4 if they are
equal; (2) one shared M; (3) off in the preview; (4) yes, at first, and listed as owed before any
default.

1. **The base.** C cannot make the base's weight from level 6's changed weight, as the review's "once"
   did. It uses `reduce(w6)`, today's base weight, times g at the base. That is also "once" but has no
   run. With levels 2 to 4 the question does not arise, and the memory is almost the same (867 MiB).
2. **The half-stacks.** Each half is finished alone, then both are added. I propose one M for all three
   finishes, the greater of the two halves', so that the halves stay parts of the full stack.
3. **The preview.** I propose the rule off there. The lateral-colour figures then stay today's, and the
   preview's two chunks need nothing.
4. **Refusals at first:** region repair, session fusion, `STREHL_HULL=per-level` and any configuration
   `config_refusal` names stop with a plain message.

## What could go wrong in the picture

- C: faint lines where M crosses a node, since r0 wobbles between 0.40 and 0.53. Look for them in smooth
  skin.
- C: a far plane with r near 0.2 to 0.3 is held down up to 2^5 less than by the exact g.
- All: samples from the highlight frames carry about ten times the variance, which marks the sharp
  plane's e down beside flakes. The yellow patch at 2134,1046 and the light lost along r2's outline are
  not explained.

## What to test first, to prove C wrong

In the review's `rule.py`, `factor()` returns g for every plane from stored arrays. Replace it by the
node form (replay only, under the lock) and run r0, r1 and r2. Write these lines down first:

1. On the 406 unjudged blocks: E at most 0.11 (exact 0.10) and light off at most 0.052 (exact 0.047).
2. Held blocks that end further off: at most 2 % (exact 0.5 %). Black px and ground within 2 % of the
   exact rule.
3. The difference between node form and exact rule stays under half the noise in held dark skin, and
   shows no lines along the contours of M.
4. The placebos with evidence 10 and 20 planes off still fail.
5. The same with `reduce(w6)` times g for the base, with levels 2 to 4, and with 4 nodes per octave.

If 2 nodes per octave fail and 4 pass, take 4. If both fail, C is dead: build A with a kept map.

---

# Appendix: what a successor needs to know about the fold

Paths are under `C:\dev\blog\death-of-software\projects\strehl\crates\`. P =
`strehl-core/src/pyramid.rs`, W = `strehl-gpu/src/fold.wgsl`, G = `strehl-gpu/src/lib.rs`, M =
`strehl-cli/src/merge_cmd.rs`. All VERIFIED by reading, unless marked.

## Evidence and weights

- **CPU:** `BandMerge::add_frame_with_gain_impl`, P 3762 to 4239. Per level k: `band_energy` into
  `ws.sq` (3819); `reduce(ws.ev)` into `ws.ev_next` (3898 to 3906); `fused_pooled_level` (3907; body
  5952 to 6025), which writes `ws.ev` and the weight; `accumulate_level` (4110; body 4247 to 4404).
- **The rule's e** is `ws.ev` right after k = 0: `sq / max(beta v, noise_unit_min)`, in the frame's own
  noise units. At k = 1 `ws.ev_next` is e on level 1. At k = 2 the default chain mixes in level 1's own
  energy, so a separate chain is needed: take `reduce(ev_next)` before k = 2 overwrites it, then reduce
  on to the base. Two small buffers (4.5 MiB). Same on the device with `ev_b`.
- The floor in these units is `cfg.gate` = 2. The replay divides M by that (`rule.py`, `Q.GATE`).
- The general route (3926 to 4015) is the test twin of the fused one (`FORCE_GENERAL_ROUTE`, 5840; test
  at 8731).
- Weight bounds: `exp(-60)` to `exp(80)` (P 2428). `num` holds `w L / 65536` (P 2415).
- **Base weight:** `reduce(ws.weight)` from level nb - 1 (P 4134 to 4142), then `accumulate_level(kb,
  ..)` (4165).
- **Device:** `GpuFold::record_fold`, G 2263 to 2436. Kernels `smooth_h`, `smooth_v`, `reduce_h`,
  `reduce_v`, `level` (W 469), `accum` (W 528). `level` reads `ev_b` and writes `ev_a`. Base: G 2429 to
  2435.
- `Recorder::accum` (G 568 to 602) sends four planes a dispatch; the first also adds `den`. **So M may
  only be updated after all three dispatches of a level**, or prepared in a dispatch before them.
  `l.scratch` is free then.
- Scalars per level come from `BandMerge::level_scalars` (P 3091), used by both folds.

## Accumulating and finishing

- Totals: P 2195 to 2341. Reset: P 3492 (CPU), G 2183 (device). Add: `absorb` P 4416, `EXTERNAL_ABSORB`
  P 3176.
- **Finish, host part:** `finish_plan`, P 5030 to 5074: the ensemble blend maps, computed on the host
  for both folds and sent up. **Make the gain maps here too.** Both folds then use the same numbers, and
  the device needs only multiply, add and divide. `FinishPlan` is at P 5451.
- **Finish, CPU:** `finish_with_report`, P 4813 to 4958 (soft-power resolve at 4867 to 4884).
- **Finish, device:** `finish_planes`, G 4265 to 4347. It writes the blend maps into `var_lv`; kernel
  `resolve`, W 1426.
- **Underflow:** g goes down to 2^-48 and w to 2^-87. Divide each place's slots by its largest slot
  `den` before g is applied. Subnormals are preserved on the device (`strict.rs` 85 to 133).
- **Half-stacks:** restoration is on by default for four-shot stacks and folds even and odd planes into
  two accumulators (`swap_half`, M 7774; `fold_accumulator`, M 7792). Order at the end, M 11895 to
  11925: both plans, finish even, finish odd, `device_absorb`, then the full finish at M 12053. One
  shared M must be known before the two plans at M 11907. Slots must last until the absorb.
- **Adding two slot sets:** take the greater M, move both to its window, then add. With both halves in
  one buffer this is one new kernel. `absorb_second_accumulator` (G 4355) only adds element by element.
- **Chunks:** one with half-stacks (M 11122 to 11130); otherwise `canonical_band_chunks` (M 9766). Leave
  `planning_accumulator_floats` (P 3438) alone: it sets the chunk count and so today's bytes.
- Partial read-back into the host merge: `read_chunk_into`, G 4528; `new_device_finish`, P 3297. M goes
  there.

## Device memory today

- `Layout::new`, G 188 to 329. Work arena (1.5 GB): plane, variance, luma and probe pyramids, scratch,
  `sq`, weight, `ev_a`, `ev_b`. Per accumulator: `num` and `usum` (12 planes, all levels), `den`, four
  ensemble sums, `lo` and `hi`.
- An accumulator spans two bindings under 2 GiB (`accumulator_banks`, G 945); more than two is refused
  (G 1593).
- `device_bytes` (G 1839) and `estimate_bytes` (G 1494) must include the slots: the room check (M 7079)
  reads the estimate before allocating.
- **Precedent for an optional buffer:** the glint layer. Stand-in G 1729; `enable_glint` G 3914 to 3972;
  binding 11 in `context.rs` 185 to 201; `make_binds` G 958; `rebind` G 1887. A new kernel also needs
  the `Kernel` enum (G 72) and `strict::ENTRY_POINTS`.
- A changed `fold.wgsl` makes the self-test run once more on each machine (it is recorded per shader).

## Passes over the frames before the main fold

| Pass | When | Planes and data | Kept |
| --- | --- | --- | --- |
| Alignment (`align_cmd.rs`: `load_or_solve_observed` 2712, `alignment_plane` 731) | no cached or given map | all; member 1's green luma at half size, not placed | the warp map |
| Lateral-colour preview (M 10286; `run_refined` 10490) | no kept refinement | every 8th (14 of 107 on the beetle), full fold, placed, assembled | `ca-refinements/` |
| Depth pre-pass, frame refinement | only when asked for | all | nothing |
| Main fold (M 11502 to 11740) | always | all; depth energies (8 px cells), member-1 plan, group checks and highlight planning run inside it | group and highlight journals, `member-plans/` |

A later render with kept results runs the main fold only. Per frame on the device: `gpu_start` (M 7169:
decode, upload, probe), then `gpu_finish` (M 7467), which has the frame's measured `beta`;
`fold_chunk_gpu` (M 7613).

## Cache keys (needed for option A only)

- `strehl-cli/src/merge_cmd/member-plan.rs`: `refinement_key` 436 to 512 (binary hash through
  `build_identity`, arguments, all `STREHL_*` but a short list, every RAW archive's SHA-256, every
  placement) and `prepare_store` 655 to 712 with `plan_key` 717. Because `refinement_key` takes every
  `STREHL_*` variable, setting the new switch runs the preview again once.

## The switch

- Follow `STREHL_PYRAMID_POOLED_RATIO`: a constant, a cached default, a `_from` parser that refuses a
  typo, a field in `MergeConfig` (P 1815), a line in `check_environment` (P 1545; called at `lib.rs`
  1241).
- Declare it in `scripts/check-defaults.py` and in `RENDER_ENV` of `byte-freeze.rs` (447).
- State it in the render's banner, as the site lift is at M 11294 to 11305. I found no other settings
  record written by the engine; that search was short (UNVERIFIED).

## Tests

- **GPU against CPU:** `strehl-gpu/tests/fold.rs`, ignored by default: `cargo test -p strehl-gpu --
  --ignored`.
  - `the_gpu_fold_is_bit_identical_to_the_cpu_fold` (73): 4 planes, two sizes, two chunks. Compares
    every total by bits, then the finished planes.
  - `twelve_planes` (248): both banks. `two_half_stacks` (310): both accumulators.
  - `device_finish` (391): `finish_planes` against `finish_with_report`, two halves, 12 and 4 planes,
    lift, hull.
  - Extend `snapshot` (56) with the slots and M. Run `device_finish` with the switch on, the shared M
    included.
  - Make sure M rises past several nodes late in the stack, and that some places stay under the ramp.
- **Self-test:** `strehl-gpu/src/selftest.rs`, `compare` 80, device finish from 140, `self_test` 216.
- **`byte-freeze`:** `strehl-cli/tests/byte-freeze.rs` with `byte-freezes.tsv` beside it. `cargo test -p
  strehl-cli --test byte-freeze`. Each row builds its own command and environment, renders in a child
  process (1709) with the `RENDER_ENV` names cleared, and compares SHA-256 and size (1928). Without the
  capture library it skips loudly; `STREHL_FREEZE_REQUIRE=1` makes a skip fail; `STREHL_FREEZE_IDS`
  picks rows. Two rows use the pyramid, both with four planes: **no row covers a twelve-plane fold**.
  The beetle and scarab values in the brief cover that.

## Order of work proposed

1. The replay test above. Report it, then wait.
2. CPU fold with slots, and the synthetic tests of the brief.
3. The same in the shader, then the bit tests, then the unset renders.
4. The beetle with the switch on, against the exact rule's crops.
