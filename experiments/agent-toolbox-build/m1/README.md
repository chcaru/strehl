# Step M1: `peek`, `ask`, `asks`, and `offer` as a page for a telephone

Row M1 of [the design](../../../docs/proposals/2026-12-agent-toolbox-4.md), section 15. The checks were
written and committed first: [checks.md](checks.md); since then only its section F was added, before
round two, and its tables became lists. Built from Python and one page; no program was built, no rig was
touched, nothing was sent by this lane. The engine only read shots, through `strehl probe` and `strehl
shots`, under the PC's lock.

Two rounds. After the first an independent review read the step; the second mends what it found, and
`peek`, which had failed the first sentence of the row. All figures are MEASURED unless it says
otherwise.

## What was there

- `scripts/bench/offer.py` (step P1): one JPEG a version, `choice.json`, `row.read(text)`. Only a letter
  or a name that stands alone chooses. Kept; its tests still pass.
- `scripts/bench/history.py` (step P2, part one): `tried(...)` writes a line that changes no picture,
  signed by an agent; nothing there signs as a person. An answer uses that, kind `answer`.
- `experiments/agent-toolbox-2/director/`: `verdict.py` finds an outline from fine detail over the
  ground's noise, and the runs where a side cuts it. Both went into `peek`. Its finding that one shot
  never shows the outline and seven do is why `peek` takes seven. `cells.py` gave the cell of 16 pixels.
- `experiments/agent-toolbox-4/invent-outputs/`: a page whose painted answer came back as strokes. The
  idea of sending the path of the finger is from there; the text, its check sum and the page are new.
  Its warning that some telephones open such a file without its script is why the page still asks
  without one.
- This week's offers sent by hand (`experiments/agent-develop-2026-12-24/`): sheets in one frame, a
  question, a letter back. The page keeps that form.
- `strehl shots` (made for `lost`): reads named planes of a stack. `peek` gives it a placement that
  moves nothing, so a stack needs no map and no rig.

## What was built

- `scripts/bench/page.html`, `page.py`: the page and its script; the packing into a weight; the three
  doors before it leaves.
- `scripts/bench/painted.py`: a painting as text, and back into a mask.
- `scripts/bench/offer.py`: `out=`, `paint=`, `at=`, `plain=`, `mb=`, finished files; `.mask`,
  `.mask_on`, `.painted`, `.open`, `.page`; `asks` widened.
- `scripts/bench/ask.py`, `peek.py`, `shots.py`: the two calls of "The stage", and what reads the shots.
- `scripts/test-bench-m1.py`; `peek_runs.py` here: the tests; the plants on real shots.

**The road of an answer.** He taps through the versions, presses *Take C*, paints if he likes, presses
*Copy*, pastes. Or he types `C`. Whoever reads the chat calls `asks(S)[-1].read(text)`. The page's text:

    Offer 1: C, painted
    PAINTED
    05YSN Z7V8E P35Q2 104J0 N55Q0 754QN      figures and capitals without I, L, O, U
    END OF PAINTING

What travels is the finger's path, each stroke with the version that lay under it, a CRC-32, the offer's
own mark and the frame's size. Refused: a picture as text (hundreds of kB), a file attached (a second
road, which a telephone hides), a link (a network).

## The checks of sections A to E

`python scripts/test-bench-m1.py`: 41 tests, with `BENCH_PROGRAM` and `BENCH_HISTORY` named; without
them, without Node or without Edge the tests that need them say NOT RUN. Each holds its failing input.

- **A1 cut sides: PASS.** The whole scarab cropped by 30 cells: *left*, alone. Whole: none.
- **A2 melting parts: PASS on plants in round two**, IN PART in round one. See `peek` below.
- **A3 no partner: PASS.** One antenna, one front leg, one middle leg painted out: each asked for, on
  the right side.
- **A4 whole animal, A5 cannot tell, A6 it asks: PASS.**
- **A7 no rig: PASS.** Two planted files are found. `peek` and `ask` run with sockets and ports shut.
- **B1, B2 one word: PASS.** Read by another process, unchanged. Six answers that name no version are
  kept and choose nothing.
- **B3 history: PASS.** A line by who handed it in, "Ada said: B", once. Without the program: on disk,
  says so, the line comes later.
- **C1 captures, programs: PASS.** 16 files, eleven of them under a picture's name: refused, nothing on
  disk. By the review's own files: 16 of 21 refused, and the 5 let in were real pictures, drawn anew and
  clean.
- **C2, C3 private things: PASS for what is promised**, see "What `offer` promises".
- **D1 painted, 0.02: PASS.** Worst 0.0091, the dot on one eye; strokes 0.0043, wing 0.0011, off the
  edge 0.0038, rubbed 0.0057. The review's own drawings: at most 0.0115.
