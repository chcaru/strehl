# Review of the shelf's cards that run

By the reader of branch `impl/tb-shelf-run` at 5cd521d40, who wrote none of it. All was run again on the
same kept windows, with the pair of programs built from main at 9deea64dc. The programs of this review
lie in `probes/`. Every number here is MEASURED by one of them unless it says otherwise. What a picture
shows is this reader's own judgement, in native px and at 3 to 8 times.

## Verdict

**Merge after the mends below.** Nothing bars once they are in. No program runs that nobody has signed,
and this reader signed only what was run again, looked at in native px and found without a harm of its
own.

| Mend | What exactly |
| --- | --- |
| 1 | The count in the record: 18 becomes what the table below says, or both counts stand side by side |
| 2 | A row with the harm on the cards of `roll-off`, `dust-list`, `glint-ring`, `legend`, `like-these` |
| 3 | The control of `referee`: "blurred, 0" is no evidence and goes out. See *The referee* |
| 4 | NOT OFFERED lifts only by a row of the PRESENT text that ended well and names a start. See *The mark* |

Mend 4 may follow the merge if none of the six spoilers is signed before it is in.

## The 18, looked at

All 18 ran again from their cards. **135 of 135 files have the bytes of the author's runs.** The numbers
stand. The eye does not agree with them everywhere: **11 of the 18 did it**, 6 did not or brought a
fault of their own, and 1 showed nothing.

| Card | Did it? | What one sees |
| --- | --- | --- |
| soft-floor | yes | the ground goes black with a soft edge; on the beetle, which shows no ground, dark skin is dimmed |
| haze | yes | the film is gone, veins and scratches come back; its old harm is told in the offer |
| pit-range | yes | flat hard patches in the pits are gone, drawing is back. A faint sleeve stands round the hairs on the black ground, 2 to 4 of 255 codes at white 1. The card says that it lifts the ground |
| light-map | yes | the darker wing case comes up, no edge |
| detail | yes | sharp, the line leads to the place |
| spotlight | yes | soft on every side |
| pointers | yes | names readable, no crossing. The lines do run over legs and body, and the card says "never cover the animal". The claw was typed 25 px beside the claw |
| compare-parts | yes | five parts told; see *Planted faults* |
| plant | yes | hairs laid in are found again; see *Planted faults* |
| square-count | yes | none on both, and none seen; see *Planted faults* |
| referee | yes | .887 and .93 for the merges as they are; its control was void |
| **roll-off** | **no** | flat cyan folds become flat white plates with a border, up to 93 codes from one px to the next; in the scarab's glints hard white specks, up to 58. "No light over white is left" is true by construction |
| **dust-list** | **no** | the beetle is clean. On the dragonfly the crumb is gone, and near-black specks and a smear stand on the vein where it lay, seen in native px by a blind reader too |
| **glint-ring** | **no** | the dark teeth are gone. It draws straight pale seams, one px wide and up to 18 px long, 26 and 27 codes high, in empty dark skin. Four more are weaker |
| **legend** | **no** | the bar is right. "200 µm" is written with an EMPTY BOX for the µ on both pictures: the typeface has none |
| **like-these** | **no** | all of the gold, and 55 % of what it takes lies over 4 px off any gold: wide patches of dark skin. On the dragonfly it had missed already |
| **focus-chosen** | **no** | two of three. On the scarab it takes a shot that is blurred there, and all drawing is lost, without a word |
| split | nothing shown | the run is `light * 2`, at every percentile to the last digit. A run at one stop cannot show what the card says |

Of the nine that the author counts out, six were looked at here (`ground`, `lay`, `even-planes`,
`lantern`, `peel-glow`, `mend`). They are as the author says.

![The plates that roll-off makes, twice](probes/plates-of-roll-off.png)
![The seam that glint-ring draws, seven times](probes/seam-of-glint-ring.png)
![What dust-list leaves on the vein, six times](probes/specks-of-dust-list.png)
![The box in the place of the micro sign](probes/box-of-legend.png)

### Planted faults

`probes/measures.py` plants faults in the real windows, where the author's plants were in made ones.

- `square-count` finds 5 of 5 and 20 of 20 square glints on both animals, at their places. But of 20
  thin ROUND rings it calls 11 square on the scarab and 1 on the dragonfly. On a made skin a ring of 4
  or 5 px counts in 14 to 25 of 40, one of 7 px or more in 1 of 40 at most. The author's test holds the
  one of 7.
- `compare-parts` names a part that is .25, .5 or 1 stop lighter with its stops, to .01. A hard patch of
  40 px is seen from 12 codes, a patch that is soft over 8 px never, as its text says. The same picture
  twice: nothing.
- `plant` asks for a stronger hair as grain is added: 1.071, 1.073, 1.078, 1.104, and it finds the
  strong ones.

### The referee

