# Review of step P2, part b: the second round, and part g

Lane `tb-review-p2b`. Read: what changed from `af77706a0` to the author's head `7447f2d36`. Labels:
MEASURED, VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED. The reviewer changed none of the
author's code. All pictures and masters are made ones. Nothing was timed and nothing real was rendered.

## Verdict

1. **Fit to merge behind its setting: yes.** With the setting off this build gave the same settings,
   files, exports and snapshot names as the build before part b, byte for byte. Nothing below blocks
   it.
2. **Fit to be switched on for one real photograph that has a copy: yes, for editing it**, by the
   person and by agents together. **Not yet for taking a merge back.** Two things must be true before
   that:
   - no agent can write a step of the kind `merge` except by `merged_again` (M1, M2);
   - with `master.tiff` in the folder, taking a merge back shows the old linear master, or says that it
     cannot (M3).

   Until then the trial keeps two rules: nobody takes a merge back, and no agent calls
   `record(kind='merge')`. A photograph that is merged again during the trial may be told so. That
   works.

## Findings, in order of weight

The probes are `review/window-probes-2.rs` (g1 to g14, in the window), `review/files-2.py` (the small
program alone) and `review/desk.py` (running desktops). What they printed is in `review/results-2.txt`.

### M1. An agent can put another picture under a photograph's name (MEASURED, g3)

`merged_again` asks for the record of the render, and that check holds. But the older call `record`
takes any kind except `settings`, so `merge` too, with any words in it. The probe wrote one as an
agent. It named another picture of the same size in the folder. No record named that picture. The open
window went over to it by itself and showed `another-beetle.tiff`. `files-2.py` does the same through
`strehl-history`. Exports are then refused, since such a step counts as "not declared".

**The mend:** `History::other` refuses the kind `merge` as it refuses `settings`.

### M2. The same call undoes the undo of a merge (MEASURED, g13)

A merge was taken back, and the old master was shown. Then an agent recorded a step of the kind `merge`
in plain words (`{"tried": "a merge at another place"}`). `master()` then said that the photograph's
own file is the right one: the picture of the merge that is off. This one can happen by an honest
mistake, since the word is an obvious one to choose. The mend of M1 cures it.

### M3. In a folder as a render leaves it, taking a merge back shows another kind of picture (MEASURED)

A render leaves the photograph (`result.tiff`, 16 bits, with its tone in it) and `master.tiff`
(linear). The window develops `master.tiff`. When a merge is taken back, the old *photograph* is found,
not the old `master.tiff`, though both were kept in the probe. The settings are then laid on a picture
that already has its tone (g2: `SceneLinear` before, `DisplayReferred` after).

In a running desktop (`desk.py masters`) the export after the undo was not the export from before the
merge: the largest difference was 2,583 of 65,535, the mean 1,965. The settings were the same, and the
window said only "the picture is the master of an earlier merge, result-before.tiff". An agent may
export it. The README names the fact under "Known", but not that the picture is another one. The
desktop's own renders have this layout, so on a real photograph it is the usual case. All tests of part
g use a folder without `master.tiff`.

**The mend:** where the window reads `master.tiff`, the step names that file too and the undo looks for
it. Smaller: treat the old master as gone when `master.tiff` lies there and no old one is found.

### M4. Back on the second of three masters, nobody can export (MEASURED, g1)

Three masters, none with a mark, each with its own record kept beside it. The third merge is taken
back. Every export is refused, the person's too: "which is marked not declared in its history". An
empty list of marks is written down as "not declared", and the export asks for an empty list. The first
master works, since no step made it, and that is the case that the author's tests have. It also holds
for each merge that the person confirms by the button without a record (DERIVED from the same lines).
It fails safe.

**The mend:** the step keeps whether a record was there and said "no mark".

### M5. An edit that waited 20 seconds in vain is gone, not kept (MEASURED, g7, g12, g14)

