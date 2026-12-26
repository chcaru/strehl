# Review of step P2, part b: the fifth round

Lane `tb-review-p2b`. Read: parts d and e, the mends of O1 to O5, `marks_of`, and the merge under an
open window, at the author's head `4c5d3f8e7`. Everything was built and run on the joint tree
`ad893e785`: that head merged with `main` `44cb57f46`, without a conflict. Labels: MEASURED, VERIFIED
(read in the code), DERIVED, ARGUED, UNVERIFIED. The reviewer changed none of the author's code. All
pictures are made ones, of 6 MP at most. Nothing was timed, no real stack was rendered, and the
installed Strehl was not started.

## Verdict

1. **May merge, with the setting off.** With it off the desktop gives the same settings, files and
   exports as the build before part b, byte for byte (MEASURED, two different sets of commands).
2. **The setting stays off for now.** R1 must be mended before it goes on for anything of the owner's:
   it is one more road on which a layer leaves the picture and nobody is told.
3. **Parts d and e do not work yet on a photograph as it lies in the library** (R2). They refuse, so
   nothing is harmed. But no trial of a function or of a mix on a real photograph can start before
   that is mended.
4. O1, O2, O4 and O5 are closed. O3 is closed by a person's word, and that is the right place for it.
   The tenth condition is met.

## What is wrong, in order of weight

The probes are `round-5-files.py`, `round-5-mix.py`, `round-5-window-probes.rs` and `round-5-desk.py`.
What they printed is in `results-5.txt` and `results-5-files.txt`. The two mends that were tried are in
`round-5-mends.diff`: for a trial only, not for merging as they stand.

### R1. `layer(S, again=n)` takes a layer off and leaves it off (MEASURED, `word_taken_back`)

The page says: "All of it stands at the end, or none of it." The library's word is taken back, by the
person or because an older Strehl lost a layer. Then an agent runs a layer again:

1. the old layer is taken off, which is always allowed;
2. the new one is refused, for want of the word;
3. the way back, an undo of that undo, brings a layer into the library. So it is refused as well.

The settings then have number 1 and no layer. The error is the usual one of the word. It does not say
that the layer is off now, and every export after it is without the layer and without its mark. This
is likely just when it hurts: the bench itself sends the agent to `again=` when something beneath has
changed.

**The mend:** ask the library before the first undo, with the number that the new layer needs (3 with
a debt). Or lay the new one first and take the old one off after that. If the way back fails all the
same, the error must name the steps that are off. The test is the probe.

### R2. A function or a second capture is refused on every photograph of a library (MEASURED)

A render leaves `result.tiff`, which has its tone, and `master.tiff`, the linear light. The settings
are those of `result`. Develop opens `master.tiff`, and that is what `S.master` is. But `its_own` in
`overlay.py` compares `S.master` with `result.tiff` alone, finds two pictures, and refuses: "light of
the one would lie on the other". An array is laid there without a word. All tests have one master with
the settings of its own name, so none saw it.

**The mend**, tried in a copy, and both roads then go through: where a `master.tiff` lies beside the
settings, that is the picture to compare with. The test needs the two files as a render leaves them.

### R3. The other capture has no history while it is a pass (MEASURED, `the_other_photograph`)

`Stack._on` is the photograph that a pass lies on, and `history._ask` reads `S._on` as the number of a
line. So `history`, `record`, `undo` and `marks_of` on `S.passes[1]` end in "Object of type Stack is
not JSON serializable". The page of `stack` calls it "a photograph of its own, with its own settings",
and `marks_of` is the one call for `compose`. **The mend**, tried: another name for it in
`photograph.py`.

### R4. The page of `keep` ends in an error (MEASURED, `pages_as_they_stand`)

Its example calls `S.history()`, and what `stack` opens has no such call: "'Stack' object has no
attribute 'history'". The same words stand in refusals and pages in nine lines of the bench. The page
is new to a reader in this round, and no test runs it. `undo`, `marks_of` and `layer` go through word
for word.

### R5. `again=` does not follow the other capture's settings (MEASURED, `again_follows_the_other`)

The page says that it does. In the session that laid the mix it lays the picture of then once more:
40,373 before and after, while the other capture now gives 21,796. Nobody is told. Either the picture
is made anew from `S.passes[1]`, or the page says: hand over `develop(S.passes[1])` once more.

### Smaller

- **R6.** A function that reaches the other capture through an object, a module or `stack()` inside it
  is marked only with the words given: *toned*, without *mixed* and without NOT TIMED. Straight,
  through a closure, or as `S.passes[1]`, it is marked. The page owns up to this for arrays only. At
  least follow what an object holds, and say the rest on the page (MEASURED, `hidden_light`).
- **R7.** *Allow layers* does nothing that is seen where a folder nearer to the photograph has a word
  that says no. The root gets its word, the line in the window stays "may not", and there is no
  sentence.
