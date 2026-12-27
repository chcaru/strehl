# Recipes that are refused, and one restoration for two renders

Lane `tb-engine-recipe`, ledger row `agent-toolbox-engine-recipe-2026-12-27`. Labels: MEASURED,
VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED. No timing: the PC was not quiet. An
independent reader built and measured `0a1d03718` and said that it may merge; what the reader found
is mended in part 8, and what the reader left open stands at the end.

## The answer

- **A recipe of another format is refused** in words before a shot is read, exit 1. Main's program
  warned and rendered it. MEASURED, part 1.
- **A whole render leaves its restoration beside its master**, `<master>.finish.json`. The switch
  `STREHL_RESTORE_FROM` takes one from such a file. Off by default, not timed, marked so. Part 2.
- **Off, the samples are those of main's program**, on the card and on the processor. A render given
  its own restoration back has the same bytes. MEASURED, part 3.
- **In a kept window** two merges with one restoration differ only near where the merges do, to the
  bit. **Two whole renders with one restoration still differ a little everywhere**, for each measures
  the level of its own glint layer: 1.9 % of the px, by at most 0.0016 of white. MEASURED, part 4.
- **With the switch on, these are refused in words**: kernels that no design gives, a file that names
  another stack or none, and by the bench a program that does not say that it took the file. **Not
  checked**: whether the kernels fit this lens, and whether a name written by hand is true. Part 8.
- **In the finished picture nothing visible differs.** The change is for sound comparing and for
  recipes. It is **not a gain in the picture**. MEASURED, part 5.

## 1. The refusal

    python -B recipes.py <main's exe> <this branch's exe> <kept stack> <scratch>

MEASURED, `--recipe-check` on a drawn stack:

| Recipe | Main | This branch |
| --- | --- | --- |
| format 0 | runs | runs |
| format 1, every section known | runs, with a warning | **refused, exit 1** |
| format 1 with a new section | runs, with a warning | **refused, exit 1, and the section is named** |
| format 0 with a new section or an unknown key | refused | refused |
| a switch that nobody knows | refused | refused |
| a reason in `[merge.why]` for what is no switch | runs, with a warning | **refused, exit 1** |

**Where it is.** In the run (`check` in `recipe-run.rs`), before the stack or a switch is judged.
The reader of the file (`Recipe::parse`) still takes such a recipe, keeps it and gives it back
equal: the test `a_recipe_from_the_future_is_kept_and_reported` holds that under rule 56, and stands
as it was.

**What existing recipes do.** Format 0 is the only format that was ever written, by hand or by
`scripts/bench/recipe.py`. Such a recipe runs as before. There are four in the repository. All four
pass on main's program and on this one with this stack's identity put in (MEASURED by the reader;
the author had run one). The desktop hands no `--recipe` to the engine (VERIFIED), so nothing
changes there. The one that no longer runs: a format 0 recipe
with a reason for a word that is no switch.

**A new line in the log**, no warning: `not done here: [develop], [[hand]] (3)`. Such parts are
checked and kept, and nobody acts on them. Before, nothing said so.

**Still free text:** the keys of `[owed]` and the tables called `numbers`. Neither is judged.

## 2. The restoration out and in

**Out.** A render that restored writes the record that a fill already wrote into its window. It
holds the kernels of red, green and blue, whose they are, and the stack that they were measured on
(`files`, as in a recipe). A render that did not restore writes none, and takes an old one of that
name away. None is written for `master.partial.tiff`, the desktop's name until a render has ended,
or it would stay behind.

**In.** `STREHL_RESTORE_FROM=<file>`, in a recipe `restore_from`. Only the kernels are taken. The
render still makes its half-stacks and its depth map, so its merge keeps its bytes; that work is
wasted, and a timing would begin there. `.made.toml` gets `restoration_sha256`: the hash of what was
taken, also where the render writes that very file anew. The record that `render.fold` writes by hand
over the engine's has it too.

**In a kept window**: `strehl window --finish --set STREHL_RESTORE_FROM=<file>`, and
`finish(w, {'STREHL_RESTORE_FROM': file})`. `arms` keeps an arm under the hash of that file.

**Refused in words, before a shot is read:** the file is gone, torn, or holds no restoration; its
kernels are none that a design gives; it is of another stack, or does not say of which;
`STREHL_OPTICAL_RESTORE=off` stands beside it; a switch that acts in the design stands beside it (14
of them, `DESIGNS` in `optical-restore.rs`; `--detail` too, unless it is the default); the render
would not restore at all. In a window: beside `--alone`, or without `--finish`.

