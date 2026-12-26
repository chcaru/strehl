# Build step P2, part one: the history on disk, and an undo for each author

Lane `tb-build-p2a`. The step is P2 of [the design](../../../docs/proposals/2026-12-agent-toolbox-4.md),
sections 8, 10 and 11. This part changes no pixel. Labels: MEASURED, VERIFIED (read in the code), DERIVED,
ARGUED, UNVERIFIED. An independent review read it *fit after changes*; section 10 has the changes, and sections 2
and 5 to 9 say what holds after them.

## 1. What is there today

All VERIFIED at main `5fd55d736`. `ui` is `crates/strehl-ui/src`, `edit` is `crates/strehl-edit/src`.

1. **The settings are one value.** `DevelopmentRecipe` (`edit/recipe.rs:119`) holds everything that Develop
   does. It is read strictly (`deny_unknown_fields`, line 118) and only as version 1 (line 441).
2. **Four parts of it lie outside its file.** Relief, the plate and the key areas are never written with it,
   the cleared dots no longer (`recipe.rs:162` to `178`). Each has a small file of its own.
3. **A region has an id. A heal and a dot have none** (`recipe-finishing.rs`, `ground-spots.rs:52`). So a list
   cannot say *which* cover a step touched.
4. **Undo is two lists of whole settings in memory,** `undo` and `redo` (`ui/edit-workspace.rs:174`). The 65th
   change drops the oldest (`1195` to `1198`). A slider's drag is one entry (`begin_edit`, `commit_edit`).
5. **Nobody signs.** The agent's `Undo` commits and calls the same `undo_edit` as the key (`ui/app-agent.rs:1030`,
   `ui/app-history.rs:252`). No command carries an author.
6. **Over it lies a second list** that says whose turn it is: view, development, projects, the render's settings
   (`ui/app-history.rs`, `Domain`). Undo of the photograph is one of four.
7. **Opening another photograph drops both lists** (`open`, line 535, `reset_document`, line 378). So does
   closing the window.
8. **Saving** writes `<photo>.strehl-edits.json` whole, through a temporary file (`save_recipe_checked`, `2205`;
   `write_json_atomic`, `2431`), and beside it `.strehl-ground-spots.json`, `.strehl-relief.json`,
   `.strehl-plate.json` and `.strehl-key-areas.json`. Each of the four is written only if it is the file that was
   read (`SpotsBasis`). **The settings file itself has no such check.** Edits that could not be saved go to
   `recovered-edits` (`ui/edit-recovery.rs`).
9. **Named versions** are whole settings, one immutable file each in `photo-history/<id>.json` beside the
   catalogue, not beside the photograph (`ui/photo-history.rs:177`). The catalogue lists them, 256 a photograph.
   Each is bound to the exact pixels by hashes. Restoring one first keeps "Before restoring ...".
10. **A new render gets copies** of the settings and the four files (`ui/jobs.rs:665`, `ui/app-develop.rs:1175`).
    A sixth file would stay behind.
11. **The command line writes nothing beside a photograph's settings.** `strehl develop --recipe` reads them,
    and stops when one of the four files is there and nobody said what to do with it (`refuse_silent_drop`,
    `strehl-cli/src/develop_cmd.rs:143`). It does not know a sixth file, and says nothing of it.
12. **A file that it does not know** is not seen by any Strehl: no loader lists the folder. **A settings file
    that it cannot read** stops the command line. The desktop warns, takes the master's baked settings
    (`edit-workspace.rs:566` to `579`), lets them be exported (`freeze_export_job`, `271`, asks for no warning),
    and its next edit writes over the file (point 8).

**So one sentence of the design is half true.** "Saves its settings under a new number, which an older Strehl
refuses aloud": the command line refuses. The desktop warns once, then exports without the layers all the same.

## 2. The plan for the whole of P2
**One file a photograph, `<photo>.strehl-history.jsonl`: a line for each thing done, only ever added to.** The
picture is worked out from the lines. Nothing in it is a saved state, so any line can be left out.

