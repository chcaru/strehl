# Review of the sockets study: does a change without a build hold?

> **Independent review, 2026-12-24, lane `tb5-review-sockets`, of head `be3e850cd`.** Pass lines and three
> patches were committed before the study's note, patches and numbers were opened
> ([`pass-lines.md`](review-sockets/pass-lines.md)). Folds of two kept windows on one PC, no whole render,
> nothing timed. Scripts, bad patches and every number: [`review-sockets/`](review-sockets/).

## 1. The bar, for the telephone

| The owner's line | Verdict |
| --- | --- |
| 1. Nothing replaced costs nothing | **Holds for the bytes. Not shown for time.** By reading, nothing is asked inside a loop over places |
| 2. Faster than build and run | **Holds**, for functions of the merge's shader, by the study's clock (5 s against 319 s). I timed nothing |
| 3. A small file that can be kept | **Holds.** But the file alone does not say which engine text it replaced |
| 4. What does not fit is said | **Holds in part.** The study says what needs a build. It does not say when a patch did nothing |

**The arithmetic is right: a patch gives the bytes of a build. The danger is elsewhere: today a patch can be
named, recorded as "replaces ..." and never run, with no word about it.** Four such cases are measured
below. Mend this before anybody trusts such a picture. Of my nine pass lines A, B (bytes), D, G and H are met;
**C (no silent miss), E and F (every bad patch refused) and I (the count) are not.**

## 2. My three patches

Each is a change somebody could want: `slack` (the last clamp gives a 32nd of the range), `tame` (glints pull
less, the choice is sharper; two functions, a helper, a constant), `burt` (another kernel for the pyramid, one
helper that four kernels call). The same change was made by hand in the source, not by pasting the patch.

| | Values changed against today | Patch against release build |
| --- | --- | --- |
| Two windows, haze rule off and on, three patches | 23 to 79 % | **12 of 12 pairs equal**, 9 files each (MEASURED) |

