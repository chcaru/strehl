# Step P6: `compose`, pulled apart; a layered file

2026-12-29, ledger row `agent-toolbox-apart-2026-12-29`. The step is described in
[the design](../../../docs/proposals/2026-12-agent-toolbox-4.md), section 15. The lines it is held to are in
[lines.md](lines.md); two readers' looks at them, before any page was made, are in
[reviews/lines-read.md](reviews/lines-read.md). The piles, the pages and the numbers counted beforehand are in
[pages.py](pages.py). Every check named here was run by the author of the code (author-run).

## What is there

- `S.steps()`: the steps of a photograph that are on, in order, each with who, what and why, and with the
  picture before it and after it.
- `compose(S, 'how it was made', S.steps())`: one sheet a step. Flat it is the photograph.
  `c.pane('a step', None)` shows it without that step and leaves the photograph alone; `c.take_over()` then
  takes the step back there too.
- `c.apart`, `c.turn`, `c.tilt`: any page of `compose` pulled apart, straight or seen from the side, with a
  thread from every pointer to its place. `group=` makes several panes one sheet.
- `S.steps(merges=['a render', ...])`: renders of the photograph as sheets under its steps.
- `c.write('x.psd')` or `.psb`: a file with layers, one a pane under its name, one folder a group, the flat
  page behind them, at 16 bits or 8.
- `panes('x.psd')` reads such a file back, and `.against(c)` says what was changed in it, and whether the
  file changed or the page.

## The settings file and the history

These words stand on the pages of `compose` and of `S.steps()`, for whoever has heard of neither:

> A pane of S shows the photograph with every step that S.history() lists as on, within what its person
> allows. develop(S) reads the settings file instead, where a slider that was moved through the history
> stands only once Strehl's desktop was opened on it.

So the two can show two pictures of one photograph. That is a fault of main, found here and not touched
here: it belongs to the lane `tb-history7`. Until it is mended, the picture that a page shows is written by
saving `offered(S)[0]` as a JSON file and calling `develop(S, that_file, out=...)`. After the mend `develop(S)`
with the switch on must give the same picture as that reference, 0 codes off. The line can be asked once
both are on main.

## A person's steps

A step of the person has a sheet of its own. The picture before it is had by reading the history up to a
line, on a copy, with nobody's undo of it and nobody's name under it. The sheet says that no agent switches it
off, and `c.pane(it, None)` is refused in the words that a real `undo` has.

There is one case in which a step has no sheet of its own: a person took back a step of the person's own, and
other steps lie between the two. The history up to a line in between still has that step on, and no agent
takes it back there. Those steps lie together in the next sheet that can be read, and it names them.

The tests sign as a person on made photographs only, with the history program's own switch for it. The call's
code has no road to it, and a test holds that.

## What differs from the design, or from what a reader may expect

- `c.take_over()` writes one line in the history for each step that it takes back. The design says one step.
  It is all of them or none, and it prints the lines and how to bring them back.
- A page of steps that lies flat is always the pictures, whatever `show=` says, and says so.
- Five lines made in one `with step('legs')` are one sheet.
- Where readers of the file may differ, the plainest form was taken: every layer blends as `norm`, with no
  mask, no effect and full opacity; its cover holds the strength. Rows are packed as runs of bytes. A name
  stands twice, short and whole. The flat picture lies bare.
- All in the file is pictures. No word can be retyped there, and a light under a pane is baked into the
  picture that it lights.

## What the file was read by

- An editor: UNTRIED.
- `.psb` and 16 bits: psd-tools 1.29.0, asked by the reviewer over seven files and 58 layers. Names, order, folders, places,
  dots and the flat picture are all equal. It forgives what an editor may refuse.
- The flat picture: Pillow at 8 bits and ffmpeg at 16, each with no help of ours.
- The layers at 8 bits: Pillow finds the names, the places and the order by itself. The dots of a layer it gives
  only with the test's help, in three things. Pillow 12.2 counts where a layer begins from the start of all
  layers and reads from the start of the file (VERIFIED in its source), so by itself it loads no layer of
  any such file. It takes the four planes for red, green, blue and cover in the order in which they lie,
  whatever number the file gives them. And it lays a layer on the whole page. With that help every dot of every
  layer of the six pages is the bench's.
- The layers at 16 bits, inside the tests: a reader written for them from the published layout, which shares no
  line with the bench.

