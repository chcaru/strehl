# The bench, piece 2: a subject's recipe, first stage

**Build step S2 of the toolbox.** The recipe's format is still open (`format = 0`). It was built from the
proposal [part two](../../../docs/proposals/2026-12-agent-toolbox-3-part-two.md), sections 4 and 5, on main
`1c9b8fc91`, read three times by one reviewer, and then joined with main, which has the kept window (S1).
How to use it: [README-recipe.md](../../../scripts/bench/README-recipe.md).

| Part | Where |
| --- | --- |
| The register | [`switches.toml`](../../../crates/strehl-cli/src/switches.toml), read by `switches.rs` |
| The format, the only file that knows it | `crates/strehl-cli/src/recipe.rs` |
| What the engine does with a recipe | `crates/strehl-cli/src/recipe-run.rs` |
| `--recipe FILE`, `--recipe-check` | `crates/strehl-cli/src/lib.rs`; `develop_cmd.rs` carries the marks on |
| The driver; `start-from` for the next animal | `scripts/bench/render.py`, `scripts/bench/recipe.py` |
| Three recipes | [black jewel beetle](black-jewel-beetle.recipe.toml), [green scarab](green-scarab.recipe.toml), [Cyphogastra](cyphogastra.recipe.toml) |

## The register is a finding in itself

The engine's sources hold **289 names** that begin with `STREHL_` (MEASURED by the test's scan, tests
included). 246 are switches. 43 are not: 40 are read by tests or benches only, one is a build stamp, two
are mere words.

| Rung | Count | | Acts | Count |
| --- | --- | --- | --- | --- |
| default: on for everybody | 46 | | before the merge | 32 |
| cleared, but off | **0** | | at the merge | 86 |
| NOT TIMED only | **0** | | after the merge | 40 |
| NOT CLEARED | 22 | | on the machine | 88 |
| refused | 16 | | | |
| experiment: a knob or a control arm | 74 | | | |
| machine and instruments | 88 | | | |

- **Nothing on main waits only for a yes, and nothing waits only for timings.** Of the 22 that wait, two
  have been timed on both folds: the strike rejection and the hot sites.
- **One rule.** Any open check other than timings means NOT CLEARED. `timed` and `source` are required words
  for a switch that waits. Any value that an ordinary render does not use has a debt.
- **How sure this is.** Names: MEASURED. Defaults: VERIFIED by the review, all 246. Each waiting or moved
  rung names in `source` the record it was read in. *Experiment* is this lane's own class for what was never
  on the ladder. No rung was established by a new run.
- **Corrected after the first review**: the strikes and hot sites (they are timed), the glint ring and its
  rim, the outline halo (refused), the census plant (it can choose the placement). Found after it: two
  lighting switches that read a merge's groups from a file stood as instruments, and now are experiments.
- **The command's 43 options stand there too**, with those that change the merge. A test compares the list
  with the command.
- **Two registers stand side by side.** See proposal 6.
- *The merge* means here: from the moment a frame is decoded to the merged planes. So the strike rejection,
  which repairs a frame as it is decoded, acts at the merge.

## What a recipe turned out to need

1. **Switches outside the merge.** Four-shot joining is off in the bare engine; the desktop sets it and six
   others. They stand under `[engine.settings]`.
2. **The command's options.** `--srgb` decides the size of the linear master.
3. **An identity for the stack.** Frame files carry the same names in every capture, so `files` is a hash of
   names and sizes. A stack that is compacted later gets another identity: the refusal says so and prints
   the new line.
4. **More than one place for a reason**, and none at all: for two lines on the Cyphogastra no place is in any
   record. A line can also have a price: on the scarab the haze rule cuts a dark notch into one glint.
5. **Hashes and a home for the files that hands and develop programs name.** Today they lie on three
   branches and in scratch folders. The recipes here name paths that main does not hold.

