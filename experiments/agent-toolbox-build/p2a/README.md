# Build step P2, part one: the history on disk, and an undo for each author

Lane `tb-build-p2a`. The step is P2 of [the design](../../../docs/proposals/2026-12-agent-toolbox-4.md),
sections 8, 10 and 11. This part changes no pixel. Labels: MEASURED, VERIFIED (read in the code), DERIVED,
ARGUED, UNVERIFIED.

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
| **b** | The desktop on the file: its undo keys, its steps as a list with switches, `author` on the agent's commands. **And the stop: settings that cannot be read are neither exported nor written over.** It must be installed before part c writes a new number | a |
| **c** | `layer` with an array: kept pixels, mask, strength, the hook in four places, settings number 2 | b |
| **d** | `layer` with a function or a tool: `p.once`, margin, handles, the text frozen; *quick*; `develop(layers=)` | c, P1 |
| **e** | A second pass laid on the first, and a layer from it with `detail=`; the mix as one layer | d |
| **f** | Relief's one number measured over the subject and written down, `once` | c |
| **g** | A step of the merge comes back: a new master is a step, and names the recipe that made it | a, S2 |
| **h** | The return screen; cutting a line for good, asked first | b, c |

**A line** has a number, a time, an author (`person`, `agent` with a name, `program`) and one of seven words:

```json
{"n":0,"do":"begin","format":1,"settings":{...}}
{"n":7,"at":1798100000,"by":{"kind":"agent","name":"agent 1"},"do":"step","kind":"settings","name":"deeper","why":"...",
 "changes":[{"at":"/global/exposure","was":0.0,"now":-0.4}],"marks":["toned"],"seen":6}
{"n":8,"do":"undo","of":[7],"why":"the eyes went black"}
{"n":9,"do":"keep","name":"deep","pins":[[1,6]]}    also "hold", "limit", "try", "branch"
{"n":12,"do":"step","kind":"engine switch","what":{"haze":"relative-contrast","price":"not cleared"},"files":[{"sha256":...}]}
```

- **A step says what it changed, not what the settings were.** `changes` name a place in the settings, what stood
  there and what stands there now. A region goes by its id; a heal, a dot and a treatment get a key in the
  history. Any other kind has `what`, the names of its frozen files, its marks and its reach.
- **The settings are the first ones and every step that is on, in order.** An undo is a line that names lines. A
  line is on if no undo that is on names it. So an undo is itself undone, and step 7 of 12 goes without the others
  noticing. A step whose thing is gone (a slider of a region that was taken out) *waits*, and is named.
- **Two orders.** The number is for life. The place in the picture is worked out from `kind` and from where a layer
  says it acts: engine switch and rule, retouch, layer before the curve, settings, layer after it.
- **Pixels never lie in it.** Part c keeps each layer's changed pixels in tiles in `<photo>.strehl-history/`, by
  fingerprint, as the frozen files are kept now. A picture is always laid from the master upwards. *A saved pile*
  would keep the picture after each step; with the dust step off it would still show the curve over clean skin.
- **Two hands at once.** Each line is added under a lock on the file, after reading what others added.

**The one hook** (part c), `Layers::over(rect, samples)`, in `edit`, called where the light is read:

| | Under the curve | Over the curve |
| --- | --- | --- |
| Export without a buffer | `staged_for_finish` (`neighbourhood.rs:853`), after the heals and before Relief; also HDR, the gain map and the preview | `sdr_value` (`export-pipeline.rs:319`), from `export.rs:549` |
| Export with a buffer | the same call | the same function, through `develop_buffer` (`425`) |
| The desktop's tiles | `render_display_region_mode` (`display-region.rs:93`), after `stage.region`, tile by tile | its display sample, a few lines on |
| HDR | the same call as the export | left out in `develop_value`'s HDR arm, and said |

Relief measures its field on what lies under it, so its key must take the layers in, or it shows an old field.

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
| An older Strehl says it cannot read these settings, and does not export without the layers in silence | b, then c | today's desktop (point 12) |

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
