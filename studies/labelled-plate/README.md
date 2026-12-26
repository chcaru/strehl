# A labelled plate

![what comes out](preview.jpg)

The animal large on black, and its parts named at the sides as in an old book. The hairlines run level
from the word and end in a small white mark on the part.

## Make it of your photograph

```
python scripts/studies.py labelled-plate --master PICTURE --places places.json
```

What each of these files is: `python scripts/studies.py labelled-plate`, which prints the card, and
which animals it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the
camera level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `title`: a line above the animal
- `wide`: the width of the plate in pixels

## How it tests itself

It counts what goes wrong on such plates: `lines that cross`, and `names beside the animal`, which
counts places that lie on the black. Both should be 0. It cannot know a wrong name: somebody who knows
the animal must read the plate.

## Where it is weak

It names what the file of places names. Such a file is short: {"left_eye": [1200, 3400], "pronotum":
[3950, 2430]}, in pixels of the upright picture; a list of corners counts as its middle. Over about
twenty names the words stand close.

## Where it comes from

First tried on Cyphogastra: [the record of that round](../../experiments/agent-toolbox-4/compose.md). It
was written anew here, so that it asks for files and holds no number of that animal.