**What no recipe can name.** The machine's 88. Two of these can move pixels all the same: the placement map
(`STREHL_WARPMAP`), whose hash stands under `[stack]`, and the stored lens fits in the cache
(`STREHL_CACHE_DIR`), which can steer the restoration of a short stack. By recipe, or with a switch that no
control of the desktop sends, a render off the defaults stores no fit, so such a trial steers no other
photograph. The desktop's own choices store theirs, as they do on main. **What is still open:** a recipe's
render can read a fit that an ordinary render stored, and the recipe does not name it.

## How a recipe reaches the readers

The engine reads its switches from the process environment, at about 250 places. `Plan::put_in_force` in
`recipe-run.rs` is the one function that writes them there: after the command line is parsed, before any
switch is read and before any thread starts. The checks know nothing of it.

**The desktop** runs each render as a child process: its own program with `--engine-worker`, which calls
`strehl_cli::run_from` at the very start of `main` (VERIFIED by reading
`crates/strehl-ui/src/engine.rs`). So the same function serves there. The desktop has to pass `--recipe
FILE`. It strips every `STREHL_*` and sets its own list (`jobs.rs`); with a recipe the engine drops the
quality switches of that list, and says so in the log and in the file beside the master.

**The kept window** ([its record](../window/README.md)) has two lists of its own: the fifteen switches a window
can be folded under and nine that change no sample. A test holds both against the register's stages.
`--keep-window` and `--window-store` are registered as places: no mark, and the lens fit is stored as ever. For
a window kept by a render under a recipe, DERIVED from the source: the picture's record has both options in its
`command`, the store without its folder. `window.json` has every switch in force, the recipe's among them; what
it calls `recipe` is the merge's switches only. It names neither the recipe's file nor its marks, and a fold of
a window writes no record: it is an instrument, not a picture.

## The readings

Every render: four-shot stack on the card's fold, placement map from a private copy, fresh cache. Programs,
by the first twelve digits of their SHA-256: base `9693c797d62a` (main `1c9b8fc91`), first commit
`02c2276c2ec7`, first stage `58e19d0a4c04`, after the review `ae9f4c8a7e4f`.

| # | Reading | Result |
| --- | --- | --- |
| 1 | No recipe, base against the first commit, black jewel beetle, 131 planes | **PASS**, MEASURED: both masters `c4ca359d1c43…` |
| 2 | Its three-switch master from the recipe alone | **PASS**, MEASURED: recipe and by hand both `2880e8cc6074…`, candidate 27's recorded master; the reviewer got it again from the first stage's program |
| 3 | The same for the green scarab, 182 planes | **PASS**, MEASURED: both `83008e04edfc…`, also candidate 27's recorded master |
| 4 | Reading 2 once more with the program after the review | **PASS**, MEASURED: `2880e8cc6074…` again; strikes marked NOT CLEARED, haze and ring NOT CLEARED and NOT TIMED |
| 5 | A new switch in the sources fails the register's test by name | **PASS**, MEASURED, also by the reviewer |
| 6 | The driver: 20 checks of [driver-check.py](driver-check.py), stand-in programs, its own lock folder | **PASS**, MEASURED. The driver before the review fails eight; the last two were written later and not tried on it |
| 7 | The driver's marks and debts against the engine's, 158 switches off their default | **PASS**, MEASURED: equal |
| 8 | Tests, clippy, fmt | tests **PASS**: 804 pass, 13 fail, the names that fail on the base (774 and 13), MEASURED. Clippy **FAILS as on main**, 8 errors in the library, none in this lane's files; fmt differs in shared files only |
| 9 | The byte freeze | **FIVE OF SIX ROWS HOLD**, MEASURED on `ae9f4c8a7e4f`, each twice, no recipe; the capture folder was the same before and after. **Open:** the four-shot row, because the test lists the whole capture library before it renders and no lane lists that folder |

