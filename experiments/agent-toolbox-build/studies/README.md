# Build step: the studies

The repository half of section 12 of [the design](../../../docs/proposals/2026-12-agent-toolbox-4.md),
begun early on the owner's word of 2026-12-25. What a study is, and how one is opened on another
photograph, stands in [studies/README.md](../../../studies/README.md) and is not repeated here. This
page holds how it was checked and what was learned. Every check below is author-run unless it says
otherwise.

Files: `studies/` (new), `scripts/bench/studies.py`, `scripts/studies.py`, `scripts/test-studies.py`
(new); `scripts/bench/shelf.py`, `scripts/test-shelf.py` (a study is found as a tool is found).

## What each was opened on

| Study | Kept | Tried, and why not kept | Lacked something | Memory |
| --- | --- | --- | --- | --- |
| rooms | green scarab, Cyphogastra, black jewel beetle, dragonfly |  |  | 1.01 GB |
| slices-by-height | Cyphogastra, black jewel beetle, green scarab, dragonfly |  |  | 0.76 GB |
| star-chart | Cyphogastra, green scarab, black jewel beetle, dragonfly |  |  | 1.12 GB |
| cut-in-light | Cyphogastra, black jewel beetle, green scarab |  |  | 0.8 GB |
| silver-under-ink | dragonfly, green scarab, black jewel beetle |  |  | 1.36 GB |
| stack-of-lines | Cyphogastra, black jewel beetle, green scarab |  |  | 1.11 GB |
| through-its-eye | black jewel beetle, green scarab, Cyphogastra |  |  | 0.82 GB |
| compass-beetle | Cyphogastra, green scarab | black jewel beetle: the frame cuts this animal, and the cut is drawn as if it were its outline |  | 0.55 GB |
| labelled-plate | Cyphogastra, green scarab |  | the others: no places named | 0.82 GB |
| light-cut-open | green scarab, black jewel beetle | dragonfly: the sensor was full at its brightest vein, and the heart of that beam has a false violet |  | 1.62 GB |
| one-on-the-other | Cyphogastra, green scarab |  | the others: no places named | 0.86 GB |
| portrait-of-the-lens | black jewel beetle, green scarab |  | the dragonfly: no lone glints where forty are the least | 2.55 GB |
| pour-of-focus | green scarab, black jewel beetle |  |  | 3.33 GB |
| still-that-shivers | black jewel beetle, green scarab |  |  | 4.29 GB |
| taken-apart | green scarab, Cyphogastra | black jewel beetle: the frame cuts its legs, so a rule finds little to take apart |  | 1.69 GB |
| two-eyes | green scarab, black jewel beetle |  |  | 3.03 GB |
| bent-mirrors | black jewel beetle | green scarab: its glints stand two and three together, and few of them show the two lines clearly | the dragonfly: 4 lone glints where a dozen is the least | 2.56 GB |
| finger-page | Cyphogastra |  | every other animal: no crossed pass | 1.55 GB |
| ink-and-varnish | Cyphogastra |  | every other animal: no crossed pass | 1.68 GB |
| the-making | Cyphogastra | green scarab: only three versions of it were kept, and the last step changed nothing that can be seen |  | 0.9 GB |
| two-lights | Cyphogastra |  | every other animal: no crossed pass | 0.92 GB |

Every row was written by `python scripts/studies.py --ran` out of a folder that the public call had
made, and somebody looked at the picture first. Four animals were at hand. Three studies are tied
because no second animal had what they need; `bent-mirrors` and `the-making` ran on a second one, and
nobody would keep that picture.

## What a photograph lacked

VERIFIED, each through the public call:

- `slices-by-height` with the green scarab's finished picture and its depth map: the picture was cropped
  after the merge, so the map does not lie on it. With the master it was made.
- `two-lights` with the black jewel beetle's finished picture: no crossed pass, and only a capture gives
  one.
- `two-lights` with one master given twice: "these two are lit alike, so nothing parts shine from skin".
- `light-cut-open` with a finished picture alone: no kept window.
- `labelled-plate` with a finished picture alone: nobody has named its places.
- `bent-mirrors` and `portrait-of-the-lens` on a wing of the dragonfly: too few lone glints.

## What the checks found

- **Two eyes** was smeared at first: a glint in focus lies at another depth than the skin round it, so
  the depth map had holes at each glint. A strong median of the depth cured that. The picture is moved
  in toned values, for the edges of glints rang black in linear light.
- **The still that shivers** refused to run at first, 60 sensor steps from the engine. The merge in
  numpy has no neighbours beyond the window, so its rim is wrong; inside the asked-for place it is
  within 0.08 of a step at 99 pixels of 100. It now compares and draws that place alone.
- **Taken apart** cut the tip of the abdomen off as if it were a limb. A limb is now longer than its cut
  is wide.
- **A page answered with a finger** was opened in a browser, rubbed by a script, and its answer painted
  by the study. The two pictures differ by 2 steps of 255 in the middle.
- **A fresh reader** (an agent that had not written any of it) read every page against the code and
  found 28 faults. The gravest: a copy of one of this house's studies in a stranger's folder ran that
  stranger's `kit.py` without a word, and a compiled file beside a program was read and never shown. The
  others were wrong or missing sentences, a number that did nothing, and options that only one kind of
  picture could take.

## What an independent review found

A second reader, who built none of it, read the first whole state and said: may merge after five small
mends. The author made the mends and the tests below. For the first four the new tests were run on the
code before the mends as well, and failed there. The test of the fifth was not run on the old code;
there the fault stands on the reader's own measurement.

| Finding | What it is now |
| --- | --- |
| A true copy of a study elsewhere in the repository ran a stranger's files beside it | Only `studies/<name>` is this house's own, and every study runs as a clean copy |
| `kit.py` and any other file put into `studies/` ran unsigned | Each shared file has a row in `own.txt`; a changed one stops every study, an unsigned one is never loaded, `--check` names both |
| Trust covered less than what ran: the page, compiled files, two folders with one mark; the question named `make.py` alone | The mark takes every file that is copied, with its name and length; the page and the preview are not copied; the question lists all |
| The count needed no runs: one run became five subjects, rows could be typed, an edit took none away | A run has a number, one run gives one row, only rows of the present text count, `--check` names the rest. A number can still be forged |
| `--out` as a new folder inside a capture or the library was taken | `render.refuse_place` is asked first |

The card is copied for a run as its table `needs` alone, and only that table is in the mark: other words
on it can be mended without a new run. The rows do not depend on `kit.py`: a changed kit asks for a
signature and takes no row away. After the mends all 52 runs were made again through the public call,
and the author looked at each picture; the verdicts are the same as before.

The author wrote down three questions for each study that a person might type, then mended the words
`also` of ten cards against those same questions. The study came first for 50 of the 63 before, and for
58 after; the other five bring it second. The questions stand in the test. Nobody else has typed any.

## Not done

- No second animal has a crossed pass, so `two-lights`, `ink-and-varnish` and `finger-page` are tied.
- Nothing was printed, cut, scratched or varnished: five studies are made for that, and say so.
- The places for the plates were typed by an agent that looked at the pictures. Nobody who knows beetles
  has read the names.
- The studies of `experiments/agent-toolbox-6/` are to be moved in when they are finished.
