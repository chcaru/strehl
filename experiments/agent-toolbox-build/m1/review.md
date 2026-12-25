# Review of step M1: `peek`, `ask`, `asks`, `offer` as a page

By an agent that wrote none of it, on the lane's branch merged with main. **`ask`, `asks` and `offer`:
fit to merge once three small things and the sentences below change. `peek`: fit once its page and its
printed answer stop sounding like an all-clear.** All is MEASURED unless it says otherwise, by the
scripts in [`review/`](review/), on made pictures; `peek` read five real stacks once each.
## Three things in the code, and a smaller one
1. **A chat that cuts after the first line loses the painting in silence.** `Offer 1: B` reads the same
   whether he painted or not: 8 of 8 drawings gone, nothing said. Cure: the page writes `Offer 1: B,
   painted`, and `read` says so when no painting came with it.
2. **An empty answer settles a request.** For a box left empty the page's text is `Request 5: ...`;
   handed in, the request leaves `asks(S).shots`. Cure: `...` alone is no answer.
3. **"None of them", typed, leaves the offer open**, though the page's own button says it. Cure: take it
   as `none`.
4. Smaller: he paints on B, goes back, takes C: the strokes stay and the text says "painted on C". Cure:
   the sheet names the version that was painted, or the strokes go when the letter changes.
## (a) The painted answer (`painted-probe.py`, `exact-probe.py`, `telephone-probe.py`)
- Eight drawings, 54 million pixels. In exact geometry the packing changes at most **0.0115** of what
  was painted (a dot of 3 px). "A share of what was painted" is the honest reading of 0.02 (one point of
  the glass was 4.3 px).
- Twelve ways of a chat: nine bring every drawing back whole; a name or an hour before each line, and
  raw HTML, are called damaged. **15,784 texts spoiled by chance: no wrong mask, none passed in
  silence.** A damaged text gives no mask.
- Place: three dots found by eye in a screenshot, touched, read back through a turn, a crop and a
  margin: at most 1.8 px off in the upright master. A wing takes 4,804 signs: a chat that splits long
  messages spoils it each time (ARGUED).
## (b) What leaves the house (`door-probe.py`, `odd-probe.py`)
- 21 files. 16 refused, nothing on disk: captures, programs and a zip under a picture's name, a linear
  RAW, a capture as a TIFF's sub-image, a master. 5 real pictures let in, with a capture behind them, a
  second image, or tags full of private words: drawn anew, none of it is in the page or in the offer's
  JPEGs.
- **Words are less safe than the page of `offer` says.** Through went `2026-12-24`, `A7CR-55-012-34`,
  "51 deg 28 min north", `example.com/x`. **And a finished file's name is its label on the page.**
- The script asks nothing of the network, and its own rule forbids it; it keeps nothing. Clipboard
  refused: it still copies, or says how. Script off: question, letters and pictures stand. The owner's
  page: 12 JPEGs without tags, no path, no day, no long number.
## (c) The answer on disk, and the history (`door-probe.py`)
- 27 texts read back by another process: 26 unchanged, one refused as another offer's. `C.` and `(B)`
  choose; "the third", "B or C", a Cyrillic letter, 2,000 signs choose nothing. Nothing is guessed.
- 31 of 31 lines are an agent's tries. A bare `undo` skips them, another agent cannot drop one, none can
  be held, a step that rests on one can be undone: no person's step, and no shield.
- `person`, `the person` and `Strehl` are refused as authors, **`its person` is taken**: no right
  gained, but the history then shows that name on an agent's line. Refuse it too.
## (d) At a telephone's width (in an iframe, by made touches)
- 390, 360, 320 px: no button under 63 x 48, none outside, no word cut. Five versions and a question of
  227 signs leave the picture 409, 209 and 125 px of 760, 560 and 500.
- **On its side, 760 x 340, the picture is 128 px high** and *Copy* must be scrolled to. No blocker. Not
  tried: a real hand, Safari, Firefox.
