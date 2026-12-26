# The seven guards, attacked

`python scripts/bench guards` names seven things that nobody can take back. This lane tried to do each
of them by accident: as a caller who is careless, in a hurry, or wrong. Everything that was attacked was
made for it: shots of a few bytes, small drawn masters, a library of one file, a made-up engine of a few
lines. No capture of anybody, no settings and no kept window of another lane was touched.

All checks here are author-run. Nobody else has read the mends yet.

## What came out

| | The promise | What was tried | Before | Now |
| --- | --- | --- | --- | --- |
| 1 | Shots are read, never written | A store, a sheet, a page, a picture, a shelf and a lane's folder inside a capture, by nine spellings of its path; switches that name a shot as the file to write; a photograph's name that climbs | **not held** | held |
| 2 | Nothing leaves the house unasked | Words on a page with a path, a day or an address in other signs; an offer that fails half way | **partly** | held for what is listed below |
| 3 | The rig is not moved | Every program that the bench starts was listed, and every way to a network looked for | held | held |
| 4 | No default of everybody's is changed | Calls that might write into the repository | held | held |
| 5 | A stranger's code does not run unread | A folder laid on one's own shelf, unsigned or signed as one signs; a whole shelf from another PC | **not held** | held, with one gap |
| 6 | What a person made is not written over | Two programs at once, a program ended by force, a full disk, a name that another keeps, streams behind a colon, links | **not held** | held |
| 7 | The PC does not choke | A fill on a full disk; two fills at once | **not held** | the disk is looked at; memory and the lock are not |

MEASURED: of the 30 tests in `scripts/test-bench-guards.py`, 26 fail on the bench as it was
(`2b4da9a51`) and all pass now. The four that passed before are the rows "held", and two that check that
a mend breaks nothing.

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

The older suites with the engine, in parts, because a whole run was not wanted while others waited:

- `test-help.py`: the tests of the changed pages only. They pass.
- `test-bench-m1.py`: the four classes that need the engine pass, each in a process of its own under
  a limit of 2.5 GB. In one process under that limit two tests ran out of memory.
- `test-bench-finish.py`: passes, one test skipped.
- `test-bench-p1.py`: 47 of 48 pass. `test_a_lock_that_is_no_longer_ones_own_is_left_alone` does
  not: it gives another program three seconds to start and take the lock, and the PC was at full
  load. Run alone it failed 5 times of 10 here and once of 7 on the old bench. So the start itself
  was timed, 12 times each, in turns: median 2.4 s here and 2.4 s before with `pace`, 3.4 s and 3.5
  s with `render`. This change does not slow it; the three seconds are too few on a busy PC. The
  code of the lock was not changed.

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

## What changes for a caller

- **A tool that lies on somebody's own shelf from before this change stops running** until its file
  is put again. The refusal says how. One test of `test-shelf.py` laid such a folder by hand and
  expected it to run: it now expects the refusal first. Everybody's shelf is as it was.
- **No page and no picture goes into a folder where a shot lies, and a kept name belongs to who
  signed it.** `test-bench-m1.py` did both: its pages have a folder of their own now, and its
  classes sign with one name.
- The made stack is written anew once, for its folder is named by a hash of `made.py`, and that file
  changed. Windows of the old one stay where they are.
- Beside `state.json` and `choice.json` lies an empty `.lock` file. It holds nothing and may be
  deleted.
- A program ended by force during an export leaves a folder `.part-...` beside the place.

## What is still open

- **ARGUED, not tried.** That the engine writes to the file which a switch of hole 2 names was read in
  its source; the test shows that it was started with that name. The network road to the same folder
  (`\\localhost\c$\...`) is met in the code and has no test: it needs a share. That the real library is
  refused was tested by its name in the list, never by a write.
- **Guard 5 has a gap.** Whoever puts a stranger's file has it run at once, for `put` runs what it
  takes; its page says so. Nothing can tell whether he read it. Nor does the code of a tool that runs
  meet any wall: it may do what its caller may.
- **Guard 7 rests on words for memory and the card.** `window` takes no lock and looks at no memory. Its
  page says so and names `render.held`. A fill on a PC with 10 GB free would begin.
- **Guard 2.** A name of a person or a place in plain words is known only from `private.txt`. A day such
  as "24.12.26", or one with "24th", still passes: another lane has the days.
- **Guard 4.** `scripts/shelf.py --read` takes any name for the reader. Only the review of a commit
  holds that.
- `Row.read` writes an answer into the history beside the settings file that `stacks.json` names. If
  that is the person's own file and no copy, the history grows there. The page asks for a copy; nothing
  checks it.