- **D2 through a chat, D3 damaged, D4 another offer: PASS.** Eight ways of spoiling give the same
  strokes; 2,950 spoiled texts are all called damaged. The review's 15,784: no wrong mask.
- **E1 weight: PASS.** Cap 6 MB, a real picture of 54 million pixels: 5.3, 5.7 and 4.9 MB for two, three
  and five versions. Alike in quality it would be 3.1, 4.7 and 7.8 MB.
- **E2 alike, E3 true, E4 without its script: PASS.** One pixel aside is found out.
- **E5, E6 the page: PASS.** 390 px wide, no button under 44 px, painted by touches in Edge: 0.0046.

The 0.02 is a share of what was painted, not of the picture: `checks.md` says why, and a test shows that
the other reading lets a lost dot pass.

## `peek`, round two

**What was wrong with round one.** Two of its three legs that "fade to nothing" did not: they ran out of
the darkened box and ended in full light. The one that did was missed. The antenna of the Cyphogastra
that was "missing" does not touch the leg, as this record said: it curls back to the head, and the
ground inside the hoop was filled.

**What tells a fading end from a whole one**, out of the few shots:

- The fine detail along the part. At a whole end, however dark, it stays; at a fading one it runs down
  to about a quarter of what the rest has (0.38 is the line).
- The light. Just beyond a whole end 1 to 2 % of the end's light is left. This alone may silence a
  question, and only where the end is also at least half as bright as the rest of the part.
- The same is asked of a broad part's rim against what lies deeper in (the wing).

**The false "no partner"** had two causes. An oval has two middle lines, and a leg that lay aside turned
the line by 90 degrees: a long body now has its line along it. And two parts that touch are one piece:
before a partner is missed, the skin that stands there is counted.

**The checks of section F** (`peek_runs.py named`):

- **F1 to F6, six fading parts: 6 of 6 found**; as round one left it, 2 of 6. F5b, the antenna gone
  within three cells: missed, as its page says.
- **F7, the dark and whole leg** at 0.4 and 0.3 of its light, on two animals: silent.
- **F8, a part that touches another, and its mirror**: silent, both. Painted out, and its mirror: asked
  for, both.
- **F9, the seeds**: "The frame is full: there is no ground to stand out from. I looked for nothing
  here: not for cut sides, not for lost ends, not for a missing part."
- **F10, false questions on whole animals: none clearly false, 3 to 5 doubtful, of 12, on six stacks.**
  Scarab 0 questions, black beetle 4 (four cut sides, right), Cyphogastra 0, dragonfly 4 (one cut side,
  right; three wing rims at 0.1 to 0.2 stops, doubtful: an eye can see them), seeds 0, the made beetle 4
  (two sides, right; two ends that the drawing blurs). What is right was judged by eye, ARGUED.

**Every limb** (the same rules, my own plants, `peek_runs.py limbs`), asked about, of the scarab, the
black beetle and the Cyphogastra together (5, 1 and 7 limbs), and of the made beetle (4):

- fades from its root: 12 of 13, made 4 of 4; fades from half way: 12 of 13, made 3 of 4
- its outer half gone at once: 8 of 13, made 1 of 4; painted out: 12 of 13, made 3 of 4
- evenly dark at 0.5 (must be silent): 0 of 13, made 4 of 4; at 0.3: 1 of 13, made 1 of 4

**The review's plants, made by another hand** (its `peek-probe.py`, unchanged but for the folder).
Before, on 14 parts, by the review; and now, on 15, for the curled antenna counts as a part:

- even fade 4, now 14 of 15; fade over the outer half 2, now 12 of 15; outer half at 0.12 of its light
  6, now 15 of 15; at 0.06 8, now 12 of 15; at nothing 3, now 10 of 15
- a leg turned until it touches another. The probe picks its turns by the outline that `peek` itself
  finds, so its own counts (9 of 10 in the review, now 5 of 7) are not of the same turns. On 13 fixed
  turns, run on both versions: a new false "no partner" in 11 before, in 5 now. Two of the five are legs
  that the plant tears off at the root
- a leg turned without touching: 29 of 89 asked about. 18 are right, for the turn took the leg over the
  frame's side; 11 are not (2 a missing partner, 3 a short part, 3 an end that fades, 3 a rim)
- **the price:** an outer half that is dark at 0.3, edge and all, is now called fading in 10 of 15. The
  review gives no figure for it before. A leg that ends in a much darker foot will be asked about.

**How far these figures go.** The numbers of `peek` were frozen three times. The first two were
committed before their runs; the third was committed a few minutes after its runs had begun, with the
numbers unchanged. So each whole animal was run once after each freeze, three times in all, with the
same 12 questions. The runs here are of the third. The first freeze was set on the scarab and the black
beetle and named 2 of 14 fades on the Cyphogastra and 2 of 8 on the made beetle: a rule of mine for ends
in full light silenced them. The second mended that, and so used the Cyphogastra up. The third moved one
number, how short a part must be to be called short. **All six stacks have been seen; no figure here is
the row's "an animal its author has not seen".** A fresh agent's animal is that test. All plants are
laid into the small copies, not into RAW files.

