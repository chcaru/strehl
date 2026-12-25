# Independent review: the desktop's stop for settings it cannot read

Reviewer lane `qf-review-settings-stop`, 2026-12-24. Reviewed head: bf754eaae.

## Verdict: FIT AFTER CHANGES

The four faults of the lane's record are stopped, and settings that read give the same bytes. The conclusion "no route
writes over or exports" does not hold. MEASURED: a photograph whose folder drops away for a moment while it opens is
still taken as one without settings. It is exported with first settings, and the next slider writes over the settings
file. No word is said. That is the fault this lane was made for, by another door. Two smaller faults also fail my lines.
None is new: the base does the same or worse (DERIVED from its source; I built no base). Each change is small.

## Pass lines, written before the lane's record, tests or diff were opened

- **P1, no write over.** No route writes the settings file or a side file whose present bytes on
  disk were not read by this desktop. One route that does so for a file that was unreadable before
  the write began: BLOCKS. A window between check and write that needs a second program inside a
  few milliseconds: CAN WAIT, if it is named and the old bytes are not lost for good.
- **P2, no picture.** No route writes a picture, version, bundle or preset from first settings while
  the photograph's settings file exists and cannot be read. One route that does: BLOCKS.
- **P3, no wrong refusal.** A new photograph, a path outside ASCII and settings that read must work
  as on the base. A refusal there: BLOCKS. A refusal for an empty file is right if there is a way out.
- **P4, Put aside.** It never deletes and never replaces an earlier file put aside, and the
  person can get the file back by hand from what the desktop says. Loss of a first by a second: BLOCKS.
- **P5, Read again.** After the lock is gone the settings, the undo list and the versions are those
  of a desktop that never met the fault, and the next edit is saved. If not: BLOCKS when work is
  lost, CAN WAIT when only the undo list differs and the record says so.
- **P6, same bytes.** With settings that read, one export format and the saved settings file are
  byte-identical on base and head. A difference: BLOCKS.
- **P7, steady tests.** The named export test does not fail more often on the head than on the
  base in like runs. A shared state between it and the new read: BLOCKS until explained.
- **P8, true words.** No sentence shown to the person is false in a case that can be reached.
  A false sentence about safety: BLOCKS. An unclear one: CAN WAIT.

Results: P1, P2 and P8 FAIL. P3 and P4 hold. P5 and P6 hold. P7 holds as far as I ran it (head only).

## Changes, most important first

1. **BLOCKS. "Not there" is believed too easily (P1, P2).** The loader reads the picture, makes its preview, and only
   then reads the settings (`edit-workspace.rs:568` to 586). `read_settings` answers "absent" for every NotFound. MEASURED:
   Windows' codes 3 (path), 15 (invalid drive), 53 and 67 (network path or name not found) are all NotFound. Test
   `hole_a_folder_away_for_a_moment_is_taken_as_none`: the folder was away between the two reads and came back. The
   desktop showed no notice, exported `one.png`, and wrote over the settings (contrast 20 became 0). I moved a folder; a
   real drive or share was not tried. How often it happens is UNVERIFIED; the time is that of making the preview.
   *Change:* believe "absent" only if the photograph itself is still there after the read. Else it is unread.
2. **BLOCKS, with 1. The save must know the file it goes over (P1).** The check asks "can it be read", not "is it the one
   I read". So a readable file that this window never read is written over: MEASURED after Put aside, when the person
   mends the file and puts it back (`hole_a_readable_file_this_window_never_read_is_written_over`). The moment between
   check and write is nearly the whole save. MEASURED: a newer Strehl's file, renamed into place while a save of about
   3.3 ms ran, was written over in 588 of 600 forced tries; 12 came after the save. Its bytes are gone, and the record
   does not name this. *Change:* give the settings file the basis its side files have (absent, or the hash read or
   written last), and compare again right before the rename. The earlier review of part 2a asked for this basis.
   A few microseconds stay open; the record should say so.
3. **BLOCKS by P2, small harm. "Save look..." is open.** MEASURED by pressing it: a look named by the person was written to
   the presets file with all values 0, while the notice said "Nothing is changed, saved or exported".
   *Change:* `refuse_unread_settings` at the head of `save_current_look` (`app-presets.rs:289`).
4. **BLOCKS by P8, one line. "Not saved" stays when all is saved.** MEASURED: lock at a save, leave the photograph, come
   back while it is locked, let go, press Read again. The changes return and are saved, but "Saving previous photo edits:
   not saved ... another program has it open ... choose Read again or Put aside" stays, also after the next save. The two
   links are gone. *Change:* `reopen` drops an old refusal, or `clear_save_error` knows this beginning too.