## For the lane of the pile that turns under a finger

The page that answers a finger, and the film, are step P7. What this step hands them:

- `c._drawn(k, (apart, turn, tilt))` gives a `Drawing`: its size in mm; its parts, the lowest first, each
  with the pane's name, its group and its marks; for each sheet six numbers that lead a place of the flat page to
  the drawing; and which panes lie on which sheet.
- `apart.ways(view, size, how many, k)` gives those six numbers for any view, so a page in a browser can
  reckon them again while it turns. The sum is at the head of `apart.py`.
- `c.write('x.psd')` holds the same as a file: dots, places in mm, the order, the groups, and the six numbers
  of every sheet as a table, which `panes('x.psd').table` gives back. A page that turns should be laid flat for
  it: then each layer is one picture, and the browser places it.
- A film of the turning pile is one `c.write` of a `.png` for each `c.turn`. The size of the drawing changes with
  the view, so take the largest and lay each in its middle.

## Owed, and by whom

- Layers on a real photograph: NOT RUN, the history refuses a layer where no person has allowed one. Its owner
  would have to say one sentence, and press what it names: "Layers may be laid in this library: Develop,
  Versions, Allow layers."
- A person opens the file in an editor with layers, and says how it shows them.
- `develop(S)` held against the reference of line A, once `tb-history7` is on main.

## Line by line