**The changes after the review.** Each has a test. MEASURED: with the changes taken out again in the sources,
one place each, all of the Rust tests named here fail; with them in, all pass. The rung test stops at
its first wrong rung; the others were compared with the earlier register by a script.

| Change | Test that holds it |
| --- | --- |
| 1 rungs | `the_reviewed_rungs_hold`, `an_inherited_census_plant_is_dropped` |
| 2, 3 one rule; `timed` required | `a_waiting_switch_must_say_all_of_it` |
| 4 every odd value has a debt; options; `DEFECT_MAP` | `every_value_that_does_not_ship_has_a_debt`, `an_option_that_changes_the_merge_is_marked_and_owed_for`, `every_option_of_the_command_is_registered` |
| 5 misspelt section, missing format | `a_misspelt_section_or_key_stops_a_recipe_of_this_format_by_name` |
| 6 the lens fit | `every_setting_off_its_default_holds_the_lens_fit_back`, `a_render_with_any_setting_off_its_default_keeps_no_cutoff` |
| 7 `ladder` | `the_desktops_own_words_are_accepted` |
| 8 the driver | the last ten checks of `driver-check.py` |
| 9 no private path | `no_folder_is_written_into_the_record` |
| the mark travels | `a_masters_marks_are_written_beside_the_picture`, `every_picture_of_the_run_gets_the_record` |

**After the second reading** four more were mended. MEASURED: with these taken out again, one place each, the
tests named fail (all but `what_the_desktop_sends_is_offered`, a check of the list), and pass with them in. On
the real program, the green scarab's own first record beside a small made-up master is now carried on as NOT
CLEARED and NOT TIMED. The engine's library tests: 810 pass, the same 13 fail. Clippy finds nothing in the
desktop.

| Change | Test that holds it |
| --- | --- |
| Without a recipe, whatever the desktop's own controls send stores its lens fit again, as on main (`offered` in the register). By recipe nothing off its default does | `a_desktop_choice_keeps_its_cutoff_unless_a_recipe_is_in_force`, `what_the_desktop_sends_is_offered` |
| The desktop refuses to export a master whose record has marks or debts, and names `strehl develop` | `a_marked_master_is_not_exported_without_its_marks`; in the desktop `a_master_with_marks_is_exported_by_neither_way` |
| `develop` reads the marks of an older record from its debts, its switches and its command | `an_older_record_does_not_lose_its_marks` |
| A region repair keeps the record of the master whose pixels it keeps. `--region-recipe` changes the merge and stops a recipe that does not name it | `a_region_repair_keeps_the_record_of_the_master_it_repairs`, `a_region_repair_that_the_recipe_does_not_name_is_refused` |

**Joined with main** (MEASURED on the merged tree). The engine's library tests: 819 pass, the same 13 fail.
The window's: 7 there, 2 of its command line, 27 in the core, 2 on the card, 4 of its Python face, all pass.
The desktop's five export tests and the driver's 20 checks pass; the engine and the driver agree on 158
switches. Clippy as on main. A record that stayed under `master.partial.tiff.made.toml`, the desktop's name
before the rename, is now found by `develop` too, and joined with one under the master's own name:
`a_record_under_the_name_before_the_rename_is_found`, which failed before. The same bytes: see *Owed*.

**The desktop was then driven** with three made-up masters: [window.md](window.md). MEASURED: with a debt both
export routes refuse and name `strehl develop`; without a record the files are main's; with a record that holds
no debt the export goes through and carries no mark. The run found a fault in the refusal, now mended.

**The register is built into the program** (`include_str!`); only the Python driver reads the file. It is parsed
once, by a `stack` run with a recipe or with a lens fit to keep, and elsewhere only where a record lies beside.

## Proposals before the format leaves `format = 0`

None is decided. The first two come first: every other file will name a recipe and a stack by them.