5. **CAN WAIT. A queued stack drops unreadable side files in silence.** For a photograph that is not open,
   `read_saved_edits` throws its warnings away. MEASURED with dots, Relief and key areas damaged: settings returned,
   nothing said. The new stack's settings then lack them; the old files stay. The base does it too (VERIFIED).
6. **CAN WAIT. A side file that stays behind comes back.** Put aside while Relief's file is held: the notice names it, but
   after one edit the next opening puts the old Relief 0.5 on the new settings (MEASURED). *Change:* move all or none.
7. **CAN WAIT. The words.** "Renames that file" is true of up to five files; the notice after it names one. A person who
   wants them back needs all names. An empty file says "damaged (EOF while parsing a value at line 1 column 0)"; say
   "it is empty", and put the parser's words last. The base case, a newer Strehl, is clear.
8. **CAN WAIT. A notice is hidden.** Develop drops every notice that holds "this photograph's settings file could not be
   read", also when no such photograph is open any more. So "It is stacked with the settings of when it was queued" is not
   shown in Develop if the editor held that photograph; the notice tray has it (DERIVED).
9. **CAN WAIT. The view bundle need not be refused.** It copies only its own listed files and no settings (VERIFIED,
   `session-bundle-export.rs`). A refusal there costs a person work and guards nothing.

## Every writing route, listed from the source before the lane's list was read

| Route | Where | State |
| --- | --- | --- |
| Autosave, photograph left, close, headless shutdown, kept edits written | `save_recipe_for` (four callers) | tested for an unreadable file; **OPEN** for changes 1 and 2 |
| Relief, plate, key areas, dots files | `save_recipe_checked`, after the check | read: own basis; nothing is written when the settings are refused |
| "Discard these dots" | `discard_held_spots` | read: hidden and refused while unread |
| Kept edits on disk, start-up, crash | `edit-recovery.rs` | read: own folder; put on only when asked, and not while unread |
| Export of one file, ticked files, Export again, archive, an agent's export | `start_tracked_export`, `start_export_batch`, `export_job` | tested; **OPEN** for change 1 |
| Save version, version before an export | `save_edit_version` | tested |
| Restore and carry a version | `restore_edit_version`, `carry_version` | tested by me, also from an opening: refused, no byte changed |
| Undo, redo | `EditorState::undo` | tested by me: nothing to undo |
| Look, XMP, adaptive, regions, measured ground, agent's edits | `replace`, `begin_edit` | tested or read: all end in the refusal |
| **Save look** | `save_current_look` | **OPEN**, change 3 |
| New stack, from any button | `stack_start_blocker` | tested by the lane |
| Queued stack; the queue's own file | `edits_of`, `read_saved_edits`; `activity-queue.rs` | tested for settings; change 5 for side files |
| Depth repair, start and end | `start_depth_repair`, `finish_depth_repair` | read: start is blocked; the end writes only new files, with the repair's own settings |
| View bundle | `start_view_bundle_export` | refused, needlessly (change 9) |
| Capture side, library, session import | | read: none writes a photograph's settings; deleting a render takes its folder, put-aside files too |
| An agent's preview reply | `agent_read_task` | read: shows first settings without saying so; the snapshot says it |

## The lane's claims

| Claim | Finding |
| --- | --- |
| 1. Tests; a locked file is not written over on the base | The 12 tests pass here (MEASURED); the base was not run. The rename to a file held with any sharing but "all" is refused, so the ARGUED part holds (MEASURED) |
| 2. Routes | Holds for those listed. Missing: changes 1, 2, 3 |
| 3. Same bytes, no new work | Holds. MEASURED again with the lane's two desktops: PNG, JPEG, TIFF, AVIF and settings identical. The diff has nothing per tile. One correction: at a close and when a photograph is left, the extra read runs on the window's thread |
| 4. Words | True in the four cases; see 3, 4 and 7 |
| 5. Not built | Agreed; none of it risks work |
| 6. Unsteady test | Not made unsteady by this change. The test sets no change to save, so the new read never runs in it (VERIFIED). MEASURED on the head: 150 of 150 alone, 24 of 24 in the group on all threads. One group run of 24 failed, in four queue tests that wait five seconds |
| 7. Scratch folders | Holds. VERIFIED: catalogue, capture settings, output, `LOCALAPPDATA` and cache are all named, and an empty capture file has no camera host, so nothing is connected |

## Does it refuse where it should not?

MEASURED. No settings file: works. Signs outside ASCII in folder and name: works, Put aside too. Zero bytes, spaces, 512
zero bytes: stopped, and Put aside leads on. A file without the right to read: stopped, Put aside works. A folder without
the right to write: stopped, Put aside refused with "Access is denied", so there is no way on inside Strehl; rare, and right.
Settings read but a side file does not: opens with a warning, as before.