| Part | What | Stands on |
| --- | --- | --- |
| **a** (this one) | The file; steps of Develop's own settings; undo, keep, hold, limits; `S.history()`; frozen files; the form for every other kind of step | main |
| **the stop** | Settings that cannot be read are neither exported nor written over. It needs nothing of this file and goes first and alone, in a lane of its own (`qf-settings-stop`). It must be installed before part c writes a new number | main |
| **b** | The desktop on the file: its undo keys, its steps as a list with switches, `author` on the agent's commands | a, the stop |
| **c** | `layer` with an array: kept pixels, mask, strength, the hook in five places, settings number 2 | b |
| **d** | `layer` with a function or a tool: `p.once`, margin, handles, the text frozen; *quick*; `develop(layers=)` | c, P1 |
| **e** | A second pass laid on the first, and a layer from it with `detail=`; the mix as one layer | d |
| **f** | Relief's one number measured over the subject and written down, `once`. It may come before c: until then a hold refuses every cover while Relief is on | main |
| **g** | A step of the merge comes back: a new master is a step, and names the recipe that made it | a, S2 |
| **h** | The return screen; cutting a line for good, asked first | b, c |

**A line** has a number, a time, an author (`person`, `agent` with a name, `program`), one of eight words that hands
use or three of the file's own (`saved`, `photograph`, `cut`), and two checks: `check` of its own text, last in the
line, and `prev`, the `check` of the line before. It is added under a lock, after reading what others added:
```json
{"n":0,"do":"begin","needs":1,"settings":{...},"whose":{"name":"result.tiff","bytes":361758208,"print":"..."},"check":"..."}
{"n":7,"at":1798100000,"by":{"kind":"agent","name":"agent 1"},"do":"step","kind":"settings","name":"deeper","why":"...",
 "changes":[{"at":"/global/exposure","was":0.0,"now":-0.4}],"marks":["toned"],"seen":6,"prev":"91c4...","check":"0be2..."}
{"n":8,"do":"undo","of":[7],"why":"the eyes went black",...}   {"n":9,"do":"keep","name":"deep","pins":[[1,6]],...}   also "hold", "limit", "try", "branch"
{"n":7,"do":"cut","by":{...},"why":"...","stood":"0be2...","prev":"91c4...","check":"..."}     line 7 cut for good; line 8 still follows
```
`check` is the first 8 bytes of the SHA-256, in hex, of the line's text up to `,"check"`. The first line has no
`prev`. **Whoever says which line they saw, or worked from (`seen`, `from`), gives that line's check along.** Numbers
are used again when lines are gone from the end. A number alone is refused, always; so is one under which another line
stands, or none; and so is an agent's step through the program that names no line at all.

**Format 2, since the second round of part b.** The fields are the same; `pins` says more. A range runs over lines
that are no steps (`[[1,9]]` where 3 to 8 are undos and saves). A step or an undo may carry one pair, `[[n,n]]`: the
settings file held what stood after line `n` when this was made. So a save needs no line, and `saved` stands only
where a photograph was left. Every line that means more says `"needs":2`, and a build of format 1 refuses the file
there by name (`a newer Strehl wrote line n`). A history still begins with `"needs":1`. Files of format 1 read as they
did. Why, and the checks: `../p2b/README.md`, B2.

**Format 3, since part c.** A step of the kind `layer` has one change, `/layers/<its own number>`, whose value names
the frozen file by its SHA-256, the side of the curve, the strength and the marks. Only such a line says `"needs":3`;
without a layer the file is as in format 2. It is written by its own call, and one that was put there past that call
lays nothing. While one is on, the photograph's settings have the number 2. Why, and the checks: `../p2b/README.md`,
part c.

- **A step says what it changed, not what the settings were.** `changes` name a place in the settings, what stood
  there and what stands there now. A region goes by its id; a heal, a dot and a treatment get a key in the
  history. Any other kind has `what`, the names of its frozen files, its marks and its reach.
- **The settings are the first ones and every step that is on, in order.** An undo is a line that names lines. A
  line is on if no undo that is on names it. So an undo is itself undone, and step 7 of 12 goes without the others
  noticing. A step whose thing is gone (a slider of a region that was taken out) *waits*, and is named.
- **Two orders.** The number is for life. The place in the picture comes from `kind` and from where a layer says it
  acts: engine switch and rule, retouch, layer before the curve, settings, layer after it.
