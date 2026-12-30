# The toolbox build: where it stands

State of 2026-12-30. The lanes were stopped on that day at a clean point, so that the work can be
taken up again from this page. Every lane's work is committed on its own local branch. A job that was
cut off by the stop left no result that counts: run it again.

The plan of record is `docs/proposals/2026-12-agent-toolbox-plan.md`, and the accepted design is
`docs/proposals/2026-12-agent-toolbox-4.md`. Each step's record lies in its own folder beside this
page. `measure.csv` holds, for each merged lane, the lines written by hand and the bench calls used.

## On main

Everything merged before 2026-12-29 (see the folders and the plan), and since then:

| Step | What | Record |
| --- | --- | --- |
| P6 | A page pulled apart into its panes | `apart` |
| Plan item 12 | Shelf cards that run. 22 programs wait for a reader's signature and do not run before | `shelf-run` |
| P3, P4 | The retouch calls, rounds one and two | `retouch` |
| S7 | A stack from arrays that a program wrote, marked as not a camera's | `arrays` |
| Search | The judge `asked.py taken`, a kept sealed set with floors, sending questions find `guards` | `doubt` |
| Whole jobs | Round six | its folder |

Main was checked whole at 3a61e3c06: every set without a program, and 16 of 16 sets with a program.
The merge of the search's doubt came after that and passed the gate before its push; both whole runs
are owed on it before the next merge of code.

## Waiting to merge, in this order

| # | Lane | Step | Branch and head | State | Owed before the merge |
| --- | --- | --- | --- | --- | --- |
| 1 | Search's doubt, three mends | Search | `impl/tb-doubt` 41f460fae | In work | The mends named in `doubt/reviews/review-doubt.md` ("The second look"), read by its reviewer |
| 2 | Every delete, move and write through one check | Guards | `impl/tb-closed-all` 0f73d3643 | Reviewed on its join: nothing bars (`impl/tb-review-closed-all` a184adbcf) | Its longer sets, one run with programs on the final head, the reviewer's word on that head |
| 3 | The history, fit to switch on | P2 | `impl/tb-history7` 11eacdf60 | Reviewed before its join: nothing bars (`impl/tb-review-history7` 5234f87bc) | Its whole round on the joined head; the reviewer's clauses on it |
| 4 | Films and pages that answer | P7 | `impl/tb-film` ab6913168 | Code review: merge after mends (`impl/tb-film-lines-read` e8473ffce) | The join's mends; a film of a stack from arrays must say its mark. Squash only |
| 5 | A round of small calls | Plan item 8 | `impl/tb-smallcalls` b48482ef0 | Reviewed: merge after the join (`impl/tb-review-smallcalls` efa03c505) | Five writing places through the one check; one run with programs |
| 6 | The call `deck` | Decks | `impl/tb-decks` 75a1982be | Its sets on the joined tree were running | Its hand-back, then its reader's review (`impl/tb-review-decks`) |

Lane 2 lands before lanes 3 to 6, for its table tests hold every later lane. After its merge each later
lane joins main once more and then:

- runs `scripts/test-bench-closed.py` and reads the difference of its big table to the end: every place
  that writes, moves or deletes asks the check, or stands in a table with its reason;
- asks `python -B scripts/asked.py taken --against main`. It ends with 0: the search holds nothing
  against the lane. With 1: the lane narrows each line that took an answer; if a 1 stays, its reader
  writes one row for each named answer, and an answer without a row bars the merge. 2 is no answer;
- runs `experiments/agent-toolbox-build/with-a-program.py` once, on its final head.

Known for the merge of lane 3 after lane 2: one conflict, in `finished` (keep `closed.away(part)`, then
the history's `self._holds()`), and two writes in `_with_its_record` that need `closed.away` and
`closed.into`.

## Not begun

S4 on the whole stack. S6. S5 and the rest of S2 (the desktop). M4. M3. Plan items 5, 9, 10 and 13.
The rest of S3 and of M2c. A reading lane for the 22 unsigned shelf programs. A row for marks: whoever
writes a record asks `marks_of`, and these places do not yet: the record of a shelf tool run from its
card, the camera page's `.psd`, the print of a page of steps, `version.json`, the page over all
studies, `deck`, and `retouch`.

## Gaps that use has found

- A rule of `fold(rule=)` beside the second read, and a rule over which planes may win at a size.
- A ruler of false light that holds beside a depth step and in a blurred glint's ring. None exists.
- `replay` wants more memory than most lanes may take (6.8 GB and over 8 GB on two kept windows).
- A call that lays a made thing into the planes; places of a kind by lot; nonsense calls for `taken`.
- A call that runs a set under the memory guard and the quiet flag, and writes its process id.
- `new_edges` cannot tell a mend's edge: it named rims where no hand had worked.
- A walk of one square back through the steps of a finish; `judge(at=, shots=)`; `lost(at=, against=)`.
- A worktree is made by the lanes' script alone. One made by hand lays its files into the shared git
  folder of this repository.

## Picture work in flight

- **The green scarab, small lights that the file lacks** (`impl/qf-m5` 830e8a974; its reader's papers
  on `impl/qf-lines-E-read` e36f9c3a0). Reviewed so far: without the planes far from the sharp ones
  none of 12 lost lights comes back, and without the second read none of 16, so neither is needed for
  these losses; with so few lights a part at one in five or fewer could have been missed. The arm that
  lifts the last clamp's floor is dropped. The arm that asks which planes may win at the fine sizes
  was running at the stop: nothing of it is counted yet. Then come the map of falls with its five
  controls, the second window by its own page, and one hard edge in the finished file.
- **One crumb on the green scarab** (`impl/tb-retouch2` fc137c18e; rulings on
  `impl/tb-review-retouch-split` 1d85b9d9e). One candidate was made, once, and met every line that is a
  number. Its first deck of cards was void, by a fault of the cards. One new deck of the same candidate
  is owed, for two fresh readers; if it cannot be judged, the present file stays.

## To take it up again

1. Run both whole runs on main. No code is merged before they end well.
2. Take the lanes above in their order: each author goes on from its branch, each reviewer reads the
   final head. Keep at least as many building lanes as hardening lanes.
3. Start the steps under "Not begun" beside them, the largest first: S4 on the whole stack, S5 with the
   rest of S2, and the reading of the 22 shelf programs.