`probes/referee.py`. The author's control says that the same merge, blurred, holds 0. **The same merge
NOT blurred holds 0 as well**, all 575 cells of it, because the second picture came from a run's
`before.npy`, and that is in a screen's colours. In the camera's own colours the tool is right: .887,
and .802, .678 and .375 when it is blurred by .6, 1 and 2 px. So whoever runs `--run referee WINDOW OUT
light=before.npy` is told that a good merge holds nothing. The text asks for the camera's colours, and
nothing checks.

## The offers

`probes/offers-and-harms.py`, over all 3,992 kept questions, with every program signed in a copy.

- None of the six that the cards call spoilers is offered. They are held back 634 times, with the harm.
- Every tool whose CARD tells a harm is offered with one in the same line. Only the first is printed
  there.
- **Three that harmed in these runs would be offered with no harm named:** `roll-off` 57 times, `legend`
  36 and `dust-list` 29. `glint-ring`, 58 times, would name another harm than its seams. Mend 2 cures
  all.
- The rule hides no tool that works: all six were looked at in native px, and all six did what their row
  says.
- **As this branch stands, with five more signatures, only the ten signed tools are ever offered**, in
  1,075 of the questions. Nothing that nobody has read is offered, and each that has a harm on its card
  says one.

### The mark, and what lifts it

NOT OFFERED goes by three roads on which nobody looks at a picture (`probes/signature.py`, 5):

1. a remark is added to the program, and somebody signs the new text;
2. one word on the row is changed, *tried* in place of *taken out*;
3. a row more is typed, that it was kept, with no picture named.

After each, "make the background black" gets `ground` again. `--check-cards` says nothing of the three.
The harm still stands in the offer line, so a user is told. Mend 4 closes the first and the third.

## The signature

`probes/signature.py`, on a copy with git.

- The branch that wrote a program cannot sign it. The same writer can from a branch of another name, or
  after changing `wrote` on the card. `--signed main` lists both rows and marks neither. A name stays a
  claim, as the author says. It holds an honest agent and no other.
- One line more in a signed program: `--run`, `use()`, `use().on` and `shelf(picture)` all refuse it.
- What the card says may be changed under a signature: its answer, its harms, its places. The program
  that runs stays the one that was read. `margin`, `from.main` and `form` are caught by `--check`.
- An unread program never ran, by its name, with `--anyway`, as a gift of the same name, or among all
  tools at once.
- A study runs by its own list, `studies/own.txt`, whose rows the maker writes. That is the rule of an
  earlier step and is as it was. A changed study refuses (`test-studies.py`).
- A folder that `PYTHONPATH` names is heeded by the first process of `scripts/shelf.py`, before it
  starts the clean one: a `subprocess.py` there ran. Whoever sets it owns the shell. Small: take that
  folder off `sys.path` before the imports.

## Private words

`probes/private.py`, eight words of this reader's own: a dated folder, a person, a place, a telephone
number, a key. They stood in every field, name and program of a kept recipe, in the names of a picture
and its folder, and round two studies.

- Rows, cards and what `put` prints: none, with one way in. `subject=` takes any few plain words, so a
  person's name typed THERE goes into the row on one's own shelf, and is printed. Typed by the person
  who asks. Open.
- A run of a card: none in its five files, none printed.
- What a study makes: none. Its `version.json` holds the picture's path and the page its file name. Both
  lie in the person's own folder, and are what they are for.

## The hidden pairs, line A6

**A6 is not tried.** 28 pairs were read by one fresh reader: of 25 that differ 15 right, 4 wrong, 6
cannot tell; without five pairs that leaked, 10, 4 and 6 of 20. Of three true placebos all were "cannot
tell". The same place came up in several pairs, one "placebo" had moved px, and places seen once are
three. So the number says nothing either way. One result is worth keeping: the reader named a harm on
the "after" of all six spoilers, in 8 of 8 pairs, and on `roll-off`, `dust-list` and `focus-chosen` as
well.

**It need not be read before the merge.** After the merge only signed programs run or are offered, and
each of the five new ones was looked at in native px. An untried A6 costs knowledge and no picture. The
record has to say "not tried, the first set was spoiled". The clean set follows: four decks for four
fresh readers, no place twice in a deck, a run in one deck only, the side by lot, two placebos a deck
checked to the byte before they are dealt, one white and one file size for all, and the question
unchanged.

## Signed, and not

**Signed (5):** `detail`, `light-map`, `plant`, `compare-parts`, `spotlight`. Read whole, run again,
looked at.