- **Pixels never lie in it.** Part c keeps each layer's changed pixels in tiles in `<photo>.strehl-history/`, by
  fingerprint, as the frozen files are kept now. A picture is always laid from the master upwards. *A saved pile*
  would keep the picture after each step; with the dust step off it would still show the curve over clean skin.

**The one hook** (part c), `Layers::over(rect, samples)`, goes *inside the neighbourhood stage*, after the heals,
where all but the over-curve half come through. Relief's key must take the layers in, or it shows an old field.
**Open:** does the black key see a layer? Before the key a layer moves the animal's outline; after it a layer can
light the ground.

| | Under the curve | Over the curve |
| --- | --- | --- |
| Export without a buffer | `staged_for_finish` (`neighbourhood.rs:853`), after the heals and before Relief; also HDR, the gain map and the preview | `sdr_value` (`export-pipeline.rs:319`), from `export.rs:549` |
| Export with a buffer | the same call | the same function, through `develop_buffer` (`425`) |
| The desktop's tiles | `render_display_region_mode` (`display-region.rs:93`), after `stage.region`, tile by tile | its display sample, a few lines on |
| **The agent's own preview, and the thumbnails** | `render_region_sdr8` (`image.rs:241`): it calls the stage itself (284, 322) and never `staged_for_finish` | its own sample |
| HDR | the same call as the export | left out in `develop_value`'s HDR arm, and said |

| The row's sentence | Part | What makes it fail |
| --- | --- | --- |
| After seventy changes your undo takes back your own last; its steps stand | a, on screen b | today's list of 64 |
| The agent's undo never takes back your step | a, b | today's shared list; also an agent's undo that takes away the region your slider sits on |
| Step 7 of 12 out, as if it had never been; the dust shows again under the curve | a for settings, c for pixels | a saved pile |
| After a restart a step of the merge comes back | a holds the form, g | a history in memory; a master that is gone and not made again |
| An undo is taken back | a, b | an undo that deletes its line |
| A held place has not moved | a refuses, c compares the pixels | a global slider; a stroke through a corner of the place |
| `S.history()`: the last three tries, why dropped | a, a fresh agent | a history that lists steps and no tries |
| The mix as one layer, the missed hairs in it | e | the mix with `detail='mask'` |
| With Relief on, one covered crumb moves only the pixels round it | f | today's Relief |
| An older Strehl says it cannot read these settings, and does not export without the layers in silence | the stop, then c | today's desktop (point 12) |

## 3. The checks of part one, written before the code

Each is a test in `crates/strehl-edit/src/history-tests.rs` or `scripts/test-history.py`. The right column is run
too, and has to fail the same check.

| # | Check | The input that fails it |
| --- | --- | --- |
| 1 | One step by the person, seventy by an agent. The person's undo takes the person's step, all seventy stand, and the settings are those of the seventy alone | today's list: 64 whole settings, shared |
| 2 | The agent's bare undo, eighty times, never reaches a step of the person's. By number it is refused. So is an undo that would silence a person's step | today's list; an undo with no look at what rests on it |
| 3 | An undo is undone, by number and as a redo, and the settings are the same to the last bit | an undo that drops its line |
| 4 | For each of twelve mixed steps: with it off, the settings equal those of a history in which it never was | a pile of whole settings |
| 5 | After closing and opening, also by another program, everything is as it was: settings, steps, versions, holds, limits, tries | nothing written; a file with one line gone; a file with one value changed |
| 6 | A held place: a step or an undo of an agent's that reaches it is refused, and nothing changes but a line saying so. A step beside it goes through | a stroke that crosses only a corner of the place; no hold |
| 7 | A held step: no agent takes it back or writes over it | the same without the hold |
| 8 | A limit: what is offered has every agent's step beyond it off, the photograph still shows them, and an agent cannot lift it | no limit; an agent's try at lifting it |
| 9 | A kept version gives the same settings after seventy more steps and undos | a version that names the photograph as it stands |
| 10 | Two hands at once: two programs add 100 lines each, and none is lost or doubled. An agent's step on a thing that the person changed meanwhile waits | adding without the lock; a step that has seen it |
| 11 | A torn last line, as after a power cut, costs that line and no other. A line gone from the middle, or a word from a later build, makes the history read only | the same file, whole |
| 12 | A Strehl that keeps no history changes the settings: the change is found and becomes a step. The history file is byte for byte what it was before that | a file inside the settings, as in rule 56's incident |
| 13 | From `S.history()` alone a fresh agent names the last three tries and why they were dropped | the root runs it: [task sheet](task-history.md) |