- **R8.** Where a history is damaged after a layer was laid, exports are refused, which is right. But
  the window says "ask again in a moment", and that moment never comes. *Read again* is the way out.
- **R9.** A handle is written into the history whole: a list of a million numbers gave a line of 4 MB.
  An array gives its shape only. A list should do the same.
- **R10.** A function that gives complex numbers is laid by its real part, with a warning of numpy
  alone.

## The points, by the weight that was asked

**1. Can a layer be lost, shown wrongly or exported without its mark?** Only by R1. What was tried:

| Road | What happens |
| --- | --- |
| Settings by hand: 3 without a debt, 3 with an empty one or without a layer, 2 with a debt, 1 with a layer, 4; setting off and on | Refused every time, no export, the file stays. 3 with a debt in own words: NOT CLEARED |
| Number 3 before a desktop of round four, its setting on and off | Not read, not exported, not written over; settings and history byte for byte the same. This build then exports it with its mark |
| A file for both screens, pure HDR and plain, with a drawn layer before the curve and an owing one after it | Mark, debt and the words *only in SDR* are right in all three, in the file and beside it. Pure HDR has the drawn mark only, and says what it lacks |
| A layer laid under an open window with the setting off | Export refused, twice; a slider's save leaves the file |
| An older Strehl writes number 1 under an open window | The window's next save is refused. The next opening names the layer, keeps it on and takes the word back |
| The history damaged or gone after the layer | Export refused, the layer stays in the settings (R8) |
| A photograph with a debt and no history, as from an archive | The layer is a step of Strehl's, format 4, and the export says NOT TIMED |
| A library that only a desktop opened | No layer is laid, and no word lies there |

**2. Part d.** Opening runs no code (VERIFIED: the desktop and the model read pixels; no line of the
bench runs a kept text). Refused, with all files beside the photograph unchanged: other shapes, no
array, a text, infinity, one pixel of NaN, an exit, a mask of NaN, a place outside. Values of 1e30, of
-5 and of 9 after the curve are laid and are cut to white or black. A place half outside is cut to the
picture. A path goes into the history only as the name of its type. **The unread tool** did not run:
not straight, nor through a function, `partial`, its inner function, or its switch set by hand
(MEASURED). An agent that runs the tool's text itself is past every guard, and the page says that its
program is its own.

**3. Part e.** The marks and debts of both halves come through `offer`, `develop(out=)` as TIFF, PNG
and JPEG, a kept picture, a function over the mix, `marks_of` of the photograph and of the picture,
and the export of the window (MEASURED), but for R3 and R6. `compose` does not call `marks_of` yet.

**4. Off.** `desk.py off`: 20 commands, settings, two exports and the names in the snapshot are the
same as before part b. `round-4-desk.py` part a: 24 other commands and 7 files, the same. One slider
0.5 off changes 5 of the 7, so the comparison can fail.

**5. `round-4-desk.py` on the final build.** Parts a and b as they stand: through. Part c with the
person's word written first, in the form that the click writes: through.

**6. The button's test on the old code.** `the_person_says_what_the_bench_has_said_already` **fails on
the code before `a3883dbc8`**, 3 of 3, and so do the two tests of the stuck window. The control passes
there. On this tree all four pass. The mend was taken back in the window and in the model alone; the
tests stayed (MEASURED).

**7. `test-help.py`, whole, in one process.** Ran whole in one process, with `BENCH_PROGRAM` and
`BENCH_HISTORY` built from the joint tree. It gave the card back once between two tests. 57 tests: 56
passed. In one, `test_the_second_line_is_what_happens`, the example of `studies` ended in an error,
for this sparse copy lacked the folder `studies/`: a fault of the reviewer's copy, and the refusal
named it. With the folder there that test passed, alone. So `Binds` is settled (MEASURED).

**8. The owner's favourite mix.** The list of six is right, and three things are missing from it
(VERIFIED in `mix.py` and `mend.py` of 2026-12-24):

- **The map itself.** It is drawn from both pictures on one grid: crossed light where its colour is
  purer over some 60 px, and on dark skin. No call hands out the other capture on the grid of S. As it
  comes it lies beside (likeness 0.51 on the made pair). A road by hand works: lay it whole, read
  `develop(S)`, take it off. The page should say so.
- **The crossed half was finished by scripts too**, and not only the harsh one: mask, light map, tone.
- **The fine detail had a floor of its own on head and legs**, 85 %, beside the 75 % of the broad
  light. Here one mask gives both.

R2 stands before all of them. So today an agent can do this for a real photograph: reckon the mix
itself, hand it over as an array, and say every mark by hand.

## Other checks on the joint tree (MEASURED)