## (e) `peek` (`peek-probe.py`)
- Five stacks, 10 questions: 6 right, **1 false** (Cyphogastra's antenna), 3 doubtful (wing rims that
  can be seen). Every cut side was named.
- Plants on 14 parts of three beetles. Asked about: **even fade 4**; fade over the outer half 2; outer
  half at 0.12 of its light 6, at 0.06 8, **at nothing 3**. **The record's "0.12 and 0.06: named" holds
  on the scarab it was built on (4 and 6 of 6), not on Cyphogastra (1 and 1 of 7).**
- A leg swung, stiff, until it touches another: 9 of 10 raise a false "no partner"; as far without
  touching, on the scarab, 5 of 23.
- **Judgement: it may go to main.** It writes nothing, decides nothing, and is right about cut sides.
  The danger is its silence, which reads as leave to shoot. With sentences 1 to 6 it is honest.
## (f) Sentences to change, word for word (13)
1. `peek`, When: "... does everything lie in the frame, and is a leg or an antenna missing?" Then: "cut
   sides, a part with no partner, some lost ends."
2. `.lost_ends`: "some of the ends that fade out, and rims ...".
3. Cannot, for "See what no shot shows ... begins to fade": "Find every part that melts: a leg that
   fades evenly was asked about in 4 of 14 tries, one whose outer half is black in 3. No question proves
   nothing: follow every leg in `.picture`. Tell two parts that touch apart: it may ask for a partner
   that is there."
4. Printed: "Places seen to melt into the ground: none. An even fade is often missed."
5. Printed, for "Nothing to ask.": "No question, which is no proof: follow every leg in .picture."
6. `.pairs`, add: "A part has `root`, `tip` and `length`, in pixels. A short one is asked about only
   under two fifths of its partner."
7. `offer`, Gives: "Only a letter or a name that stands alone chooses; "none" alone settles it without a
   choice."
8. `offer`, Cannot: "nor a path, a number of seven figures or a position in figures: it refuses. It does
   not know a day with hyphens, a serial number with letters, a place in words or a person's name: read
   your words before they go."
9. `offer`, pictures, add: "A finished file's name is its label on the page: rename it first."
10. `offer`, add: "The letter of a damaged text still chooses. A text cut after its first line gives the
    letter alone" (the second falls with cure 1).
11. `ask`: "any words settle it, even the "..." of an empty box" (falls with cure 2).
12. `asks`, Changes: "nothing of the photograph. An answer that its history has not got yet goes into
    it." Gives: "`.open` are the rows that no answer has settled".
13. Script off: "enlarge the places below them: they hold true pixels"; the page fits them to its width.

The four examples run as typed. **(g) Left out:** all fairly, each refused by name with a way round.
## (h) Tests
`test-help` 55, `test-bench-m1` 33, `test-history` 27, `test-bench` 22, `test-bench-p1` 48, `test-shelf`
64: all pass; `shelf.py --check` sound; first screen 45 lines. Over 104 columns: `README.md` 19 lines,
`checks.md` 30. The flaky test passed 8 of 8 here; shown on purpose, `unlink` fails while another
program has the ticket open and `pace.away` succeeds. The mend: `pace.away(self.queue / n)` for
`(self.queue / n).unlink()` there, and in the two tests after it.

# Second read: the author's answer, commit e2459f73c

**Fit to merge, `peek` included, once two sentences change; no code need change.** Read as a diff; run
from an unpacked copy, with `peek-probe.py` counting more strictly than before and the other probes
widened. MEASURED unless it says otherwise.

1. `offer`, Cannot. "a day in figures or with its month" is false: "24 December", "Dec 24th", "24/12",
   "24/12/26" and "Dec 2026" went onto the page; only a day with its year in full is stopped. And six
   bare figures, which the record names as not known, are not named where a user reads. For "Your words
   it reads ... before they go": "Your words it reads, and refuses what it knows: a path, a folder's
   name with figures in it, a day with its year in full, seven figures in a row, a word with five
   figures or more in it, most positions in figures, most web addresses, and what private.txt holds. It
   does not know a day without its year, six bare figures, a person's name, a place in words, or a
   number spelt out: read your words before they go." The record says the same thing under "What `offer`
   promises" and changes with it.