## 4. What was built

| File | What it holds |
| --- | --- |
| `edit/history.rs` | The lines, what is on, who may, every call. `history-read.rs`: the file, its checks, whose it is. `history-report.rs`: the words and the list. `history-settings.rs`: the settings as named places. `history-place.rs`: how far a change reaches, and the marks. `history-door.rs`: one JSON question, one answer |
| `edit/bin/strehl-history.rs` | The door as a program. `--person` signs as a person; without it nobody can |
| `scripts/bench/history.py` | `undo`, `keep`, `with step(...)`, `S.history()`, `S.steps()`; `record` and `tried` for calls that make steps |

Nothing calls it yet: no window, no command and no export knows of it. No pixel path is touched, and no new
dependency was taken.

## 5. What the checks gave

MEASURED, on made photographs in scratch folders, with a debug build:

```
cargo test --locked --jobs 6 -p strehl-edit -- --test-threads 6      exit 0, 377 passed, 5 ignored
BENCH_HISTORY=<strehl-history> python scripts/test-history.py        exit 0, 27 tests
cargo clippy --locked -p strehl-edit --all-targets --no-deps -- -D warnings; cargo fmt -p strehl-edit -- --check   exit 0
```

| # | | Figure | The failing input failed |
| --- | --- | --- | --- |
| 1 | PASS | Step 1 went, 2 to 71 stand, the settings equal the seventy laid by hand | today's list: 64 undos, none gives it, and the person's exposure still stands |
| 2 | PASS | 80 undos: 70 steps went, both steps of the person's stand | today's list takes the person's step; without the look at what rests on it a slider of the person's is lost |
| 3 | PASS | The same bytes, by number and three back, three forward | a file without the undone lines has nothing to give back |
| 4 | PASS | 12 of 12, each against plain changes to the settings | a pile of whole settings: right for 2 of 12, the last, and the first, which the last writes over |
| 5 | PASS | The same lines, settings, version, holds, limits, tries; also read by a second program | nothing written: nothing there. A line gone or a value changed is noticed and said |
| 6 | PASS | Corner stroke, global slider, cover, region, layer and undo refused; beside it, the frame and the person go through | no hold: the same stroke goes through |
| 7 | PASS | Taking back and writing over refused | the same after the person lets go |
| 8 | PASS | 2 of an agent's 3 steps left out of what is offered, all shown; lifting refused | without the limit all are offered |
| 9 | PASS | Equal after 70 steps and 2 undos | the photograph as it stands differs |
| 10 | PASS | 200 lines from two threads, 200 from two programs. The late step is set aside, and told so | without the lock: lines lost or doubled, the check fails. Having seen it, the step acts |
| 11 | PASS | 8 cuts through the last line, each costs that line only | whole: nothing is lost. 5 strange files: nothing added, byte for byte as they were |
| 12 | PASS | Found as one step, once; section 7 has it with real builds | the history inside the settings: today's reader refuses them |
| 13 | PASS | The root's fresh agent named the three, newest first, with their true reasons, and the haze rule with its open price | by the lines of the [task sheet](task-history.md). Read before this round's changes of the print |

- **Is a hold wide enough?** 44 random changes were rendered before and after by the desktop's own region renderer,
  951 by 634 pixels, eight of them only an order of covers or of local treatments: 130,821 pixels moved, none outside
  the reach that the model names (MEASURED). The reach is laid on a grid of 512 by 512, so a change within a cell or
  two of a held place is refused too, some 20 to 40 px of 9504.
