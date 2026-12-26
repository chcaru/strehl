# qf-smallbugs: four small faults that reviews found

> **Status, 2026-12-26: faults 1, 2 and 4 are reviewed and corrected here. Fault 3 is taken out again**
> (its review found that it changed pictures) and comes back as a piece of its own,
> [qf-darkborder](qf-darkborder.md). Branch `impl/qf-smallbugs`.

Ledger row `qf-smallbugs-2026-12-25`. Each fault has a record of an earlier review, a test that failed
on the code before, and a mend. The three that stand change no picture.

**In short.**

| Fault | What a person met | Now |
| --- | --- | --- |
| 1. Slots for groups that are put together | a render could stand still, with no error | a thread of the shared pool never waits for a slot |
| 2. A bare command with an uncleared switch | a picture that nobody could tell from a cleared one | the marks and debts lie beside it in `<picture>.made.toml` |
| 3. The group check counts the buffer | "disagree locally by 1.98 px": it looked like motion, and asked for the same shots again | as before: taken out, see section 3 |
| 4. `offer` and written days | "24th December 2026" went out with the page | refused in 31 spellings; section 4 names what still passes |

## 1. Slots that could wait for ever

**Record:** [qf-pitfit-round-4.md](qf-pitfit-round-4.md), "One relative of it, not changed".

Two groups of four shots may be put together at once, and each holds a slot while it runs loops on the
shared pool. A pool's thread that waits for the end of such a loop may begin another group. It then
waits for a slot that lies under it on its own stack, and never wakes. The ledger row says "when a
worker fails". That is not the way in: a slot is given back when its holder panics too (READ, `Drop`).

**Mend.** A thread of the shared pool goes on at once and is counted, over the number if need be. Plain
threads wait as before. The rule was already in `load` of `highlight-fusion.rs`; it is now one function,
`thread_may_wait`, for all three places. A decoder's own pool of one thread may wait too. The first form
of the mend let those go on as well, and then up to 16 decoders could each hold a group (READ).

**Price.** Two is no longer the bound. It is the items in the pool's loop plus the two slots (MEASURED
by the review with the slot code alone):

| Where | Groups at once, at most |
| --- | --- |
| the graphics card's fold | 2, as before |
| the restoration's reference frames | 4 |
| the processor's fold, 61 million pixels | 3 |
| the processor's fold, about 4 million pixels or less | 10, each of them small |

At 61 million pixels that is about 1.0 to 1.3 GB more memory for groups of four shots, and about 3.9 GB
for groups of sixteen (DERIVED by the review). No number of decoders raises it;
`STREHL_PYRAMID_LOOKAHEAD` can, on the processor. The first form of this record said "four".

**Test.** `a_pools_thread_never_waits_for_an_assembly_slot` and `a_pools_thread_never_waits_for_a_slot`,
one for each kind of slot. On the code before both fail with "a thread of a shared pool waited for a
slot". Each also holds that plain threads and a decoder's own pool still wait, and still wake. The
standstill by itself was shown by the review: with the slot code cut out word for word, main stood still
in round 1, and this form ended 200 of 200 rounds, for both slots.

## 2. A bare command that left no record

**Record:** `experiments/agent-toolbox-3/recipe/review-3.md`, "The real gap beside it".

**Mend.** `strehl stack` without a recipe writes `<picture>.made.toml` beside the master and the picture
when a switch or an option of the command carries a debt. It holds the same marks and debts as a
recipe's record, and no folder's name.

- An ordinary render leaves no file, as before.
- A render that the desktop starts leaves none for what its own controls send. Without that rule a
  person could not export after moving a slider. The register's word `offered` says what the controls
  send. Two values were missing there and are added: `off` of the ground's tone and of the ground's
  region. A test holds that list to the desktop's.
- The bench's own `render.py` wrote such a file for a master already. It still does, over the engine's.
- **A record no longer outlives its picture.** An ordinary render that writes over a marked picture
  takes the old record away. Before, the clean picture was called NOT CLEARED. The review found this. A
  record of the same pixels stays, and so does a file that is no record. The desktop's name for an
  unfinished picture is looked at too.
- **A default that is spelled out is no debt:** `--pyramid-gate=2`, and the defaults of the bands, the
  exponent and the sharpening. The review found the first. A test holds the four to the merge's own
  defaults.
