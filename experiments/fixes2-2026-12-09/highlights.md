# Fix round 2 of 2026-12-09, highlights lane (fix2-highlights-2026-12-09)

**Status:** done (author-run); the review lane has not read it. Code: b01dc7f3d on main (branch `fix2/highlights`).

Worktree `C:\strehl-wt\highlights`, branch `fix2/highlights` from origin/main 967da548c. Scratch
`C:\strehl-scratch\sw\fix2-highlights`. Every render through [highlights/render.py](highlights/render.py)
(e1m1's driver: the desktop's render settings, caller STREHL_/RAYON_ removed, a private
`STREHL_CACHE_DIR` per tag, `--master`; sha256 of master.tiff and result.tiff), under render.lock.
No timings (other lanes busy, owner may be gaming). Python 3.12.

## A. The hand-over gate (M1)

**What the gate tests (VERIFIED by reading, `highlight-fusion.rs` `fit_pair`).** After the ratio
fit, the hand-over sites (base green at 0.50-0.75 of the pin, nothing within 4 photosites at the
ramp) give `k x companion / base`; its median must lie in 1 +- 0.03 **only when there are at least
400 sites and the companion is the plane's own** (or the ratio is the commanded one, unmeasured).
Borrowed companions with a measured ratio are reported only, by design (their sites move with focus;
MEASURED on the dragonfly, comment at `HANDOVER_LIMIT`).