**What it cannot do**, and says on its page and under every answer: it misses some parts that fade, a
leg cut short by a third, a part gone at once within a few pixels; it may ask for a partner that lies
against something. It never prints an all-clear.

## What `offer` promises about words

- **Pictures:** a file is judged by what it holds. What goes on the page is drawn anew from pixels.
- **A file's name is no label.** The page shows its letter alone; `('the warm one', path)` gives it a
  word.
- **Words, refused:** a path from a drive, a server or a home folder; a folder's name with figures in
  it, if the folder is this photograph's own and its name has five signs or more; most ways to write a
  day with its year in full; seven figures in a row; a word of letters with five figures or more in it;
  some positions in figures; most web addresses; and the names in private.txt, where BENCH_SHELF names
  your shelf.
- **Words that go through all the same:** "24th December 2026" and "24 december 2026" (both refused since
  [qf-smallbugs](../../quality-fixes-2026-12-18/qf-smallbugs.md));
  `pics/new/one.tif`; five or six bare figures; "51.477 N" and "51.47, -0.12"; an address with a rare
  ending. MEASURED on 107 ways of writing these things.
- **Words, not known:** a day without its year, six bare figures, a person's name, a place in words, or
  a number spelt out. Its page says: read your words before they go.

## The review, and what became of it

- **A painting cut off after the first line** was lost in silence. The line now says `C, painted`, and
  `read` says that the painting is missing. For a page of the first form `read` says that such a page
  does not tell, and to ask.
- **`Request 5: ...`** is refused as the text of an empty box; the request stays open.
- **"None of them"**, typed, is the button.
- **Strokes made on B when he takes C:** the line says `C, painted on B`, each stroke carries its
  version, and `row.mask_on('B')` gives what was painted there.
- **`its person`** is refused as an author's name, with `the person`, `person`, `my person` and
  `Strehl`.
- **On its side, 760 x 340:** the picture stands beside the buttons, 340 px high instead of 128, and
  *Copy* is on the glass.
- **A page of the first form is with the owner.** Three texts that this very file writes are in the
  tests, and are read as before.
- **The thirteen sentences:** 2, 7, 9, 11, 12 and 13 as the review meant them, in words that fit the
  mended code; 1, 3, 4, 5, 6, 8 and 10 changed further, for the code behind them changed.

## The design says, I built

- "At three exposures", `.exposure`, `.clipped`: from a stack there is one. `.burnt` gives the share at
  the sensor's white. Refused until a rig takes the shots (M3).
- "It also reads a capture that is still running": not tried. `beside=`: not built; the page of `peek`
  says what to do.
- `ask(..., to='rig')`: refused, and says so. "Says first what the shots show there": not built; `lost`
  shows it.
- `offer(..., shoot=True)`: still not built. "The one without drawn parts among them": waits for
  `retouch`, which marks them.
- `paint=True` as designed, two versions; `paint='a sentence'` is mine: a second question on the version
  that he takes.
- "In your words" in the history: the line is signed by who handed it in and names who said it. Nothing
  here can sign as a person. The painting stands there as "[a painting]"; the whole text is in
  `choice.json`.

First screen: 45 lines still, 110 signs at most. Shortened: the line on `help(...)` joined the line
above it, the blank line under the title went, and "Not built yet" no longer names `tonight.md`.

## The page for the owner

Not committed: plain, mix, mended mix of the Cyphogastra; "Which one?", then "Paint where it still looks
wrong." The three files are those of [the record](../../agent-develop-2026-12-24/cyphogastra/README.md):
the mended mix by its SHA-256 (`5b5cf1891c082ae9...`, VERIFIED), the other two by name, size and frame
only, for the record gives no sum of them.

## Owed

- A real touch screen, a real chat, Safari, Firefox: NOT TRIED. Not known: whether his chat shows the
  file with its script, and whether *Copy* works there. The word alone works in every case.
- A real hand on the page: NOT TRIED either; the touches of the tests are a program's.
- `peek` on a real capture of an animal that nobody here has seen, and on one that truly lacks a leg.
  The second reviewer tried a weevil new to it, in made shots: it found no middle line, asked for none
  of three legs taken away one at a time, and said "I cannot tell".
- A first line cut to `Offer 1: C`, before the word "painted", still passes in silence: the painting is
  lost and `read` does not say so.
- `the owner` and `a person` are still accepted as an author's name.
- `test_a_lock_that_is_no_longer_ones_own_is_left_alone` (`test-bench-p1.py`) failed once for the
  reviewer, when its wait of 3 seconds ran out on a busy processor.
- By the engine: nothing.