**Put aside:** never deletes and never replaces (VERIFIED: a move without the replace flag; a taken name gives `-2`). A second
cannot lose a first. **Read again:** settings, versions and the next save are as before (MEASURED); the undo list is empty, as
at any opening. **Rule 56:** a build without the stop opens a photograph that was put aside as a new one. It looks for
exact names only, so it never touches the put-aside files (VERIFIED in this source; the installed build was not run).

## Owed before a package

1. Changes 1 to 4, each with its test; mine can be taken over.
2. A round trip with a copy of the installed build, scratch folders only: put aside in the new, edit in the old, reopen in the new.
3. The four cases on the release build; the desktop's whole test set; the smoothness measurement.
4. A warning: a build older than the stop still writes over a newer file. A roll-back brings the fault back.

Tests: [`review-tests.rs`](qf-settings-stop/review-tests.rs) (its head says how to run them; `hole_*` fail on bf754eaae). Debug
build in a copy of the tree. Two headless desktops, each closed when asked with exit 0. No timing is claimed: the 3.3 ms only
set the span of the tries.

## Second look, at bcd134cd6

Lines written before any run: **S1** a new case of a blocker (folder away at the second read only, drive letter gone;
readable file changed before the first slider, and between two saves) exports from first settings or writes over a file
unread: BLOCKS. **S2** a changed test of mine asks for less than before, with no other test for it: BLOCKS. **S3** the
window may ship as a stated limit only if no single Strehl can reach it, and nothing in the desktop writes that file by
itself; a loss nobody can see must be named. **S4** a side file written before a refusal: work lost for good BLOCKS;
put right by Read again or Undo, CAN WAIT. **S5** stuck with no way out inside or outside Strehl BLOCKS; a way out that
the words do not give, CAN WAIT.

**Verdict: one line still blocks, then fit to merge.** MEASURED with [`review-tests-2.rs`](qf-settings-stop/review-tests-2.rs)
unless marked. The lane's and my earlier tests pass 3 of 3, the 635 neighbours 2 of 2. I started no desktop.
- **BLOCKS (P8): "Retry saving" leaves a false line.** Press it while the file is locked, let go, move a slider: all is
  saved, and "Saving retained edits: not saved ..." stays. `clear_save_error` does not know this beginning. Add it.
- **a. My changed tests: no weakening.** The Relief test asks for more (every byte); the lane's own look test asks for the words.
- **b. New cases hold.** Drive letter gone while opening (5 of 5) and at a save; another readable file before the first slider and
  between two saves; a look; two photographs owed. A folder flapping 22,389 times in 6 s gave "none" twice in 89,000 reads:
  one export from first settings is the most that is left, for the save's compare then holds the file (DERIVED).
- **c. The window: fit to ship as a stated limit (S3).** Lost: 12, 12 and 18 of 600 forced tries. My first P1 is stricter: it lets
  a window wait only if the old bytes are not lost for good, and here they are. I judge by S3: a second writer must hit 2 to 3 %
  of one save, and a replace with a backup is one more step that can fail in every save (ARGUED). **Nobody is told of such a
  loss.** The other window is refused at its next edit, with its changes kept; closed without one, it says nothing. Record it.
- **d. A side file before a refusal: CAN WAIT.** Read again shows the other's settings with my Relief; Undo brings all of mine back.
  Not in the record: side files have no last compare. Another window's Relief that landed during my save was lost in 541 and
  537 of 600 forced tries; the base has this too (DERIVED). Compare again in `SideSave::apply`.
- **e. Not stuck for good: CAN WAIT.** Export works, a close keeps the changes, the first edit once it is free saves. No word says what to do.
- **CAN WAIT:** closing after Read again without Undo loses the refused changes; a Relief file "kept on disk as it is" may go aside unsaid.
- **Owed before a package, in order:** round trip with a copy of the installed build; the four cases on the release build; the whole
  desktop test set; smoothness; the side files' compare; the queue's silent side files; the words.

## Third look, at 106c6e378: FIT TO MERGE NOW
Read only, nothing run: all DERIVED from the source. **1. No wrong refusal found.** Each save plans on the file's bytes read
milliseconds before, one save at a time under one lock. Own file just written, never there, put aside, removed meanwhile: all pass.
A file locked at that moment is refused, as the rename was before; the words then say "changed", which is not so (CAN WAIT).
**2. Told and kept:** a "Saving edits" line that names the file, no notice with links; the edits stay in the window and for recovery.
**3. Half written:** old settings, my first side file, the other's second one. No Read again is offered unless the settings changed
too; leaving and returning puts all of mine back and saves it, over the other's file, as the words say. If the settings changed
too, that return stops at the "changed on disk" notice instead; the words do not say so (CAN WAIT). Nothing of mine is lost.
**4. Nothing else is in the diff** but `save_current_look` made visible in the app module, and tests; `review-tests-2.rs` is byte for byte.