Another program held the lock for 23 s. The person moved a slider and went to another photograph. The
edit was refused after 20 s, the older state was saved, and that counted as saved. Nothing was kept for
later. The message on the next photograph ends "Nothing was written; try again", and there is nothing
left to try with. If the person stays, the slider goes back with the same words. The README says that
the window "keeps the edits as after any save that failed". That holds when the *settings file* cannot
be written (the author's test), not here. It needs a lock of 20 s, and a dead program holds none
(ARGUED).

**The mend:** when a step was refused before the leaving, keep what the window showed as recovered
edits.

### M6. An agent is told "Nothing was changed", and it was (MEASURED, g11)

An agent's command waits, and the person goes to another photograph. The agent hears at once "Nothing
was changed: the photograph was left". The step is written all the same a moment later. **The mend:**
"The photograph was left; the step may still be written. Look again".

### M7. A command can be done twice after "busy" (MEASURED, g5)

After 10 s the agent hears "The history file is busy, and this still waits for it. Take a fresh
snapshot to see what came of it". It looks, sees no change, and nothing in the snapshot says that a
command is on its way. It sends `undo` again. When the lock comes free, both are done: two steps back,
one was meant. Settings sent twice do no harm. It needs a lock of more than 10 s. **The mend:** a word
in the snapshot.

### M8. While an export waits, a look waits too (MEASURED, g9)

A hand held a slider, an export waited, and a `snapshot` was answered after 9.6 s, with the export.
`docs/desktop-control.md` says "until then only commands that read are answered", and the README says
that an export "waits in the same way". It is right for commands (0.67 s at worst with the lock held
for 6 s) and not for exports. No frame waits.

### M9. Small ones

- `scripts/bench/render.py` writes a record for `master.tiff` alone, not for the picture beside it. So
  after a render by the bench's own driver `merged_again` is refused, and only the person can say it.
  The help says "a render by a recipe", which is right and easy to miss (VERIFIED by reading).
- "The same picture" is judged by 16 pieces and the length, not by all its bytes. Two uncompressed
  files that differ in 900 bytes between those pieces count as one (MEASURED, `files-2.py`). Strehl's
  own TIFFs are compressed, where a change moves nearly everything after it (ARGUED). A help sentence
  that says "by what is in them" is slightly too strong.
- `scripts/bench` with the words "I merged the photograph again and the history is refused" names
  `fold`, `stack` and `renders`, not `merged_again`. The refusal itself names it, and so does the
  module's text.
- In `capture-client.rs` the new test stands between another test and its comment.

## The nine questions

1. **B1.** The wait is now in a thread of the photograph's own. The window shows what stood before, and
   the step comes when it is on disk. Order was kept, also with a bench at work on the same file (60
   steps of two agents and 8 commands of a third: numbers whole, no false step, `desk.py two`). Lost:
   M5. Done twice: M7. The test's failing input is real: the first review measured 2,012 to 2,015 ms on
   the window's thread for one command with the lock held, on the old code. The old code was not built
   again (DERIVED).
2. **B2.** MEASURED, own random histories of three hands with undos, kept versions and saves, cut after
   each line. The program of format 1 refused 42 of 46 by name and read 4 rightly; it was wrong in none
   and changed no file. The four are those with one step, as the author says of his two. The new
   program made no false step in 86 looks. It reads the author's file of format 1 as before
   (`test-history-file.py`, 8 passed with both programs). Of six kinds of damage in a line with `pins`
   all six were noticed. 400 turns of three hands, each saved, gave 458 lines and 108 KB, growing
   evenly; before the change 800 gave 3,438 KB.
3. **B4.** The author's case passes. Own case (g6): an agent's command under way, one edit made and a
   second under the hand when the damage is met. The agent is told, both edits stay, two undos and two
   redos go as they should, and the damaged file is untouched.
4. **The smoothness script.** Sound now. Made numbers through its own code (`gate-2.py`): two late
   frames of 200 ms per drag are a regression, so is one in one drag of six. Equal builds pass 300 of
   300 times when a drag wanders by 0.5 ms. At 2 ms of wander 72 give no verdict and 18 of 300 are
   wrongly called a regression, so repeat a bad verdict once. One extra frame of 16 ms passes, by its
   limits.
5. **Part g.** By `merged_again` an agent cannot name a picture that the record does not name. By
   `record` it can (M1). The old master is found under any name. A wrong file of the same length under
   the old name is not taken, and the agent's export is then refused (g4). The closed hole: all three
   exports of the desktop ask, and the bench develops the file under the photograph's name, whose own
   record carries its marks on (VERIFIED). But see M4 for what it refuses too much. Every earlier step
   stands with a step switched off and with a limit; with a damaged line no merge step is made and the
   file is unchanged (g8).
6. **Setting off.** `desk.py off` with 20 commands, 7 of them new here: a region, a slider in it, the
   key in it, a version by name, the region taken away, two undos. All equal, byte for byte.
7. **Safety.** Under `cfg!(test)` neither reader of `LOCALAPPDATA` in the desktop reaches the real
   folder. The third only refuses a catalog that lies there. The new scripts set scratch folders for
   what they start, and the smoothness script refuses to start without one (VERIFIED). The stop covers
   the tests of `strehl-ui` alone, and its list of readers looks at the files directly in `src`, which
   is all there is today.
8. **Words.** The first screen has 45 lines, the most that is allowed. `test-help.py` ended 0, but 52
   of its 55 tests were skipped: they run the examples of the calls and ask for a built `strehl`. None
   of those calls changed in this round. Sentences that are not right: M5, M8, and M3 in
   `desktop-control.md` ("goes back to the master before").
9. **Owed.** None of the owed items speaks against the merge. **The trap for part c:** `record` takes
   any kind with any words. As soon as the window acts upon `layer`, the hole of M1 is there again for
   it. So a kind that the program acts upon needs its own door, with its own check, from the first day.
   And no export asks for the marks of a step that is not a merge, unless the person set a limit: a
   layer marked `drawn` would leave without its mark (VERIFIED).

## What was run

- `cargo build --locked --jobs 4 -p strehl-ui -p strehl-edit --bins`: ended 0, peak 8.3 GB.
- `cargo test --locked --jobs 4 -p strehl-ui --bins -- edit_history --nocapture --test-threads 1` with
  the probes put in: the author's 33 passed, 5 of the probes passed and 9 failed, each a finding above.
  Peak 9.2 GB. The two lines that put them in are taken out again.
- `test-history-file.py`, `test-history.py`, `test-check-history-smoothness.py`,
  `test-check-smoothness.py`, `test-help.py`: each ended 0.
- `files-2.py`, `gate-2.py`, `desk.py off lock older two`, `desk.py masters`.

## Not checked

- The whole suite of the desktop and of the model, clippy, and an optimised build. So the author's one
  frame of 53 ms stays open.
- A real merge, a real photograph, and any timing.
- The old code against the test of B1.
- `exercise.py` and `waits.py` were read, not run.
