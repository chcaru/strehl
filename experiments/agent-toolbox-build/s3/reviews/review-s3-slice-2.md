# Slice 2, `vote`: WAIT FOR A USE. The code is right; its clock should go to main now, without it

Read: ec458cef6 against main 4abc586fd, program `strehl-v3.exe` (b39ba4a0e530). Main moved to
996c4c3b0 while this was read. Everything below was run by the reviewer unless it says otherwise. The
probes are `votes.py`, `clock2.py`, `door2.py`, `cure.py` and `instead.py` in the reviewer's folder.

In short:

- **Bytes, exclusion and sums hold**, with probes that are not the author's.
- **The driver is as safe as after slice 1.** That rests on the count of steps in one piece and no
  longer on the clock.
- **No use is shown.** What the record calls the use of `vote` is on main already, without a rule:
  `fold(w, planes=...)`. At six pits it gives the figures of the author's best vote, to two decimals.

If it is merged all the same, nothing in the engine has to be mended first. Seven lines of text and
one test do (section 5).

## 1. The new clock

**Can a rule's own time be booked as waiting? Yes** (DERIVED from `Hold::own`; the sizes from
`clock2.py`, numbers alone, others' work drawn at random). After a slow piece up to three waits are
looked at, and the longest is taken off. On an idle card nothing is lost. Behind other programs'
pieces of up to 1 s a rule of 32 s a plane was booked at 13 to 26 s. Then the next piece grows where
slice 1 would have made it smaller: the longest piece goes from 0.21 to 0.80 s, at the author's
slowest rate.

**Is the driver safe? Yes** (DERIVED for the bound, ARGUED for the rates). No piece has more than 2e9
steps, whatever the clock says, in the trial too.

| Rate, seconds a step | From where | 2e9 steps |
| --- | --- | --- |
| 1.5e-12 | dearest text that the door lets in, MEASURED in the first review | 0.003 s |
| 1e-10 | the text that lost the device, which the door refuses | 0.2 s |
| 4e-10 | the author's slowest | 0.8 s |
| 1e-9 | needed for the 2 s of a reset; nothing near it was seen | 2 s |

No probe that could hold the card was run. The piece that does nothing carries no work of the engine,
and is sent only after the rule's own piece has ended.

**The texts of the first read** (MEASURED, a window without its planes, so that nothing reaches the
card). `lost-the-device.wgsl` is refused by the length of its tables, as `bounds` and as `vote`.
Refused too: eight tables of 256 bytes, 40 reads in each of the two functions, 70 reads behind an
`if`, a loop, a kept count, the engine's own buffers, and `bounds` asking for `h.weight` or
`h.detail`, also by a copy.

**Cheap in the trial and dear in the fold: yes, and a plain rule is like that** (DERIVED). The trial
runs before any plane is in. So a vote is asked there with `h.weight` 0 and `h.detail` 0 everywhere. A
text that works only `if h.weight > 0.0` is tried on its empty branch. The 4 s say nothing of it, and
"the rule's time" that is printed is too small. A text dear only on some planes is the same: the trial
shows plane 0. A text dear only on some rows is met by the pieces, as in slice 1.

**The worst case for a window** (DERIVED). By the letter 182 planes at 60 s are three hours, and
nothing in `fold` ends it for time. By the steps it is far less, for a plane has at most 1.3e11 of
them in the widest kept window: 0.2 s a plane at the dearest rate that the door lets in, so half a
minute for 151 planes, and 33 minutes at the rate of the lost text. On a busy card the waits come on
top. The caller's box still ends the program when the caller ends; `pace` was not changed. It is no
limit of time.

