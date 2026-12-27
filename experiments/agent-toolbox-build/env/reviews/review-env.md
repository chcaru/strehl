# Independent review of lane `tb-env`, commit 28c93e25c

Python only, no program, no fold. Probes and logs lie beside this file. Every command ran with `env.sh`
(scratch folders, four threads). ROOT is the review's own worktree.

## Verdict: NOT AS IT STANDS

One defect, and it is in what the build is for: the words for a newcomer. The mend is a few words in
`requirements.txt`, `pins.py` and the page, with a test. All the rest holds.

**R1 (must). "Python 3.12 or newer" is not true upward, and the sentence for an old Python leads to a
dead end.**

- The newest Python is 3.15 (endoflife.date: 3.15.3). The seven have no wheel for it. MEASURED:
  `pip install --dry-run --only-binary=:all: --python-version 3.15 --platform win_amd64` ends with
  "No matching distribution found for numpy==2.4.4" (`wheels.log`). PyPI's list for numpy 2.4.4 and
  scipy 1.17.1 stops at cp314 (`pypi.log`). Without `--only-binary` pip would try to build them from
  source; whether that works on a PC with a compiler is UNVERIFIED.
- The sentence says "get a newer one from python.org and type  py -3.12 -m pip install ...". Who takes
  3.13, 3.14 or 3.15 there has no `py -3.12`. MEASURED for the like case here: `py -3.13` says "No
  suitable Python runtime found" and ends with 103.
- After the install, `python scripts/bench` still starts the old Python, and the same sentence comes
  again. The sentence does not say to start the bench with the new one. DERIVED from `pins.ready`.
- On 3.15 the check lets the Python pass, and the sentence for missing packages then gives a line that
  finds no wheel. DERIVED.
- A mend: say "Python 3.12, 3.13 or 3.14" in the list and on the page; let the check read the upper
  number too and say it plainly; in the sentence name one version to get, and end with how to start the
  bench (`py -3.12 scripts/bench`). For 3.13 and 3.14 wheels of all 13 exist (MEASURED, dry run); that
  the sets pass there is UNVERIFIED.

**R2 (should). Four removals of mine pass the whole set** (`takeout.log`, MEASURED):

- the line always says `python`, not the path of this one (the record claims that choice; no test);
- the number behind `py -`, made nonsense (R1 would have been seen by such a test);
- an f-string that only 3.12 reads put into `__init__.py`: an old Python would then give a SyntaxError
  and no sentence. The author's test says that it cannot see this. It can: `fstrings` in `py312.py`
  finds it with the tokens, in some 20 lines;
- numpy in the list changed to 2.3.0. By design another version is no refusal, but then nothing says
  that the sets ran with the versions of the list. One line that prints the difference would do.

**R3 (small).** The path of a Python with a space is given as `& "..."`. That is for PowerShell alone:
cmd says "& was unexpected at this time" (MEASURED).
**R4 (small).** `pins.py` says that an old Python reads `__init__.py` "down to that call". It compiles
the whole file. The test does parse the whole; the words are wrong.
**R5 (small).** The page has "The bench does not start without:" but not the reason: two of the seven,
pillow and fonttools, are wanted by some calls only. See point 1.
**R6 (small).** The queries "set up", "how do I set up the bench" and "which versions" lead to `peek`
and `renders`; "setup" and "imagecodecs" lead nowhere. The queries that the brief named all work.

## The ten points

1. **The list: exactly right. MEASURED** (`walk.py`, my own walk: 161 files; also in functions, `try`,
   `import_module`, texts, and files that are not Python). 13 names, 13 lines, none more. PyMuPDF is not
   among them. The author's 159 files are these less the two new ones.
   **Not all seven are needed to START.** With the check taken off and one package at a time made to
   lack: without numpy, psutil, cv2, tifffile or scipy the import fails; without Pillow or fontTools
   the bench starts and prints its screen. MEASURED. So the check does refuse a start for two packages
   that some calls want: Pillow (`develop`, `compose`, `remake`, `shelf`, `studies` and others) and
   fontTools (faces and vectors, for `compose`). **I hold the author's rule to be the better one**
   (ARGUED): one line to type, once, and no call that fails in the middle of a job; both together are
   9.4 MB. The page should say so in one sentence (R5).
