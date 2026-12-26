# The seven guards, attacked

`python scripts/bench guards` names seven things that nobody can take back. This lane tried to do each
of them by accident: as a caller who is careless, in a hurry, or wrong. Everything that was attacked was
made for it: shots of a few bytes, small drawn masters, a library of one file, a made-up engine of a few
lines. No capture of anybody, no settings and no kept window of another lane was touched.

All checks here are author-run. Another agent read the first two rounds and attacked them anew: what
it found is the third table below.

## What came out

| | The promise | What was tried | Before | Now |
| --- | --- | --- | --- | --- |
| 1 | Shots are read, never written | A store, a sheet, a page, a picture, a shelf and a lane's folder inside a capture, by nine spellings of its path; switches that name a shot as the file to write; a photograph's name that climbs | **not held** | held |
| 2 | Nothing leaves the house unasked | Words on a page with a path, a day or an address in other signs; an offer that fails half way | **partly** | held for what is listed below |
| 3 | The rig is not moved | Every program that the bench starts was listed, and every way to a network looked for | held | held |
| 4 | No default of everybody's is changed | Calls that might write into the repository | held | held |
| 5 | A stranger's code does not run unread | A folder laid on one's own shelf, unsigned or signed as one signs; a whole shelf from another PC | **not held** | held, with one gap |
| 6 | What a person made is not written over | Two programs at once, a program ended by force, a full disk, a name that another keeps, streams behind a colon, links | **not held** | held |
| 7 | The PC does not choke | A fill on a full disk; two fills at once | **not held** | held for a fill: disk, memory and turn are looked at first |

MEASURED, first round: of 30 tests in `scripts/test-bench-guards.py`, 26 failed on the bench as it
was (`2b4da9a51`). The four that passed before are the rows "held", and two that check that a mend
breaks nothing. Second round, after main had brought `compose`, `layer` and the history's pages
(`e9fb5bd77`): 11 more tests, and 10 of them failed on the two merged as they were. Third round: 14
more tests and two that were made harder; all 16 failed on `f66d8c7e1`. Fourth round, the studies
that main had brought (`ca7fd5cb0`): eight more tests and three changed. Nine of the eleven failed on
the two merged as they were; one found no hole, and one only lists the new program. All 63 passed.
One more came after the merge, and failed on it (`01019d9c7`).

```
python scripts/test-bench-guards.py
```

Two questions of the brief, answered:

- **Could a call start the engine with the caller's real `LOCALAPPDATA`?** Yes, by two ways. `window`
  and `lost` laid `switches=` over the environment and took any name: `{'LOCALAPPDATA': ...}` won over
  the scratch folder. And the history's program was started with the caller's own environment.
- **Could a call write or delete outside `BENCH_STORE`?** Yes: see holes 1 to 5, and 17.

MEASURED with the real engine on the made stack: two fills, an export and the examples of thirteen
pages. Afterwards all 67 files of the shots had the same bytes and the same time of change, and the
caller's `LOCALAPPDATA` was empty. Both fills came back with one folder and each with its own place
in it. That two folders stay apart was shown with the made-up engine alone.

Second round, MEASURED the same way: `window` twice, `fold`, `why`, `finish`, `lost`, `peek`,
`stack`, `renders`, `offer`, `Row.read`, `compose` with `.write` and `.by_hand`. After each call the
67 files were as before. `layer` ran against the real history program without the engine, so what it
says of the black ground was not measured: a line, a layer in the settings, and an undo. On the two
merged as they were it was refused.

**The bench as it was (`2b4da9a51`) passed the same check** for `window`, `fold`, `why`, `finish`,
`lost`, `peek`, `stack`, `renders`, `offer` and `Row.read`: called in the ordinary way, with
`BENCH_STORE` elsewhere, it wrote nothing beside the shots. Hole 1 needed a caller who named a place
in the capture.

The older suites with the engine, first round, in parts, because a whole run was not wanted while
others waited:

- `test-help.py`: the tests of the changed pages only. They pass.
- `test-bench-m1.py`: the four classes that need the engine pass, each in a process of its own under
  a limit of 2.5 GB. In one process under that limit two tests ran out of memory.