**This mend belongs on main whatever becomes of `vote`.** Slice 1's clock, which main has, stopped a
good `bounds` rule in its trial: 1,028 samples "took" 1.27 s (the author's log, read). `own`, `timed`,
`BUSY` and their two tests do not need `vote`.

## 2. Bytes and exclusion

MEASURED through the program. The window is the reviewer's own: 12 planes with random drawing at every
size, 1000 x 1250 pixels, two half-stacks, the averaging gate left out. Three recipes: plain, the haze
switch, and the haze switch with the join `untied`. All held in all three.

| Line | Asked | Must fail, and did |
| --- | --- | --- |
| No rule | the bytes of main's program | |
| A vote of 1 | three texts, one of them `3.0 + h.weight + h.size`: the bytes of no rule | one plane at one size at 0.99 |
| Never there | planes silenced and kept from the bounds: the bytes that **main's program** gives for a window which never held them, two sets of planes | all in; not kept from the bounds; let in at 16 px alone |
| Place | one set silenced left of a line and another right of it, by `h.x` and by an array: far from the line each side is main's fold without that set, to the bit | the line itself |
| One share for all | a power of two that changes from place to place, no haze switch: the bytes of no rule | |

The kept scarab too: main, this program, and this program with a vote of 1 give one sum, with its own
recipe and with the haze switch.

**The sums by hand.** Soft shares from a wave in `h.x`, `h.y`, `h.plane` and `h.size` times a random
array, worked out in numpy on the bench's own merge: 0.0015 DN at 99 % of the values, 0.008 at all.
With the array two pixels off it is 27 DN, without the vote 115. "To the byte" for soft shares was not
redone: the author's test does that against the processor's own numbers, and it was read and not found
wanting.

**No rule costs nothing** (VERIFIED by reading). `fold.wgsl` is main's file. Without a rule the fold
records the same work in the same order, makes no pipeline and no buffer more, and asks one `Option` a
size.

**`pit-review` ran to its end** on the author's build: 24 of 24 stacks, no sum apart, 558 s in one
part. `test-history` was not run.

## 3. The honest part

**The order.** The author's logs bear the claim out. The first flat fold stopped before the wing's
table was written, and no line, place or array of the record changed after its commit. **One thing is
not said.** `flat.py` as committed "before any voted fold" foretold a factor of 1.00 for both votes
and for their placebo, so the line could not fail by the wing's vote. After that was seen, and before
any voted fold, the arms and the placebo were replaced by harsher ones and the halves were added. That
was right to do. The record has to say it: line 5 was seen to fail by another vote than the wing's.

**Said more strongly than the results allow:**

1. "Any vote that keeps the far planes' light out of 16 px and up mends the wing", in the record and
   on the page. Two arrays did. It is a guess (ARGUED), and it has no label.
2. "No piece is over 0.26 s at any rate that was seen." True on an idle card only (section 1).
3. "Under 2 the plane has no weight, but for the large sizes in the dark." On the scarab such weights
   are most frequent at the small sizes: 0.8 % of all weights at 4 px, 2.4 % at 8, 0.5 % at 16, 0.07 %
   at 32 (MEASURED).
4. "Its use is to ask: which planes' light is it that spoils a place?" See section 4.

**The pits were not held against their own cure.** Line 8 asks that at the wing; the table of the pits
has no such column. MEASURED now, strength / likeness by the author's judge and arrays:

| Place | today | the cure, `two-reads` | `vote`, eye | `alone`, eye | no rule, `planes=` 9 round the eye's |
| --- | --- | --- | --- | --- | --- |
| 4137,4517 | 0.14 / 0.55 | 0.21 / 0.58 | 0.43 / 0.92 | 0.85 / 0.99 | 0.85 / 0.99 |
| 3960,4561 | 0.29 / 0.43 | 0.31 / 0.48 | 0.52 / 0.87 | 0.92 / 0.98 | 0.92 / 0.98 |
| 3889,5698 | 0.24 / 0.40 | 0.31 / 0.73 | 0.47 / 0.84 | 0.86 / 0.98 | 0.86 / 0.98 |
| 3950,3940 | 0.44 / 0.72 | 0.49 / 0.83 | 0.48 / 0.82 | 0.53 / 0.84 | 0.53 / 0.84 |
| 4500,4720 | 0.19 / 0.79 | 0.19 / 0.80 | 0.59 / 0.95 | 0.88 / 0.99 | 0.88 / 0.99 |
| 4190,5240 | 0.38 / 0.33 | 0.93 / 0.91 | 0.43 / 0.74 | 0.95 / 0.98 | 0.95 / 0.98 |

- At four of these six the pits' cure does little and the planes near the eye's do much. So the
  finding that the average is what loses these pits stands, and it is the best thing in the slice.
- It needs no rule. The last column is main's program and main's `fold(w, planes=range(k - 4, k +
  5))`.
- The judge is the plane that was asked for, so high figures are in part a circle, as the record says.
  The crops of 3889,5698 and 4500,4720 do look better. No finished picture was made.

The crops bear out the record on the wing: green and grey veils and a straight seam by the array.

## 4. Should it be in the engine now?

**No: wait for a use.**

- *The contract.* Ledger rule 57 asks for a gain in a finished picture before code enters the engine.
  This slice was honest enough to show there is none yet that the cure or `planes=` does not give.
- *What only `vote` can do*: one share for each place and each size, and soft. No picture that needs
  it was named. For a few places, fold twice and mix the two with a soft mask.
- *What it costs main.* At run time nothing without a rule. Memory only with one: about 1.3 numbers a
  sample. Compile time was not measured; the crates grow by 1095 lines and lose 204, tests among them.
  The price is upkeep. Three hooks lie in the inner loop of the fold: before each size's sums, a
  second order for the ground's weight, and a scaled copy of the evidence in scratch memory. Every
  later change to the weights, the haze rule or the ground has to keep "a vote of 1 is no rule" and
  "silenced is never there" true beside it. `two-reads` is refused beside a rule for that reason
  already.
- *What waiting costs.* Little. The branch keeps the code, its tests and this review. It comes in on
  the day a place needs one share here and another there. Slice 5's third cure, "a middle size only
  from a plane that also shows detail at the finest", may be that day. It should be drawn in `replay`
  first.

**Slice 3, in three lines:**

1. `share` should wait too: "this plane is not here" is what `planes=` does, in the plain mean as
   well.
2. `share` is needed only where a plane must be gone here and present there, and the seam of two folds
   shows. Nobody has shown such a place. `give` waits, as the author says.
3. Better next: the pits above, by `planes=` and a soft mask, carried to a finished picture beside the
   cure. If the seam or the choice of planes fails there, that is the use that `vote` and `share` wait
   for.

## 5. If it is merged all the same

1. `scripts/bench/__init__.py` conflicts with main 996c4c3b0. Main's page of `fold` says "how the
   planes are weighed it cannot change", which would then be false.
2. The page and `rule_seconds_a_plane`: a vote is tried with weight and detail 0, so the time told may
   be too small. Or try it twice, once with weights and detail set to 1 and 8.
3. The page: 60 s are for one plane, and nothing ends a fold for time. Say the total.
4. The four sentences of section 3, the change of `flat.py`, and the cure's column in the table of
   pits.
5. `test_a_silenced_plane_leaves_no_haze_mark` asks one thing twice and would pass with the haze mark
   left in. With `planes=` it can ask the real thing, where no place is left without a weight.
6. The page of `fold` shows a hard step from 16 px up as its example, and the README warns against
   that.
7. To weigh, not to mend: 5e8 steps in a piece for 2e9 would hold the longest at 0.2 s with any clock.
   The price is 45 s a plane for 13 with the dearest texts behind others' work (`alt.py`, numbers
   alone).