**M1 (MEASURED, `m1-main`, main 967da548c, master `3aa46098...` = e1m1's).** The four planes outside
the limit ([highlights/results/m1-main-handover.txt](highlights/results/m1-main-handover.txt),
[highlights/handover_table.py](highlights/handover_table.py)):

| plane | companion | ratio cells | ratio | hand-over median (spread) | sites | gated |
| --- | --- | --- | --- | --- | --- | --- |
| 10 | 9 (borrowed) | 25 412 | 10.186 | 0.944 (0.046) | 112 | no: < 400 sites, borrowed |
| 12 | 11 (borrowed) | 25 849 | 10.077 | 0.943 (0.041) | 137 | no: < 400 sites, borrowed |
| 17 | 17 | 27 129 | 10.110 | 0.958 (0.085) | 175 | no: < 400 sites |
| 22 | 21 (borrowed) | 25 647 | 10.016 | 1.041 (0.046) | 57 | no: < 400 sites, borrowed |

No M1 plane has 400 hand-over sites (the most is 209): the gate never applied, which is the design.
The ratios are measured on 19 845-27 129 cells with halves within 1 % and within 0.25 EV of the
commanded 10, so the ratio the gate exists to check is held by the cells. The 57-175 sites lie
around a few razor glints (spatially correlated: one or two glints' surroundings), and three of the
four companions are borrowed (the next plane's focus). The zero-shift fallbacks in M1's log
(frames 9, 25, 41, 233) are not these planes' companions (their recorded shifts are not zero).

**Decision (ARGUED).** Keep the gate. Refusing these planes would leave their glints at the base pin
(GH3: worse than a 4-6 % level difference on the ~100 sites beside a glint, under the ramp), and a
local disagreement there is not a ratio error. The defect was the report: the summary printed
"hand-over median 0.9912 (planes 0.9430-1.0410)" beside a gate it did not say it had not applied.

**Fix (no pixel can move).** `handover_gated(cells, sites, borrowed)` is the gate's one rule, used by
`fit_pair` and the report; `Record.borrowed`; the JSON report gains `handover_gated`; the summary
says which planes were only reported. M1 after the fix (MEASURED, `m1-fix3`, master and result
identical to `m1-main`):

> hand-over median 0.9912 (planes 0.9430-1.0410; gated by 1 +- 0.03 on 0, only reported on 14: 14
> with fewer than 400 sites, 0 borrowed with a measured ratio; outside the limit, not gated: plane 10
> 0.944 (112 sites, borrowed), plane 12 0.943 (137 sites, borrowed), plane 17 0.958 (175 sites),
> plane 22 1.041 (57 sites, borrowed))

Test `the_summary_says_which_hand_overs_were_gated` (M1's four planes plus a gated control).
`STREHL_HIGHLIGHT_SHIFT` plays no part: its fallback (a zero shift) was not taken on these planes.

## B. Restoration's near-clip test (E1 arm B)

**Root cause (VERIFIED).** `optical-restore.rs` tested every planned tile against
`CLIP_FRACTION` (0.80) of the base exposure's `range` in `keep_cool_predictions`, `refuse_hot_tiles`
and `restore`. The merged planes (and the reference frames, prepared through the same fusion, plan
X4) reach the fused ceiling, so on E1 arm B (base 0.4 s clipping part of the PLA, rungs 1/10 s and
1/160 s) every tile was "near clipping" in a master that is not clipped there: 200/200 refused,
restoration NOT APPLIED.

**First attempt, rejected (MEASURED, `*-fix`).** Testing at the fused ceiling (the shortest
exposure's, x64 on E1 B) takes the fused glints' tiles too. It moved every highlight stack, not
only where the bug fires, and the restoration measures worse there: G blend transfer 0.93 -> 0.79
on arm A, 0.96 -> 0.81 on the butterfly (`bfly-fix`), designed rise x1.85 -> x7.63 on arm A. Kept
as `STREHL_RESTORE_CLIP=fused`, not the default.

**Fix (`STREHL_RESTORE_CLIP=step`, default).** `near_clip` tests the base's range first; only if it
leaves fewer than `MIN_TILES` (8, the restoration's own minimum) tiles not near clipping does it step
to the next fused exposure's ceiling (`highlight_fusion::fused_ceilings`: the base's range times
where each stacked exposure pins), and so on. Without fusion, and whenever the base's range leaves 8
tiles, the clip is the base's, bit for bit; `base` restores the old test. The log says when the clip
was raised. Test `a_base_that_clips_every_tile_is_tested_at_the_next_ceiling` (12 planted tiles,
every one at 2x the base's range, three with a 50x glint: base refuses all 12 = the bug; `step` at
the 4x rung keeps 9; `fused` 12; nine clean tiles keep the base's clip bit for bit).

## C. Tone read the base's pin (E1 arm B)

**Root cause (VERIFIED).** `tone-subject.rs` marks quads "pinned" at `PIN_NEAR` (0.95) of the base
exposure's ceiling (deliberately: the dragonfly's fused ceiling placed white 3.6 stops too high).
On E1 B the 0.4 s base pins the body itself, so 37.3 % of the subject was set aside as pinned and
the diffuse level was read from what was left.

**Fix (`STREHL_TONE_PIN=step`, default; `base` restores).** `Pins` steps through the same fused
ceilings: pinned is judged at the first ceiling at which at most `PIN_SHARE_LIMIT` (2.5 %) of the
subject's quads (undilated) lie at 0.95 of it. The limit is set from the stacks in hand (MEASURED,
`*-fix3` logs): 0 % (M1), 0.23 % (arm A), 0.47 % (green scarab ladder), 0.99 % (butterfly; 9.95 %
once dilated, so the undilated share decides) against 5.63 % on E1 B. Merge publishes the ceilings
(`set_fused_ceilings`); tone uses them only if the render was fused and their top matches the
writer's headroom. Tests `a_base_that_clips_the_body_is_judged_at_the_next_ceiling` and
`the_pinned_bits_count_the_ceilings_a_triple_reaches`.

## Evidence (MEASURED unless marked)

Binary `strehl-fix3.exe` (sha256 7cf295a6...af928, worktree code as committed) against
`strehl-main.exe` (967da548c, 8104915b...). After those renders the tone switch's default value was renamed `fused` -> `step`
(strings only; `base` unchanged, the arms used `base`). Hashes in [highlights/results/hashes.txt](highlights/results/hashes.txt),
every number in [highlights/results/summaries.txt](highlights/results/summaries.txt).

**Controls first: stacks where the bug does not fire are byte-identical** (master.tiff and
result.tiff sha256, fix3 = main):

| stack | why | master | result |
| --- | --- | --- | --- |
| life-size weevil `stack-1795476520452-8651` | no highlight groups | 769d42ff... | c17a422c... |
| M1 `stack-1796815577662-6379` | fused, 0 hot tiles, 0 % pinned | 3aa46098... | 00bbaacb... |
| E1 arm A (1/10 s base, copy) | fused, 63 tiles kept, 0.23 % pinned | 1f12ace8... | 5987db2a... |
| butterfly `stack-1796648455445-2293` | ladder, 53 tiles kept, 0.99 % pinned | 3b5c42fe... | 006b3c02... |
| green scarab ladder `stack-1796555766941-2293` (2026-12-06) | ladder, 130 tiles kept | cb15f642... | 35cd4b6b... |

Byte-freeze (`tests/byte-freeze.rs`, release, `STREHL_FREEZE_REQUIRE=1`, each row under render.lock):
5/5 coffee-bean rows exit 0 on the final code.

**E1 arm B (`stack-1796817766087-6379`), where the bug fires:**

| arm | tiles near clipping | restoration | G MTF at 0.3 cy/px system -> restored (target) | set aside / pinned | white (stops over diffuse) | median placed |
| --- | --- | --- | --- | --- | --- | --- |
| B main | 200/200 | not applied | - | 37.47 % / 37.25 % | 1.342 (+2.15) | 0.143 |
| B fix3 | 125/200 (clip at x4.00) | applied | 0.14 -> 0.39 (0.42) | 8.35 % / 6.39 % | 3.631 (+0.97) | 0.050 |
| B, restoration fix only (`STREHL_TONE_PIN=base`) | 125/200 | applied | 0.14 -> 0.39 (0.42) | 45.55 % / 45.16 % | 1.580 (+2.18) | 0.116 |
| B, tone fix only (`STREHL_RESTORE_CLIP=base`) | 200/200 | not applied | - | 5.68 % / 4.39 % | 3.416 (+0.79) | 0.056 |
| A main (same scene, 1/10 s base) | 137/200 | applied | 0.19 -> 0.37 (0.42) | 4.48 % / 2.14 % | 1.081 (+0.59) | 0.042 |

Same scene, same rendering (DERIVED): B's linear scale is 4.0x A's (median luminance 0.196 against
0.0488 x 4 = 0.195). A's white x 4 = 4.32; B fix3 3.63 is 0.25 stops under it, main's 1.34 was 1.69
stops under. Median placed 0.050 against A's 0.042 (main 0.143). B fix3's G blend transfer 0.89
against A's 0.93. The master's pixels do not depend on tone (VERIFIED: main and tone-only masters
have equal float32 pixels; only the DisplayBaseline tag differs).

Native crops (result.tiff 16-bit >> 8, 400 px, no resampling, one transform), in
`C:\strehl-scratch\sw\shared\fix2-highlights`: `e1b-main-*`, `e1b-fix3-*`, `e1b-fix3-toneonly-*`,
`e1a-main-*` at the same boxes (`ridges` x2400 y2400, `razor-edge` x5950 y2800, `pla` x5200 y2400,
`right` x8000 y3000); `e1b-fix3-overview-1-to-16.png` (orientation only). Looked at: B main is washed
out (body lifted about a stop and a half); B fix3 and A main read alike in level and contrast.

**Open (UNVERIFIED):** B fix3 still pins more than A (0.40 % undilated at x4 against A's 0.23 %;
dilated 6.4 % against 2.1 %), which keeps its white 0.25 stops under A's. Candidates: the rung-2
noise of D below; per-colour ceilings. The subject outline on M1 and E1 is still the butterfly's
(13 448 451 quads, 89.3 % of the frame): the outline lane's fix changes every tone number here, not
the comparisons between arms.

## D. "The second rung hands over early and noisier" (E1)

**Hand-over level (ARGUED, not found).** The ladder (`merge_ladder` / `fuse_ladder_planned`,
`highlight-fusion.rs` ~1370-1480) blends rung 1 toward rung 2 by `ramp` of the brightest raw code
of rung 1's group within +-GUARD (2) photosites, 0.75-0.90 of the pin; the base's hand-over at the
gather uses the same `ramp` on the base group's brightest code over a window at least as wide
(`dilated`, widened by the gather footprint). A wider window hands over earlier, so the code
predicts B's rung hand-over no earlier than A's base hand-over. Counts agree: B's ladder blended
55.1 M photosites across members against A's 69.9 M patched sites (DERIVED, units differ). The
e1m1 observation is not explained by the trigger; not changed.

**Noisier (ARGUED, a documented approximation).** In a ladder the fold's variance for the fused
companion is computed at the longest rung's scale (`k_var`, `highlight-fusion.rs` 3605-3611: "a
shorter rung's sample is taken as the longest's would be at that level, which underestimates its
shot noise by the rungs' ratio"). On E1 B the rung-2 samples (1/160 s) carry 16x less variance than
they have (4x in sigma); in arm A the same 1/160 s group is the companion and its variance is exact.
An underestimated variance makes the fold's noise gate treat noise as detail (selection instead of
averaging), which matches B's 1.5-2.4x finest-band energy over that band. Not clearly a bug (it is
written down), and a fix (carrying each site's rung weight into the variance) moves every ladder
stack: proposed for a later round behind a switch, measured on the butterfly and the scarab.

## Cost (ARGUED; no timings taken)

Without fusion, or when nothing fires: one extra count of the planned tiles against the base's clip
(200 crops, the same test `refuse_hot_tiles` runs), and tone's pinned bits as u8 instead of bool in
the existing pass. When the restoration fix fires it gathers the kept tiles' reference frames, the
work the restoration does on any stack (E1 B: 75 tiles). Wall times in the summaries are
uncontrolled (other lanes, cache warm-up) and are not a measurement: the root's rule-51 timings
decide.

## Checks

- `cargo test --locked -p strehl-cli --lib`: 509 passed, 13 failed, exit 101. The 13 are the
  private-data `gatefloor` / `known_scene_benchmark` tests that fail on main (e.g. "root provides a
  fresh output directory"); the same 13 before and after.
- `cargo clippy --locked -p strehl-cli --all-targets --no-deps -- -D warnings`: exit 101, 37 errors,
  none on a changed line ([highlights/mine.py](highlights/mine.py) maps them to the diff).
- `cargo fmt -p strehl-cli -- --check`: no change asked on a changed line (the crate has older
  unformatted code).
