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
| `--recipe FILE`, `--recipe-check` | 42 lines in `crates/strehl-cli/src/lib.rs` |
| The driver; `start-from` for the next animal | `scripts/bench/render.py`, `scripts/bench/recipe.py` |
| Three recipes | [black jewel beetle](black-jewel-beetle.recipe.toml), [green scarab](green-scarab.recipe.toml), [Cyphogastra](cyphogastra.recipe.toml) |

## The register is a finding in itself

The engine's sources hold **289 names** that begin with `STREHL_` (MEASURED by the test's scan, tests
included). 246 are switches. 43 are not: 40 are read by tests or benches only, one is a build stamp, two
are mere words.

| Rung | Count | | Acts | Count |
| --- | --- | --- | --- | --- |
| default: on for everybody | 46 | | before the merge | 31 |
| cleared, but off | **0** | | at the merge | 84 |
| NOT TIMED | 15 | | after the merge | 40 |
| NOT CLEARED | 7 | | on the machine | 91 |
| refused | 15 | | | |
| experiment: a knob or a control arm | 72 | | | |
| machine and instruments: no pixel | 91 | | | |

- **Nothing on main waits only for a yes.** Each of the 22 switches that wait carries a debt.
- **How sure this is.** Names: MEASURED. Defaults, values and most rungs come from
  `scripts/check-defaults.py`. For the switches that wait or were refused, their record or ledger row was
  used as well where one exists. *Experiment* is this lane's own class for what was never on the ladder. No
  rung was established by a new run. A script found each registered word in a file that names its switch,
  but for 12 words of switches that take any value or name their default in no word.
- **Two registers now stand side by side.** `check-defaults.py` holds the evidence for each default;
  `switches.toml` holds stage, values and rung. One should be made from the other (not done).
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

**What no recipe can name.** The machine's 91, since a photograph does not depend on them. Two of these
can move pixels all the same: the placement map (`STREHL_WARPMAP`), whose hash stands under `[stack]`,
and the stored lens fits in the cache (`STREHL_CACHE_DIR`), which can steer the restoration of a short
stack. **The second is an open gap.** Any switch only in special builds is refused by the engine itself
later.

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

Every render: four-shot stack on the card's fold, placement map from a private copy, fresh cache, four
decoder threads, two pyramid workers, 2048 MB read ahead. Programs, by the first twelve digits of their
SHA-256: base `9693c797d62a` (main `1c9b8fc91`), mine `02c2276c2ec7` (first commit), head
`58e19d0a4c04`. The head differs from mine in the engine by one function that no render calls,
`Recipe::to_text`; the renders were not repeated on it (DERIVED: no pixel can differ).

| # | Reading | Result |
| --- | --- | --- |
| 1 | No recipe, base against mine, black jewel beetle, 131 planes | **PASS**, MEASURED: both masters `c4ca359d1c43…` |
| 2 | Its three-switch master from the recipe alone | **PASS**, MEASURED: recipe and by hand both `2880e8cc6074…`, which is also candidate 27's recorded master |
| 3 | The same for the green scarab, 182 planes | **PASS**, MEASURED: recipe and by hand both `83008e04edfc…`, also candidate 27's recorded master |
| 4 | Every refusal has its failing input | **PASS**, MEASURED on the head, below |
| 5 | The file beside the master and its marks | **PASS**: MEASURED on the masters of readings 2 and 3; for the Cyphogastra only the same marks in `--recipe-check`, no render |
| 6 | The register's test fails on a new name | **PASS**, MEASURED: a function that reads `STREHL_READING_SIX`, put into `focus-step-cmd.rs`, fails it by name; taken out, it passes |
| 7 | The driver | **PASS**, MEASURED: ten checks of [driver-check.py](driver-check.py), with stand-in programs and a lock folder of its own |
| 8 | Tests, clippy, fmt | tests **PASS**, clippy and fmt **FAIL as on main**, nothing in this lane's files; below |

**Reading 4.** Each was run on the real program with `--recipe-check`, which stops before the render.

| Input | Answer |
| --- | --- |
| `hazze` | refused: no such switch; near it: haze |
| `haze = "very"` | refused, with the three values it takes |
| `restore_clip` under `[merge]` | refused: acts after the merge, move the line to `[engine.settings]` |
| `STREHL_HULL=unclamped` in the shell | runs; listed as ignored, inherited |
| written for candidate 27 | runs; a warning in the log and in the file beside the master |
| `format = 4` with new keys | runs; the keys are listed as not understood. A test writes such a text back equal, with either kind of line end |
| another stack's recipe | refused; prints the `start-from` command. The file that command writes was accepted |

**Reading 7.** Refused: a path inside a capture folder, in the owner's library, a closed place, an
unknown stack. Lock and ticket came back after a stop by hand and after an end by force, and the program
ended too. At 9.5 GB free (simulated) the job stopped in order. A job waited for its memory. Two calls
took turns, past a ticket whose program was gone. Under the quiet flag nothing started. The first
version failed one check: a program started within the second before the driver was killed lived on. It
was mended and all ten were run again. No real render was stopped by hand.

**Reading 8.** The base's library tests: 774 pass, 13 fail. The head's: 790 pass, the same 13 names
fail, MEASURED; the other test programs were run on the first commit and passed, but for one. The
byte-freeze test failed on both sides too, because this lane pointed it at an empty folder to keep it
off the captures: **the byte freeze was not run**. Two of this lane's own tests failed in the first full
run and were mended: one had an order wrong, the other tripped on a made-up name in a test. The first
one then showed a real fault, a file with Windows line ends that was not written back equal. `cargo
test` without `--lib --bins --tests` does not build on main's sources: two examples (`cover-reference`,
`native-cfa-develop`) fail to compile, neither touched here. `cargo clippy -D warnings` stops at 8
errors in the library and more in its tests; `cargo fmt --check` differs in shared files. None of them
is in a file this lane wrote. The base was not linted separately (DERIVED from the paths).

One slip in reading 2: while its render waited, a switch of branches gave the recipe Windows line ends.
The render therefore ran under recipe hash `404df3fb3bed`, while its folder is named after
`75357280dbee`. The words were the same. Since then the driver copies the recipe when it is called, and
`.gitattributes` here fixes the line ends. **A recipe's hash is a hash of bytes**, which the final
design should know.

## Known limits

- The scan finds names written out in full. A name put together at run time would escape it.
- A recipe's `arguments` are compared with the command and a difference is a warning, not a refusal.
- `[made]` and `[owed]` are the writer's words; the engine takes the debts from its own register.
- `start-from` rewrites the file, so comments of the old recipe are lost.
- No render was made with a recipe on the processor's fold, and none of the Cyphogastra.
- Not in this stage: the desktop, a window's fold, running develop programs.
