# Studies

A study is a finished thing made of one photograph: a star chart of a beetle's glints, a sheet that
floats in depth, a film that no camera took. Each is saved here with the program that made it and a
small picture of what came out. One photograph goes in, one study comes out, so each can be made again
of every animal of a collection, one by one.

```
python scripts/studies.py                                     all of them, a line each
python scripts/studies.py "a beetle as a night sky"           the nearest, in your own words
python scripts/studies.py star-chart   its card: what it shows and needs, on whom it ran
python scripts/studies.py star-chart --master my-beetle.tif   made of your photograph
```

In a script the same is `studies(...)`, after `from bench import *`. `studies('star-chart', on=S)` takes
the files from a photograph that `stack(...)` opened. The search of the shelf finds studies as well:
`python scripts/bench "a beetle as a night sky"`. Before you read a card, look at
`studies/<name>/preview.jpg`.

## Open on mine

Each file goes in under its name, such as `--master`, and `words.toml` says what each name means and how
a photograph comes by it. The study writes into a new folder: `--out`, or one in `BENCH_STORE`. It never
writes over a file.

- **It was made.** The call names the files, the line that has to stand under the picture (what was
  captured, what was computed, what was drawn), and what the program measured of itself.
- **The photograph lacks something.** The call says what it is and what would give it, and ends with 3.
  A crossed pass can only be captured; a depth map is one more render away. That answer is a result too.

**Memory.** The card says the most that its runs held. The call refuses when this PC has not that much
and 8 GB more, and ends the program should it pass 6 GB: "was not made" and the number 4 say that, and
later it may work. A master is read in strips. A JPEG, a PNG or a packed TIFF has to be unpacked whole.

**Trust.** A study is a program, and a stranger's program can do whatever you can. What this house wrote
runs, as long as it stands at `studies/<name>` and its text is the one in `own.txt`. Any other waits,
wherever it lies: read every file that the refusal names, ask your person "Trust the author?", and write
down their answer in their own words: `python scripts/studies.py --trust FOLDER "what they said"`. It
holds for that text on that PC.

Every study runs as a clean copy: its own files that the fingerprint covers, and the shared files that
`own.txt` signs, such as `kit.py`. A program cannot reach its page, its preview, a compiled file or a
neighbour of its folder by looking beside itself. That is no cage: a program that you let run can open
any file by its path.

**Which way up.** A finished picture is taken as it lies. A file of the merge (a master, its depth map,
a kept window) lies as the sensor did: the study turns it once to the left, for a camera that lay on its
side. For a level camera add `--turn 0`. A study that uses height also asks which end of the stack was
nearest to the lens: the last plane, unless `--lens_at=first` says otherwise.

**The ground.** Most studies look for the animal by themselves, and that needs a dark ground. On a light
one give `--outline`: a picture of the same size that is white where the animal is.

## Beside a photograph, and all on one page

Opened on a photograph with `studies(name, on=S)`, a study gets a folder of its own in the bench's own home, the
folder that `BENCH_HOME` names: `studies/<the photograph>/<the study>-1`, then `-2`. It holds what was made, the
program as it ran, and `version.json`: of which photograph, in which state, by fingerprint. The photograph and
its folder are not touched. The design's own place, beside the photograph, lies among the shots or in the
library, and waits for the word of its person. Without `BENCH_HOME` a study goes where it went before.

```
python scripts/studies.py --view                    one page over all studies made, and every kind there is
python scripts/studies.py --again FOLDER OUT        makes one again, with its own kept program
```

The page opens from disk, runs no program and asks no network. It says of each study whether its photograph is
still there and unchanged: *of an older version*, *gone*, *not where it was*, or *cannot be looked at*. Each new
study writes the page anew. A finished page of a study is linked, never shown inside it.

## The studies

*Carries over* counts the kinds of animal that a study was made of, each by itself, where somebody
looked at the result and would keep it. *Tied to its animal* says that nobody has seen it work on a
second one.

Each row comes from one run, by the number that the run was given, and counts for the present text of
the study alone. Somebody who wants to can forge a number, and a changed `kit.py` takes no row away: the
count is a record kept with care, and no proof.

