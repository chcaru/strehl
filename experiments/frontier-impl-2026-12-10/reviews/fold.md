# Review: the fold of the frontier implementation into SYNTHESIS (facts 1996 to 2011)

Reviewed: branch `impl/fold1` at 8bec745ba (one commit on c54f5895f): the 16 rows added to
`docs/research/SYNTHESIS.md` section 4, [fold.md](../fold.md), `fold-synthesis.py`, `check-sources.py` and
`fold/`. Review worktree `C:\strehl-scratch\impl\wt\review-fold` (`impl/review-fold`). Documents only: no
code change, build, RAW work or rig. Nothing but this file was changed.

Method. Each row was read sentence by sentence against the lane record and the review it cites, at the
cited commit. The reading of rows 1996, 1998 to 2000, 2002 and 2004 to 2011 was split among five read-only
helper readers; each finding used below was then checked by hand at the line it cites (listed in "What
was checked by hand"). Rows 1997, 2001 and 2003, the column order, the checks and the switches are this
reviewer's own reading.

## Verdict

**Fit to land on main after the named row changes. Not fit as it stands.** No row is overturned: every
decision is the one the reviews reached, and the labels for the unreviewed rows are honest. But 14 of the
16 rows say more than their reviewed source lets them, or say a thing wrongly, and three are plainly wrong
on a fact a later agent would act on:

- **1999** reverses the span threshold. The review says every case that failed spanned 8 widths or less.
  The row says every case at 8 widths or less failed. The 6.3-width beetle slab restored at 0.41 of its
  width (`restore-short.md`, A1 table; `reviews/restore-short-2.md`, span table).
- **2000** reports the guard of `exact` as "diluted by construction". That was the review's finding on
  bar 6; the lane reworked the guard and the third review ("The guard after rework") accepted it, in the
  same cited file at the same commit.
- **2003** says in its headline that the frames are still 10 to 12 minutes after the furnace stops, then
  says in its body that the scarab was back only at 11.3 to 12.3 minutes once and not by 14 another time.
  The headline is the beetle's figure, which is the very error the author found in the audit.

Two rows stand: 1998, and 2006 (an optional scope note is offered). The checks the workflow asks for all
reproduce. The column order is right.

## The sixteen rows

| Fact | Verdict | What changes |
| --- | --- | --- |
| 1996 | corrected | finest ring not quoted (review); witness ratio as measured per stack; where the gained groups came from; seeded store; timing scope and open first-render cost; noise and detail VERIFIED |
| 1997 | corrected | fifth pass carried (beetle seeds 16 to 26 % above); screen thresholds fitted to one subject; rim cost; value kept per stack; CPU fold ARGUED |
| 1998 | stands | optional: "since candidate 9" |
| 1999 | corrected | threshold direction reversed; the cure's limits; `STREHL_DEPTH_PEAK_FOCUS` tied to the wrong cure |
| 2000 | corrected | the guard as reworked and reviewed; "the default" was the witness gate; product stack |
| 2001 | corrected (scope) | "at base ISO" replaced by the surveys actually tried; Body first; night 5's "as installed" reading; not fit to switch on |
| 2002 | corrected | dim bar 0.83; the headline's "where the gate lets it act"; what the review reproduced; plant's limits; P1's scope; round 3 described correctly |
| 2003 | corrected | headline scoped by subject; re-measured only the running block; clock from the hold; 900 s not shown sufficient; session hold's state |
| 2004 | corrected | the 2 to 5 % belongs to night 6 only; x-axis smear and unequal nights not ruled out; the checker cannot see it |
| 2005 | corrected | refusal scoped to a stand that smears every group, until a retake is shown better; retake verdict ARGUED; owner's acceptance recorded (relayed) |
| 2006 | stands | optional scope for the Glints and transfer figures |
| 2007 | corrected | who judged "not worth a review"; dust claim unsupported; the F3 residual; the owner's F4 look owed |
| 2008 | corrected | g 0.82 is safe only; "every f/8 stack" overstated; the crops the owner saw |
| 2009 | corrected | VERIFIED off-check was on round 1's build; visibility is an eye judgement; D3's hue on all three crops; Relief's rule 51 items owed |
| 2010 | corrected | headless Edge, stand-in files, two pictures; Chromium only; the site's SDR visitors |
| 2011 | corrected | 0.994 is a window, restoration off; noise power; the planner's other guards; the second withdrawn figure; the golden fit |

The corrected rows are in the appendix, each one Markdown table line, labels in the source column as the
fold has them. Every corrected row was checked for five unescaped pipes and ASCII only. Two add
citations: 2003 and 2005 cite `README.md` @ f2069593c, and 2009 cites `integration.md` @ d54de24be. Both
files are unchanged from those commits to the fold's HEAD, so `check-sources.py` will pass them.

### The rows the author asked about

**Fact 2003, the heating.** The decision is right; the words are not.
- The headline's "still again about 10 to 12 minutes after it stops" is the sixth pass's beetle figure
  (`reviews/frame-blur.md`, sixth pass, labels). The night 6 review overturned "13 minutes covers every
  case on record" because of the scarab: back only at 11.3 to 12.3 minutes (day 2 series 1), not back by
  14 (night 2), not ended at 30 (day 2 series 2, a warm-up confound) (`reviews/night6-analysis.md` 2.4).
  The headline must carry the scarab, or say "the beetle's".
- The scarab's losses are shallow (2 to 4 %) and whether they are motion or drift is not shown (2.4 and
  section 7). The row presents them as the heating's.
- "(MEASURED, re-measured from the kept RAWs)" covers the whole sentence. Only the running block F-on 2
  (96 frames) and C7 were re-measured from RAWs. F-on 1 is gone, and every return time (8.5, 9.7, 10.3,
  11.5) is the lane's stored rows, "which this review cannot re-measure: the frames are deleted" (night 6
  review 2.2; frame-blur sixth pass, section 7).
- "Minutes after it stops" are counted from the hold going on, not from the blower stopping (frame-blur
  tenth pass, section 4, "The clock"). A reader comparing a settle with "after the machine stops" needs
  this.
- **Where the product ends and the house begins.** The split in the consequence column is right. Two
  limits: "a release on every path" and "set by its owner" describe the hold design (C8), which the row
  does not cite; and the product allows a settle up to 3600 s (`hold.rs`, `settle_s <= 3600`), so the
  reviews' "and longer while unproven" is available without code.
- **"The settle stays 900 s."** The review's "Keep 15 min" is ARGUED, and the row labels it so. But the
  sixth pass says "15 min after the furnace last ran, and longer while unproven", and the record holds a
  scarab case not back by 14 on its own rule. The margin "2.7 minutes over the latest recovery on record"
  is the review's own figure against 12.3; it does not cover the night 2 case. The row should say 900 s is
  the wait the reviews would defend, not one shown sufficient.
- Night 5's ordinary Start was soft in its first members after a 15-minute settle; the night 6 review
  shows it rang down in seconds and is not the furnace's tail (2.6). A reader of "900 s stays" needs it.
- The session hold: "built since on a branch" is right; it is reviewed "fit after named changes", in a
  fix round, and still owes three stacks under one standing hold and the 90-minute cap (night 6 review,
  section 6; README).

**Fact 2001, C1.** The substance stands. On scope:
- S1 (`reviews/rework-c6-c1.md`) does not restrict "never lengthens" to base ISO. Its reason holds at any
  ISO: the ceiling of every candidate is the survey's full exposure at the survey's own ISO. The surveys
  tried were CLI-shaped surveys at full exposures of 0.3 to 10 s (ISO not stated) and one recorded survey
  (pronotum, 2 s, ISO 100, `c1.md`), all with a still stand. So "at base ISO" is narrower than the source
  and not the real limit. The real limits are "every survey tried, a still stand" and "Body first off"
  (only Body first holds the base under the full exposure: `reviews/expose-long.md`, owner section 2).
  The ISO trap belongs where the row already has it, in the Open line, with the plain point that the
  guard does not lengthen a base left three stops short.
- "About 0.70 of the noise power" is right as stated: 0.68 to 0.71 in B2 and B3 on noise-dominated tiles,
  restoration off and as installed alike, candidate 7, about equal time (1.04 times), no rungs
  (`reviews/expose-long.md` section 2). B1 reads 0.75. The row says "on today's build"; it was candidate 7.