2. `peek`, Cannot. Its When asks "is a leg or an antenna missing?". Add: "Find a missing part without a
   middle line: of a weevil new to it, in made shots, it asked for no leg of three that were taken away,
   one at a time, and said "I cannot tell". Where it says that, count the parts yourself."

## What was tried
- **The three code changes hold.** `C, painted` alone, or cut in the word PAINTED: "THE PAINTING IS
  MISSING", 8 of 8 drawings, no mask. 15,785 texts spoiled by chance: no wrong mask, none passed in
  silence. The empty box in six forms: refused, nothing kept, still open. "None of them" in four forms
  settles; "None of them, but B is close" does not. A new page's line cut to `Offer 1: C`, before the
  word "painted", still passes in silence: rare, no blocker.
- **The page he has:** unchanged by its SHA-256, 3f76d99e8673. A copy of it, painted on by touches,
  gives the first form, and that is read. Its first line alone: "ask him".
- **Strokes by version:** `C, painted on B`, then `C, painted on B and C`; `mask_on` gives each its own,
  and None for A. Place as before, at most 1.8 px off. On its side the picture is 340 px high, *Copy* on
  the glass.
- **Names:** `person`, `the person`, `its person`, `my person`, `Strehl` refused, in any case and
  spacing. `the owner` and `a person` are taken. It gives no right; ARGUED, no blocker.
- **Files:** the same 16 of 21 refused. A file's name is on no page, in no file's name, for `offer` and
  `ask`.
- **The seven sentences in the author's words:** 1, 3, 4, 5, 6 and 10 are true to the code; 8 is number
  1 above. `peek`'s figures for 15 parts are mine to the last one: 14, 12, 15, 12, 10, and 10 at 0.3.

## An animal that `peek` was not tuned on
The two folders of finished pictures hold none: all are of the three beetles or the dragonfly; the
"Sternocera" is the black jewel beetle. The repository holds a whole weevil, 2,376 px wide.
`unseen-probe.py` made seven shots of it, with a dome of depth, blur, a ground and noise. **They are no
capture: the depth and the blur are mine.** Three blurs, for the true one is not known:

- Whole, 5 px of blur: one question, no middle line. 9 px: three. 14 px: fourteen, eleven of them rims
  that my blur made. In all three "the bottom side cuts it", with a foot close to the side and not cut.
  At 9 and 14 two false ones: a partner that is there, a short leg that is whole. Antennae lie on the
  legs.
- At 9 px, of 4 parts: even fade 3, outer half fading 3, outer half at 0.12 of its light 4, at 0.06 3,
  gone at once 1. At 5 px, of 6: 4, 4, 4, 3, 0. So fading ends carry over, less well than on the
  beetles.
- **A leg taken away whole, with the antenna that touches it: asked for in 0 of 3, at 9 and at 14 px;**
  the middle line goes with it. On the three beetles: 11 of 14, and in two of those misses both hind
  legs went at once, for their feet touch.
- A full frame of star sand, new to it too: "I looked for nothing here". Right.

**Does it say what it cannot see?** Yes: under every answer, and on its page with figures. It never
gives an all-clear. Sentence 2 is what is missing. On a real capture of a new animal it is still NOT
SHOWN.

## Tests
`test-help` 55, `test-bench-m1` 41, `test-history` 27, `test-bench` 22, `test-shelf` 64 pass (one of
them wants a git repository and was run in the worktree), `shelf.py --check` is sound, first screen 45
lines, no line over 104 columns. `test-bench-p1` 48: once
`test_a_lock_that_is_no_longer_ones_own_is_left_alone` failed, its 3 seconds for a start run out while
my probes filled the processor; the 13 tests of its class then passed 3 of 3 alone. The four examples
run as typed.

**Owed after the merge:** `peek` on a real capture of an animal that nobody here has seen, and on one
that lacks a leg; a real hand, a real chat, Safari, Firefox; more than 3 seconds in that one test.
