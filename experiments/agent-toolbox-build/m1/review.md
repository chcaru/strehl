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