- Missing from night 5's review: "As installed, the extra light goes into sharper fine detail, not lower
  noise. At the owner's Web size the two cannot be told apart." And the delta review's "Fit for the owner
  to switch on: no" beside "fit to merge behind the switch".

**Fact 1997, the stored fit.** Every lowered claim of passes 1 to 4 is carried, faithfully. Three things
are missing.
- The fifth pass is in the cited file at the cited commit (9088350b9) and lowers further: the beetle's
  seeds at 62 738 are joint fits 16 to 26 % above the sweep's value there, against 5 to 13 % at 56 360 and
  59 800. The row cites "passes 1 to 4" only and says "5 to 13 %" as if general.
- The third pass measured the cost: the dark rim at lamella edges is 1.2 to 1.4 times a passing stack's in
  count and about 1.5 times as deep (MEASURED), not visible at normal size (ARGUED).
- Two of the screen's thresholds (red over green 1.10; effective tiles 8) are fitted to one subject, the
  second by a null the review faulted (third pass, section 2). And the value a short stack takes is kept
  for its later renders and never updated when a better one arrives (third pass, section 1).
- Rule 51: the GPU figure is right; the CPU fold's part is ARGUED (fourth pass, section 4).

**The unreviewed rows (2007, 2008, the timing in 2010; the D3 part of 2009).** Each is labelled
UNVERIFIED, and none is presented as reviewed. Within that, some sentences read as findings: 2007's "each
was measurable and not worth a review at native scale" (the root's judgement of the gain, not a finding),
"most specks left are dust, where no automatic rule is safe" (4 of the scarab's 7 traced, the rest
untraced, `p2-hits.md`; "no safe rule" overstates "a looser rule would take real detail"), and "a 0.06 px
residual" (it is the weevil's residual rising by 0.06 px). 2008's "g 0.82" is the safe target only (crisp
0.67), and "one file at safe and at crisp on every f/8 close-focus stack rendered" is shown by hash on the
product stack only. 2009's D3 decision: no record anywhere holds the owner's words (searched the tree,
the plan, README on main); README's "Decided on 2026-12-15", item 4, records that the question was put
with the review's specification-stage pair, so the decision did not rest on the wrong proxy. Cite it.

## The column order

The fold is right, and nothing in it should change.
- The table's header is `| # | Fact | Consequence | Source |`, and the workflow (step 1) says to cite the
  SHA "in the source column". Facts 1 to 1476 follow the header, with the label in the source column.
- Facts 1477 to 1995 drifted to `| # | label | source | fact |`, and some to `| # | milestone | label |
  fact |`. Under the header those rows show a label under "Fact" and a citation under "Consequence", and
  they fold the consequence into the fact cell.
- The tools read the header's order. `corpus_lint.py`'s A3 heuristic tests `cells[1]` as the Fact cell
  and `cells[2] + cells[3]` as Consequence and Source. On the drifted rows it reads the label as the fact.
- So the fold's form is the one the header, the workflow and the linter describe. The previous fold's
  form is the drift. Re-ordering the 519 drifted rows is not this fold's work. A one-line addition to the
  numbering note would stop the next fold copying the drift; suggested text, to append to the note:

```text
> **Column order.** New rows follow the header, `| # | Fact | Consequence | Source |`, with the label in
> the source column. Facts 1477 to 1995 put the label (and sometimes a milestone) before the source and
> the fact; read them by content, and do not copy that order.
```

## Facts 1820 and 1159

Leaving both standing is right. They measure different things: fact 1820 a deeper stack's flat-field
grain on `113MSDCF` on a merge before fact 1983's ensemble gate (the gate that blends toward the mean
where every test reads noise, fact 1820's own mechanism); fact 2011 defocused-area noise power on today's
fold, restoration off. Fact 1159 judges a step against a thin-lens depth of field, conditional on `c`.

But the tension is stated only from 2011's side. A reader of fact 1820 sees a present-tense "a criterion
the merge currently FAILS" and no pointer. SYNTHESIS already uses in-place notes on old rows (for example
"AMENDED per fact 758"). Recommended: append a pointer, not an amendment, to the end of fact 1820's last
cell. This changes one existing line; the fold's record should then say "one row pointed, none amended".

```text
 **POINTER (fact 2011), not an amendment:** on today's fold, after fact 1983's ensemble gate, lane
