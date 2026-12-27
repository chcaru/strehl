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
| `scripts/bench/requirements.txt` | The least Python, and 13 packages with version and import name |
| `scripts/bench/pins.py` | Reads that file when the bench starts, and says in one sentence what lacks |
| `python scripts/bench python` | The page: what to type, and what of the list is here |
| `scripts/test-bench-env.py` | 14 tests; they hold the list to the imports |
| `take-out.py`, beside this file | Takes 20 cures out, one at a time, and sees a test fail for each |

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
- **Python 3.12, not 3.11.** The tifffile that is installed here asks for 3.12 (VERIFIED in its own
  data), and four files of the bench have f-strings that only 3.12 reads: `judge.py`, `photograph.py`,
  `remake.py`, `renders.py` (MEASURED by a walk over their tokens). A test holds the least Python to
  what each package asks.

PyMuPDF, whose licence is the AGPL, is installed on this PC. Nothing imports it, it is not in the
list, and a test fails if either changes. The licences that the 13 name are BSD, MIT, Apache 2.0 and
the like (VERIFIED for 12 in their own data; ExifRead names none there). The wheels of OpenCV and
rawpy carry FFmpeg and LibRaw inside. Nothing is shipped with Strehl here: a person's own pip fetches
them.

## Choices

- **Only the seven stop the bench.** They are what `scripts/bench` itself imports, at once or later. A
  missing one would otherwise show in the middle of somebody's work. The other six are told on the page.
- **Another version is no refusal.** Nobody has tried other versions, so nobody knows that they fail. To
  refuse would stop work that may be sound, and would push a person to change a Python that other
  programs use. ARGUED. The page names each version that differs.
- **The sentence names only what lacks**, so that typing it leaves the rest alone. The page has the
  line for the whole list, and says how to keep your own Python as it is.
- **The line starts the right Python.** Where `python` would start another one, its path is given.

## What the check costs

MEASURED, five runs in one process each, beside other work: 1.4 to 1.6 ms to load `pins.py`, 1.1 to
1.8 ms to run it. `import bench` takes some 700 ms. The packages are looked up and not loaded; a test
holds that. The page alone asks for versions, which takes 5 to 8 ms for the seven.

## Each test, and what made it fail first

`python experiments/agent-toolbox-build/env/take-out.py`: 20 of 20 failed without the cure and passed
with it. MEASURED. I chose those 20 myself.

| Test | Taken out or put in |
| --- | --- |
| the list holds what is imported, no more | a line gone; a line too many; `import zarr` in a script |
| every line is read | a line without its import name |
| a new import is seen anywhere | the walk looks at the top of a file only |
| the least Python is enough | 3.11 in the file |
| a missing package is named | the check |
| an old Python is told so | the check |
| an old Python can read that far | `match` in `pins.py`; `tomllib` before the check |
| any other fault is shown whole | the command line takes every `ImportError` for its own |
| a folder left behind is no package | the look at where a package lies |
| the six, and other versions, stop nothing | all 13 asked for; versions compared |
| the check loads nothing heavy | an import in place of the look |
| plain words open the page | the words; the card of the search |
| the page says what is here | the version of the list shown as the one here |
| the first screen is one screen | two lines more; the word `python` gone from it |

Three of the 20 were wrong at first: one did not fail, because Python's own check of older grammar
does not see a `with` in brackets, and two failed for a reason of their own. They were rewritten and
run again.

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

All pass. The two sets of the history had the program `strehl-history` of main 6fb285dc6, for without one
they cannot run. The shelf, the studies, the finishes and the design are sound by their own checks. After
this run one row of the page and the measure in `test-bench-compose.py` changed; env, compose and help
were run again and pass. In the first run the shelf's set had two errors. They came from my runner,
which gave it a relative path; with a whole path it passes.

## What is not known

- No older Python was at hand. The old one is made: the number is changed in a program of its own. The
  test of the old grammar does not see everything, as said above. UNVERIFIED on a real 3.10 or 3.11.
- Anything newer than 3.12.10, and any system but Windows, is UNVERIFIED.
- No set covers `hotpixels.py`, the only user of rawpy and ExifRead. `crops.py`, the only user of
  imageio, is started by `test-history.py`, but only to refuse where no engine is named. The versions of
  these three are those installed here, and no more is known.
- The walk does not see an import inside a text that is handed to another Python.

## What I wrote by hand

64 lines in four throwaway scripts: a first walk (20), f-strings that only 3.12 reads (23), the cost
of the check (9), packed TIFFs in the fresh environment (12). And 26 lines of shell to run the sets
with the guard and the scratch folders. No call of the bench should have done these, but for one: **a
call that runs the test sets with scratch folders and a memory guard and prints one line a set**. The
root has such a script of its own, and I wrote mine again.
