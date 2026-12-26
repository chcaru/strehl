# Review of `impl/qf-smallbugs`: four small faults

An independent review of the commits a876b2002 to a9fda2665 on the base 2b4da9a51. The reviewer wrote
none of the code. Labels: MEASURED (a number from a run), VERIFIED (a run or a file shows it), DERIVED
(it follows from numbers or code), ARGUED, UNVERIFIED. All stacks here are made by a program.

## Verdicts

| Fault | Commit | Verdict |
| --- | --- | --- |
| 1. A render that stood still | 7adcbcff1 | **May merge.** Correct "four" in the record. |
| 2. Marks of a render by hand | 9e654c9b3 | **May merge.** A stale record is a small follow-up. |
| 3. A border without light | f41e1fe20 | **May merge once its record is corrected.** Code right. |
| 4. Days in words | a876b2002 | **May merge.** Mend or name `24 Dec., 2026`. |

No fault needs a change of the engine's code before it merges.

## Fault 1: a render that stood still (7adcbcff1)

**The cause is right.** VERIFIED by a test that the author did not have. The slot code of both versions
was cut out word for word into a small program of its own. In it a plain thread holds one of the two
slots. A group in a pool of two threads takes the other, and waits inside its own loop. While it waits,
its thread begins a second group. Nothing else is asked of anybody, so only the standstill can fail.

| Slot | main | branch |
| --- | --- | --- |
| `AssemblySlot` | stood still in round 1 of 200 | 200 of 200 ended |
| `Slot` (exact) | stood still in round 1 of 200 | 200 of 200 ended |

So the standstill can be isolated. The author's test asks "did a pool thread wait?", which is the cause
and not the standstill.

**"Four" is not the bound.** MEASURED with the same program, 300 rounds a row. The most groups held at
once is the number of items in the loop of the pool, plus two:

| Threads | Items in the loop | Plain decoders | Decoders with a pool of one | Most at once |
| --- | --- | --- | --- | --- |
| 2 | 4 | 2, 4 or 16 | 0 or 1 | 4 (threads and slots, 2 + 2) |
| 16 | 4 | 2, 4 or 16 | 1 or 2 | 6 |
| 32 | 8 | 2 or 16 | 1 or 2 | 10 |
| 32 | 1 | 2 | 1 | 3 |

What the loops of the engine are (READ in the code, DERIVED):

- The restoration's reference frames: `workers.clamp(1, 4)`. Four from the pool, a hard bound. No
  decoder of the fold runs beside it.
- The processor's fold, frames prepared ahead: the memory allowed (4 GiB) by the picture's size, never
  over 8. On a 61 MP picture that is 1, so 3 at once with the two slots. On a picture of about 4 MP or
  less it is up to 8, so 10 at once, but those groups are small. `STREHL_PYRAMID_LOOKAHEAD` can raise
  it.
- The card's fold: its decoders are plain threads. They wait, and two is still the bound.

**Memory.** DERIVED, not measured on a real stack. One group of four at 61 MP copies 4 x 122 MB = 488
MB under its slot. The four decoded shots, 488 MB more, were held before the slot was asked for, on
main too. Four groups in place of two is therefore about 1.0 to 1.3 GB more, and about 3.9 GB more for
groups of sixteen shots. It is bounded, and no number of decoders raises it.

**The made stacks.** MEASURED, three runs each, card and processor, 2, 4 and 16 decoders, frames ahead
8 on the processor. The stacks have refused groups; one has refused short exposures beside them. Every
run ended, and the bytes are the same whatever the number of decoders:

| Stack | Program | Card, 2 / 4 / 16 | Processor, 2 / 4 / 16 | Master |
| --- | --- | --- | --- | --- |
| all black, with short exposures | branch | 9 of 9 ended | 9 of 9 ended | `6967e54e` each time |
| the same | main | 9 of 9 ended | 9 of 9 ended | `42a78215` each time |
| all black | branch | 9 of 9 ended | 9 of 9 ended | `2a55db8e` each time |
| the same | main | 9 of 9 ended | 9 of 9 ended | `2a55db8e` each time |

