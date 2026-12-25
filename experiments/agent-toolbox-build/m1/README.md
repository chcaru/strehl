# Step M1: `peek`, `ask`, `asks`, and `offer` as a page for a telephone

Row M1 of [the design](../../../docs/proposals/2026-12-agent-toolbox-4.md), section 15. The checks were
written and committed first: [checks.md](checks.md). Built from Python and one page; no program was
built, no rig was touched, nothing was sent. The engine only read shots, through `strehl probe` and
`strehl shots`, under the PC's lock.

## What was there

- `scripts/bench/offer.py` (step P1): one JPEG a version, `choice.json`, `row.read(text)`. Only a letter
  or a name that stands alone chooses. Kept as it was; its tests still pass.
- `scripts/bench/history.py` (step P2, part one): lines go in through the program `strehl-history`.
  `tried(...)` writes a line that changes no picture, signed by an agent; nothing there signs as a
  person. An answer uses that, kind `answer`.
- `experiments/agent-toolbox-2/director/`: `verdict.py` finds an outline from fine detail over the
  ground's noise, and the runs where a side cuts it. Both went into `peek`, lengths turned into shares.
  Its finding that one shot never shows the outline and seven do is why `peek` takes seven. `cells.py`
  gave the cell of 16 pixels.
- `experiments/agent-toolbox-4/invent-outputs/`: a page whose painted answer came back as strokes. The
  idea of sending the path of the finger, not a picture, is from there; the text, its check sum and the
  page are new. Its warning that some telephones open such a file without running its script is why the
  page still asks without one.
- This week's offers sent by hand: found as records only (`experiments/agent-develop-2026-12-24/`):
  sheets in one frame, a question, a letter back. The page keeps that form.
- `strehl shots` (made for `lost`): reads named planes of a stack. `peek` gives it a placement that
  moves nothing, so a stack needs no map and no rig.

## What was built

| File | What it holds |
| --- | --- |
| `scripts/bench/page.html`, `page.py` | The page and its script; the packing into a weight; the three doors before it leaves |
| `scripts/bench/painted.py` | A painting as text, and back into a mask |
| `scripts/bench/offer.py` | `out=`, `paint=`, `at=`, `plain=`, `mb=`, finished files; `.mask`, `.painted`, `.open`, `.page`; `asks` widened |
| `scripts/bench/ask.py`, `peek.py`, `shots.py` | The two calls of "The stage", and what reads the shots |
| `scripts/test-bench-m1.py`, `peek_runs.py` here | The tests; the plants on real shots |

**The road of an answer.** He taps through the versions, presses *Take B*, paints if he likes, presses
*Copy*, pastes. Or he types `B`. Whoever reads the chat calls `asks(S)[-1].read(text)`. The page's text:

    Offer 1: C
    PAINTED
    05YSN Z7V8E P35Q2 104J0 N55Q0 754QN      figures and capitals without I, L, O, U
    END OF PAINTING

What travels is the finger's path, with a CRC-32 over it, the offer's own mark and the frame's size.
Refused: a picture as text (hundreds of kB), a file attached (a second road, which a telephone hides), a
link (a network).

## The checks

`python scripts/test-bench-m1.py`: 33 tests, all pass (MEASURED), with `BENCH_PROGRAM` and
`BENCH_HISTORY` named; without them, without Node or without Edge the tests that need them say NOT RUN.
Each holds its failing input.

| | Result | Figure, and what failed as it should |
| --- | --- | --- |
| A1 cut sides | PASS | The whole scarab cropped by 30 cells: *left*, alone. Whole: none |
| A2 melting parts | **In part** | A foot or leg end at 0.12 and 0.06 of its light: named, 304 to 1,065 px. **A leg that fades evenly to nothing: missed, three of three.** At 0.3: silent. At 0.03: asked as a short or lost part |
| A3 no partner | PASS | One antenna, one front leg, one middle leg painted out: each asked for, on the right side |
| A4 whole animal | PASS | The scarab: nothing to ask. (It was built on it; on others see below) |
| A5 cannot tell | PASS | Bare ground; a drawn animal without a middle line |
| A6 it asks | PASS | One question a finding, and `ask` takes it |
| A7 no rig | PASS | Two planted files are found. `peek` and `ask` run with sockets and ports shut |
| B1, B2 one word | PASS | Read by another process, unchanged. Six answers that name no version are kept and choose nothing |
| B3 history | PASS | A line by who handed it in, "Ada said: B", once. Without the program: on disk, says so, line comes later |
| C1 captures, programs | PASS | 16 files, eleven of them under a picture's name, a made shot and the built `strehl` among them: refused, nothing on disk |
| C2, C3 private things | PASS | Ten texts at four doors refused; what a JPEG carried in its tags is not in the page |
| D1 painted, 0.02 | PASS | Worst 0.0091, the dot on one eye; strokes 0.0043, wing 0.0011, off the edge 0.0038, rubbed 0.0057 |
| D2 through a chat | PASS | Eight ways of spoiling, five drawings: the same strokes. Read line by line it would fail |
| D3 damaged | PASS | 2,972 spoiled texts: every one called damaged, no mask |
| D4 another offer | PASS | Refused by its mark, and by the frame's size |
| E1 weight | PASS | Cap 6 MB, real picture of 54 million pixels: 5.3, 5.7 and 4.9 MB for two, three and five versions |
| E2, E3 alike, true | PASS | Same size, places and tables. One pixel aside is found out |
| E4, E5, E6 the page | PASS | Script taken out it still asks. 390 px wide, no button under 44 px. Touches in Edge: 0.0046 to 0.0067 |