<!-- the table: python scripts/studies.py --write -->
| Study | What it answers | It takes | Made of |
| --- | --- | --- | --- |
| [rooms](rooms/README.md) | Many pictures found inside one: small frames of one animal, hung like a room of paintings. | master | carries over: 4 subjects: green scarab, Cyphogastra, black jewel beetle, dragonfly |
| [slices-by-height](slices-by-height/README.md) | The animal pulled apart into slices by height, like panes of glass one behind the other. | master, depth | carries over: 4 subjects: Cyphogastra, black jewel beetle, green scarab, dragonfly |
| [star-chart](star-chart/README.md) | The glints of a beetle as a chart of stars: each at its place, as large as it is bright, in its own colour. | master | carries over: 4 subjects: Cyphogastra, green scarab, black jewel beetle, dragonfly |
| [cut-in-light](cut-in-light/README.md) | The animal cut into a black sheet as thousands of grooves: under one lamp it hangs behind the sheet, at its depth. | master, depth | carries over: 3 subjects: Cyphogastra, black jewel beetle, green scarab |
| [silver-under-ink](silver-under-ink/README.md) | A print that turns with the hand: silver under the glints, ink over all, and each glint fires at its own tilt. | master | carries over: 3 subjects: dragonfly, green scarab, black jewel beetle |
| [stack-of-lines](stack-of-lines/README.md) | The whole stack as lines: each line is one position of the focus, filled with the photograph. | master, depth | carries over: 3 subjects: Cyphogastra, black jewel beetle, green scarab |
| [through-its-eye](through-its-eye/README.md) | One animal as its own kind would see it: in the few hundred points of a compound eye. | master | carries over: 3 subjects: black jewel beetle, green scarab, Cyphogastra |
| [compass-beetle](compass-beetle/README.md) | A beetle for one evening: a sheet of A4, a hand compass and a lamp, and it floats behind black acrylic. | master, depth | carries over: 2 subjects: Cyphogastra, green scarab |
| [labelled-plate](labelled-plate/README.md) | A plate as in an old book: the animal large, its parts named at the sides, hairlines that never cross. | master, places | carries over: 2 subjects: Cyphogastra, green scarab |
| [light-cut-open](light-cut-open/README.md) | The light itself, cut open from the side: every glint is a beam that narrows, crosses and spreads again. | planes | carries over: 2 subjects: green scarab, black jewel beetle |
| [one-on-the-other](one-on-the-other/README.md) | One animal in the shape of another, and the grid that says how the two bodies differ. | master, places, other, other-places | carries over: 2 subjects: Cyphogastra, green scarab |
| [portrait-of-the-lens](portrait-of-the-lens/README.md) | The lens draws itself: many glints out of focus, laid on each other, are a picture of its opening. | planes | carries over: 2 subjects: black jewel beetle, green scarab |
| [pour-of-focus](pour-of-focus/README.md) | Sharpness poured over the animal like water: it starts at one place and runs over the skin to every limb. | planes | carries over: 2 subjects: green scarab, black jewel beetle |
| [still-that-shivers](still-that-shivers/README.md) | A still that shivers: merges that are all as likely as the photograph, one after the other, and its error bars. | planes | carries over: 2 subjects: black jewel beetle, green scarab |
| [taken-apart](taken-apart/README.md) | The animal taken apart like a watch: every limb drawn out from the body, with a hairline back to its place. | master | carries over: 2 subjects: green scarab, Cyphogastra |
| [two-eyes](two-eyes/README.md) | Two views from inside one lens: a pair for crossed eyes, a red and cyan picture, a film that sways. | planes | carries over: 2 subjects: green scarab, black jewel beetle |
| [bent-mirrors](bent-mirrors/README.md) | Each pit of a shell is a bent mirror: its glint is a line through focus, and then a line at right angles. | planes | tied to its animal: black jewel beetle |
| [finger-page](finger-page/README.md) | A page that is answered with a finger: it paints which of two captured lights rules where. | master, crossed | tied to its animal: Cyphogastra |
| [ink-and-varnish](ink-and-varnish/README.md) | Two plates for a print whose glints are real: the body in ink, the shine alone in clear varnish. | master, crossed | tied to its animal: Cyphogastra |
| [the-making](the-making/README.md) | How the picture was made: its versions as panes of glass, one behind the other, each with what it changed. | versions | tied to its animal: Cyphogastra |
| [two-lights](two-lights/README.md) | Turn the polariser after the capture: from mirror light alone, through the photograph, to matte light alone. | master, crossed | tied to its animal: Cyphogastra |

