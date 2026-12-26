# Compass beetle

![what comes out](preview.jpg)

One sheet of A4 with centres and arcs. Lay it on black acrylic, prick the centres, and scratch each arc
with a hand compass that holds a needle in place of its pencil. Under one lamp each arc shines at one
point, a little elsewhere for each eye: so the outline of the animal hangs behind the sheet, at its
captured depth.

## Make it of your photograph

```
python scripts/studies.py compass-beetle --master PICTURE --depth DEPTH
```

What each of these files is: `python scripts/studies.py compass-beetle`, which prints the card, and
which animals it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the
camera level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `arcs`: how many are drawn at the most; each line of a file of places adds up to 14
- `deepest`: how deep the animal is behind the sheet, from its nearest place to its farthest, in mm; the
  nearest hangs 8 mm behind
- `lens_at`: 'first' when the first plane is the one nearest to the lens

## How it tests itself

The program reads its own drawn arcs back with two eyes 64 mm apart: `test depth wrong by mm`. It does
so once more with the needle 0.3 mm off, as a hand does it: `a slip of 0 3 mm wrong by mm`. The two
hardly differ, for the depth lies in how far the compass is opened: open it to the millimetre that is
printed.

## Where it is weak

Nobody has scratched one yet: all of this is computed. It carries the outline and a few strong lights,
and no shading. `cut-in-light` is the large sister for a machine.

## Where it comes from

First tried on Cyphogastra: [the record of that
round](../../experiments/agent-toolbox-4/wild-frontier.md). It was written anew here, so that it asks
for files and holds no number of that animal.
