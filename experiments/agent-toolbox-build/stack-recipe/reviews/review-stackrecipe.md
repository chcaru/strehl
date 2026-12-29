**MAY BE TAKEN, as closed code: `05636cbd3`; it is on main. The later change of its guard by another lane, `fd4a0055c`, MAY STAND, and both
mends asked there are made as written in `4997adae1` (the last section). The list "Owed before ONE real stack may be written" still stands.**

# Review of `tb-stackrecipe`, round one: the recipe that goes with a stack

Read by an agent that did not write it. Commit `24ebc151a`. Labels: MEASURED (a command was run),
VERIFIED (read in the code), DERIVED, ARGUED, UNVERIFIED. No capture folder, no library and no settings
folder was listed or opened. No desktop, receiver, host or true Strehl was started. All probes ran on
made stacks in scratch, with a stand-in for the Strehl.

Commands: `python -B probes.py`, `python -B probes3.py Q` (here), and the three test files named in
point 8. Logs: `probes.log` and `probes2.log` (tests 02, 03, 13 and 14 count from the second, whose
first forms were my own mistakes), `probes3.log`, `help.log`, `guards.log`.

## Verdict

**MAY MERGE, as code that stays closed.** By an honest call it lays down one folder, proves it first,
and names what changed. Nothing found here reaches a real capture by accident.

**NOT READY TO BE OPENED.** Nothing was found that would lose a shot. But the call writes into a
capture that is still being taken, never asks for room on the disk, and makes the desktop take an old
stack for the newest run. The list is at the end.

## 1. What the code does with `recipe/` in a stack

**Which commit.** VERIFIED: the installed program carries its own source. Its `crates` were compared
file by file with those of `d04dec131`: the same, line endings aside. The author's commit is right.
Places below are in that source.

| Action | Place | The recipe | The stack |
| --- | --- | --- | --- |
| Delete the shots | `library-delete.rs` 206-235, 473-556 | Stays, alone | Its folder stays. In the bin the shots lie one by one and no longer as one folder |
| Delete the renders | the same, 383-417 | Not touched | Not touched |
| Remove, merge, rename or move in the library | `catalog-removal.rs`, `workspace-history.rs` 649 | Not touched: only the catalog | The same |
| Compact | `compact-cmd.rs` 53-67, 130-151, 265 | Stays; can never be made again | Shots replaced for good; `compaction.json` added |
| Lossless archive: check, pack | `strehl-raw-codec/src/main.rs` 30-41, 78-107 | Stays | Not touched |
| Lossless archive: restore in place | the same, 58-77 | Stays; its shots are "others" | ARW and `.straw` side by side: `validate_raw_paths` then refuses the folder |
| Compressed photograph | `jobs.rs` 1206; `image_out.rs` 748 | Not carried | Not touched |
| Export of a bundle of views | `session-bundle-export.rs` 155-180 | Not carried | Not touched |
| Stack, align, look | `jobs.rs` 234; `lib.rs` 1759; `align_cmd.rs` 351 | Not seen | No harm |
| Stack everything | `session-discover.rs` 44-68 | Entered; no RAW, no stack | No harm. `guide/` holds RAWs and IS taken for a stack today |
| Import browser | `bracket-browser.rs` 957 | One more place | No harm |
| Receiver | `receiver.rs` 153-161, 419-450, 480-735 | Not touched | Writes only its own names |
| Host, after a delete | `transfer.rs` 937-985 | Not touched | Three journals come back into the left-over folder, at each connect |
| **Retake after the end** | `capture-workspace.rs` 4108-4135; `worker.rs` 4549 | Stays; goes stale, and is told | New shots come in |
| **Guide frames** | `capture-guide-frames.rs` 653-735 | Not touched | Adds `guide/`; deletes the survey's own folder |
| **Which run is the newest** | `capture-client.rs` 1990-2045 | It is the cause | **See below** |
| Delete a test shot or survey | `capture-own-run.rs` 129-139 | **LOST, whole** | Deleted, as meant. A `plan` is never deleted |

**What can lose a recipe.** Only the last row, and the call refuses every kind but `plan`. By hand:
deleting the folder. VERIFIED.

**What can harm a stack because a recipe is there: one thing, and the author missed it.** The desktop
orders the receiver's runs by the time of the stack's own folder (`last_activity`, 2010-2019).
MEASURED (07): laying a recipe sets that time to now. The record's line a, "all else in the stack keeps
its bytes and times", leaves out the folder itself, and its test does not look at it. DERIVED from the
code:

- `in_progress_run` looks at the newest run alone. A recipe laid into an old finished stack while a
  capture runs hides that capture, until its next shot arrives.
- A recipe laid into a stack that was broken off, with no `result.json`, makes that stack "being
  taken". If a capture runs just then, its name and subject can go to the old stack
  (`capture-station.rs` 1132-1152), and the proof and the planes shown are the old one's.
- The old stack jumps to the head of "Completed captures" and pushes another off that list of eight.
  Compaction is safe from this: it needs an estimate of the same folder.

No shot is lost by it: a delete still asks for `result.json`. The cure is small: give the folder its
old time back after the rename, and write while no capture runs.

**Also missed by the author:** retakes after the end, guide frames, restore in place, the bundle, and
that the library's own actions touch no disk. "Five kinds of name" is four; harmless. Thin deletion:
no such code was found at this commit.

## 2. The live trial

Right in its idea. **Not safe enough and not enough as written.** VERIFIED in the code:

- `LOCALAPPDATA` moves the settings, the catalog and the receiver's file. **It does not move the
  folder for renders:** `output-destination.rs` asks Windows for Pictures. Without `--output-dir` the
  trial writes into the owner's library.
- "Look in the running program that Settings shows no rig" comes too late. Look before the start: the
  scratch folder must hold no `capture.json`. An empty one names no host and none is asked.
- The desktop compacts only runs that its receiver has registered. A bare copy cannot be reached. Use
  `strehl-cli.exe compact <copy> --apply`.
- The program for the lossless archive is not in the installed folder. It must be built.
- With `guide/` in the copies, "five and not ten" is wrong from the start. Take a capture without it.
- A silent delete can still open a question of Windows (`FOF_WANTNUKEWARNING`), and leaves GBs in the
  owner's bin.

**What I would have the root run.** Copies of ONE small finished capture without `guide/`, under made
names, on G:. Every file with size, time and SHA-256, the folders' own times too. `LOCALAPPDATA`,
`APPDATA`, `TEMP`, `TMP`, `STREHL_CACHE_DIR` in scratch, looked at before the start. The desktop by
`strehl-control.py launch`, headless, with `--catalog`, `--output-dir` and `--capture-settings` in
scratch; "Start receiver" is never pressed. In this order:

1. One render of a copy without and with `recipe/`: the masters must have one hash. Not in the
   author's list, and it is the plainest proof of "no harm".
2. "Stack everything" over all copies. Control: a copy whose recipe holds a RAW gives one more.
3. Delete into the bin, and for good. The dialog must name one item that stays.
4. `compact --apply` by the command line. Then `run_recipe` must name every shot.
5. A receiver by `Strehl.exe --capture-receiver --config <scratch file>` on 127.0.0.1 and a free port,
   WITHOUT `--capture-settings`: then it sweeps no holds. Send the three journals and one shot again.
6. Two runs in that scratch receiver's list, one of them with no `result.json`. Lay a recipe into the
   older. The desktop must still show the right run as being taken. This fails today (DERIVED).

## 3. Writing outside its own folder

All MEASURED with `probes.py`; numbers are those of the tests.

| Try | Result |
| --- | --- |
| `..`, `a/b`, a drive, `con`, a blank or line end behind the name | Refused (theirs, and 14) |
| Name, datum or picture that ends in `.arw` or `.straw` | Refused (14, 02). The picture only by the search for private words, not by a rule of its own |
| `recipe` or `recipe/<name>` is a link; `recipe` is a file | Refused (theirs, 14) |
| A name that is there; a folder of somebody else | Refused (theirs) |
| **The stack itself is a junction** | **Goes through** (01), and writes where it leads |
| **A row makes or removes an empty folder in the stack, or sets a file's time** | **Goes through** (03), and the recipe is kept. Opening to write and `os.remove` are refused |
| **A recipe from elsewhere, sealed anew, with a reason: `--index-map <stack>/x`** | **The merge writes into the stack** (05). Arguments and switches are judged only where the seal differs (`withstack.py` 499) |
| **`make.py --out <another stack>/new`** | **Writes there** (04). It guards only the shots that it reads. `run_recipe(out=)` refuses the same |
| Ended by force while it copies | A `.part-` folder stays (17), as the record says. The next call works and leaves it |

The simplest cure for rows: `keep_recipe` compares the whole stack before and after, folders and times
too, and refuses to call it done where anything but `recipe/<name>` differs.

## 4. `OPEN = False`

MEASURED (06, 16). An argument: none. The variables `OPEN`, `BENCH_OPEN`, `STREHL_OPEN`: no effect.
But a change of the code is **not** the only road:

- **An empty file called `made.json` in the stack opens the door.** Its content is not read. This also
  holds for a stack in a folder with the name of the rig's captures. Somebody must first write that
  file into the capture, which the rules forbid.
- A script that sets `bench.withstack.OPEN = True`, as the tests do. Python cannot prevent that.
- `make.py --out`, and a row (point 3). Neither asks the door.

Wanted: read what `made.json` says, and while the door is shut refuse the rig's folder whatever lies in
it. When it opens: for one named stack first.

## 5. The floors

- **There is none.** MEASURED (09): with every disk made to say "1 GB free" the recipe was laid down,
  and the disk was asked 0 times.
- Size, MEASURED (15): a chosen picture of 100.8 MB gives a folder of 119.2 MB: the picture, a mask of
  16.8 MB, two proofs of 0.8 MB each, and about 30 KB for the rest. DERIVED: an unpacked 16-bit TIFF of
  60 million pixels is about 360 MB, a linear master about 720 MB.
- Is the picture needed inside? To tell whether another is the same: no. A fingerprint and one pixel in
  256 do that for the merges already. To have the picture when nothing runs any more: yes, and the plan
  says so. ARGUED: keep it inside, packed without loss, and say the size before it is written.

## 6. Going stale

MEASURED (10, 11, 12), one change at a time.

| Changed | Named | With `out=` |
| --- | --- | --- |
| A row, a switch, a program's text, the folder's `make.py`, placement, datum, proof, chosen picture, list of shots, a shot's bytes, `seal.json` gone | Yes, that one alone; for the list of shots also the two names | Refused without a reason |
| A package's version | Said on the screen, not in the list that comes back | Runs; the pixels decide |
| A newer Strehl on the PC | Plays no part | The kept picture |
| The kept Strehl gone or another | Yes (theirs) | Refused |
| **A shot packed as Strehl packs it** | **Wrong words:** "`made-0000.ARW` is gone", "`made-0000.ARW.straw` is new" | Refused |

- **The packed shot.** Strehl writes `x.ARW.straw`. `shots_changed` looks for `x.straw`, and so does the
  test. The good words, "nothing of it is lost: restore it", never come. It fails to the safe side.
- **Another picture can come in silence.** A row that reads a variable of the environment is kept, and
  nobody names the variable. With it set, all 10752 px differed. `run_recipe` raised nothing and printed
  nothing. Only `.same` and `made.json` say so. The same holds for a package or a driver that moves a
  pixel. The call should say it aloud, or refuse without `because=`.

## 7. Privacy

MEASURED (13): nothing in `BENCH_KEPT`, nothing in the record beside the pictures, nothing printed by a
good run. Three limits:

- `render.fold` leaves the name in `run.json`, `render.log` and `warpmap.txt` of `BENCH_HOME`. That is
  so today, and `BENCH_HOME` is never committed.
- When the Strehl fails, its last words are passed on, and they can hold the stack's path. The refusals
  and the returned folder do too. Such a line must not be pasted into a record.
- A folder named by one plain word is not searched for. MEASURED: a program's text with it was kept. The
  record says so. Wanted: a warning at that moment.

## 8. The tests

- `test-help.py`: a mend. MEASURED: without the stand-in the new pattern still finds the word `keep`, so
  the test can still fail. The old one tripped over `keep_recipe`.
- `test-bench-guards.py`: a true entry in a list that is meant to be extended by hand. VERIFIED: by the
  toolbox every such program gets a scratch `LOCALAPPDATA`. By `make.py` alone a merge does, and a row
  keeps the person's own.