| Suite | Result |
| --- | --- |
| `strehl-ui`, all | 2,236 passed, 0 failed, 67 ignored |
| `round-4-guard.py` | all ten refused |
| `test-history.py`, `test-history-file.py` | 55 and 8 passed |
| `test-bench-guards.py`, `-compose.py`, `test-bench.py`, `test-shelf.py` | 64, 67, 24 and 64 passed |
| `test-bench-finish.py` | 11 passed, 1 of them skipped |

Not run here: `strehl-edit`, `strehl-cli`, clippy. For these the author's runs stand, on `main`
9429f3160.
`a_pan_shows_prefetched_tiles_at_once...` passed in the whole run here; its one
failure was not looked into.

## Before the setting may be ON

| | Condition | Now |
| --- | --- | --- |
| 1 | O1 and O2 mended and read | met |
| 2 | The installed desktop has this code, and no older copy is started on that library any more | open |
| 3 | The setting is on where the desktop starts and where the bench runs | open |
| 4 | After 2, and only then, the person clicks *Allow layers* in that library. A start writes nothing now, so a trial desktop does no harm | open |
| 5 | The first trial on a copy of one photograph, in a library for trials with its own word; then one real one, its settings copied away first | open |
| 6 | `master.tiff` of such a photograph stays. Exports refuse without it now | open, guarded |
| 7 | The ground of every layer is measured; "was not measured" is not done. A ground at 1 of 255 is not seen by it | open |
| 8 | The way back is known: the layers off, settings number 1, *No longer*; all this before an older install | open |
| 9 | For more than a trial: smoothness and time of a layer at 60 MP (rule 51) | open |
| 10 | A merge while the window is open | met |
| 11 | **R1 mended and read.** For every use | open |
| 12 | **R2, R3 and R5 mended.** Before a function or a mix on a real photograph; an array does not need them | open |

R4 costs the first agent an error, so it goes with them. R6 to R10 can wait.

## The re-merge with `impl/tb-practice`

It conflicts in `develop.py`, `offer.py` and `test-help.py` (`git merge-tree`). What it can disturb:

- **The marks of a kept picture that code made.** Here it is a `Finished` with `kept_with`, there a
  class `Kept` with `settings`. `marks_of` in both files, `_of` and `of_picture` in `overlay.py`, and
  `_say_marks` ask for `kept_with`. If that name goes, `mixed` and NOT TIMED go with it, silently.
- **`Kept.write` there exports with settings of number 1.** Here `offer` copies such a file and writes
  its marks. After the merge `offer` and `develop(version=, out=)` must still write them.
- **`offer` hands `_say_marks` the picture here, and its marks there.** The picture is right.
- `history.py` has a class `Kept` too. Two of one name in the bench are easily mixed up.

`test_one_call_says_the_marks_of_a_photograph_a_picture_and_a_file` guards the first of these. For the
second there is no test: keep a picture that code made over a layer with a debt, offer it, and read
the record beside its JPEG. The findings R1 to R5 lie in files that the merge joins without a
conflict.

## Second read of round 5

**MAY MERGE WITH THE SETTING OFF.** Read: the author's head `01a6af4f3` (tree `21f4916b5`), with
`main` `47a538a85` in it. `STREHL_EDIT_HISTORY` stays off: R1 to R5 are mended, and four new faults,
S1 to S4, need a layer to show themselves. S1 and S2 lose a debt without a word, so they come before
ON. Programs: the author's builds of that Rust, copied before they were run (SHA-256 `a5f4be4d...` the
desktop, `dc501ac4...` strehl, `73b9ba1a...` strehl-history). The reviewer built nothing. The probes
are `round-5b-files.py`; what they printed is in `results-5b.txt`. Made photographs only. The later
merge of `26a00323d` was not read.

### What is new, in order of weight

- **S1. A merge by a rule sheds its debt on a large photograph (MEASURED,
  `small_box_of_a_large_picture`, `small_box_seen_before`).** A function of the agent's that calls a
  finished place, such as `lambda p: a(p) * .9`, learns the marks of that place only while it runs.
  `of_picture` asks for the marks before it reads the light. Up to 8 million pixels the whole picture
  is made first, so it is right there. Above, with a mask smaller than 2 million pixels, only the
  place is made, and later. The layer then has number 2, no NOT TIMED and no rule, and so has the
  export. Every real photograph of the owner's is above. Asking after the light is read is not enough:
  where an earlier session made that place, the code does not run at all. **The mend:** `Code`
  collects `.marks` of all that its function leans on when it is made, as it does for `margin`, and
  `of_picture` asks after the light as well. (The border was put at 100,000 pixels for the probe; no
  picture of 60 MP was made.) Handed over as the place itself, or straight as a function, the debt is
  there.