- **The checks can fail.** 29 faults were planted one at a time in a scratch copy (the review's five, my seven, 17 in
  this round's code), and the model's tests and the reviewer's run on each. 27 were caught. Two were not: a version's
  fingerprint taken over every slider, and a line that names a later one. Each has a check now that catches it
  (MEASURED). The first 27 were not planted again after that.
- **Faults that the checks found in my own code:** zeros after a torn line closed the whole history; an undo of a
  group left its first step; a change by an older Strehl was found again at every look. All three are mended.
- **What is noticed in the file.** Every line has a check of its own text, so a value that somebody changes by hand
  is noticed in every line, the last one too, and stays noticed. So is a line that is gone, stands twice or in another
  place, or was put in. It is said and stops nothing: the file is its person's. (The first record said that a changed
  last line is noticed once another stands after it. That was wrong: it never was.) **Not noticed in the file:** whole
  lines cut off at the very end, and a hand that works out the checks again. It is no lock. Whoever saw a line that was
  cut off is refused at their next call (section 10, B).
- **What a torn write looks like.** A line and its line end are written in one go and flushed to the disk before its
  author is answered (VERIFIED in the code; that the drive keeps its word is UNVERIFIED). So a power cut leaves a *file*
  without a line end at its end, and in it the beginning of a line that ends in no check, of which nobody was told. It
  is left out, the foot of `S.history()` says so, and the next line bears its number, also if that write is cut off in
  turn. A last line that does not read is damaged, and shuts the history, if the file has its line end *or* the line
  ends in a check, fitting or not: then it was written whole and spoilt later. Only if a hand spoils the check and takes
  the line end away as well can nobody tell the two apart.
- **One pass line needs its sentence.** A step of a slider says *exposure to -0.34*, not *0.06 more*. With step 1 off,
  a later step on the same slider still gives its own value. Check 4 holds the first of the twelve to that.

## 6. The design says, I built

| The design | Built |
| --- | --- |
| "It holds ... what stood there before" | Yes, for each place in the settings |
| "Every file a step names is frozen as a copy" | Yes, by SHA-256. A held mask is kept as its cells on the grid, not as a file |
| "No later step touches this place until you let go" | No *agent's* step. The person is not held by their own hold |
| "Only you lift" a limit | Yes. Anybody may set one; an agent cannot lift even its own |
| A limit "for a photograph, a place or all" | A photograph and a place. *All* needs a settings file of the person's: owed |
| *Cut to black* "is counted by itself" | `only='toned'` keeps the cleared ground, so what is offered under it still has its black ground: the root's decision, by the owner's rule that the ground renders pure black. I had it the other way. Under *captured* and *chosen* nothing is toned and nothing cleared |
| "Where both touch one thing yours wins, and the agent's step waits" | Yes, if the agent had not seen yours; your undo is such a word too. Having seen it, it may act, and your undo takes it back. It may not take away a region or a cover that your step rests on, by an undo or by a step: it can switch it off |
| "Without it Strehl gives the agent a number" | Yes. The bench's own default, `'agent'`, counts as no name |
| "You can cut a line for good" | The form is here and the reader knows it (section 10); the call is part h, with the question that belongs to it |
| "What was asked and answered" in `S.history()` | No: `offer` and `ask` are step P1's and M1's |
| `S.steps(show='did' / 'after' / 'mask')` | The list, without pictures: part c |

**An agent's hand is a matter of trust.** The bench cannot sign as a person, but an agent that starts
`strehl-history --person` itself can. It is a stop against mistakes, as the design's section 11 has it, and no lock.

## 7. What a Strehl without a history does with the file

MEASURED with two builds of the recipe lane's folder, by their names of today's main (a desktop, `bb6f0871b8ff`, and
a command line, `9693c797d62a`): [round-trip.py](round-trip.py), a made photograph, a desktop without a window,
everything of its own in a scratch folder. It is the second run: in the first the desktop refused to close
while it still saved, the script gave up, and that desktop stayed open for some minutes after its turn at the lock.

| | What happened |
| --- | --- |
| A. The desktop opens a photograph with a history, changes a slider and closes | It says nothing of the file and leaves it **byte for byte the same**. The next look finds one step, *changed in another Strehl, nobody knows by whom: contrast 10 (was 0)*. The agent's step, which that desktop never knew of, still stands |
| B. The command line develops it | The same picture with the history beside it and without. It says nothing of it |
| C. Settings of number 2, as part c will write them | The command line refuses: *unsupported development recipe version 2*, no picture. **The desktop opens the photograph, exports a picture, and at the next edit writes number 1 over them** |

