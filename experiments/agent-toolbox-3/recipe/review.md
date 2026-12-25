# Independent review of the recipe prototype

Reviewed: `57c90e03d` on base `1c9b8fc91`. Reviewer's lane: `tb3-review-recipe`. No code was changed.

## Summary
1. **Verdict: fit after the changes listed.** Not fit to merge as it stands.
2. The main claim holds: the black jewel beetle's best master came back from its recipe file alone,
   byte for byte, on the head program, which the lane itself had never rendered with.
3. Without `--recipe` the engine takes the same path as before.
4. **The marks are the weak part.** All 246 defaults are right. Several rungs and debts are not.
5. Two debts are out of date: the strike rejection and the hot sites have been timed, and one whole
   processor fold of each equals the card's. The strike debt stands wrongly beside two best masters.
6. Five routes change pixels with no mark, or with a mark that lists no debt.
7. The mark stays beside the linear master. It does not reach the finished picture.
8. The completeness test catches what the lane says. Eleven ways round it were found.
9. The driver is sound on locks and stops, but can return an old hand render under changed settings.
10. Seven matters must be settled before the format leaves `format = 0`. They are near the end.

## The claims
Commands are short here. `R` is `G:\strehl-work\tb3-review-recipe`, where the scripts and logs lie.

### 1. No recipe: the master equals main's. HOLDS
- VERIFIED by reading `git diff 1c9b8fc91 57c90e03d -- crates`: without `--recipe` the only new work is
  one list of the command's words, once a run. No reader of a switch was touched.
- VERIFIED: the lane's two no-recipe masters (base program and its own) both hash to `c4ca359d1c43`.
- No render of my own finished: two were stopped by the driver at 9.9 and 9.7 GB free, as its rule asks.

### 2. The beetle's best master from its recipe alone. HOLDS
- MEASURED: `2880e8cc607410f4...`, equal in full to the lane's and to candidate 27's record. Exit 0,
  capture unchanged, private map, fresh cache.