<!-- the end of the table -->

**Whose pictures these are.** The previews are the owner's photographs of his own animals. They are not
under the MIT or the Apache licence of the code: all rights in them stay with him.

## The form

A folder with four files, and no more than its program needs beside them:

| File | What it holds |
| --- | --- |
| `study.toml` | The card. `answers`: one line. `shows`: what one sees. `needs.files`: what it cannot do without, `needs.helps`: what it may take, both in the words of `words.toml`. `from`: the author, the record, the first animal. `unsure`: where it may mislead. `licence` for the program, `rights` for the picture. `ran`: a row for each animal. `cost.memory`: written by the call below, never typed |
| `make.py` | The program. It takes `--word FILE` for each word of the card, its own numbers as `--name=value`, and `--out`. It holds no path of anybody's disk and no place on one animal. When the photograph lacks something it prints `LACKS: ` with a sentence and ends with 3. It leaves `made.json`: the files, the line that has to stand under them, its numbers |
| `README.md` | At most 60 lines: what it is, how to make it, its numbers, how it tests itself, where it is weak, where it comes from |
| `preview.jpg` | What its person chose: 200 KB and 1600 pixels at the most, nothing in it but the picture |

Never a capture, never a master, never a picture at full size: all previews together hold 3 MB at the
most. A program needs numpy, scipy, cv2, PIL, tifffile and psutil at the most. What makes it faster, as
torch on a graphics card, is imported under `try`; the study runs without it, and `cost.faster` on the
card names it. `kit.py` has what nearly every program needs: reading a picture of any kind in strips,
the animal's outline, its height, words, films, and the end.

A study that tests itself says so in its numbers, beside a control that must fail. One that shows
something nobody captured says that on the picture.

## Add one

1. Write the four files. Begin with a study that takes the same files, and `import kit`.
2. `python scripts/studies.py --own NAME` signs its text, if this house wrote it. A shared file, as
   `kit.py`, is signed in the same way: no study runs while one of them is changed and not signed.
3. Open it on its first animal and look at what came out. Then `python scripts/studies.py --ran NAME
   FOLDER "green scarab"` writes the row and the memory onto the card. One run gives one row, and a
   changed program needs new runs.
4. Open it on a second animal. If you would keep the picture, write that row as well; if not: `python
   scripts/studies.py --ran NAME FOLDER "dragonfly" tried "its wings are clear, so ..."`.
5. `python scripts/studies.py --write`, `python scripts/shelf.py --write`, and `--check` for both.

`--check` holds every study to all of this, and looks for paths, names of captures and places on one
animal.

## What was not brought over

These were made in the same rounds (`experiments/agent-toolbox-4/`) and are no templates yet:

- **How thick the film on the shell is** (`wild-matter`): it needs the camera's own colour curves and
  the spectrum of the lamp. The numbers in that record belong to one lamp.
- **A wing taken off its animal and laid flat** (`wild-peel`): it needs an outline by hand, and a heavy
  fit of a mesh. `one-on-the-other` keeps the part of it that carries over.
- **The lens worked out from its glints** (`wild-stars`): the fit needs a scale. `portrait-of-the-lens`
  keeps the picture and leaves the numbers out.
- **A pose that the animal never had, a foot that it lost** (`wild-form`, `synthetic`): the joints were
  typed for one beetle. It is also the one kind that shows what was not there.
- **Faults planted to see who finds them** (`invent-agent`): `hunt` and `plant` stand on the shelf.
- **Dust found by two lights** (`invent-physics`): that stands on the shelf.