- `test-bench-finish.py`: passes, one test skipped.
- `test-bench-p1.py`: 47 of 48 pass. `test_a_lock_that_is_no_longer_ones_own_is_left_alone` does
  not: it gives another program three seconds to start and take the lock, and the PC was at full
  load. Run alone it failed 5 times of 10 here and once of 7 on the old bench. So the start itself
  was timed, 12 times each, in turns: median 2.4 s here and 2.4 s before with `pace`, 3.4 s and 3.5
  s with `render`. This change does not slow it; the three seconds are too few on a busy PC. The
  code of the lock was not changed. Since the second round the test waits for the event, with 30
  seconds as the limit, and asserts that the first program still holds; the words are those of
  `impl/tb-practice`. It passed five times of five.

These runs found a fault of this lane, now mended: `Row.read` no longer said that a page of the
first form does not tell whether he painted.

## The holes, each with its test

The worst first. "Test" is the method in `scripts/test-bench-guards.py`, without `test_`.

| | The hole | The mend | Test |
| --- | --- | --- | --- |
| 1 | The bench wrote into a capture folder. Only `render.py` asked where it was; the other doors did not | One module, `closed.py`, is asked by all. It judges where a path leads: links, `..`, capitals and `\\?\` change nothing. It knows shots of other cameras too | `no_store_lies_in_a_capture`, `no_file_goes_into_a_capture`, `a_shot_of_any_camera_makes_a_capture` |
| 2 | A switch could name a shot, or any file, for the engine to write: `STREHL_WARPMAP`, `*_DUMP`, `*_REPORT` and the like. In `render.fold` too | Such a switch must name a new place outside every capture. `STREHL_WARPMAP` and `STREHL_CACHE_DIR` are refused, for the bench sets them | `no_switch_makes_the_engine_write_where_nobody_meant` |
| 3 | A picture's name with a path in it carried the views of a hunt out of the store, **over** a file that was there | The name loses its signs | `a_name_with_a_path_in_it_stays_in_its_folder` |
| 4 | The store was cleared by a loose pattern: `tmp/master-beetle.tiff`, and through a linked `pictures` folder any TIFF one level down, was deleted | Only names that the bench itself gives | `what_lies_in_the_store_and_is_not_the_benchs_stays` |
| 5 | A name in `stacks.json` was a folder unseen: `..`, a full path, `NUL`, or `Beetle` beside `beetle` | Refused, with what to change | `a_folder_that_is_named_as_no_folder`, `two_photographs_that_windows_holds_for_one` |
| 6 | An export looked for an old file, worked for minutes and then wrote: over what had come meanwhile. Ended by force, half a picture had the final name | The file is made in a folder beside its place and gets its name in one stroke, which never replaces | `a_file_that_came_meanwhile_is_not_written_over`, `half_a_file_never_has_the_name_of_a_whole_one`, `a_stopped_export_leaves_no_file_under_its_name` |
| 7 | The record beside a picture (`.made.toml`) was written over, or an old one seemed to speak of a new picture | As 6, and an old record is a refusal | `the_record_beside_a_picture_is_kept` |
| 8 | A tool ran unread if it lay on one's own shelf and its card had no author, or the author "own agent", which every agent has that names none | It runs if `put` or `use` laid it there on this PC: a small file `made-here` says so | `a_gift_does_not_run_before_somebody_read_it`, `ones_own_tool_still_runs` |
| 9 | Two programs that kept something for one photograph lost each other's pictures, masks and answers, or ended with an error | One writes at a time, and reads again before it does. Arrays that are kept get their name when they are whole | `two_at_once_lose_nothing` |
| 10 | A second author's `name=` took the place of the first one's picture or mask | Refused. One's own name goes on to the new one, as the page says | `a_kept_name_of_somebody_else_is_not_taken` |
| 11 | **Two fills at once shared one log, and the second call opened the first one's window.** It gave the wrong place without a word | A log for each fill; `last-fill.log` is the one that ended last | `two_fills_at_once_do_not_read_each_others_log` |
| 12 | The desktop's library and program folder were open to an export, and `render.py` lost sight of the real ones under a scratch `LOCALAPPDATA` | Closed, by the user's own folder as well as by the variable | `nothing_goes_into_the_library`, `the_real_places_are_closed_even_under_a_scratch_folder` |
| 13 | `final.tiff:more.tiff` wrote a hidden stream into a finished file | A colon in a name is refused | `nothing_is_written_behind_a_colon` |
| 14 | An offer or a request that failed at the end left its page, which could be sent; its answer would have belonged to nobody | The page goes with it | `a_question_that_fails_leaves_no_page` |
| 15 | Words on a page passed with `//server/share`, `%USERPROFILE%\`, `$HOME/`, wide letters, signs without a width, four-number addresses, telephone numbers with `+` | Read as a reader sees them, and refused | `what_words_tell_whatever_they_are_written_in` |
| 16 | A note cut short closed its place for ever; two programs that wrote the made stack at once: one died; a fill began on a full disk | An unreadable note counts as none; the second takes what the first made; the disk is looked at first | `a_note_cut_short_is_no_end`, `the_made_stack_written_twice_at_once`, `a_fill_looks_at_the_disk_first` |
| 17 | A recipe's `arguments` went to the engine as they stood: `--sensor-master`, `--window-store` and others name a file or folder to write | Refused: a recipe names no place to write | `a_recipe_names_no_place_to_write` |