2. **Python 3.12: right. MEASURED** (`py312.py`). Four files have f-strings of 3.12: `judge.py` 916,
   `photograph.py` 226 (a backslash), `remake.py` 213, `renders.py` 274. tifffile 2026.5.2 asks for 3.12
   in its own data (VERIFIED), numpy and scipy for 3.11. No name of the library that came with 3.12 was
   found; `tomllib` and others need 3.11. All 161 sources parse when the parser is told 3.11. That
   proves that no new statement of 3.12 is there (`type X = int` is refused so). It proves nothing about
   f-strings: the same parser takes `f'{a['b']}'` when told 3.11. A real older Python: UNVERIFIED.
3. **The check: works. MEASURED**, by my own inputs. psutil and fonttools truly taken out of my
   environment: one sentence, exit 1, and its line, typed as it stands, mended it. A Python that calls
   itself 3.11 by a `sitecustomize`, on the real command line: the sentence, exit 1; its content is R1.
   A cv2 that is there and broken: the whole traceback. psutil 7.1.3 and websocket-client 1.8.0: the
   bench starts, exit 0, and the page says "here: 7.1.3". Cost, ten fresh processes each, beside other
   work: 1.7 ms to load and 1.4 ms to run, of 794 ms (medians, `cost.py`). Nothing heavy is loaded: its
   test fails when that is changed.
4. **The change in the compose test: a mend. MEASURED.** The old test fails 3 of 3 in a fresh
   environment, for it measures 0.00 to 0.01 bytes a dot, and passes in this PC's Python. The new one
   passes in both. With the cure out (`draw.STRIP` so large that a page is drawn whole) it fails in
   both, on the masks, at 43.2 and 43.1 against 40. A program with no children is counted as before (read).
5. **A fresh environment from the file alone: MEASURED.** Installed, `pip check` clean, 468 MB. judge 61
   (2 skipped), arms 78 (1), compose 67 (3), env 14: all pass. Also help, pages only, 27, in this PC's
   Python. This PC's own packages are the same before and after.
6. **The tests: MEASURED.** Eight of the author's twenty: each fails without its cure. Of eight of mine
   four fail as they should, four pass (R2).
7. **The page and the documents: VERIFIED but for R1, R4 and R5.** 45 lines. `AGENTS.md` does not differ
   from main. LZW and JPEG are refused by tifffile with the name imagecodecs; deflate, deflate with a
   predictor, and packbits are read (MEASURED, `packed.py`), and the engine writes deflate.
8. **Licences: none of the 13 is GPL or AGPL. VERIFIED** in the installed packages' data
   (`licences.log`). numpy BSD-3 and others; OpenCV Apache 2.0; tifffile, psutil BSD-3; scipy BSD;
   pillow MIT-CMU; fonttools MIT; imageio BSD-2; rawpy MIT; pypdfium2 BSD-3 and Apache 2.0;
   websocket-client and playwright Apache 2.0. ExifRead gives no name, but its text is BSD-3. Inside
   the wheels: FFmpeg under the LGPL (OpenCV), LibRaw (rawpy; built without the GPL demosaic packs, by
   its own flags), and GCC's runtime under the GPL WITH its exception (numpy, scipy). Pillow here has
   no libimagequant. That matters nothing for a tool that a person's own pip fetches. **It would matter
   if the wheels were put into a recipe folder that is handed on**: then the LGPL's duties come with it.
   PyMuPDF is neither pinned nor imported.
9. See below. 10. See below.

## 9. For a recipe that travels

