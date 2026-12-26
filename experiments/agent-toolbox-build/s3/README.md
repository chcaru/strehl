# Step S3: a rule of the caller's inside the engine's merge

Record of step S3 of the agent toolbox (`docs/proposals/2026-12-agent-toolbox-4.md`, section 14), slice
by slice. Every claim carries its label. Off unless a rule is named; untimed; for one photograph.

## Slice 1: `bounds`, handed-in arrays, `placebo`

### What it lets a caller do

```python
pit = """fn bounds(h: Here) -> vec2f {
    return vec2f(step(abs(h.plane - field(NEAR, h)), 4.0), 1.0);
}"""
a = fold(w, w.recipe | haze, rule=pit, fields={'near': near})
b = fold(w, w.recipe | haze, rule=pit, fields={'near': near}, placebo=24)
print(a)                    # its mark: whose text, which arrays, how much it did
```

The same from the program: `strehl window <kept> --rule pit.wgsl --field near=near.f32 --placebo 24
--turn 1 --out <dir>`.

`bounds` is asked once for each plane at each pixel, and says whether the merge's last clamp may go by
that plane's value: the first number for the lowest value, the second for the highest. Where it lets no
plane, the clamp goes by all planes, as without a rule.

### How it is built

| Part | Where |
| --- | --- |
| The door: what a text may hold, and the refusal with its line | `crates/strehl-gpu/src/rule.rs` |
| The four kernels that ask the rule | `crates/strehl-gpu/src/rule.wgsl` |
| Their buffers, their place in the fold, and their clock | `crates/strehl-gpu/src/rule-fold.rs` |
| The text of the trial, with every branch taken | `crates/strehl-gpu/src/rule-trial.rs` |
| `--rule`, `--field`, `--field-place`, `--placebo`, `--rule-minutes`, `--turn`, and the mark | `crates/strehl-cli/src/merge_cmd/window-rule.rs` |
| `rule=`, `fields=`, `placebo=`, `minutes=` | `scripts/bench/rule.py`, `scripts/bench/__init__.py` |

- `fold.wgsl` is not touched. The rule's kernels are a program of their own, compiled in front of the
  engine's parameters and buffers, and only when a rule is given. They are never put into the pipeline
  cache on disk.
- The rule's least and greatest lie in a buffer beside the engine's own, which are still taken. So the
  place without an admitted plane has a bound to fall back on, and the fold can count what the rule
  changed.
- An array is sent once, before the first plane.

### What the door refuses

The text is read twice. First alone, in front of nothing but `Here`, `field` and the arrays' names:
every other word of the engine is unknown to it there. Then it is walked, and only then compiled with
the engine's lines. Refused, each with the line of the caller's own file: what does not compile; a
function of another form than `bounds`; a function that nobody calls (a mistyped name); an array that is
named and not handed in, or handed in and not read; `@`, a variable outside a function, a barrier; a
name that the engine's own lines use, for WGSL lets a text give `max` another meaning; a loop; `fma`; a
table over 256 bytes, or variables over 1024 bytes together; a table whose length is not a written
number; a struct in a struct; more than 4000 steps at a pixel. It cannot call itself: WGSL forbids that.
So every rule ends (DERIVED). How long it may take is another matter, see "How long a rule may hold the
card". `field` keeps its index inside the array, and every other index is checked by the compiler's own
means.

The processor does not run a rule and says so. It cannot run WGSL, and a second version written by hand
would be a second text that nobody checks. A card that is lost stops the fold; it is never folded
without the rule instead.

### Checks

**The rule does what its text says.** The merge without its clamp, clamped in numpy to the planes that
the rule lets, is the card's merge to the last bit:

| Where | Values that differ, rule and placebo | Values where the merge without a rule differs from the rule's |
| --- | --- | --- |
| Drawn planes, 8 kinds of fold (`crates/strehl-gpu/tests/rule.rs`) | 0 | a check of each kind |
| The green scarab's window, haze switch on (`pits.py`) | 0 and 0 of 10,821,600 | 3,650,159 |
| The beetle's window, haze switch on (`pits.py`) | 0 and 0 of 20,155,392 | 1,844,403 |

