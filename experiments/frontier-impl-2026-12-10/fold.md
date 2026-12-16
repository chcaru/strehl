# The fold of the frontier implementation into the decision record (2026-12-15)

Lane `impl/fold1`, from main c54f5895f; ledger row `frontier-impl-fold-2026-12-15`. Scope: the
decisions listed in [documentation-audit.md](documentation-audit.md), section 2. Procedure:
[the research workflow](../../docs/agents/research-workflow.md), "Fold into SYNTHESIS". Documents
only: no code, build, RAW work or rig.

What went in: sixteen rows of `docs/research/SYNTHESIS.md` section 4, **facts 1996 to 2011**, after
fact 1995 (the end of the table; lines 2554 to 2569 at this fold). No existing row, discipline or
question was changed. Nothing in sections 5 or 10, the numbering note or section 4.1 was edited.

Files of the fold: [fold-synthesis.py](fold-synthesis.py) (the rows, the collision, content and pipe
checks, the insertion, and `--verify`), [check-sources.py](check-sources.py) (the source column) and
[fold/](fold/) (the helper checks and every output quoted below, in `fold/results/`).

## What went in

Each line: the fact, what it carries, its label as the review gives it, and the record and review it
rests on. Revisions are the commit on main that carries the file as read (the last first-parent
commit to change it before c54f5895f); paths are relative to this folder.

| Fact | Decision | Label | Record @ main commit; review @ main commit |
| --- | --- | --- | --- |
| 1996 | The four-shot gate reads each group's own windows first; default on; the witness's content-dependent over-read (2 pi f / sin 2 pi f); B5 and B6 as shipped | MEASURED, VERIFIED, DERIVED | `gate-windows.md` @ 809d464c9; `reviews/gate-windows.md` (six passes) @ 634ac8023, `reviews/p4a.md` finding 4 @ c2dd82664; owner's yes in `README.md` @ f2069593c |
| 1997 | Short stacks restored on a stored, screened fit; default on; the reviews' lowered claims | VERIFIED, DERIVED, MEASURED, ARGUED | `restore-gear.md` @ 23deecfbc; `reviews/restore-gear.md` passes 1 to 4 @ 9088350b9; owner's yes in `README.md` |
| 1998 | The restoration's member-1 fallback; default on; the no-rung class it also changes | MEASURED, VERIFIED, ARGUED | `restore-plan.md` @ edbbf5f41; `reviews/restore-plan.md` @ 0c7610aa3 |
| 1999 | The span in widths decides a short stack's restoration; the plain line on; the stand-in refused | MEASURED, ARGUED | `restore-short.md` @ 4b25d1d6e; `reviews/restore-short.md`, `reviews/restore-short-2.md` @ 4b25d1d6e |
| 2000 | The exact assembly is right and stays off; the restoration decides per arm | VERIFIED, MEASURED, ARGUED | `p4b.md` @ 121e9313a; `reviews/p4b.md` bar 6 @ ac05c99cb; `reviews/screen-rest.md` "P4" @ 4871f2353 |
| 2001 | C1 as built is a stillness guard; at equal capture time the gain is the light's (about 0.70); the planner change parked | VERIFIED, MEASURED, DERIVED | `expose-long.md` @ b3d76ea8c; `reviews/rework-c6-c1.md` S1 @ 2212fef81, `reviews/expose-long.md` @ b3d76ea8c |
| 2002 | Matched fusion (F1, F2) refused for now; A8 and criterion 0b dropped; P1 works | MEASURED (plant), VERIFIED | `matched-fusion.md` @ 48fe6bc65; `reviews/matched-fusion.md` @ ce79cf662 |
| 2003 | The heating smears every frame while it runs; still again 10 to 12 minutes after; 13 minutes overturned, 900 s kept; the product rule written generically | MEASURED on one rig; settle ARGUED | `rig-night4.md` @ 23deecfbc, `night6-analysis.md` @ dbae2475b; `reviews/frame-blur.md` sixth pass @ 4b25d1d6e, `reviews/night6-analysis.md` @ 4c67b7eab |
| 2004 | The household fan: no sign it shakes the stand; bounds stated | MEASURED / ARGUED on one rig | `night6-analysis.md`; `reviews/night6-analysis.md` section 4 |
| 2005 | Retakes and leaving smeared frames out refused; the report stays a report, on from 16 planes | MEASURED; rules ARGUED from VERIFIED | `frame-blur.md` @ 1e5ce2ab6; `reviews/frame-blur.md` passes 1, 10, 12 @ 4b25d1d6e; candidate 11 in `README.md` |
| 2006 | D5 stopped; the plan's luminance loss did not exist; D2 not built | MEASURED, VERIFIED | `finish-export.md` @ 23deecfbc; `reviews/finish-export.md` @ 23deecfbc |
| 2007 | F4 not built; P2 and F3 parked | **UNVERIFIED, not reviewed** | `f4-proto.md`, `p2-hits.md`, `f3-focus.md` @ 23deecfbc; no review |
| 2008 | R3 parked on the owner's words | owner's decision as recorded; figures **UNVERIFIED, not reviewed** | `restore-gear.md` "R11" @ 23deecfbc; no review |
| 2009 | D4 built as Relief, an option, never a default; D3 not built | VERIFIED, MEASURED; D3's owner decision UNVERIFIED as a record | `relief.md`, `reviews/relief.md` @ d54de24be; owner's words in `README.md` (from `briefs/relief.md`); `reviews/screen-rest.md` section 5 |
| 2010 | D6, the gain-map AVIF, built and off; what the open loop waits on; the export timing | MEASURED, VERIFIED, DERIVED; timing **UNVERIFIED, not reviewed** | `d6-gainmap.md` @ 4b25d1d6e, `d6-gainmap-timing.md` @ bf90e6bf6; `reviews/d6-gainmap.md` @ 4b25d1d6e, `reviews/screen-rest.md` second pass |
| 2011 | The measured step at 0.6 W with five frames on `W / sqrt 2` and a 20-width span; its costs (glint tiles, defocused noise); off; one rig night owed | MEASURED, DERIVED, ARGUED | `step-thin.md` @ 4b25d1d6e; `reviews/step-thin.md` final read, `reviews/restore-short-2.md` @ 4b25d1d6e |

