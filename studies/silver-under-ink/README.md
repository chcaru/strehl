# Silver under the ink

![what comes out](preview.jpg)

A plate that says where silver foil lies under a print: under the glints alone. In the hand the sheet
does what the shell does, and lights up point by point as it is tilted. The film shows that sheet under
a lamp.

## Make it of your photograph

```
python scripts/studies.py silver-under-ink --master PICTURE
```

What each of these files is: `python scripts/studies.py silver-under-ink`, which prints the card, and
which animals it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the
camera level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `share`: how much of the animal is covered with silver
- `film`: False leaves the film out

## How it tests itself

`silver covers percent of the animal` is what the plate holds in the end. Where each glint lies is
captured. At which tilt it fires is dealt out by chance, and the study says so: one photograph cannot
tell it.

## Where it is weak

Nobody has printed one. An animal without glints has nothing to put silver under and is refused. Points
smaller than a printer's finest dot will be lost: ask for that number first.

## Where it comes from

First tried on the dragonfly: [the record of that
round](../../experiments/agent-toolbox-4/wild-matter.md). It was written anew here, so that it asks for
files and holds no number of that animal.
