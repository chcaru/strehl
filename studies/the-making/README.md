# The making

![what comes out](preview.jpg)

The versions of one picture as panes of glass in a row. At the back stands the first, whole. Each later
pane holds only what its step changed, and says how much of the animal that was.

## Make it of your photograph

```
python scripts/studies.py the-making --versions first.tif second.tif third.tif
```

What each of these files is: `python scripts/studies.py the-making`, which prints the card, and which
animals it was made of so far. It needs a dark ground round the animal, or `--outline`.

Numbers that you may change, each as `--name=value`:

- `names`: their names, with commas between; without them the names of the files
- `least`: the smallest change that counts, in steps of 255
- `turned, tilt, apart`: how the row is seen

## How it tests itself

All panes laid on each other must give the last version: `put together off by steps of 255` is what is
left. A step that says 0 % did nothing that can be seen, and that is worth knowing.

## Where it is weak

It shows where a step changed something, and never whether for the better. The versions must have one
size and one frame.

## Where it comes from

First tried on Cyphogastra: [the record of that round](../../experiments/agent-toolbox-4/compose.md). It
was written anew here, so that it asks for files and holds no number of that animal.