Engineering rules 56 and 57 are cited in facts 2006, 2007, 2009 and 2010, not restated: they are
already in [the engineering ledger](../../docs/agents/engineering-ledger.md#rule-56).

**Form.** The rows follow the table's header: `| # | Fact | Consequence | Source |`, the label in the
source column. The previous fold (facts 1983 to 1995) used `| # | label | source | fact |` under the
same header; this fold did not copy that. Rows that are about the owner's house (2003, 2004) say so
and are labelled as one rig; the product's part of 2003 is written generically (a hold, its settle,
"after the machine stops").

## What was left out, and why

- **Rig day 7** (`rig-day7.md`): a first look, UNVERIFIED and not reviewed. Named as not folded in
  fact 2004.
- **Matched fusion's round 3** (the injected noise model reading the lifted planes about twice too
  high; true plane variances and depth on the plant): after the review's last pass (4bf5cc5f9), never
  reviewed. Named as not folded in fact 2002.
- **Relief's speed and memory cost** (opening, the fit view's rate, export seconds and gigabytes): the
  lane's cells, which the README says the review did not re-measure.
- **`step-gap.md`** (step 20 holds thin structures within 3.4 %) and **`pair.md`**: not reviewed; fact
  2001 uses only what the expose-long review re-rendered.
- **`restore-bright.md` round 2** (an evidence gate of mass 12): not reviewed; no decision rests on it.
- **The session hold**: reviewed "fit after named changes", not on main; mentioned in fact 2003 only as
  built on a branch.
- **The site's SDR path** (outside Strehl) and the screen's D6 site findings beyond the browser
  measurement.