The exact version fixes less than it seems to. The file has no hashes, so a changed or withdrawn file
is not noticed; three packages that playwright brings are not pinned, and two of them differ already (greenlet
3.5.6 in my environment and 3.5.1 on this PC; typing_extensions 4.16.0 and 4.15.0); a Python that is too
new finds no wheel (3.15); Windows on ARM has no wheel of this OpenCV, and an Intel Mac needs macOS 14
for it. Linux x86-64 and a Mac with Apple's chip have all 13 (dry run). The same versions on another
processor may still give other last bits, for OpenCV and OpenBLAS choose their code by the processor
(ARGUED). A recipe folder that is safe carries: the exact Python with its last number and the system; a
full list with hashes, also of what the packages bring; and, if it is to outlive PyPI, the wheels: about
99 MB for the seven and 142 MB for all, for one system and one Python, best kept once by hash in a
shared store and not in each recipe. The installer of that Python belongs there too. And it carries a
check of the output, a hash or a bound, for only that says that the picture came back. `remake` keeps
the Python and five versions already, in `made_with`; it should take its names from this one list.

## 10. The slip

`edit.py` in the author's scratch opens `scripts/bench/...` by a relative path and never says where it
is to run (VERIFIED). An agent's shell goes back to its starting folder between calls, and that is the
main checkout; so one call without `cd` was enough, and since the same file with the same text stands in
both, nothing complained. Its fifth script begins with `os.chdir` to the worktree: the habit came after
the slip. The rule that would have stopped it: a script that writes takes the root as its first argument
and ends if the root's name is not the lane's worktree. My own `takeout.py` does that in one line. A
guard needs no memory: lanes could start in their worktree and not in the main checkout.

## Not known

A real older Python; the sets on 3.13 and 3.14; any other system; a build from source on 3.15.

## Scratch, and what was refused

One clean-up of my own small files (`tmp`, `old`, `broken`, a few copies, about 4 MB) was refused by a
safety check. It was not tried again. They lie in my scratch. The fresh environment (468 MB) had been
deleted before that; `python -m venv` and the line of the page make it again. Nothing was refused in the
download.

## The two numbers

1. 156 lines in nine files beside this one, and some 40 typed at the prompt, against 0 calls of the
   bench in a program; its help was asked some 30 times. No call of the bench runs its own sets with
   scratch folders and a guard; the author, the root and I each wrote that.
2. About 40 seconds from the start file to the first result that one command repeats (`walk.py ROOT`),
   reading of the briefs before it not counted.

## The look at the mend

Commit 4e3044d33, the round `git diff 28c93e25c 4e3044d33`. **MAY MERGE.**

- **R1 is cured as I meant it. MEASURED**, on the real command line, with a Python that calls itself 3.11
  and one that calls itself 3.15: one sentence, exit 1. It gives the span, one version to get, the line
  to type once, and how to start the bench from then on (`py -3.12 scripts/bench`, which gives the 45
  lines here). A Python that calls itself 3.14 passes the check. It then fails inside scipy, because it
  is really 3.12 and lacks a module of 3.14: that is my stand-in and says nothing of the bench.
- **My four removals are all seen now. MEASURED** (`takeout2.py`, `takeout2.log`; 18 tests pass with all
  put back).
- **Of three new removals one is seen, two are not. MEASURED.** Seen: `< newest` for `<= newest`. Not
  seen: the list saying that the sets ran on 3.13.1 (the page and the sentence would repeat it, and
  nothing holds it to the Python that runs the sets); and the two headings of the page changed about, so
  that the six stand under "does not start without". Both are small, and neither holds up the merge.
- **The page says plainly why a start asks for all seven.** Its two names are the two that I measured.
- **No new sentence is untrue against the code (VERIFIED)**, nor against my own measures of wheels. One
  is short: in an environment of one's own, `py -3.12` starts the PC's Python and not that one (ARGUED,
  not tried). The page says elsewhere to use the python that lies in it.
- 45 lines. `AGENTS.md`, `crates` and `third-party` do not differ from main. help, pages only: 27 pass.

Not repeated by me: the author's 54 removals and its other sets. Still UNVERIFIED: the sets on 3.13 and
3.14, a real older or newer Python, other systems. Nothing was installed anywhere in this look.
