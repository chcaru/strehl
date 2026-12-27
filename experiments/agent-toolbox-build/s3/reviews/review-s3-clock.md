# Review of the clock alone: `impl/tb-s3-clock`, head 36a83930e: **MAY MERGE**

Five commits from 6568ebd86. Read whole: `rule-fold.rs`, `rule-trial.rs`, the rest of the crates' diff,
the card tests, the page and the record. Run: the author's `strehl-v4.exe` (da8e25cf9a4b) against
main's program of 4abc586fd, and the card tests of `bin\mg4`. One card, one driver, 2026-12-26. No
probe of mine went over 0.02 s a plane. My scripts: `clock5.py`, `ways5.py`, `ways6.py`, `edge.py`,
`dead.py`, `doors.py`. What they said: `clock-logs/`.

Nothing here makes the driver less safe on this PC. Three things are owed: I, J and K at the end. I is
a real mistake: the trial still tells too little for a text with branches. It is far better than main,
which told nothing at all, so it does not hold the merge up. The page's words on it should be put
right.

**Why so many lines.** 572 of the 1292 are the new trial text, some 200 of them its tests. 252 are card
tests. The clock itself is some 100 lines. No line of `fold.wgsl` or `third-party` is touched.

## 1. The card's clock: right on this card, and it fails safe but for one case

- **The period is the device's own** (VERIFIED, by reading): `get_timestamp_period()`, nanoseconds for
  a tick, times 1e-9. wgpu takes it from the driver's limits.
- **My own probe, against the wall and not against the author's test** (MEASURED, `clock5.py steps`).
  Two texts with the same number of steps, so with as many pieces and as many waits. One goes through
  its own memory, one only multiplies. Whole folds of the kept scarab, 182 planes, the least of three
  each:

  | Steps | Dearer by the wall | Dearer by the card's clock (told in whole ms) |
  | --- | --- | --- |
  | 983 | 1.65 ms a plane | 2 ms |
  | 3874 | 6.04 ms a plane | 7 ms |

  A clock that did not wait would have said 0 for both. The author's own test passes here too: 21.7 ms
  by the card, 27.1 ms by the wall.
- **Where it falls back to the wall clock** (VERIFIED, by reading): a card without timestamps; a device
  made before the rule was named; a period of 0 or no number; a stamp that went round or back; a
  reading of exactly 0; a reading over the wall's; a buffer that cannot be read. In all of them the
  whole wait counts, as on main. The program says so in its line on the time.
- **The one case that passes: a clock that says nearly 0, but not 0.** That is the fault of 1f7be79c8.
  The program believes it, and nothing at run time would notice. What then still holds (DERIVED,
  `dead.py`):

  | A step takes | Main | This branch, clock dead |
  | --- | --- | --- |
  | 2e-13 s, the dearest here (MEASURED) | through | through, longest piece under 1 ms |
  | 1e-10 s, the text that lost the device | refused | through, longest piece 0.2 s |
  | 4e-10 s | refused | through, longest piece 0.8 s, 32 s a plane |
  | 1e-9 s | refused | through, a piece of 2 s: the driver is reset |

  So a dead clock is a danger only on a card some 5000 times slower at a step than this one. The size
  of a piece and the 20 minutes hang on no card's clock. See J.

## 2. (a) Own time booked as waiting: mended, but its test proves only arithmetic

The test in numbers hands `own` the piece's true time as the card's reading. Then "booked" is that time
by its making: it could not come out otherwise. It fails on the old code, so it guards against going
back. It does not show that the card's clock is right. My case of 32 s a plane, on this build: 32.25 s
of its own, 32.25 booked (MEASURED, the same test). On the card no text that the door takes comes near:
the dearest needs some 0.02 s a plane. What does show it on the card is the busy test: 0.0005 s alone,
and 0.0005 s told while 4.8 and 5.9 s went by behind another program (MEASURED, run again). With the
probe in part 1 that is enough. The record says "only in numbers", which is honest.

## 3. (b) The trial: every side is taken, but a side that few pixels take is told too cheap