**Card equals processor is lost with every patch that acts** (MEASURED through hashes: unpatched, both folds
agree; patched, the card's differs). The processor has a twin of all three functions, and nothing changes it: it
is then neither a check of the card nor a stand-in for it. The command rightly refuses `--on both` with a patch.

The study's own 24 pairs are weaker than they sound. For route A its "build" was the patch's own text
pasted at the same place, so equality was nearly given. Routes A, B and C share pictures, and two of the
three plane lists choose the same planes: **24 pairs are five different pictures, on one window** (VERIFIED).

## 3. The claims

| Claim | Verdict |
| --- | --- |
| 1. Nothing replaced: same bytes | **Holds.** The program before the sockets against the one with them: 9 files alike, two windows, card and processor (MEASURED, 4 of 4) |
| 1. No cost in time | **Not shown**, as the study says. Read: the card's path asks one stored value when the device is made and fills three words a dispatch for two kernels; the processor asks one stored value a level and plane and works out two small numbers for it even when nobody listens |
| 1. The program grows by 11 MB | **Holds, now by package** (MEASURED, linker's map): 10.5 MB found. The module's runtime 10.2: `cranelift` and its glue 7.2, readers of module text and bytes 1.9, `wasmtime` itself 1.0. The script 0.3. Route A: next to nothing |
| 2. Any function by name, same bytes | **Same bytes hold. "Any" is not shown.** I took each of the 48 kernels out in turn. A window runs **17; 21 with the haze rule** (MEASURED). The other 27, among them placing (`gather`, `assemble`, `mhc`), noise and all of the highlights and glints, compile and were never seen to act. The study's own "all 48 swapped" test cannot see them either |
| 3. The module's three refusals | **Hold** (MEASURED again: exit 1, no picture, the reason named). But **a module that never comes back from `room` hangs the program for good** (MEASURED: ended by me after 25 s): it is called before the clock starts. A script with one long text search hangs it too |
| 4. The quick build gives the same bytes | **Holds, 8 of 8** (MEASURED): the engine as it is, on card and processor, my `burt` on the card, and one change of the *processor's* arithmetic, two windows. The study had compared only changed shaders and hooks. Expected, too: the compiler may not reorder or fuse sums by itself (ARGUED). For the merge only; nothing else was compared |
| 5. `auto` folds without the patch | **Holds** (test MEASURED, whole render DERIVED): the card's own test refuses all three of my patches, so `auto` would fold without them. It passes a patch of placing, for it never looks there. This way has at least five brothers, section 4 |
| 6. The count | **My pass line was missed: 6 of 10 alike, 8 were needed.** Drawn by lot, sorted before reading. On the ring I was wrong, the switch existed; on the depth rule the study's own wording (a table in the text) covers it; on the written-out choice `--winner` already does it, so the study was too strict; on the coarser size's choice we differ. My lot also held changes broken on purpose. Read the 13 as "about a dozen" (ARGUED) |
| 7. The proposal | Section 6 |

**Licences** (VERIFIED in each package's own file): 61 packages new or newer, 48 of them new by name. 27 are
Apache-2.0 with the LLVM exception only, all of them the module's runtime; 6 are MIT only; the rest offer MIT
or Apache-2.0. Nothing copyleft, none without a licence. Versions of `libc`, `rustix`, `syn` and `bumpalo`,
which today's program uses, moved as well. **Route A needs none of the 61.**

## 4. What goes wrong in silence, most dangerous first

**On a whole render, once patches reach it** (DERIVED by reading; the prototype folds windows only):

1. **Yesterday's patch, today's name.** Rule 52's key is the program's hash, and a patch does not change it.
   The colour preview folds with the same patched shader. What it measures is kept under program,
   arguments, switches and files (`member-plan.rs`, `refinement_key_of`). The argument would be the patch's
   *file name*, never its text. Edit the file, render again: the old text's measurement is used. The engine
   already folds that preview without the haze rule for this very reason.
2. **Other photographs are touched.** The restoration's lens fit goes to a store without any build key, for any
   stack of the same lens (`optical-cutoffs.rs`). A recipe holds it back for switches, not for patches.
3. **Half a picture patched.** A region repair folds its regions on the processor always
   (`region-repair.rs`), and lays them into the patched picture.
4. **The processor takes over:** the self-test under `auto`; too little memory on the card; a second lost card,
   where the log says "identical pixels"; `STREHL_GPU_FOLD=off`; depth-guided fusion. So a slow patch
   that loses the card twice ends in an ordinary picture, exit code 0.
5. **The card folds, but not this function.** With frames prepared on the processor, placing and noise are not
   the shader's; with `STREHL_DEVICE_FINISH=off` or a repair, neither are the last clamp and the finish.
6. **The plane's number is 0 for every plane.** Only the window sets it. The study's own patch would then
   judge a whole stack as if it were plane 0.

**Today, on a window** (all MEASURED, all exit 0, all recorded as "replaces ..."):

7. A placing kernel; the haze rule's gain with that rule off; the last clamp under `--without clamp`; a module's
   vote under `--without pooled`: **the unpatched picture, bit for bit.**
8. **One name right, one mistyped** (`select_wieght`): the right half is applied, the other is dropped into the text
   as a new function that nobody calls. No word. The same function written twice: the first is used.
9. A kernel with a smaller group size leaves part of the places untouched. The plane's number, read in any kernel
   but `level` and `hull`, is 0.
10. The log says "bit-identical to the CPU fold" with a patch in.

**Refused loudly, as they should be** (MEASURED, exit 1, no picture): no such name, no WGSL, a wrong type, another
signature, a constant given twice, a kernel without the line above it, a patch of constants only. But the line
number is that of the joined text (line 100 for line 2 of the file), and a wrong type gives no line at all.

**Rule 52 on a window:** one folder, one file name, its text swapped from fold to fold: each equals that of an empty
folder (MEASURED, 7 of 7). By reading: a patched run never writes the kept kernels, and the self-test's verdict
is keyed on the patched words. A kept window's key and every other cache know the program only.

## 5. The mark, and safety

**The mark.** The prototype writes the patch's file name, SHA-256 and replaced names into `fold.json`, so P and
Q can be told apart there (VERIFIED). It does not keep the patch's text or the hash of the text replaced, and
`build` names the unchanged program. In the recipe the patch belongs under `[engine]` as
`patch = { file, sha256, replaces, over }`, `over` being the hash of the engine's own text. Today's program stops
at a key it does not know, which is what is wanted (VERIFIED on main). In the made record it needs a row
of its own with the mark *changed engine*, because `program_sha256` would say "ordinary".

**Reach.** A shader patch has no way to a file or the network. It is still more than "only arithmetic":

- *Past a buffer's end.* The engine asks its shader library for no bounds checks (VERIFIED). The driver's own guard
  let a far read and write pass without harm (MEASURED on this card, one try).
- *Past the end of a small array of the function's own, or a buffer the engine never bound* (`@binding(13)`,
  just what somebody would write who wants "an array of my own"): **both are let through to the card**
  (MEASURED up to the card; I did not fold them). Vulkan promises nothing there. The library's ordinary door,
  which checks both, is passed by.
- *An endless loop* is let through too. Not folded: a watchdog that ends my process does not bound it, and the
  owner's programs were on that card. By Microsoft's pages Windows resets a card that does not answer for 2 s,
  and **stops the whole PC at the sixth such hang within a minute**; a reset of one engine is not counted
  ([1](https://learn.microsoft.com/en-us/windows-hardware/drivers/display/timeout-detection-and-recovery),
  [2](https://learn.microsoft.com/en-us/windows-hardware/drivers/display/tdr-registry-keys)). An agent that tries
  again by itself must be stopped after the first loss. The card's other users can be harmed, too (ARGUED).

## 6. The proposal for step S3

**Right:** shader functions by name first; leave out the library and the script; the module later; the quick
build for looks. **I would put the array kept from plane to plane second**, and these first:

1. **One identity:** the program's hash and the patch's text, joined in the one function that every cache,
   window and record asks (`build_identity`). This closes 1.
2. **A patch acts or the run stops.** No processor instead of the card, no repair, no lens fit stored. Count
   the calls of each touched kernel; none at the end is an error. This closes 2 to 5 and 7.
3. **A function of the patch that neither replaces nor is called is an error.** So is one
   written twice. This closes 8. For 6 and 9, every kernel gets the true plane number.
4. **The library's own checks for a patched text:** indices held inside, only the engine's buffers, the engine's
   group size. One lost card ends the trial.
5. **For an agent without help:** a list of the names, with what each kernel is given in `p` and whether this fold
   runs it; one example that works; errors with the line of *its* file. Today `--text-of` answers only
   somebody who knows the name.

An array handed in can come with these. One kept from plane to plane needs a rule for the two half-stacks
and the chunks first: they fold apart and are joined, and a patch cannot see that (ARGUED).

Rule 51's timing: the programs before and after, two whole stacks, both passes, card and processor, peak memory.

## 7. What I could not judge

- Any whole render, so none of points 1 to 6 was seen to happen. Any card but one. Any time.
- The 27 kernels that a window never runs; the quick build outside the merge (decoding, alignment, export).
- During the review another lane tidied away the shared store of kept windows. I went on with links to the same
  samples; the unpatched folds gave the study's hashes again, `b67bca70` and `4cf6c546`.