**The kernels' bound.** A design leaves even light as it is and divides its numbers by their sum, so
they sum to 1: a real set does to 0.00000003, and 0.0001 is let pass. It reaches 4 to 32 px and is the
same from both sides (VERIFIED, `kernel` in `optical-restore.rs` of the core). It lifts no wave more
than 8 times; its cut to 32 px moves that a little, so 10 is let pass. The green scarab's set lifts
1.51 times at the most (MEASURED). Within that bound a wrong set still passes: nothing here knows the
lens.

**Whose it is.** A file that an older build wrote does not name its stack, nor does the record of a
window that an older build filled: every window kept before this change. Both are refused. The refusal
says what to do: write `files` into a **copy**, and name the copy; for a window's record, hand the
copy in with `--measured` (`finish(w, ..., measured=copy)`). By that you say that it is of the same
stack. A window refuses its own `finish.json` once a hand has changed it. A window's own record, or
one made from it, needs no name in that window.

**What asks for it becomes an error.** A stack whose depth or halves cannot be measured is written
unrestored today. With this switch that is an error (VERIFIED).

## 3. Off, and its own given back

    python -B off.py <main's exe> <this branch's exe> <kept stack>

A drawn stack of 24 planes, four shots each, 2816 by 2560 px: large enough for the restoration to be
measured. Main's program is `29049532b30b`, built from the crates of e5c4661d1 in this tree, so its
pictures name this branch's commit. MEASURED, the same on the processor and on the card:

| | The master | The photograph |
| --- | --- | --- |
| off, against main | the same bytes | the same bytes |
| given its own restoration back | the same bytes | the same bytes |
| control: no restoration | differs | differs |

The test that makes the stack swaps two of the kernels as well: then both files differ.

**Each test and what made it fail first:**

| Test | It failed on |
| --- | --- |
| `another_format_or_a_reason_for_no_switch_is_refused` | the old `recipe-run.rs` |
| `a_step_left_to_others_is_said` | the old `recipe-run.rs` |
| `a_restoration_is_taken_from_a_file_and_written_down` | main's program |
| `a_restoration_that_cannot_be_taken_is_refused` | main's program; mine too, once: `--detail crisp` passed |
| `a_render_given_its_own_restoration_writes_the_same_bytes` | swapped kernels, inside it; by hand, 1.6 GB |
| the two of `restore-from.rs`: another stack's file, the desktop's unfinished name | each with its cure taken out, by the reader |

## 4. Two merges, one restoration: kept windows

    python -B proof.py <this branch's exe>

The windows scarab-3 and scarab-2, each less 256 px at its cut edges. Two merges: the cure
(`STREHL_PYRAMID_PITS=two-reads`), and one exposure with whole differences. Both take the
restoration of scarab-3's record.

**To the bit.** These two merges part on nearly every px, by over half a sensor step on 56 and 47 %.
So "far from where they part" is hardly anywhere. The clean question is a patch: 200 px of the one
merge laid into the other. MEASURED:

| | scarab-3 | scarab-2 |
| --- | --- | --- |
| one restoration: the farthest px that differs in any bit | 104 px from the patch | 106 px |
| control, two kernels changed about: px that differ | 3,166,197, to the window's edge | 2,609,477 |

104 px is what this patch gave, and no bound. The reader's own patches of 1 to 333 px, dark and
bright, reached 18 to 141 px in any bit, and up to 101 px over a ten-thousandth of white.

The largest kernel reaches 11 px. The rest of the 104 is the glint layer and the colour's smoothing,
which reach 80 px with the restoration left out. Beyond 71 px nothing is over a millionth of white.

**On the real pair one restoration hardly brings the two nearer.** Lit px whose merges part by 10
steps or less within 12 px: 99 % of them lie within 0.00071 with one restoration, and within 0.00075
between the two whole masters, each with its own. On scarab-2 0.00047 and 0.00048. So the merges
themselves make most of the difference.

**Two whole renders are another matter.** A window takes the glint layer's level from its record. A
whole render measures it on its own merge: 83.9 for the cure, 80.0 for one exposure. The file holds
that level (`subject`), and the switch does not take it. The reader gave one merge and one restoration
these two levels: 1.9 % of the px differ, all over the window, 715 px by over a ten-thousandth of
white, the most by 0.0016 (MEASURED by the reader). That is one window and one pair of levels: no
bound for a whole picture or for another beetle.