Ten ways to hide the same lines from plane 0 and size 0 (`ways5.py`): `if`, `&&`, `||`, `select`, a
function on one side only, five deep, ten in a row, a `switch`, an early return. None is told as free
any more. Reads that lie together on plane 0 and far apart later differ by nothing that can be
measured.

**But the figure is too low, and the more ways the lower** (MEASURED, `ways6.py`, 66 lines through a
rule's own memory, some 3,400 steps, three folds each by turns):

| The lines stand | The trial says | The fold takes, by the wall |
| --- | --- | --- |
| in the open | 6 ms a plane | 6.0 to 7.1 ms |
| behind one `if` | 4 ms | 6.0 to 6.6 ms |
| as the last of 8 ways | 2 ms | 6.0 to 7.7 ms |
| as the last of 31 ways | 1 ms | 6.6 ms or more |

The record says "the group takes as long as all lines together". That holds for sums. It does not hold
for memory: where one pixel of 32 goes through it, the card moves a 32nd of the data. So the trial can
be some six times too low here, and 32 times at the worst (ARGUED). On a card with narrower groups it
is lower still.

What it can do: a rule may be let in that takes six times the 4 s a plane. The fold then stops it at 60
s for a plane, or at 20 minutes. The driver is safe: at the most steps the fold's first piece is an
eighth of the trial's largest, so even at 32 times it takes about 1 s, and the pieces after it are
timed (DERIVED).

**The door** (MEASURED): 80 texts to both programs. Main refuses 69. This one refuses the same 69 and
four more, the long chains of `else if`. None is looser. `lost-the-device.wgsl` is refused.

## 4. (c) The end after 20 minutes: clean

MEASURED on the scarab with `--rule-minutes`: at 0.03, 0.06 and 0.09 minutes the program ends with 1
and its own message, and leaves no file. At 0.12 the fold is whole. The next fold without a rule gives
the bytes of the one before. The count of what the rule did asks for the stop once more, after the
finish and before anything is written, so a stopped fold is never taken for a whole one (VERIFIED, by
reading). 0, -1, `nan`, `inf` and 180.1 are refused. Through the toolbox a stop is an error and there
is no merge. The time is looked at after a piece and before a plane, so one wait for another program is
not cut short.

## 5 to 7

- **5. No rule is main's bytes** (MEASURED): my own window of 12 planes, card and processor, each with
  the defaults, the haze switch, without the gate, and with the join untied; and the scarab on the
  card. All pictures the same. A rule that admits all gives them too; one plane kept out gives others.
- **6. F, G and H are in.** F: the fold before the join now has the same noise. G: the page of `fold`
  says that nobody has looked at such a picture. H: the refusal names `finish(w, light=a)`.
- **Card tests, run again:** `pit_review` passed, 477 s, nothing apart; `rule` 10 of 10; the rule's
  tests in `strehl_gpu` 26 of 26; `test-bench-rule.py` 9 of 9. `rustfmt` finds nothing.
- **Before the merge:** `clippy` on the two crates, which the record does not name. `byte-freeze` once
  in the merged tree is enough. Compose, studies, measure and history have no new line in their way
  without a rule.
- **7. The driver: as safe as on main on this card.** Safer: a dear side is seen before the first
  plane, and a fold has an end. Looser, in numbers: 60 s for a plane where main has 4; a piece doubles
  below 0.125 s where main asks 0.0625; the card's word is taken against the wall's. The most in one
  piece, 2e9 steps, is main's own.

## Owed

- **I. The trial.** Let a whole group go one way, ask once for each way, and add the times up. That is
  not too low (ARGUED). Until then the page and the record must not say "hides nothing from it" and
  "as long as all lines together": say "a side that few pixels take can be told up to 32 times
  too cheap".
- **J. The clock.** `the_cards_clock_waits_for_the_piece` is an ignored test. After a new driver nobody
  runs it. Name it in the list of what is run after a driver's update, or let the program time one loop
  of its own before a trial, and go by the wall where the card says less than half.
- **K. One too many.** The page says that over 31 `else if` are refused. 31 are refused already, 30
  pass (`edge.py`). 31 cases beside a `default`, and 31 deep, pass as it says.