- **What follows from it:** the desktop refuses to export a marked master, and names `strehl develop`,
  which writes the marks into the picture. That is the owner's rule for marked masters. It now reaches
  masters made by hand. The review made 23 renders with the desktop's settings, each control alone, and
  none left a record.
- `STREHL_UI_PROGRESS=1` alone says that the desktop asks. Who sets it by hand gets the same exemption.

**Not covered.** `session stack`, and `strehl develop` with an uncleared switch on a master that has no
marks.

**Test.** `a_bare_command_leaves_a_record_of_an_uncleared_switch`,
`a_bare_command_without_a_debt_leaves_nothing`,
`an_ordinary_render_takes_away_the_record_of_the_picture_before`,
`a_default_that_is_spelled_out_is_the_default`.

## 3. The group check counts the buffer and not the light: taken out

**Record:** `experiments/agent-toolbox-build/m0/review.md`, "The black border".

A mend was built (`f41e1fe20`) and is taken out again. It ended the room round the picture at the first
line without light. This record said that only the words change, and that no group is known which would
newly be refused. **Both were wrong** (MEASURED by the review):

- Three ordinary kinds of group passed before and were refused: a full-size picture with one black side,
  a short exposure with under 1000 measured tiles, and some groups of a small picture with a black
  bottom.
- Such a group is then rebuilt, so the picture changes: three of the review's eight made stacks.
- A side that is dark over a part of its length still read "motion". A real move behind a black border
  no longer advised a retake.

The comparison of bytes here had one black stack, in which every group was refused before too. It could
not show this.

## 4. Days that `offer` let pass

**Record:** `experiments/agent-toolbox-build/m1/README.md`, "Words that go through all the same".

**Mend.** `DATE` in `scripts/bench/loosen.py` knows ordinals, "of" and "the", small and capital letters,
hyphens, slashes and dots, and the year first. A month in small letters must be a whole month's name, so
"3 marks 2000 px apart" stays a question. A full stop and a comma behind a short month are known since
the review: `24 Dec., 2026`. The same pattern serves `put`, which lists what it left in.

**Still let through:** a day without its year, a month with its year, a year of two figures (`24Dec26`),
another language's months or a Roman one, and rarer forms: `24 / 12 / 2026`, `24 12 2026`, `24th day of
December 2026`, `24 Dec (2026)`, `December 24 of 2026`, and dashes of the long kind.

**Refused though harmless:** `2 oct 2000 px wide`, `5 may 1900 px strips`, `1900-1-2`. That is decided
so: they are rare, and a wrong refusal costs other words, while a date that goes out cannot be fetched
back.

**Test.** `ADayInWords`: 31 days, each in three sentences, and 15 questions with numbers in them.

## What was run

All author-run, MEASURED, on this branch with main (bf62ef19f) merged and fault 3 taken out.

- `strehl-cli`, library: 847 passed, 13 failed, 39 ignored. The 13 are the ones that fail in every copy
  without the old experiments' files, and failed before.
- `strehl-gpu`: 11 passed without the card, and 20 of those that ask for it with the card. Not run: the
  ones that take the device away on purpose, and the timings.
- `test-bench-m1.py` with a program (it also held [qf-resampler](qf-resampler.md) and
  [qf-darkborder](qf-darkborder.md)): 42 passed, and one ran by half for want of the history's program.
  `test-shelf.py`: 64 passed.
- **Ten made stacks, with the desktop's settings, on the card and on the processor, against main's
  program: the linear master is the same to the byte in 20 of 20 renders.** Among them: light to the
  edge, one black side, a side dark over 60 % of its length, black all round, short exposures with light
  and with a black border, a real move with light and behind a black border, a slipped shot.
- The developed pictures of these 20 have the same pixels and the same tags, but for the tag that names
  the build.
- A marked picture, then an ordinary render under the same names, then one with `--pyramid-gate=2`: the
  record is there, is taken away, and does not come back.
- `strehl stack` refuses to write over a linear master. So an old record can meet a new picture where
  the master was deleted first, or where only `--out` is written again.

One mistake of a run: a made stack of the A7CR's full size was rendered once with main's program and
took 15 GB. That is more than the rules of the card's queue allow. Such a job now ends itself at 8 GB.