- **The witness's refusal counts** (see contradictions, item 2): no count was folded.
- Items outside the audit's section 2 (X1, C5, C6, C3, P6, the dust tool, the camera power cut, the
  Exif fix): built items whose product documents the audit covered; not decisions this fold was asked
  to carry.

## Checks, in the workflow's order, with exit codes

Commands from the worktree root `C:\strehl-scratch\impl\wt\fold1` (Windows, PowerShell, Python
3.12 with `-I`); `<s>` is the scratch folder `C:\strehl-scratch\impl\fold1`, holding
`SYNTHESIS-main.md` = `git show c54f5895f:docs/research/SYNTHESIS.md`. Exit codes were captured
before any display filter.

| # | Check | Command | Exit | Result |
| --- | --- | --- | --- | --- |
| 1 | Committed revisions (step 1) | `python -I experiments/frontier-impl-2026-12-10/check-sources.py` | 0 | 47 citations: each commit on main's first-parent line, each file unchanged from it to HEAD (`fold/results/check-sources.txt`) |
| 1a | Its red control | `python -I experiments/frontier-impl-2026-12-10/fold/commission-sources.py .` | 0 | an older main revision and a lane commit fail, the right one passes |
| 2 | Content before number (step 2) | `fold-synthesis.py --check`; `fold/topic-search.py <s>/SYNTHESIS-main.md <topics>` (21 topics, then 6 more) | 0; 0; 0 | no proposed fact's first 70 characters in section 4; topic words (windows-first, stored fit, short stack, gain map, heating/furnace, retake, stillness, relief, exact assembly, four-shot, sway) in no row (`fold/results/topic-search*.txt`). Rows sharing a word were read: none folds these decisions. Two neighbours are named in fact 2011 as not amended: fact 1159 (a step judged against depth of field) and fact 1820 (flat-field noise against stack depth on an older merge) |
| 3 | Numbers per namespace (step 3) | `fold-synthesis.py --check` | 0 | facts 1996 to 2011 free as fact rows, and free as discipline (highest 925) and question (highest 203) numbers; no reservation above 1995 in the numbering note; none cited in `crates/`, `docs/` or `experiments/` |
| 3a | Red controls of the checks | `python -I .../fold/commission-fold.py . <s>/SYNTHESIS-main.md` | 0 | 7 of 7: a planted fact row, discipline, question, content match, a row after the anchor and a stray pipe each fail; the clean copy passes |
| 4 | Insertion after the whole item (step 4) | `python -I .../fold-synthesis.py` | 0 | inserted after fact 1995, the table's last line; `git diff --numstat`: 16 added, 0 deleted; headings 20 before and 20 after, same text; every new row 5 unescaped pipes; one final newline (CRLF in the work tree, LF in the index, as before) |
| 4a | The rows equal the script | `python -I .../fold-synthesis.py --verify`; `.../fold/commission-verify.py .` | 0; 0 | equal; an edited, dropped or doubled row fails (4 of 4) |
| 5 | Amendments in `crates/` (step 5) | search for `fact 1996` to `fact 2011` in `crates/` | none | no existing fact is amended, so no consumer to change |
| 6 | Fold checker, commissioned | `python -I experiments/ORCH-drift-check/fold_check.py --commission` | 0 | 5 of 5, both sabotages red |
| 6a | Fold checker (step 6) | `fold/run-fold-check.ps1 -Scratch <s> -Out ...` (36 records and reviews plus main's SYNTHESIS) | 0 | GREEN, 180 numbers matched (`fold/results/fold-check.txt`) |
| 6b | Fold checker per fact | `python -I .../fold/perfact.py . <s>` | 0 (16 runs, each 0) | each fact's numbers found in the files that fact cites |
| 6c | Qualifier bucket | read | - | 16 entries, each read against its source: "only", "most of", "just", "none of", "least" match the reviews' own words. Two were reworded before insertion: F4 "visible only at 3x" (now "shows at 3x ... not seen at 1x, the lane's eye, ARGUED") and restore-short's "none of these" (now "none of its four short cases") |
| 7 | Corpus linter | `python -I scripts/corpus_lint.py` | 1 before, 1 after | the same 16 violations before and after (S1=7, S3=2, S6=7, all in other reports; none in SYNTHESIS); outputs identical apart from the fact count, 1786 to 1802 |
| 8 | Research navigation | `python -I scripts/research.py catalog --check` | 1 | `experiment-index.md` STALE, and stale on main already: generated 2026-10-28 (c149e5283), it lists 426 experiment directories of main's 492 and not this folder at all; the same exit with `fold.md` moved out. Not regenerated here (a rewrite of a generated file far beyond this fold); the workflow's fold section does not ask for it |

The source column is checked by step 1 rather than by the fold checker, which reads only the fact
and consequence columns (`NEW_FACTS`): commit identities that begin with digits would otherwise be
read as numbers. Labels are in that column and were checked by reading.

## Contradictions found in the records

1. **The audit's "the stand is still about 11 minutes after it stops"** (section 2) is the beetle's
   figure only. The reviews: night 4 soft at 8.5 and 9.7 minutes and still from 10.3 and 11.5; the
   scarab back only at 11.3 to 12.3 after one stop and not by 14 after another. Fact 2003 follows the
   reviews.
2. **The witness's refusals:** the plan's section 14 row 10 and `docs.md` row 10 give "4 of 52 on the
   product stack, 3 on the 1 s dense stack" refused for the witness's scale alone; the gate-windows
   brief gives "15 to 36 of 52 groups ... folded as one shot or rebuilt"; `p4b.md`'s "refused 4 of 52
   product groups" is a different estimator (the tile scatter). Not reconciled here; no count folded.
3. **Matched fusion's round 3** is cited by the plan (section 14.3, row 28) as MEASURED beside reviewed
   rows; no review covers it.
4. **Restore-short's claim 2** (the build of 2026-12-09 restores none of the short cases: not a
   regression) is MEASURED in the plan's row 52 without the note that the review did not re-check it
   (`reviews/restore-short.md`, section 4). Fact 1999 carries the note.
