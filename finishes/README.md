# Finishes

A finish is all that was done between a merge and the picture that its person chose: outline, hairs,
crumbs, the look. Each stands here with the programs that did it and with what is kept of the chosen
picture, so that the picture can be made again by one call.

```
python scripts/finishes.py                       which there are
python scripts/finishes.py green-scarab-a2       the card of one: its rows, its crumbs and hairs by name
python scripts/finishes.py --check               are they all sound?
```

```python
from bench import *                # scripts/ on sys.path, BENCH_STORE a folder with 6 GB of room
S = stack('PATH OF THE MERGE, master.tiff')
r = remake('green-scarab-a2', on=S, out='again.tif')
r.same                                           # True: every pixel is the chosen picture's
```

**What it cannot do yet.** There is one finish, of one animal. Its programs were written for that animal
and hold its places. Nothing here finds the outline or the crumbs of any other.

**Why not a tool, and why not a study.** The shelf's rules ask that a tool or a study holds no place on
one animal, so that it carries over to the next. A finish is made of such places. So it has a folder of
its own, and its line stands in the same index: `python scripts/bench "retouched"` finds it.

## On another merge of the same animal

A better merge has the same animal in the same place, with other light in places. `remake` holds it
against the chosen picture and stops where it does not fit. It stops before anything is written, and
asks about all the places in one answer:

| Asked | Why |
| --- | --- |
| `missing x,y` | a part that the chosen picture shows and that is black here, 60 px large or more, with 2 px of grace |
| `outline x,y` | light beyond the chosen outline, more than 2 px outside it and 60 px large or more |
| `crumb x,y`, `hair x,y`, `stain x,y` | one that is found and was not in the chosen picture, or was and is not found |
| `source x,y` | the place that a crumb was filled from is not clean here, or what lies there is not what lay there: likeness under .97 |
| `place x,y` | what lies under a fill is not what lay there: moved by over 1 px, or likeness under .97 |

First come the places that nothing can be taken from: they are missing, or have to do with a fill.
Then come the others in the order of what they change in the finished file, the most first, each with
its codes of 255. The answer names pictures of all of them, `.sheets` of the error, six places on
each, three times as large as they are and with the same numbers: on the left as `let` leaves the
place, on the right as `take` does, or with that crumb left unfilled, there with the chosen outline as
a line. Most of the last ones are dark on black and hard to see. Answer all in one call. Each answer
has its reason; the place, the reason and what was asked stand in the record beside the file.

**What nobody is asked about.** A fault of the merge inside the animal stays in the picture, and no word
takes it out. Light inside the outline is not compared, but for what
lies under a fill and where it comes from. A piece under 60 px is not named, on either side. And `take`
holds the outline to the chosen one grown by 2 px: soft light within those 2 px stays.

To see both merges at a place, with C the photograph of the merge that was chosen, and no engine needed:
`look([field(C, 'master'), field(S, 'master')], as_='light', stops=3, at=error.places[:12])`.

```python
remake('green-scarab-a2', on=S, out='again.tif',
       let={'crumb 1200,3400': 'its own pale pattern, whole here'},      # stands as this merge shows it
       take={'outline 800,950': 'soft light beside the rim'})             # goes
```

A word answers one place, by the name that the call gave it, and only after the call has asked about it
on this merge. `take={'outline': '...'}` answers for each piece of the outline that was asked and that
no other word names; the record names every one. `without='crumb 4'` leaves one crumb unfilled.

`let` for a `source` sends the fill to look for a place by itself. It may find the same one: look at
what it gives. There is no word that names another place.

## What a merge owes

A merge may have been made with switches that nobody has cleared. Strehl writes that into the record
beside a master, `master.tiff.made.toml`, and `remake` hands it on. A merge without that record needs
a note in `finish.toml`, `[[merge]]`, written by hand from its `run.json`: `python scripts/finishes.py
--note` prints the lines. With neither, `remake` refuses.

## Trust

A finish starts the programs of its folder. `remake` takes no folder from elsewhere: only what stands
here, in the repository, where somebody has read it before it was merged. Read a finish that you were
sent before you lay it here. Whether a row names all the files that it opens is checked, and that is
no cage.

## The form of a finish

`finish.toml` is the card and the list of rows. A row has a name, what it does, its kind (`rule`: a
program decided; `hand`: somebody typed a place; `drawn`: light that no shot recorded), whether it
changes the light and then its mark, its program, what it reads and what it gives. That is measured: a
row that changes a file which it does not say it gives is refused, and so is one that says it changes
nothing and whose upright picture is not the merge's. Each row runs in a process of its own, one at a
time, with 2.5 GB of memory at the most, and may open no file that it does not name. `chosen/` is what
is kept of the chosen picture: its outline, where it shows something, the light round each fill and
the light that it copied, and `things.json` with each crumb and its source, each hair, the stain, the
fingerprints of the pixels and the versions of the libraries. After a change of a row or a program,
`python scripts/finishes.py --keep` makes it again, and only where the picture still comes out the
same.
