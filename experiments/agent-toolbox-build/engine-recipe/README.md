# Recipes that are refused, and one restoration for two renders

Lane `tb-engine-recipe`, ledger row `agent-toolbox-engine-recipe-2026-12-27`. Labels: MEASURED,
VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED. All of it is author-run until an
independent reader has read it. No timing: the PC was not quiet.

## The answer

- **A recipe of another format is refused** in words before a shot is read, exit 1. Main's program
  warned and rendered it. MEASURED, part 1.
- **A whole render leaves its restoration beside its master**, `<master>.finish.json`. The switch
  `STREHL_RESTORE_FROM` takes one from such a file. Off by default, not timed, marked so. Part 2.
- **Off, the samples are those of main's program**, on the card and on the processor. A render given
  its own restoration back has the same bytes. MEASURED, part 3.
- **In two kept windows of the green scarab** two merges with one restoration differ only near where
  the merges do, to the bit. MEASURED, part 4.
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
`scripts/bench/recipe.py`. Such a recipe runs as before. The one in the repository, of the black
jewel beetle, passes with this stack's identity put in (MEASURED). The desktop hands no `--recipe`
to the engine (VERIFIED), so nothing changes there. The one that no longer runs: a format 0 recipe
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
wasted, and a timing would begin there. `.made.toml` gets `restoration_sha256`.

**In a kept window**: `strehl window --finish --set STREHL_RESTORE_FROM=<file>`, and
`finish(w, {'STREHL_RESTORE_FROM': file})`. `arms` keeps an arm under the hash of that file.

**Refused in words, before a shot is read:** the file is gone, torn, or holds no restoration; it is
of another stack; `STREHL_OPTICAL_RESTORE=off` stands beside it; a switch that acts in the design
stands beside it (14 of them, `DESIGNS` in `optical-restore.rs`; `--detail` too, unless it is the
default); the render would not restore at all. In a window: beside `--alone`, or without `--finish`.
A file of an older build does not name its stack: it is taken, and the log says so.

**What asks for it becomes an error.** A stack whose depth or halves cannot be measured is written
unrestored today. With this switch that is an error (VERIFIED).

## 3. Off, and its own given back

    python -B off.py <main's exe> <this branch's exe> <kept stack>

A drawn stack of 24 planes, four shots each, 2816 by 2560 px: large enough for the restoration to be
measured. Main's program is `5ab563decc18`; no line of the engine lies between it and the commit
that this branch left. MEASURED, the same on the processor and on the card:

| | The master | The photograph |
| --- | --- | --- |
| off, against main | the same bytes | the same samples; the file names its build |
| given its own restoration back | the same bytes | the same samples |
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
| the two of `restore-from.rs`: another stack's file, the desktop's unfinished name | not shown |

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

The largest kernel reaches 11 px. The rest of the 104 is the glint layer and the colour's smoothing,
which reach 80 px with the restoration left out. Beyond 71 px nothing is over a millionth of white.

**On the real pair one restoration hardly brings the two nearer.** Lit px whose merges part by 10
steps or less within 12 px: 99 % of them lie within 0.00071 with one restoration, and within 0.00075
between the two whole masters, each with its own. On scarab-2 0.00047 and 0.00048. So the merges
themselves make most of the difference.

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

    set BENCH_LOCKS=C:\strehl-scratch\impl\locks
    python -B whole-one-restoration.py --program <this branch's exe> --dry
    python -B whole-one-restoration.py --program <this branch's exe>

It renders the green scarab as `qf-scarabglints/whole-on.py` did, with the cure's restoration, and
then asks that lane's first gate. `--ask MASTER` asks alone. Of the master that was refused it gives
0.000629, 0.000948 and 0.000663, the three figures of that record (MEASURED), and refuses it.
`--dry` exits 0. Whether the new master passes is UNVERIFIED: nobody has rendered it.

The program is `strehl-engine-recipe-0c56dfb35e9d.exe`, built from 650c5abac, in the lane's scratch
folder on G: under `bin`. Parts 1, 4 and 5 ran on a build before the commit; it differs in the register's
text alone. Part 3 was run again on this one, with the same answers.

## 7. The checks

- `cargo test --locked -p strehl-cli`: 902 pass, 45 are not asked, one fails. The one is the old doc test
  of `Command::Stack`, not of this branch. `byte-freeze` ran with no captures to render.
- `cargo clippy ... --all-targets --no-deps -- -D warnings`: 42 old errors, none on a line or in a file
  of this branch's own. `cargo fmt --check`: old lines only.
- `test-bench-p1.py` with this branch's program: 69 pass, none skipped. `test-bench-arms.py` 78 and
  `test-bench-finish.py` 15 pass, three of them skipped for want of a program. `test-shelf.py` passes.
- `check-defaults.py` stops on one old entry, `STREHL_RESTORE`; the new switch is declared there.

## Not shown, and gaps

- No timing and no peak memory. No whole render of a real stack.
- A stack's identity changes when it is compacted. Then the file is refused, and the refusal says
  which line to write into it.
- `render.fold` knows a render by a switch's words. A path stays the same when its file changes. The
  script here names its copy by the hash. `render.py` belongs to another lane.
- `fold` and `finish` have no "what differs, and how far from where the merges do". `proof.py` does
  it.
- No call takes a cut of a master through a kept finish. `finished-crops.py` does it by hand.
- No call holds a whole master against a window's own fold. `--ask` does it.
- An older program ignores a switch that it does not know, in silence. The script looks for the name
  in the program's bytes.