MEASURED. The kinds of fold are 1, 4 and 12 planes of sites, with and without the haze switch, in one,
in two half-stacks and in three pieces. The check fails when the array is one pixel off, mirrored,
turned or one plane off (`scripts/test-bench-rule.py`), and when the rule is held against the merge
without one (the last column).

**A rule that lets every plane is the merge as it stands**, byte for byte, haze switch on and off; one
that leaves a single plane out is not (MEASURED, both test files).

**The haze switch and a rule work in one merge.** Four merges, with and without each, are four merges
(MEASURED). For `bounds` nothing had to be mended: the switch acts on the weights and the clamp comes
after them (DERIVED). `vote` is where the two meet, and that is slice 2.

### The pit rule in the merge itself

Not a finished picture: before the glint layer, the restoration and the tone. The haze switch is on in
all three merges. `near` is the plane that leads at 32 px in a fold on the processor, smoothed over its
neighbours. Each number pair is strength and likeness against the plane that is sharp there: both 1 is
the plane's own texture (`pits.py`, 48 px round each place, MEASURED).

| Place, x and y | Sharp plane | As it stands | By the rule | Placebo, 24 on |
| --- | --- | --- | --- | --- |
| scarab 4276,4444 | 134 | 0.90 / 0.93 | 0.92 / 0.95 | 0.90 / 0.88 |
| scarab 3950,3940 | 142 | 0.44 / 0.72 | 0.43 / 0.71 | 0.43 / 0.72 |
| scarab 4137,4517 | 140 | 0.14 / 0.55 | 0.24 / 0.77 | 0.13 / 0.54 |
| scarab 4484,5320 | 124 | 0.40 / 0.62 | 0.42 / 0.79 | 0.40 / 0.62 |
| scarab 4371,4937 | 131 | 0.30 / 0.57 | 0.38 / 0.83 | 0.50 / 0.46 |
| scarab 3990,4785 | 144 | 0.36 / 0.82 | 0.43 / 0.88 | 0.33 / 0.83 |
| scarab 4190,5240 | 138 | 0.38 / 0.33 | 0.40 / 0.68 | 0.33 / 0.39 |
| scarab 4290,4640 | 134 | 0.96 / 0.94 | 0.96 / 0.97 | 0.94 / 0.94 |
| scarab 3960,4561 | 142 | 0.29 / 0.43 | 0.32 / 0.68 | 0.29 / 0.40 |
| scarab 3889,5698 | 142 | 0.24 / 0.40 | 0.22 / 0.36 | 0.23 / 0.42 |
| scarab 4866,4974 | 91 | 1.92 / 0.47 | 1.85 / 0.48 | 1.89 / 0.45 |
| scarab 4500,4720 | 126 | 0.19 / 0.79 | 0.53 / 0.94 | 0.17 / 0.78 |
| beetle P1 4950,3580 | 83, the leading one | 0.34 / 0.66 | 0.45 / 0.78 | 0.69 / 0.11 |
| beetle P2 4587,3810 | 95, the leading one | 0.80 / 0.97 | 0.76 / 0.97 | 0.79 / 0.97 |
| beetle F1 3800,3130 | 99, the leading one | 1.17 / 0.70 | 1.17 / 0.70 | 1.05 / 0.53 |

- Likeness rises by 0.05 or more at 8 of the 15 places, by the placebo at 1 (4190,5240: 0.33 to 0.39,
  against 0.68 by the rule).
- It does little or nothing at 3950,3940, at 3889,5698, at 4866,4974, at P2 and at F1. At the first
  three the leading plane is 10 to 16 planes from the sharp one, so the array is wrong there, not the
  clamp (ARGUED). At F1 the pit study had found before that the clamp is not the cause.
- Strength alone is fooled: at 4371,4937 and at P1 the placebo has the most, with the least likeness. It
  is the rim of a blurred glint.
- The beetle's sharp plane is the leading one, so there the measure and the rule share a source. The
  scarab's planes were picked by eye before this step, and those rows stand alone.
- 3950,3940 lies 24 px from the edge of what was kept.
- `crops/pits.png` has five of them: sharp plane, as it stands, rule, placebo, four times and native
  (`crops.py`).