5. **The closed loop's size:** the plan's row 50 says +78 to +110 %; the review recomputes +111 % for
   the harlequin from the record's own numbers. Fact 2010 uses the review's +78 to +111 %.
6. **Relief's darkest-band noise:** the review's first round reads 1.75 to 3.05 codes rms, its second
   round (the shipped hold) 1.75 to 3.18; the README and the plan use 3.18. Fact 2009 uses the second
   round's.
7. **The night 6 analysis cited a withdrawn claim** (the scarab settled in 1 to 2 minutes, withdrawn by
   frame-blur round 5); the review caught it (VERIFIED). Fact 2003 follows the review.
8. **The step review withdrew its own figures** ("6 or 7 frames at 0.6 W"; the ring model "about twice
   too narrow") in its final read, after restore-short's second review measured the engine's curve.
   Fact 2011 records them as overturned.
9. **Plane count and noise, against the record:** the step review measures every second plane raising
   the noise in defocused areas 1.6 to 2.0 times; fact 1820 (V-H2H2) measured a deeper stack making
   flat fields 17 % noisier, on a merge older than fact 1983's ensemble gate. Opposite directions on
   different merges and measures; fact 2011 names it and does not reconcile it.

## For the independent reader

Read hardest: fact 2003 (the settle, the line between the product and this house, and whether
"10 to 12 minutes" and "900 s stays" say no more than the two reviews); fact 2001 (whether "never
lengthens" is scoped to a survey at base ISO, as the code read and the reviewer's test show); fact
1997 (whether the lowered claims are carried in full); the three unreviewed rows (2007, 2008 and the
timing in 2010), which should say no more than UNVERIFIED allows; and the choice of column order
against the previous fold's.
