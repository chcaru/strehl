# Fix round 2 of 2026-12-09, review lane (fix2-review-2026-12-09)

**Status:** complete. Independent review of the highlights, outline and razor lanes of fix round 2
([README.md](README.md)). Scripts and small results: [review/](review/). Owner-facing crops:
`C:\strehl-scratch\sw\shared\fix2-review` (native 400 px, one display transform; listed below).

Build: release `strehl` from origin/main **15eefc96d** (both lanes' code: b01dc7f3d, 43a009579,
6d6afcf7a), `--version` 0.1.0-alpha.6 (15eefc96df22), sha256 `34263157246c5d64...`, target
`C:\strehl-scratch\sw\fix2-review\target`. Renders through [review/render.py](review/render.py) (the
highlights lane's driver with this lane's paths: the desktop's settings, caller STREHL_/RAYON_
removed, a private `STREHL_CACHE_DIR` per capture and tag, `--master`), one render per
`render.lock` hold ([review/batch.sh](review/batch.sh), [review/batch2.sh](review/batch2.sh)). E1 arm A
is the highlights lane's copy rebuilt by `highlights/make_arm_a.py` in this lane's scratch. No
timings (another lane was rendering; wall times below are uncontrolled). Python 3.12, numpy 2.4.4,
tifffile 2026.5.2.

## Verdicts