- **So an older Strehl does not refuse this part's file: it does not see it.** Nothing is lost by that. The settings
  file beside it is one that every build reads.
- **C is the reason for the plan's order.** The stop has to be installed before a photograph gets number 2. A build
  that is older than the stop will always do C, so before opening the old one again the settings file has to be put
  aside. The session's status and error said nothing in C; the warning goes to the window
  (`ui/edit-workspace.rs:574`), which was not looked at.
- **The installed Strehl** is candidate 26 (milestone ledger). It was not run. Its loading and saving of settings
  differ from main's by the key areas only (VERIFIED, `impl/qf-c26` against `5fd55d736`), and it does not know the
  file's name. So it does A, B and C as above (DERIVED).
- A folder that is copied or moved takes the history along, and it knows its photograph again. A photograph that the
  desktop makes anew does not take it (section 8, point 7).
- **A change that is found is nobody's.** An agent may have made it through that desktop, so a limit holds for it, and
  only the person takes it back. The file is compared with what it held when it was last looked at, so a slider that is
  put back there is found as well.

## 8. What the desktop needs of the model (part b)

1. On opening: `History::open`; if there is one, `found(settings on disk)`, then show `settings(0)`. With none, the
   first change begins one from the settings as they were before it. One that is `read_only` cannot be read whole or may
   be another photograph's: show the settings file and its sentence, and add nothing. `noticed` is said and stops nothing.
   **From the first day, keep the number and the `check` of the last line shown, and give both along** with every step
   and undo (`seen`, `seen_check`, `from`, `from_check`), without exception. In Rust a call that names no line still
   means "I have just read all of it", which the desktop, open for hours, never has. Refused with `LookAgain`: open it
   again and show it.
2. Each committed edit (a whole drag) is one `step` by the person. An agent's command is one by its author, so
   `AgentCommand` needs an `author`, and a `why`.
3. Ctrl+Z is `undo(person)`, Ctrl+Y `redo(person, 0)`. Both stay enabled by what the history can do, not by a list
   in memory. The other three domains of the undo order stay as they are.
4. `<photo>.strehl-edits.json` and its four files are still written, from `settings(0)`, so an older Strehl opens
   the photograph as it stands. **After each such write, `saved()`**, or the next look takes it for another hand's.
5. Who signs the ground key that opening a photograph seeds (`edit-workspace.rs:571`)? Open. Until part b, desktop
   and export do not show an agent's steps.
6. The return screen: `report(0)` has each step's sentence, author, time, state and marks, and what lies beyond a
   limit. Lines after the last one that the person saw are new: the desktop keeps that number.
7. A new render of the same capture gets a copy of the history by `copy_to`, as it gets the settings (`ui/jobs.rs:665`,
   `ui/app-develop.rs:1175`): a plain copy is refused there as a stranger's. A master that is made again in its own
   place needs `belongs`, the person's word. "Save version" adds a `keep` line beside today's file.
8. Saves are on a thread of their own: one line, one flush to disk. Its time was not measured.

## 9. Owed before a merge, and after

- **First, since a person meets it first: a way out of a damaged history** (part h). Nothing writes the `cut` line yet,
  so one bad line shuts a history for good. The settings file beside it still opens, and is what stood last.
- A call for Strehl's own new render in the same place, so that a person is not asked `belongs` for each master.
- Every caller of `settings()` asks `read_only()` as well: of a damaged history it gives what can be read, as a plain
  answer. The program does; the desktop has to.
- The time of a save was never measured.
- No build after the first round was run beside a real desktop (section 7).
- **Part g and the recipe** (step S2). A step of the merge names its recipe by content, never by path: its `files` are
  frozen copies of `<master>.recipe.toml` and `<master>.made.toml`, its `what` has `recipe_sha256` and `picture_sha256`
  as the record writes them, and its marks are the record's. When the format leaves 0 the recipe's hash of its meaning
  goes beside them. Until g, an undo of a region with `source_range` changes the settings and not the pixels, which
  are baked into the master: the desktop has to say so from part b on.