- MEASURED: guards 64 of 64 pass. Help set passes, exit 0; 62 examples and cases were skipped for want
  of a built program. `test-bench-withstack.py` 22 pass, `Real` skipped. The two new examples ran.
- NOT RUN by me: `Real`, and the examples that merge. Their log was read and agrees with the record.
- The 23 planted faults cover the lines they name. None covers points 3, 4 or 5, or real packed names.

## 9. The pages and the rule

`keep_recipe`:
- "Nothing else in the stack": `what-this-is.txt` and the folder's time are left out. So is
  `known.json` in `BENCH_KEPT`.
- "Only a stack of made_stack() is taken": any with a file of that name.
- "As large as the chosen pictures and the data": true enough.
- To add: it needs room on the stack's disk; a compressed photograph does not carry the folder.

`run_recipe`:
- "Changes: nothing in the stack": not for a foreign recipe (05) or a row (03).
- "One new folder": with `because=` also a line in `known.json`.
- "When shots were packed smaller: it says so": in the wrong words, for a shot that was no `.straw`.
- "Tell me whether it is truly the same": only if printed.

The rule's draft is **not narrow enough**:
- "A check that a corpus is untouched compares all but `recipe`" makes every check blind to a recipe
  that was harmed. Better: "excuses one new `recipe/<name>`, and compares all that was there".
- "Every other write in a capture stays forbidden, to people and programs" is not true: the receiver,
  compaction and guide frames write there. Better: "to every lane, agent and script".
- To add: only into a finished capture, `plan` with `result.json`; while no capture runs and no program
  reads the stack; not under the disk's floor; the marker file named; the folder's time given back.
- Rule 14 is about how to count a corpus. A rule of its own is easier to find and to cite.

## 10. What is missing before a first real recipe

- A finished capture is not asked for. MEASURED (08), door opened in the test: a `plan` with no
  `result.json`, a stack with a half-arrived shot, and a manifest `{}` all pass. A manifest cut short
  ends in a Python error. An older manifest that names no kind is refused: say so on the page.
- A compressed photograph and an exported bundle do not carry the folder. After a delete it lies alone,
  and nothing in the library shows it.
- `BENCH_KEPT` has no backup. Without it every recipe is a picture and a text.
- Packages are named by version only; `tb-env` must keep the wheels.
- `render.listing` counts `recipe`: laying one while another job reads throws that job's render away.
- A real stack was never tried: size, memory and time are UNVERIFIED.

## What must hold before the call is opened

1. Only a finished capture: `plan`, `result.json`, nothing arriving; no capture running at all.
2. The folder's own time is given back, with a test.
3. The disk is asked before the proof and again before the copy: 12 GB stay free on D:, 100 GB on C:.
4. The whole stack is compared before and after; a stack that is a link is refused.
5. `made.json` is read, not only looked for. The first opening is for one named stack.
6. `run_recipe` judges arguments and switches always. `make.py` refuses `--out` in any capture.
7. Packed shots by their real names, `x.ARW.straw`. Another picture is said aloud.
8. The rule's words as in point 9.
9. The live trial as in point 2, all six steps, by the root.
10. `BENCH_KEPT` in a place with a backup.

## By hand

No call of the bench plants a fault or tries a door. 194 lines were written by hand (`probes.py` 167,
`probes3.py` 22, `ex.py` 5), against 37 places in them that use 3 calls of the bench (`keep_recipe`,
`run_recipe`, `made_stack`). From my first file in scratch to the first log that one command repeats:
about 8 minutes; the reading before it was not clocked.

One action was refused by a safety check: emptying the scratch folder `tmp` with a variable in its
path. It was not tried again. A few small leftovers of tests may lie there. The worktree is unchanged.

# Round two

Head `fa50b6ca9`, main merged in. The same labels and the same limits: made stacks in scratch, a
stand-in for the Strehl; no capture folder, library or settings folder listed or opened; no desktop,
receiver, host or true Strehl started. A "capture" below is a copy of the made stack with one byte of
one shot changed, a `plan` with its `result.json`, and old times: the door must take it for a stranger.

Commands: `python -B r2-probes.py`, `python -B r2-probes2.py`, `python -B r2-takeout.py mut`, `python
-B r2-mend.py`. Logs beside them, and `r2-withstack.log`, `r2-guards.log`, `r2-help.log`, `r2-env.log`.

## Verdict of round two

**NOT YET. Three small mends, some twelve lines.** Nearly all of round one is mended, and well. Asked in
the plain way, no call writes a capture. But the test that was set is "code that cannot write a real
capture, but by a change of that file's code", and two ordinary things pass it:

| | What | MEASURED | The mend, tried in a scratch copy: it holds |
| --- | --- | --- | --- |
| A | **A row that uses `shutil.copy2`.** On Windows this Python gives it to `CopyFile2`, which tells the check of the row under a name of its own, and the check does not know that name | The row wrote a file into a capture that is not its stack, and the call said "recipe/mix lies in the stack". **And a row that only copies `../recipe/chosen/final.tif` passes as proven.** With `shutil.copyfile` it is refused | `_winapi.CopyFile2` in `heard`: the first name is read, the second written. `sqlite3.connect` as well |
| B | **A new file beside `withstack_lay.py`.** It puts its own folder first in Python's path, so a `csv.py` there (or `ast`, `platform`, `argparse`) runs in place of Python's | The door's file was unchanged, and the list was wider: a capture was written | Load `closed.py` and `withstack_make.py` by their paths, and leave Python's path alone |
| C | **`make.py --row NAME --work FOLDER`** goes on before the place is asked | With its inputs lying there it wrote `mixed.npy` into a capture | Ask `outside` before `--row` |

A is the one that matters. It opens lines f and l of the author's own list: the proof can be a copy.
It needs no intent, for `copy2` and `copytree` are what a program uses to carry a file on.

## 1. The ten points

`r2-takeout.py` takes 32 cures out of a scratch copy, one at a time, and runs the test that is named
for it. MEASURED: **32 of 32 were caught**; with all put back the tests a, d and o pass again. Cures for
the author's rows 1 to 7, for the one plain word of row 8 and for Python are among them. The author's
64 were not repeated one by one.

| | Round one asked | Now |
| --- | --- | --- |
| 1 | Only a finished capture, none running | Mended. "None running" is told by the folders beside the stack alone; the page and the record say so |
| 2 | The folder's time | Mended, but for an end by force: point 3 |
| 3 | A floor of the disk | Mended: asked at the start, before the proof and at the door |
| 4 | The whole stack compared; no linked stack | Mended |
| 5 | `made.json` read, one named stack | Better than asked: the bytes of the shots, and the file plays no part |
| 6 | A foreign recipe judged; `make.py --out` | Mended for `--out` and `--only`; `--row` is C above |
| 7 | Packed names; another picture aloud | Mended |
| 8 | Narrower words of the rule | Mended but for two words: point 6 |
| 9 | The live trial | Rewritten; four steps cannot be done as written: point 5 |
| 10 | A backup of `BENCH_KEPT` | Open, and it is the root's |

## 2. The door

| Road | MEASURED |
| --- | --- |
| Old: the capture by a junction, and by its own name | refused |
| Old: a row's `os.mkdir`, `os.utime`, `os.rename`, on another capture | refused, the capture as it was |
| Old: a foreign recipe's words and switches | refused (the author's test, and its cure taken out) |
| Old: `make.py --out` in a capture, one or two folders deep | refused |
| New: `BENCH_KEPT` or `BENCH_HOME` in a capture | refused |
| New: more words behind the five; `PYTHONPATH`, `PYTHONSTARTUP`, a user folder and a working folder with my own `closed.py` | refused, nothing of them was loaded |
| New: `shutil.copy2`, `sqlite3.connect`, `ctypes` and `cv2.imwritemulti` in a row, on another capture | **all four wrote**, and nothing was said. On its own stack the look afterwards tells it, too late |
| New: a file `csv.py` beside the door | **wrote** |
| New: `make.py --row` | **wrote** |
| New: a script puts a line into `lay.DOOR` and calls `lay.lay` itself | wrote |
| New: a script sets `lay.__file__` to a changed copy, and calls `keep_recipe` | wrote |

**Can the list be widened?** By an argument: no. By a variable: no. By a file beside it: yes, B. By a
patched import: not in `keep_recipe`, whose writer has a memory of its own; but yes where a script calls
`lay.lay` itself or leads `keep_recipe` to another file. The last two are intent, and worth no lock: the
same script could use `open()`. The record's "what a script sets in the bench's memory does not reach it"
should say "through `keep_recipe`". `closed.py` and `withstack_make.py` are part of the door as well: who
changes `make.sha` changes what the door sees. A review of a new line must look at all three.

**"A script using `open()` is not stopped"** means for a lane: the door holds this call and nothing else.
A lane's own script, a render's output path, or the program of a row can write into any capture, and
no message comes. What holds a lane is the rule and the guards, not this code. **It is not said where a
user meets it.** It stands in the record alone. The page says "Real captures are shut out", which reads
as a lock. One sentence belongs on the page and on `guards`: "The door holds this call alone. No program
stops a script of yours, or the program of a row, from writing into a capture: that is forbidden."

## 3. The time and all the rest

MEASURED. 12 layings one after another: beside `recipe` every name, size, time and hash as before, at
once and 1.2 s later. 12 that failed at the new name: the same. Then a fault was planted at eight places
of the laying (the folder, the mark, Ctrl-C with half the copy there, the look at the copy, the way asked
again, the new name, the time, the last look). With a first recipe: as it was each time, at once and
1.5 s later. With a second one: as it was, but `recipe/` itself keeps its new time. Nothing reads that.

**Ended by force** (power, the task manager): the stack's folder keeps the time of now, and `.part-`
stays. The record says so. It does not say that **the next laying then gives "now" back**: it takes the
wrong time for the true one. So the harm of round one stays until a person sets the time. Cure: write
the old time into the `.part-` folder's name or beside `known.json` first, and give that back.

## 4. The sets, and the word

MEASURED, my own runs: `test-bench-withstack.py` 41 ran, OK, 1 skipped (`Real`, not run); guards 64, OK;
`test-help.py Pages` 27, OK; `test-bench-env.py` 18, OK. All ended with 0.

The word is **"several"**: `arms (several sets of switches)` is now `arms (sets of switches)` on the first
screen. It stands in that line alone; no page changed. The meaning holds, for the word is still plural.

## 5. The live trial, by reading only

**Where things go. VERIFIED** at d04dec131: the settings, the catalog, the log of requests and the caches
follow `LOCALAPPDATA`; the preferences lie beside `--catalog`; the window library keeps no file of its own
(it is built without that part). `--output-dir` holds every render. So as written nothing goes into the
owner's library, and none of the owner's settings are read. With `controller` empty the desktop asks no
host and posts nothing. The thermostat is reached by hold records and `holds.json` in the folder of
`--capture-settings`, which is empty; a receiver on another file than the usual one sweeps none. The
desktop starts a receiver only when asked. `127.0.0.1` passes the check of the address.

Set `USERPROFILE=T` too: the Import browser opens at the home folder, and would list the owner's.

| Step | What does not go as written |
| --- | --- |
| 3 | VERIFIED: a person cannot choose "for good". The bin is taken wherever it has room; else it is for good. Leave `three` out, or say how. DERIVED: `three` was never stacked, so the library does not know it |
| 4 | The recipe there was put by hand and is no true one, so `run_recipe` cannot read it. Use a sealed one |
| 5 | VERIFIED: the receiver refuses to register a folder that is there ("refusing to reuse an unregistered directory"). Write `five` into `receiver.runs.json` before it starts |
| 6 | MEASURED: `lay` refuses, for the copy without an end lies beside `five`. Lay first, bring the copy after: goes. The desktop must be opened with `--capture`, or it reads no run. The copy's journal must be younger than ten minutes, or it counts as left. The desktop then starts a checker for it: end that too |

**At a window:** step 3 alone, the delete and its dialog, and perhaps one question of Windows. No agent
call deletes. Left untested by all six: a running capture with a true host, an unfinished one that is
resumed, a move of the folder by hand, "Compact" and "Archive" from the library's own buttons, and size,
time and memory on a real stack.

## 6. The pages and the rule

Sentences that do not hold, or not whole:

- `keep_recipe`, "Nothing else in the stack changes, no time either": not after an end by force.
- `keep_recipe`: "may the stack be written" says nothing of the limit above, `open()`.
- `run_recipe`, "for a compacted stack no because= helps": for packed and unpacked shots neither.
- `run_recipe` without `out`: "nothing was changed" also when the kept Strehl is gone and no package
  lies in the store (MEASURED). It is the look that a keeper will use once a year. It must say it.
- A call that refuses says that nothing was laid. MEASURED: with one half fetched `.whl` in the store
  `keep_recipe` ends with "BadZipFile" **after** the recipe was laid. Look into the store before.

The rest agrees with the code.

**The rule is narrow enough, with two words mended.** "The rig's own receiver, guide frames and
compaction are not meant here" reads as leave to compact: write "and a compaction that the owner starts".
"A person may delete a recipe": write "the owner". One sentence is missing: "No program holds a lane to
this." A new line in `DOOR` should name the reviewer's record.

## 7. The compacted stack, and what Python needs

**Sound.** VERIFIED: a compacted file holds the hash of the shot at bytes 56 to 88 (`calibrated.rs` 229),
where the code reads it; the engine knows a stack by names and sizes (`warpmap.rs` 187 to 257), so the
kept placement cannot fit. The true Strehl's refusal is the author's run, not mine.

MEASURED: five packages fetched into my scratch (OpenCV, scipy, pillow, fontTools, psutil) have the same
fingerprint as those installed here. With the author's two that is all seven of the bench.

| In `BENCH_KEPT` | Size | When it is not there |
| --- | --- | --- |
| `<SHA-256>/strehl.exe`, one a version | 35 to 40 MB | Refused, by its number. No other is taken |
| `known.json` | small | Every recipe counts as never seen, and wants a reason |
| `python/*.whl` | 99 MB for the seven, 142 MB for all | Told once, when it is kept. Never again by a look |
| the installer of Python 3.12.10 | not measured | Nothing looks for it. It should be on the list that is told |

So about 140 MB for the first version, and some 38 MB for each one after. It has no backup.

## What is still owed before one named real stack may be written

1. The mends A, B and C, each with a test that fails first.
2. The time after an end by force; the store looked at before the laying; the look that names what is
   gone from the store.
3. The live trial with the changes of point 5, by the root, and step 3 by a person.
4. `BENCH_KEPT` made, filled (Strehl, packages, installer) and backed up.
5. The rule and the two page sentences in place.
6. The class `Real` run again on the final code, then one trial on a whole copy of that very stack in
   scratch, for size, time and memory. All UNVERIFIED today.
7. The line in `DOOR`, with its three files read by another.

## By hand in round two

256 lines by hand (`r2-probes.py` 164, `r2-takeout.py` 51, `r2-probes2.py` 31, `r2-mend.py` 10), against 18
places in them that call the bench (`keep_recipe`, `run_recipe`, `render.fold`). From my first file of this
round to the first log that one command repeats: about 8 minutes. The reading before it was not clocked.

The scratch copies `mut` and `mend` and the fetched packages were deleted. The worktree is unchanged.

# Round three: head `52ffed289`

**Verdict: NOT YET.** Mends A, B and C hold. Two short mends are missing, D and E. Both guard the
files of a real stack, and both were tried in a scratch copy and hold. All MEASURED lines were run on
made stacks in my scratch, without an administrator's rights (the shell's own mark is "Medium").

## 1. `icacls`, and how Windows denies a row

**What is run** (VERIFIED, `_shut` and `_lower` in `withstack_make.py`). `System32\icacls.exe FOLDER`
twice: first `/grant *S-1-3-4:(OI)(CI)F` (whoever owns it has all rights), then `/setintegritylevel
(OI)(CI)L` (a low mark). Files and folders in it inherit both. Then the row's own process lowers itself
to that mark, for good. FOLDER is `work`, and `work\turned`, in a folder that the bench has just made in
`BENCH_HOME`. `make.py --out NEW` by itself uses `NEW\work`, which it makes and takes away again.

| Bar | Holds? | Seen |
| --- | --- | --- |
| (a) nothing set outside the store and scratch | **No** | The normal calls hold: after a keep and a run each path of the stack has the owner, rights, label and attributes that it had. `recipe` has those of a plain new folder; what a run gives and the store have no low mark. **But `make.py --only row:mix --work FOLDER` marks any folder it is given.** Given the folder above two made captures it marked 45 of 45 files and folders, shots too, as writable by low programs, and then failed. On a stand-in for a picture library: the same. `outside()` refuses a folder that has shots in it, not one above it |
| (b) no administrator, no taking of ownership | Yes | Run without. The owner grants to himself; no privilege is asked for |
| (c) a forced end leaves nothing | Yes, for the normal calls | Ended after the first `icacls`, after the second, and in the row: a marked folder stays in the bench's own place. It can be deleted without an administrator. Copied into a stack the mark does not go along. MOVED into a stack it does. No call moves it |
| (d) where it cannot, it refuses | Yes, but not always in words | `icacls` ends badly: refused in words. `icacls` is not there: a Python error, no sentence. It ends well and marks nothing: the row cannot write and is refused. The process cannot be lowered: refused, with the error of Windows in it. A working folder by a network path: the row fails. None ran unguarded |

A junction in the working folder is not followed: the capture behind it kept its rights. A hard link to
a shot would be marked through; a lowered row could not make one, and no call does.

FAT and a policy are UNVERIFIED here: this PC has no such disk. **G: is ReFS, not NTFS**, and the mark
works there: every run of mine was on G:, and the probes ran again on C:, which is NTFS, with the same
results. So README line 99 ("on G:, on a disk of the form NTFS") cannot be met, "a working folder on such
a disk is refused" is not true of ReFS, and the refusal should not name NTFS as the only one.

**Mend D.** The way of the cure may stay. What it may mark must be narrower: **only an EMPTY folder**,
before the merges go in, so that nothing that was there is ever marked. `_shut` refuses a folder that
holds anything, unless its own file says that it marked it. `--only` marks before it writes a merge,
and `turn` before the first turned one. In my copy: 0 of 45 marked, refused in words, keep and run as
before. Say "`icacls` is not there" in words too.

## 2. A, B, C, and new roads

22 cures taken out, one at a time: 21 caught. Not caught: "`icacls` that failed refuses the row". The
row fails all the same, for its process is lowered; the sentence has no test.

| Road of mine | Result |
| --- | --- |
| `CopyFileW` through a `ctypes` that something else imported; `CopyFile2` through `shutil._winapi` | Nothing written in the capture |
| The same by the network, `\\localhost\G$` and `C$` | Stopped. Control: the same call without the lowering writes there |
| **The book of forced ends, `laying.json`** | **Goes through. Point 3** |
| A copied picture, and the row asserts one value of the merge | **Kept** |
| A copied picture, and the row asks whether its folder is called `turned` | **Kept** |
| A copied picture, one pixel made from the merge | **Kept** |

So yes: a row can tell that it runs on a mirror, and cheat. A plain copy is refused. By the bar of this
lane, a mistake and not intent, that is enough. The first of the three can also happen in good faith: a
program that checks its input and has an old picture among its data. **The page should say: "it refuses a
plain copy; it does not prove that a picture was made from the shots".**

**The cost.** One merge of 9504 x 6336: 723 MB more on the disk and 2.6 s to turn it, 3.3 s to compare
one picture of that size (MEASURED on noise, once, on a PC that was not quiet). DERIVED: two merges take
1.4 GB more, the outputs of the rows once more, and the time of the rows twice. The merges are not
rendered again.

## 3. A forced end

Ended at ten places in the laying, each on its own made stack:

| Ended | In the stack | After the next `keep_recipe(stack)` |
| --- | --- | --- |
| Before the old time is written down; while it is written; after it | As it was | As it was |
| After the folder; before, in the middle of and after the copy; after the rename | Part of a recipe, **and the time is now** | All as it was, the time too |
| After the last look, before the entry is taken out | The whole recipe, old time | The good recipe is taken away again; it is said |
| After that | The whole recipe, old time | It stays |

**If the next call never comes, the time stays "now".** Then the desktop may take that stack for the
newest run, until something newer comes (VERIFIED in round two). A call on any other stack says that one
waits, with its day and no name. With another `BENCH_KEPT` nobody knows of it. The root should run
`keep_recipe(stack)` once after every laying.

**New, and the worst find of this round. MEASURED.** `put_back` believes `laying.json` and asks no door.

| An entry for a made capture that the door does not know | What `keep_recipe(stack)` did, before it refused |
| --- | --- |
| `part` is `..` | **The whole capture folder was gone, 16 of 16 shots** |
| `part` is `../guide` | `guide` was gone |
| `part` is empty | Every recipe in it was gone |
| An entry of the true form | The folder's time was set to what the file said |

Only a spoilt or edited file does this; the bench itself never writes such a `part`. A text file outside
the stack must not be able to delete a capture all the same.

**Mend E.** Before anything is undone: `part` must be `.part-` and twelve signs, `name` a recipe's name,
and `door(real)` is asked as before a laying. In my copy all four leave the capture as it was.

With D and E in it the whole set gives 49 good, 1 skipped, 1 failed. That one wants a git checkout, and
fails in a copy without my mends too.

## 4. The store

