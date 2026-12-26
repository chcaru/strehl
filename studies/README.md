# Studies

A study is a finished thing made of one photograph: a star chart of a beetle's glints, a sheet that
floats in depth, a film that no camera took. Each is saved here with the program that made it and a
small picture of what came out. One photograph goes in, one study comes out, so each can be made again
of every animal of a collection, one by one.

```
python scripts/studies.py                                     all of them, a line each
python scripts/studies.py "a beetle as a night sky"           the nearest, in your own words
python scripts/studies.py star-chart                          its card: what one sees, what it needs, on whom it ran
python scripts/studies.py star-chart --master my-beetle.tif   made of your photograph
```

In a script the same is `studies(...)`, after `from bench import *`. `studies('star-chart', on=S)` takes
the files from a photograph that `stack(...)` opened. The search of the shelf finds studies as well:
`python scripts/bench "a beetle as a night sky"`. Before you read a card, look at
`studies/<name>/preview.jpg`.

## Open on mine

The files go in by their words, and `words.toml` says what each word is and how a photograph comes by
it. The study writes into a new folder: `--out`, or one in `BENCH_STORE`. It never writes over a file.

- **It was made.** The call names the files, the line that has to stand under the picture (what was
  captured, what was computed, what was drawn), and what the program measured of itself.
- **The photograph lacks something.** The call says what it is and what would give it, and ends with 3.
  A crossed pass can only be captured; a depth map is one more render away. That answer is a result too.

**Memory.** The card says the most that its runs held. The call refuses when this PC has not that much
and 8 GB more, and ends the program should it pass 6 GB. A program reads a master in strips, never
whole.

**Trust.** A study is a program, and a stranger's program can do whatever you can. What this house wrote
runs, as long as its text is the one in `own.txt`. Any other waits: read its `make.py`, ask your person
"Trust the author?", and write down their answer in their own words: `python scripts/studies.py --trust
FOLDER "what they said"`. It holds for that text on that PC.

## The studies

*Carries over* counts the kinds of animal that a study was made of, each by itself, where somebody
looked at the result and would keep it. *Tied to its animal* says that nobody has seen it work on a
second one.

<!-- the table: python scripts/studies.py --write -->
<!-- the end of the table -->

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
2. `python scripts/studies.py --own NAME` signs its text, if this house wrote it.
3. Open it on its first animal and look at what came out. Then `python scripts/studies.py --ran NAME
   FOLDER "green scarab"` writes the row and the memory onto the card.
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
