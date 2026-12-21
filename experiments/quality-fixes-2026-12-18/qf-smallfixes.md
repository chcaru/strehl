# Lane qf-smallfixes: the small correctness defects the quality hunt log leaves open

Status: built, not merged. Worktree `C:\strehl-scratch\impl\wt\qf-smallfixes`, branch `impl/qf-smallfixes`,
base main of 2026-12-20 (commit ids below are the cherry-picked ones on `impl/qf-c23`). Ledger row `quality-fixes-qf-smallfixes-2026-12-20`. Scratch (logs, scripts, renders):
`C:\strehl-scratch\impl\qf-smallfixes\`. Method for each item: a test that fails on the base for the reason the
log gives, seen to fail, the fix, the test seen to pass; one commit per item (Q25 and Q60 share one, below).

Left out by the brief: the capture-side items Q37, Q38, Q39, Q41 and Q44 (not started).

## Items

| Item | Result | Commit | Evidence |
| --- | --- | --- | --- |
| Q65 relief cache evicts an empty slot | FIXED | `f8ce6612f` | test `a_held_empty_slot_is_never_forgotten` failed on the base ("the held empty slot was forgotten"), passes |
| Q63 pin count reads member 1 only | FIXED | `b3004bebd` | test `the_auto_count_reads_every_member_of_a_four_shot_group` failed on the base (left 0, right 2), passes |
| Q64 highlights line names `lift` under `auto` | FIXED | `8b521567d` | test `the_highlights_line_names_the_pinned_hue_setting_in_force` failed on the base ("=lift"), passes |
| Q58 flaky `cancellation_during_development_publishes_no_partial_pixels` | FIXED (test race) | `91701a274` | below |
| Q45 read-ahead: fold panic hangs; panicking reader hangs its taker | FIXED | `5f2156abb` | both tests failed on the base by timeout (20 s, 10 s), pass |
| Q62 queued re-stack carries no recipe | FIXED | `8192de4f6` | test failed on the base (photo `None`), passes; desktop exercise below |
| Q52 `strehl align` makes the ordinary map silently | FIXED (asked by name) | `bebc406cd` | below |
| Q19 depth sidecar lacks the cover scale | FIXED for k and centre; disparity scale and sign LEFT | `e29d85a50` | below |
| Q60 record half: which stored fit a picture used | FIXED (record); refusal LEFT | `6c285d395` (with Q25) | below |
| Q25 restoration row: rise over budget, why a fit was borrowed | FIXED | `6c285d395` (with Q60) | below |

## Q58: the race

Test set-up, not the product (MEASURED with a probe of the old pattern, never committed): a whole development of
the test's patch took 62 to 123 ms, and the test cancelled after a 1 ms sleep that lasted 1.02 to 1.75 ms. The
old test expected `Err` but got `Ok` when the development finished before the cancel; the product correctly returns
the whole patch then. With the cancel 200 ms late the old pattern returned `Ok` 20 of 20 times; on time, 0 of 300
and 0 of 50. The fix: under `#[cfg(test)]`, `display-region.rs` calls `tests::row_developed(cancelled)` after
each row; the test arms a hook that sets its own cancel flag after 8 rows of a 2048 x 1536 patch, then asserts
`Err`, and that the rows developed stop short of the patch. No sleep, no retry. A non-test build compiles the same
code (ARGUED from the diff). The strehl-edit test binary passed 40 of 40 whole runs (MEASURED, `repeat-edit.log`).

## Q45: the read-ahead's two hangs

(a) A panic on the fold's thread inside the decoders' scope skipped `ahead.stop()` and the shelf's `clear`, so
the scope waited for ever on decoders waiting for room in the window. `DecodeAhead::end_on_unwind` (a guard made
just before `fold_pool.install` in `merge_cmd.rs`) stops the decoders and clears the shelf when it drops while
panicking; on the normal path it does nothing, so the fold's own end keeps its order. Test
`a_panic_in_the_fold_ends_the_pass_and_does_not_hang` (a scope with the real decoders and a counting source; the
fold panics after two frames; the outer thread waits 20 s): with a guard that does nothing, `Err(Timeout)`; with the
guard, it returns (MEASURED, `t6-cli.log`, `t8-cli.log`).

(b) A reader that panicked while its file was `Reading` left the taker waiting for ever. `preload.rs`'s fetch now
takes its reader as a closure, and a guard around the read marks the file `Gone`, gives its room back and wakes
waiters, as a failed read does. Test `a_reader_that_panics_marks_its_file_failed`: on the base the take waited past
10 s (`Err(Timeout)`, `t6-codec-before.log`); fixed, it returns and the shelf holds 0 bytes after `clear` (MEASURED,
`t8-codec.log`). The two shelf tests now share a lock, since the shelf is process-wide.