1. **The recipe's hash.** Two hashes. The hash of the bytes names the frozen copy beside a picture. A hash of
   the meaning answers "the same recipe?": stack, options, switches with their values and full names, sorted,
   and the hashes of the placement and of the hand files. A line that equals the default stays in, for a
   default may change. Reasons, labels, comments, line ends and the program do not enter it.
2. **The stack's identity.** A hash over the frames' own RAW samples, in capture order, taken while a render
   decodes them anyway and never by an extra reading. It is kept outside the capture, which is read only.
   Lossless compacting does not change it. Calibrated compacting does, so the receiver then notes the first
   identity beside the new one. Names and sizes stay as a quick look: uncompressed RAWs are all one size.
3. **An unknown section or key.** Refused by name when the format number is known, as built now. A higher
   format number is refused for a render and may only be read with `--recipe-check`. Today it still renders.
4. **The options.** Part of the recipe. The engine takes them from it, read together with the command's places
   (as built now), and an option on the command line that differs is refused by name, except where files go
   and how the machine is used. Today: a warning, but for `--region-recipe`, which stops.
5. **A home for hands and develop files.** `recipes/<subject>/` on main: the recipe, its hand and develop
   files, never cleaned, each named by path and hash. The engine refuses a wrong hash. No capture folder's
   name in a label, a size limit for a hand file, and masters stay out of Git.
6. **One register.** `switches.toml` is the source. `check-defaults.py` keeps the evidence for each default and
   reads default, values and rung from it. Until then a test compares the two and fails on a difference.
7. **Where the marks live.** One short line, the recipe's hash and its marks, inside the finished picture and
   inside the master, for a rename loses the file beside it. The debts stay in that file. The line changes a
   master's bytes, so this comes before more hashes are recorded, or masters are compared by their pixels.

## Known limits

- **The scan reads names written out in full in the engine's Rust sources.** The reviewer found eleven ways
  past it, among them names put together with `concat!` or `format!`, names without the prefix, names filed as
  "tests only" that shipping code reads, the desktop and capture crates, files joined with `#[path]`, shaders.
  One real name is missed today, `STREHL_GPU_GATHER_LOG`, an instrument.
- The marks travel through `strehl develop` and region repairs only. The desktop writes none and refuses. Any
  other program that changes a picture drops them, and so does a master that is renamed or copied alone.
- A file that an option names, such as a region recipe, is known by its path and not by its hash.
- A recipe for the export (`hdr_gamut`) is accepted by `stack`, where it does nothing, and not told so.
- `[made]` and `[owed]` are the writer's words; the engine takes the debts from its own register.
- `start-from` rewrites the file, so comments of the old recipe are lost.
- Not in this stage: the desktop's own `--recipe`, running develop programs.

## Owed

| Before | What |
| --- | --- |
| a package, first of all | **the same bytes, OPEN:** one whole render of the black jewel beetle by the merged program `54e5503057a8`, no recipe and no window; expected master `c4ca359d1c43`. In forty minutes the room it needs (36 GB of commit, 40 GB of memory) never came. Until then it is DERIVED: this lane changes no file of the fold, the card or the decoder |
| a package | timings before and after with peak memory on both folds (rule 51), the parsing of the register among them; the whole desktop test set; the crate's other test programs; a real window closed after a refusal |
| the desktop sends `--recipe` | the record moved with the master, for a desktop render ends by renaming its files; one region repair of a marked real master |
| sessions take a recipe | the export of a view bundle asks for each view's record, as the other exports do. Today no session writes one |
| the format leaves 0 | one recipe on the processor's fold; the freeze's four-shot row; a real master developed; the seven proposals above |
| a switch becomes a default | its own debts; a recipe clears none. The scan widened; one register with `check-defaults.py`, which now also trips on the made-up `STREHL_NEW_IDEA` |

**A gap that main has too:** a bare command with an uncleared switch and no recipe leaves no record, so the
desktop exports its master unmarked. The shared driver does write the marks of such a render.