The other suites with this step in place (MEASURED): `test-help.py` 55 tests and `test-history.py` 27 pass;
`test-bench-p1.py` 48, of which one, `test_a_living_git_bash_script_is_never_removed`, fails now and then:
the test deletes a ticket while a waiting process reads it. Nothing of that code was touched here.

The 0.02 is a share of what was painted, not of the picture: `checks.md` says why, and a test shows that
the other reading lets a lost dot pass.

**Alike in quality the weight goes with the number:** 3.1, 4.7 and 7.8 MB for two, three and five
versions at 2,400 px with three places of 900 px (MEASURED, `page.packed` and its packer on the
Cyphogastra). Under the cap five versions get smaller copies, 4.9 times under full size against 3.0 for
two, and places of 750 px against 1,250.

## `peek` on animals it was not built on

Its numbers were frozen in commit 7dfdb2200, on the black jewel beetle and the green scarab. Then once
each (MEASURED, `peek_runs.py run NAME`; what it should have said was judged by me from the picture,
ARGUED):

| | What it said | Right? |
| --- | --- | --- |
| Cyphogastra, 181 planes | No side cut, nothing melts, three pairs of legs right. *"The left antenna has no partner"* | **Wrong once.** The right antenna is there; it touches the front leg, and the two read as one part |
| Dragonfly wings, 151 | Top side cut. Three rims at the wing tips melt, 0.1 to 0.2 stops. No middle line: cannot tell | Right; the rims are clear skin on dark ground |
| Chia seeds, 130 | *"Nothing stands out. Is the focus on the animal?"* | **Wrong.** The frame is full, and there is no ground |
| The made beetle, 16 | Left and bottom cut; two leg ends melt; three pairs | The sides as drawn. The two ends are blurred by the drawing |

After these runs one thing was changed: a frame without any ground now says so. The run above stays the
result. The antenna was left: a rule made for it would be fitted to it. No animal of the lane truly
lacks a part, so that sentence is shown by plants alone. A fresh agent's animal is still the test.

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
  here can sign as a person.
- The painting stands in the history as "[a painting]"; the whole text is in `choice.json`.
- An answer's `none` settles an offer; *Neither* does not, by the rule that nobody guesses.

First screen: 45 lines still, 110 signs at most. Shortened: the line on `help(...)` joined the line
above it, the blank line under the title went, and "Not built yet" is one line that no longer names
`tonight.md` (each page still does).

## The page for the owner

Not committed, `cyphogastra-which-one.html` in the lane's `out/`, 5.65 MB: plain, mix, mended mix;
"Which one?", then "Paint where it still looks wrong." The three files are those of [the
record](../../agent-develop-2026-12-24/cyphogastra/README.md): the mended mix by its SHA-256
(`5b5cf1891c082ae9...`, VERIFIED), the other two by name, size and frame only, for the record gives no
sum of them. Its three places are the seam, the right front knee and the left hem that the record names.

## Owed

- A real touch screen, a real chat: NOT TRIED. Not known: whether his chat shows the file with its
  script, whether *Copy* works there, how a finger feels. The word alone works in every case.
- Not tried in Safari or Firefox. The painting was driven by made touches in Edge only.
- `peek`: an even fade, and parts that touch. By the engine: nothing.
- A sum of the files goes into no page: whoever sends one looks at it first. Words are searched for
  patterns; a name of a person or a place in a question is not found unless it stands in `private.txt`.