## Q52: `strehl align` and the in-focus map

A refusal of `STREHL_ALIGN_TILES` would break the sessions (`session-cmd.rs` always runs `align` and then renders
with its map), and running the in-focus solve whenever the variable is unset (its default is on) would change
every session's render without a switch. So (`align_cmd.rs`, `align_makes`):

- `STREHL_ALIGN_TILES` set to an on value: `align` solves the in-focus map on top of the ordinary one, as a render
  does, and writes it to `--out` or under the render's own cache key (`infocus_key`, now shared with the render's
  path); without `--out` the ordinary map is cached under its own key too, as a render caches it.
- Unset: the ordinary map, byte for byte as before, and a plain note that a render solves the in-focus map, so a
  render given this map through `STREHL_WARPMAP` differs from its own, and how to make that map here.
- `ladder` or `off`: as before, no note.

Unit test `align_makes_the_in_focus_map_when_asked_and_says_so_when_not` (it does not compile on the base, which
has no such choice).

End to end on the 12-06 ladder (`D:\StrehlCaptures\stack-1796555766941-2293`), each under the lock with
`STREHL_ALIGN_TILES=infocus`, `STREHL_PIXEL_SHIFT=remosaic` and a private cache, `strehl align <capture> --out`
(MEASURED, `renders/work/q52-*/align.log`, `renders/ledger.txt`):

| Engine | Strategy written | Map sha256 (16) |
| --- | --- | --- |
| candidate 22's package (`c22b`) | `S3-ba-unit-measured-component-v1` (the ordinary map) | `8b472e36acc520e5` |
| this branch (`qf-smallfixes-2e7101c0aa00`) | `S4-infocus-information-v1`, census span 4 0.14 px against the ordinary 0.16 px, in-focus map chosen | `45637d80210bdb2c` |
| the render's own in-focus map for this capture (qf-restack's, the one the identity renders pin) | the same | `45637d80210bdb2c`: **byte-identical** |

So `STREHL_WARPMAP` given this branch's align map isolates a render exactly (VERIFIED by hash).

## Q19: the cover scale in `result.depth.json`

