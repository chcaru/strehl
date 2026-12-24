# Third reading of the recipe prototype (`ca8fe7128`, then `2a0338b93`)

**Verdict: the branch is fit to merge as step S2, but no longer by a plain merge.** Main has moved: it now holds the
bench's window. Two things belong in the merge itself (VERIFIED by a trial merge in memory with main `7ebb6dfef`):

- `crates/strehl-cli/src/lib.rs` conflicts where the command line is read. Both sides stay.
- Main's new options `--keep-window` and `--window-store` are not in the register. DERIVED:
  `every_option_of_the_command_is_registered` fails, and a render that keeps a window counts as an odd one: marked by
  recipe, and its lens fit held back. Both are places, as `--out` is. Then the lane's named tests once more.

The engine is the same code in both commits. I built `ca8fe7128` (`0476c13c57fa`) for the trials below.

## (b) Is the register read on every render?

- **No file is read.** `switches.toml` is built into the program. VERIFIED. The lane's new sentence is right.
- DERIVED from the callers: without a recipe it is parsed once, when the restoration stores a lens fit or records a first
  value, so on four-shot stacks only. Never per frame. Else only where a record lies beside a master.
- New on every `stack` run: its own command line is read a second time and the options are kept.
- **Smallest change to do nothing new:** in `lib.rs` call `stack_options` only with `--recipe` or
  `--region-only-master`, and let `trials()` return nothing when no recipe is in force. The price: a render by hand
  with an odd setting stores its fit for others again, as on main before. I would not pay it.
- **It does not block under rule 51** (ARGUED: one short text, once, outside the fold). Nobody timed it.

## (c) The same bytes without a recipe, on the final program: OPEN

Not shown on any program after the first commit, and not now. The room for memory never reached the 38 GB asked for
(37.5 at best in twenty minutes), so no render was started. DERIVED: it holds. The branch changes no file of the
merge, the card or the decoder, and in the restoration only what is stored and said. Render the black jewel
beetle once with the **merged** program; expected master `c4ca359d1c43`.

## (a) The four changes, and the new commit

1. **Lens fit: closed.** VERIFIED; the lane's tests run again here. Odd values that the desktop does not offer still
   hold the fit back without a recipe. Main does not do that; it is wanted.
2. **Desktop export: closed by `2a0338b93`.** The four new lines stand before the edit is committed, a version saved
   or a job queued, and both callers (the control command and the file dialog) go through them. Only a
   preference is kept earlier: the chosen folder, by the dialog and by `export-ticked`. "Export again" starts with
   the same check as the batch. VERIFIED in the source and in the lane's log; I did not run this commit's desktop.
3. **`develop`: closed for a record beside the master** (MEASURED, seven cases, the green scarab's first record among them).
   **A way round, MEASURED:** the desktop also sees a record named `master.partial.tiff.made.toml` and then names
   `strehl develop master.tiff`. That command does not look there and writes a picture with no marks. A region repair
   made in the desktop leaves its record under that name. It needs a marked master inside a saved run: rare today, no
   blocker. One place mends it: `Carried::read` looks under the partial name too.
4. **Region repair: closed.** A region recipe that the recipe does not name stops the command (MEASURED). The
   kept record is held by tests only.

**The view bundle** is a picture export: it copies `photograph.tiff` and `master.tiff` of each view. But no master with
debts can be in one today. DERIVED: `session stack` takes no recipe and writes no record, and the copy is bound to
the hashes of its own render. No stop is needed for this merge. When sessions take a recipe, the same check on each view.

**A record without a debt that leaves no trace: outside the owner's rule.** The rule marks uncleared and untimed settings;
this recipe has none, and the desktop works that out again from switches and options, not from the record's word.
The real gap beside it: a master rendered by hand with an uncleared switch and **no** recipe has no record, so it is
exported unmarked. Main does that today. The shared driver writes marks for such renders; a bare command does not.

## (d) Owed

| Before | What |
| --- | --- |
| the merge is pushed | the conflict, the two options, the lane's named tests on the merged tree |
| a package | the render of (c); timings before and after with peak memory on both folds (rule 51); the whole desktop test set and the crate's other test programs; a real window closed after a refusal |
| the desktop sends `--recipe` | the record moved with the master (3 above); one region repair of a marked real master |
| a recipe is trusted on the processor's fold | one such render; the four-shot row of the freeze; the Cyphogastra; one real master developed |
| the format leaves 0 | the lane's seven proposals, first the two identities; files named by options known by hash; marks inside the picture |
| a switch becomes a default | its own debts; a recipe clears none. The scan widened (eleven ways past it, `STREHL_GPU_GATHER_LOG`); one register with `check-defaults.py`, which now also trips on the made-up `STREHL_NEW_IDEA` |
