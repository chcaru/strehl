# The bench, piece 2: a subject's recipe, first stage

**A provisional prototype.** The recipe's format is not decided (`format = 0`) and nothing of this
belongs on main before the final design of the toolbox is accepted. It was built from the proposal [part
two](../../../docs/proposals/2026-12-agent-toolbox-3-part-two.md), sections 4 and 5, on main
`1c9b8fc91`. Two parts do not hang on the format: the register of the engine's switches, and the driver.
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
(`STREHL_CACHE_DIR`), which can steer the restoration of a short stack. A render with any setting or option
off its default that acts before the finish now stores no fit, so a trial cannot steer another photograph. **What is still open:** a
recipe's render can read a fit that an ordinary render stored, and the recipe does not name it.

## How a recipe reaches the readers

The engine reads its switches from the process environment, at about 250 places. `Plan::put_in_force` in
`recipe-run.rs` is the one function that writes them there: after the command line is parsed, before any
switch is read and before any thread starts. The checks know nothing of it.

**The desktop** runs each render as a child process: its own program with `--engine-worker`, which calls
`strehl_cli::run_from` at the very start of `main` (VERIFIED by reading
`crates/strehl-ui/src/engine.rs`). So the same function serves there. The desktop has to pass `--recipe
FILE`. It strips every `STREHL_*` and sets its own list (`jobs.rs`); with a recipe the engine drops the
quality switches of that list, and says so in the log and in the file beside the master.

**The window lane** can check a `--set NAME=VALUE` against the register with

```rust
let switch = crate::switches::check(name, value, crate::switches::Stage::Merge)?;
for debt in switch.debts(value) { eprintln!("owed: {debt}"); }
```

A refusal then already says what to do. Its own list of what a window cannot honour stays on top of
that.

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

In one full run before the last, two more tests failed, neither from this lane
(`adding_prepared_weights_equals_adding_the_frame`, `independent_actual_writer_layout_and_power`). Both use
the one glint layer of the process, and only the first takes the lock for it: the second found the first
one's layer. Alone they passed three times, and in the last full run too. The fault is on main.

The other test programs of the crate were run on the first commit only, not again after the review.

The desktop's options for guided alignment, gated joining and guarded glints are off the engine's default.
A desktop render with one of them therefore stores no lens fit any more. Its ordinary set still does.

## Proposals before the format leaves `format = 0`

None is decided. The first two come first: every other file will name a recipe and a stack by them.

1. **The recipe's hash.** Two hashes. The hash of the bytes names the frozen copy beside a picture. A hash of
   the meaning answers "the same recipe?": stack, options and switches with their values, full names, sorted,
   lines that equal the default left out. Reasons, labels, comments and line ends do not enter it. The program
   stands beside it, not in it.
2. **The stack's identity.** A hash over the frames' own RAW samples, in capture order, taken after decoding.
   Compacting changes the files and not the samples, if it is lossless; a calibrated compacting changes them,
   so the receiver should write the first identity into the stack when it compacts. Names and sizes stay as a
   quick look only: uncompressed RAWs are all one size, so two stacks can share them.
3. **An unknown section or key.** Refused by name when the format number is known, as built now. A higher
   format number is refused for a render and may only be read with `--recipe-check`. Today it still renders.
4. **The options.** Part of the recipe. The engine takes them from it, and an option on the command line that
   differs is refused by name, except where files go and how the machine is used. Today: a warning.
5. **A home for hands and develop files.** `recipes/<subject>/` on main: the recipe, its hand and develop
   files, never cleaned, each named by path and hash. The engine refuses a wrong hash. Masters stay out of Git.
6. **One register.** `switches.toml` is the source. `check-defaults.py` keeps the evidence for each default and
   reads default, values and rung from it. Until then a test compares the two and fails on a difference.
7. **Where the marks live.** In the finished picture's own metadata, as one short line with the recipe's hash
   and its marks, and in the file beside it with the debts. A picture is copied without its neighbours. The
   desktop shows the line; the library asks before it takes a picture that is NOT CLEARED.

## Known limits

- **The scan reads names written out in full in the engine's Rust sources.** The reviewer found eleven ways
  past it, among them names put together with `concat!` or `format!`, names without the prefix, names filed as
  "tests only" that shipping code reads, the desktop and capture crates, files joined with `#[path]`, shaders.
  One real name is missed today, `STREHL_GPU_GATHER_LOG`, an instrument.
- The marks travel through `strehl develop` only. The desktop's own export writes none: its crate was not
  touched. Any other program that changes a picture drops them.
- A recipe for the export (`hdr_gamut`) is accepted by `stack`, where it does nothing, and not told so.
- `[made]` and `[owed]` are the writer's words; the engine takes the debts from its own register.
- `start-from` rewrites the file, so comments of the old recipe are lost.
- After the review no four-shot stack was rendered without a recipe, and the develop step was tried on small
  made-up masters only, not on a real one.
- No render was made with a recipe on the processor's fold, and none of the Cyphogastra.
- Not in this stage: the desktop, a window's fold, running develop programs.