- **The join with step M0 and P1**, a few lines: `from .history import keep, step, undo` and the two names in
  `__all__` of `scripts/bench/__init__.py`; `keep` and `undo` out of `planned.py`; P1's `Stack` inherits
  `history.Kept`, and its `develop(S, {...}, name=)` calls `record`. The two examples then run on `stack('made')`;
  until then the test runs them on a stand-in. Tried in scratch copies of both branches: M0's help prints both pages
  and refuses as it should, and P1's made photograph took steps, an undo, a version and a hold (MEASURED). `offer` and the export then take `offered(S)`.
- `strehl history` as a word of the command line, once the recipe lane's changes to it are merged; and the program
  in the package.
- An older Strehl that *restores a saved version* writes the settings as any edit does, so the history finds one
  step. DERIVED from `ui/photo-history.rs`, not run.

## 10. The review, and what was changed

The review lies on its own branch (`impl/tb-review-p2a`, `review.md`). Its thirty tests came along
as [`tests/breaking-orders.rs`](../../../crates/strehl-edit/tests/breaking-orders.rs): 14 passed and 16 failed on what
I had built, all 30 pass now (MEASURED). One of them asks for something else than it did:
`file_last_line_edited_then_another_line` wanted the edited file *refused*, and takes *noticed* as well, by the root's
ruling that the file is its person's. It now also wants the edit noticed before another line stands after it. A type
got a name for clippy; nothing else in the tests is changed.

| The review's change | What it is now | My test, in `history-file-tests.rs` |
| --- | --- | --- |
| 1. A slider put back in today's desktop | The file is compared with what it held when it was last looked at. `saved` says that a build which knows the history wrote it | `a_slider_put_back_in_an_older_strehl_is_found` |
| 2. A person's undo; what an agent has seen | An undo is a last word. Every answer names what others did. The bench counts it as seen once the answer was read | `an_undo_is_a_word_and_every_answer_says_what_was_not_seen`; `test_10_seen_is_what_was_read` |
| 3. One damaged line | It costs itself. The history says which line, takes nothing more, and offers nothing | `a_damaged_line_costs_itself_and_nothing_is_offered` |
| 4. One slider more | A version's fingerprint is over what differs from neutral. What this Strehl has and the history's first line did not is said once, and stands neutral. A scratch build with an eleventh slider opened a version that this build had kept, and this build then refused the line that moved the new slider, by its number (MEASURED). `NEWER` in `history-settings.rs` has the rule for a new setting | `a_version_outlives_a_new_slider` |
| 5. An order moves a held place | The order of covers and of local treatments has a reach | `an_order_reaches_what_it_changes`; `no_pixel_moves_outside_the_reach` |
| 6. Whose history | The first line has the photograph's name, size and a fingerprint of 17 pieces of it, at most 1.1 MB read. `belongs` and `copy_to` pass it on | `a_history_knows_its_photograph` |
| 7. An edited last line | Every line checks itself | `a_hand_in_the_file_is_noticed_wherever_it_was` |
| 8. A power cut between two lines | The step itself says that it was set aside | the review's `model_a_cut_between_a_step_and_its_setting_aside` |
| 9 to 11. Found changes; ground taken away by a step; covers paired by number | As in sections 6 and 7. Two covers are one that moved if one thing about it changed | the review's `model_a_change_on_disk_is_nobodys`, `order_03b_...`, `model_covers_without_names_...` |
| 12, 13. Panics, `was`, growth | See below | `no_damaged_file_makes_it_fall_or_goes_unsaid`, `was_is_what_stood_there`, `the_report_grows_as_the_file_does` |
| 14. Cutting a line for good | A stub with the line's number, its `prev`, and its check as `stood`. The next line follows `stood`, so the chain stays whole, and a version that rests on the line is refused by its number | `a_line_that_was_cut_for_good_keeps_the_chain` |

- **4,000 damaged files** (bytes, pieces, lines, numbers; two sorts of them with the checks made to fit again): no
  panic, no file written over, and none that differs passed over in silence, but for lines cut off whole at the end
  and checks made to fit (MEASURED). 2,234 could not be read whole, 1,545 had a hand in them.