- **S2. A function that reads a picture sheds the debts of the layers in it (MEASURED,
  `a_function_reads_a_debt`).** Take `pic = develop(S)` with an owing layer in it, take that layer
  off, and lay `lambda p: pic.crop(...)`. The layer says *drawn*, but not NOT TIMED. The same picture
  laid straight owes it. `read_by` passes on marks and the masters of other captures, and not the
  debts of `pic`'s layers. It was so in round 5 too, and was missed there. **The mend:** `read_by`
  gives those debts back, and those of `handed_in`.
- **S3. The same function over a picture made by a rule is refused**, with "`a merge by a rule, ...`
  is no mark of a layer" (MEASURED). Nothing is lost, but the words help nobody. The mend of S2 is its
  mend: these words are debts and not marks.
- **S4. `again=` of a picture of the SAME photograph takes the old layer into itself (MEASURED,
  `same_photograph_again`).** The mend of R5 makes the picture anew from the settings of now, and the
  layer that is run again is still in those. At full strength it lays its own old pixels: 18,029
  before and after the photograph was made lighter, where a fresh one gives 25,623. At half strength
  it creeps with every call, though nothing changed: 23,725, then 24,674. **The mend:** `_anew` leaves
  out the layers that are run again, as `without=` does for what lies beneath.
- **S5, older, also on `main` and with the setting off (MEASURED on `47a538a85`).** Where the
  photograph's own render is NOT TIMED, a file of code *after* the curve has no record at all. Code
  before the curve and the plain picture say it. Not of this branch, and no reason to hold it.

### A. The merges

- **`kept_with` is gone, and nothing went with it (MEASURED).** Code before the curve, after it, and
  by a rule, each over a layer with a debt, kept and opened by another session: the picture, a TIFF, a
  small JPEG, a PNG of a part, offers open and blind with a turned frame. Each says *drawn*, NOT TIMED
  and NOT CLEARED, and the debt in words. The one by a rule names its rule too. A kept picture with
  `layers=False` is refused with a way out.
- **`test-help.py` is not weaker.** The pattern only finds which names an answer lists first. It has
  the kinds of both sides now, so more names compete for the first three places. The numbers to reach
  are unchanged.
- **The rule door:** `handed` stands beside the marks of the layers in every one of those files, once,
  and the record still reads. `pace.py` and `__init__.py` are both sides, unchanged in sense
  (VERIFIED).

### B. The mends

Each mend's test was run on the bench of the commit before it: **all twelve fail there**, each for the
reason that it names (MEASURED). At the head the probes of round 5 give the mended answers.

**R1, attacked again** (MEASURED, `again_and_...`):

| What happens after the library was asked | What comes of it |
| --- | --- |
| The word goes before the first undo, or between two | The layers are off. The error names each, and the step that brings it back. With the word given again both come back |
| Another agent takes the same layer off | Refused, nothing else moves |
| Another agent lays one over it, or moves a slider | All stand. The other's layer then lies beneath the new one, which was reckoned without it and hides it where both lie |
| A person holds it | Refused, the layer stays on |
| `strehl-history` is older and lacks the question | Refused before anything is off, with the line that builds a new one |
| Ctrl-C after the undo was written and before its number was noted | The layer is off, and nobody says so. Rare; the history has the step |

The first row is as good as two calls can be, but its error quotes the library's "Nothing was changed"
beside "step 1 is off now": the quoted half should go. One question that takes off and lays
under one lock would close it, and the last row too. That is for later.

**R6** is followed three deep. Slots, an attribute of the class and a fourth depth are not (MEASURED).
The page should say "three deep".

### C. The two new mends

- `d652a4b9c` is sound. Two functions that differ only inside an inner one have two identities, so no
  old picture is shown for new code (MEASURED).
- `8d1c9aa23` is sound for a finished place or a function laid straight, a kept name, an offer and
  every file. S1 and S2 are the two ways on which the debt is still shed.

### D. Off is off

`desk.py off`, the author's desktop of this head beside the desktop from before part b: 20 commands,
the same settings, files, exports and names in the snapshot, byte for byte (MEASURED).
`round-4-desk.py` part a: 24 other commands and 7 files, the same; one slider 0.5 off changes 5 of the
7. These are the author's builds, not the reviewer's, and of the head before its last merge.
`test-history.py` on the head: 64 tests, 63 passed, 1 skipped (MEASURED). The other suites were not run
again.

### E. What stays open

None of it holds the merge with the setting off. R6 and R8 need a layer, and R7 needs the setting. The
failing test is of the desktop's tiles. The branch touches neither that file nor its test (VERIFIED),
so it is most likely older (ARGUED; not run here). It wants an answer of its own: 2 of 10 is often.

### The conditions before ON, changed

Met now: 11 (R1) and 12 (R2, R3, R5). New: **13. S1 and S2 mended and read**, before a mix or a
function on a real photograph; S3 goes with them. **14. S4 mended**, or `again=` refused for a picture
of the same photograph. The others stand as they were.