With assembly `exact`, and with the warm-up on one thread, both at 16 decoders on the processor, the
branch ended three of three on each stack with the same masters. The two masters of the first stack
differ for the reason of fault 3 (see "Off is main"). Most memory asked for: 2.0 GB on the branch, 2.1
GB on main, so nothing grew at this size.

**What these runs do not show.** Main's program ended all of its runs too. The made stacks therefore
show no harm and do not show the cure. The cure rests on the slot program above and on the reading. No
run of the author or of this review reached the restoration's reference frames: it finds no usable tile
in a made stack. That path is READ only.

No lost wake-up was found (READ): each drop wakes one waiter, and each waiter looks again.

## Fault 2: marks of a render by hand (9e654c9b3)

**The refusal is right by the owner's rule.** VERIFIED: a master made with an uncleared switch gets a
record. `strehl develop` carries the marks over to its own picture. Main's program lost both.

**Desktop renders that could be refused now: none was found.** MEASURED with the desktop's settings and
each of its controls alone. 23 ended without a record: as set, exposure, auto exposure, limit,
confidence map, gate, bands, exponent, sharpen, CA off, CA refine off, crop, natural, crisp, tiles
ladder, shift refuse, tone ground off, ground region off, guide, assembly gated, glints guard,
processor, binned. Not judged by a run: the five other resamplers, which crash (see "Beside the task"),
and temporal energy, which is not in this build. By the register all six are `offered` (READ).

**The two lines `offered = ["off"]` exempt no more than they should.** VERIFIED: tone ground `off`
leaves no record from the desktop and leaves one by hand. With haze beside it, under the sign of the
desktop, the record comes and names both. The exemption hangs on `STREHL_UI_PROGRESS=1` alone, so a
person who sets that by hand gets it too. ARGUED: acceptable, nobody sets it by accident.

**By hand.** No record: a plain render, exposure, crop, `--resampler=catmull-rom`, processor,
look-ahead, an unknown name. A record: haze, tone ground off, `--limit=99`, and `--pyramid-gate=2`. The
last one makes the same master, bit for bit, as no option at all, so a default that is spelled out is
marked. The mark is on the safe side. A `plain = ["2"]` in the register would end it.

**A recipe render** is as before: exit 0 with both programs, the same master, the same keys in its
record.

**A record can outlive its picture (small, new for renders by hand).** VERIFIED: a haze render, then
the master deleted by hand, then an ordinary render to the same names. The old records stay, and name
other pictures. `strehl develop` then calls the clean master NOT CLEARED, NOT TIMED, and the desktop's
refusal reads the same record (READ). A `picture.tiff` is written over without a word, so there no
deletion is needed. For a master the engine refuses to write over one that exists. It errs on the safe
side, and `develop` warns that the master has changed since. Cure: a render without a debt takes away
the record of the picture that it writes over. Not a reason to hold the merge.

## Fault 3: a border without light (f41e1fe20)

**The words are right.** MEASURED with `strehl pixel-shift` on groups of four from the made beetle, on
the card and the processor. The two agree in every number and word, for both programs.

| Made group | main | branch |
| --- | --- | --- |
| light in the border | pass | pass |
| noise about black in the border, as masked photosites | pass | pass |
| black on the two sides that no shot reads | pass | pass |
| black on the right, or on all sides | motion | leaves the sensor |
| black at the bottom | 2 pass, 1 motion | leaves the sensor |
| black on the right in one shot only | motion | leaves the sensor |
| black over 60 % of the right side | motion | **motion, as before** |
| black over 10 % or 3 % of it | pass | pass |
| all black but for one bright site a side | motion | **motion, as before** |
| a patch of one shot really moved | motion | motion |
| the same with a black border | motion, retake | leaves the sensor, **no retake** |
| one shot slipped by a photosite, border lit or black | slip | slip |

Three limits follow. A line that is dark over a part of its length keeps the false word "motion". With
a black border a real move is no longer named and no retake is advised. The assembly still weighs each
member by itself, so the picture should not be harmed (ARGUED).
None of these comes from a camera of the owner.

