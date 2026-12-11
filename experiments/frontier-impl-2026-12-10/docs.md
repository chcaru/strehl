# Lane docs: the written record corrected after steps 0 to 2

Branch `impl/docs`, worktree `C:\strehl-scratch\impl\wt\docs`, base `fa2262834` (main). No code. The
evidence was read from the integration worktree at `8f6cede72` (records and reviews of every lane
merged there) and from `impl/rr-lanes` (`86eb3f406`, one code commit past the integration), read only.
Commits:

| Commit | Files |
| --- | --- |
| `fc307043f` | the research record: `experiments/frontier-2026-12-10/` `exposure.md`, `review.md`, `fusion.md`, `exact-assembly.md`, `engine-pair.md` |
| `6d0a312db` | the specifications: `docs/proposals/2026-12-image-quality-frontier/` `capture.md`, `before-the-fold.md`, `restoration.md`, `open-points.md` |
| `f15522ed1` | the plan: `docs/proposals/2026-12-image-quality-frontier.md` (header, dated notes, section 14) |
| this file's commit | this record |

Every change is a dated note ("Correction (2026-12-11)", "Amended (2026-12-11)", "Added 2026-12-11")
beside the figure it corrects; no figure was rewritten in place, and table rows keep their cells.
Headings are unchanged in every file (the plan gains sections 14 and 14.1; exposure.md regains
sections 2 and 3). Every file ends in one newline. The links into `experiments/frontier-impl-2026-12-10/`
point at records that reach `main` with the integration merge; on this branch only the README and
briefs are there. Line numbers below are this branch's head.

## 1. What was lost, restored

- `experiments/frontier-2026-12-10/exposure.md`: commit `efc56c722` removed section 2 (2a to 2d) and
  the head of section 3 (its heading and "Symbols" paragraph); the rest of section 3 (timing, the
  model, the consequences) survived inside section 1. The 128 lines are restored word for word from
  `2725068df` (now lines 116 to 304, with the restoration note at 118 and the dated additions between),
  so the timing text, from line 305, is section 3's again.
- Citations that now resolve: the plan's 9.1 rows "exposure.md 2c, 2d" and "exposure.md 3";
  `capture.md` "exposure.md section 3" (C1), "section 2c" and "2d" (C3); `fusion.md` "section 3";
  `optics.md` "2c"; `review.md` "sections 3 and 4", "2c, 2d", "2d"; `exact-assembly.md` "2d". No file
  cites an anchor of exposure.md (searched `exposure.md#` over all Markdown).
- Series E, the 1 s furnace series (`stillE-100-1`), which the round's review (claim 3) and the plan
  (8.1, 9.1, C3, C8) cite as "exposure.md 2d", was in no commit of exposure.md (all five versions
  searched). Its figures are read back from the committed `rig/results-furnace-1s.json` into a table
  in 2d (exposure.md 256 to 269): 0.972 +- 0.004 / 0.886 +- 0.014, as the plan says.
