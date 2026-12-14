# Lane restore-plan: the restoration lost on highlight-ladder stacks under windows-first

Ledger row frontier-impl-restore-plan-2026-12-13. Worktree `C:\strehl-scratch\impl\wt\restore-plan`, branch
`impl/restore-plan`, from main a057e090c (candidate 7's code; no R3, no round 7 of lane restore-gear). Built into
lane restore-gear's target folder (`CARGO_TARGET_DIR`, shared dependencies). Scripts in
[restore-plan/scripts/](restore-plan/scripts/); renders through lane restore-gear's `render.py` and `memwait.py`.
Labels: MEASURED, VERIFIED, DERIVED, ARGUED, UNVERIFIED.

## The fault

Found by lane restore-gear (R11): on main, E1 (the closest-focus f/8 stack, `D:\StrehlCaptures\stack-1796817766087-6379`,
a 0.4 s base under 1/10 s and 1/160 s highlight rungs) is written unrestored: "0 usable in-focus tiles (200 planned,
0 missing a reference frame, 200 near clipping)". The 12-09 build (the witness gate) restored it.

- **Mechanism** (VERIFIED by reading `crates/strehl-cli/src/merge_cmd/optical-restore.rs`): under windows-first (main's
  default) the restoration's plan is member 1's (lane gate-windows, round 5). `refuse_hot_tiles_in` refuses a tile
  when either reference frame's member 1 has a sample over 0.80 of the base exposure's range, with no fused
  ceiling: member 1 holds no fused highlight. The 12-09 fix for exactly this stack (`STREHL_RESTORE_CLIP=step`: when
  the base's range leaves fewer than 8 tiles, test at the next rung's ceiling) runs only on the witness path, which
  judges the merged planes. E1's base clips the body in every planned tile, so member 1 refuses all 200.
- **Why the stored fit does not step in**: refused-near-clipping ends as "short" with 0 usable tiles, and the
  short-stack rule needs at least one (the noise spectra come from the tiles), so at 0 it declines.

## The fix: `STREHL_RESTORE_MEMBER_FALLBACK` (default `on`; `off` gives main's behaviour)

Commits e0c399127 and 741fca247. Under windows-first, when member 1's verdicts leave fewer than `MIN_TILES` (8) tiles
cool **and** the merged planes, judged as the witness path judges them (`near_clip`, the `step` level of 2026-12-09),
leave at least 8, the member-1 plan is cleared and the same planned tiles are judged on the merged planes; the
restoration's own per-tile test then reads the merged planes too, as on the witness path. Otherwise member 1's
verdicts stand, so a stack short either way renders exactly as before. `off`: member 1's verdicts always. The tiles
and their reference frames are still the ones the member-1 plan chose (from member 1's depth); only the near-clip
verdict changes. Declared in `scripts/check-defaults.py` (quality, default on).

- The first version (e0c399127) fell back whenever member 1 left fewer than 8. On B7 (a 3.2 s stack with no rungs,
  2 cool tiles in member 1 and 1 in the merged planes) it took a different single tile and B7's master moved
  (`da51a74f` against `58876af3`). The second (741fca247) adds the merged-planes condition; B7 is then unchanged.
- Log words: "only 0 cool in member 1, fewer than the 8 the cutoff fit needs, and 83 in the merged planes: judged on
  the merged planes instead, as the witness gate does (STREHL_RESTORE_MEMBER_FALLBACK=off keeps member 1's
  verdicts)"; and on a stack short either way: "only 2 cool in member 1 and 1 in the merged planes, fewer than 8
  either way: member 1's verdicts kept".

### Tests (failing first)

- `a_member_plan_short_of_cool_tiles_is_judged_on_the_merged_planes`: failed to build before the fix (E0425: no
  `refuse_hot_tiles_with`). Planted 10 tiles: **7 cool** in member 1 (merged planes 9 cool) falls back and refuses
  only the tile hot in the merged planes, the plan no longer member 1's; `off` keeps member 1's 7; **exactly 8 cool**
  keeps member 1's verdicts with the switch on.
- `a_member_plan_short_either_way_keeps_member_1s_verdicts`: member 1 leaves 2, the merged planes 7 (a base clipped
  with no rung to lift it): member 1's verdicts and plan are kept. It **failed on e0c399127** (the first version fell
  back) and passes on 741fca247.