- Program `58e19d0a4c04` (the head's). The lane rendered with its first commit's, so its DERIVED line
  "no pixel can differ" is now MEASURED for this stack.
- Command: `python -B scripts/bench/render.py fold black-jewel-beetle --program strehl-head.exe --recipe ...`

### 3. The same for the green scarab. HOLDS ON THE LANE'S FILES
- VERIFIED: its two masters hash to `83008e04edfc`, as does candidate 27's record.
- Not rendered again here. The brief asked for one recipe render.

### 4. `--recipe-check` on six inputs. HOLDS, with gaps
MEASURED with the head program on made-up stacks (`checks.py`, `checks2.py`). The gaps:

| Input | Answer | Should be |
| --- | --- | --- |
| `[merges]` for `[merge]`, or `[engine] setting` | exit 0, "it may run here", a line "not understood, kept" | refused when the format number is known |
| no `format` line | accepted, nothing said | refused, or a warning |
| `align_tiles = "ladder"` | refused | accepted: the desktop itself sends this word (`jobs.rs` 1094 to 1100) |
| `hdr_gamut`, an export switch, under `stack` | accepted | a warning that it does nothing here |
| another stack with the same names and sizes | accepted | see "Identity" |

The first is the serious one. One wrong letter drops all merge switches, and the render still runs.

### 5. The marks on the masters. HOLDS IN MECHANISM, WRONG IN CONTENT
- MEASURED on the render of claim 2: the three switches are marked as the register says.
- The register is wrong about one of them (next section), and the mark does not travel (see "The
  owner's decision").

### 6. A new unregistered read fails a test by name. HOLDS AS WORDED
MEASURED (`defeat.py`: put the read in, run the test, take it out).

- **Caught by name:** a plain read; a constant through a helper; a read after a comment; `option_env!`.
- **Not caught:** a name built by `concat!`; by `format!`; by `format!` on a registered prefix; a name
  without the `STREHL_` prefix; a "tests only" name read by shipping code; the desktop crate; the
  capture crate; `experiments/native-gpu-gather`; an experiment's file brought in by `#[path]`; a shader;
  an included file that is not `.rs`.
- The record names only the run-time name as a limit. The others belong there too.
- One miss exists today, in a special build only: `STREHL_GPU_GATHER_LOG`
  (`experiments/native-gpu-gather/integration.rs` 20).
- It fails safe: a recipe removes and lists an inherited `STREHL_` name that is not registered.

### 7. Ten checks of the driver. HOLDS
- MEASURED: ten of ten pass again here (`driver-check.py`).
- MEASURED (`drv.py`): a stand-in that ignores a polite stop, with a child that ignores it too. After one
  stop, three quick stops, an end by force and the memory line, both programs had ended and lock and
  ticket were back. The lock was never free while a program ran. The memory line also ended two real renders.

### 8. Tests, clippy, fmt. HOLDS
- fmt, MEASURED on both: the same nine files with the same counts. "Not mine" is now shown.
- clippy, MEASURED on both: the library stops at the same 8 errors in the same three files
  (`image_out.rs` 4, `merge_cmd.rs` 3, `focus-step-cmd.rs` 1). With tests: 33 errors on both, the same files.
- Tests, VERIFIED from the lane's logs: 13 names fail on both sides, the same 13. The whole suite was not
  run again. The 14 recipe and switch tests were, and pass (MEASURED).
- The byte freeze was run by nobody. Still owed.

### The count, 246 and 43. HOLDS
MEASURED by an own scan (`myscan.py`, `reads.py`): 289 names in the eight crates, none missing, none stale.
The 40 "tests only" names are read only in tests (VERIFIED by position). All 246 defaults agree with
`check-defaults.py`, but for one name which that file does not hold.

## The rungs
All 15 "not timed" and all 7 "not cleared" were checked against their records.

| Switch | Register | Record | Should be |
| --- | --- | --- | --- |
| `SITE_HITS` (strikes) | not timed; owes timings and a processor fold | `integration.md` 46: timed on the card (first render +27 % and +5 %, later +4 % and +7 %) and on the processor (later); processor's close-up master equals the card's | not cleared, timed; owes what `integration.md` 52 lists, first of all the whole-group decoding |
| `HOT_SITES` | not timed; owes the same two | the same section: timed, folds equal | not cleared, timed; keep "the owner's look" and "coloured reflections" |
| `GLINT_LAYER_RIM` | not cleared, shown as timed | its review: not fit alone; no timing | not cleared, not timed |
| `FIX_HALO` | not cleared, shown as timed | SYNTHESIS 1837, 1862: harms the picture, its author advises against it | refused |
| `GLINT_LAYER_RING` | not timed | its review also owes two tests and an equal processor fold | not cleared, not timed |
| `ALIGN_CENSUS_PLANT` | machine, "no pixel" | `align-infocus.rs` 2432 to 2453: can change which map is chosen | experiment |

- **"Not timed" is used for more than timing.** All 15 also owe something else by their own `owed` lines:
  a second animal, a review, a known harm, a processor fold. The haze rule owes a processor fold and is
  "not cleared"; the ring owes one and is only "not timed". One rule is needed.
- **`timed` is true when nobody wrote it** (`switches.rs` 179). `DEFECT`, `COLOUR_MATRIX`, `FUSION`,
  `GLINT_LAYER_RIM` and `FIX_HALO` are shown as timed that way. No timing was found for them.
- The strike entry follows line 5 of `qf-specks.md`, which was not updated after the timing. The recipes'
  own `[owed]` lines need the same correction.

## The owner's decision
**Is it always marked? No.**
- **By the command's options** (MEASURED): a recipe that names `--pyramid-select hard-max --pyramid-gate
  1.2`, a control arm, gets no mark and no warning.
- **By experiment or refused switches** (MEASURED): they get a word (`EXPERIMENT`, `REFUSED AS A DEFAULT`)
  but no line under `owed` (`switches.rs` 191 to 194). A reader of `owed` sees a clean picture.
- **By `DEFECT_MAP`** (VERIFIED): it turns the defect correction on and avoids the mark of `DEFECT`.
- **By hand through the driver** (MEASURED): `--set` with an untimed switch writes no made file and no mark.
  A misspelt switch is accepted and the render runs without it.
- **By an inherited `ALIGN_CENSUS_PLANT`** (MEASURED): kept as the machine's, with no warning.

**Does the mark survive to the finished picture? No** (VERIFIED). `lib.rs` writes it beside the linear
master, or beside `--out` only when there is no linear master. No other code reads `.made.toml`: not
develop, not export, not the desktop.

**Can a switch leak into another render?**

| Route | Result |
| --- | --- |
| a stale shell variable | no, MEASURED: a recipe drops it and says so, the driver strips it |
| the driver returns an old result | no for recipes, **yes by hand**, MEASURED: the key lacks `DESKTOP`, `MACHINE` and `ARGUMENTS` (`render.py` 338). After a change to `DESKTOP` the old render came back as the new one |
| a recipe for another stack | refused, unless all names and sizes are equal |
| the shared cache | **possible**, below |

**The cache.** A measured lens fit goes into `optical-cutoffs.json`, where a stack that cannot measure its
own may read it. `trial_setting()` (`optical-restore.rs` 3661) holds it back for three switches only. Nothing
is held back for `SELF_FLAT`, `CA_COMPONENTS`, `FILLED_SITES`, `DEFECT`, `DEMOTED_MEMBERS`, `AXIAL_CA`, `HULL`
or the glint ring (MEASURED by a test, since removed). So a recipe with one of these may steer another
photograph's default render. DERIVED: which of them move the fit was not measured, and no such pair was
rendered. The gap is older than this lane. The driver is safe: each render has its own cache.
Tried on one shared cache (`leak.py`): the recipe gave `2880e8cc6074` again and left no lens fit (MEASURED).
The render without a recipe after it was the one stopped for memory, so its hash **cannot be judged**.

## Identity
- **The recipe's hash is a hash of bytes** (MEASURED). Windows line ends, a comment and a byte-order mark
  each change it; key order does too (DERIVED). The driver then renders again: safe but wasteful. Keep the
  byte hash for the frozen copy, and add a hash of the meaning for "is this the same recipe?".
- **The stack's identity is names and sizes** (`recipe-run.rs` 86). The three stacks here have files of
  many sizes, so a mix-up is unlikely. Uncompressed RAW files are all one size: two such captures with
  equal names would pass (DERIVED).

## Other findings in the code
- `recipe-run.rs` 276: options are compared as a set. Two options with their values swapped give no warning.
- `recipe-run.rs` 365: `command` in the made file holds the capture folder's private path.
- `render.py` 382, 385: a capture that changed during the render is noted, but the render is still kept as
  good and returned later.
- `render.py` 351 to 368: a recipe with a byte-order mark ends in a raw Python error and leaves its `.part`
  and work folders. The engine accepts the same file.
- `render.py` 126: a ticket whose lane name ends in digits that are no process is jumped. The queue's rule
  allows such names.

## Changes asked for
**Before any merge**
1. Correct the six rungs above, and the strike lines in the recipes' `[owed]`.
2. One rule: any open check other than timing means NOT CLEARED. Apply it to all 22 waiting switches.
3. Make `timed` a required word for the waiting rungs. Its absence fails `the_register_is_whole`.
4. Every value that is not the default gives a line under `owed`, experiment and refused ones included. So
   does every option that changes the merge, and `DEFECT_MAP`.
5. An unknown section or key is refused when the format number is known; a missing `format` is refused.
6. `trial_setting()` holds the lens fit back for any quality switch off its default. The register can
   answer that.
7. Add `ladder` to `ALIGN_TILES`.
8. Driver: put `DESKTOP`, `MACHINE` and `ARGUMENTS` in the key; check `--set` against the register and write
   the marks of a hand render; do not keep a render whose capture changed; make a file it cannot read a
   refusal that cleans up; give the ticket rule a lane name with digits.
9. Take the private path out of `command`.
10. Run the byte freeze.

**Before the desktop offers recipes**
11. Write the made file beside `--out` too, and carry the marks through develop and export.
12. Widen the scan to files brought in by `#[path]`, `native-gpu-gather` and the desktop, refuse a built
    `STREHL_` name outside tests, and state the remaining limits in the record.
13. One whole render by recipe on the processor's fold.

## Before the format leaves `format = 0`
1. What the recipe's hash means: bytes, meaning, or both.
2. What identifies a stack, and what happens to it when the stack is compacted.
3. What an unknown section or key does.
4. Whether `arguments` are part of the recipe (refuse a difference) or a note (today's warning).
5. A home on main for the hand-made and develop files that a recipe names by hash.
6. One register: `check-defaults.py` and `switches.toml` must not drift apart.
7. Where the marks live in a finished picture.

## Cannot be judged
The byte freeze; a recipe on the processor's fold; the Cyphogastra's recipe as a render; the size of the
cache's effect; the desktop with `--recipe` (not built).

## Next step
The lane makes changes 1 to 10. A short second reading then covers the register, `trial_setting()` and the
driver's key. After that it is fit to merge once the owner has said yes to the design.
