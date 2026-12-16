# Documentation audit: what this effort built, and where the product documents it (2026-12-15)

Asked by the owner through the root on 2026-12-15: "what about everything you implemented from the plan?"
One row per item built in this effort since 2026-12-10, from the plan's section 14 (14.5 and 14.9), the
[README](README.md)'s state blocks and lane table, and [integration.md](integration.md) (day 1 and day
2, candidates 1 to 15). The last column is the answer: where the PRODUCT's own documents describe the
item, for a user or a later contributor who does not know this experiment exists.

**Product documents read** (by search and by reading the sections named): `README.md`,
`CONTRIBUTING.md`, `crates/strehl-ui/README.md`, `crates/strehl-capture/README.md`,
`docs/ARCHITECTURE.md`, `docs/desktop-build.md`, `docs/desktop-control.md`, `docs/public-release.md`,
`docs/pi-capture.md`, `docs/native-capture.md`, `docs/development-and-hdr.md`, `docs/export-formats.md`,
`docs/desktop-settings-audit.md`, `docs/agent-interface.md`, `docs/agents/capture-reference.md`,
`docs/agents/engineering-ledger.md`, `docs/research/SYNTHESIS.md` and `docs/research/README.md`, and
`scripts/check-defaults.py`. A search can miss a passage in other words; a "nowhere" here means none
of the searches and readings found one (UNVERIFIED as an absolute).

**Status in the last column:** "yes" names the file and heading; "partly" says what is missing;
"nowhere" means no product document; "added (round 6)" means this round's second commit added it, from
the reviewed record. "No home" means no product document lists things of that kind, with a
suggestion.

Records are in this folder: `<lane>.md`, its review `reviews/<lane>.md`.

## 1. The audit table