All but K author-run, against main 2e07d6ec9 as the bench whose exports and pages are the truth. The tests are
`scripts/test-bench-apart.py` (A, B, G, H, H2, I, L, M, N, and D's `show=` and history) and
`scripts/test-bench-panes.py` (C, D, E, F, J and memory).

| Line | Result |
| --- | --- |
| A flat it is the export; B a step off is a real undo; L histories that are not whole | Met on made photographs. A and B also on a copy of a real one at full size, with five steps of settings; layers there: NOT RUN |
| C a second program; D flat is today's page; E read back; F what was changed; J nothing written over or told | Met |
| G straight, to the code; I threads | Met: 0 codes off on the plate and on `full()`, at 300 and 254 dots an inch |
| H turned as the sum on paper says; its twin, other programs draw the same | The sum: met. The twin: **NOT MET as it was first measured; met on both pages in all three views with the measure mended,** no bound moved; below |
| H2 the error is small beside that of 2 degrees | Met, 24 of 24 on `full()` and the mended plate, least 28.1 times |
| K a reader with only the file | Met in the words below, and in no others |
| M a switch of the merge; N take it over; memory | Met: 22.8 to 29.5 bytes a dot, where 40 are allowed |

## The checks that were run

Author-run, on the final code but for what is said, with the two programs of main 9deea64dc, one set at a time.

| Command | Result |
| --- | --- |
| `with-a-program.py`, each set by its name in a run of its own, before the fault of the next section was mended | 13 of 13 sets well: `m1` 43 tests, `p1` 70, `apart` 52, `arms` 78, `compose` 67, `finish` 15 (1 skipped), `gaps` 75, `judge` 61, `replay` 18, `rule` 9, `panes` 31, `withstack` 101, `history` 77 (1 skipped) |
| `apart`, `panes`, `compose` and `history` once more, after it was mended | 4 of 4 sets well: 54 tests, 31, 67, and 77 (1 skipped) |
| `test-help.py` with a program | 97 tests, 0 failed, 0 skipped, after its typed list of calls got `steps` |
| Line D's twin: `test-bench-compose.py` and `test-history.py`, not changed, here and on main | Without a program: 67 and 77 tests, 3 and 73 skipped, here as there. With one: 67 and none skipped, here as there; 77 and 1 skipped, here as there. Main's set was first run with `STREHL_EDIT_HISTORY=on` and failed 5, a second time too: the set wants that switch unset, and passed so |
| `python scripts/test-asked.py` | 31 tests, 1 skipped; run before the last small changes of the pages |
| `python scripts/asked.py taken --against 2e07d6ec9` | "None lost", exit 0 |
| `python -I experiments/agent-toolbox-4/final/check.py .` | Exit 0 |

**Again, with main 9478ba853 merged in,** author-run, the same programs. No crate has changed between them.

| Command | On | Result |
| --- | --- | --- |
| `with-a-program.py`, all sets, one at a time | 83026a19b | 14 of 14 sets well: `panes` 36, `apart` 59, `compose` 67, `history` 77 (1 skipped), `help` 97, `m1` 43, `p1` 70, `arms` 78, `finish` 15 (1 skipped), `gaps` 75, `judge` 61, `replay` 18, `rule` 9, `withstack` 101 |
| `test-bench-near.py`, `test-bench-retouch.py`, `test-bench-fills.py` | 83026a19b | 129 tests, 61 (2 fail as expected), 47: OK |
| The sets that the last mends touch, once more | 0fabb632c | 5 of 5 well: `apart` 62, `panes` 37, `compose` 67, `history` 77 (1 skipped), `help` 97, with the first screen and both trial screens |
| `test-asked.py`, `test-bench.py` | 0fabb632c | 31 tests (1 skipped), 27: OK |
| `asked.py taken --against main` | 0fabb632c | "None lost", exit 0; the figure is .940 against main's .946, NOT MET, see "How it is found" |
| `python -I experiments/agent-toolbox-4/final/check.py .` | 0fabb632c | Exit 0 |

The first screen has 43 lines here and on main, by the same command. The 45 of earlier counts were taken with
other settings of the shell. Against main it only gains the names `panes` and `steps`.

**Without a program both new sets broke, and nobody saw it before main's gate did.** With no engine named, `apart` ended
with 12 errors, `panes` with 85 errors and 8 failures. Why the light runs did not show it: the launcher of this lane named
the two programs in every run of the two new sets, and only `compose` and `history` were ever run without; the reviewer
named them too. Now whatever asks for a photograph's dots is skipped, in the words that the other sets use. All twelve of `apart` need the engine in truth: the
place of a pane is read off the developed picture. Four tests of `panes` do not, and lay a page without a photograph where
no program is named. Author-run, MEASURED, on the mended files:

| Set | Without a program | With main's two programs |
| --- | --- | --- |
| `test-bench-apart.py` | 62 tests, OK; 58 of them skip, `unittest` counts 61 with their parts | 62 tests, OK, none skipped |
| `test-bench-panes.py` | 37 tests, OK; 30 of them skip all or a part, `unittest` counts 93 | 37 tests, OK, none skipped |
| `test-help.py`, `test-asked.py`, `test-bench.py` | 97 tests (70 skipped), 31 (1 skipped), 27: OK | As above |

## On a real photograph

Lines A and B, author-run, with a script of this lane that wants the kept files of this PC. Five steps by an agent,
all of them settings: a heal, exposure, Relief at .8, vibrance, shadows. Every reference is an export by main's
bench from a store of its own, in which the steps were recorded anew. MEASURED:

| | A quarter of the finished picture | The whole true master |
| --- | --- | --- |
| The file, a copy | 3349 x 4571. A finished file of 16 bits, its sRGB curve undone: a real photograph's dots, but no value above white or below black | 6336 x 9504, the linear merge itself: 374,281 pixels above 1, 6.9 million below 0 |
| A: the flat page against the export | 0 pixels off | 0 pixels off |
| Must fail: against the export before the last step | 11.9 million off | 19.4 million off |
| Each of five panes against what its step did | 0 wrong | 0 wrong |
| B: the heal, Relief, the shadows switched off, each against a real `undo` | 0, 0, 0 off | 0, 0, 0 off |
| Must fail: the same against the flat page | 5,008; 11.8 and 11.9 million | 5,007; 16.9 and 19.4 million |
| Switched on again, against the flat page | 0, 0, 0 off | 0, 0, 0 off |
| Master and history by their SHA-256, before and after | The same | The same |
| Most memory, the page's own program | 0.59 GB | 1.33 GB |
| Most memory, the programs that it starts | 1.06 GB | 4.39 GB |
| Time: line A; line B, one step | 42 s; 60 to 73 s | 129 s; 195 to 772 s |

The times are no measure of speed: other lanes worked beside it, and line B counts the building of its own
reference and two pages. The most memory goes to the engine's export
with Relief on: 3.9 to 4.4 GB, against 2.0 GB without it. The page itself stays at 1.33 GB.

**What it showed that the made photographs did not:**

- **No step could be switched off where a photograph names no settings file.** The history of such a one lies in
  the bench's own folder and says at which place it was begun. A page asks `undo` on a copy that is thrown away;
  the copy lay elsewhere, and was refused each time. Every made photograph of the tests had a settings file.
  Mended: the copy names no place. The real history is asked first, and one that was carried to another place is
  refused as before. Two tests hold it: the first failed before the change, the second holds before and after.
- **A finished picture is no photograph for `stack`,** and it says only that there is "no master among" the
  names. It does not say that a TIFF is there which is not linear. NOT BUILT, for the next round.
- A large photograph makes a picture for each step that stands on a page: 2.2 GB on disk for six. The call says so
  before it makes them.

Two faults of the script, and none of the bench: its first references were made from a folder that did not hold the
history, and its first run at full size stood on the finished picture. That run was stopped by its author after line A
and before line B, and was made again on the true master. Line A had held there too, 0 pixels off.

## What an independent reviewer found, and its mends

Four faults, all measured by the reviewer's probes on 6701e7cdf. None of them changes a photograph. Each has a test that
failed on that code, author-run, and holds now.

- **A page could not be opened any more** where its person held the place of a step that was switched off on it
  before. Each opening asked `undo` for every step that was off. It asks now only when a further step is switched
  off. Such a page opens, says that it cannot be drawn so and why, and `compose(S, its name, S.steps())` puts it right.
- **A folder's name could leave in a layered file:** the switches of a render went into the table as they stood, and
  the guard stopped at the first space. It runs over every row of the table now, and takes names with spaces, shares,
  `~` and paths without a drive. It takes a word too many rather than one too few. A name or words that somebody typed on
  the page stay as they were typed, for they are drawn; the call says which of them tell of a folder. A render that is
  laid as a sheet is called by its label, which is the name of its folder where the file is called `master`. The page
  shows it too, so it stays; a label of one's own, `s.sheets[0].name = 'the old switch'`, takes it out of both, and a
  test holds that.
- **The first page of a photograph with a crop in its person's settings was uncut,** and said nothing. The cut is read
  before the page takes its size, and is told.
- **`against` said that nothing differs** where an editor had changed how a layer is filled, its newer effects or its
  mask of lines, had made it act on what lies under it, or had changed the flat picture alone. All are named now, on a
  layer and on its folder, and whatever this reader does not know is named by its four letters. The table has the number
  of the flat picture. When nothing is found, the call says what it looked at; the page says what it does not see.

The reviewer also found that the miss of H's twin, below, lies in how it was measured: the other program stretches 2,141
dots to 2,142, and drawn at the exact scale the plate is .000278 off, where .0005 is allowed. And that psd-tools reads
the `.psb` and 16 bits with all dots equal. The reading by psd-tools was not run here.

**The verdict: merge after mends.** What the reviewer's own runs say:

- **A and B: met, over 241 histories made by chance and 848 answers against the real `undo`: 0 differ.** 448 times both gave
  the same settings, 400 times both refused in the same words. It compares settings, not dots. Layers on photographs that
  name no settings file were not among them.
- **B's "real undo" is the history's own replay, and there a layer keeps its dots.** Where one was made over a step, the
  picture without that step can differ from one on which the step was never done, by up to 7,200 of 540,000 dots. The page
  of `compose` says so.
- C to I, H2, L, M, N and memory: met. F as it is written, and too narrow: the fourth mend. D, E, G, H2, I and the sum of H by
  this lane's tests, run again. **J was not met:** a folder's name could leave, the second mend.
- Not looked at: full and quarter size, layers on a real photograph, how an editor opens the file.
- With `STREHL_EDIT_HISTORY=on` in the shell the same 5 tests of `test-history.py` fail here and on main. They are main's.
- Its two numbers: 825 lines by hand against about 78 calls, and 112 seconds to its first result that another can repeat.

**Clauses that no test held.** The reviewer took 38 out of a copy, one or more at a time. 22 were missed by nobody. Three of
them guard a refusal or what is sent to others, and each has a test now that fails without its clause (MEASURED):

- `no-program`, a history lies there and its program does not: `test_a_history_is_there_and_its_program_is_not`.
- `paths`, a path in what is told: `test_what_is_owed_tells_no_folder`.
- `others-step`, a step of another photograph: `test_a_step_of_another_photograph`. **Writing it found a fault.** The clause
  stood too late: a step taken from `S.steps()[n]` was looked for by its number, and where this photograph had a step of
  the same number, that one was laid without a word. The photograph is asked first now.

`odd-told` is held since the four mends. **18 are open,** by the reviewer's names: `group-told`, `other-size`, `other-view`,
`folder-opacity`, `folder-hidden`, `table-form`, `zip-diff`, `frame-out`, `step-frame-key`, `old-sheets-off`,
`group-is-a-pane`, `pane-is-a-group`, `no-place-check`, `no-place-stood`, `taken-away`, `lowest-off`, `order`, `still-on`.

**A healthy history that gives no page.** 10 of the 241, all with a hold: a page takes later steps back on a copy, and a hold
or a line of its person refuses that. No picture is wrong, but the words did not say why. They do now: the step, and the
history's own refusal. A test holds two such histories. The reviewer's `fuzz.py`, run by the author with the new words over
120 histories (seeds 1 to 3): 472 answers, 0 differ, 6 without a page, and each of the 6 names its cause. That there is no
page stays, and is the first entry for the next round.

## Line K, counted by others

**MET with an independent reader of the format (psd-tools 1.29.0), by an agent; that an image editor opens the
file and shows the same: UNTRIED.** The key's writer, who is neither author nor reader, judged. The first
reader had the plate: 41 of 41 answers right. The second had the same page with two names changed over: it
named these two and no other. This lane prepared the two files, the page of help, the questions and the rule
of judging. The count is not its own. The limits:

- The sources stand only in the bench's own table inside the file.
- The plant is an easy one: both layers show their own word.
- One reader a file.
- Three sentences were added to part 1 of the questions by the one who arranged it: that the picture is a made
  one, to quote the words, and that more than two sentences are allowed.
- The page of help was mended on the findings of the key's writer before any reader saw it. It says that a
  title, a bar, a picture and the list have no source, so those answers were partly handed over.

The readers and the key's writer named 21 faults. What became of each:

| Faults | What was done |
| --- | --- |
| 1, 2: the bar's remark and the list of sources lie on each other, and the list runs off the page | Mended in `pages.py`: the list stands at the right, folded. `compose` had said both, each time that the plate was written: "Look: 'bar' and 'sources' lie on each other", "Look: 'sources' runs over the edge of the page". The author did not read it. So no call is missing here |
| 3, 4: no "text" for the bar and the list; rows of two shapes | Mended in the file: all that a layer shows as words, and rows of one shape |
| 5, 6, 7, 17: "sha", the other entries, the order of the numbers, down before across | Mended in the page. A test makes "sha" and "place" from the page's words alone, with the strange reader |
| 8, 20: a name can be wrong; what the file alone can tell | Mended in the call and the page, see below |
| 9, 10, 11: the layers together and the flat picture; what hiding does; a step, the marks | Mended in the page. The sentence on steps is in a file only where the page has steps |
| 12, 13, 18, 19: the ring and the frame, who read the word, the colour of the page, 16 bits read by another program | Mended in the page |
| 14: "it runs as it stands" beside "its example has not run on this PC" | Not mended: every page of the bench is printed so, and both are true. It is for whoever keeps `help` |
| 15: one long paragraph | Mended: seven paragraphs. That somebody with only an editor cannot follow them stands: UNTRIED |
| 16: dots and px | Not mended: the page says dots throughout; the questions are not this lane's any more |
| 21: whether `beetle` fits cannot be seen from the layer | Not mended: true of the question |

**Two names changed over in an editor, the table left as it was.** The key's writer found it in the code. As it
stood, the layer called `mirror` got the source `seen`, though it held the words of `pit`, with no warning;
`against` said "has other dots" of both, and that the order had changed. MEASURED with the test, which failed
first for all 21 pairs of the plate's layers. Now a layer's row is found by its dots and its place: each keeps its
own source, and both calls say what it was called. Where dots and place speak for another row and do not prove
it, the layer gets no source, and the note says so. Where only the dots are new, the source is given by the name
alone, and the note says that.

## A line that was not met, and why

**The measure was wrong, not the drawing.** The reader's own `render` rounds a page of 2,141.3 dots up to 2,142 and
stretches it to fit, so what lies lowest is up to one dot off. Found by the reviewer. The tests of the turned page draw at
the exact scale now, by the same program, and ask the twin on both pages in all three views. No bound was moved.
MEASURED, share of dots that differ; every row is met:

| Page | View | Pdfium, .0005 allowed | Edge, .0015 allowed | Least that 2 degrees make |
| --- | --- | --- | --- | --- |
| `full()` | (52, 8) | .000006 | .000221 | .018611 |
| `full()` | (-30, 20) | .000009 | .000151 | .033392 |
| `full()` | (0, 35) | .000050 | .000428 | .032877 |
| plate, mended | (52, 8) | .000278 | .000351 | .032131 |
| plate, mended | (-30, 20) | .000221 | .000278 | .053649 |
| plate, mended | (0, 35) | .000345 | .000321 | .038426 |

H2 is met with them, least 76.9 times. What follows is the count as it was made first, with the stretched pages. It stays.

**H's twin, as written: NOT MET on the plate** (Pdfium 0.000599, bound .0005; MEASURED). On `full()`, CHOSEN
AFTER that number was seen: Pdfium under .0005, Edge under .0015, 2 degrees off fails both. No bound was
moved. `full()` is the page of `test-bench-compose.py` that the bounds were made for, and it is counted beside
the plate, not in its place.

The author's first proposal, "no worse than the same page laid flat, plus a margin", was refused by the
reader of the lines: the flat plate is off four times as much as the turned one, so a drawing four times worse
would have passed. Line H2 was written instead, before it had a number.

The plate laid flat is off in 0.0024 of its dots in Pdfium (MEASURED; .001356 at the exact scale, by the reviewer). Its .pdf is main's, so that is no
fault of this step, and it stands on the open list of [step P5](../p5/README.md).

**H2: met,** on both pages, in all three views, by both programs, 2 degrees to either side (MEASURED; own
share of dots that differ, then at -2 and at +2 degrees):

| Page | View | Pdfium | Edge |
| --- | --- | --- | --- |
| `full()` | (52, 8), seen before | .000346; .018912; .018625 | .000221; .020109; .019097 |
| `full()` | (-30, 20) | .000264; .033423; .034828 | .000151; .034277; .035854 |
| `full()` | (0, 35) | .001139; .059885; .033740 | .000428; .059740; .032877 |
| plate, first | (52, 8), seen before | .000582; .032220; .031885 | .000351; .034840; .033044 |
| plate, first | (-30, 20) | .000413; .052506; .054410 | .000278; .053823; .055979 |
| plate, first | (0, 35) | .001327; .065463; .037388 | .000321; .067394; .039349 |
| plate, mended | (52, 8) | .000547; .032659; .032270 | .000351; .035285; .033437 |
| plate, mended | (-30, 20) | .000404; .052581; .054515 | .000278; .053912; .056078 |
| plate, mended | (0, 35) | .001348; .065283; .037828 | .000321; .067137; .039839 |

The plate was mended after line K: its list of sources lies elsewhere. All lines that use it were counted again.
**H's twin is NOT MET on the mended plate either** (Pdfium .000547, bound .0005; MEASURED). H2 is met there too.

The least is 28.1 times, where twice is asked. Part of that could have been the drawing as a whole, whose edges
move when the turn changes. With each picture cut at the corner of its lowest sheet the least is still 28.8
times (MEASURED on the first plate, not a line). **One thing the sentence above on `full()` does not
say:** its .0005 holds in the first two views only. Tilted by 35 degrees alone Pdfium is off in .001139 on `full()`
too. The plate's number at (52, 8) was .000599 before the sheets were cut at their edges in the .pdf, and is .000582 since.

## Faults of this step that its own lines found

- **A page crashed** where a person had taken back a step of the person's own and another of the person's
  came after it (line L). The first run of the tests was green all the same: the test for that case took
  either of two outcomes, and the case that it made was another one. The history is now also read as far as
  the line before such a step.
- **A straight sheet had other dots than the flat page,** by up to 11 of 65,535 codes at the edges of lines
  (line G): the drawer reckons in short numbers, and further right they round otherwise. A straight sheet is now
  drawn by the very steps of the flat page.
- **A step held two whole pictures** for as long as its page lived, or, on a large photograph, 1,024 rows of
  each (memory). Nine steps now take what three take, 187 MB.
- **The disk was asked for room after the pictures were made,** and so was the call's word that they were
  missing (memory).
- **A file with a wrong length was read,** once with every dot beside its place (line F). It is refused.
- **Nothing said that a light under a pane is baked in,** where the pane does nothing else and so has no layer
  (line J). It is told at the layer of the picture that it lights.
- **Planes of an odd number of bytes** (line C): a reader that steps to the next even byte lost its place. They are
  even now, the added byte counted in the length.
- **Words that run over the edge of a sheet** were cut in the `.png` and not in the `.svg` and `.pdf`. No line
  asked for it; it was seen by reading. All three cut them now, as at the edge of a page.
- **Two tests of `compose` that were there before failed,** and not by this step's own lines but by line D's
  twin, the old set run unchanged. A `.png` was no longer written from `c.picture()`, so a reader's test
  could not plant a file that comes meanwhile. And the refusal of an unknown kind had lost the words ".png,
  .svg or .pdf". Both are as on main again.

## How it is found

30 plain questions, ten for each call, were written down before the search was asked. Two counts, author-run:
first with the ways of asking as they came, then with the final ones. Among the first three names stood:

| Call | First count | Final count | First of all, final |
| --- | --- | --- | --- |
| `compose` | 10 of 10 | 10 of 10 | 9 |
| `panes` | 8 of 10 | 8 of 10 | 7 |
| `steps` | 6 of 10 | 6 of 10 | 1 |

The six that miss in the final count: "my colleague sent the psd back, see what is different" (it says that
nothing fits), "was a label deleted in the file I got back", "see the image just before the contrast was
raised", "what would it be like if the second edit had not been made", "mark the pixels that an edit altered",
"what did merging with the other switch alter". No way of asking was added for them: a question that was made
into a line measures nothing. `steps` is found least well of the three.

**Kept questions that the new ways of asking took at first,** by `python scripts/asked.py taken --against
2e07d6ec9` (exit 1, "LOST: 3"):

| Kept question | Right | What happened | What was changed |
| --- | --- | --- | --- |
| "show me before and after" | `look`, `sheet` | `look` before, then `steps`, by the line "show me one step after the other" | The line is "go through the steps of the photograph in order" now |
| "turn it into a cartoon" | Nothing fits | Nothing before, then `film`, by "turns it under a finger" on the page of `film` | "swings it round under a finger" |
| "everything is a bit soft when I zoom right in" | `lost`, `drawing`, `texture` | `drawing` was the third name with 0.0547 against 0.0544 for `judge`; then `judge` was third. A tie, and no one line did it | Two weak lines left out, two reworded, and "who did what" taken off the page of `steps`. `drawing` is third again, by 0.00004 |

Now it ends with "None lost", exit 0. The third one hangs on a thread: the next lane's words may tip it again,
and it was never held for more than 0.08 likely.

**The figure is under main's: NOT MET.** `asked.py taken` counts how often the first name is right where the search voices no
doubt. After main 9478ba853 was merged in it was 158 of 169, .935; main's is 158 of 167, .946. Two questions had gone from
a doubted wrong name to a sure one, each by a hair, and by no single line:

| Question | Right | Sure of | Main | Then | Now |
| --- | --- | --- | --- | --- | --- |
| "is there room round the animal", of the build set | `peek` | `crumbs` | .472 | .506 | .499, doubted |
| "there's a piece of fluff on the eye, get rid of it", held out | `retouch` | `cover` | .4996 | .5011 | .5011, sure |

The first was mended in the words: `compose` had said one thing several times over, and six phrases of its page and two ways
of asking were left out. The figure is **158 of 168, .940**, "None lost", and the thirty questions above count as before.
The second was not. It moves because the bench has two calls more, not by what their pages say: with both left out it is
.4995. It could only be moved by words made for it, in the pages of `retouch`. It stands in a set that was held out, and
[the record of the search](../find/README.md) does not mend those: that would be tuning on them.

## For the next round, NOT BUILT

- **A healthy history with a hold gives no page,** see the reviewer's section. The page would have to read what stood before a
  held step without asking `undo` for it: the history program would have to give it.
- A step that is called `frames`, `the page itself` or `threads and names` can be recorded, and its photograph then has no
  page. The sheet could take another name, as it does for `before the steps`.
- A layer that claims 40,000 x 40,000 dots in a small file ends in MemoryError, not in words.
- `S.frame`, changed after a page was begun, does not change the size of the page.

## For the next round, NOT BUILT: a fault that a call names must be answered by name

`compose` names what is wrong with a page each time that it writes one, in lines that begin with "Look:". The
plate of line K had two such lines. The author did not read them, and the file went to two strangers. A fault
that is only printed is not read by an agent at work.

**What `write` would do.** Where a page has a fault that refuses, no file is written. The error holds each fault
in a line that can be copied into the call:

```python
c.write('plate.psd', accept={"'long' runs over the edge of the page": 'wanted: the cut shows the format'})
```

The words must be those of the fault, and each has a reason of the author's own. A word that fits no fault of
the page as it stands is refused as well, so an old list does not pass a new fault. Accepted faults and their
reasons go into the page's record and the table of a layered file, and are printed last, after the file's name.

| Named today | Then |
| --- | --- |
| A pane lies outside the page or runs over its edge; two lie on each other; one hides another; a pane hangs on one that is not on the page | Refuses |
| A mark lies nowhere on its picture; a pointer ends outside it, or where it is black | Refuses |
| A letter that the typeface has not got; a ring that nothing on the page explains; a bar asked for in mm that counts pixels | Refuses |
| Type that few can read; a picture drawn larger than its pixels; what full colour stands for | Carried: printed, and in the record |
| All that is said of steps: under a frame, late, without a sheet, seen only once pulled apart | Carried |

**What it would have cost this step.** ARGUED, not measured. One line in `pages.py`, the new place of the
list, at the first write of the plate; and one accepted fault, for the page `pale`, whose words run over the
edge on purpose. What the missing refusal did cost: two strangers' time on it, a second count of every line
that uses the plate, and two sets of numbers in this record.

**What speaks against it.** A draft is written twenty times, and nobody wants to answer for it. A fault can be
wanted. A tired agent copies the line and types "ok" as the reason: then it is a ritual, though the reason
stands in the record under the agent's name. And every script that writes a page with a fault today would stop.

**What the author of this step would choose.** The refusal as above, with a way round it for drafts:
`c.write(out, draft=True)` writes at once, puts `draft` into the file's name and prints the faults. So a page
with faults can be looked at, and cannot be taken for a finished one. `c.picture()` never refuses. Only faults
that whoever opens the page can see, or that make it say something untrue, refuse; what is a matter of taste
or of size is carried. If the list of those that refuse grows past what an agent reads in one look, the rule
is lost again: ten kinds are enough.

## A rule that was broken

Once, while a quiet flag stood, a shell line held `python --version`. It ended at once, and nothing else was
started under a flag.

## What was written by hand

**408 lines in 23 throwaway scripts, against 76 calls of the bench** (by 16 names, counted with `grep`): 262
lines until the lines were met, 146 after that, for the search, for line K and for the pages of help. The
`steps`, `panes` and pulled-apart pages among them are this step's own. The edits of the code and the tests are
not counted. The script for the real photograph came after this count: 193 lines more, so 601 in 24. A bench
that could keep a photograph in several stores would have saved most of it.

| What the lines did | Lines | The call that would have saved them |
| --- | --- | --- |
| Laid the written page, as other programs draw it, beside `c.picture()`, and asked in which pane they part | 69 | `c.check()`. The measure is there, inside the tests of `compose`: a page cannot ask for it |
| Put a photograph with a history into a store of its own, with a settings change of a person | 75 | `stack('made with settings', store=...)`, and a made person for tests |
| Looked into a file with layers, layer by layer | 33 | `panes`, which this step built |
| Asked how one written page differs from another, line by line of its `.svg` | 24 | A comparison of two pages |
| Asked lines A and B on a real photograph | 193 | As the row of the stores above, and `c.check()` |
| Planted a full disk | 13 | None: a test holds it now |
| Walked through the new calls once | 48 | None: it is a walk |
| Found out which words of a new page tip a tie between two other calls | 76 | `asked.py taken` says "not by one line, but by 70 of the new ones together" and stops there. It could try each word of them |
| Wrote the two files of line K, and changed two names over | 40 | None: a test holds the second now |
| Asked thirty plain questions and counted how many find their call | 15 | `python scripts/asked.py questions FILE`. Every lane is asked for this count, and none has a call for it |
| Asked a page of help whether it is whole, and which of its lines are too long | 8 | `python scripts/asked.py page NAME`, or `help.faults` with the widths in it: only `test-help.py` knows them |
| Drew the plate once to look at it | 7 | None |

None of these calls is built. `questions FILE` is the cheapest of them, and `c.check()` the most worth: it needs
a browser or a reader of PDF on the PC, and every page that is sent to somebody would gain by it.

**Time to a first result.** 28 minutes from the start to the first thing that somebody can repeat with one
command, `python experiments/agent-toolbox-build/apart/pages.py <an empty folder>`: the piles, and the counts
of what each step changes, from the export alone. 37 minutes to the first page pulled apart, with its first
tests. DERIVED from the times of the commits 9e2a22795 and fab52deb4.