**What that means for laying one whole render over another**, the use that this switch was built for:
- Outside the mask nothing changes: there stand the px of the one master.
- At the mask's edge the two differ by that much more than their merges do. It lies far below what
  shows in the finished picture (part 5), and under the 0.0005 that the lane's gate asks of 99 % of
  the px: 98 % do not differ by it at all. So it does not by itself fail that gate (DERIVED).
- **"The px that differ are those that the merge changed" is false for two whole renders.** Who needs
  that folds both in a kept window, or leaves the glint layer out of both.

To take the level as well would be one more number out of the same file. It is not built: it changes
which glints count, and nobody has looked at that.

**Whose kernels they are.** No file holds the cure's own, and none can be got without a render. But
the cure's master and the cure's fold in scarab-3, finished with the record of that window, agree to
0.000001 of white, 640 px inside the cut (99 % on scarab-2 to the same; the most there is 0.0007).
So `green-scarab.finish.json`, a copy of that record, stands for them.

## 5. The finished picture (rule 57)

    python -B finished-crops.py <out folder>

The cure's master, and over it by the lane's mask the merge of one exposure: once with the
restoration that its own whole render designed, once with the cure's. Both through the owner's
finish A2. MEASURED, in codes of 255:

| | scarab-3 | scarab-2 |
| --- | --- | --- |
| own against one, under the mask: middle, 99 %, most | 0, 2, 11 | 0, 2, 10 |
| of those px, over 8 codes | 0.004 % | 0.007 % |
| for scale: the mix against the cure, 99 % | 88 | 76 |

Below, the 400 px at 1:1 where they part the most, at 3111,2396 and 1975,3439. Left: each its own.
Middle: one for both. Right: the difference, eight times. By my eye the two are alike.

![scarab-3](crops/scarab-3.png)

![scarab-2](crops/scarab-2.png)

**So this is not a gain in the picture.** What it gives: a whole render can be held against a
window's own fold, or against another render, without the restoration standing between them; and a
recipe can name the restoration that its picture was made with. Whether that is enough for rule 57
is the owner's to say.

## 6. For the root: the one whole render

    set LOCALAPPDATA=<a scratch folder>
    set TEMP=<a scratch folder>
    set TMP=<the same>
    set BENCH_LOCKS=C:\strehl-scratch\impl\locks
    python -B whole-one-restoration.py --program <this branch's exe> --dry
    python -B whole-one-restoration.py --program <this branch's exe>

**The root sets `LOCALAPPDATA`, `TEMP` and `TMP` itself.** The script sets none of them, and without
them Python's and the bench's passing files go to the owner's folders.

It renders the green scarab as `qf-scarabglints/whole-on.py` did, with the cure's restoration, and
then asks that lane's first gate. `--ask MASTER` asks alone. Of the master that was refused it gives
0.000629, 0.000948 and 0.000663, the three figures of that record (MEASURED), and refuses it.
`--dry` exits 0. Whether the new master passes is UNVERIFIED: nobody has rendered it.

The record that stands for the cure's restoration is of a window that an older build filled, so it does
not name its stack. The script writes a copy that does, on its own word: the window and the list with
the stack's place lie in one store.

The program is `strehl-engine-recipe-1ec69a7cf-520092649bc0.exe`, built from 1ec69a7cf, which has main
e5c4661d1 in it, in the lane's scratch folder on G: under `bin`. Part 3 was run again on it. The proof
of part 4 ran on the build before (10caf8005), parts 1 and 5 on builds before the mends of part 8.

## 7. The checks

- `cargo test --locked -p strehl-cli`: 905 pass, 45 are not asked, one fails. The one is the old doc
  test of `Command::Stack`, not of this branch. `byte-freeze` ran with no captures to render.
- `cargo clippy ... --all-targets --no-deps -- -D warnings`: 42 old errors, none on a line or in a file
  of this branch's own. `cargo fmt --check`: old lines only. Clippy stops at the library's old errors,
  so it did not reach `tests/pits-whole.rs`.
- `test-bench-given.py` (new) 6 pass, `test-bench-p1.py` with this branch's program 69,
  `test-bench-finish.py` with it 15, `test-bench-arms.py` 78, `test-bench-whole.py` 56 and
  `test-bench-guards.py` 64. `test-shelf.py` passes.