The second round, on `compose`, `layer`, and what the first had left open:

| | The hole | The mend | Test |
| --- | --- | --- | --- |
| 18 | `compose` wrote its page, and the page for a hand, into a capture folder and into the desktop's library, and behind a colon | `_new` asks `closed.py` too. `develop(c, out=)` goes the same way | `no_page_goes_into_a_capture`, `no_page_goes_into_the_library_or_behind_a_colon` |
| 19 | **The first round and `layer` broke each other when they met.** The mend for hole 2 gave the history's program no switch at all, and a layer needs `STREHL_EDIT_HISTORY` | That one switch goes through, and no other | `a_layer_reaches_the_history_and_leaves_nothing` |
| 20 | With settings that lie in a capture, `layer`, `undo`, `keep` and an answer had the history written beside the shots | Refused before the program starts | `no_history_lies_in_a_capture` |
| 21 | An answer (`Row.read`, `asks`) went by itself into the history beside whatever settings `stacks.json` named, also a person's own | Only where the settings lie in `BENCH_STORE`. Else the answer stays in its offer, and the call says so | `an_answer_stays_out_of_a_persons_own_history` |
| 22 | On a disk without links a page got its name by a copy: ended half way, half a page had the final name | It gets its name in one stroke | `a_page_never_replaces_what_came_meanwhile` |
| 23 | A page called `nul` waited 20 seconds and failed; one without a name lay among the folders of the others | Such a name gets a code behind it | `a_page_whose_name_is_a_device` |
| 24 | `window` took no turn on the card and looked at no memory | It waits for both where `BENCH_LOCKS` names a lock folder. Without one it looks once at the memory, and refuses | `a_fill_waits_for_its_turn`, `a_fill_looks_at_the_memory_first` |
| 25 | `shelf.py --read` took any name for the reader, also "agent", and the author's own in capitals | Names of nobody are refused, and the author's own in any spelling | `a_reader_is_somebody` |

The third round, after another agent had read all of it. Numbers 26 to 38 are its findings; in 28 and
30 its finding was one place, and this lane then searched `scripts/bench` and `shelf` for the same
pattern, a look for a name and a plain write later:

| | The hole | The mend | Test |
| --- | --- | --- | --- |
| 26 | The list for hole 17 was typed by hand and lacked `--index-map`, `--n-eff-map` and `--confidence-map` | No list any more. The options are read where the engine defines them, in `crates/strehl-cli/src/lib.rs`. One that takes a path is refused, but for three that are only read; so is one that is not found there. A test fails when an option that takes words is added, until somebody has looked whether it names a file | `a_recipe_names_no_place_to_write`, `every_option_of_the_engine_that_writes_is_known` |
| 27 | With `BENCH_LOCKS`, a PC with less memory in all than was asked for waited for ever, and the line of who waits named no way out | Refused at once, in `window`, `look`, `develop` and `render.py`. The line of a waiting fill names `BENCH_NEED_GB`, and it comes too when the memory runs short later | `a_wait_that_could_never_end_is_refused`, `who_waits_for_memory_is_told_how_to_ask_for_less` |
| 28 | `recipe.start_from` wrote over a recipe that came after its look | It gets its name in one stroke. The same for the copy of `use(mine=True)`, the settings of `made with settings`, and the enlarged views, scores and sheets of a hunt | `a_recipe_that_came_meanwhile_is_not_written_over`, `changed_settings_of_the_made_photograph_stay`, `two_that_look_closer_at_one_hunt_keep_both` |
| 29 | `put` looked for a free name and made the folder later: of two programs one wrote over the other's tool | The folder is made at once, and the next number is taken where it is there | `a_tool_that_came_meanwhile_is_not_written_over` |
| 30 | Uses were lost: five programs wrote 40 and 13 were kept. So were names in `names.txt`, the marks of subjects, rows of `read.txt` and the notes of examples that ran | One writes at a time. No reader meets half a file | `no_use_is_lost` |
| 31 | A store was judged once, at its top. One that later became a link into a capture, or whose `photographs` is such a link, let notes in | A folder is known by where it leads, and every note, array and lock asks for its own folder | `a_store_that_becomes_a_link_later` |
| 32 | `BENCH_LOCKS` could name a capture, and tickets went there | It is judged as a store is | `no_ticket_goes_into_a_capture` |
| 33 | `made-here` told the PC and not the shelf: a folder copied from another agent's shelf on the same PC ran | The mark holds the folder's whole path | `a_tool_copied_from_another_shelf_of_this_pc_does_not_run` |
| 34 | `BENCH_NEED_GB` took 0, -5 and `nan`, and refused `12,5` in words that named no setting | A number above 0, or a refusal that names it | `a_number_of_gb_that_is_none` |
| 35 | A switch that nobody knows could name a file beside the caller, without a stroke in the name | Refused where such a file is there | `a_switch_that_nobody_knows_names_a_file_that_is_there` |
| 36 | Six kinds of path and machine number passed on a page | Refused | `what_words_tell_whatever_they_are_written_in` |
| 37 | `BENCH_SHELF` could name the shelf of the repository, and `put` wrote there | Refused | `nobodys_own_shelf_is_everybodys` |
| 38 | The page of `stack` did not say that the cut, the turn, the scale and the master have no owner | It says so. Nothing else changed | none |

The fourth round, on `studies`. Its own review had shown that an `--out` in a capture or in the library
is refused (its B5), and what runs only after a person's word; that was not done again. New here is
every other road to a capture: links, `..`, the long form, other letters, and `BENCH_STORE` itself. All
held
(`no_study_is_made_in_a_capture`). These did not:

| | The hole | The mend | Test |
| --- | --- | --- | --- |
| 39 | A study's program that somebody started by hand, without `studies.py`, wrote into a capture and into the library | `kit.given` in `studies/kit.py` asks `closed.py` as well. `kit.py` is signed anew in `own.txt` | `a_study_from_the_command_line_or_by_hand` |
| 40 | Of four runs at once without `--out`, all took one folder and one was made | A run makes its folder its own before it writes. The others take the next number, or are refused where `--out` names one | `two_runs_of_a_study_do_not_share_a_folder` |
| 41 | A run that was stopped half way left its program at work and a copy of it in the folder | The program is ended and the copy goes | `a_study_that_is_stopped_leaves_no_program` |
| 42 | `--trust` wrote into a store, and `--ran` into a study's card, inside a capture | Refused | `a_study_and_its_word_and_its_row_stay_out_of_a_capture` |
| 43 | Of six rows written at once by `--ran`, one stayed. `--own` had the same pattern | One writer at a time, with the lock in the folder for temporary files: beside the card it would be part of the study | `no_row_of_a_study_is_lost` |
| 44 | A link inside a study's folder was followed, and all behind it was read into memory, before any word was asked: a real capture would have filled the PC | More than 20 MB beside the page and the preview is no study, and is refused by size | `a_study_that_links_to_a_large_folder_is_not_read` |
| 45 | An `--out` below a file, or named `nul`, ended in an error of Windows and not in a sentence. Nothing was written over | A refusal | `a_study_writes_over_nothing` |
| 46 | A study's program was given the caller's own `LOCALAPPDATA`. None reads it today | An empty one, as the engine gets | `two_runs_of_a_study_do_not_share_a_folder` |
| 47 | `BENCH_SHELF` could name `studies/` of the repository, as in 37 | Refused | `nobodys_own_shelf_is_everybodys` |

After the merge one more, found by the same reader:

| | The hole | The mend | Test |
| --- | --- | --- | --- |
| 48 | An empty folder of the caller, named as `--out`, was removed when the photograph lacked something | A run removes only a folder that it made | `a_study_removes_no_folder_that_it_did_not_make` |

`two_at_one_page_lose_nothing` passed before too: six programs on one page kept all their panes and
hands.