| Item | Verdict | One line |
| --- | --- | --- |
| Highlights A: hand-over gate unchanged, report says what was gated | **SHIP AS IS** | VERIFIED no behaviour change (the gate's rule is the old one, factored); keeping the gate at 400+ own-companion sites is right for M1's 57-175 clustered sites |
| Highlights B: `STREHL_RESTORE_CLIP=step` | **SHIP WITH CONDITIONS** | fires only where the restoration was otherwise NOT APPLIED (VERIFIED); references and halves are fused data (VERIFIED); but on E1 B it designs a filter 3x stronger than the same scene's arm A (MEASURED) |
| Highlights C: `STREHL_TONE_PIN=step` | **SHIP WITH CONDITIONS** | byte-identical where it does not fire; inert on E1 on today's main (no outline); the 2.5 % limit is fitted on one firing stack, and a planted broad sheen moves white +3.06 stops (MEASURED) |
| New switches undeclared | **FIXED here** | `STREHL_RESTORE_CLIP` and `STREHL_TONE_PIN` added to `scripts/check-defaults.py` and to byte-freeze's `RENDER_ENV` |
| Outline: engine and Pi host | **SHIP AS IS**; one follow-up | over all 56 capture manifests with an outline the rule refuses 32, every one an outline from another framing, and none drawn for its own (MEASURED; the lane's survey saw 25 of the 56) |
| Outline: desktop library filing | **SHIP AS IS** | only imports with no named parent change; the explicit "Choose photos" paths still file under the selection |
| Razor: real colour, not a pipeline artefact | **CONFIRMED** (controls sound); diffraction against thin film UNSETTLED, as the lane says | a member-shared error cannot make the colour map: CA, clipping and axial colour each have a control |

**Before installing the desktop or deploying the Pi:** nothing blocks. Combined main reproduces
the lanes' hashes (below). Conditions to carry into the next round are listed per item; the only
owner-visible one is the outline left out silently (item 2, condition 1).

**Combined main reproduces both lanes (VERIFIED, master.tiff sha256):** butterfly
`stack-1796648455445-2293` `3b5c42fe67c6...` (= both lanes' and the first round's), M1
`38acf4f425a5...` (= the outline lane's fix), so the highlights and outline changes compose as
measured. E1 B `d53c9a0fd884...` and E1 A `833b60d3c31a...` differ from the highlights lane's
(`d1a8d5ef...`, `1f12ace8...`) as expected: their stale outline now no longer sets the in-focus
alignment cap.

## 1. Highlights lane

### A. Hand-over gate (SHIP AS IS)

- **No pixel can move (VERIFIED by reading).** `handover_gated(cells, sites, borrowed)` is
  `sites >= MIN_HANDOVER && (cells == 0 || !borrowed)`; at 967da548c the gate was
  `gates = cells == 0 || !borrowed` inside a `Some((m, _, n)) if n >= MIN_HANDOVER` arm, the same
  predicate. `borrowed` in the report is `companion_plane != plane`, as `fit_pair`'s argument.
- **Keeping the gate as designed (ARGUED, agree).** The ratio the gate protects is measured on
  19 845-27 129 cells with halves within 1 % (lane's table). The 57-175 hand-over sites lie around
  one or two razor glints, so they are spatially correlated: the effective sample is a few glint
  surroundings, not 100+ independent sites, and a 4-6 % local disagreement there says nothing about
  the ratio. Refusing those planes leaves their glints at the base pin over the whole glint, a
  larger error than a 4-6 % level step on ~100 sites under the ramp. Plane 17 (own companion,
  0.958, 175 sites) is the case the "borrowed sites move with focus" argument does not cover; the
  site count alone covers it. Fusing those four planes is safe in the sense that matters: the error
  is bounded to the ramp sites beside a few glints.

### B. `STREHL_RESTORE_CLIP=step` (SHIP WITH CONDITIONS)

**What the default changes (VERIFIED by reading).** `clip_level` keeps `CLIP_FRACTION x range`
whenever at least `MIN_TILES` (8) planned tiles stay under it, and the restoration itself refuses
to measure with fewer than `MIN_TILES` usable tiles (`ensure!(used >= MIN_TILES)` before
`choose_cutoffs`; no stored-fit stand-in on that path). So `step` changes only renders that were
previously written **unrestored**. It is not a new cliff: it moves the existing on/off cliff (7 cool
tiles: no restoration; 9: restoration measured on the base's 9 darkest tiles) to a cliff between two
measurement sets (7: ~75 tiles at the next ceiling; 9: the 9 dark tiles). The 9-tile side is
pre-existing behaviour and probably the weaker measurement; a share-based trigger (step when the
base leaves too few tiles for a stable fit, not merely the minimum) is the principled successor, to
be measured. Caveats: `cool` counts planned tiles, `used` also drops tiles missing a reference;
under the non-default `STREHL_RESTORE_TILES=capped`, `step` can change a stack whose rescued tiles
used to reach 8.

**Do the references see fused data? Yes (VERIFIED by reading).** `gather_restoration_references`
prepares each reference frame with `FramePrep::prepare`, the fold's own preparation, which calls
`highlight_fusion::plan` for a frame with a companion (plan X4); the half-stacks are the fold's.
Partial (banded) fusion records from the reference gather do not replace a frame's record
(`s.fused.insert` guard), so `fused_ceilings()` is the same in `refuse_hot_tiles` and `restore`, and
the `ensure!` that a refused tile is still near clipping at write cannot be tripped by the step.

**Does it behave correctly on the stepped tiles? Partly (MEASURED).** On today's main, E1 arm B
(`step` fires: "x4.00 the base's range", 75 tiles) against arm A (same scene, 1/10 s base, no step),
each against its own render with `STREHL_OPTICAL_RESTORE=off`
([review/hf_compare.py](review/hf_compare.py), [review/results/hf_compare.json](review/results/hf_compare.json);
green contrast power per 256 px tile, 888 tiles; B/A level 4.03):

| 0.30-0.40 cycles/px | gain A (restored / off) | gain B | B / A unrestored | B / A restored |
| --- | --- | --- | --- | --- |
| all tiles | 2.67 | 6.40 | 0.86 | 2.06 |
| in focus (top third by A's 0.20-0.30 power) | 2.66 | 6.40 | 0.88 | 2.17 |
| low detail (bottom third) | 2.57 | 6.23 | 0.77 | 1.87 |

(0.20-0.30: gains 2.20 / 2.51; 0.40-0.50: 1.20 / 1.72.) The logs say the same: designed rise x5.57
on B against x1.85 on A (M1, ISO 100, unstepped: x7.79; butterfly x1.65), system G at 0.3 cycles/px
0.14 on B against 0.19 on A (the lane's table). The optics and the scene are the same, so at least
one system estimate is biased; B's gain is as large on low-detail tiles as on in-focus ones, so its
extra is noise and texture, not detail: B, with four times the light where its base is not clipped,
ends with about twice A's fine-band power. Native crops at the same display transform
(`e1-*-a-off-a-main-b-off-b-main.png`, pairs `e1-pla-*-pair-1-3.png`, `e1-corner-*-pair-1-3.png`)
show B a little crisper and grainier than A, nothing objectionable on this sparkly PLA. ARGUED cause
candidates, not tested: the base-to-rung blend over the whole fused body (two exposures at different
instants, a spatially varying ramp) softens the body in halves and references, so the system reads
softer there and the filter, applied everywhere, over-sharpens the unfused rest; and the noise gate's
per-sample variance (`gate_weights`: `gain s + floor^2`, the base exposure's model) is k times too
small for samples a k-times-shorter rung measured, so it holds back less there.

**Conditions.** (1) Record that on the one stack where `step` fires the restoration is about 2.4x
stronger in power at 0.30-0.40 cycles/px than the same scene measured at its own base; acceptable as
a default because the alternative is no restoration at all and the crops are clean. (2) Before the
exposure work raises bases until they clip the body (row 1 of the audit), measure `step` on a second
subject against an arm whose base does not clip, and carry the rung scale into the noise gate's
variance for fused samples (the same approximation the lane notes for the fold's `k_var`).

### C. `STREHL_TONE_PIN=step` (SHIP WITH CONDITIONS)

- **Inert on E1 on today's main (MEASURED).** With the outline lane's fix E1 and M1 have no subject
  ("the manifest's outline is not this capture's ... white from the frame"), and `Pins` is read only
  by `tone_subject::place`, which returns the frame tone unchanged without a subject. E1 B now takes
  white 7.090 from the frame against A's 1.625 (B/A 4.36; unrestored 5.891 / 1.365 = 4.31) at a level
  ratio of 4.03: B renders 0.11-0.12 stops darker than A. Every number in the lane's section C (37 %
  pinned, +2.15 stops, the 0.25-stop gap) was measured with the butterfly's outline; the 0.25-stop gap
  is moot on main. Where `step` does fire it needs a capture with its own outline and a base that
  pins more than 2.5 % of it; no such stack is in hand.
- **The 2.5 % limit is fitted on the stacks it is shown on.** Four negatives (0 %, 0.23 %, 0.47 %,
  0.99 %; two of them, M1 and E1 A, measured inside the butterfly's outline, which covers 89 % of a
  frame-filling scene, so the denominator is about right) and one positive (5.63 %, same caveat).
  The margin is 2.5x on either side, with n = 1 on the firing side.
- **A planted input that makes it fail (MEASURED,** [review/planted_sheen_test.rs](review/planted_sheen_test.rs),
  run in this worktree with `cargo test --release -p strehl-cli --lib review_planted_broad_sheen`,
  then removed; output [review/results/planted-sheen.txt](review/results/planted-sheen.txt)). A body
  correctly exposed at 0.3 of the base's pin with one broad specular sheen at 2.5x the pin (measured
  by a 4x rung), the sheen covering 1 / 2 / 3 / 6 / 12 % of the subject: at 1 % and 2 % nothing
  changes; from 3 % `step` judges at the rung, the sheen is no longer pinned, it is too broad for the
  2x-of-its-neighbourhood rule, it becomes the diffuse top and **white moves +3.06 stops** (the body
  renders three stops darker). That is the dragonfly failure of 2026-11-26 (`near_pin`'s comment: white
  3.6 stops too high) re-opened for any subject whose sheen pins more than 2.5 % of it. A share test
  cannot tell "the base clipped the body" (E1 B) from "the base clipped a broad sheen"; with bases
  raised by the exposure work, specular subjects cross 2.5 % (the first round's review: the butterfly
  at +1 stop clips 3.5 % of lit quads).
- **The guard** "only when the published ceilings end at the writer's headroom" is sound for one
  render per process (the desktop runs each render in a child process, `engine.rs`); the static is
  set in `write_merged_observed_with_reconstruction` only, so a second fused render in one process
  with the same headroom would read the first's middle ceilings. Clearing it after `Pins::new` would
  close that (nit).
- **Conditions.** (1) Record the limit as a fitted heuristic (n = 1 firing) with the planted
  counter-example. (2) Before bases are raised on specular subjects, replace the share test with
  one that asks whether the quads pinned at the base but not at the next ceiling are body (for
  example their fused level against the subject's body median, or their spatial extent against the
  glint scale), and measure it on a correctly outlined E1-like capture and a broad-sheen subject.

### Switch declarations (FIXED here)

`python scripts/check-defaults.py` on origin/main exited 1 with 16 undeclared switches, two of them
new this round (`STREHL_RESTORE_CLIP`, `STREHL_TONE_PIN`; the other 14 predate 967da548c). Both are
now declared (`quality`, default `step`, verified by code reading, evidence and note) and added to
`RENDER_ENV` in `crates/strehl-cli/tests/byte-freeze.rs` (no freeze row fuses highlights, so neither
could move a row today). After: 14 undeclared, exit still 1 on the pre-existing 14 and one dark
quality switch (not this round). Byte-freeze after the edit: see [Checks](#checks).

## 2. Outline lane

**The rule on every outline on disk (MEASURED,** [review/outline_survey.py](review/outline_survey.py),
[review/results/outline_survey.txt](review/results/outline_survey.txt), [review/results/dedupe.txt](review/results/dedupe.txt)).
The lane surveyed the top level of `D:\StrehlCaptures` (25 captures with an outline). Recursively,
plus every stack source in the desktop catalog, there are 197 manifests and 56 distinct captures with
an outline: 22 drawn for their own framing (0 to 698 units outside their planes, all accepted), the
lane's 3 stale ones (refused), and **31 Setup-page captures** (`setup-page-2026-11-27\*`, kind
`positions`), every one carrying the manual weevil outline of `stack-1795713444768-14989` drawn at
32564 ([review/results/setup_rings.txt](review/results/setup_rings.txt)): 29 refused (5186 and 18 484
units out), 2 accepted (369 units out; dark frames, harmless). The engine's rule
(`outline_fits_capture`) and the host's (`manifest_subject`) agree on all of them. So: no outline
drawn for its own capture is refused, the stale-outline bug was ten times commoner than recorded, and
the margin's blind spot (a stale outline near the new planes) is real but met only on dark frames.

**Challenges.**
- **Margin choice (2000 units).** Deep stacks and refocusing on one subject do not matter: the test is
  the reference's distance outside the planes' range, and a deep stack widens the range. Tiled
  capture (same focus, other XY) passes as before: the outline would be wrong there and neither old
  nor new code notices (not a regression; tiled capture is deferred). Auto outlines take their
  reference from a surveyed plane of the plan (`capture-auto-subject.rs`), so they lie among the
  planes. Manual outlines take the lens position when drawn (`capture-live.rs`); one drawn while the
  lens sits far from the new framing's marks (parked at the last run's end) is refused, which is
  right geometrically (no `rate_ppm` on a manual outline, so 2000 units is an uncorrected 2.6 %) but
  silent, see condition 1.
- **Captures without positions / by-hand rigs.** No positions and unset marks (both 0), or no
  reference focus: accepted, as before. Every manifest written since the journal's
  `focus_positions` field has positions. Nit: the host drops each 0 mark separately
  (`retain(p != 0)`), the core exempts only both 0; for a manifest without positions and one mark
  set, the desktop (host rule) and the engine (core rule) could disagree. None on disk.
- **Setup / other cameras.** The margin is in this lens's focus units (1509..63487, about -13 ppm a
  unit). Another camera or lens has another scale; when the Setup page is built, state the margin as
  a magnification change (`|rate_ppm| x distance`, 2.6 %) or per lens rather than as 2000 units.
- **Unset marks exemption.** Correct: 0 is below the lens's travel (1509), so both-0 can only mean
  unset.
- **Does any legitimate workflow lose its outline?** None on disk (above). In use, only the manual
  outline drawn far from the marks, which is wrong anyway.
- **M1 master moved (3aa46098 -> 38acf4f4).** VERIFIED by reading that every changed reader returns
  the old value unless `outline_fits_capture` is `Err` (the journal identity string is the same
  `rings.to_string()` or `"null"` as before), and MEASURED that `Err` occurs only on stale outlines
  (survey). Butterfly and scarab byte-identical (lane), butterfly again here on combined main.
- **Desktop filing.** The new branch runs only when `capture_parent` is `None` and the folder has
  `manifest.json` and `events.jsonl`. Every interactive "Choose photos" path (`app-workspace.rs`
  191 and 320, the palette, the explorer's New capture) sets `capture_parent` explicitly and is
  unchanged, so opening a rig capture that way while a butterfly stack is selected still files it
  under the butterfly (the owner chose the selection; the M1 symptom can recur only that way).
  Imports with no parent (agent / control interface, reopen) now go to the subject already holding
  the folder, else a subject named for the folder: no misfiling of a normal capture, at the cost of
  one new subject per such import. `capture_destination` creates and persists that subject before
  the import finishes; a cancelled import leaves it empty (nit).

**Condition (follow-up, not blocking).** (1) The host clears a refused outline from the plan at
`Start` and records `subject_left_out` in `events.jsonl`, but nothing on the desktop reads that event:
the owner's outline disappears without a word. Show it in the capture station (one line: "the
outline was drawn at focus X, far from these marks; left out"). (2) The Pi needs the deploy the lane
lists for the host side; until then the engine side already refuses at render time.

## 3. Razor lane (CONFIRMED)

The question is whether an error shared by the four members could pass the member-agreement test
(0.95-0.98). Shared, structured candidates and their controls: lateral CA (optical, the same in every
member) explains 3-21 % of red's chroma variance and the pipeline removes it; axial colour would flip
a fringe's sign through focus and the colour map never changes sign over 24 planes; one-channel
clipping (shared, since the scene is shared) is excluded by the 1/20 s groups at a tenth of the light
(correlation 0.991-0.995), and the one arm that clips (E1 0.4 s) is the one that disagrees; decoder
or white-balance errors are uniform, not streaks. Sampling and registration colours are not shared:
the CFA moves one photosite between members, and the neutral plant (remosaicked from the group's own
green, real noise, measured and 4x residuals) gives member correlation -0.24 to +0.10. The aperture
trend at matched sharpness, reproduced 17.5 minutes later and at 4x ISO, runs opposite to the blurred
plant. The controls are sound; "the pipeline adds about 10 %" is a measured switch-off, and whether
that 10 % overshoots is unmeasured, as stated. Nothing to change.

## Checks

- Renders (exit 0, sha256 master / result, first 12):

  | tag | capture | master | result | wall (uncontrolled) |
  | --- | --- | --- | --- | --- |
  | e1b-main | E1 `stack-1796817766087-6379` | d53c9a0fd884 | 93b1f800c487 | 37.8 s |
  | e1a-main | E1 arm A copy | 833b60d3c31a | c1463e383427 | 23.6 s |
  | m1-main | M1 `stack-1796815577662-6379` | 38acf4f425a5 | fc33fc1c2b87 | 28.8 s |
  | bfly-main | butterfly `stack-1796648455445-2293` | 3b5c42fe67c6 | fa139a265a76 | 80.8 s |
  | e1b-off | E1, `STREHL_OPTICAL_RESTORE=off` | 05a4ebb2e5a1 | b60c379caef4 | 24.6 s |
  | e1a-off | E1 arm A, `STREHL_OPTICAL_RESTORE=off` | 99d1a8569791 | 921be0a18d46 | 16.1 s |

- `python scripts/check-defaults.py`: before exit 1 (16 undeclared), after exit 1 (14 undeclared, all
  predating this round; one dark quality switch, pre-existing).
- Byte-freeze after the `RENDER_ENV` edit ([review/freeze.py](review/freeze.py), release,
  `STREHL_FREEZE_REQUIRE=1`, each row under render.lock; "Compiling strehl-cli" seen): build exit 0, all five rows exit 0.
- Planted sheen test: compiled ("Compiling strehl-cli" seen), 1 passed, exit 0; removed from the tree
  after the run (the worktree's `tone-subject.rs` equals origin/main).

## Files

[review/render.py](review/render.py), [review/batch.sh](review/batch.sh), [review/batch2.sh](review/batch2.sh),
[review/hf_compare.py](review/hf_compare.py), [review/crops.py](review/crops.py), [review/pair.py](review/pair.py),
[review/outline_survey.py](review/outline_survey.py), [review/dedupe.py](review/dedupe.py),
[review/setup_rings.py](review/setup_rings.py), [review/planted_sheen_test.rs](review/planted_sheen_test.rs),
[review/insert_test.py](review/insert_test.py), [review/freeze.py](review/freeze.py);
[review/results/](review/results/). Crops in `C:\strehl-scratch\sw\shared\fix2-review`:
`e1-{ridges,razor-edge,pla,right,corner}-x*-y*-a-off-a-main-b-off-b-main.png` (A off, A main, B off,
B main; B divided by 4.028; white = A main's 99.5th percentile of green in the crop; gamma 1/2.2),
`e1-pla-*-pair-1-3.png`, `e1-corner-*-pair-1-3.png` (A main | B main).