| # | Plan item | What it is | State | Shipped in | Record; review | Product documents |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | D1 | Colours of non-positive luminance render black, not as holes | default on (a bug fix; no switch) | day 2 build (main 8eb96da28) | `d1.md`; `reviews/d1.md` | nowhere; added (round 6): `docs/ARCHITECTURE.md`, "Demosaic, colour, highlights" |
| 2 | C6 | Storage admission from stored sizes per camera and ISO | default on (a bug fix) | day 2 build | `c6.md`; `reviews/c6.md`, `reviews/rework-c6-c1.md` | yes: `docs/native-capture.md`, "Time and disk admission" (the expected size per RAW) |
| 3 | X1 (h1) | A lost graphics device ends a render cleanly and is retried; the room check before a GPU fold | default on: `STREHL_GPU_LOST=retry` (`cpu`, `fail`) | day 2 build | `x1.md`; `reviews/x1.md` | nowhere; added (round 6): `docs/ARCHITECTURE.md`, "The GPU fold". The switch declared in `check-defaults.py` on 2026-12-16 (section 3) |
| 4 | C5 | The lamp's steadiness check in a calibration; rungs on whole ripple periods; lamp history in the journal | off: `capture-lamp.json` `check_in_calibration`, `rung_rule` (false) | day 2 build | `c5.md`; `reviews/c5.md` | yes since 2026-12-16: `docs/native-capture.md`, "Settings that are off and not offered"; also `docs/desktop-control.md` (agent operations) |
| 5 | C8 | Holds: settings, routes, settle, cap, release always, watchdog, journal, "Measure this hold", holds made in the UI | on where a rig defines one (`holds.json`; absent means none) | day 2 build, then candidates 1, 3, 7, 8 | `c8a.md`, `c8b.md`, `hold-state.md`; their reviews | yes: `docs/pi-capture.md`, "Optional holds during capture" (also the limit of a PC asleep or off); `crates/strehl-ui/README.md`, "Holds" paragraph |
| 6 | C8 (owner's settle) | The owner's Heating hold settles 900 s | the owner's settings file, not a product default | rig change 2026-12-13 | `rig-night4.md`, last section; `reviews/night6-analysis.md` | not a product item: the product documents `settle_s` (`docs/pi-capture.md`) |
| 7 | C8 (lost holder) | A lost desktop's hold shown honestly; Release now and Dismiss; a hold put on again through a live desktop | default on | candidates 1 to 8 | `hold-state.md`; `reviews/hold-state.md` | yes: `docs/pi-capture.md`, "Optional holds during capture" |
| 8 | C3 | Stillness from RAWs: the probe | off: `plan.stillness_probe` | day 2 build | `c3c2.md`; `reviews/c3c2.md` | yes since 2026-12-16: `docs/native-capture.md`, "Settings that are off and not offered" |
| 9 | C2 | The measured step, then the planner's final form (0.6 of the width, five frames on `W / sqrt 2`, a 20-width span) | off: `plan.step` | day 2 build; candidates 12 and 13 | `c3c2.md`, `step-gap.md`, `step-thin.md`; `reviews/step-thin.md`, `reviews/restore-short-2.md` | yes since 2026-12-16: `docs/native-capture.md`, "Settings that are off and not offered" (off; not to be switched on before its rig night) |
| 10 | C1 | The exposure rule; a stillness guard at base ISO | off: `plan.exposure` (the later planner change parked on `impl/expose-long`) | day 2 build | `c1.md`, `expose-long.md`; `reviews/c1.md`, `reviews/expose-long.md` | partly: `docs/desktop-control.md` only; as off and parked, no user text needed |
| 11 | C4, C7 | Aperture; time between shots | not started | | | |
| 12 | P4 | The four-shot gate measures each group's own windows first | default on: `STREHL_PIXEL_SHIFT_OFFSETS` (`witness`) | candidate 4, installed with 5 | `gate-windows.md`; `reviews/gate-windows.md` | yes: `docs/ARCHITECTURE.md`, "Lateral chromatic aberration" (the windows-first passage); `crates/strehl-ui/README.md` (the four-shot paragraph) |
| 13 | P4 | The exact assembly | off: `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` | day 2 build | `p4b.md`; `reviews/p4b.md` | yes since 2026-12-16: `docs/ARCHITECTURE.md`, section 10's status table (off); and `check-defaults.py` |
| 14 | P4 | The four-shot group report (`<out>.four-shot-groups.json`) and the Checks tab's counts | default on | day 2 build | `p4a.md`, `accept.md`; reviews | yes since 2026-12-16: `docs/ARCHITECTURE.md`, "Determinism and provenance" (files beside a render's output) |
| 15 | P6 | The filled blue rows in the camera profile; the noise model knows them | off: `STREHL_FILLED_SITES=noise` (default `off`) | day 2 build | `p6.md`; `reviews/p6.md` | nowhere; added (round 6): `docs/ARCHITECTURE.md`, "Noise model". The switch declared in `check-defaults.py` on 2026-12-16 (section 3) |
| 16 | P1, F1, F2 | One level per plane; the depth product; matched fusion | closed "not now", code not merged | none | `matched-fusion.md`; `reviews/matched-fusion.md` | not shipped; belongs in the decision record (section 2) |
| 17 | P2 | Photosite hits and dust islands | parked off on its branch (`STREHL_SITE_HITS`, `STREHL_GROUND_ISLANDS`) | none | `p2-hits.md` (not reviewed) | not shipped; decision record |
| 18 | P3 | The gather's phase pattern | step 0 only; not built | none | `p2-hits.md`, "P3 step 0" | decision record |
| 19 | F3 | Red and blue at their own focus | parked off on its branch (`STREHL_COLOUR_FOCUS`) | none | `f3-focus.md` (not reviewed) | not shipped; decision record |
| 20 | F4 | Hairs over detail behind them | not built: not visible at native scale | none | `f4-proto.md` (not reviewed) | decision record |
| 21 | R1 | Short stacks restored on a stored, screened fit | default on: `STREHL_RESTORE_STORED_WHEN_SHORT` (`off`) | candidate 2 | `restore-gear.md`; `reviews/restore-gear.md` | yes: `docs/ARCHITECTURE.md`, "Short stacks take a stored fit"; `crates/strehl-ui/README.md` (the defaults paragraph) |
| 22 | R1 | The restoration's member-1 fallback | default on: `STREHL_RESTORE_MEMBER_FALLBACK` (`off`) | candidate 9, installed with 10 | `restore-plan.md`; `reviews/restore-plan.md` | partly (`check-defaults.py`); added (round 6): `docs/ARCHITECTURE.md`, after "Short stacks take a stored fit" |
| 23 | R1 | A skipped restoration says why in plain words | default on: `STREHL_RESTORE_SAY_WHY` (`off`) | candidate 13 | `restore-short.md`; `reviews/restore-short.md`, `reviews/restore-short-2.md` | partly ("the report says why", `docs/ARCHITECTURE.md`); added (round 6): the same place and `crates/strehl-ui/README.md` |
| 24 | R1 | The stand-in for short stacks; the focus-peak test in focus distance | off: `STREHL_RESTORE_SHORT_STAND_IN` (documented unsafe), `STREHL_DEPTH_PEAK_FOCUS` | candidate 13 | `restore-short.md`; its reviews | `check-defaults.py` only; as off experiments, no user text needed |
| 25 | R3, round 7 | The restoration target; joint channels | parked off on `impl/restore-gear` | none | `restore-gear.md`, R11 (not reviewed) | decision record (the owner prefers today's strength) |
| 26 | (R) | The refusal near clipping; short stacks unrestored for want of span | a finding; no code merged | none | `restore-bright.md`, `restore-short.md` | the span finding: added (round 6) with row 23 |
| 27 | D2, D5 | One roll-off; reduced exports in linear light | D2 not built; D5 stopped, parked off (`STREHL_RESIZE_ORDER`) | none | `finish-export.md`; `reviews/finish-export.md` | decision record |
| 28 | D3 | Hue held through the finish | not built; the owner keeps today's hue | none | `screen-rest.md`; `reviews/screen-rest.md` | decision record |
| 29 | D4 | Relief, an option in Develop | option, off by default, per photograph (`<name>.strehl-relief.json`; `strehl develop --relief`) | candidate 15 | `relief.md`; `reviews/relief.md` | partly: `docs/desktop-control.md`, "Relief" (the agent operation, added by the lane). Added (round 6): `crates/strehl-ui/README.md`, "Developing and repairing a photograph"; `docs/development-and-hdr.md`, "Commands"; and its file in "A photograph's saved files" (2026-12-16) |
| 30 | D6 | One AVIF with an SDR base and a gain map ("Both in one file") | off: `STREHL_GAIN_MAP` | candidate 13 | `d6-gainmap.md`, `d6-gainmap-timing.md`; `reviews/d6-gainmap.md` | partly: `docs/desktop-control.md`, "Export the ticked presets"; `check-defaults.py`. Added (round 6): `docs/export-formats.md`, one line that it exists behind its switch |
| 31 | D7 to D9, P5, F5, R2, R4, R5 | | not started; screened, nothing shows | | `screen-rest.md` | |
| 32 | outside the plan | The host cuts the camera's power when it dies or the camera stops answering | default on under managed power | day 2 build | `camera-safe.md`; `reviews/camera-safe.md` | nowhere found; added (round 6): `docs/native-capture.md`, after "Shut down camera" |
| 33 | outside the plan | Error correction goes off only when the checker is silent 60 s; Start refused at once without a hold's desktop | default on | candidate 1 | `capture-fixes.md`; `reviews/capture-fixes.md` | yes: `crates/strehl-ui/README.md`, "Error correction" and "Holds" paragraphs |
| 34 | outside the plan (frame-blur) | The "Moved while shooting" report from the capture checker | default on from 16 judged planes: `STREHL_FOLLOW_SMEAR` (`off`; `on` also 8 to 15) | candidate 11, installed with 13 | `frame-blur.md`; `reviews/frame-blur.md` | `check-defaults.py` only; added (round 6): `crates/strehl-ui/README.md`, "Stack while capturing" |
| 35 | outside the plan | The dust spot tool, Clear to ground | default on (no switch); dots in `<name>.strehl-ground-spots.json` | candidates 10 and 13 | `spot-tool.md`, `spot-flake.md`; `reviews/spot-tool.md` | partly and out of date: `crates/strehl-ui/README.md`, "Dust on the black ground" said the dots are kept in the photograph's edits; `docs/desktop-control.md`, "Clear dust on the ground". Corrected (round 6): the dots' own file; and "A photograph's saved files" (2026-12-16) |
| 36 | outside the plan | A re-stack from Develop keeps colour carry and the restoration (`--region-recipe` only for a real repair) | default on: `STREHL_REGION_RECIPE` (`always`) | candidate 13 | `spot-tool.md`, round 6; `region-recipe-survey.md`; reviews | `check-defaults.py` only; added (round 6): `crates/strehl-ui/README.md`, the **Source repair** paragraph |
| 37 | outside the plan | AVIF exports keep their Exif item in one piece, so ffmpeg opens them | default on: `STREHL_AVIF_EXIF` (`off`) | candidate 14 | `avif-exif.md`; `reviews/avif-exif.md` | `check-defaults.py` only; added (round 6): `docs/export-formats.md` |
| 38 | outside the plan | The desktop's capture minutes corrected (a highlight group 4.1 s; every rung counted) | default on (no switch) | candidate 12 | `integration.md`, "Candidate 12"; `step-thin.md` | not needed: a corrected estimate; no product document gives the old figure |
| 39 | C8 (session hold) | The hold kept between a session's stacks | built, reviewed "fit after named changes", in a fix round; not on main | none yet | `session-hold.md`, `reviews/session-hold.md` on `impl/session-hold`, `impl/review-hold2` | the lane adds to `docs/pi-capture.md` on its branch; lands with its candidate |
| 40 | outside Strehl | The site's SDR sizes from Strehl's own SDR export | a LOCAL monorepo branch (`site/sdr-from-strehl-export`), not merged | none | `site-sdr.md`; `reviews/site-sdr.md` | the branch's own `tools/photos/README.md`; nothing in Strehl's documents needed |
| 41 | outside the plan (g1, linux, ctl, c8c, p4c) | A run read or removed only by its caller; the host's Linux build and watchdog; control operations; group counts | default on (internal) | day 2 build | their records | `docs/pi-capture.md` (the watchdog), `docs/desktop-control.md` (the operations); the rest internal |

## 2. The decision record

(2026-12-16: folded as facts 1996 to 2011, then corrected after review; see [fold.md](fold.md). The
text below is the audit as written before the fold.)

`docs/research/SYNTHESIS.md` carries none of this effort's decisions: a search for the effort's items
(windows-first, the stored fit, the heating hold and the furnace, matched fusion, Relief, the gain map)
finds nothing. The record keeps rejected approaches as well as decisions, so a fold would carry:

| Decision | Kind | Source |
| --- | --- | --- |
| The four-shot gate measures each group's own windows first (the witness reads 1.28 to 1.32 times too high) | built, default | `gate-windows.md`; `reviews/gate-windows.md` |
| Short stacks restored on a stored, screened fit; the member-1 fallback | built, default | `restore-gear.md`, `restore-plan.md`; reviews |
| A short stack goes unrestored for want of span (or for glints): every case that failed spanned 8 widths or less | finding | `restore-short.md`; `reviews/restore-short.md`, `reviews/restore-short-2.md` |
| The exact assembly stays off: the restoration gates on one frame's modelled noise | built, off | `p4b.md`; `reviews/p4b.md` |
| C1 as built is a stillness guard; at equal capture time the gain is the light's (about 0.7 of the noise power), not a third | finding; planner parked | `c1.md`, `expose-long.md`; `reviews/rework-c6-c1.md`, `reviews/expose-long.md` |
| Matched fusion (F1, F2) "not now"; P1 works | refused for now | `matched-fusion.md`; `reviews/matched-fusion.md` |
| The furnace smears the frames; after it stops the beetle was still again 10 to 12 minutes later, the scarab back only at 11.3 to 12.3 minutes once and not by 14 another time; the settle stays 15 minutes; the fan shows no sign | measured, a rig policy | `rig-night4.md`, `frame-blur.md`, `night6-analysis.md`; `reviews/frame-blur.md`, `reviews/night6-analysis.md` |
| Retaking or leaving out smeared frames does not cure smear; the report stays report only | refused | `frame-blur.md`, rounds 1 and 3; `reviews/frame-blur.md` |
| D5 stopped (no gain at the owner's export size; the plan's 6 to 8 % loss was wrong); D2 not built | refused | `finish-export.md`; `reviews/finish-export.md` |
| F4 not built (not visible at native scale); P2, F3 parked (at the edge of what shows) | refused or parked | `f4-proto.md`, `p2-hits.md`, `f3-focus.md` (none reviewed) |
| R3 parked: the owner prefers today's strength | refused by the owner | `restore-gear.md`, R11 (not reviewed) |
| D4 an option, never a default; D3 not built (the owner keeps today's hue) | built as an option; refused | `relief.md`, `reviews/relief.md`; `screen-rest.md`, `reviews/screen-rest.md` |
| D6 built off; its open loop waits on the owner's look; the closed loop only if he sees a shadow defect | built, off | `d6-gainmap.md`, `d6-gainmap-timing.md`; `reviews/d6-gainmap.md` |
| The measured step at 0.6 of the width with a 20-width span guard; one rig night before it is offered | built, off | `step-thin.md`; `reviews/step-thin.md`, `reviews/restore-short-2.md` |
| Engineering rules 56 (saved state readable by older builds) and 57 (show a defect at native scale first) | rules | already in `docs/agents/engineering-ledger.md` |

None of these is in section 4 of the record. A fold round would need, by
[the research workflow](../../docs/agents/research-workflow.md), "Fold into SYNTHESIS":
- each source cited by its **committed** report revision (the merges on main give them);
- each proposed fact matched by content against all of section 4 first (none expected to match);
- absolute numbers claimed per namespace with the existing collision checks;
- insertion after the whole item, anchors re-emitted, every table row's pipes checked, one final
  newline;
- a search of `crates/` for any fact number an amendment changes;
- `experiments/ORCH-drift-check/fold_check.py` with its qualifier bucket read, then
  `scripts/corpus_lint.py`, both with their exit codes asserted.
Only reviewed claims should go in, carrying their labels; the unreviewed ones (P2, F3, F4, R3, the d6
timing, rig day 7) at most as UNVERIFIED. Whether to fold is the root's decision.

## 3. Switches this effort added, against `scripts/check-defaults.py`

Before 2026-12-16 the script (`python -I scripts/check-defaults.py`) exited 1 with **37 undeclared**, as
the integration record says. By `git log -S`, **23 of the 37 came from this effort** (2026-12-10 on);
the other 14 are older. On 2026-12-16 the 23 were declared in the script, each from the code at the line
its `evidence` names (`verified="code"`); nothing else in the script changed. MEASURED, both runs exit 1
(the script still fails on the 14 older ones and on its one dark quality switch, as before):

| Count | Before | After | After the fold's review |
| --- | --- | --- | --- |
| quality, dark (DEFECT) | 1 | 1 | 1 |
| quality, not on default | 2 | 2 | 2 |
| quality, reachable | 44 | 45 | 44 |
| control / infrastructure | 218 | 240 | 241 |
| diagnostic | 56 | 56 | 56 |
| undeclared (FAIL) | 37 | 14 | 14 |
| partition sums to / switches found | 358 / 360 | 358 / 360 | 358 / 360 |
| defaults established by reading the code | 288 | 311 | 311 |

**After the fold's review** (`reviews/fold.md`, "The eight switches", which checked eight of the 23 against
the code; the code read again here): `STREHL_GPU_LOST` moved from `quality` to `control`, since it changes
no pixel; the notes of `STREHL_FILLED_SITES` (`0` is off too), `STREHL_GPU_ROOM_WAIT` (set but empty or not
a whole number, the GPU is refused for the fold: `auto` folds on the CPU, `STREHL_GPU_FOLD=on` stops; it
does not take 30), `STREHL_GPU_LOSE_AT` and `STREHL_HOLD_WATCHDOG_EVERY_MS` (release builds read both)
corrected. MEASURED, `python -I scripts/check-defaults.py` before and after these edits: exit 1 both, the
counts as in the last column; otherwise only `STREHL_GPU_LOST`'s place in the listing and the two
evidence lines the script prints (filled sites, room wait) changed.

The partition sums to 358 of 360 in both runs, and the script prints its own "the partition does
not sum" line. The two left over are this effort's too: lane restore-gear declared
`STREHL_RESTORE_MIN_TILES` and `STREHL_RESTORE_BLEND_PIN` (2026-12-11) with the kind `experiment`, which
no bucket counts (DERIVED from the script's code). They were left as they are, outside this round's
brief; declaring them `control` would close the gap. The script has no test or self-check of its own.

**Declared earlier by the lanes themselves:** `STREHL_PIXEL_SHIFT_OFFSETS` (windows-first; `witness`),
`STREHL_PIXEL_SHIFT_ASSEMBLY` (`exact` off), `STREHL_RESTORE_STORED_WHEN_SHORT` (on; `off`),
`STREHL_RESTORE_MEMBER_FALLBACK` (on; `off`), `STREHL_FOLLOW_SMEAR` (`auto`; `off`, `on`),
`STREHL_CAPTURE_CHECKS` (unset), `STREHL_RESTORE_SAY_WHY` (on; `off`), `STREHL_RESTORE_SHORT_STAND_IN`
(off), `STREHL_DEPTH_PEAK_FOCUS` (off), `STREHL_DEPTH_PEAK_WIDTHS` and `STREHL_RESTORE_PLAN_LOG`
(diagnostics), `STREHL_REGION_RECIPE` (repairs only; `always`), `STREHL_GAIN_MAP` (off),
`STREHL_AVIF_EXIF` (`one-extent`; `off`).

**Declared on 2026-12-16** (23), with the default as the code gives it. The script's kinds are `quality`,
`control` and `diagnostic`; test hooks and interfaces are `control` (its "infrastructure, test gating"),
and the note says which.

| Switch | Lane | Default and other values (code) | Declared as |
| --- | --- | --- | --- |
| `STREHL_GPU_LOST` | x1 | `retry` (unset or empty); `cpu`; `fail` (no off value; `fail` is the nearest to before X1) | control (product; no pixel change) |
| `STREHL_GPU_ROOM_WAIT` | x1 | 30 seconds; set but empty or not a whole number: the GPU is refused for the fold | control (product infrastructure) |
| `STREHL_GPU_LOSE_AT` | x1 | unset: no device destroyed | control (a test hook; release builds read it too) |
| `STREHL_FILLED_SITES` | p6 | `off` (unset, empty or `0`); `noise`; `assemble` refused | control (an opt-in arm, off; not offered) |
| `STREHL_C5_RPC_LOG` | c5 | unset; read inside a unit test only | control (test only) |
| `STREHL_D1_MASTER`, `STREHL_D1_OUT` | d1 | unset; an ignored by-hand test | control (test only) |
| `STREHL_HOLD_TOKEN` | c8a | set by Strehl for a hold's `release` and `check` | control (an interface to hold programs) |
| `STREHL_HOLD_WATCHDOG_EVERY_MS` | c8a | 5000 ms | control (test infrastructure; release builds read it too) |
| `STREHL_HOLD_TEST_REFUSE_WMI` | c8b | unset; Windows debug builds only | control (test only) |
| `STREHL_TEST_CAMERA_WEDGE`, `STREHL_TEST_CAPTURE_MS` | camera-safe | unset; the demo rig | control (test only) |
| `STREHL_TEST_PLUG_PROXY` | camera-safe | unset; debug builds only | control (test only) |
| `STREHL_TEST_FILL_GB`, `STREHL_TEST_FILL_SECS` | x1 | unset; 60 seconds | control (test only) |
| `STREHL_SMEAR_TIMING_RUN`, `_CACHE`, `_STORE` | frame-blur | unset; an ignored timing test | control (test only) |
| `STREHL_GAINMAP_CHECK`, `STREHL_GAINMAP_FIXTURE` | d6-gainmap | unset; ignored tests | control (test only) |
| `STREHL_GAINMAP_FIXTURE_BITS`, `_GAMMA`, `_OFFSET` | d6-gainmap | 10 bits; gamma 1; offset 0 | control (test only) |

**Where the code and the records disagreed** (the code was followed):
- `STREHL_C5_RPC_LOG`: this audit had it as a diagnostic that writes a log for the lane; the code reads it
  only inside a unit test (`plug_requests_are_unchanged_and_groups_carry_the_lamp`).
- `STREHL_HOLD_TOKEN`: this audit said it is given to `release`; the code gives it to `check` as well.
- `STREHL_HOLD_TEST_REFUSE_WMI`: the integration record's table says the shipped host reads it on
  Windows; the code reads it in Windows debug builds only (the c8b review's change).
- `STREHL_FILLED_SITES`: this audit suggested `quality`, off. Declared `control`: it is an opt-in arm,
  and the script counts a `quality` switch whose default is off as a dark defect.

**Older, still undeclared** (14; not this effort's, left as they were): `STREHL_ALIGN_INFOCUS_MASK`,
`STREHL_ALIGN_INFOCUS_PASSES`, `STREHL_BAND_NOISE_SCALE`, `STREHL_ENERGY_LOO`, `STREHL_ENSEMBLE_N_REF`,
`STREHL_HALVES_DUMP`, `STREHL_NOISE_UNIT_MIN` (2026-12-05), `STREHL_THUMB_TIMING`, `STREHL_TIFF_COMPRESS`
(2026-12-06), `STREHL_GROUP_CHECK_DEVICE`, `STREHL_GROUP_CHECK_PROFILE`, `STREHL_GROUP_CHECK_VERIFY`
(2026-12-07), `STREHL_PERF_OUT` (2026-12-08) and `STREHL_UI` (2026-10-18).

**Not environment switches**, so outside the script's reach: the plan file's keys `plan.step`,
`plan.exposure` and `plan.stillness_probe`, the lamp file's `check_in_calibration` and `rung_rule` (all
now in `docs/native-capture.md`), the holds file's keys (`docs/pi-capture.md`), Relief's file, and the
CLI's `develop --relief` (the script lists CLI flags as unaudited). The parked lanes' switches
(`STREHL_RESIZE_ORDER`, `STREHL_SITE_HITS`, `STREHL_GROUND_ISLANDS`, `STREHL_COLOUR_FOCUS`,
`STREHL_RESTORE_TARGET`, `STREHL_RESTORE_JOINT_CHANNELS`, and the later `plan.exposure` planner) are not
on main.

## 4. What this round added to the product documents

Filled in the round's second commit, each from the record and in the document's own style:
rows 1, 3, 15, 22, 23, 26, 29, 30, 32, 34, 35, 36 and 37 above, in `crates/strehl-ui/README.md`,
`docs/ARCHITECTURE.md`, `docs/development-and-hdr.md`, `docs/export-formats.md` and
`docs/native-capture.md`. Each carries the evidence label its record gives; the gain map's timing
is the one figure that no review covers, and it says so.

On 2026-12-16 the rest was given a home: rows 4, 8 and 9 in `docs/native-capture.md`, "Settings that are
off and not offered"; rows 13 and 14 in `docs/ARCHITECTURE.md` (section 10's table, and "Files beside a
render's output" under "Determinism and provenance"); a photograph's three side files together in
`crates/strehl-ui/README.md`, "A photograph's saved files" (rows 29 and 35); and the 23 switches in
`scripts/check-defaults.py` (section 3). What remains: the decision record (section 2, a separate fold),
the 14 older undeclared switches, and the off experiments and parked code, which need no user text.
