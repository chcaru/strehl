# Review of step P2, part b: the desktop on the history file

Lane `tb-review-p2b`, on the author's head `6069c1501`. Labels: MEASURED, VERIFIED (read in the code),
DERIVED, ARGUED, UNVERIFIED. The reviewer wrote none of the code under review and changed none of it.

**Verdict: fit to merge behind its setting** (and again after the [second read](#second-read)). With the
setting off this build gave the same settings, files and exports, byte for byte, as the build that it
replaces. **It is not fit to be switched on for a real photograph yet.** Five mends come first (section
A), and four more before it is ever a default (section B). Each of the five looks like a few lines.

## A. Before anybody switches it on

| | What happens | Probe | The change |
| --- | --- | --- | --- |
| A1 | An agent's step is **set aside, and the agent is told "applied"**. It can come when an agent acts while a hand is at the same slider. It also comes always when an agent's first command sets the ground's key on a history that the bench began: Strehl signs its own key a moment earlier. The reason stands only in `history.note` | r9, r10 | `done.aside` is the command's error, as a refusal is |
| A2 | With a history that cannot be used, an **agent's undo takes back the person's step** (the shared list of 64). The record admits it; the row forbids it | r1 | With the setting on and no history open, an agent's `undo` and `redo` are refused |
| A3 | With a damaged history an **agent's export goes, though the person had set a limit**. Part a ruled that such a history offers nothing, and the window's own sentence says so | r2 | With the setting on and a history that is there and not used, `agent_signs` refuses exports |
| A4 | Strehl's key at the opening can **write over an agent's key** that landed in the second before it. `begun` asks the copy in memory whether a key stands, not the file under its lock | r14 | Ask inside the lock |
| A5 | `check-history-smoothness.py` **cannot finish**: it reads `"p95"`, the harness writes `"p95_ms"`. `KeyError` after the first pair | below | The right name, and one dry run |

A4 answers the brief's question: the author's mend is right for everything but the key itself.

## B. Before it is ever a default

1. **The window's thread waits for every agent's command, not only when the lock is held.** The record
   says "only when another program holds the lock". It waits for the whole of the thread's work: read
   and check the file, add, flush, lay the steps, list them. In a debug build, as growth and not as a
   timing: 12 to 30 ms at 10 lines, about 0.1 s at 1,000, 0.4 to 0.6 s at 5,000 (r8). With the lock
   held: 2.0 s (r7). The answer has to come from a later frame.
2. **The file grows with the square of the work.** Section 7.
3. **A photograph that is merged again in its own place loses its history, and the window has no way
   back.** It says to use `the call "belongs"`, which no button makes (r5, picture below). Undo is the
   list of 64 from then on. For a person who renders again often, this is the usual case. The author's
   list of what is owed does not name it. `copy_to` for a new render is not called either, as part a's
   section 8, point 7, asked.
4. **An edit that meets the damage cannot be undone** (r6). It is kept and saved; the list of 64 starts
   empty after it.

![A photograph merged again](review/rendered-again.png)

## The nine questions

**1. One file, two writers. Holds.** MEASURED, `review/files.py`, a third small writer of the reviewer's
own; output in `review/results.txt`.

| The file | What the model does |
| --- | --- |
| A value changed, the check left | names the line, goes on |
| A value changed, its check right | names the next line: "was written after another line 2" |
| The same in the last line, or with every later check made right | says nothing (part a said so) |
| Two lines with one number; a line cut in half; a value out of range; an undo of a line to come | shut, nothing added, the bytes stand |
| The same line twice; a wrong `prev`; a line gone from the middle | named, goes on |
| The last line cut in half: with a line end, without | shut; left out as a power cut |

The author's sentence is what part a ruled: "It is said and stops nothing: the file is its person's"
(part a, sections 5 and 10, the root's ruling). VERIFIED. Two bench hands with 30 steps each and the
desktop on one file: 76 lines, whole numbers, none lost, no false step (MEASURED, `desk.py two`). The
author's 5 and part a's 27 Python tests pass with the reviewer's build.

**2. Undo for each author. Holds while the history can be used.** MEASURED. In the model: an undo four
deep, by its number each time, gives and takes the same value; an agent that names a person's step or a
person's undo is refused; another agent's undo is taken back by the person (`files.py`). In the window:
eight presses of undo and redo with an agent between each step, a restart, and one switch four times
(r11); an agent's undo of a region that a person's slider sits on is refused (r12). It fails in A2 and
A4.

*Does a saved pile really fail?* Yes, but the author's test does not show it: it only asks that the
shadows are not 6. The pile was built here (r16): six undos of the old list give other files than a run
without step 7. Part a's own test builds one too.

**3. Setting off is today. Yes.** The replaced build was needed, since "every old test passes" says
nothing of what nobody tested. MEASURED, `desk.py off`: main `9ebe1fba8` and this build, 13 commands
each on a made photograph. Same settings after each, same file, same PNG and same TIFF by SHA-256, same
names in the snapshot. A file of nonsense under the history's name was neither read nor touched.
VERIFIED in the code: what runs anew is a few empty checks and one closure round the ground key; no
thread, no file.

`author`, `why` and `switch_step` with the setting off: **acceptable**. One script then serves both.
`switch_step` is refused with its reason, and `history` is missing from the snapshot, so an agent can
see that nobody signs.

**4. Two programs at once.** MEASURED, r7 and `desk.py lock`. A person's slider, key and ten looks of
the window take no time while the lock is held: **a hand does not feel the lock.** A person does feel an
agent's command: frames stop for as long as it waits, 2 s at worst, and a snapshot asked meanwhile came
after 2.5 s in place of 0.5. Leaving a photograph waits too (3 s for a lock held 3 s, 20 s and more at
most). Before a default: B1.

*The installed build beside this one.* Neither candidate 26 nor 27 has the stop for settings (VERIFIED,
their branches), so they write over the file without asking.

- **One after the other:** its change comes back as a step by "Strehl", *changed in another Strehl,
  nobody knows by whom*, and the history's bytes stand (MEASURED with the replaced build).
- **Both open:** if the installed one was opened first, its next edit writes its whole old settings. All
  that was done here since looks undone, in one step by "Strehl" (MEASURED with files, `results.txt`;
  DERIVED for the installed build). One Ctrl+Z brings it all back. This window does not notice: it looks
  at the history file and not at the settings file. Its next save says "changed on disk" and offers
  "Read again" (r13).
- The replaced build has the stop. It refuses to save, and nothing is lost (MEASURED, `desk.py older`).

**5. A damaged history.** Left byte for byte, also when it breaks under an open window (MEASURED, r6 and
the author's test). The settings file beside it is written as today; nothing else is. The person reads
why, above every tab, and that undo holds 64. They are not told *which* line in every case ("one line is
damaged"), nor what they can do. There is nothing yet: cutting a line is part h.

**6. The list.** Looked at in graphite and lightbox, 26 steps, two window sizes. **It fits the owner's
taste:** hairlines, a square switch, no cards, numbers at the right. What, who and when read at a
glance. Two wants. The switch does not say what it will do: the hover text tells the step, who and why,
and speaks of the effect only for a step of the merge (VERIFIED). And a long reason is cut in the row,
so it is read only by hovering. The pictures show the time of day, so only the one without a list is
committed.

**7. Growth and noise. Not harmless in the long run.** Each `saved` line names the steps in ranges, and
each such line parts the steps, so each is longer than the last. MEASURED, r15, one save for each edit:

| Edits | File | Of it the `saved` lines |
| --- | --- | --- |
| 100 | 79 KB | 55 KB |
| 200 | 253 KB | 206 KB |
| 400 | 894 KB | 801 KB |
| 800 | 3,438 KB | 3,251 KB |

A person's own edits do it as well as an agent's. Every step reads the whole file, so it feeds B1. In
the running desktop 70 steps at a slower pace gave 40 such lines, not 20 (`desk.py growth`). *The
change:* let a range run over lines that are no steps. Two desktops on one photograph do not answer each
other for ever: the file came to rest after one step (MEASURED).

**8. The safety of the tests.** VERIFIED by reading each. **No script of this step reads the owner's
settings.** One command in the record can.

| | Starts | Finding |
| --- | --- | --- |
| `p2b/exercise.py` | desktops | scratch `LOCALAPPDATA`, `APPDATA`, cache, `--capture-settings`, library, catalog. Safe. After a failure it leaves its desktop running; it asserts almost nothing |
| `p2b/looks.py` | screenshots | the same. Safe |
| `check-history-smoothness.py` | desktops, by `check-smoothness.py` | scratch `LOCALAPPDATA`, so the settings are scratch. But no `--capture-settings` and no `--output-dir`: the window names the owner's Pictures folder as its output. Nothing in Develop lists it. To be given both |
| `test-history-file.py`, `test-history.py` | `strehl-history` | it knows no settings. Safe |
| `app-edit-history-tests.rs` | no program | **the test's app is made with default launch options, so it reads `%LOCALAPPDATA%\Strehl\capture.json` and the files beside it.** It never connects, so no hold runs and no plug or heating can switch. The older tests do the same |

The author's runs had a scratch `LOCALAPPDATA` (their build surroundings, VERIFIED). But "To run it
again" in the record gives `cargo test ... edit_history` without a word of it. **Whoever types that
reads the owner's capture settings.** The record must say to set it; better, `CaptureWorkspace::new`
takes no default path in a test build, as the catalog already does.

**9. What is owed.** The smoothness script is **not fit to measure what a person feels**, also once A5
is mended. It moves the picture while nobody touches the history, so the new thread sleeps. It has to
press Ctrl+Z (the input script can now), and move the picture while an agent sends commands and while
the bench adds steps. A slider's drag needs a new target in the script, or a hand.

The lane of the next candidate tries, on a made photograph and scratch settings:

1. Rule 56 in turn: this build on, the installed one, this one. The step by "Strehl", all switches, the
   history's bytes. Then both open, the installed one opened first, and Ctrl+Z here.
2. A photograph merged again in its place, and one rendered to a new place.
3. A native window: Ctrl+Z and Ctrl+Y while a text field has the focus, held down, and in the middle of
   a drag.
4. A drag while an agent sends a command each second, with 10 and with 5,000 lines.
5. Close the window in the half second after a slider, and look at the file.

## Smaller things

- **A step between the loading and the thread is not shown** until something else is written: the thread
  notes the file's length after it reads. Nothing is lost (r3). One line.
- **Edits kept from a save that failed** go to the settings file outside the history (`flush`,
  `edit-workspace.rs`). The next look makes a step by "Strehl" that changes -0.5 to -0.5 (r4).
- After "Read again" the old list gets an entry that no undo reaches while a history is open (VERIFIED,
  `give_way_to_the_file`), so the undo button can be lit for nothing (ARGUED).
- The example name in the guide and in the refusal, "night agent", would better be a plain one.

## What was not checked

The installed build; a native window; a real keyboard; any timing; the light on a real photograph; a
history on a network drive; clippy, fmt and the whole suites, which were read in the author's logs only.

## To run it again

Set `LOCALAPPDATA`, `APPDATA`, `TEMP` and `STREHL_CACHE_DIR` to scratch folders first.

```text
python review/files.py <strehl-history> <fresh folder>
python review/desk.py <strehl-ui> <replaced strehl-ui> <strehl-history> <fresh folder> [part ...]
cargo test --locked -p strehl-ui --bins -- review_probes --nocapture   (add two lines: window-probes.rs)
```

A probe that fails is a finding. On this head r1, r2, r3, r5, r6, r9, r10 and r14 fail; r4, r7, r8, r11,
r12, r13, r15 and r16 pass. The author's 13 tests of the window pass beside them. Peak memory of the
builds: 9.2 GB.

## Second read

Of `6069c1501..5ce0914a2` only. **Verdict: part b may merge now, behind its setting.** A1 to A4 are
mended, and the setting off is still the replaced build byte for byte. Before a real photograph the
setting needs no more mends; before a default B1 to B4 stand as they were. The smoothness script needs
one more round before its verdict counts (below), and that does not hold up the merge.

**The probes again** (MEASURED, debug build, scratch surroundings, `cargo test ... edit_history`): 34
pass, 2 fail. r1, r2, r3, r9, r10 and r14 pass now, unchanged, beside the author's versions of them. r5
and r6 still fail; they are B3 and B4, owed. `desk.py off`: the same settings, files, exports and names.
`desk.py lock`: an agent's command still holds the window for 2.4 s (B1). `desk.py older`: as before.

| | Verdict |
| --- | --- |
| S1 | Done for this step's tests. The reading is right and the cure works, see below |
| S2 | Holds (VERIFIED, and its test) |
| A1 | Mended. The step stays in the history, switched off, and the answer names it |
| A2 | Mended. It also refuses an agent's undo when no photograph is open, so its own change to the library cannot be taken back that way. Acceptable (VERIFIED) |
| A3 | Mended. The view bundle really holds no edits: it copies only the `.json` and `.tiff` files that the merge's own receipt lists, each by its hash (VERIFIED, `session-bundle-export.rs`) |
| A4 | Mended, in the model: the question is asked under the lock |
| A5 | It runs to its end (MEASURED, one dry pair). Its verdict is not sound yet |

With A3 a photograph that is merged again in its place cannot be exported by an agent at all until B3 is
built. That is the safe side, and it makes B3 more urgent.

**S1, the older tests** (MEASURED). With a panic put into `default_path()` in the reviewer's folder, 218
tests in 32 files asked for the real settings' place. One of them, in `capture-workspace-tests.rs`, only
compares the path. So 217 tests in 31 files read there; the author counted 30. No other test asks. The
three lines in `local_data()` are right: three runs of the whole suite with them gave 2171, 2172 and
2173 of 2173. The three tests that failed, two in one run and one in another, are of the lamp, the guide
frames and the survey, and passed in the other runs; a compiler was at work beside them, so it is taken
for load (ARGUED). Nothing was written under `LOCALAPPDATA`, nor in the folder that the tests then
share. They belong in a small lane of their own, soon: until then the whole suite reads the settings of
whoever runs it.

**The smoothness script.** It is now the right exercise: a hand at a slider, undo, an agent at the same
file, short and long, and it notices when the history slept. Its *verdict* fails in two ways
(`review/gate.py`, made numbers through the script's own functions; output in `results.txt`):

1. **It does not see a hitch.** A drag has about 100 frames, so p95 leaves out the five worst. Two
   frames of 200 ms in every drag are "no regression". A person feels exactly those. The harness has
   p99, the longest frame and the count over 33 ms already; the script has to read them.
2. **It takes the worst of six drags.** That is above nought for two equal builds. Where a drag's p95
   wanders by 0.5 ms, 38 of 100 equal pairs of builds are called a regression; by 1 ms, 94. In the dry
   pair here the worst drag gave +5.1 ms and the mean of the six +0.4 ms. So the author's "hint" of a
   few milliseconds is no hint. The median of the six, and a run of the same arm twice first, mend it.

It still does not measure an agent's commands through the control interface (B1), leaving a photograph,
a real keyboard and mouse, or a history that grew with its `saved` lines (B2: the made one has none). In
the arm that is on the picture also changes with each step of the agent, which is a true cost and
belongs in the reading.
