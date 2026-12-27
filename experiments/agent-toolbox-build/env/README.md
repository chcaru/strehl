# The toolbox's Python, pinned

Lane `tb-env`, ledger row `agent-toolbox-env-2026-12-27`. Labels: MEASURED, VERIFIED (read in the code
or in a package's own data), DERIVED, ARGUED, UNVERIFIED. Python only. All of it is author-run until an
independent reader has read it.

## What was wanting

The bench ran on this PC by what happened to be installed. No file said what it needs. On another PC the
first line typed gave an `ImportError` and no help.

## What there is now

| Piece | What it does |
| --- | --- |
| `scripts/bench/requirements.txt` | The Pythons that fit, 13 packages, versions, import names |
| `scripts/bench/pins.py` | Reads that file when the bench starts, and says in one sentence what lacks |
| `python scripts/bench python` | The page: what to type, and what of the list is here |
| `scripts/test-bench-env.py` | 18 tests; they hold the list to the imports and to the packages |
| `take-out.py`, beside this file | Takes 54 things out, one at a time, and sees a test fail for each |

Where something lacks, the command line prints this and ends with 1. MEASURED, in a fresh environment
out of which tifffile was taken again (path shortened here):

    The bench needs tifffile, which this Python (...\venv\Scripts\python.exe) lacks: type
    ...\venv\Scripts\python.exe -m pip install tifffile==2026.5.2

`import bench` in a script raises the same sentence as an `ImportError`. Any other fault of an import is
shown whole, with its traceback.

## The brief said three packages and Python 3.11. Both were too low

- **Seven packages, not three.** The bench also imports psutil, Pillow, scipy and fontTools. Other
  programs and tests in `scripts/` import six more: imageio, rawpy, ExifRead, pypdfium2,
  websocket-client and playwright. MEASURED by a walk over 159 files.
- **Python 3.12 to 3.14, not 3.11 and newer.** The tifffile of the list asks for 3.12, and four files of
  the bench have f-strings that only 3.12 reads: `judge.py`, `photograph.py`, `remake.py`, `renders.py`
  (MEASURED by a walk over their tokens). At the other end numpy, scipy, Pillow and rawpy have no built
  wheel for 3.15.

The first round said "3.12 or newer". The independent reader found that this is untrue on 3.15, and that
the sentence for an old Python led nowhere. The span was then held against the pins twice:

- **By the packages' own data**, in a test, without a network. The oldest Python is the newest that
  any `Requires-Python` asks for: 3.12, by tifffile. The newest is what all those packages name whose
  wheel is built for one Python alone: 3.14, by numpy, scipy, Pillow, fontTools and rawpy.
- **By the package index.** MEASURED: `pip install --dry-run --only-binary=:all: --python-version V
  --platform win_amd64` finds the whole list for 3.12, 3.13 and 3.14, and not for 3.11 (tifffile) or
  3.15. For 3.15, asked one by one, numpy, Pillow, scipy and rawpy are not there.

A Python outside the span, at either end, is now refused, and told how to go on:

    The bench runs on Python 3.12 to 3.14, and this one is 3.15 (its path). Get Python 3.12.10 from
    python.org and type once  py -3.12 -m pip install -r scripts/bench/requirements.txt  and then
    always py -3.12 in place of python:  py -3.12 scripts/bench

It names 3.12.10 because the sets ran on that one. That they pass on 3.13 and 3.14 is UNVERIFIED.

PyMuPDF, whose licence is the AGPL, is installed on this PC. Nothing imports it, it is not in the
list, and a test fails if either changes. The licences that the 13 name are BSD, MIT, Apache 2.0 and
the like (VERIFIED for 12 in their own data; ExifRead names none there). The wheels of OpenCV and
rawpy carry FFmpeg and LibRaw inside. Nothing is shipped with Strehl here: a person's own pip fetches
them.

## Choices

- **A start asks for all seven, though it loads five.** Pillow and fontTools are loaded by some calls
  only. One line to type, once, and no call that stops in the middle of somebody's work: that is worth
  two small packages. ARGUED, and the reader holds the same. The page says so in plain words, and a test
  measures which two they are. The other six packages are told on the page and stop nothing.
- **Another version of a package is no refusal.** Nobody has tried other versions, so nobody knows that
  they fail. To refuse would push a person to change a Python that other programs use. ARGUED. The page
  names each version that differs. One test fails there: what the sets say on such a PC is not said of
  the list.
- **A Python outside the span is a refusal**, because the install from the list fails there.
- **The sentence names only what lacks**, so that typing it leaves the rest alone. The page has the
  line for the whole list, and says how to keep your own Python as it is.
- **The line starts the right Python.** Where `python` would start another one, its path is given. A
  path with a space stands as PowerShell wants it, with a word on cmd beside it.

## What the check costs

MEASURED, five runs in one process each, beside other work: 1.4 to 1.6 ms to load `pins.py`, 1.1 to
1.8 ms to run it. `import bench` takes some 700 ms. The packages are looked up and not loaded; a test
holds that. The page alone asks for versions, which takes 5 to 8 ms for the seven.

## Each test, and what made it fail first

`python experiments/agent-toolbox-build/env/take-out.py`: 54 of 54 failed without what was taken out,
and passed with it. MEASURED. The first round had 20, chosen by me; the reader chose 8 others, and 4
passed unseen. So this time the checks were counted first: `pins.py` has 16, `__init__.py` 1,
`__main__.py` 2 and the page 11. **All 30 are now taken out, and a test fails for each.** The count is
mine. The rest of the 54 are lines of the list and the walk of the test itself.

| Test | Taken out or put in |
| --- | --- |
| the list holds what is imported, no more | a line gone; a line too many; `import zarr` in a script |
| every line is read | a line without its import name |
| a new import is seen anywhere | the walk in functions, by `import_module`, near files, own files |
| **the Pythons are those of the packages** | 3.11, 3.13 and 3.15 as an end; tests run on 3.11.9 |
| **the sets run with the versions of the list** | numpy 2.3.0 in the list |
| a missing package is named | the check; its place before numpy; name, version, `and`; the exit of 1 |
| **a Python that does not fit is told so** | the check; each end; the last that fits; the `py` number |
| **the line is for the Python that runs** | the path; no `python` at all; a space; the system |
| an old Python can read that far | `match`; `tomllib` too early; **an f-string of 3.12** |
| any other fault is shown whole | the command line takes every `ImportError` for its own |
| a folder left behind is no package | the look at where it lies; no such name; no spec |
| **what is here is told by its version** | the look; the word for another package |
| the six, and other versions, stop nothing | all 13 asked for; versions compared |
| the check loads nothing heavy | an import in place of the look |
| plain words open the page | the words; capitals; a question mark; package names; the card |
| the page says what is here | each of its states; the span; how to start |
| **the page says which a start loads** | five of seven |
| the first screen is one screen | two lines more; the word `python` gone from it |

In bold is what came after the review. The reader's four that had passed unseen are the path, the `py`
number, the f-string and the version of numpy.

## A fresh environment

`python -m venv` in a scratch folder, then `pip install -r scripts/bench/requirements.txt` with its
Python and nothing else. MEASURED:

- Before the install the bench named all seven and ended with 1. After it the first screen had 45
  lines.
- Pip brought three more by itself: pyee, greenlet and typing_extensions, for playwright. They are not
  pinned, because nothing here imports them.
- Without a program: `test-bench-env.py` 14, `test-bench-gaps.py` 75 (4 skipped), `test-studies.py` 55
  (1 skipped): pass.
- **`test-bench-compose.py` failed at first**, 3 of 67. On Windows the `python.exe` of such an
  environment only starts the real one, and three tests measured the memory of the starter. They now
  count what it starts too. 67 pass (3 skipped), there and in this PC's own Python. The bench's own
  guard on a study counted that already (VERIFIED in `studies.py`).
- A TIFF packed with LZW or JPEG cannot be read there: tifffile wants imagecodecs for it. This PC has
  it by chance. Nothing imports it, so it is not in the list, but the page says so.

## The sets

MEASURED, without a program, on this PC's own Python, with main e5cbce773 merged; skipped in brackets:

| Set | Tests | Set | Tests |
| --- | --- | --- | --- |
| env | 14 | gaps | 75 (4) |
| finish | 14 (2) | remake | 27 |
| lost | 19 | whole | 56 |
| measure | 27 | judge | 61 (2) |
| compose | 67 (3) | arms | 78 (1) |
| p1 | 69 (35) | test-bench | 27 |
| m1 | 43 (21) | shelf | 66 |
| guards | 64 | studies | 55 (1) |
| help, pages only | 27 | history | 64 (26) |
| history-file | 8 (1) | | |

All pass. The two sets of the history had the program `strehl-history` of main 6fb285dc6, for without
one they cannot run. The shelf, the studies, the finishes and the design are sound by their own
checks. After this run one row of the page and the measure in `test-bench-compose.py` changed; env,
compose and help were run again and pass. In the first run the shelf's set had two errors. They came
from my runner, which gave it a relative path; with a whole path it passes.

## What is not known

- No other Python was at hand. The old and the new ones are made: the number is changed in a program
  of its own. The test of the old grammar does not see a `with` in brackets. UNVERIFIED on a real
  3.10, 3.11 or 3.15.
- That the sets pass on 3.13 and 3.14, or on any system but Windows, is UNVERIFIED. By the reader's
  dry runs Windows on ARM and an older Intel Mac have no wheel of this OpenCV; the check does not say
  so.
- No set covers `hotpixels.py`, the only user of rawpy and ExifRead. `crops.py`, the only user of
  imageio, is started by `test-history.py`, but only to refuse where no engine is named. The versions
  of these three are those installed here, and no more is known.
- The walk does not see an import inside a text that is handed to another Python.

## For a recipe that travels with its stack

This list is not enough for it; the reader's point 9 says why. Such a recipe needs, beside the
versions: a hash for each file, also of the packages that these bring; the exact Python with its last
number, its installer and the system; the wheels themselves, about 99 MB for the seven and 142 MB for
all, if it is to outlive the package index, best kept once in a shared store by their hash; and a
check of the output, a hash or a bound, for only that says that the picture came back. Another
processor may give other last bits (ARGUED). Wheels that are handed on bring the duties of the LGPL
with them, for FFmpeg and LibRaw.

## What I wrote by hand

64 lines in four throwaway scripts: a first walk (20), f-strings that only 3.12 reads (23), the cost
of the check (9), packed TIFFs in the fresh environment (12). And 26 lines of shell to run the sets
with the guard and the scratch folders. No call of the bench should have done these, but for one: **a
call that runs the test sets with scratch folders and a memory guard and prints one line a set**. The
root has such a script of its own, and I wrote mine again.