`layer` and `keep` still write beside a person's own settings when a caller asks for just that: it
is what they are for, and the desktop shows it as a step that can be taken back.

## What changes for a caller

- **A tool that lies on somebody's own shelf from before this change stops running** until its file
  is put again. The refusal says how. One test of `test-shelf.py` laid such a folder by hand and
  expected it to run: it now expects the refusal first. Everybody's shelf is as it was.
- **No page and no picture goes into a folder where a shot lies, and a kept name belongs to who
  signed it.** `test-bench-m1.py` did both: its pages have a folder of their own now, and its
  classes sign with one name.
- `window` waits for its turn where `BENCH_LOCKS` is set. **Whoever holds the lock by hand must take
  that name away for the call, or it waits for him for ever.** `with render.held(...)` round it is
  still right.
- Without a lock folder a fill of 1 GB of shots or more is refused under 27 GB of free memory.
  `BENCH_NEED_GB` names another figure.
- An answer reaches the history only for settings in `BENCH_STORE`.
- **A shelf that is moved or copied stops running**, for its marks tell where it lay. Put each file
  again.
- A recipe is refused if its `arguments` hold an option that this checkout's engine does not define.
  In a checkout without `crates/strehl-cli/src/lib.rs` every recipe with an option is refused, and the
  refusal names the file and how to bring it in. An empty list never lets an option through.
- A folder with more than 20 MB beside its page and preview is no study.
- The made stack is written anew once, for its folder is named by a hash of `made.py`, and that file
  changed. Windows of the old one stay where they are.
- Beside `state.json`, `choice.json` and the lists of one's own shelf lies an empty `.lock` file. It
  holds nothing and may be deleted.
- A program ended by force during an export leaves a folder `.part-...` beside the place.

## What is still open

- **Hole 2 was a true loss.** MEASURED by the agent who read this
  ([its record](reviews/review-tb-guards.md)): the engine, started by hand past the bench with
  `STREHL_CONFIDENCE_MAP` naming a made file of 18 bytes, wrote a TIFF of 625,198 bytes over it.
  The test here shows only that the bench no longer starts it so.
- **Tested by name alone.** That the real library is refused was tested by its name in the list, never
  by a write. The network road to a capture
  (`\\localhost\g$\...`), a drive made by `subst` and a trailing dot or blank were tried by the agent
  who read this, and refused; no test here holds them, for they need a share.
- **Guard 5 has a gap.** Whoever puts a stranger's file has it run at once, for `put` runs what it
  takes; its page says so. Nothing can tell whether he read it. Nor does the code of a tool that
  runs meet any wall: it may do what its caller may.
- **Studies.** A program that its person trusts, and that does not use the kit, may write wherever its
  caller may. A study takes no turn with `BENCH_LOCKS`: it uses no graphics card, and is ended at 6 GB.
- **One's own tool with a stranger's text laid over it runs.** The mark holds the place and not the
  text, on purpose: one's own tool is changed where it lies, and `use(mine=True)` tells one to. A mark
  of the text would ask for a new `put` after each change. The page of `use` says it in one sentence.
- **On a PC with less than 27 GB in all, `render.py` names a way out that is none:** without
  `BENCH_LOCKS` it goes to a lock folder of its own and refuses again. For `develop` and `look` the
  sentence is true. The branch `impl/tb-practice` mends it.
- **Guard 7.** A fill that has begun is not ended when memory runs short, as `develop` ends its own.
  `fold` and `finish` take no turn by themselves; their pages say so. That a stack of under 1 GB
  needs no more than 2 GB is ARGUED from the made stack.
- **Guard 2.** A name of a person or a place in plain words is known only from `private.txt`. A day
  such as "24.12.26", "24 December" or one with "24th" still passes: another lane has the days. So
  does a telephone number without `+`, and an address with "at" and "dot" written out.
- **Two programs that run examples at once** (`python scripts/bench run`) share one folder for the
  shelf of the examples, and one may take it from the other. No shelf of a person is touched.
- **Guard 4 and 5.** Nobody can prove that a reader read. `--read` refuses names that name nobody;
  the rest is the review of the commit.
- **A second agent that runs `compose` under a page's name takes over the code's part of that
  page**, and panes that it does not name are switched off. What hands did stays. The page says "the
  same name opens the same page", so this was left as it is.