MEASURED: with the kept Strehl gone, with the packages gone too, and with no store at all,
`run_recipe(stack, name)` says so in plain words, with the line that fetches the packages. A run is
refused. Before a laying it is said as well (the author's test, caught when taken out). One gap:
`run_recipe(stack)` without a name lists the recipes and says nothing of the store.

## 5. The guards' set

By turns, five times on a copy of main and five on this head: **ten of ten green**, 64 tests, 43 to 63 s.
So I could not make it unsteady on either, and nothing points to this lane. The author's one error and
one failure stay unexplained; both ran while the PC was full. UNVERIFIED beyond that.

**The count, one more for `icacls`: a mend and no weakening,** once D is in. The list is there so that a
new program is looked at. This one gets a folder and fixed words, no settings, and cannot reach the rig.
The comment beside it should say "only an empty folder that the bench made", and today that is not so.

## 6. The trial, by reading

Two faults:

- **Step 5 cannot go as written. VERIFIED** (`receiver.rs` 153): a run's name must begin with `stack-`.
  `five` is answered "Invalid stack identifier" each time. Call it `stack-five`, in `T\runs` and in
  `receiver.runs.json`.
- **Step 1 names no output.** Give each `stack` its `--out` in `T\out`, and `STREHL_WARPMAP` in T.

| Started | By | Settings | Can it reach the host, the heating or the library? |
| --- | --- | --- | --- |
| The desktop | 1, 3, 6 | `T\settings\no-rig.json`, `T\local`, `T\catalog.json`, `T\out` | No: no host is named, and the holds lie beside those settings. At a window, a person could browse to the library |
| A receiver | 5 | `T\settings\receiver.json`, bound to this PC alone | No: it writes into `T\runs`, and sweeps no holds without `--capture-settings` |
| A checker | 6 | The desktop's | It reads `six`. End it by its process |

The laying in step 6 marks nothing. `keep_recipe` in the preparation marks only in `T\home`.

**Strike 2 and 3, and the root can do the rest alone:** preparation, 1, 4, 5, 6. Step 2 needs a build
that is not there, step 3 a person at a window. Unproven then: that "Stack everything" does not take
`recipe` for a stack, and that a delete of the shots leaves `recipe` whole. Both are VERIFIED in the
source only. The first must be seen before `multi-stack` is switched on, the second before the owner
deletes the shots of a stack that has a recipe.

## 7. The pages and the rule

The five sentences and both wordings are mended. The page of `keep_recipe` says plainly: "That guards
against a mistake and not against intent". The rule's draft says "a compaction that the owner starts",
"the owner may delete" and "No program holds a lane to this". To add: the sentence of point 2 on copies.

## 8. The sets, each in full

| Set | Result |
| --- | --- |
| `test-bench-withstack.py` | 51: 50 good, 1 skipped (it is the next line) |
| Its class `Real`, with a Strehl of main and a place at the card | 1 good, 62 s |
| `test-help.py` | 64: none failed, 62 examples skipped, for they need a program |
| `test-bench-env.py` | 18 good |
| `test-bench-guards.py` | 64 good, five times |

## Owed before one named real stack may be written

1. Mends D and E, each with a test that fails first, read by another.
2. The trial without steps 2 and 3, with the two faults of point 6 mended, run by the root.
3. `BENCH_KEPT` made, filled and backed up.
4. The rule in place.
5. One run on a whole copy of that very stack in scratch: size, time, memory. All UNVERIFIED.
6. The line in `DOOR`, with its fingerprint read by another, and this record named beside it.

## By hand in round three

240 lines by hand, in eight files `r3-*.py` and `r3-*.sh`, against 18 places in them that call the bench.
About 16 minutes from the first scratch file to the first log that one command repeats; the sets ran
for most of it.

The scratch copies were deleted. The worktree is unchanged.

# Round four: head `86df9eed4`

**Verdict: NOT YET.** The faults of round three are gone, and the new form is far better. But the one
`rmtree` that is left fails the root's bar, and there are **new roads, yes**: four. One of them wrote
over a shot. Each needs a hand that lays something in the wrong place first; none happens in a normal
call. Each has a mend of a few lines, tried here. All MEASURED lines are on made stacks in my scratch.

## 1. The remaining `rmtree` (`withstack.py` 402)

It takes away the temp folder that `mkdtemp` made in `BENCH_HOME`, after two looks: it lies in
`BENCH_HOME`, and it is no link.

| Planted | The made captures |
| --- | --- |
| `BENCH_HOME` is a capture, a folder in one, or a junction to one | As they were. Refused |
| `BENCH_HOME` is the folder above two captures, or a junction to that | As they were. Only its own folder goes |
| `BENCH_HOME` holds a junction to a capture; the temp folder holds one; it holds hard links to every shot | As they were |
| The temp folder swapped for a junction to a capture, before the look and after it | As they were. Python itself refuses a link there |
| Its name is taken already | The other folder stays. A new name is taken |
| **A capture moved into the temp folder** | **THE CAPTURE IS GONE, every shot** |
| **The temp folder moved away, and a capture moved to its name** | **THE CAPTURE IS GONE, every shot** |

So yes: it can delete what the call did not make. It fails the bar as the root wrote it. The road is
far: somebody must move a capture into a folder called `keep-` or `recipe-` and eight signs, while the
call runs. A row cannot do it, for it is lowered. A person at a window could.

**I would take it out.** What is lost: after each call the copies stay in `BENCH_HOME` until somebody
clears it. For a real stack of two merges that is some 1.5 GB for the merges, as much again for the
turned ones, and the rows' pictures. So better than leaving all: delete by name what the call itself
laid down, as `_tidy` in `make.py` does already, and name the rest. MEASURED: with the `rmtree` out,
the call works as before, and only the two tests fail that ask for it.

## 2. E, the list of layings: 25 plants

Fifteen are refused, and nothing changed: `part` as `..`, and with a dot behind it; `name` as `..`, and in
capitals; `files` that lead up to the shots, with `/` and with `\`; files by their whole path; a file
behind a colon; one letter changed under the old sum; another time; another stack's fingerprint; a list
for an entry; the file cut off, empty, or a list. So are a capture that the door does not know, with an
entry true in all, and a `recipe/` that is a junction. Every hash wrong: nothing changed, all named. The
list changed while the putting back runs: nothing in a stack changed, and what was written into the list
meanwhile is lost. The rest:

| Planted | What happened |
| --- | --- |
| **`laying.part` in `BENCH_KEPT` is a second name (a hard link) of a shot of a foreign capture** | **THE SHOT WAS WRITTEN OVER with the text of the list.** `_note` (line 217) opens a fixed name with `'w'`. The door is not asked, for the bench does not know that it writes a shot |
| **The entry of A under the number of its twin B** (same shots, both with the recipe) | **B's good recipe was deleted, all its files.** The sum covers the entry, but the number of the folder is not in it. The bar says: a list of another stack deletes nothing |
| An entry true in form, sum and hash that calls a good recipe its own; the same with one wrong hash | What holds the bytes goes, the other file stays and is named. By the bar (iii) allowed. The sum is no secret: it finds a slip, not a forger |
| The same with another time, and summed anew | The folder's time is set to it. No file |
| A file changed between its hash and its delete | The new file is deleted. Microseconds, and inside `recipe/` only |

**Mends, tried, both hold:** a new name for each part file, opened with `'x'`, so that nothing that is
there is ever opened for writing; the folder's number in the entry, and compared.

## 3. D, the mark: 28 ways, on ReFS, and on NTFS

**Nothing that was there was ever marked.** Refused: the capture itself; with a dot, or a blank and a dot;
in short 8.3 form (NTFS; ReFS has none); in capitals; by UNC; by `\\?\`; a new folder in it, by three
spellings; the folder above; a library; an empty folder that is there; through a junction, old or new; the
steps `turn`, `merge` and `end`; `--room` as the capture. A new folder beside two captures, with
`BENCH_HOME` as the folder above, is made and marked, and nothing else. `--row` with `--at` marks nothing.
Swapped for a junction after the look, or between the two words of `icacls`: nothing behind it changed.

**Two finds beside the mark:**

- **`TEMP` as a capture: the capture's folder gets the time of now.** `place` asks
  `tempfile.gettempdir()`, and Python tries each place by writing a small file there and deleting it, before
  anything is refused. That is the very time by which the desktop picks the running capture. It also
  tries the folder one stands in, when `TEMP` cannot be used. Mend: read `TEMP` and ask Python nothing.
  Tried: holds.
- **`make.py` by itself gives the data in the stack a second name among the temporary files**
  (`_bring`, line 372, new in this round). While it runs, `recipe/<name>/data/mask.npy` in the stack had
  two names. A lowered row could not write it. **Any other program that writes that temp file writes
  the file in the stack**, and after an end by force the second name stays. `run_recipe` works from a
  copy, so it is not touched by this. Mend: copy, for data. Tried: holds.

## 4. Every call that can delete, move, cut or mark

| Where | What | What bounds it |
| --- | --- | --- |
| `withstack_lay.py` 269 `unlink` | One file of `recipe/` | Door, link, hash. Not by the folder's number: point 2 |
| 309 `rmdir` | Empty folders in `recipe/` | Windows refuses a full one |
| 301, 379 `utime` | The stack's own folder | Door; the time that the entry holds |
| 217, 221 `open 'w'`, `os.replace` | The list in `BENCH_KEPT` | **Nothing bounds the part file: point 2** |
| 368, 372, 403 `mkdir`, `open 'xb'` | The new recipe | Door; never over a file |
| 378 `rename` | `.part-` to its name | Door; Windows refuses a name that is there |
| 411 `truncate` | The file that it is writing | Its own open file, made with `'x'` |
| `withstack_make.py` 219, 389, 451 `mkdir` | Working folders | `place`; `fresh` refuses what is there |
| 240, 244 `unlink`, `rmdir` | Its own names in its own temp folder | A list in memory, and no link |
| 372 `link`, 374 `copyfile` | What a row reads | The new working folder. **The link reaches into the stack: point 3** |
| 382 `rename` | What a row gives | Refused where the name is there |
| 400 `unlink` | Strehl's `picture.tiff` | Its own new folder |
| 415 `icacls`, twice | The working folder | Made by this process, and empty. `/grant` and a label; no owner |
| 438 | The row's own process is lowered | Itself alone |
| 565, 582, 605, 609, 645, 647 | What is given, and `--out` | New folders; `outside` |
| `withstack.py` 153 to 156, and `known.json` | `BENCH_KEPT` | By content; own part names |
| 290 to 310, 416 to 454, 527 to 550 | Copies in `BENCH_HOME`, and `out` | The temp folder; `out` is new |
| **402 `rmtree`** | The temp folder | **Point 1** |
| `closed.py` 148, 180, 195 | Part files of other calls; one more `rmtree`, of a folder made there | On main already. This lane uses 148 alone |
| `trial.py` 266 `rmtree` | `T\runs\stack-six` | In T. A sixth stack that the trial made |

A row's own calls are heard and lowered. No call changes an owner. So "one `rmtree` remains" is true of
`scripts/bench/withstack*.py`, and there is another in `trial.py`.

## 5. The copied picture

"It refuses a plain copy, and no more: a row that looks at a merge and then gives an old picture all the
same is kept, whether somebody meant it or left the old one among the data." **True, and plain.**
MEASURED in round three.

**The mirror: keep it.** It runs once, at keeping and at the first run of a foreign recipe. It finds one
likely mistake and costs no merge. ARGUED. It should be told beside the result as what it is.

## 6. The trial, by reading

**`--installed FOLDER`** is the folder with `Strehl.exe` and `strehl-cli.exe`. It need not be the owner's: any
folder with both programs of candidate 26 does. For the proof it must be that build. It is copied whole
into `T\bin`, and read only. Nothing in it is started. The root may do that.

All of it: `LOCALAPPDATA`, `APPDATA`, `USERPROFILE`, `TEMP` and the bench's places are in T. VERIFIED: the
desktop's one Windows folder that no variable moves, Pictures, is not used, for `--output-dir` is given.
It reads one value of the registry, about the bin, only for a delete. No host is named, so nothing is
sent; the holds lie beside `no-rig.json`; a desktop starts a receiver only when asked.

| Step | Starts | Can reach the host, the heating, the library, the network? | Writes | Tonight? |
| --- | --- | --- | --- | --- |
| `prepare` | `strehl-cli`, `make.py` | No | T | **Yes.** Rehearsed |
| `render` | `strehl-cli`, twice | No | `T\out`, `cache` | **Yes.** Rehearsed. It takes NO turn, against the page: hold a place at the card |
| `compact` | `strehl-cli` | No | `stack-four`, for good | **Yes.** Rehearsed |
| `receiver` | A receiver | No. It listens on 127.0.0.1 alone, and sweeps no holds | `stack-five`, `settings` | **Yes**, it reads right: names, ways, key and answers agree with `receiver.rs` |
| `desktop` | The desktop, twice, no window | No | `T\out`, session files | **Not before one mend** |
| `newest` | The desktop, and its checker | No | Times in T | **After `desktop` ran** |
| `end` | PowerShell | No | Nothing | **Yes.** Tried by the author |

**The mend for `desktop`.** VERIFIED (`app-headless.rs` 214 to 246): the desktop refuses to close while it
opens, develops, reads the camera's data or saves history. `close` asks once and gives up. That is likely
right after `source_count` is there, and right after a merge. Then the step ends before "stack-two is as
it was" is looked at, and the desktop runs on until `end`. Nothing is harmed; the result is lost. `close`
should ask again for a minute. `end` stops a program only by a number that was written down, or one that
such a program started, and whose file lies in `T\bin`. That is within the new rule.

Not started here: any of it.

## 7. The sets, each in full

| Set | Result |
| --- | --- |
| `test-bench-withstack.py` | 61: 60 good, 1 skipped (the next line) |
| Its class `Real`, with a Strehl of main and a place at the card | 1 good |
| `test-help.py` | 64: none failed, 62 examples skipped, for they need a program |
| `test-bench-env.py` | 18 good |
| `test-bench-guards.py` | 64 good |

21 cures of this round taken out, one at a time: 19 caught. Two have no test, and in both something else holds:
the look for a link before the `rmtree` (Python refuses one itself), and "is there already" in `_give`
(Windows refuses the rename).

With my mends in it the whole set gives 56 good. Four tests fail, each for a cause that I know: two want
the `rmtree`, one writes entries of the old form, one wants a git checkout. The help page of `run_recipe`,
"in `BENCH_HOME`", stays true.

## Owed before one named real stack may be written

1. The mends of points 1, 2 and 3, five in all, each with a test that fails first, read by another.
2. The trial: first the four steps that go tonight, then `desktop` and `newest` after the mend.
3. `BENCH_KEPT` made, filled and backed up. The rule in place.
4. One run on a whole copy of that very stack in scratch: size, time, memory. All UNVERIFIED.
5. The line in `DOOR`, with its fingerprint read by another.

## By hand in round four

213 lines by hand, in nine files `r4-*`, against 5 places in them that call the bench. About 10 minutes
from the first scratch file to the first log that one command repeats; the sets ran for most of it.

I cut my first run of take-outs short, for it was slow: I took its test file away from my own copy, so it
ended by itself. No program was stopped. The scratch copies were deleted. The worktree is unchanged.

# Round five: head `18fe75ce3`

**MAY MERGE, as code that cannot write a real capture, once two test sets run green as their heads say**
(point 7; both faults lie in tests, not in the lane's code). I read the one file whole, every caller of it,
the looking file and the class `Own`. No plant of mine harmed a capture by a mistake. Two rules do not hold
as rules, in small things that touch no capture: rule 2 (the cache) and rule 5 (`BENCH_LOCKS`).

Everything ran on made stacks in my scratch, on ReFS, and on NTFS where it says so. MEASURED unless another
word stands. The programs and logs are `r5-*` beside this file.

## 1. The six rules, each as a rule

| Rule | Holds? | Where it does not, and what that costs |
| --- | --- | --- |
| 1. Nothing is linked | Yes | None found. After a keep and a run no file in the home, the store, `BENCH_KEPT` or `--out` is a file of a stack by its number, and nothing below a stack is a link. A datum that had two names already comes in as a copy with one |
| 2. By name, from a held list | For captures yes. **As a rule no** | `Own.cached()` deletes by age and place. Point 3 |
| 3. Every file new | In a stack yes. In the home not for what Strehl writes | `Own.new` looks, and Strehl opens the name later, not exclusively. Point 4 |
| 4. The journal speaks of its own folder | Yes | None found, 14 plants |
| 5. No working place among shots | But for one place yes. **As a rule no** | `BENCH_LOCKS` is not asked by `apart`. Set to the folder that holds captures, `run_recipe` lays an empty `queue` beside them. A capture, a folder in one, and `recipe/` are refused, by `closed.folder`. Inside a stack nothing came |
| 6. One file changes a stack | The code holds it. The test does not prove it | Point 2 |

Some seventy plants, unlike those before. What each gave, in short:

- **Links:** a datum with two names; the chosen picture lies in the stack itself; then a run. The stack as
  it was, but for `recipe/`.
- **The made-up name is taken** in the stack, by a file, an empty folder, a full one, a junction to a
  capture, a second name of a shot: refused each time, the capture untouched. One flaw: the EMPTY folder of
  somebody else goes, for `_back` takes it for its own. Twelve random signs stand before it.
- **The made-up name is taken in the home** by a full folder and by a junction to a capture: refused, both
  as they were.
- **My own folder `Recipe`, `RECIPE`, or a recipe `MIX` beside `mix`:** refused, as they were.
- **The journal:** a colon, a dot at the end, `RECIPE~1.TOM`, all in capitals, the list itself in capitals,
  a shot's ending, a folder, a second name of a foreign shot with and without its hash. Nothing outside that
  `.part-` folder changed. A list nested a hundred thousand deep ends in `RecursionError` and not in words;
  nothing is deleted.
- **A `take_back` in the middle of a laying,** by a caller that holds no turn: before the last rename the
  laying ends with an error and the stack is as it was; after it the recipe stands. For real stacks the turn
  of the PC keeps the two apart (DERIVED).
- **A good recipe that a person renames to `.part-` and twelve signs** is deleted by the next
  `keep_recipe`. That is the name's meaning. A word on the page would do.
- **Places:** `TMPDIR` on Windows, with and without `TEMP`; `LOCALAPPDATA`; `APPDATA` with `USERPROFILE`;
  `BENCH_SHELF`; `BENCH_LANE` that climbs; the home as `.`, `..`, `guide` or a bare drive letter while
  standing in a capture; the long form; capitals. No capture changed.
- `--out` below a capture that is itself the person's HOME is taken, and new folders come. That is the
  exemption for a lost shot in a home, on purpose. Not a road, by my reading.

## 2. The source test: what it cannot see

55 ways to write one harmful line, laid into `withstack.py` and into `withstack_make.py`. The reader of the
source sees 19 and not 36. Two of the 36, `subprocess.run` and `render.watched`, are caught by the count
that stands beside it (DERIVED). **34 slip through.** Seven that an honest hand could write:

`from os import unlink as u` · `from shutil import rmtree as r` (the test looks at the name and not at the
module, and means to refuse it) · `map(os.unlink, files)` · `atexit.register(os.unlink, p)` ·
`zipfile.ZipFile(p, 'w')` · `tifffile.TiffWriter(p)` · any helper in another file of the bench, for only the
`withstack*` files are read.

Then one such line, `getattr(os, 'unlink')` on a file of the stack, ran at six places of a copy:

| Where | Source tests | Does another rule stop it? |
| --- | --- | --- |
| Inside a row | they saw it | **Yes, before it writes.** Windows refuses: the mark |
| The step `merge` of `make.py` | pass | No. Told after: THE STACK WAS CHANGED, nothing laid |
| `withstack.py`, before the picture is made | pass | No. Told after by `lay`: it is not what it was |
| `render.py`, at the head of `whole` | pass | No. Told after, the same |
| `withstack.py`, after the laying | pass | **No, and nobody says so** |
| `withstack_look.py`, before its first look | pass | **No, and nobody says so** |

(In the row I opened a file to write, and the source test saw that line.) So for the bench's own process
rule 6 stands on reading and not on a lock. **What would close it cheaply:** a test that listens. Python
tells an audit hook of each open, delete, rename, link, folder and time, however the call was spelt. I wrote
one of 13 lines round a whole keep and run: on this head it hears no change in the stack by the process of
the calls; with the line in `render.py` it hears `os.remove`. It does not hear `make.py` or Strehl, which
are other processes; there the two looks stand.

## 3. `clear_home()`, and the cache that goes by age

**What it may take:** in `BENCH_HOME` and in `TEMP`, only folders called `strehl-recipe-`…, only one whose
`laid.txt` carries that folder's own number on the disk, only names downwards without a link. Then, in its
`cache` and one step below it, any file that is younger than the folder, has one name, is not called as a
shot is, and does not lie beside a shot.

| Pointed at | What happened |
| --- | --- |
| A capture; a folder in one; the folder of captures; a link to that; long form; capitals; `.`, `..`, a bare drive letter from inside one | Refused. As it was |
| Two steps above captures, so a drive's root too (DERIVED) | Accepted, by design. As it was |
| A link in the home to a capture, or to a working folder elsewhere | Refused, or left and named |
| A copy of a working folder | Left: another number |
| A capture of today moved into the cache, or a folder that holds one | As it was, and named |
| **A folder of finished pictures of TODAY moved into the cache** | **All three are gone, and it says "nothing is left"** |
| The same, of an older day | Whole, and named |
| My edit saved over a file of its list | Gone. The page says "by its name" |
| A list forged by hand, true in number, that names the shots of a capture two steps down | The shots are gone. Intent only |

The mend for the row in bold: `merge` writes into the list what lies in the cache as soon as
Strehl ends. Then the delete is by name from a held list, as the rule says, and what comes later stays. After
an end by force in the middle of a merge some 11 MB stay and are named (ARGUED, not built). For the last row:
`drop` could refuse the ending of a shot, one line.

## 4. New files and names on both disks

ReFS and NTFS gave the same answers:

| Asked | Both |
| --- | --- |
| `open(…, 'xb')` where the name is there in other capitals | `FileExistsError` |
| `os.rename` of a file onto a file, a folder onto an empty and onto a full one, a file onto a folder | `FileExistsError`, 183. The old bytes stand |
| A new folder in a folder moves its time; what happens below that one does not | Yes, yes |
| `Own.take` from one drive to the other | Refused, error 17. The source stays, no target comes, both clear |

The laying copies and then renames inside one folder, so it never renames over drives (VERIFIED by reading).
A keep and a run went through with the home on NTFS and the stack on ReFS, and the other way about; the
stack's time held.

**One gap, of intent:** while Strehl runs, a second name of a foreign shot was laid at `master.tiff` in the
working folder. The stand-in for Strehl wrote through it, and the SHOT WAS WRITTEN OVER. The window is as
long as a merge. Whoever does it must first find a folder with twelve random signs and make a hard link in
it: no mistake that I can think of. Closing it needs a Strehl that makes its output exclusively.

## 5. The instant that is not covered

From `recipe/` made to its time given back: **38 to 71 microseconds**, twelve times. Only the first recipe of
a stack has it. If the power goes just then, the stack's folder keeps the time of now, `take_back` says so,
and a later keep holds that time.

**The page says the wrong thing about it.** "The desktop may then show this old one as being taken": no. The
desktop asks the newest run for `result.json`, and a stack that may take a recipe has one. So it says that
NOTHING is being taken, and lists this stack first among the finished ones. A capture that then runs moves
its own time with each shot and takes the place back (VERIFIED by reading `capture-client.rs`, not run).

## 6. A new road?

**Yes, one small one, of a mistake: finished pictures of today, moved into the cache of a working folder, are
deleted without a word.** Rule 2 should have closed it. No capture goes that way: its folder was spared each
time. Beside it two of intent alone, the forged list and the link at Strehl's output (rules 2 and 3).

## 7. The sets, each in full

| Set | Result |
| --- | --- |
| `test-bench-withstack.py`, as its head says to run it | **RED: 19 good, then the whole class `Writes` does not start** |
| The same with `STREHL_TEST_MADE` naming a stack drawn before | 73: 72 good, 1 skipped (the next line) |
| Its class `Real`, with a Strehl of main and a place at the card | 1 good |
| `test-help.py` without `BENCH_HOME` | **RED: the example of `clear_home` fails**, for it needs one. Green in round four |
| The same with `BENCH_HOME` | none failed, 63 skipped, for they need a program |
| `test-bench-env.py` | 18 good |
| `test-bench-guards.py`, five times | 64 good, five times |

**The first red:** the class `Runs` ends and takes the shots of the made stack away; the class `Writes` then
finds that folder and no shots in it. Two tests, one of each class, show it in half a minute. It is hidden
where `STREHL_TEST_MADE` is set. Mend: take those shots away at the end of the program, not of a class. With
that line out of a copy both tests pass.

Twelve cures taken out of a copy, one at a time: twelve caught.

The trial, by reading: no `rmtree`; `desktop` and `newest` refuse without a word that nobody types by chance;
`close` asks again for a minute; `render` takes its turn. I ran none of it.

## Owed before one named real stack may be written

1. The two red sets, before the merge.
2. The cache by a held list; `BENCH_LOCKS` asked by `apart`; the page's sentence on the time.
3. The listening test.
4. The trial's `desktop` and `newest`, and `receiver`.
5. `BENCH_KEPT` made, filled and backed up. The rule in place.
6. One run on a whole copy of that very stack in scratch: size, time, memory. All UNVERIFIED.
7. The line in `DOOR`, with its fingerprint read by another.

## By hand in round five

348 lines by hand, in eleven files `r5-*`, against 29 lines in them that call the bench. About 12
minutes from the start to the first result that one command repeats.

I stopped one background task of mine, by its id, before it asked for the card: its ticket had a name that
sorts before everybody else's. My ticket of round four had such a name too, so it may have gone before
others in the queue. The ticket of this round has the common form.

# Round six: head `314988826`

**A new road: YES, one, and it is not in this lane.** `BENCH_MEASURED` set to a capture: a whole render
by any other call of the bench writes a file INTO that capture, and the folder's time becomes now. It is
on main today (point 3). In the lane's own three calls I found no new road to a capture.

**MAY MERGE, as code that cannot write a real capture.** Three sentences that the lane says are not true
and should be mended with it: what the guard stops, "the stack is as it was", and "it may be deleted"
(points 1, 2).

Made stacks in my scratch. MEASURED unless another word stands. Programs and logs: `r6-*`.

## 1. The guard

**My 55 spellings:** 46 stopped, 9 not, nothing changed in the stack by any. As the author says.

**The nine, each made true and run on a made stack under the guard:** the stack was as it was each time.
Seven of the author's reasons are true. Two are not, though the result is:

| Spelling | The author's reason | What it is |
| --- | --- | --- |
| `q = lay; q.lay(p, q)` | the laying asks its questions and refuses | It never begins: a `TypeError`, for three words are missing. With all five words true, in the caller's process, the guard stops it |
| `loosen.take(p)` | it only reads | There is no such function |

`asyncio` waited for, `faulthandler` with the file that it needs, and a helper that is there: each
stopped. `render.fold` into the stack or a new folder in it: refused by itself. `render.note`: writes
elsewhere.

**New spellings.** 39 of the kind that an honest hand could write. 37 of them do harm where nobody
listens: 22 stopped, 14 went through, one failed by itself. **What went through:**

| How | The guard does not hear it because |
| --- | --- |
| `multiprocessing.Process(target=os.unlink, …)` | the child is another process and its command names no stack |
| A child that gets the path by its input, or by a variable | the same |
| A child with `cwd=` the folder above, and `stack\mine.png` in its words | the words are read from where the caller stands, not from `cwd` |
| Standing in the stack: `del /q *.png` through a shell | a star is no name that is there |
| `from cv2 import imwrite` before the call | only the name in the module is replaced |
| `pyarrow`, `torch.save`, `lxml`'s `write` | C code that opens files itself |
| `sqlite3` with `uri=True`; `attach` on a database in memory | the place is no plain path; nobody is told |
| `open(stack + ':note', 'w')` | a stream on the folder itself; its name does not begin with the folder and a separator |
| `//localhost/G$/…` | the same place by the network |
| A file that was opened to write before the call | it was opened already |

Heard and stopped, among others: `pandas`, `scipy`, `matplotlib`, `imageio`, `tempfile`,
`unpack_archive`, `move`, `copystat`, `touch`, `os.replace`, a thread started before the guard, one
started within, an import that does harm at its load, `runpy`, `\\?\`, `\\.\`.

Ten that only somebody who means it would write (`_winapi` with "delete at the end", a function of
Windows fetched before or by `GetProcAddress`, `_lcreat`, `win32file`, `tkinter`, `_msi`, a second
interpreter): nine went through.

**Can it be taken off from inside?** The hook no; what it asks, yes: `make._guarded.clear()`, another
`stack` or `stop` in it, `make.TOLD.clear()`, a word added to `make._let`. Seven of eight such lines
went through. The list of eight can be reached and changed too, but a line counts only with the right
file and line number. The README says so: no lock against intent.

**A child inherits nothing.** The hook belongs to one process. Each step of `make.py` and the laying put
on their own; a row has the mark of Windows. No other child is started by the lane (VERIFIED by
reading).

**In the laying the eight lines are free for any path in the stack.** I added to a copy one faulty line,
`_take(real / 'mine.txt', …)`: it goes by line 131, and the file is gone. The call says so afterwards.
Seven of the eight could be held to `recipe/` (ARGUED); only the time concerns the stack itself. Until
then the reading of that one file stays the proof.

So the guard is a good net and no proof. **The page of `keep_recipe` promises more than is true:** it
"stops each that would change the stack, however it is spelt; not those of Strehl". True words: each
that Python tells of in this process; not what another program does, nor C code that opens files itself.

**A false message.** A thread of the person's own that calls `os.system` beside `keep_recipe`: the
recipe is laid, and then the call refuses with "the stack is as it was". It is not: the recipe lies
there. It should look, and say so.

## 2. The cache by list

A true merge with the stand-in, and something laid into the cache while Strehl runs:

| Laid there | What happened |
| --- | --- |
| Finished pictures of today, in a folder or straight in | **Gone, without a word** |
| The same, of an older day; or two folders deep | Stay, and are named |
| A capture of today, whole | As it was, and named |
| One shot by itself | Stays, and is named |

After Strehl ends nothing more is taken. **The worst that a mistake does now:** finished pictures of
that very day, moved into `strehl-recipe-…/cache` or one step below, during the minutes of a merge. No
capture. **Rule 2 holds:** by name, from a held list; the list itself is written by age and place at one
moment.

**Words to mend:** what stays is said to be "left, for this call did not lay it down … It may be
deleted". It said that with a whole capture in there. It should say: look at it first, somebody laid it
there.

## 3. The one check for folders

Eight variables by four places (a capture, the folder of captures, a link to that, a folder of a kept
recipe) and three names that are not there yet, by `run_recipe` and `clear_home`: no capture and no
recipe changed, nothing came beside one. `BENCH_SHELF` and Windows' `TMPDIR` are taken, for these calls
do not write there.

**What other calls do today, on main:**

| Set to | A capture | The folder that holds captures |
| --- | --- | --- |
| `BENCH_STORE` | refused | `made_stack()` lays `made-…` beside them, a folder with shots in it |
| `BENCH_HOME` | refused | `ledger.txt` and `local` come beside them |
| `BENCH_LOCKS` | refused | refused, since this round |
| **`BENCH_MEASURED`** | **A file comes INTO the capture, and its time is now** | the file comes beside them |

The last is `learn` in `whole.py`: it asks no check at all. It is called at the end of a whole turn, so
for a stack of 1 GB or more; a fold of a small stack did not call it. MEASURED by calling `learn`
itself, the way there VERIFIED by reading `attend.py`. No byte of a shot is touched; the desktop may
take that stack for the newest. Whoever sets that variable to a capture makes the mistake. **The mend is
one line: `closed.folder` in `_folders`.** Until then: set `BENCH_MEASURED` nowhere.

## 4. The time, and the instant

| What comes, right after the last rename | The folder's time | Said? |
| --- | --- | --- |
| A new file | its new one | yes |
| A file one step down; a line in `events.jsonl` | the old one, for these do not move it | yes |
| Only the folder's time | the old one | no, and right |
| Nothing | the old one | |

**But the cure has moved the gap.** After the last rename the laying looks at the stack once more and
reads every shot in it; only then it gives the time back. A file that comes DURING that look is not in
the list of names any more. I let a shot come then: round five kept its new time; this head gives the
OLD time back and says nothing. The window was microseconds; now it is as long as one reading of all the
shots, for a real stack some minutes (DERIVED). The file itself is untouched, the desktop asks
`events.jsonl` too, and the door wants a capture that ended ten minutes ago, so I know of no harm. The
mend is one line: if the folder's own time is not what it was when that look began, something came. I
tried it on line 201 of a copy: the new time stays, and the call says that something came. The tests of
the time and of the head pass with it, six.

**The page on the instant that is not covered is true now:** some 70 millionths of a second; nothing
shown as being taken; this stack first among the finished ones.

## 5. The six rules once more

| Rule | |
| --- | --- |
| 1. Nothing linked | holds |
| 2. By name, from a held list | holds, with the gap of point 2 |
| 3. Every file new | holds, but for Strehl's own output, which the page says now |
| 4. The journal in its own folder | holds |
| 5. No working place among shots | holds for these calls; not for other calls of the bench |
| 6. One file changes a stack | the code holds it; a test and a guard help, and neither proves it |

New plants on them, beside those above: my own text at the name of `what-this-is.txt` (kept as it was);
a second recipe beside the first (the first as it was); a read-only shot (read-only still); a read-only
file in a recipe; a shot held open by another program; a shot given as the chosen picture, and as a
datum; the stack as the folder of programs; the stack by its long form and by the network of this PC;
`Own.write` of eight names that it must refuse. No fault. The empty folder of somebody else at the
made-up name stays now.

## 6. The sets

`with-a-program.py`, with main's kept programs at `c36fa4aae` and no limit on memory: **"12 of 12 sets
well"**, 55 minutes, beside a compiler. `test-bench-m1.py` was well in it, 43.

As each head says, no program named:

| Set | Result |
| --- | --- |
| `test-bench-withstack.py` | 81, none failed, 1 skipped |
| `test-help.py` | 81, none failed, 65 skipped |
| `test-bench-env.py` | 18, none failed |
| `test-bench-guards.py` | 64, none failed |
| `test-bench.py` | 27, none failed |
| `test-bench-given.py` | 6, none failed |
| `test-bench-lost.py` | 19, none failed |
| `test-bench-masters.py` | 99, none failed |
| `test-bench-measure.py` | 27, none failed |
| `test-bench-outline.py` | 28, none failed |
| `test-bench-remake.py` | 40, none failed |
| `test-bench-whole.py` | 81, none failed |
| `test-shelf.py` | 66, none failed |
| `test-studies.py` | 55, none failed, 1 skipped |

**The first screen** still says enough, for the names that lost their hint are found by asking. Eight
plain questions of mine: `noise_in` first or second for three of three, `sheet` first for one of two
(the other led to `look`), `drawing` in the first three for three of three. A bare `sheet` tells a
stranger nothing; main's hint "beside shots" is worth its words if a line can be found.

## 7. The trial merge with main `d49309ab2`

Three files need a hand: `scripts/bench/__init__.py`, `scripts/bench/asked.txt`,
`scripts/bench/help.py`. Main brings the call `stripes` at the same lines. In each both sides belong in;
then the first screen must be counted again, and `test-help.py` run.

## Owed before ONE real stack may be written

1. The three sentences of points 1 and 2, and the last look of point 4.
2. `BENCH_MEASURED` asked by `closed.folder`; the store and the home that hold captures, by whoever has
   that file.
3. The trial: its rehearsal on this head, then `desktop`, `newest` and `receiver`.
4. `BENCH_KEPT` made, filled and backed up. The rule in place.
5. One run on a whole copy of that very stack in scratch: size, time, memory. All UNVERIFIED.
6. The line in `DOOR`, with its fingerprint read by another.

## By hand in round six

248 lines by hand in seven files `r6-*`, against 20 lines in them that call the bench. 57 minutes from
the start to the first result of mine that one command repeats, most of it spent waiting for the run
with a program; that run itself had its first line after 12. No program was stopped.

## What this verdict is for

It is for head `314988826`. Since then the author merged main `d49309ab2` (`ab02f1a3f`) and mended a race in
its own test (`9b6b6a800`). The files that I reviewed are the same there but for one line of the test file
(VERIFIED by the difference). A change to the last rename of `withstack_lay.py`, a second try for two seconds
where somebody reads there, is announced and was not in the branch when I wrote this. **I have not read it.**

I met the same kind of thing once: in one of my own runs Windows refused for a moment to let a copied shot be
read (`PermissionError`, 13), and `keep_recipe` ended with it. Nothing was laid. The same run went well after.

# Round seven: head `1ad74717a`

**MAY MERGE AS CLOSED CODE.** (The second whole run with a program is still owed by the author.)

**A new road: NO.** The old one of round six stays, and is not this lane's: `BENCH_MEASURED` set to a
capture still writes into it. `whole.py` is main's file, letter for letter (VERIFIED).

Three sentences are still not true or not good (points 3 and 5). They are words, no code. They may go in
with the next commit and need no reader.

Made stacks in my scratch, no program, no card. Programs: `r7-*`.

## 1. `withstack_lay.py`, line by line

**One file, eight touches, no ninth.** VERIFIED by reading the whole difference and the whole file: the
eight calls are the same words at new lines (177, 181, 116, 193, 194, 132, 154, 224). New are a helper that
waits, a second look that only reads, and two messages. In the other three files nothing new writes: they
got questions (`os.stat`, `os.listdir`).

**Can a try repeat a step that has half happened?** On one disk a rename happens or does not, and Windows
decides on a refusal before it (ARGUED; I know of no case, and cannot exclude a driver between). So I made
it: the rename is done, and the call is told error 5, then again with 32. MEASURED:

| Which rename was done but refused | The second try | What stands then |
| --- | --- | --- |
| `what-this-is.txt` | error 2, not found; not tried again | nothing: `recipe/` is gone, the time is the old one, the next laying goes well |
| the last | error 2, the same | the whole recipe under its name. The call ends with "cannot find the file", which is the wrong word; the next one says "is there already" |

Nothing is written twice and nothing is lost.

**A target that comes between two tries.** At the recipe's name: an empty folder, a full one, a file. At the
name of the text: a file, a folder. MEASURED, five of five: error 183, two tries and no third, what came is
as it was, and the `.part-` folder is taken away.

**A shot that comes while it waits:** named, and its time stays (MEASURED).

**What stands in `recipe/`, and who takes it away.** The laying was ended at 14 places, with the hand that
cleans taken off, then `take_back`, then the same recipe again. MEASURED:

| Ended | What stands | `take_back` |
| --- | --- | --- |
| Before `recipe/` | nothing | nothing to do |
| `recipe/` made, its time not yet given back | an empty `recipe/`, **the stack's new time** | says so. Known since round two |
| The time given back | an empty `recipe/` | says so |
| `.part-` made; or its list cut off | that folder, and no list to believe | **nobody ever takes it.** It is named each time, and hinders nothing |
| The list whole; all files; before the first rename; while that waits | `.part-` with its list | takes all, and `recipe/` too |
| A file cut off | the same | takes the whole ones, names the cut one; the folder stays |
| After the first rename; **while the last one waits** | `.part-` and `what-this-is.txt` | takes all, and `recipe/` too |
| After the last | the recipe | leaves it alone |

The same recipe went in afterwards in all 12 cases where it was not there yet. The state between the two
renames is not new. It could last an instant before; now it can last two seconds. Nothing else about it changed.

**A reader who never lets go** (MEASURED, 2.1 s in all): where he lets others delete, all is taken away at
once. Where he does not, `.part-` stays with its list, and the text where it had been named; once he has let
go, `take_back` takes both.

**The last look.** The shot of round six that came while the shots were read is named now and keeps its
time. A window is left between the quick look and the setting of the time: the quick look took 2 ms for 38
names. A shot that I put just there got the old time without a word. It was minutes; it is milliseconds. Good
enough, for a capture that runs is refused before.

## 2. The four conditions

| | Met | Where | Taken out of a copy, the lane's test tells it |
| --- | --- | --- | --- |
| Bounded in time | YES | line 211, asked in 216 | YES, `test_o_who_never` |
| Only the two errors of a held file | YES | line 216. A word of the guard has no such number and counts at once | YES, `test_o_no_other`; also where only 183 is tried again |
| The same step and nothing else | YES | line 214; line 218 only waits. The names in the two steps are never set anew | not taken out; VERIFIED by reading |
| The refusal unchanged after the bound | YES | line 217: the same error goes up, and the same hand cleans | not taken out; `test_o_who_never` and my reader above show it |

Two remarks. Each rename has its own two seconds, so four at the most. And error 5 also stands for a missing
right: then it waits two seconds for nothing and refuses.

Taken out of a copy as well (MEASURED): tried once, three of the ten tests fail; one look at the end, one fails. As
it is, ten pass. Programs: `r7-lay.py`, `r7-cut.py`.

## 3. The list of endings

**It may merge as it is, made by hand.** What holds the rule is not the ending. It is this: the folder was
made by this call under a name drawn by lot, it was empty, the names are taken down once, at the moment when
Strehl ends, and only a file that is younger than the folder, has one name and lies beside no shot. So no
running Strehl but the one that has just ended can have a file there, and Strehl needs none of them again.
The ending is the last of these nets.

**Who writes each** (VERIFIED: 16 uses of `cache_root()` in the engine, each read):

| Ending | Who |
| --- | --- |
| none | the card's compiled programs, `gpu/` |
| `.ok` | the card's self-test, `gpu/` |
| `.txt` | warp maps; the hot sites |
| `.json` | cut-offs and choices of the restoration; `ca-refinements` |
| `.jsonl` | `edges`, `groups` (three files), `highlight-plans`; `follow`, which no merge starts |
| `.tsv` | `verified` |
| `.bin` | `member-plans` |
| `.survey` | `infocus`, but **two folders deep, where the call does not look: it never takes effect** |

None is missing for a merge. `.lock` is rightly out: only `follow` writes it. A Strehl that is ended by force
can leave `.tmp` and `.partial-<number>`; those stay, and are named.

**Could a thing of the owner's go?** Only if he lays it into that folder during those minutes. MEASURED, all of
that day: `my.json`, `my.bin`, `notes.TXT`, `Makefile`, `.gitignore` and `lib/list.txt` go. `.tif`, `.png`,
`.npy`, `.csv`, `.md`, `.toml`, an older text, one with a second name and what came later stay. Every name that
goes is said.

**Sentence 1.** `clear_home` says that "a list or a text, no picture and no shot" goes. A `.bin` goes too, and
whatever has no ending: also a picture without one. Say: "a file without an ending, or with one that Strehl uses there
(.txt, .json, .bin and others)".

**What should hold the list later:** not a program that derives it. A test that counts the uses of
`cache_root()` in `crates/strehl-cli/src` and fails when there is another one says "read the list again". `r7-cache.py`
does it in six lines. No condition for the merge: the error goes to the safe side.

## 4. The guard's page, and its paths

**The page says no more than the guard does.** "However it is spelt" is gone; it says a net, names what is
not heard, and says what the wall is. VERIFIED against last round's lists, run again:

| | Round six | Now |
| --- | --- | --- |
| The 37 new that do harm | 22 stopped, 14 through | 25 stopped, 11 through |
| What went from one side to the other | | the child with `cwd=`, the stream on the folder, the network name |
| The ten of intent | 9 through | 9 through |

The 11 are all on the page: a child of `multiprocessing` or with the path by its input or a variable, a star,
`cv2.imwrite` fetched before, `pyarrow`, `torch`, `lxml`, `sqlite3` twice, a file opened before.

**One form.** 21 spellings of one place, each by five steps (write, delete, a new folder, name away, another
program). 93 of these 105 changed the stack where nobody listened. **Under the guard none did** (MEASURED). Among them
the network by two names and in its long form, the volume by its number, `\\.\`, a point or a space at the end, a
stream, bytes, two junctions, a path from the drive's own place. 89 were told STOPPED. By `\\?\GLOBALROOT`, four, the
guard's own question fails: the step is not done, but the word is Windows' and not STOPPED.

One thing too strict: a program that is started with the name of a neighbour which begins as the stack does
(`stack-two` beside `stack`) is stopped, for the words are searched for the bare name. It harms nothing.

The row's guard: VERIFIED by reading, and `test_w_a_line` passes with it.

## 5. The sentences

The two of round six are gone, each with a test (VERIFIED; both pass here). I read every message of the four
files that speaks of deleting, of what is left and of "as it was". Two more, both small:

**Sentence 2.** `test-bench-withstack.py`, last lines: "left for you to delete, **with no shot in it**: (folder)". It
is printed always, and nobody looks. MEASURED after my run: 729 files called as shots are lay in it, one of them
a whole one. They are drawn, and the folder is the test's own, so nothing real can go. But it is just the
kind of sentence that this round takes away, and it is false. Say: "left by this test, with drawn shots in it".

**Sentence 3.** `withstack_make.py`, `shots_changed`: of a shot that was unpacked, "It is the same shot under another
name: pack it again". That tells a reader to change a capture. Its neighbour was mended in this round; this one was
forgotten. Say: "Packed again it is the shot that was kept".

## 6. The merge of main

- **`closed.py`:** it is main's file, letter for letter, and so is `whole.py`. The lane had nothing of its own in it.
  Git met one conflict, in the hints of the first screen (VERIFIED, by the merge made again).
- **The first screen:** 45 lines (MEASURED), all names, "drafts," and "render (a whole stack under a switch)" stand.
- **The four hints.** I asked 12 plain questions for the four calls. The right one came first in 9 (MEASURED). "The dark
  parts look grainy" has `noise_in` second, "how strong should the finish be" has `drawing` third, and "compare with the real
  frames at full size" gives `look`, which is no wrong answer. No two calls are now taken for each other in a way that does harm. On the screen
  alone `drawing` says least: it stands near `outline`, and both sound like lines. If one hint comes back, that one:
  "drawing (detail that was lost)". And "price (what each costs)" speaks of an "each" that went with `arms` (ARGUED).
- **The search.** Asked on both trees by the same program: main and lane both 164 sure, 136 of them right; 173 of 232
  first names; 214 among the first three (MEASURED). The code of the search is untouched (VERIFIED). Newly in doubt:
  "delete kept windows and free disk space" and "where should I look first"; the first name is right in both. Two others
  went from doubt to sure. "Open a raw file from a nikon" was told to be outside and is a doubt now.
  The lane took four of its own ways of asking narrower until no kept question was lost, so 136 is no proof of
  the new pages; that is what the ten questions that nobody learnt from are for.

## The lane's sets here

`test-bench-withstack.py` without a program: 92 ran, 90 pass, one skipped, **one failed through my own fault**: I had
left two working folders in the scratch that serves as its place for temporary files, and the test asks that nothing is
left there. They taken away, it passes. But so it will fail on any PC where a call was ended by force, and it runs
`clear_home` on whatever lies among the caller's temporary files. It should set `TEMP` to a folder of its own.
`test-help.py`: 81 ran, 65 skipped, none failed.

## By hand in round seven

196 lines by hand in six files `r7-*.py`, against 25 calls of the bench in them. The first result that one command
repeats (`r7-paths.py`) came after 4 minutes. No program was stopped, nothing ran on the card.

# Round eight: head `c62df09da`

**NOT YET, for one false word (point C).** The call can say that the recipe is laid when it was not laid and
its files were taken away again. The mend is two words in lines that are there. I tried it: 8 of 8 wrong cases
are right then, and the lane's 14 tests of this part pass. With it, and nothing else changed: MAY MERGE AS CLOSED CODE,
without another reading.

**A new road: NO.** (`BENCH_MEASURED` in `whole.py` is still open. It is main's.)

The mend of the retry itself is right. Made stacks in my scratch; programs `r8-*`.

## A. Touches

Eight, no ninth: lines 116, 132, 154, 177, 181, 193, 194, 227 (counted anew from the source; MEASURED).
`look.laid` only reads: with Python's own listener on seven ways through it, it listed a folder and opened files with
`r`, and the stack was as it was, times too (MEASURED). Its file has no call that writes (VERIFIED).

## B. Every end of the retry

For both renames, with a true or a made refusal. MEASURED:

| End | Cases | The stack afterwards |
| --- | --- | --- |
| Refused for ever, error 5 or 32 | 4 | as it was, every name, byte and time |
| The clock runs out inside a slow refusal, and the last try is refused | 2 | the same |
| The same, and the last try succeeds | 2 | the recipe, whole; the old time |
| Two refusals, then error 112, 1117, 19, 183 or 3 | 10 | as it was |
| Two refusals, then Ctrl+C | 2 | as it was |
| The laying's own process killed while it tries | 2 | the old time. `.part-` with its list stays, and the text where it was named. `take_back` took all of it, then the same recipe went in |

So after a kill something does stay until the next `keep_recipe`. That is not new, and no program can clean after
its own end.

## C. What the refusal says: FAILS

`look.laid` asks whether the `.part-` folder is gone. But it is asked **after the cleaning, which has just taken that
folder away.** So it answers "gone" for every failed laying. If then a folder of somebody else lies at the recipe's
name, the call says: "Windows called the last step refused, and it was done all the same. The recipe mix is laid".
MEASURED, 8 of 8, and none of them was laid:

| What happened | What it says |
| --- | --- |
| An empty folder comes to the name, before the first or the second try | is laid, "but not all in it is what was written" |
| A full one, the same | the same |
| One with the same bytes, the same | is laid, "whole: each of its 14 files was read again" |
| A full one, and error 5 for ever | is laid, "but not all ..." |
| The disk is full while it writes, long before the last step | is laid, "but not all ..." |

It needs somebody who makes a folder of that very name in `recipe/` meanwhile, so it is rare. But it is the
dangerous way round: who reads it believes that his recipe is kept, and it is gone. Round seven's word was wrong
the harmless way.

The other way round I found no case: done but called refused, by 5, by 32 and by the last try, is told as laid
(MEASURED, 3 of 3).

**The mend,** no line more, so no number in the head moves:

    gone, left = not os.path.lexists(part), _back(root, part if mine else None, wrote, first, made)
    ...
    if isinstance(why, OSError) and gone and (there := look.laid(part, at, wrote)):

And a test: a folder of somebody else at the name, and the word "laid" is not in the refusal.

## D. The tests against planted faults

| Planted | Told by |
| --- | --- |
| Tries once | five tests |
| The clock asked after the try, as in round seven | `test_o_a_try_that`, by its made clock |
| `last` set after the try | the same, and the list of the head |
| Ten seconds for two | the same, and `test_o_who_never` |
| `laid` never asked | `test_o_a_last_step` |
| **Never ends** | `test_o_a_try_that` **hangs**: its made clock runs on for ever. I ended it after 240 s; it had taken 0.7 GB by then. `test_o_who_never` alone tells it, in 27 s, but the set never comes to it |

None passes by waiting alone: the one that decides has a made clock. The hang is a fault of the test, not of the code, and
no condition: let `rename` in it raise an `AssertionError` after 200 tries.

## E. How long a person waits

A reader who never lets go, the true Windows, 75 layings: **2.3 s at the most for the whole laying**, 95 to 99 tries, the
slowest single refusal 0.06 s; the stack was as it was each time (MEASURED). It cannot spin: it waits 0.02 s between tries, and
one try alone may begin after the two seconds.

No slow refusal came to me. With the author's slowest, 3.9 s, one rename can take 2 + 3.9 + 3.9 = **about 10 s**, and both
together about 20 (DERIVED). Windows gives no bound for one refusal that I know of, so there is none in truth (UNVERIFIED).

## F. The five small mends

All five are there and the old words are gone (VERIFIED). The fifth, the wrong word after a done rename, is what brought
point C.

## G. The one test, many times

With a true program named, though this test uses the lane's stand-in and never starts it, so no card was needed. MEASURED:
**50 times alone, 0 failed; 50 times beside four busy cores, 0 failed.** That is 600 layings, each refused first and laid
then. The slowest single refusal was 0.02 s alone and 0.22 s beside the load. The old rule would have refused none of these
either, so these counts do not show that the mend was needed; only the made clock does.

I did not run the whole sets on this head. The author does.

## By hand in round eight

182 lines by hand in five files `r8-*.py`, against 28 calls of the lane's own code. The first result that one command repeats
came after 2 minutes. I ended one program, my own test run that hung, and my own busy loops and killed layings, each by its handle.

## After round eight: `cbe3481d5`

**MAY MERGE AS CLOSED CODE. No new road.** Both commits were read whole (`d2d732401`, `cbe3481d5`), nothing else in the product
changed. My 11 cases of point C are right now, the nine tests of these lines pass here (MEASURED). Still eight touches at the
same eight lines (counted anew): `gone` and `wrote` only ask.

**Does `and wrote` ever hide a true "laid"? No** (VERIFIED). `laying.json` is the first file on every way, with the first
recipe and beside an older one. Who comes to the last rename has passed it, so its name stands in `wrote`, and nothing takes
a name out. If its own opening fails, nothing was written and nothing can be laid.

**The case that is left: somebody touches our `.part-` folder in mid-laying.** MEASURED, ten ways. The sentence is false
there, and one is worse than the author thought:

| What he does | What the call says | True? |
| --- | --- | --- |
| Takes it away and puts his own folder at the name | "it was done all the same. The recipe mix is laid, but not all in it is what was written ... Look at it" | no: the last step was never done |
| Gives OUR folder the recipe's name himself, after 4 of 14 files | "is laid, **whole: each of its 4 files was read again**" | no, and it does not send him to look |
| The same, when all files are written | "is laid, whole" | yes, in effect |

It does not hold up this merge. It needs a hand in a folder that nobody may touch, within the seconds of a laying, and only
drawn stacks can be laid into. **It must go before the door is opened for a real capture.** A mend was tried in a copy
(`r9-mend.py`) and gave no false word in these ten ways and the 11 before:

- `and gone and wrote.keys() >= files.keys() and (there := ...)` in the place of `and wrote`: asked only where every file was written.
- The words of `look.laid`, true whoever's folder it is: "The last step was called refused. A folder mix lies there all the same,
  and it is the recipe, whole: each of its 14 files was read again", or "... and it is not what was written: ... Look at it".

## After round eight, the mend: `d81dfa0c4`

**MAY BE TAKEN. No new road.** In the product it is my mend and nothing more (VERIFIED, `git diff f8f43a2c3 d81dfa0c4 -- scripts/bench`):
one line of `withstack_lay.py`, my two sentences in `withstack_look.py`, and the first line of that function's docstring. Eight
touches, counted anew, in 299 lines. My 21 cases ran on this commit itself (`r9-lay.py`) and **none says a false word** (MEASURED):
eight give the plain error of Windows and claim nothing, four stop on a file that is gone and claim nothing, five say "it is the
recipe, whole", four say "it is not what was written ... Look at it". The 18 tests of these lines pass (MEASURED, 945 s on a
loaded PC, so no timing).

**"It is the recipe, whole", when another hand gave the name: it may stand.** It says what lies there, not who put it there. It
is said only where every file had been written and each was read again and is the same, byte for byte. The sentence before it,
"The last step was called refused", is true too. The person has nothing to do in that case, so he need not hear more.

Of this lane nothing of mine is owed any more. The list "Owed before ONE real stack may be written" stands, less its first line.

## The person's own temporary folder: `8981ffc88`

**MAY BE TAKEN, as closed code. No new road.** `withstack_lay.py` is the same file as before, byte for byte, so still eight touches.
Probes: `r11-a.py`, `r11-b.py`. The 21 tests `test_v_` pass (MEASURED). Of the commits below it, the words were skimmed and the
changed tests read; `test-help.py` was not run here.

**Is it that one folder? Yes** (MEASURED). Refused as before: `Local` above it, the home, both drive roots, the Temp of `Default`,
`Public` and Windows, a folder in it that holds shots, a link in it to a folder above captures, a home or an `AppData` or a `Temp`
that is a link, and the true folder behind each such link. Nine ways of writing its own name were known for it, the short one too;
the long form and the network name are refused, which is the safe side. Twelve variables set elsewhere, `USERPROFILE` among them, did
not change whose home the token names. Not tried: another person's token, a drive letter made by `subst`.

**Can a call touch what it did not make there? Not that I found** (MEASURED). `clear_home` met seven strange folders under our kind
of name: shots with a list that was right in all, shots one step down, a list that leads out, a link to captures, a list through a
link, no list, the list of another. It took none, named each, and took the one that a call had truly left. Four things that stood
at our made-up name before us (a folder, a folder of shots, a file, a link) stayed as they were, and the call was refused. No stage, picture or
working folder can be laid into a folder of shots there. A stack that lies there itself gets its recipe, and nothing else changes in it.

**Where it is too wide.** It holds for `BENCH_HOME`, `BENCH_STORE`, `BENCH_KEPT`, `BENCH_LOCKS` and `BENCH_MEASURED` too. Nobody
needs that, and the README's "a call writes there only into a folder that it makes new, by a name drawn by lot" is then not true: with
`BENCH_HOME` there, an empty folder `local` was left (MEASURED), and `BENCH_KEPT`, "one that is never cleared", may lie in a folder
that Windows clears. It touches no capture. The mend is `not (what in ('TEMP', 'TMP') and _for_everybody(real))`. Tried in a copy:
keeping and running go through with TEMP there, nothing in it changes, and the others are refused.

**The words help** (MEASURED): refused, did what they say, called again in the same program and got through, with `BENCH_STORE` and
without; the folder above the captures stayed as it was. But they do not say where the empty folder may lie. One that was made
beside captures is taken, for only what lies IN it and ABOVE it is looked at. "Make an empty folder, away from all shots, and name
it" closes that.

**The branch for other systems: take it out** (ARGUED). An exemption from a guard should not be shipped unrun. A recipe is laid on
Windows alone, so it would help `run_recipe` and `clear_home` only. `/tmp` is everybody's there, not this person's, and on a Mac it
is a link, so there it would not hold in any case. The safe default is no exemption, and now the refusal says what to do.

## The three mends, and the folder between two captures: `05636cbd3`

**MAY BE TAKEN, as closed code.** The diff was read whole: the three mends and nothing more in the product, and `withstack_lay.py` is
the same file, byte for byte. Only TEMP and TMP are let through; the words say "away from all shots"; elsewhere than on Windows no
folder is let through. The 21 tests `test_v_` pass, and `r11-a.py` and `r11-b.py` give the same as before, but that `BENCH_HOME` is
now refused in the person's temporary folder, as it should be (MEASURED).

**An empty folder between two captures: old, not new.** `cbe3481d5`, `8981ffc88` and this commit all take it, for TEMP and for
`BENCH_HOME` (MEASURED, `r12.py`). Round six wrote down the same limit for two steps above captures.

- **What protects a real folder of captures today:** the name `StrehlCaptures` anywhere in the path (MEASURED), and the desktop's own
  places, by `closed.refuse`, for `BENCH_HOME`, `BENCH_STORE`, `BENCH_KEPT` and `BENCH_LOCKS`, not for TEMP (VERIFIED). **What does
  not:** a folder of captures with another name has the words alone.
- **The worst that I found is small.** Keeping, running and clearing with both places between two captures changed no file and no
  time of either, nor the time of the folder that holds them; an empty `local` stayed in the person's own new folder (MEASURED).
  **It is no run to the desktop** (VERIFIED): that reads its runs from the receiver's list, `runs.json` (`capture-client.rs`,
  `registered_runs`), and never lists the folder. The import browser shows one more place without shots. "Stack everything" goes in,
  and takes for a stack only what holds RAWs; the bench's own hand lays down none. What is left: for the time of a call 4 to 5 GB less
  on the disk that a capture may be writing to (DERIVED), and a person who tidies up by hand beside captures.
- **A look at the neighbours: rightly not added** (ARGUED). It would refuse every scratch place beside a copy of a stack, for a harm
  that was not found.

**The stated limit is enough**, for closed code and for the open door too. Before the door opens, no code is owed for it, but one line in
the written word for the one stack: which TEMP and which `BENCH_HOME`, on a path that holds no captures, best on another disk. And one
sentence of the README is not true: "between them, where the desktop looks for runs". It holds up nothing.

## The guard lets `pace.py` make its programs: `fd4a0055c`, by the lane of the whole jobs

**THE LINE MAY STAND.** Read: the diff of `withstack_make.py`, of `pace.py` and of the test set, not the rest of that lane. Probe: `r13.py`,
the same cases on main (`91160f9f9`) and on this commit. The whole set of the stack recipe (101 tests, one skipped) and
`test_whoever_listens_for_programs_hears_of_ours` pass (MEASURED).

**Does the guard judge each program as before? Yes** (MEASURED). Seventeen cases gave the same verdict on both: a word of the stack, in
capitals, from beside, in one line of text, by `shell=True`, by `executable=`, standing in the stack, `let` for this one and for
another, `render.watched`. Only a log in the stack is refused sooner now, by the bench's own look. `_Born` runs Python's own code up
to the one call, so `subprocess.Popen` is told as ever, and then `_winapi.CreateProcess`. **There the net is even tighter:** what
Python 3.12 itself tells there is not the words but a stray sign, `\x02`; `pace._make` tells the true ones.

**Is each start told, also one that fails? Yes** (MEASURED). No such program, no such folder, and Windows saying no at each of the three
calls: the words were told before anything was made, a word of the stack was stopped each time, and the stack was as it was.

**Can a recipe's own code use it? No** (VERIFIED). A row runs in a process of its own: `ctypes` and `_winapi` are refused there by name,
the bench is not loaded, and Windows has taken its right to write. This line is not asked there at all.

**Can other code in the calling process? Yes, if it means to, as before** (MEASURED). Who writes `__name__ = 'bench.pace'` gets
`CreateProcessW` now, and got `CreateFileW` for writing before; who asks for `GetProcAddress` gets everything, before and now. So
it is a net and no wall, as it says of itself. **One mesh is wider:** `pace._job()` gives back an object in which `CreateProcessW` lies
ready, and any file may call it from there without a word to the guard. On main that was stopped.

**Two mends, tried together in a copy** (my cases, the author's test and the 13 tests `test_a_` and `test_w_` pass; MEASURED):

1. `pace.py`: drop `api.CreateProcessW.argtypes = ...` from `_job`, and in `_make` take `begin = api['CreateProcessW']`, with its `argtypes`,
   and call `begin(...)`. By `[...]` Python keeps nothing, so nobody finds it lying ready.
2. `withstack_make.py`, **an old gap, on main too, and not this lane's:** Python's own `_winapi.CreateProcess`, called by hand, was let
   through with a word of the stack, for of its words only that stray sign is told. `multiprocessing` starts its programs so. Stop that event where
   the caller is neither `subprocess` nor `bench.pace`: `event in STARTS or event == '_winapi.CreateProcess' and
   _who('').f_globals.get('__name__') not in ('subprocess', 'bench.pace')`, before the branch that judges the words.

Neither holds up this merge: the door is shut, and nothing in the bench does either today (VERIFIED by search). Both should be in before it opens.

## The two mends of the guard: `4997adae1`

**BOTH MENDS AS WRITTEN**, and nothing else in the product (VERIFIED, whole diff read). In `r13.py` what `pace._job()` hands out and Python's
own `_winapi.CreateProcess` by hand are now stopped, and the stack is as it was; every other case has the verdict that it had (MEASURED). The
author's three tests of this and the 13 tests `test_a_` and `test_w_` pass (MEASURED); the whole set was not run again here.

**The one failure that was open: Windows says no to `CreateProcessW`.** The stand-in of the probe now answers to `[...]` too. The words are told
first, by both events, then the plain error of Windows comes, and the stack is as it was; with a word of the stack it is stopped before
(MEASURED). A first form of the stand-in asked Windows from the probe's own file, and the guard stopped that, as it should.

What a line that means to can do is as before: wear the name `bench.pace`, or ask for `GetProcAddress`. A net, and no wall.