**"One group could newly be refused ... None is known" is wrong.** There are three ordinary ways:

1. **A full-size picture with one black side.** MEASURED at 9504 x 6336: main passes it (0.037 px at
   p99), the branch refuses it. One side is under one tile in a hundred there, and p99 does not see it.
2. **A short exposure with under 1000 measured tiles** (`WITNESS_SIGNAL_FLOOR`). There the witness is
   set aside, so main passed every such group with a black border and read noughts at its edge.
3. **A small picture with a black bottom**: 2 of 3 groups above.

All three are refused rightly and rebuilt. But the picture changes, so "only the words change" is wrong
too. See "Off is main".

**The A7CR.** The claim holds (READ, DERIVED). Its picture lies at (32, 20) in a buffer of 9600 x 6376
that has no line of noughts. The rule asks for a whole line without one sample above black. A line of
thousands of photosites with noise has many. MEASURED on a made border of noise about black: no word
and no number changes. No real file was opened for this.

**The pinned bits.** The two device tests pass here too (2 of 2).

## Fault 4: days in words (a876b2002)

VERIFIED with 35 spellings and 20 questions of the reviewer's, and a grid of 207,360 forms.

- The branch refuses what it says it does. In the grid 30,294 forms are newly refused. 160 that main
  refused now pass, and every one of them has the day 32 or 99.
- **One ordinary spelling still passes, on main too, and the record does not name it:** a short month
  with a full stop and a comma, `24 Dec., 2026`, `24th Dec., 2026`, `24 Sept., 2026`. The cure is
  `{MONTH}\.?,?` in the line that has the day first.
- These pass too, on main as well: `24 / 12 / 2026`, `24 12 2026`, `2026 12 24`, en dashes, `24 Dec
  (2026)`, `24th day of December 2026`, `24 December in 2026`, `December 24 of 2026`, `24. XII. 2026`,
  `24Dec26`. Only `24Dec26` and `24 December '26` belong to what the record already names.
- Of 20 harmless questions 14 pass. Three were refused on main already (`3.5.2000`, `10/12/2000`,
  `2.10.2000`). Three are new: `2 oct 2000 px wide`, `5 may 1900 px strips`, `1900-1-2`. They are odd,
  and a wrong refusal costs a rewording only.
- The two tests of `ADayInWords` pass here. The pattern is as slow on a hostile text as main's.

## Off is main

No switch set but the machine's own. SHA-256 of the master and of the picture. MEASURED.

| Made stack | Card | Processor |
| --- | --- | --- |
| light in the border | same | same |
| all sides black | same | same |
| light in the border, with short exposures | same | same |
| a patch of one shot moved | same | same |
| one shot slipped by a photosite | same | same |
| black at the bottom only | **different** | **different** |
| light in the border, short exposures with a black one | **different** | **different** |
| all black, with short exposures | **different** | **different** |

So "off is main" holds wherever the border has light, and where main refused every group before. It
does not hold where main let a group with a black border pass. The cause is fault 3 and nothing else:
the same stack with light in the short exposures' border has main's bytes. The new pictures are the
better founded ones. With a black bottom the branch gives, bit for bit, the picture of the stack with
all sides black. Main's gave a third one, with noughts read at the edge.

The comparison can fail: haze gives another master (`4d5df8aa` for `b64ac8be`), and so does the switch
that stops the rebuilding of refused groups (`d5d7e6a6` for `2a55db8e`). The author's comparison used
one black stack in which main refused all sixteen groups. It could not have shown this.

## Beside the task

**A crash on main, not of this lane.** VERIFIED with main's program and the branch's: a stack of
four-shot groups with any `--resampler` but Catmull-Rom ends with exit 101, on the card and on the
processor. `align_cmd.rs:3841` says "range end index 312500 out of range for slice of length 0". Seen
with lanczos3 and bilinear on main, and with nearest, clamped-catmull and lanczos2 too on the branch.
The desktop offers these five. Only a made stack was tried. It needs a row in the ledger.