The sidecar gains `cover`: for the scale path `{"mode": "scaled", "k", "centre_plane_px": [w/2, h/2],
"reference_plane_px": "centre + k * (result plane px - centre)"}`; for a crop `{"mode": "cropped", "k", "scale":
1.0, "rect_plane_px"}`; `uncovered` or `unaligned` otherwise. The centre is the plane centre because placements act
about it (`strehl_core::align`, module note and `Similarity`; `cover_scale` uses `w/2, h/2`) (VERIFIED by reading).
Tests: the existing sidecar test now asserts `cover` (k 0.9872, the review's figure, centre 4752, 3168), and
`the_cover_record_names_a_crop_and_no_alignment`. Neither compiles on the base (`write_map` takes no cover).
On a real render (the dragonfly identity render below, `renders/work/dfly/result.depth.json`) the sidecar reads
`{"mode": "scaled", "k": 0.987184641855805, "centre_plane_px": [2376.0, 1584.0], ...}`, the plane being 4752 x 3168,
and the same render's log says "field of view scaled to 0.9872" (VERIFIED).

LEFT: the disparity scale and the sign. The engine knows neither the numerical aperture nor the distance a frame
step moves the focus, and it does not measure disc growth per frame, so a disparity scale would be a new
measurement, not a field to write. The sign ("index increases toward the camera") depends on the direction the rig
stepped; the review confirmed it on the owner's stacks only, and no record the engine reads states it. Both need
a design choice the log does not settle.

## Identities (MEASURED; `renders/ledger.txt`, `renders/work/<tag>/stack.json`)

This branch's release engine (`STREHL_BUILD_ID=qf-smallfixes-2e7101c0aa00`, `cargo build --locked --release -p
strehl-cli --bin strehl -p strehl-ui --bin strehl-ui`), GPU fold, one job per lock turn (`renders/myrun.py`,
adapted from the integrator's `run22.py`): the identity units' environment, `STREHL_DECODE_THREADS=4`,
`STREHL_READ_AHEAD_MB=2048`, `STREHL_PYRAMID_WORKERS=2`, a private cache per job, no inherited `STREHL_*`.
Alignment pinned to qf-restack's maps as in `night22.py`, except night 11's close-up, which solved its own in its
private cache (as `timing22.py`'s typical cell). Each master was hashed and then deleted. Every capture's listing
was unchanged.

| Stack | Master (sha256) | Reference | Lift path, main pass (candidate 22 in brackets) | Lowest available |
| --- | --- | --- | --- | --- |
| dragonfly | `754588422a1482eb...` | `75458842`: equal | 0 of 151 (0 of 151) | 33.2 GB |
| glitter weevil | `20206763fa66fb21...` | `20206763`: equal | no fused planes (none) | 36.8 GB |
| green scarab | `af2f8af5f5405132...` | `af2f8af5`: equal | 0 of 182 (0 of 182) | 33.9 GB |
| 12-06 ladder | `6816d8d2b1a51015...` | `6816d8d2`: equal | **12 of 135** (8 of 135) | 33.2 GB |
| 12-05 green-gold scarab | `704a43aa6ca53337...` | `704a43aa`: equal | 135 of 135 (135 of 135) | 34.5 GB |
| night 11 close-up | `cc01f466981193a7...` | `cc01f466`: equal | 0 of 62 (not recorded for candidate 22) | 30.3 GB |

Q63 per stack: only the ladder's count changed. With every member of a four-shot group counted, 4 more of its
fused planes hold a pinned photosite in their companion, so 12 instead of 8 take the lift path (the most on a plane
9). Its master is still byte-identical. Why 4 more lift-path planes change no output sample is UNVERIFIED: a likely
reading is that their extra pinned photosites lie only in members 2 to 4, where the lift has nothing of member 1's
to change, but no per-plane comparison was made. The other stacks' counts are unchanged, so their masters could
not move through Q63. The ladder's preview pass reads "0 of 17 fused planes ... the most on a plane 4" in this build
and in candidate 22 alike; that wording looks inconsistent with a threshold of 1 and was not investigated.

## Desktop exercise: Q62 and Q25 (MEASURED; `renders/deskq.py`, `renders/desk/result.json`)

One lock turn from 14:46 to about 14:50: a headless scratch desktop of this branch's package (`Strehl.exe` sha256
`293e8832...`) on the 12-05 green-gold scarab, with a scratch catalog, cache and LOCALAPPDATA and the pinned map,
driven only through `scripts/strehl-control.py`. Steps: `start_stack`; `set_adjustments` contrast 37;
`queue_stack` on the catalog's stack; `shutdown` (accepted, saved); the process was gone afterwards. The capture's
listing was unchanged.

| Check | Result |
| --- | --- |
| Q62: the queued re-stack's own folder (`...-1`) writes its edits file with the saved recipe | contrast 37 (VERIFIED); on the base the re-stack carried no recipe (the unit test) |
| both masters | `704a43aa6ca53337...`, equal to the reference (VERIFIED) |
| Q25: the restoration row, first render and re-stack | "Restored with a stored lens cutoff (0.768 cycles/px from stack-1795371396674-6430, focus 16120; this stack 23023): this stack could not measure its own (its own fits reached the limit) ..." mark Look (VERIFIED) |
| Q60: the engine's event in both `render.log` files | `... fitted=0.900 why=own-fit-at-limit fit_origin=seed fit_build=0.1.0-alpha.6 fit_recorded=0 ... rise=1.69 budget=1.70 rise_within=yes` |

Not exercised in the desktop: the over-budget words (this stack's rise 1.69 is within 1.70; unit-tested only), and
the run record's `restore_from` / `restore_fit`: the headless session computed no depth signature, so no
`depth-signatures.json` was written (unit round trip only). The Look mark on a stored fit is the base's rule.

## Not checked

- Q60's round trip through the installed build's own binary (rule 56 asks for it; only unit tests and reading).
- Q25's and Q60's desktop tests do not compile on the base, so "fails on the base" is ARGUED for them.
- Run records cached before this build keep their old rows until their log is replayed.
- Why the ladder's 4 extra lift-path planes leave its master byte-identical (above).
- Q19's disparity scale and sign: LEFT, as above. Q60's refusal half: LEFT, as above.
- Lock use: the strehl-cli test turn held the lock from 11:02 to 11:17, about 15 minutes, at the rule's limit;
  `myrun.py` once held the lock for about 3 minutes while it waited for this lane's own release build.

## Checks (MEASURED; exit codes captured before filtering; `--jobs 6`, `--test-threads 6`)

| Check | Result |
| --- | --- |
| `cargo test -p strehl-cli --lib --bins --tests --no-fail-fast`, head `6c285d395`, under the lock (`t13-cli-head.log`) | 101: 710 passed, 13 failed, 37 ignored; the 13 are the integrator's known names (`gatefloor` green probe and parallel writeback, 5 `m194f`, 6 `m194g`); the freeze test reproduced its 5 renders |
| the same before the last fix (`t10-cli.log`, run before the 11:00 lock rule) | 709 passed, 14 failed: the 13 and `a_failed_channel_cannot_lift_the_joint_cutoff` (an assertion Q60 made stale; fixed) |
| `cargo test -p strehl-ui --no-fail-fast`, head `6c285d395`, under the lock (`t13-ui-head.log`) | 0: 2,046 passed, 0 failed, 65 ignored (the integrator's 2,043 for candidate 22, plus this lane's 3 desktop tests) |
| `cargo test -p strehl-edit` | 0: lib 140 passed, 4 ignored; 40 of 40 whole runs of the test binary passed |
| `cargo test -p strehl-raw-codec` | 0: 23 passed in the lib, every other binary passed (`t8-codec.log`) |
| clippy `-D warnings`: strehl-ui, strehl-raw-codec, strehl-edit | 0 each (`t12-*-clippy.log`) |
| clippy `-D warnings`: strehl-cli | 101, as on the base (the integrator's 37): 36 locations, none in a line this lane wrote (experiments' sources, `image_out.rs`, `merge_cmd.rs` lines 2367, 3839 and 5140, and others) |
| `cargo fmt --check`: cli, ui, raw-codec, edit | 1: the base's 9 files only (`merge_cmd.rs` 9 hunks, as on the base); this lane's files are clean |

Against the integrator's 705 passed for candidate 22, the 5 added are this lane's new strehl-cli tests (Q63, Q64,
Q45a, Q52, Q19's crop test).

## Q25 and Q60: the restoration's row and record (one commit)

They change the same event line, parser and test, so they share commit `6c285d395`.

Q25. The engine's default restoration event now carries `rise=`, `budget=` and `rise_within=` (the steady report,
off by default, already did). The desktop's row is marked Look when the rise exceeds the budget and adds "designed
rise xR exceeds its noise budget xB, so the picture carries more noise than the budget allows". The stored-fit
branch for a stack whose own fit cannot measure now says why (`why=own-fit-at-limit` when the joint fit reached
`JOINT_CEILING`, else `why=own-fit-mismatch`); the other stored branches already named theirs
(`too-few-tiles`, `screen-failed`). The row then reads "this stack could not measure its own (its own fits
reached the limit)", and likewise for the other reasons.

Q60, record half. Each stored-fit event that read the store names the fit: `fit_origin=` (`seed` or `measured`),
`fit_build=` and `fit_recorded=` (ms; 0 for a seed), beside the capture already in `from=`. The render's log is
the picture's record; the desktop's run record (`depth-signatures.json`) keeps `restore_from` and `restore_fit`,
optional and written only when present. `fit_build` is the crate version the store records (`0.1.0-alpha.6`), not a
binary hash: it does not tell two builds of one version apart, so `fit_recorded` is what names a measured record.

LEFT: refusing "a fit no current build could make". Nothing in a record can decide that (the build field is a
version), and refusing the owner's stored records would change published masters; it needs a rule (Q47's lane
`qf-cutoff` is the other route the log names).

Tests. Engine: `a_spectrum_without_roll_off_takes_the_nearest_stored_fit` now asserts the whole event with the
reason and the seed's identity, so it fails on the base (no `why=`, no `fit_*`) (ARGUED from the base's string; the
base run was not repeated). `a_failed_channel_cannot_lift_the_joint_cutoff` asserted that the event *ends with*
`why=screen-failed`; it failed after Q60 (MEASURED, `t10-cli.log`) and now asserts the reason followed by the
identity. Desktop: `the_optical_restoration_report_names_a_stored_fit` (extended),
`the_restoration_row_looks_when_the_rise_exceeds_its_budget`, `the_record_keeps_which_stored_fit_was_used`; they do
not compile on the base (no `why`, `fit`, `restore_over_budget`).

Rule 56 (tolerant loader): `RunFigures` is `#[serde(default)]` without `deny_unknown_fields` in the base and in
candidate 22's source (VERIFIED by reading), so an older build ignores the new fields and this build reads older
records with `None`; the round trip and the older-record read are unit-tested. Not done: a round trip through the
installed build's own binary. Records cached before this build keep their old rows until their log is replayed
(`RECORD_VERSION` is unchanged on purpose: raising it would replay every render's log once).