- The other files of the record between `2725068df` and `efc56c722`: only picture paths moved
  (`C:\strehl-scratch\frontier\shared\` to `pictures/`), `fusion.md` and `rig.md` gained text, and
  `fusion/results/dense8-sites-step1.json` and `-step2.json` were replaced by the `dense8c-*` files;
  no Markdown cites the removed names. Nothing else was lost.

## 2. The corrections

Numbers match the plan's section 14 table.

| # | Correction | Files and lines (this head) | Established in | Confirmed? |
| --- | --- | --- | --- | --- |
| 1 | Furnace blur 0.25 px, not 0.23 to 0.24 | plan 830, 14 row 1; `capture.md` 37, 371; `exposure.md` 271; `review.md` 333 | `c3c2.md` "What this changes..."; `reviews/c3c2.md` second review, question 6 | Yes (0.251; 0.900 fold-free) |
| 2 | One probe +-0.025 in B2, not +-0.002 | plan 248, 14 row 2; `capture.md` 37, 350, 409; `exposure.md` 193 | `c3c2.md` rework finding 4; `reviews/c3c2.md` finding 2 | Yes |
| 3 | Member 3 moves about 0.03 photosite | plan 14 row 3; `capture.md` 37; `before-the-fold.md` 992; `exposure.md` 498 | `reviews/c3c2.md` second review, question 6 | Yes. The review gives the written furnace-off member 3 as 0.31 where the table prints 0.32 |
| 4 | `memberstack.py`'s binned estimator is the noisy one | plan 14 row 4; `before-the-fold.md` 992, 1197; `exposure.md` 498 | `reviews/c3c2.md` finding 3; `reviews/p4a.md` question 2, findings 1 and 2 | Yes |
| 5 | Rebuilt red 0.07 px, not 0.47 (a per-render lateral-colour fit) | plan 108, 396, 14 row 5; `before-the-fold.md` 960, 1100; `fusion.md` 778, 1286 | `p4a.md` "Step 6"; `reviews/p4a.md` question 4 | Yes (0.071 one pair; 0.023 one group both ways) |
| 6 | The prototype's failure was the score's 1 px limit | plan 57, 108, 396, 1177, 14 row 6; `before-the-fold.md` 1089; `exact-assembly.md` 91, end; `open-points.md` 45 | `p4-proto.md`; `reviews/p4-proto.md` | Yes |
| 7 | Regulariser 0.01 to 0.03, not the Wiener `s2 = 1`; R 3.5; nominal only within 0.01 photosite | plan 396, 14 row 7; `before-the-fold.md` 1197; `exact-assembly.md` 91 | `reviews/p4-proto.md` question 3, finding 1, question 7 (d); `p4b.md` bars 1 to 4 | Yes, with one difference: R 3.5 is for green; red and blue stay at 2.5 (the review's recommendation, built so) |
| 8 | 520 of 3168 filled rows; factor 0.59 at ISO 100, about 0.537 from ISO 400 | plan 120, 155, 790, 14 row 8; `before-the-fold.md` 1433, 1512; `open-points.md` 54 | `reviews/p6.md` question 1, finding 3; `integration.md` "The filled rows' variance by ISO" | Yes. 0.59 is the profile's stored ISO 100 factor (photon; read 0.79); the review measured 0.574 and 0.558 at ISO 100 and the integration kept 0.59 |
| 9 | C5's rung list wrong at 100 Hz | plan 14 row 9; `capture.md` 946 | `reviews/c5.md` section 2; `c5.md` section 4 | Yes |
| 10 | The default gate's witness 1.28 to 1.32 too high, content-dependent; refuses good groups | plan 396, 968, 14 row 10; `before-the-fold.md` 1006; `exposure.md` 526; `engine-pair.md` 74 | `p4a.md` "Rework after review" section 6; `reviews/p4a.md` second review, finding 4 | Yes (4 of 52 product groups, 3 on the 1 s dense stack) |
| 11 | The default path copies green into red and blue at 0.15 to 0.25; first order overshoots a planted truth by 12 to 15 % | plan 14 row 11; `before-the-fold.md` 1197 | `reviews/p4b.md` "Bar 6" question 2; `p4b.md` "Rulings recorded" | Yes for red on the plant (1.12 to 1.15); blue rests on the same mechanism and on real data only (B5/B6, D) |
| 12 | Restoration gates on one frame's noise; `exact` cannot be a default before that is fixed | plan 396, 1177, 14 row 12; `before-the-fold.md` 1197; `restoration.md` 464 | `reviews/p4b.md` "Bar 6" finding B1, question 4; `p4b.md` decisions | Yes. The review names a second cause beside the gate: the cutoff fitted per render (on D under `exact` red 0.414 against 0.392) |
| 13 | C3 cannot see a disturbance faster than its short exposure; the two-position request refused; now two one-position runs | plan 248, 14 row 13; `capture.md` 350, 409; `open-points.md` 17 | `reviews/c8b.md` section 5, "Step 6 after rework"; `reviews/integration.md` finding 3; `reviews/c1.md` second rework point 5 | Yes. Both runs are at the plan's ISO (ISO x 8 not built, `c3c2.md` "Not done") |
| 14 | C8 step 6 compares phases at one shutter; 0.90 +- 0.03 at 3.2 s, as much at 0.4 s; about eight minutes to settle | plan 316, 830, 919, 14 row 14; `capture.md` 37, 1119, 1237 (the marked place for tonight's 1 s result at 1263); `exposure.md` 271; `review.md` 333; `open-points.md` 26 | `c8b.md` "Rework"; `reviews/c8b.md` "Step 6 after rework" questions 2 and 3 | Yes (0.88 at 0.4 s). No 1 s figure was entered |
| 15 | C1 only keeps or shortens today's exposure | plan 65, 109, 219, 14 row 15, 14.1; `capture.md` 89, 214; `exposure.md` 362 | `reviews/rework-c6-c1.md` finding S1 | Yes for a survey at base ISO; see section 3 |

Specification amendments without a wrong figure, each a dated "Amended" block: C1 (`capture.md` 214:
TOML profile, the floor on the lower bound, never less light than today, the cap from the stand,
probes per lens, aperture and focus, the survey within its limit; from `reviews/c1.md` "Rework" and
"Second rework"), C3 (`capture.md` 409), C6 (`capture.md` 1032: frames in flight at the camera's limit
at every group, first group at the limit, retakes; from `reviews/c6.md` "Rework" and
`reviews/rework-c6-c1.md` c6-1), C8 (`capture.md` 1237: step 6, the Linux holds folder from
`linux.md` section 4), P4 (`before-the-fold.md` 1197: windows only, kernel settings, the guard from
`p4b.md` "The guard" and `reviews/p4b.md` "The guard after rework"), P6 and the camera profile
(`before-the-fold.md` 1512; `integration.md` "One camera data profile").

## 3. C1, the analysis asked for

In the plan's section 14.1. In short: the reviewer is right about the plan as written for a survey at
base ISO. VERIFIED by reading `capture-exposure-rule.rs` (`decide`), `survey-cmd.rs` (the advice) and
`capture-measure.rs` (`fill_with`, `calibrated`) at `8f6cede72`: today's fill already takes the offered
shutter nearest the uncapped full exposure, and every candidate is capped at 1.02 times that full
exposure, so (DERIVED) no base-ISO candidate is longer than today's and the low-noise ones are shorter.
The plan's promise compared exposures held by hand. One case can lengthen (DERIVED, not measured): a
survey at a raised ISO. For a longer exposure to be chosen at base ISO, the limit `T <= t_full` must
give way to a ceiling past the full exposure with highlight groups for the clipped body, which the
survey's "Body first" advice already computes (up to two stops, at most 1 % of the body at the
hand-over); the rule would read `advice.body_first` as its input and price its rungs, within the
stand's measured cap. Or C1 is restated as the stillness guard it is.

## 4. What I could not confirm, and what is open

- Nothing in the root's list is contradicted by its review. Qualifications are in the table's last
  column (rows 3, 7, 8, 11, 12, 13, 15).
- Found while reading: the engine's two block estimators (the one-step fit behind the stillness probe
  and the iterated windows measurement behind `exact`) differ by a steady 0.02 photosite in x on members
  3 and 4 of `stillD`, beyond both stated errors (`integration.md`, "Round 3, part 1"). Settled later
  that night (section 6 below).
- The `C-hold` series has one furnace start and one stop, not the two of each that the round asked
  for; the plan says so.

## 5. Checks run

- `python -I <scratch>/lint.py <rev> <paths>` (my script, deleted with the scratch): every added line
  outside a table under about 104 columns, no em or en dash, no "we", no non-ASCII signs; exit 0 with
  "issues 0" except four kept lines: two restored lines of exposure.md as `2725068df` had them, one
  link in `restoration.md` that cannot be broken, and `review.md`'s one-line paragraphs, its own style.
- Headings before and after, per file, by `git show <rev>:<file> | grep '^#'` and `comm`: none removed.
- Pipe counts per table row in the plan, `capture.md` and `exposure.md`: every table consistent.
- Final byte of every changed file: one newline.

Not touched: `experiments/frontier-impl-2026-12-10/README.md`, `docs/agents/milestone-ledger.md`,
anything under `crates/`. No push.

## 6. The night's results, folded in (second request of the root)

Merged main (370a3a9c2) into `impl/docs` first (merge 4250999ea). Then two commits: 5c6ad5835 (plan,
`capture.md`, `exposure.md`) and 7b7db4aaa (the milestone ledger), and this record's.

| Addition | Files and lines (that head) | Source, read | Against the root's wording |
| --- | --- | --- | --- |
| C8 step 6 at 1 s: 0.935 +- 0.004 (1 s), 0.953 +- 0.009 (1/8 s) against H1; control no difference; not back 14 min after the stop; a shake 01:09:30 to 01:13:30 with the furnace off; held first, settled baselines only, no word without one | `capture.md` 1263 (the marked place); plan 14 row 14 | `rig-night.md` on `impl/rig-night`, "The readings"; `c8b.md` on `impl/c8c`, "Unsettled baseline", "The measure runs held first" | Supported. The control's "no measurable difference" is the 1 s arm's headline; the short arm alone read "worse" in one layout (one-arm noise, both records say so) |
| The rendered equal-time pair, its controls, table, depth, replicate, limits; restoration refused; noise gap from one-shot groups | plan 14 rows 16 and 17, section 14.2 (line 1388) | `pair.md` on `impl/pair` | Mostly supported. The record says the restoration is refused on every **3.2 s** render of the pair (and on two 1 s renders under `exact`), not on "every full-exposure render"; that the 3.2 s arm is the full exposure is mine (ARGUED from the plan's 1.4). "Most of the noise gap" is ARGUED in the record (the light gives 0.70 to 0.73 of a ratio of 0.32 to 0.36; the exact renders read the light's) |
| D1 beyond holes: at most one 8-bit code (83 is 16-bit); what a default run newly writes; default masters identical on three stacks, both folds | plan 14 row 18 | `accept.md` on `impl/accept`, sections 2 and 3, "D1 beyond holes", "The final head" | Supported |
| The calibration's old fit biased by lateral colour (0.007 to 0.015, about half of 0.02); the Checks tab's 19 against 22 (once per process); two frame-keyed maps gone | plan 14 rows 19 and 20; `exposure.md` 513 | `integration.md` (integration worktree, read only), "Round 3, after acceptance", "Round 3, the last merge", "The frame-keyed state, closed"; `p4a.md` on `impl/p4c`, "Counts reconciled" | Supported. One frame-keyed map remains (`demoted_noise::folded`, behind a switch off by default) |
| Milestone ledger | `docs/agents/milestone-ledger.md`, section "Frontier implementation of 2026-12-10" | lane table on main (370a3a9c2), branch heads | `accept` already had a row (`frontier-impl-accept-2026-12-10`); it is marked in progress and no second row was added. `p4b`'s head is 7d72cc605 on its branch (the table says 049163938). The heads of `ctl`, `c8c`, `p4c`, `pair` are the branches' (the table has none); none of those four has a review file on its branch |

Checks: added lines outside tables under about 104 columns and free of dashes (checked with `awk` and
`grep`); the ledger keeps its CRLF endings and one final newline; `python scripts/corpus_lint.py` exits 1
with the same 16 violations as before the change (compared by file and rule), none new.

## 7. The closing round (third request of the root)

- Merged `origin/main` (0b0756843) into `impl/docs` (5667bbc47); no conflict.
- Copied `experiments/frontier-impl-2026-12-10/` from `impl/integration` (5f2e63495), the README
  excepted: 1172 files, about 41 MB, 81 images among them, all staged from the commit. Files over 1 MB:
  `pair/crops/default-far.png`, `pair/crops/nr-far.png`, `integration/plan-all-1440-tall.png`,
  `pair/crops/default-head.png`, `pair/crops/nr-head.png` (1.0 to 1.25 MB). Nothing under `crates`,
  `tools` or `scripts` changed.
- The README's lane table and owner list rewritten to the final state; the machine section kept, with a
  line that it is unchanged at 07:38 (from `Get-Date`) and waits for the owner. One line waits for the
  root: the integration's final head and check counts.
- The ledger's rows for `accept`, `rig-night` and `rr-final` closed; the note on rows allocated after the
  fact kept and stated as a departure from allocating before dispatch.
- Plan section 14 and `capture.md` now cite the records in this folder, not their branches; the pair
  is marked as not independently reviewed.
- Against the root's wording, the records differ in two places. X1's second limit: the heartbeat does not
  miss a render blocked on a slow disk; such a healthy render can be called stalled (a false alarm,
  `reviews/x1.md`). The pair's detail with the restoration off is 1.01 to 1.04 over both pairs (1.02
  to 1.03 is the primary pair's rings 2 and 3). And `accept.md` dates its last two sections 07:00 to
  08:20 and 08:40 to 09:55, later than the clock's 07:38 and its commit at 07:33.
- Last refresh: the records copied again from `impl/integration` at bb14d439c (only `integration.md`
  changed; this file kept as written here). The README's waiting line filled from `integration.md`,
  "Closing": the record says the three new host tests come from the final review's fixes and tests (one
  with the reminder fix, two that pin hold removal), not three hold-removal tests. A dated correction
  line heads `accept.md` for its two section times.