| Not signed | What would change it |
| --- | --- |
| roll-off | a fade that keeps the drawing of the fold, and no step at its border |
| dust-list | what is laid may not go under the darkest light of the ring round the crumb |
| glint-ring | the straight seams out of the drawn ring, which is the engine's; the card tells them until then |
| legend | a typeface that has µ, or `um`; and a test that no letter is the empty box |
| pointers | the same typeface: é, ♂ and µ in a name are empty boxes. "Never cover the animal" off the card |
| like-these | what a touch takes held against the light as well as the colour |
| focus-chosen | refuse, or say so, when the chosen shot is blurred at the spot, and ask for `plane=` |
| referee | refuse a second picture that is not in the camera's colours |
| square-count | thin round rings under 7 px on `fails_on`, and in the test |
| pit-range | the sleeve round the hairs as a harm on the card. The nearest of these to a signature |
| the nine | as the author has them |
| mix, crumbs-two-lights, strikes, hot-sites | never run on a real start |

Signed before and not touched here: `split`, `pure`, `soft-floor`, `haze`, `look-b-deep`. For `split` a
run with other values than one stop is owed. `look-b-deep` was not run here, by the author or by this
reader. `pure` dulls the sheen of the wing, and its row says so.

## At the end

MEASURED on 5cd521d40, one at a time, with the same pair of programs. `test-shelf.py` ran once more
after the signatures:

- the first screen has 45 lines; `asked.py taken --against main`: none lost; `shelf.py --switches`:
  well, and no word of a file changes; the toolbox's `check.py`: exit 0
- `test-shelf.py` 95 tests, both times, `test-studies.py` 66 with 1 skipped, `test-bench.py` 27,
  `test-bench-guards.py` 64: all well
- `checks/lines.py`: `haze` on both and `pit-range` are the bench's own merge with these lines, to the
  byte. Its line for `glint-ring` was not read here
- `shelf.py --check` names the 22 programs that nobody has signed, and nothing else
- `shelf.py --signed main`: 5 new, each in a commit of its reader's own

The name in `read.txt` is `tb-review-shelf-2`: the shelf takes no name with the word *run* in it, which
is the last word of this lane's own. Everything beside the kept windows, whole pictures and made input
was left alone: no whole render, no fill, none of the later studies.

**Two numbers.** About 500 lines of Python by hand, for some 45 calls of the bench: the tests of
measures, of offers and of the signature have no call. About half an hour to the first result that
another could repeat (ESTIMATED, no clock was kept).

## The mends, read at 0eb0c8c80

**Nothing in them bars the merge.** All was tried on the tree that this branch and that head give
together, which has no conflict, or on that head with the five signatures laid in.

- **The signatures hold.** No signed program and none of their cards changed. All ten stand.
- **The new control of `referee` can fail.** On the scarab it gives .887, .887 and then .802, .678,
  .375; on the dragonfly .93, .93 and then .826, .676, .341. It ends with 1 for a merge in a screen's
  colours, for a tool that does not heed what it is handed, for one that always says 0, and for one that
  likes blur.
- **Of the three roads that lift the mark two are closed**: a remark with a new signature, and a typed
  row that names nothing it ran on. One word on the row still lifts it. The harm stays in the offer
  line, the eight are unsigned, and `checks/harms.py` names the change once the row is in its base. No
  bar.
- **The ways of asking that went out** still find their call first, all four, and so do eleven of twelve
  new ways of this reader's own. The search now calls two of them a guess: "which studies are of an
  older version of the picture" and "which of my studies are out of date". One new way finds `put`
  second: "the shelf should learn what I used without my typing it".
- With the ten signed, 1,067 of the 3,992 questions get an offer, and only of those ten. `asked.py
  taken`: none lost. `test-shelf.py`: 96 tests, well. The first screen has 45 lines.
- `--signed` heeds no merge commit. The rows of `read.txt` have to come in by the commit that made them,
  98bb75a3c, and not by path in a merge: else they read as nobody's.

## The figure of the search on the joined tree, 09b390530

**Accepted at .935 (158 of 169), as a told miss.** Main had .946 (158 of 167), and the page pulled apart
.940 (158 of 168). MEASURED with `probes/cliff.py`: 158 are right in all three, and so are 517 first
names. The shelf lane alone keeps main's 158 of 167.

The 169th is "is there room round the animal", of the build set, whose right call is `peek`. Its first
name is `crumbs`, wrong, on every tree. No call of the shelf takes it. What moved is the voice:

| Tree | `crumbs` | Voiced as |
| --- | --- | --- |
| main | .47213 | a doubt |
| main and the shelf lane alone | .47371 | a doubt |
| main and the page pulled apart | .49937 | a doubt |
| that, and 1 call of nonsense | .50224 | sure |
| that, and the shelf lane's 16 lines as nonsense | .49995 | a doubt, by .00005 |
| that, and the shelf lane | .50096 | sure |

It is the same cliff at .5, and the other lane brought the question to its edge. One call of words that
nobody asks for tips it further than this whole lane does. The lane's new lines as nonsense do not tip
it by themselves. The rest is that `put` no longer says "for the next animal", and so the word *animal*
weighs a little otherwise. No one line of the lane, left out, makes it a doubt again. That is no loss to
mend.