- `check-defaults.py` stops on one old entry, `STREHL_RESTORE`; the new switch is declared there.

## 8. After the reader: what is checked, and what is not

Each with a test that was run on the code before its mend, and failed there. 6 to 8 are from the
reader's second look.

1. **Kernels that each sum to 5** are refused, and the bound is said (part 2).
   `a_restoration_that_cannot_be_taken_is_refused`
2. **A file of another stack**, where the file or the window does not name its own, is refused. The
   bench prints every line that the engine says about the restoration; it had hidden a NOTE.
   `a_window_takes_no_restoration_that_may_be_of_another_stack`,
   `a_file_that_names_no_stack_is_refused`,
   `test_all_that_it_says_of_the_restoration_is_shown`
3. **`restoration_sha256`** is the hash of what was taken, and no longer of what lies there at the end.
   `what_was_taken_is_noted_and_not_what_was_left`
4. **The advice** says a copy. The test follows it, and the window stays good.
   `another_stack_is_refused_and_the_advice_harms_no_window`
5. **An older program** cannot pass for a new one: the engine names the file and its hash as it
   restores, and the bench refuses a run without that line, or with another hash.
   `a_restoration_is_taken_from_a_file_and_written_down`,
   `test_an_engine_that_does_not_say_that_it_took_the_file_is_refused`,
   `test_a_whole_render_of_an_older_engine_is_kept_as_one_that_failed`

6. **A set that is not the same from both sides** was refused already, and no test held it.
   `a_restoration_that_cannot_be_taken_is_refused` has a case now; with the check taken out it fails.
7. **`render.run` asked only a program with "strehl" in its name.** Now it asks every one, and looks in
   the words of the command too. `test_the_name_of_a_program_does_not_let_it_off`
8. **A note named `restore_from`** under `[owed]` or `[merge.why]` cost a sound render. Only `[merge]`
   and `[engine.settings]` count now. `test_a_note_in_a_recipe_is_no_switch`

**What is not checked, and still passes:**
- a wrong set within the bound, such as a flat blur of 9 by 9 px (MEASURED by the reader): nothing here
  knows the lens;
- a name of the stack that a hand wrote into a copy and that is not true;
- another content under an old name, in `render.fold` and `window`, until `tb-wholejobs2` is merged.

The line: `optical restore : ON, with the kernels of <file> (STREHL_RESTORE_FROM, sha256 <hash>;
radius ...); nothing measured here`. The bench's side is `scripts/bench/given.py`. It is asked in
`_run`, which `window`, `finish` and `arms` go through, and in `render.fold` and `render.run`. A whole
render without the line is kept as one that failed.

    python -B silent.py <main's exe> <this branch's exe> <scratch folder>

shows them with the two real programs on a small drawn stack (MEASURED). A fill by main's program under
the switch is refused, one by this branch's is made, and so is a finish. Another stack's file, one that
names none, and kernels that sum to 5 are refused. The lines are printed each time.

## Not shown, and gaps

**Left UNVERIFIED by the reader too, so read nothing more into the verdict:**
- a real whole render with the switch, and so the root's gate;
- a whole render that designs its restoration, main's program against this one: the reader has
  windows and a drawn stack too small for a design. The author's `off.py` (part 3) is the only word
  on it, and its stack is drawn;
- `byte-freeze` on real captures: it had none to render, here or there;
- timing and peak memory, and so whether the switch may ever ship on;
- the desktop: read in the code, not run.

**Gaps:**
- A stack's identity changes when it is compacted. Then the file is refused, and the refusal says
  what to write into a copy.
- `render.fold` and `window` know a job by a switch's words, so a file that changes under one name gives
  the old result back. Lane `tb-wholejobs2` mends that; not here.
- A window that an older program filled under the switch stays in the store after the refusal. No later
  call takes it.
- `strehl session` (feature `multi-stack`, in no normal build) skips the check of the stack.
- `STREHL_OPTICAL_RESTORE_DUMP` beside the switch writes nothing, in silence.
- `fold` and `finish` have no "what differs, and how far from where the merges do". `proof.py` does
  it.
- No call takes a cut of a master through a kept finish. `finished-crops.py` does it by hand.
- No call holds a whole master against a window's own fold. `--ask` does it.