**Suites.** The branch's new tests pass in the kept program, and five of them fail in the program with
the mends switched off. The author's 13 other failures are the same ones on both sides (READ in the
logs). Two tests of the switch register could not run here, for they read the author's own tree by its
path; they are not among the failures in the author's log (READ). `check-defaults.py` and clippy were
not run again. Not built by this review: the engine and the desktop.

## What went wrong in this review

- A command `find / -name nested-slots.rs` was started by mistake. It walks every drive, so also
  folders that are closed to a reviewer. It was stopped after about two minutes. Its output went
  nowhere, so no name was seen or kept, and nothing was written.
- `git merge-tree --write-tree main a9fda2665` left one loose tree object (`d20fc7dad22a`) in the
  repository. No branch, index or file changed. It says that the branch merges without a conflict.
- The filtered tests of `lib-final.exe` and `lib-today.exe` (about 35 seconds, the processor's tests)
  were run without a ticket for the card. The two device tests had one.
- Waits for the card held up the runs, not the machine: no timing was taken and none is claimed.

**Kept in this folder:** this record, the scripts, `log/`, `slots/`, and the log of every run in
`runs/`. Deleted: the made stacks (the scripts make them again), all pictures, the two source copies,
the build of the slot program and the empty program folders. The scripts want the two copies again:
`git archive` of a9fda2665 into `new/` and of 2b4da9a51 into `old/`.

## Commands

The programs and lists are in this folder: `drive.py` (starts a program with folders of its own, a
ticket and a slot), `chain.py` (the order), `f1.py`, `f2.py`, `f3.py`, `resamp.py`, `stale2.py` (the
probes), `stacks.py`, `big.py` (the made stacks), `dates.py`, `datesgrid.py`, `datesgrid2.py`, `slots/`
(the slot program), `log/` (what they printed). `base.exe` is main's program, `mended.exe` the
branch's.

- `git merge-tree`, `git diff`, `git show`, `git archive` of 2b4da9a51 and a9fda2665
- `python dates.py old`, `python dates.py new`, `python datesgrid.py`, `python datesgrid2.py`
- `python stacks.py`, `python stacks.py shortlit`, `python stacks.py quarter`, `python big.py`
- `bash buildslots.sh` (`cargo build --offline --locked --release --jobs 4`)
- `slots <old|new> <assembly|exact> nested 200`
- `slots <old|new> <assembly|exact> mix <threads> <items> <plain> <own> 300`
- `python f3.py`, `python f3.py big bigright bigtwo`, `python chain.py bytes wit f2`, `python chain.py
  dec` (which ran `more quarter re st dec`)
- `lib-final.exe` and `lib-today.exe` with `recipe_run switches a_pools_thread a_border_without retake`
- `lib-final.exe --ignored --test-threads 1 device_measurement_bits device_gain_term`
- `ADayInWords` of `scripts/test-bench-m1.py` through `unittest`

---

# Second read: `impl/qf-smallbugs` at 34677918f, `impl/qf-resampler`, `impl/qf-darkborder`

| Piece | Head | Verdict |
| --- | --- | --- |
| A. The small faults without fault 3 | 34677918f | **May merge.** |
| C. Another resampler on a four-shot stack | fc69e71da | **May merge.** Correct one sentence of its record. |
| B. A border without light | 2aa77b415 | **May merge.** Correct one sentence of its record; a one-line cure is advised. |

Programs: `releaseA.exe` (A), `releaseBC.exe` (C and B together, it holds B's new words),
`strehl-main.exe` (main at 3b8b01912).

## Part A

**Fault 3 is wholly out.** VERIFIED: `pixel-shift-cmd.rs` has no difference from main's. No
`lit_margins`, no helper and no test of it is left in `crates` or `scripts`. The files of fault 1 are
the ones that the first part read, unchanged.

**The new small mends are right** (READ, and their tests pass here in the kept test program).

- `forget` takes a record away only where the render had no recipe, no repair and no debt, only after
  the picture is written, only if the record begins as an engine's record does, and never if it names
  the very pixels that lie there. It leaves `<picture>.recipe.toml` of a recipe render behind. No
  reader takes that file for a mark (READ).
- The four spelled-out defaults are the merge's own: 7 bands, gate 2, exponent 4, sharpening 1.4. A
  test holds them to it.
- Of the 35 spellings of the first part only `24th Dec., 2026` changed, to refused. That is the one
  that was meant to. The 20 questions give the same answers.

**Nothing else slipped in.** VERIFIED: against main the piece touches 14 files, all of its own subject.
The large difference from the head of the first read is main itself, merged in. It merges with main at
ca7fd5cb0 without a conflict. The merged tree was not built here.

**Bytes.** MEASURED: three made stacks of 8 planes (as it is, with short exposures, slipped), card and
processor, the desktop's settings: the master has main's bytes in 6 of 6. Haze gives another master, so
the comparison can fail.

## Part C: another resampler

**The cause is right.** VERIFIED: the plan of the restoration takes a work space made with `default()`,
which has no room. `libtestsBefore.exe` fails the new test with the words of the crash, and
`libtestsBC4.exe` passes it.

**The mend is in the right place.** It sits in the two roads that write whole planes, and not at one
caller. So the other callers that may start empty are safe too: a kept window (`window.rs`), and a
worker that gave its room back. Two more ways into the same crash end with it: `STREHL_GATHER_BANDS`
off and the other demosaic, with the default resampler (READ). One road is left that writes into an
empty space and does not make room: `direct-cfa-gather.rs`, which only a research build has (READ). The
lane `qf-memdiet` makes more work spaces start empty. It gives them room at the first use, and the two
branches merge without a conflict (READ).

**The probe.** MEASURED on a made four-shot stack of 8 planes, the desktop's settings:

| `--resampler` | main, card and processor | `releaseBC.exe`, card and processor |
| --- | --- | --- |
| lanczos3 | crash, exit 101 | plain refusal, exit 1 |
| bilinear | crash, exit 101 | plain refusal, exit 1 |
| the default | a picture | the same master, bit for bit |
| lanczos3, each group its first shot (`member1`) | a picture | the same master, bit for bit |

**At the desktop.** READ, the desktop was not started. The five resamplers stay on offer for a
four-shot stack. The render starts. The refusal comes when the first plane is folded, after the
alignment and the restoration's plan. On a real stack that is after minutes of work (DERIVED, not
timed). The failure sheet then takes the engine's line and says: "The engine stopped the render.
four-shot groups are put together with the default resampler only: leave --resampler at catmull-rom
...". That is true and in words. But the desktop calls the control "Sampling" and the value
"Catmull-Rom - default", and has no `--resampler`.

**One sentence of the record is wrong.** "Where all fall back to one shot, a picture comes out today."
MEASURED: a stack whose 8 groups all slipped, with the rebuilding of refused groups off
(`STREHL_PIXEL_SHIFT_ASSEMBLY=gated`, a control of the desktop), makes no picture either. It says
"STREHL_CARRY_RGB is implemented on the default banded Catmull-Rom gather only". A picture comes out
only with `member1`, which the desktop never sends.

**So the refusal can stand at the start.** That is the follow-up to ask for. With four shots to be put
together, colour carried and another resampler, no picture can come (DERIVED from both refusals). The
engine can say so before the alignment. The desktop knows `four_shot` in the very function that draws
the list (`controls.rs`), and can grey it out there. Neither is a reason to hold this commit: a late
true word is better than a crash.

## Part B: a border without light

**Who passes cannot change.** READ, line by line:

- The second look changes the answer of `demotion_in` in three places. Each of them gave a refusal
  before, and gives a refusal now. No branch that passes reads it.
- What reads the reason afterwards treats the old and the new kind alike. `not_taken` takes both,
  `assembly_rebuilds` asks only about slips, `witness_failed` only about other words. A short exposure
  under 1000 tiles sets the witness aside first, as before.
- Nothing that it computes goes to the fold or to the rebuilding. Offsets, gains, residuals and the
  first witness are not touched. The two new numbers are kept in the group journal and read by the
  words only.
- Where a subject is known, the second look is dropped, and the advice is main's.

**The probe.** MEASURED on 14 made stacks, three groups each, card and processor. Who passes is the
same in 42 of 42 groups, and card and processor agree in every word. With the witness's own offsets:

| Made group | main | `releaseBC.exe` |
| --- | --- | --- |
| light, or noise 1.5 DN under black, in the border | pass | pass |
| all sides black, or the right side over 60 % | motion, retake | border, no retake |
| black at the bottom | 2 pass, 1 motion | 2 pass, 1 border |
| a patch moved, light in the border or noise under black | motion, retake | the same |
| a patch moved, all sides or the right side black | motion, retake | the same |
| a patch moved at the right edge, light there | 2 pass, 1 motion | the same |
| the same patch, the right side black | 3 motion, retake | 2 border, 1 motion with a retake |
| only the last four photosites moved, light there | pass | pass |
| the same, the right side black | motion, retake | border, no retake |
| slipped by a photosite | slip | slip |

The two lines of the patch at the edge say most. Behind a black side each plane gets the word that it
earns with light there: the two that pass with light are called border, and the one that is refused
with light is still called motion and taken again.

**Can it hide a real move?** Only one that would not have been refused in a picture with light to the
edge. The second look leaves out 2 photosites a side, or 4 for a reach of two, and asks the same
question of the rest. A move in the outermost photosites alone is hidden, and it is no loss: those
lines are the border's fault anyway. A move under one tile in a hundred is hidden too, as main hides it
when there is light. One opening is theoretical (READ): a second look that can measure nothing counts
as "the shots agree", for a missing number reads as nought. It needs a picture whose only measurable
tiles touch the edge.

**Does "no retake" reach the capture?** Yes (READ). `strehl follow` sends the same `retake` on, and the
capture plans its retakes by it. So a group with the new word is not taken again. For a border that is
right: another try reads the same border. A retake that was right is lost only in the case of the next
paragraph.

**"On the A7CR the second look never runs" is too strong.** The rule is 64 samples in a row at or under
the black level. The code counts on even odds. But a sample that equals black counts as dark, and a
black ground can lie a little under the nominal 512. MEASURED on numbers drawn with the A7CR's read
noise at ISO 100 (1.334 DN), for the lines that one group reads at 9504 x 6336:

| Level of the ground against 512 | Groups called "without light" |
| --- | --- |
| +0.5, 0, -0.25, -0.5 DN | 0 of 40 |
| -0.75 DN | 10 of 40 |
| -1.0, -1.5 DN | 40 of 40 |

Where a real A7CR ground lies is UNVERIFIED: no file was opened, and no record of it was found. What
could go wrong is small. The second look then runs for a group that is refused already. The words
change only if that group passes without its outermost photosites, so only a group at the very limit.
It would be told "its border holds no light", which is false, and not be taken again. It is still
rebuilt.

**The cure is small, and the reviewer advises it.** A padded or a written border repeats ONE value. In
the same draws the longest run of one value was 13. So: 64 samples in a row, at or under black, and all
the same.

## What was run for the second read

- `git diff`, `git show`, `git grep`, `git log`, `git merge-tree` on 34677918f, fc69e71da, 2aa77b415,
  main at ca7fd5cb0 and `impl/qf-memdiet`. The three merge with main without a conflict. `git
  merge-tree` left a few more loose tree objects in the repository. No branch, index or file changed.
- `libtestsBefore.exe`, `libtestsBC4.exe`, `libtestsA.exe` with `a_scratch_without an_ordinary_render
  a_default_that_is a_pools_thread a_bare_command what_the_desktop member_plan`: 20 passed and the one
  expected failed, 21 of 21, 20 of 20. The processor's tests, without a ticket.
- `python dates.py new`, `python stacks3.py`, `python stacks4.py`, `python runs64.py`
- `python read2.py` and `python read3.py`, each with a ticket and a slot, under two minutes each

Not run: the desktop, a capture with a retake, a real file, a build, the whole suites. The made stacks,
the pictures and the source copies are deleted again. The scripts and `log/` are kept.
