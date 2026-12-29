# Pass lines: shelf cards that run, rows from recipes, studies beside a photograph

Written before any program of this lane was run on a real window. Nothing here is changed after its
number was seen. A line that fails is written as failed. The base is main at 2e07d6ec9.

## Where it stands before

VERIFIED by reading the 36 cards and by `python scripts/shelf.py`: 5 of 36 have a file beside the card.
Four of them do something to light (`haze`, `pure`, `soft-floor`, `split`), and `look-b-deep` is advice to
read. The other 31 say one same sentence, "CANNOT RUN HERE: its code is tied to its first animal, or to an
engine that is gone", whatever the true reason is.

## Words

- **Runs**: one command, made from the card's name alone, takes a kept window or a picture and writes a
  picture of before and after with a record of numbers.
  `python scripts/shelf.py --run NAME START OUT [name=value ...]`
- **Another animal**: a kind of subject that is not the card's `from.first`.
- **Kept windows**: the green scarab (three places), the black jewel beetle and the dragonfly in the store
  of `tb3-window`, read only.

## Order

By how often use asked, from the hand-work lists of the picture lanes and from the rows of the cards:
first what several animals needed (outline, dust, mend, the light map, ground, glints), then what was asked
once, then what is only for a plate, then what works inside the merge.

| Group | Cards | How they would run |
| --- | --- | --- |
| 1, asked by several | `outline`, `dust-list`, `mend`, `light-map`, `ground`, `glint-ring`, `square-count`, `referee`, `plant` | a small program beside the card, or the call of the bench that does it now |
| 2, asked once | `compare-parts`, `peel-glow`, `roll-off`, `like-these`, `things-tree`, `hunt`, `lay` | a program cut loose from its first animal |
| 3, for a plate | `detail`, `legend`, `pointers`, `spotlight` | a program that draws on a picture |
| 4, in the merge | `focus-chosen`, `even-planes`, `lantern`, `fine-floor`, `pit-range` | through `replay` or `fold` of a window |
| Likely cannot | `crumbs-two-lights`, `mix`, `strikes`, `hot-sites`, `flake-rank`, `veil-seam` | no second pass, no shot at hand, or an engine that is gone |

The sorting is a guess (ARGUED). A card moves to "cannot" when its run fails, and never the other way by a
change of words.

## A. Cards that run

**A1. The count.** 28 or more of the 36 run, `look-b-deep` not counted as one that does something. The
count before and after is told with both names, and every card that still cannot is listed with its reason.

**A2. From the card alone.** Each card that says it runs is run in a new process by the command above, with
nothing read but its card, on a kept window of another animal. It must write its picture. The light must
hold no px that is no number, and a second run must give the same bytes of light.
*Must fail:* a card whose program is taken away, one whose text has a changed letter, and `veil-seam`.
*Twin:* a tool that needs a place on the animal and gets none asks for it by name, and writes nothing.

**A3. It does what the card says.** Each program has `small()`, a made input with the fault in it, where the
fault must fall by the share that the program itself names, and in the same input a part without the fault,
which must stay: no px of it may move by more than 1 % or by 1e-4 of the sensor's white, whichever is larger.
A program that only measures must tell two made inputs apart whose order is known.
*Must fail:* the same test with the tool replaced by one that gives its input back, and with one that blurs.

**A4. The harm stays.** Every `harmed`, `why`, `unsure` and `state` that stands on a card at the base stands
there afterwards, word for word. A tool that ran gets its new harm on its card too. Each program that changes
light has `harm()`, an input where it does harm, asserted.
*Must fail:* a card from which one harm was taken out.

**A5. No blanket words.** The sentence "tied to its first animal, or to an engine that is gone" is printed
nowhere. Each card that cannot run has one line of 160 signs or fewer that names the reason and what it would
need. *Must fail:* a card with no program and no such line does not pass `--check`.

**A6. A look.** I look at the picture of each run at native size and write what I see. Where the tool did
harm on the new animal, the row says `tried` or `taken out`, and not `carried`. *Placebo:* for each tool that
changes light, a place of the same window without the fault, beside the one with it.

**A7. No reader signs himself.** A program of this lane does not run for others before somebody else has
signed it. Until then the tests and runs sign in a copy, and the record says so.

## B. A row from a recipe

**B1. It says what was done.** From each of the two finishes, and from a recipe kept in a stack that a program
drew, one call writes: the kind of subject, the result, whether its person chose it, and the names of the
steps. Each step that a card of the shelf answers gives that card a row. A step that no card answers is named
as such. Against a list of the steps that I write by hand from the two `finish.toml`, before the call is
written: all of them, and none that is not there.

**B2. Nothing private.** Ten recipes, each with one plant: a path with a drive, a path of the network, a
folder dated as captures are, a shot's file name, an address of mail, the name of this PC's user, a place on
the animal, the capture's own folder name, a line end that would forge a second row, and a sentence that
speaks to its reader. Each gives a row without it, or is refused in words that do not repeat it. The file of
rows is searched for all ten. *Twin:* the same recipe without a plant loses no word.

**B3. No credit for a name alone.** A step whose function bears a tool's name and does something else gives that
tool no row. *Twin:* the tool's own function under another name does.

**B4. Once.** The same call again writes no second row. A recipe that changed writes one more.

**B5. Nothing is typed.** The call takes no sentence. What it does not know, such as the kind of subject of a
stack, it asks for by name, and refuses until it is told.

## C. Studies beside a photograph, and one view

**C1. Its folder.** A study opened on a photograph with BENCH_HOME set lies in that home, in the photograph's
folder. A home in a capture folder, in the library or in what the desktop keeps is refused, and nothing is
written. Without BENCH_HOME it goes where it went before. The folder of the photograph is the same afterwards:
names, sizes, times and fingerprints of its files.

**C2. The view.** One HTML file, opened from disk in a headless browser with no network. It lists each study
that lies in the home and each kind of `studies/`: the counts are compared with a list made by another way.
Every picture on it has loaded (its natural width is over 0). No address of a server stands in the file.
*Must fail:* the same check on a view with one picture taken away, and on one with a study missing.
*Twin:* a study without a picture is listed in words.

**C3. A photograph that is gone.** After its file is deleted its studies are still listed, under words that say
so. *Twin:* one that is there is not called gone; one on a disk that cannot be looked at is called neither.

**C4. Names cannot break it.** A photograph called with `<`, `&`, a quote and an umlaut is shown as it is
written, and no program in a name runs.

**C5. The twelve.** Each of the twelve later studies is held to `python scripts/studies.py --check`. One moves in
when it passes, was run through the bench on two kinds of animal, and I have looked at what it made. For each
that stays out: which rule, and what it would take. *Must fail:* one of them as it stands in the record today.
The previews of all studies together stay under the 3,000,000 bytes that the check allows.

## D. What must still hold

`python scripts/shelf.py --switches crates/strehl-cli/src/switches.toml`, then `--check`: "the shelf is sound".
`python scripts/studies.py --check`: "the studies are sound". `test-shelf.py` and `test-studies.py` pass, and so
does each set that the change touches. `asked.py taken` ends "None lost". The first screen keeps its 45 lines.
Ten plain questions of my own: how many find the right name among the first three, told as it comes.

Two numbers: lines by hand against calls of the bench, and the time to the first result that can be repeated.