- **The lists.** The design's own list of twelve places is checked at 3 of 12 only (P1, P2 and F1), and
  the list of hairs and sparks at none in this slice (at 4 of 12 once it is), until kept windows of the
  other places exist. Those lines are partly checked, never met.

### What it costs

- Without a rule: nothing. No kernel is compiled, no buffer made, no pass added, no byte sent (DERIVED
  from `rule-fold.rs`: each hook does nothing without one). The bytes are main's, see below.
- With `bounds`: 192 bytes of the card's memory for each 2 x 2 pixels kept: 0.17 GB on the scarab, 0.32
  GB on the beetle, 0.52 GB on the dragonfly. Each array: 4 bytes a pixel, 14 to 43 MB, sent once
  (DERIVED).
- On the card: see "How long a rule may hold the card". The first form of this record gave ratios of a
  plane's time at the cap (3.2 at the worst, by 142 reads). They were right for the rules that were
  tried, and said nothing of tables, which were not.

### No rule: the same bytes

`off.py`, this step's program against one built from the commit it began at, all files that each writes
compared by SHA-256 (MEASURED):

| What | Card | Processor |
| --- | --- | --- |
| The made stack: whole render, master and fill | the same, 4 files | the same, 4 files |
| The made window, of either one's fill: fold and finish | the same, 9 files | the same, 9 files |
| Beetle, scarab and dragonfly windows, engine defaults: fold | the same, 9 files each | the same, 9 files each |
| The same three, haze switch on: fold | the same, 9 files each | the same, 9 files each |
| Control: the haze switch on in one of the two | another, as it must be: the three windows and the whole render | not run |

This step's program is of commit `6250cdd46` (SHA-256 `4242e10b...`), the other of `fdcdeafa3`
(`3882aced...`).

A TIFF is held by its samples and all its tags but the name of the build that wrote it. The first form
of the script hashed the whole file. It said "the same" only because both programs were built at one
commit, and "another" for the next build. The new form does not see the name; it sees one bit of one
sample, and another tag (MEASURED on made files).

The made stack is too small to be restored, so the restoration is not in these comparisons. This step
changes no line of it.

### Suites

| Suite | Result |
| --- | --- |
| strehl-core, library | 1016 passed |
| strehl-gpu, library, with its card tests | 21 passed |
| strehl-gpu, 13 other test programs on the card | 28 passed |
| strehl-gpu, `tests/rule.rs` | 5 passed |
| strehl-cli, library | 842 passed, 13 failed: the 13 that are known to fail on main |
| `test-help`, `test-bench`, `test-bench-replay`, `test-bench-rule` | 55, 23, 18 and 8 passed |
| `test-bench-finish`, `-m1`, `-measure`, `-lost`, `test-shelf` | 10, 40, 27, 17 and 64 passed; one of each of the first two skipped |
| `test-bench-p1` | 47 passed, 1 failed: `test_the_renderer_keeps_the_same_queue` |