- **Ten times the lines cost 8.6 times the look** at the list behind `S.history()`, 1,000 against 10,000 lines in a debug
  build, where it was 54 times; opening costs 9 times (MEASURED, for the growth only).
- **A history without a photograph beside it**, as the bench's own folders have, is known by its place. If that folder
  is moved, a person has to say `belongs`.
- **What `S.history()` prints now**, after the fresh agent: the box of a held place, in its line and in the refusal;
  what a kept version holds and what of it is off; the time of day and the age; at the foot what is on, what stands,
  and what *not cleared* means.

### The second reading

*Fit to merge after two small changes.* Its eleven tests are
[`tests/breaking-orders-2.rs`](../../../crates/strehl-edit/tests/breaking-orders-2.rs), as they came but for one line
that clippy asks for: 9 passed and 2 failed on what it read, all 11 pass now (MEASURED).

- **A. The newest line, spoilt after it was written, was lost in silence.** It is damaged now, by the line end behind it
  (section 5). The review's `again_3b_the_newest_line_spoilt_after_it_was_written`; mine,
  `a_damaged_line_costs_itself_and_nothing_is_offered`, held the old belief and has changed.
- **B. Lines gone from the end while an agent works.** The review's `again_8_the_end_gone_under_an_agent`, mine
  `a_number_that_was_used_again_is_refused`, in Python `test_11_the_end_gone_under_an_agent`. The refusal: *This is not
  the history that you saw: line 3, the last you knew, is another one now* (or *is gone*)*. Lines were taken from its end
  since then, or the file was put back from a copy. Nothing was done. Look at the history again, and go on from what
  stands there.* The bench adds *S.history() shows it*, and is refused until that was called. Its session keeps number
  and check; an agent types neither.
- `S.steps()` warns of a changed or damaged history, and `offered(S)` still does so after it.
- A photograph that was rendered again is *not the file that this history was written for*, no more *another
  photograph's*; a history that was begun before its photograph came says that.

### The third look

Two edits more. Its nine tests are [`tests/breaking-orders-3.rs`](../../../crates/strehl-edit/tests/breaking-orders-3.rs),
unchanged: 4 passed and 5 failed on what it read, all 9 pass now (MEASURED).

- **C. A bare number is a door.** I had let a number without its check count up to its author's own last line. In the
  reviewer's words: "the names that Strehl gives come again with the numbers. 'Agent 1' writes three steps, the end goes,
  the person sets exposure 0.5, a new agent is named 'agent 1' too and makes a step. The first one's bare 3 then counts
  up to that step: exposure is 0 again, `unseen` empty." And it wrongs the honest: "a bare number after a person's step
  that was seen sets the agent's step aside, 'after you last looked', which is false." So it is refused outright, and an
  agent's step through the program that names no line is refused too. More than one author will not do as the rule, since
  two agents can carry one name. The refusal: *Give the number of the last line you saw and its check, both: seen and
  seen_check, and for the settings that a step was made from, from and from_check. A number alone may be another line's
  by now. Every answer of strehl-history has the two, as last and check; the call "report" gives them and writes nothing.
  Nothing was done.* Tests: `third_b1` to `third_b4`, and mine `a_number_that_was_used_again_is_refused`.
- **It was also why `two_hands_at_once_lose_nothing` failed under load** (4 of 288 runs with 24 copies at once, by the
  reviewer): one hand opened the file after the other's first step, and its honest step was set aside. After C it passed
  336 of 336 runs, 24 copies at once (MEASURED).
- **D. A last line that ends in its check was written whole**, and what counts is the line end of the file (section 5).
  Tests: `third_a1` to `third_a5`, and mine `a_damaged_line_costs_itself_and_nothing_is_offered`.
- **What the older tests paid:** the check beside the number, and nothing else, in four of the reviewer's (`order_08`,
  `model_an_undo_by_the_person_is_a_word_too`, `model_a_cut_between_a_step_and_its_setting_aside`, `again_2`) and five of
  mine. `round-trip.py` gives it too; it was not run again.

**Not adopted, and why.** Nothing of the seven, nor of A to D. A person's step that moves a held place is not told so: it belongs on
the screen, part b. An agent's own word on the reach and the marks of a step of another kind is still believed.