step-thin measured the opposite direction on four rig stacks: every second plane raised B3 noise power in
defocused areas 1.6 to 2.0 times (restoration off). This row's flat-field protocol was not re-run, so
whether its criterion now passes is UNVERIFIED.
```

(One line in the file; wrapped here.) A pointer on fact 1159 is optional. No code cites either fact
(`crates/` searched for "fact 1820" and "fact 1159": none), so step 5 has nothing to propagate.

## What was left out

- **Rig day 7:** right to leave out. A first look on the checker's in-group scores only, which cannot
  see a steady smear; no decision. The corrected 2004 names its direction as UNVERIFIED in one clause.
- **Matched fusion's round 3:** right to leave its figures out; it came after the review's last pass
  (4bf5cc5f9 is its ancestor; its copy of `matched-fusion.md` has no round 3). But fact 2002 described it
  wrongly: round 3 measured F-A's own unit for lifted planes (the injected variance carried through a
  white-noise model of the gather), not "the injected noise model", and the cause is not separated. The
  corrected 2002 says so. A later agent should know this is a lead on the noise model (AGENTS: check
  sigma against the injected model), UNVERIFIED.
- **Relief's speed and memory:** wrong to leave out entirely. Relief is in the installed desktop, so rule
  51 applies, and two items are owed (the view's rate while Relief itself is dragged; Develop's peak
  memory against off), with no owner acceptance of the overhead recorded. The corrected 2009 carries it
  in one sentence.
- **The session hold:** right to mention it only as on a branch; the corrected 2003 adds its review state.
- **The site's SDR path:** right to leave out (outside Strehl). One D6 fact belongs in 2010: the site's
  SDR visitors never get the Web file, only the gallery's tone map; added.
- **The witness's refusal counts:** right not to fold a count; see contradiction 2.
- `step-gap.md`, `pair.md`, `restore-bright.md` round 2, and the built items outside the audit's
  section 2: right to leave out.

## The nine contradictions, and corrections owed on main

Texts are main's (090b3d295). Do not apply them in the fold; they are for the root to route.

1. **The audit's "about 11 minutes"** is the beetle's only. The author is right. Correct
   `experiments/frontier-impl-2026-12-10/documentation-audit.md`, line 84, first cell:
   - now: `The furnace smears the frames; the stand is still about 11 minutes after it stops; the settle
     stays 15 minutes; the fan shows no sign`
   - replace: `The furnace smears the frames; after it stops the beetle was still again 10 to 12 minutes
     later, the scarab back only at 11.3 to 12.3 minutes once and not by 14 another time; the settle
     stays 15 minutes; the fan shows no sign`
2. **The witness's refusals.** "4 of 52 on the product stack, 3 on the 1 s dense stack" is right (p4a's
   rework, section 6; mechanism VERIFIED by the second p4a review, the count not re-run; the gate-windows
   review counts exactly 4 such refusals). The brief's "15 to 36 of 52" is refusals for every reason, not
   the scale alone: the brief is wrong, but it is a historical brief and need not change. `p4b.md`'s 4 is
   another estimator. The plan's row 10 (line 1330) and `docs.md` row 10 need no change to the count. An
   optional clarifier for the plan, since only 2 of the 4 change fate under windows-first:
   - now: `refuses good groups for that reason alone: 4 of 52 on the product stack, 3 on the 1 s dense
     stack (MEASURED).`
   - replace: `refuses good groups for that reason alone: 4 of 52 on the product stack, 3 on the 1 s dense
     stack (MEASURED; under windows-first 2 of the 4 product groups are assembled, the other 2 stay
     refused for other reasons).`
3. **Round 3 cited as MEASURED beside reviewed rows.** Confirmed. Four places on main:
   - plan, line 1487, row 28, second cell. Now: `On real stacks the typical lifted coefficient reads 0.43
     to 0.61 of the model's noise unit: the model reads the lifted planes' noise about twice too high
     (MEASURED).` Replace: `Not reviewed (round 3 came after the review's last pass): on real stacks the
     typical lifted coefficient reads 0.43 to 0.61 of F-A's noise unit for lifted planes, which carries
     the injected variance through a white-noise model of the gather (MEASURED by the lane; UNVERIFIED);
     whether the injected variance or the unit's propagation is at fault is not separated.` Third cell:
     add `(not reviewed)` after `round 3, question 1`.
   - plan, line 1485, row 26: after `and hurts flat (1.13).` insert ` (Round 3, not reviewed.)`
   - `docs/proposals/2026-12-image-quality-frontier/fold.md`, line 851: `(round 3, question 1; MEASURED)`
     becomes `(round 3, question 1; MEASURED by the lane, not reviewed)`.
   - `experiments/frontier-impl-2026-12-10/README.md`, line 1055: the words "round 3, question 1;
     MEASURED" become "round 3, question 1; MEASURED by the lane, not reviewed"; and on line 1053 "The
     injected noise model reads about twice too high" becomes "F-A's noise unit, built on the injected
     model, reads about twice too high".
4. **Restore-short's claim 2.** The review's version is right (`reviews/restore-short.md`: not
   re-checked). Two places:
   - plan, line 1600, row 52: `The build of 2026-12-09 restores none of them either: not a regression
     (MEASURED).` becomes `The build of 2026-12-09 restores none of them either: not a regression (MEASURED
     by the lane; not re-checked by the review).`
   - README, lines 232 to 234, which also reverse the threshold: `restores none of them either (MEASURED).
     What decides is the stack's span in through-focus widths: every case at 8 widths or less failed,
     every case at 10 or more held (ARGUED from eight cases)` becomes `restores none of them either
     (MEASURED by the lane; not re-checked by the review). What decides is the stack's span in
     through-focus widths: every case that failed spanned 8 widths or less, every case at 10 or more held
     (ARGUED from eight cases; a 6.3-width beetle slab still restores at 0.4 of its width)`.
5. **The closed loop's size.** +111 % is right ((4.81 + 7.08) / 5.64 = 2.108; the lane wrote "roughly
   +110"). Plan line 1598, row 50: `about +78 to +110 % in size (DERIVED, a stand-in)` becomes `about +78
   to +111 % in size (DERIVED, a stand-in on the harlequin and the moth)`. README line 364: `+110 % of
   today's HDR file.` becomes `+111 % of today's HDR file.`
6. **Relief's darkest band.** 3.18 is right: round 2's quarter hold, the shipped form; 3.05 was round 1's
   build. No document on main needs a change for the figure. README lines 51 and 52 misdescribe what was
   re-measured: `the cost figures are the lane's, MEASURED, not re-measured by the review` becomes
   `smoothness and the opening re-measured by the review; the view's rate and the export costs are the
   lane's, MEASURED, not re-measured`.
7. **Night 6 cited a withdrawn claim.** Confirmed (frame-blur round 5 withdrew it; the night 6 review
   caught it, VERIFIED). The README and the plan carry the review's version. One place still carries the
   withdrawn claim without its correction: `night6-analysis.md`, lines 154 to 157. A lane record is
   normally left as written; if the root wants it marked, replace `(the scarab settled within 1 to 2
   minutes, round 4)` with `(the scarab settled within 1 to 2 minutes, round 4; corrected after review:
   round 5 of `frame-blur.md` withdrew that claim, and the review measured the scarab back only at 11.3
   to 12.3 minutes after one stop and not by 14 after another)`.
8. **The step review's withdrawn figures.** The final read is right. No main document repeats "6 or 7
   frames" or "about twice too narrow". Fact 2011 carries the first withdrawal but not the second, though
   `fold.md` says it carries both; the corrected row adds it. Related, the same mixed "0.994": plan line
   1599, row 51, `with groups on every plane the glint tiles come back to 0.994 (MEASURED by the review)`
   becomes `with groups on every plane the glint tiles come back to 0.994 against 0.978 in a 41-plane
   window, restoration off (MEASURED by the review; not shown at full depth)`.
9. **Plane count and noise against fact 1820.** Both are right on their own merges. No main document
   besides SYNTHESIS carries it. Handle it with the pointer above and the corrected 2011.

Optional, audit line 80: "the span in widths decides" is a finding listed as "built, default". Move it to
a row of its own as a finding.

## Checks, with exit codes

Run from `C:\strehl-scratch\impl\wt\review-fold`, Python 3.12 with `-I`. Exit codes captured before any
display filter.

| Check | Command | Exit | Result |
| --- | --- | --- | --- |
| Source column | `python -I experiments/frontier-impl-2026-12-10/check-sources.py` | 0 | 47 of 47; output equal to the recorded `fold/results/check-sources.txt` |
| By hand, five | `git show <sha>:<path>` and a search | - | `gate-windows.md` @ 809d464c9 (0.484, 1.138, line 213); `d6-gainmap-timing.md` @ bf90e6bf6 (6.27, 6.53, 1.57x); `README.md` @ f2069593c (the owner's Relief words, line 47); `restore-gear.md` @ 23deecfbc ("i prefer today's in both", line 1925); `reviews/frame-blur.md` @ 4b25d1d6e (sixth pass). Each cited commit is also the last first-parent change to its file before c54f5895f (seven checked with `git log --first-parent`) |
| Rows equal the script | `python -I .../fold-synthesis.py --verify` | 0 | equal |
| Fold checker, commissioned | `python -I experiments/ORCH-drift-check/fold_check.py --commission` | 0 | 5 of 5, both sabotages red |
| Fold checker | `fold/run-fold-check.ps1` with main's SYNTHESIS | 0 (checker) | GREEN; the qualifier bucket (16) read: each word matches its source. The output differs from the recorded one only in the scratch path and which occurrence it prints as context |
| Corpus lint, fold | `python -I scripts/corpus_lint.py` at 8bec745ba | 1 | 16 violations, S1=7, S3=2, S6=7, none in SYNTHESIS |
| Corpus lint, base | the same at c54f5895f (a second detached worktree, removed after) | 1 | identical output bar the fact count, 1786 against 1802 |
| Catalog | `python -I scripts/research.py catalog --check` | 1 | `experiment-index.md` STALE at both commits |
| Structure | a read of both blobs (`struct.py`, scratch) | - | headings 20 and 20, identical; no `<a id>` anchors in the file, none lost; 16 added lines, 0 removed; each new row 5 unescaped pipes, ASCII only; LF in the index (0 CR), one final newline; a blank line then `### 4.1` after fact 2011 |

`run-fold-check.ps1` exits 0 whatever the checker returns and prints the checker's code; it printed
`fold_check exit 0`. That is a weak wrapper for a red control; the recorded run is not affected.

**The catalog.** Regenerating, tried in the scratch worktree and discarded, rewrites one file:
`docs/research/experiment-index.md`, +67 / -1 (the count 426 to 492 and 66 experiment rows missing since
2026-10-28, `frontier-impl-2026-12-10` among them). `report-index.md` is already current. The workflow's
"Fold into SYNTHESIS" does not ask for it. `docs/research/README.md` asks for `catalog` after adding new
documents, but the staleness predates the fold by seven weeks and is not the fold's. A separate
housekeeping commit is the right place.

## The eight switches (main, 090b3d295)

Read in the main checkout, read only.

| Switch | Declared | The code | Match |
| --- | --- | --- | --- |
| `STREHL_GPU_LOST` | quality; retry, second loss on the CPU fold | `gpu-lost.rs` `parse_policy`: unset, empty, `retry` -> Retry; `cpu`; `fail`; other refused. Module doc: a second loss finishes on the CPU fold | default yes. **Kind arguable:** the script's "quality" means changes pixels, measured better; this changes no pixel (the retry writes the same photograph). "control" fits the definitions. No "off" value: `fail` is the nearest to the old behaviour |
| `STREHL_GPU_ROOM_WAIT` | control; 30 s | `room_wait`: unset -> `ROOM_WAIT_DEFAULT` 30; else a whole number | yes. Set but empty or not a number refuses the render rather than taking 30 |
| `STREHL_FILLED_SITES` | control; off | `filled-sites.rs` `parse`: `""`, `0`, `off` -> Off; `noise`; `assemble` refused; other refused | yes (the declaration omits `0`) |
| `STREHL_HOLD_TOKEN` | control; set by Strehl | `hold.rs` `TOKEN_ENV`; first line at most `TOKEN_BYTES` 256; `run_program` sets it and passes `extra` as the last argument; removed when no token | yes |
| `STREHL_HOLD_WATCHDOG_EVERY_MS` | control; 5000 | `hold.rs` line 1567: unparsable -> 5 s; else milliseconds | yes. Read by release builds too; "no product setting" is a convention |
| `STREHL_GPU_LOSE_AT` | control; unset destroys nothing | `lost.rs`: unset -> empty plan, one atomic load; `0` at fold creation; malformed entries dropped silently | yes. Not build-gated: a release binary honours it, so "never set in a product render" is a convention |
| `STREHL_TEST_FILL_SECS` | control; 60 | `tests/room.rs`: unparsable -> 60 | yes |
| `STREHL_GAINMAP_FIXTURE_BITS` | control; 10 bits | `avif-gainmap-tests.rs`: unparsable -> `MAP_BITS` (10, `avif-gainmap.rs`) | yes |

All eight defaults match the code. One kind is arguable (`STREHL_GPU_LOST`); two declarations could be
a word more exact (`0` for filled sites; an empty room wait is refused).

## What was checked by hand

Besides rows 1997, 2001 and 2003 and the checks above, each helper finding used here was read at its
line: the finest-ring warning (`reviews/gate-windows.md` 80-81) and the per-stack `k` (`gate-windows.md`
142-143); "The guard after rework" in `reviews/p4b.md` at ac05c99cb; the A1 slab table (`restore-short.md`
95-98) and the span table (`reviews/restore-short-2.md` 77-90); the dim bar 0.83 (`matched-fusion.md` 453)
and "where the gate lets it act" (review 480-481); the dust count (`p2-hits.md` 395); the smear report's
relayed yes (README 207) and the review's retake conditions (`reviews/frame-blur.md` 219-222, 305-310);
the D3 hue table and the headless Edge controls (`reviews/screen-rest.md` 145-166, 280-291); the round 3
text in README 1051-1056 and the plan's rows 26, 28, 50 to 52; `integration.md` 2038-2044 at d54de24be.

## What remains unshown

- Not every figure of rows 1996, 2000, 2002 and 2004 to 2011 was re-read by this reviewer; the helper
  readers read them, and the fold checker shows each number is present somewhere in the sources (which
  proves presence, not meaning).
- The corrected rows have not been run through `fold-synthesis.py --verify`, `check-sources.py` or the fold
  checker; the author must rerun all three after applying them, with the fold checker's qualifier bucket
  read again.
- The column-order note and the fact 1820 pointer change existing text; the corpus lint and heading
  checks must be rerun after them.
- No new measurement was made; nothing here re-measures any lane.

Scratch `C:\strehl-scratch\impl\review-fold-scratch\` (main's SYNTHESIS copy, outputs, `struct.py`, the
second worktree) was deleted after reading.

## Appendix: corrected rows

Each block is one line of SYNTHESIS, to replace the row of the same number.

```text
| 1996 | **The default four-shot gate now reads each group's offsets from its own windows first ("windows-first"); the old witness read them too high by a factor that depends on content.** The witness takes green's gradient from the diagonal greens one photosite either side, so a pair shift at detail frequency f reads 2 pi f / sin(2 pi f) of the truth (1.32 at 0.20 cycles a photosite; 1.29 measured on gratings); on real groups it read 1.28 to 1.32 in lane p4a, and in this lane 1.34 to 1.37 on the product stack, B5 and B7 but 1.04 to 1.06 on the butterfly and the ladder. Good groups were refused for that alone (lane p4a: 4 of 52 on the product stack, 3 on the 1 s dense stack), but of the 53 groups that change fate over six stacks only 5 were refused for it; 37 were groups the witness could not measure (16 on B5, 19 on case g) and 9 read as a slip. On two captures of one plan (B5, B6, 1 s), with the restoration and the lateral-colour refinement off on both arms, on lit-texture tiles, windows-first carries 0.484 to 0.535 of the old gate's noise power by ring over 0.05-0.50 cycles/px and 1.019 to 1.085 of its detail amplitude in the three coarser rings, counting only detail that repeats between the two captures (the finest ring's 1.138 rests on almost no shared detail and is not a claim); the three newly assembled groups inspected at native pixels (B5, the worst residual among them) show no doubled edge or colour error. | **Default on since the owner's yes of 2026-12-12**, which accepted a capture's first render 11 to 18 % slower on the CPU fold (4 % slower to 15 % faster on the GPU fold; later renders faster on both), timed on the product stack and case g on the build before the flip; the shipped tip's first-render run is incomplete (8 of 24 renders; product +6 % GPU, +17 % CPU on one repeat). The capture checker journals only the witness, so a capture's first render still pays the windows estimator (open). `STREHL_PIXEL_SHIFT_OFFSETS=witness` restores the old gate. **Rejected on the way:** a first form that borrowed today's restoration plan by running the old path first, a second render (rule 51). The shipped form plans the restoration from member 1 of every group, which the gate cannot move (since candidate 9 with the merged-plane fallback of fact 1998), and keys its three caches on the running binary's hash read through a handle opened at start (rule 52). As shipped, with a seeded store (the product stack's screened fit), B5 and B6 are restored on a stored fit (fact 1997) and read detail 1.07 / 1.18 / 1.35 / 1.80 and noise power 0.60 / 0.58 / 0.49 / 0.63 of the `witness` gate's restored render by ring; with an empty store they are written unrestored (7 usable tiles). The instrument counts a restoration halo as detail, and that the owner sees it so is UNVERIFIED. **A side finding:** the lateral-colour refinement measured on one-shot demosaiced planes, which already copy green, and cancelled most of the profile's red correction (net about -36 ppm on B5 and case g); under windows-first it measures assembled planes, and in camera colour it is better or equal on the 1 s stacks (B5, B6, case g); in output colour it is a wash (case g's red 0.22 px worse at the corner, blue 0.15 px better). | frontier-impl-2026-12-10 (`gate-windows.md` @ 809d464c9; `reviews/gate-windows.md`, six passes @ 634ac8023; `reviews/p4a.md`, second review, finding 4 @ c2dd82664; `README.md` (the owner's yes, the timing table) @ f2069593c). VERIFIED (noise and detail, reproduced by the review; counts, bytes, caches, the flip); MEASURED (the witness on gratings and real groups, timings); DERIVED (the refinement's net correction) |
```

```text
| 1997 | **A short stack (1 to 7 usable restoration tiles) is now restored on a stored, screened fit of the same gear instead of not at all; stacks that pass keep their bytes.** The stored value is a joint fit of the same camera, lens, converter and f-number within 1 000 focus units that passed a screen (grid ends, red over green, effective tiles, signal past the cutoff; the red-over-green and effective-tile thresholds fitted to one subject, ARGUED). The short path is today's restoration at that cutoff with the blend transfer at 1, nothing more (VERIFIED by bytes). The reviews lowered the lane's claims: "a property of the gear" rests on one scene repeated at each focus (VERIFIED from the manifests); the stored value is another stack's joint fit, 5 to 13 % above the DERIVED physical cutoff at 56 360 and 59 800, as today's passing stacks' own values are, and the beetle's seeds at 62 738 are 16 to 26 % above the sweep's value there (a gentler lift; DERIVED); its 1.10 to 1.39 lift over a blind unsharp mask is the noise gate's credit, which any gated lift gets (DERIVED); designed noise rise x6.8 to x6.9 on B5 and B6, over budget at the widest target like today's passing stacks (MEASURED); the dark rim at lamella edges is 1.2 to 1.4 times a passing stack's in count and about 1.5 times as deep (MEASURED), not visible at normal viewing size (ARGUED). In the reviewer's words: about as strong as today's restoration treats stacks that pass; no better founded in the cutoff, better founded in the blend. | **Default on since the owner's yes of the night of 2026-12-11**; `STREHL_RESTORE_STORED_WHEN_SHORT=off` restores the old rule. Rule 51: on the GPU fold the added time (+1.6 s mean) is no more than the restoration's own 1.93 s, to within about a second (MEASURED); the CPU fold's part is ARGUED. Seeds come only from rich f/8 stacks (roughly 13 or more usable tiles of even power), so a gear with no seed (every f/5.6 stack measured so far) is still written unrestored when short, and the log says why. A fit that fails the screen is no longer stored. A short stack's first value is recorded and reused on its later renders and is not updated when a better value arrives; the record lives in the engine's cache: a cache clear resets it, and `strehl session` renders with its own cache. One subject and one lens; the cutoff's physical value waits for the sweep, and "a property of the gear" for a second subject at the same gear and focus. | frontier-impl-2026-12-10 (`restore-gear.md` @ 23deecfbc; `reviews/restore-gear.md`, passes 1 to 5 @ 9088350b9; `README.md` (the owner's yes) @ f2069593c). VERIFIED (bytes, code, one scene); DERIVED (cutoff margins, gate credit); MEASURED (designed rise, rim, timing); ARGUED (screen thresholds, fit for a default, the rim not visible, CPU timing) |
```

```text
| 1999 | **A short stack comes out unrestored for want of span, or for glints, not for want of planes: the span in through-focus widths decides.** The engine's focus-peak test counts frames (`axial-colour.rs` `peak`) and needs each curve to rise well above its own floor within the stack, so contrast falls with the span. Evidence by span: every case that failed spanned 8 widths or less (a 6.3-width beetle slab, which planned 79 and 19 tiles and was restored at 0.2 and 0.4 of its width, but only 4 at 0.6; a 7.2-width weevil window, where 23 of 28 areas were near clipping; an 8.0-width golden beetle window, unrestored even at the whole's step), every case at 10 or more held, and the owner's four whole stacks span 37 to 68 widths and keep the restoration at every second plane (15 to 117 usable tiles). A span of 8 widths or less does not always fail: the slab restores at a fine enough step. The tile counts are MEASURED; the threshold is ARGUED from eight cases, two of which failed for glints as much as for span. | A skipped restoration now says why in plain words (`STREHL_RESTORE_SAY_WHY`, on; no pixel changes). **Refused:** a stand-in that reads unscreened stored fits for short stacks. It reproduces the long path, but a planted wrong record is used without a word to the owner, the log saying only "not screened" (MEASURED), so it stays off and documented unsafe (`STREHL_RESTORE_SHORT_STAND_IN`). The review's better cure is to re-measure the source stack of the old f/5.6 fit so that it carries a screen; that writes the owner's store (the owner's decision), may not pass the screen (its joint fit sat 0.004 under the ceiling), and would serve short f/5.6 stacks only within 1 000 units of its focus 22 667, so not the weevil window at 25 357 (the lane's, ARGUED). `STREHL_DEPTH_PEAK_FOCUS` (the peak test in focus distance) stays in, off, as the vehicle for a different cure, of the cutoff fit's fall with the step (reference frames chosen in focus distance), and comes out if that cure is not taken up; on its own it restores a coarse slab harder than its whole (the beetle at step 27: own fit 0.408 against 0.476, MEASURED by the lane). A planner's guard is the span: fact 2011. The lane's statement that the build of 2026-12-09 restores none of its four short cases either (not a regression) was not re-checked by the review. | frontier-impl-2026-12-10 (`restore-short.md` @ 4b25d1d6e; `reviews/restore-short.md` and `reviews/restore-short-2.md` @ 4b25d1d6e). MEASURED (tiles, the planted record); ARGUED (the span threshold, eight cases; the cure's reach, the lane's section 9); the 2026-12-09 comparison the lane's, not re-checked |
```

```text
| 2000 | **The exact four-shot assembly is right and stays off: the restoration, not the assembly, makes it read softer.** Measured against the default of 2026-12-11, the witness gate before windows-first: with the restoration off, `exact` carries as much detail that repeats between captures (B5, B6) as the default, or more, in green and blue, and far less that does not repeat; flat-tile noise 0.58 to 0.86 of the default's on stack D and 0.4 to 0.7 on the dense stack (VERIFIED); on the 2 s product stack about level in green and 5 to 9 % more in red and blue (the lane's, not re-run by the review). Its lower red at 0.15-0.25 cycles/px is the default filling red from green: on a planted truth the exact kernel returns red's power within 0.2 %, and the default's first-order compensation gives 1.12 to 1.15 of it (MEASURED). With the restoration on, `exact` reads 0.70 to 0.96 of the default's detail on D, because the restoration fits its cutoff on every render and gates its lift on one frame's modelled noise, so it lifts a quieter master less; B5 under `exact` planned 7 tiles against that default's 8 and was not restored (VERIFIED as a reading; the mechanism ARGUED). | `STREHL_PIXEL_SHIFT_ASSEMBLY=exact` stays off; it cannot be a default before three restoration changes, in the review's order: the gate keyed on the master's own noise, the cutoff fitted once per gear, and the tile rule falling back to a stored fit (the last is now fact 1997). Against the windows-first default, the screen of 2026-12-14 found it measurable and not visible (fine-band power 0.89 to 1.03 of the default's, p5 to p95, on two moved stacks; the eye ARGUED), and on a stack whose members moved it still rebuilt 9 of 16 groups: it is not the cure for a moving stand. Its guard, which replaces the witness's local test, was reworked after the review found it diluted: it now judges only tiles with detail and falls back on a cluster of 4 such tiles, on over 10 % of them (at least four), or on any one when the subject has fewer than four. On plants it catches 0.1 photosite on subjects as detailed as the product stacks' but only 0.5 to 1.0 at half that contrast, and a soft-edged leg moved 0.3 slips (a faint echo, ARGUED not visible); still groups from five stacks at ISO 100, 1 to 3.2 s raise no false alarm bar B6 plane 7, a real difference between its shots (MEASURED; VERIFIED by the review, one fix made). Of the moved stack's 12 groups not assembled exactly, 5 fell back by the guard and 7 for a member the windows could not place (MEASURED from the log). | frontier-impl-2026-12-10 (`p4b.md` @ 121e9313a; `reviews/p4b.md`, bar 6 and "The guard after rework" @ ac05c99cb; `reviews/screen-rest.md`, "P4" @ 4871f2353). VERIFIED (noise, bytes, the guard's rework); MEASURED (plant, moved members, guard plants); ARGUED (mechanism) |
```

```text
| 2001 | **C1 ("expose by capture time") as built is a stillness guard: on every survey tried it keeps today's exposure, or shortens it on measured motion, and never lengthens it.** Today's base is already the survey's full exposure at the camera's ISO (`base_s = t_long * 0.8 / body_top`, uncapped; the 1.3 s limit caps only the calibration's long test frames; only "Body first" holds the base under it for stillness), and the full exposure is every candidate's ceiling (VERIFIED by reading; MEASURED by the reviewer with a temporary test on CLI-shaped surveys at full exposures of 0.3, 1, 2, 5 and 10 s and one recorded survey at ISO 100, a still stand, each admitting one candidate, today's). At about equal capture time on the scarab, 3.2 s at step 20 against 1 s at step 9 on candidate 7, without rungs, detail is level (0.99 to 1.01) and the noise power on noise-dominated tiles about 0.70 of the 1 s arm's (0.68 to 0.71 in B2 and B3): the light's share. The plan's "a third" (0.32 to 0.36) was the old gate folding 7 and 10 groups of the 1 s captures as one shot; re-rendered with `witness` the pair reads 0.32 / 0.37 again (MEASURED). | `plan.exposure` stays off. With rungs every second plane at truly equal time the gain is about 0.82 to 0.88 (DERIVED from measured times). The long arm's glint loss is in the data, not in the desktop's picture. On night 5's beetle the lane's 0.52 to 0.59 was one estimator's reading; two others read 0.76 to 0.80; as installed the extra light went into sharper fine detail, not lower noise, and at the owner's Web size the arms could not be told apart; a subject with broad specular areas and no stored fit can lose its restoration at a longer base, which rungs do not give back. A planner change that may choose a base past the full exposure (never for subjects whose clipping covers areas) was reviewed fit to merge behind the switch, not fit for the owner to switch on, and is parked on `impl/expose-long`, not on main: the owner's stacks already sit at or just past the survey's full exposure (ISO 100, bases of 0.4 to 2.5 s), so it would almost never act. **Open, not built:** the calibration inherits the camera's ISO; a survey left at ISO 800 planned three stops fewer photons than ISO 100 would, and the guard does not lengthen such a base back. | frontier-impl-2026-12-10 (`reviews/rework-c6-c1.md`, S1 @ 2212fef81; `expose-long.md` and `reviews/expose-long.md` @ b3d76ea8c). VERIFIED (code read); MEASURED (surveys, the pair, the old gate's re-render); DERIVED (equal time with rungs) |
```

```text
| 2002 | **Matched fusion (F2, with F1's depth product) gets no engine work now: on a repaired planted-truth harness even a perfect estimator gains less than planned, and no estimator that reads its weights from energies beats the election where the noise-limit gate lets it act.** The plan's "about half the election's sensor-noise power above 0.30 cycles/px" came from best-case tiles and split scores that favour averaging. On the repaired plant the oracle removes about a third of the election's B3 noise power at matched transfer (0.641) and about 30 % of its B3 error against the scene (0.701, flat butterfly row) (MEASURED by the review; the lane's tables, its 0.70 among them, reproduced exactly). The full arm F-A reads B3 error over the election 0.953 (flat), 1.336 (rough), 3.107 (unequal planes) and 1.091 (dim) against bars of 0.85 (0.83 dim), and an independent Python estimator fails the same rows; the only row where an energy-read estimate beat the election (the Python one, 0.631 on bright flat texture) is where the gate keeps the election (ARGUED from two implementations, one plant, one seed). With the depth known or the plane variances given a matched filter reaches 0.599 (rough) and 0.635 (unequal). The plant has no member mismatch, glints, second layers or occlusion; how much of a real subject its regions stand for is not known. The first harness rewarded shrinkage (a 0.5 px blur of the election read 0.48 in B3) and was rebuilt before any verdict. | **Refused for now.** Later only in its depth-guided form (F-B), after F1's depth product and the planes' variance scales exist, and only after a measurement shows that a real subject holds enough noise-limited fine detail. Do not tune F-A further. The cheap arm A8 is dropped (no gain per ring). Criterion 0b is dropped as a gate. P1 (one level per plane, `STREHL_PLANE_LEVEL`) changes no byte when off and gives the same master on the GPU and CPU folds when on, on the product stack (VERIFIED); its control A1 fails with `wander` as specified, a fault of the specification (MEASURED by the lane; ARGUED, the review agrees); not merged. The lane's round 3 came after the review's last pass and is not folded (UNVERIFIED, not reviewed): F-A's own noise unit for lifted planes, the injected variance carried through a white-noise model of the gather, reads the typical real lifted coefficient at about half its noise, cause not separated; and given the true depth the engine's per-level form of the arm stays far from the oracle and is biased with no noise, so the lane would prototype F-B per frequency before building it. | frontier-impl-2026-12-10 (`matched-fusion.md` @ 48fe6bc65; `reviews/matched-fusion.md`, both passes @ ce79cf662). MEASURED on a plant (VERIFIED by reproduction); P1 VERIFIED; round 3 not reviewed, not folded |
```

```text
| 2003 | **On this rig, while the house's furnace runs, its heating smears every frame; after it stops the frames return to still at a time that varied by subject and by stop: the beetle's from 10 to 12 minutes, the scarab's only at 11.3 to 12.3 minutes after one stop and not by 14 minutes after another. A 13-minute settle proposed from night 6 was overturned by its review.** Night 4, the beetle: with the furnace running, 128 of 128 frames in two forced runs lost most of their detail along one axis (Qa 0.37 to 0.40 against still frames; bright points smeared at least about 7 photosites, along about 87 degrees; the 72 degrees first published was a fit artefact); the review re-measured from the kept RAWs the running block that survives (96 frames of F-on 2). After the stops the beetle was soft at 8.5 and 9.7 minutes and still from 10.3 and 11.5 (two series and one point, from the lane's stored rows, the frames deleted); with the furnace held off, the PC's load and the lamp on for 1 h 24 min did not smear (MEASURED). The minutes are counted from the hold going on, not from the blower stopping. The scarab's losses are shallow (2 to 4 %), and whether they are motion or drift is not shown; night 6's boundary coincides with the lamp's first minutes; a long run on a cold morning was never tested. Not shown: burner, blower or moving air; stand or pinned specimen (no rigid target was shot); 79 of 824 frames were mildly soft with the furnace idle over 12 minutes, cause unknown. The soft window ends abruptly, like a machine stopping (ARGUED from MEASURED). | **For the product:** a hold is optional and defined per rig, with a settle, a cap and a release on every path; its settle is set by the rig's owner from measurements on that rig. The right rule is "after the machine stops", which nothing in the product can see today (the heating's control reports the call, not the blower). **For this rig:** the owner's heating hold settles 900 s (15 minutes) since 2026-12-13, on the owner's yes, and stays so (ARGUED): it is the wait the reviews would defend, "and longer while unproven", not a wait shown sufficient. It leaves 2.7 minutes over the latest return seen (12.3, the scarab) against 0.7 for 13 minutes; the scarab not back by 14 on night 2 and the untested cold-morning run lie inside that doubt. Night 5's Start, after a 15-minute settle, was soft in its first members for a few seconds, a ring-down whose cause is unverified, not the furnace's tail. A hold kept standing between a session's stacks pays the settle once: supported by the records (night 5's stand held through ten arms, every report silent), not yet shown over three product stacks or against the 90-minute cap; built since on a branch, reviewed "fit after named changes", not on main. One stand, one house; not a product constant. | frontier-impl-2026-12-10 (`rig-night4.md` @ 23deecfbc; `reviews/frame-blur.md`, sixth and tenth passes @ 4b25d1d6e; `night6-analysis.md` @ dbae2475b; `reviews/night6-analysis.md` @ 4c67b7eab; `README.md` (the 900 s settle, the session hold) @ f2069593c). MEASURED on one rig (the running smear re-measured from RAWs; the beetle's return from stored rows); the window's shape ARGUED from MEASURED; the settle ARGUED; a rig policy, not a product constant |
```

```text
| 2004 | **On this rig a household fan, on during the earlier rig nights, shows no sign of shaking the stand.** Read at each area's own best focus across three nights, the fan-off night is within 0.5 % of the two fan-on nights on detail along y against x and within 1.5 % on overall detail, and the two fan-on nights differ from each other as much. A planted smear about the size of the heating's after-stop smear (kernel a 0.02) would have shown; a smear smaller than about a 0.01 to 0.02 along one axis, a smear along x, or an isotropic loss under about 1.5 % cannot be ruled out, and the nights' lamp, focus and temperature were not held equal (MEASURED / ARGUED by the review; the analysis had said only that the data cannot tell). The capture checker's in-group measures cannot see a steady smear alike in every frame, so its silence says nothing about the fan. | No product item. Leave the fan off on capture nights; a same-night test (ABBA blocks, the lamp warm, about 35 minutes) only if the owner wants it on. The lamp's first minutes coincide with softer frames twice, cause not shown: night 6's first two blocks, also inside the heating's after-stop window, lost 2 to 5 % of detail in every direction beyond their smear along y, and night 5's A1 read 1.4 % low on overall detail. Rig day 7's first look at that question (by day, on the checker's in-group scores only: the cold lamp not softer, but the day's still block itself softer than night 6's) is UNVERIFIED and not reviewed, and is not folded. | frontier-impl-2026-12-10 (`night6-analysis.md` @ dbae2475b; `reviews/night6-analysis.md`, section 4 @ 4c67b7eab). MEASURED / ARGUED on one rig; rig day 7 (`rig-day7.md`) not reviewed, not folded |
```

```text
| 2005 | **On a stand that shakes through a whole stack, retaking or leaving out smeared frames does not cure it; the "Moved while shooting" check stays a report.** On three beetle stacks from one shaking night (night 3), 358 of 392 frames were softer along y than a still stack on an absolute measure; the in-group detector (each member against its group) finds the members smeared worse than their partners, with recall 0.44 against the absolute measure, and cannot see a smear alike in every member. Leaving flagged members out recovers 14 to 36 % of the loss in detail along y against x at 1.1 to 2.2 times the noise power, because the group is rebuilt from three members (random members left out move it by -16 to +23 %); keeping the better of two whole captured groups at every plane, standing in for a retake on the same stand, recovers 0.10 / 0.03 of the loss in B2 / B3, the same as a random pick (MEASURED); that a retake gains little on such a stand is ARGUED from these. Out of sample the detector false-flags up to about 12 per thousand members. | **Refused for now:** retakes and leaving frames out on a smear verdict, until a rig session shows that a retake on the stand comes back better. Shown only for a stand that smears every group; a smear of single members in an otherwise still stack (night 5's Start, the owner's capture of 2026-11-29) was not tested as a retake case. The cure is a still stand (fact 2003). The report, stated per stack, is on by default for stacks of 16 judged planes or more since candidate 11 (`STREHL_FOLLOW_SMEAR`; 8 to 15 planes only with `on`); its silence does not show a still stand, and the absolute check the review asked for is not built. Rule 51: +0.011 to +0.013 s a plane on the capture checker, no measurable change in a render on either fold (MEASURED; the rules met, ARGUED from VERIFIED). The owner's yes to the default, accepting about 0.012 s a plane, is relayed by the root and no record holds his words; the review also asked that the cheaper ranking (which changes the flags) and the render's reads of the checker's journal and the capture's records be put to him, and no record shows that they were. | frontier-impl-2026-12-10 (`frame-blur.md` @ 1e5ce2ab6; `reviews/frame-blur.md`, first, tenth and twelfth passes @ 4b25d1d6e; `README.md` (candidate 11; the owner's yes) @ f2069593c). MEASURED; the retake verdict ARGUED from MEASURED; rules 51 and 53 to 55 ARGUED from VERIFIED; the owner's acceptance UNVERIFIED as a record |
```

```text
| 2007 | **F4 (hairs drawn over the detail behind them) is not built, and P2 (single-frame photosite hits and ground islands) and F3 (red and blue at their own focus) are parked off on their branches: each was measurable, and the root (for F4 the architect) judged what it gives at native scale too small to spend a review and rule 51 timings on today. None of these records was independently reviewed: every figure here is UNVERIFIED, and every visibility judgement is the lane's or the root's eye, not the owner's.** F4: over about 16 px where a moth hair crosses a tuft (one exhibit) the master follows the hair's plane at 0.51 to 0.64 correlation, against 0.9 or more elsewhere; it shows at 3x with a gain of 4 and was not seen at 1x, while the prototype's own faults (dark specks, blotches at glints, notches along edges) were seen at 1x (the lane's eye, ARGUED). P2: ground specks 11 to 7 on the scarab and 6 to 4 on two others; of the specks left, 4 of the scarab's 7 were traced to dust on the backdrop and the rest are untraced, and the visible dots beside the subject sit among bristles, where a rule loose enough to clear them would take real detail (the lane's reading). F3: red +15 % / +22 % in B1 / B2 at the fold on a neutral target at closest focus (M1) and +4.5 % in B1 after the finish on the scarab, with three acceptance lines failing (false colour on M1 down 15 % against 20 % asked; the weevil's refinement residual up 0.06 px against 0.03 allowed; tiles on the scarab's rim and setae losing up to 22 % of B1). | F4: reopen only if the owner points at a broken hair; crops `owner-1` and `owner-4` were sent for the owner's last word on "not visible", and no answer is recorded; an engine version needs F1, which is stopped (fact 2002). P2 (`STREHL_SITE_HITS`, `STREHL_GROUND_ISLANDS`) and F3 (`STREHL_COLOUR_FOCUS`) are off and not merged; picking either up needs an independent review and rule 51 timings first. No looser automatic island rule (the root's decision): dust is for the blower before a capture or a by-hand tool; whether the dots beside the subject are dust or bristles is the owner's open question. P2, F3 and F4 are among the cases behind engineering rule 57 (show it at native scale in a finished picture before building it into the engine). | frontier-impl-2026-12-10 (`f4-proto.md`, `p2-hits.md`, `f3-focus.md` @ 23deecfbc; none reviewed). UNVERIFIED, not reviewed |
```

```text
| 2008 | **R3 (a restoration target from the aperture's own transfer, so that the Detail control's safe and crisp differ) was built behind a switch and parked by the owner: shown two native crops (beetle n1: R3 safe, R3 crisp, today; the product stack's glints: today, R3 safe, R3 crisp), the owner answered "i prefer today's in both crops."** With it, safe and crisp write different files on the three stacks rendered (product stack: safe g 0.82, crisp g 0.67; today both are the Gaussian 0.70 px, whose designed rise of x5.27 is over both budgets, 1.7 and 3.3); at safe the lane reads R3 visibly softer on fine texture (0.71 to 0.80 of today's amplitude at 0.15-0.35 cycles/px) with less grain. On the shipped path the Detail control writes one file at safe and at crisp wherever today's 0.70 px target already exceeds both budgets: the three f/8 close-focus stacks rendered read x3.35 to x5.57, and the product's safe and crisp masters hash equal. The record was not independently reviewed: the figures are UNVERIFIED; the owner's words are recorded there. | Today's restoration strength stays. `STREHL_RESTORE_TARGET=aperture` stays off on `impl/restore-gear`, not merged. Open design point, not a task (ARGUED, nothing built): Detail with today's strength as its strongest step and softer steps below it. | frontier-impl-2026-12-10 (`restore-gear.md`, "R11" @ 23deecfbc; not reviewed). The owner's decision as recorded; figures UNVERIFIED, not reviewed |
```

```text
| 2009 | **D4 is built as Relief, an option in Develop and never a default; D3 (the hue held through the finish) is not built.** The owner, 2026-12-15: "I would make it an option in Develop. it's a tradeoff. but yes, my feedback still stands, but some other parts I do like. hence the optionality." Relief is one control, off by default and set per photograph; its value lives in `<name>.strehl-relief.json`, never in a recipe or a preset (rule 56). Off, or at 0, every export equals the previous candidate's byte for byte bar the export time (VERIFIED by the review: through the desktops on its first build, and on the shipped code with the export tool, 13 of 13 files; MEASURED again through candidate 15's packaged desktop, 15 of 15). At 1.00 it gives the approved look on the scarab and, after the hold over the brightest quarter, on the harlequin; the ground keyed to black stays code 0 at full size, but a visible ground that no key blacks is lifted (the row warns); the cost is in the darkest body tones, where the weevil's black scale band turns to blue-grey grain (fine noise in the darkest fifth 1.75 to 3.18 codes rms; MEASURED by the review), shown at 100 % and at the Web size in the review's owner crops. | The refusal of a body lift as a default stands (Q47, `experiments/q47-body-tone-2026-11-28/`): Relief is an option only. Rule 51 applies, since Relief is in the installed desktop: with it on, frames stay at the base's and opening takes about 1.5 s longer (MEASURED / DERIVED by the review); the fit view follows another slider about 30 times a second against about 55, judged acceptable for an option (ARGUED by the review), and an export takes 2.1 to 2.9 s and 0.8 to 1.4 GB more (the lane's cells, not re-measured); owed: the view's rate while Relief itself is dragged and Develop's peak memory against off; no owner acceptance of the overhead is recorded. **D3:** the screen's first D3 pictures were a wrong proxy (they took the master's hue, stripping the owner's recipe, and clipped negative channels); at the specification's stage D3 is a small change of lightness and chroma in golds (median hue -0.5 degrees on the harlequin, +4.1 on the scarab, +6.2 on the moth), visible side by side on the harlequin's highlights but not one that shows plainly (MEASURED / DERIVED on proxies). The owner keeps today's hue, asked with the review's specification-stage pair: relayed by the root; no record holds the owner's words (UNVERIFIED as a record). | frontier-impl-2026-12-10 (`relief.md` and `reviews/relief.md`, three rounds, and `integration.md`, "Candidate 15" @ d54de24be; `README.md` (the owner's words, from `briefs/relief.md`; "Decided on 2026-12-15", item 4) @ f2069593c; `reviews/screen-rest.md`, section 5 @ 4871f2353). VERIFIED (off); MEASURED (the trade); speed and memory partly the lane's; D3's owner decision UNVERIFIED as a record |
```

```text
| 2010 | **D6, one Web file for SDR and HDR screens (an SDR AVIF base with an ISO 21496-1 gain map), is built and off.** The defect is real: in headless Edge 159, composited for an SDR screen, an HDR file written as the owner's Web preset writes it shows 0.51 to 0.53 of the SDR rendition's light on native crops of the moth and the scarab, and nearly the same picture where the peak stays near 203 nits (MEASURED). It reaches people sent the Web file or the original; the site's SDR visitors get the gallery's own tone map instead (0.82 to 0.85 of the light, 16 to 27 % less chroma; MEASURED by the review). As built (offsets 1/64, the ground 6 stops down, gamma 1): the base equals the SDR export to 0 codes; headless Edge 159 applies the map (an HDR screen not shown); through the lane's export example at the Web size the file is 22, 59 and 67 % larger than today's HDR file on three pictures (through the desktop, harlequin +57 % and moth +63 %, DERIVED from the unreviewed timing record's sizes). HDR side against the HDR rendition, decoded by libavif at full headroom, deltaE ITP median: from 1 to 203 nits 0.77 to 0.89 against today's 0.81 to 0.83; above 203 nits 0.59 to 0.64 against 0.75 to 0.77; under 1 nit 1.43 to 3.54 against 0.67 to 0.76, blotches and crushed patches near the black level rather than grain (MEASURED by the review). Only Chromium browsers are shown to apply an AVIF map (Safari 26 on secondary sources). No cheap cure closes the shadow gap; a closed loop on the encoder's own reconstruction is estimated at +78 to +111 % in size against today's HDR Web file (DERIVED, a stand-in on the harlequin and the moth). A malformed map payload makes libavif and Edge refuse the whole image, so the writer has no margin. | Off behind `STREHL_GAIN_MAP`; the desktop offers "Both in one file" only with the switch on. The marks live in side files, so older builds read the strict formats unchanged (rule 56; round trip VERIFIED). **To ship:** the open loop waits on the owner's look at the shadows on an HDR screen; the closed loop only if the owner sees the defect. **Not reviewed (UNVERIFIED):** the rule 51 export timing on the candidate 14 package: one "Both" file 1.57 to 1.81 times one SDR export's wall time, 12 to 25 % quicker than the SDR and HDR files written separately (DERIVED from separate runs), full-size private peak 6.27 to 6.53 GB against 4.54 to 4.74 GB. | frontier-impl-2026-12-10 (`d6-gainmap.md` @ 4b25d1d6e; `reviews/d6-gainmap.md`, four reads @ 4b25d1d6e; `reviews/screen-rest.md`, second pass @ 4871f2353; `d6-gainmap-timing.md` @ bf90e6bf6, not reviewed). MEASURED / VERIFIED; closed loop DERIVED; timing and desktop sizes UNVERIFIED, not reviewed |
```

```text
| 2011 | **The measured step (C2) is built off behind `plan.step`: 0.6 of the finest band's coherent width W, held so that a sharp surface stays over 30 % of its peak for 5 frames on a curve of `W / sqrt 2` (at most 0.559 W), and offered only when Start to End spans at least 20 widths, the travel past each end of the subject is at least 3 steps and 1.5 widths, and the plan saves at least 10 % of the capture time.** On the owner's four recent stacks (W 18.2 to 21.1 lens units, read from the stacks themselves) every second plane holds on rung-free windows with no visible loss at native size; every third plane is a small real loss outside the 0.3 to 1.1 % spread (the lane's "within the null" overturned); every sixth is first visible, at 2x; every second plane raises the noise power in defocused areas 1.6 to 2.0 times, under half a level rms in the product's display and not visible (MEASURED; what the eye sees ARGUED). That is the opposite direction to fact 1820 (a deeper stack made flat fields 17 % noisier), measured on a merge older than fact 1983's ensemble gate, which blends toward the mean where every test reads noise; consistent with that gate (ARGUED), fact 1820's own protocol not re-run. With highlight groups every second plane of the halved plan the scarab keeps 0.975 of the whole's mid-band detail at full depth (0.993 without the groups), and a clipped glint's green fringe turns crenellated at native size; in a 41-plane window, restoration off, groups on every plane bring the glint tiles back to 0.994 against 0.978, a cure not shown at full depth (MEASURED by the review). At every second plane the golden beetle is restored on its own fit (0.740, which the screen refuses) in place of the stored 0.876, yet its fine-band power stays within 1 to 8 % of the whole's (MEASURED by the second restore-short review). The planner plans the butterfly unchanged (it would save nothing), the scarab at step 10, the golden beetle and the weevil at 11, saving 18, 24 and 36 % of capture time with highlight groups on every plane where the stack has them (the weevil has none), before any widening of the calibration's bounds for travel, unknown because the readouts were deleted (DERIVED from the journals). | Off. Not behind the switch: the desktop's capture minutes now price a highlight group at 4.1 s, not 6.0, and count every rung of a ladder (on, no switch; estimates only). **Overturned on the way:** a margin of 0.7 of the width (no room after rounding); the review's own "6 or 7 frames at 0.6 W" and "a ring model about twice too narrow", withdrawn once the engine's curve was measured narrower than the estimator's tile fits; and earlier savings (the lane's 1, 14 and 29 %, the review's 12, 23 and 34 %), priced on a timing model that overcounted a highlight group. **Owed before it is offered:** one rig night on one of the owner's usual subjects over its whole depth, at today's step and at the planner's, showing that the coarser stack restores, cannot be told from today's at 100 % on its glints and finest hairs, and takes the shorter time. The span guard is fact 1999's finding. Not an amendment of fact 1159 (M84b, DERIVED and conditional on the circle of confusion), which judged a bracket's step against a thin-lens depth of field; this row judges the owner's rig stacks by the finished picture, a different criterion on different captures. | frontier-impl-2026-12-10 (`step-thin.md` and `reviews/step-thin.md`, final delta read @ 4b25d1d6e; `reviews/restore-short-2.md` @ 4b25d1d6e, sections 1 to 3). MEASURED (planes, glint tiles, the golden fit); DERIVED (plans, savings); ARGUED (the 20-width guard, visibility, the link to fact 1983) |
```

Optional scope note for fact 2006 (the row stands): after "Glints at 0 leaves 58 % of them flat and grades
the rest while the rest of the subject moves 0.4 codes" add "(the scarab's glint field at full size, the
owner's recipe; not measured at the Web size)", and after "transfer" add "through the product on a
sinusoid". Optional for fact 1998: "Default on (candidates 9 and 10)" may read "Default on since candidate
9".

## Applied (re-read at c1e4bd6cb)

The author's round 2 (4b935279b), the catalog (488baad22) and the ledger row (c1e4bd6cb), read by diff
against 8bec745ba and against main 090b3d295. **Fit to land on main.** Nothing blocks.

- **SYNTHESIS.** 14 rows equal this review's appendix word for word; 1998 and 2006 differ from the first
  fold only by the optional notes; fact 1820 gains only the pointer, word for word; the numbering note
  gains only the column-order paragraph. No other line moved, against 8bec745ba or against main.
- **The two departures.** Both are weaker than this review's text, never stronger, so both may stand.
  The author's reasons are only half right. In 2002, "white noise through the Catmull-Rom pull at four
  phases" is in the record (`matched-fusion.md`, "The noise unit"), so the phrase was a paraphrase of
  it; "F-A's own noise unit for lifted planes, built on the injected model" says less, and is true. In
  2007, "dust on the backdrop" is in `p2-hits.md` (line 77); "traced to dust" says less.
- **`STREHL_GPU_ROOM_WAIT`.** The author is right and this review was loose. `room_wait()` errs,
  `room_refusal()` returns the error, and `try_gpu()` refuses the GPU: under `auto` the fold runs on the
  CPU; under `STREHL_GPU_FOLD=on` it stops (`merge_cmd.rs`, `try_gpu` and its caller). The new
  declaration says exactly that. The other check-defaults edits are this review's four points.
- **`against-review.py`** compares what it says. A planted 0.535 -> 0.536 in fact 1996 and a planted
  step 10 -> 11 in fact 2011, each in a scratch copy, were both reported as differences. It is a report,
  not a gate: it exits 0 on a difference, as its docstring says.
- **Other documents.** The plan's rows 10, 26, 28, 50, 51 and 52, the fold specification's line 851, the
  README's places, the audit's lines 80 and 84 and the mark in `night6-analysis.md` carry this review's
  texts; row 28 carries the author's one change ("whether the injected model or the unit built on it is
  at fault"), which is no stronger. The audit also gains a dated note and a switch-count table.
- **`check-sources.py`** now compares cited files with the base c54f5895f, not HEAD, and takes each
  citation's files from the text since the previous "@ sha". That is right (a later correction on main to
  a cited file must not move what was read) and checks more files, not fewer. Its red control still
  fires: an older revision and a lane commit fail, the right one passes (`commission-sources.py`, exit 0).

Rerun here: `check-sources.py` 0 (49 of 49); `fold-synthesis.py --verify` 0; `fold_check.py
--commission` 0 (5 of 5); `corpus_lint.py` 1, the same 16 old violations (S1=7, S3=2, S6=7);
`research.py catalog --check` 0.