MEASURED. The one failure was put down to the busy PC in the first form of this record. That was half of
it. The renderer's watcher asked every program of the PC for its parent before it asked when the program
began: 13 s for some 520 programs, 2 s the other way round (MEASURED). It is mended since, and the test
takes 11 to 13 s of its 30. Not run: the tools that fill the card or time it (`room`, `screen-census`,
`timing`), and what needs a capture folder. The two new refusals at the door (a name of the text's own
in an array's place, a place past the largest number) were each seen to fail with the check taken out.

### Words of the design that S3 changes

| The design says | S3 has | Why |
| --- | --- | --- |
| `fold(..., rule=, ...)`: any other word is an array for the rule | `fields={'near': a}` | a mistyped `witout=` must stay an error |
| `h.plane`, `h.x`, `h.y`, `h.size`, kind not told | all `f32` | `h.plane > 40`, `h.plane - 0.5` and `f32(h.plane)` are all right then |
| `h.sharp` | not built | no part of the row needs it |
| `bounds(h)`: "may this plane set the lowest, and the highest, value" | the same; no plane admitted: all planes count | a pixel must have a bound |
| `vote(h, w, detail)` gives a weight | will give a factor, with `h.weight` and `h.detail` (slice 2, agreed) | a plane of weight 0 leaves its haze mark; only a factor of 0 can say "silent" |

### Not done

`vote`, `give`, `share`; `planes`, `weights` and `sum` handed in; a rule through `finish`; `why` and
`clamped_to` of a merge by a rule; whole stacks.

## How long a rule may hold the card

The reviewer of slice 1 sent a rule through the door that held the card until Windows reset the graphics
driver. A reset ends every program's work on the card. The rule had eight tables of 4 KB in one
function, and the door had counted them as 120 steps. Two things were wrong. The count: an index that is
worked out sends the whole table through a thread's own memory, and the door took it for one step. And
the thought: a count of steps bounds the work, not the time. From four such tables to eight the time
rose some 45 times (the reviewer's figures), so no count of that kind would have told.

**What is there now, in this order.**

1. *A cap on all local bytes together.* One table has 256 bytes at the most, and all variables of all
   functions 1024, structs and helpers counted with them, called or not. So no rule comes near the 32 KB
   at which the time was seen to jump. The reviewer's text, to the letter, is refused by its bytes, and
   so is the same text with tables of 64 numbers (`rule-tests.rs`; they are read there and never run).
   The count of steps was mended too: a table counts with all its numbers each time it is read, four
   times over for the thread's own memory, and a read of a handed-in array counts 64. The most is 4000
   as before.
2. *A trial before any plane is read* (`tried` in `rule-fold.rs`). The text is asked about some 1000
   samples at the top, in the middle and at the bottom of the grid, then about four times as many, but
   only as long as the last took under 0.06 s. Of up to six tries at a place the least counts, for
   another program's work only adds. If the rate means more than 4 s for one plane, or one try takes
   0.25 s, the rule is refused. No try is larger than a piece of part 3 may be, 2e9 steps: a dear band
   that the smaller tries missed would else come all at once (a test in numbers alone, which fails
   without that limit). The trial is handed the place of its rows, the caller's arrays there, plane 0
   and `h.size` 0. It does not go by them at a branch: see "Every branch in the trial". What it finds is
   said for all planes before the first one is read, and the bench says it aloud from 10 s on.
3. *The plane in strips.* The kernel that runs the text is cut into pieces of whole rows, each sent by
   itself, waited for and timed (`Hold`). The first has 65,536 samples. The next is twice as large only
   where the last took under 0.12 s, and an eighth where one took 0.25 s or more. Three slow ones in a
   row, or more than 60 s for one plane, and the fold ends with a message. The place that a sample is
   told of is the same to the bit (test).
4. *An end for the whole* (`--rule-minutes`, `minutes=`). A merge by a rule ends 20 minutes after its
   trial began, unless the caller names another number, 180 at most. Everything counts: other programs'
   work, the reading of the planes, the engine's own part. It is looked at before each plane and after
   each piece. Where the trial's figure for all planes is over that already, no plane is read.

**Why that is enough** (DERIVED, from the numbers below and the reviewer's run). Windows waits 2 s. The
slowest that was seen is the reviewer's rule, some 4e-10 s for each number that went through a thread's
own memory. At that rate the first tile of the trial takes under 2 ms at the most steps, the first piece
0.1 s, and the largest piece there can be 0.8 s even if no clock were read. That limit hangs on no
clock. With an idle card's clock no piece is over 0.26 s (test, over six rates and four rules).

What that does not promise. A text 20 times slower for each step than the slowest seen would hold the
card for 2 s in its first piece. The trial would refuse it. A card some 20 times slower than this one
has not been considered: all rates here are of one card.

### Every branch in the trial

A trial that asks the text as it is meets what its own pixels lead to. `if h.plane > 100.0 { ... }`
passed as the cheapest rule there is. Now the trial runs a text of its own, made from the caller's by
the compiler's own tree: at each `if` and `switch` a pixel is told which side to go. The pixels of a
group go different ways, up to 32, and together they come to every line that can be reached. The card
runs 32 pixels side by side and waits for all of them, so no side is told as free. The question at a
branch is still worked out, for it can be what is dear.

**It still tells too little** (MEASURED by the reviewer, `reviews/review-s3-clock.md`). The same lines
through a rule's own memory, 6 to 7 ms a plane in every fold, were told as 6 ms in the open, 4 behind
one `if`, 2 as the last of 8 ways and 1 as the last of 31. For sums a group takes as long as all lines
together. Through memory it does not: where one pixel of 32 goes there, the card moves a 32nd of the
data. So 32 times too cheap is the worst (ARGUED). A rule that is let in for this is stopped by the
fold, at 60 s for a plane or at the end for the whole, and the size of a piece keeps the driver safe.

What this means for a caller:

- A branch that none of his pixels ever takes counts all the same. That is on purpose.
- The figure that is printed is neither the likely one nor the most. It can be too high, for sides that
  no pixel takes, and too low, for memory behind a branch.
- A text whose branches lie so deep in one another that they need more than 32 ways is refused.
  Branches one after the other need no more ways than one of them.
- Not covered: a line that takes longer for some values than for others, with no branch in it. The
  pieces and their clock are there for that.

### The card's own clock

The time of a piece is read from the card: when its pass began, and when a pass after it began that does
nothing and has to wait for the piece's buffers. A wait for other programs comes before the first and is
not in it. Where the card has no such clock, or it tells more than went by, the program's own time
counts, waits and all. The clock is asked for only where a rule was given: a fold without one runs on
the same device as before.

**A clock that told nothing** (MEASURED). The first form read the clock at the end of the piece's own
pass. On this card and driver that reading does not wait: a dispatch of 14 ms was told as 0.001 ms. All
tests passed, for each text that the door lets in is quick and nobody could see that it was told as too
quick. The table of steps gave it away: 4000 steps took as long as 250. Now
`the_cards_clock_waits_for_the_piece` runs a text with a loop, which goes round the door: 21.8 ms by
the card where 27.2 ms went by with the way there and back. With the first form it says 0.0 ms, and
with a second dispatch in the same pass too. The reviewer's probe agrees: of two texts of one count of
steps the dearer took 6.04 ms a plane more by the wall and 7 by the card (MEASURED). All of this is of
one card and one driver. What holds without that clock is the size of a piece, and the end for the
whole.

**The length of a table is read before the compiler reads it.** `-array<f32, 100000000>()` was refused
only after the compiler had written it out in 0.39 GB. Now the words are looked at first: a table holds
plain numbers or vectors, its length is a number that is written out, and a struct holds no other
struct, for thirty lines of those would be 2^30 numbers.

**What it costs.** A merge by a rule waits for the card several times a plane. It is untimed as before.
A merge without a rule goes the old way: one test of an empty option for each frame (DERIVED).

**What a step takes, at small sizes** (`what_a_step_costs`, 786,432 samples a plane, from a sixteenth of
the most steps upwards; the least of 40 planes, by the card's own clock, MEASURED):

| What the text does | Milliseconds a plane, from a sixteenth of the most steps to the most | A step |
| --- | --- | --- |
| Products and sums | 0.06, 0.07, 0.08, 0.08, 0.12 | 2e-14 s |
| Powers | 0.09, 0.08, 0.09, 0.11, 0.14 | 2e-14 s |
| Divisions | 0.08, 0.09, 0.09, 0.11, 0.14 | 2e-14 s |
| Reads of an array, each far from the last | 0.09, 0.12, 0.15, 0.24, 0.39 | 1e-13 s |
| A table of 64 numbers | 0.08, 0.09, 0.09, 0.10 | 1e-14 s |
| A variable of 32 numbers, written and read | 0.08, 0.22, 0.38, 0.72 | 2e-13 s |

By the program's clock each of these was 2.3 to 4.5 ms in the first form of this table: nearly all of it
was the way there and back. At the dearest of these a rule of the most steps needs about 0.02 s for a
plane of the largest window that was kept, 1296 x 1296 samples of twelve sites, and no piece of it over
0.5 ms (DERIVED). None of the rules that the door now lets in comes near a limit here: the clock is
there for what nobody thought of.

### What the review of slice 2 found in the clock, before and after

Slice 1's clock was the program's own. A first mend timed a piece that does nothing after a slow one and
took that wait off. The review (`reviews/review-s3-slice-2.md`) named three weaknesses of that; slice 2
itself waits for a use and is not here. Each has a test that was run on the code before its mend.

**How the card is made busy** in `a_busy_card_neither_stops_a_good_rule_nor_hides_a_dear_one`: the test
starts itself once more as another program with a device of its own. That one sends dispatches of about
0.4 s, always one ahead. Work in many short dispatches is no test: the card shares those
out, and a wait was 5 ms.

| | Before | Now |
| --- | --- | --- |
| A rule that admits every plane, on that card | Slice 1's clock refused it: "on a trial 1024 samples took 0.33 s" (MEASURED) | It passes: under 0.001 s a plane by the card, where 3.4 and 5.2 s went by (MEASURED) |
| (a) A rule's own time booked as waiting | First mend: a rule of 32 s a plane was booked at 13 to 26 s (the review). The test, in numbers alone, fails there: 7.64 of 8.06 s | None of it is (the same test). On the card a rule of 0.0005 s a plane alone is told as 0.0005 s behind the other program, where 4.8 and 5.9 s went by (MEASURED) |
| (b) Dear in the fold, cheap in the trial | `if h.plane > 100.0 { ... }`: 0.0012 s a plane, where the same lines without the `if` have 0.0020 and none have 0.0008: the test fails (MEASURED) | 0.0007 s with the `if` and without it, 0.0002 without the lines (MEASURED). For a place, for lines after an early `return` and for a `case` 0.0006 to 0.0007 |
| (c) Nothing ends a long fold for time | 182 planes of 59 s each: not stopped after 179 minutes: the test in numbers fails | Stopped in the plane in which 20 minutes are over. With the program: `minutes=0.001` ends the merge with its message, and `minutes=1e-8` is refused by the trial's own figure (`test-bench-rule.py`) |

No rule that the door lets in was found to need over 0.02 s for the widest plane on this card. So (a)
could not be shown to fail on the card, only in numbers. And that test proves arithmetic and no more:
it hands `own` the true time as the card's reading, so what is booked is that by its making. It guards
against going back to the first mend. What shows on the card that others' work is not booked, and the
rule's own is, is the test on the busy card, with the check that the clock waits for the piece.

Checked with this (MEASURED, by the author; main is `6568ebd86`, its program that of `4abc586fd`):

| Check | Result |
| --- | --- |
| No rule: `off.py` against main's program, the made stack (whole render, fill, fold and finish) and one kept window (fold), card and processor | the same bytes; each control another |
| The door: the 80 texts of the first review and `lost-the-device.wgsl`, to both programs, on a window without its planes | the 69 that main refuses are refused; four more are: chains of 200 to 5400 `else if` |
| strehl-gpu with the card, one program at a time | 17 programs, 90 tests, all passed (`every_plane_takes_as_many_dispatches` with `STREHL_GPU_PROFILE=1`, which it asks for). `pit-review`, `byte-freeze` and the census were not run |
| strehl-cli, library | 873 passed, 0 failed |
| Clippy, `--all-targets --no-deps -D warnings` | strehl-gpu: nothing. strehl-cli stops at its older findings, eight in the library and 34 with its tests; none is in a file that this changes |
| `test-bench-rule.py` and `test-bench-replay.py` with the branch's program | 9 and 18 passed |
| `test-help.py` with the program | 64 passed (1 skipped) |
| Without it: `test-bench`, `-finish`, `-guards`, `-m1`, `-gaps`, `-p1`, `test-shelf` | passed, those skipped that need the program |

### Open

- **The trial asked once for each way.** Let a whole group go one way, ask once for each way, and add
  the times. That would not be too low (ARGUED, the reviewer's proposal). Until then the figure of a
  text with branches is no upper bound.
- **The program does not check its clock.** `the_cards_clock_waits_for_the_piece` is an ignored test,
  seen on one card with one driver. It is to be run after every update of the driver, until the program
  checks its clock itself: one loop of its own before a trial, and the wall's time where the card says
  less than half of it.
- **A clock that says nearly nothing, but not 0, is believed.** 0, no clock, and more than went by are
  not; then the wall's time counts. With such a clock no rule would be found slow. What then still
  holds: a piece has 2e9 steps at most, and the whole ends after 20 minutes by the program's own clock.
  A piece would come to the driver's 2 s only on a card some 5000 times slower at a step than this one
  (DERIVED, the reviewer's).

The refusals are seen on the card with the limits taken down to nothing, so that the lightest rule comes
under them (`a_rule_that_holds_the_card_is_stopped`): the trial refuses it and leaves a fold without a
rule, and a fold that has begun says why in `show_plane`, `rule_did` and the finish. The card was never
made slow on purpose.

### The mark goes on to the file

A light that a rule had made went through `finish` and `develop` to a file, and nothing beside the file
said so. Now `finish(w, light=a)` takes the merge itself, which knows its rule. Its `.marks` are then
the rule's name and hash, "not timed" and "not cleared", and with a placebo that it is one. A bare array
cannot say how it was made: "a merge handed in, not timed, not cleared". Where the merge is the whole
render's own to the bit there is no mark. `develop` writes them in `<file>.made.toml`, line `handed`,
for every kind of file, and also where a function of the caller's own calls the finished place. What the
master's own record said used to be lost on this way too; it now goes along (tests:
`test-bench-finish.py`, and from a fold with a rule to the file in `test-bench-rule.py`).

Not covered: a caller who copies the pixels of `.light` into a function by hand. Such a picture says
"own code, not declared" and no more. And a page of `compose` prints the mark, but no record is written
beside the page; that is not mended here.

### Checks after these mends

MEASURED, on the head that holds main's `0ae8cc8cd` and these mends, slice 2 not in it:

| Check | Result |
| --- | --- |
| strehl-cli, library | 873 passed, 0 failed |
| strehl-gpu, library and fifteen test programs on the card, one at a time | 74 passed, 0 failed; six of them are `tests/rule.rs` |
| The bench's suites with the program | `test-bench-p1` 68, `-replay` 18, `-rule` 9, `-m1` 43 (1 skipped), `-finish` 14 (1 skipped), the whole `test-help.py` 62: all passed |
| The suites without it | `test-bench` 27, `-guards` 64, `-compose` 67 (3 skipped), `-measure` 27, `-lost` 19, `test-shelf` 65, `test-studies` 55 (1 skipped), `test-help.py Pages` 26: all passed |
| `off.py` against main's program of `0ae8cc8cd`, no rule: the made stack (whole render, fill, fold and finish, card and processor), and the beetle's, scarab's and dragonfly's windows (fold, both, with the haze switch and without) | the same bytes; each control another |

The test of the mark was run with one part taken out at a time: `develop` that does not write it,
`finish` that does not know it, the master's record left behind. Each fails. The test of the trial's
largest try fails with its limit taken out.

**How a strip waits, after main's mend of the false "GPU device lost"** (by reading). A strip asks for
no callback: it waits by the number of its own submission, through the same `lost::wait` as the fold. So
there is no callback of a strip to lose. Where the 0.25 s of one look end just as another thread's wait
empties the queue, that function now looks again, and no longer calls the card lost. The time of that
second look is not in the strip's time where the card's own clock is read.

**A rule beside the join of exposures** (`STREHL_PYRAMID_ONE_EXPOSURE`, `on` and `untied`; MEASURED in
`tests/rule.rs`, in one fold, in halves and in pieces). They work together, and nothing is refused. The
join weighs the planes; `bounds` moves the last clamp of what came of that. A rule that admits every
plane gives the bytes of the join alone, and one by an array gives the join's merge without a clamp,
clamped by hand to the planes that the array names. Nobody has looked at a picture made with both.

**A rule and the guard of the glint layer** (`STREHL_GLINT_LAYER_SPARE`) never meet in one fold, and
that is refused in words (MEASURED). The guard is a part of the glint layer, which works on a window
only on the way to the finished picture. Without `--finish` the program refuses the switch, and with it
the rule. What a fold gave by a rule can go on to `finish` with the guard on: then the layer and its
guard gather their planes anew, as they do for any other light that is handed in. That is by reading; it
was not tried.

**A turn on the card.** `fold` takes none by itself, with a rule or without. On a PC that several share
the caller holds one, `with render.held('what'):`, which is main's `pace.turn`.