- The existing `a_member_plan_refuses_on_member_1s_maxima` (3 planned tiles) now reads the `off` path explicitly.
- `cargo test --locked -p strehl-cli --lib`: 650 passed, 13 failed (the known private-corpus set: gatefloor 2, m194f
  5, m194g 6), 31 ignored; "Compiling strehl-cli". `optical_restore`: 41 passed. Clippy (`--all-targets -D
  warnings`): 36 findings, none in `optical-restore.rs` (all in other files, as on main). `rustfmt --check`: clean.
  VERIFIED.

## Acceptance

Build `strehl 0.1.0-alpha.6 (741fca2475f8)`, release, SHA-256 `3f6026721c94f3b5...`. Every render: fresh private
cache deleted after, GPU lock, below-normal priority, 35 GB free first, one at a time; B7 reads a copy of the store's
two screened seeds. Every capture listing unchanged.

1. **E1 on the default path is restored again.** Master `dcc1f031`; with `off` `8cb6bcf1` (main's, unrestored).
   Not identical to the witness-gate master `d53c9a0f`, as expected: the four-shot data differ (windows-first places
   every group from its own windows) and so do the planned tiles' frames (member 1's depth). Report lines: 117 of
   200 planned tiles near clipping in the merged planes at the 1/10 s rung's ceiling (x4.00 the base's range), 83
   usable; cutoffs R/G/B 0.389/0.436/0.502 (witness 0.382/0.428/0.492, with 125 of 200 near clipping there), relative residual 0.0192; target
   0.70 px, designed rise x5.18 (witness x5.57). MEASURED. Crop: `restore-plan/pictures/e1-main-vs-fix.png` (x 5816,
   y 3000, round 3's E1 place; A main, unrestored; B the fix): B is crisper in the facet sparkle and the edge.
2. **Nothing else moves** (fix on; masters):

   | Stack | Member 1: near clipping of planned | Fix on | Main / fix `off` |
   | --- | --- | --- | --- |
   | Product, GPU | 5 of 40 | `dbbd6f27` | `dbbd6f27` (main) |
   | n1, GPU | 0 of 106 | `ecd2a33a` | `ecd2a33a` (main) |
   | B7, GPU | 5 of 7 (2 cool; 1 in the merged planes) | `58876af3` | `58876af3` (`off`) |
   | B7, CPU fold | as above | `58876af3` | `58876af3` (main) |

   Every stack with 8 or more cool tiles in member 1 never enters the new branch (the condition is `cool < 8`); the
   test with exactly 8 pins it. VERIFIED.
3. **A second affected stack:** none among those checked. Member 1's near-clipping counts with the fix: the ladder
   scarab (`D:\StrehlCaptures\stack-1796555766941-2293`, f/5.6, every plane with a highlight companion) 84 of 200
   (116 cool; restored on its stored fit, its own fit at the ceiling); dense 1 (`day2\stack-1797018102476-643`) 0 of
   8; the held stack (`day2\stack-1797021511920-643`) 2 of 65. None takes the new branch. MEASURED.
4. **Controls:** 7 and 8 cool planted (above). A stack with no rungs and a clipped base stays as it is: with no
   fused ceiling the merged planes are judged at the base's range, which a base clipped everywhere also fails, so the
   fallback is not taken and member 1's verdicts stand (B7 is the real case: 1 cool in the merged planes). That is
   right: its clipped samples are clipped in every frame, so no test can find unclipped spectra there, and taking a
   different single tile would change its picture without making it measurable. ARGUED from MEASURED.
5. **Rough wall time for E1** (one render each, not a rule 51 timing): main / `off` 25 s (unrestored; CPU load 0 %
   at the start, 40 GB free); the fix 45 s (restored: the reference gather 1.6 s and the restoration; CPU load 71 % at
   the start, because this lane's own `cargo test` ran beside it, 39 GB free). MEASURED (rough).

## Scratch

E1's two masters kept in `C:\strehl-scratch\impl\restore-gear\out\rp-e1-off` and `rp2-e1` (about 1.4 GB); the other
renders kept only their logs.
