# Slices by height

![what comes out](preview.jpg)

The finished animal cut into slices by how near each place was to the lens. Each slice sits on a pane of
glass, and the panes stand in a row, a little apart. From the front they would be the photograph.

## Make it of your photograph

```
python scripts/studies.py slices-by-height --master PICTURE --depth DEPTH
```

What each of these files is: `python scripts/studies.py slices-by-height`, which prints the card, and
which animals it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the
camera level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `slices`: how many
- `turned, tilt`: how the row is seen, in degrees
- `apart`: the gap between two panes, in heights of the picture
- `lens_at`: 'first' when the first plane is the one nearest to the lens

## How it tests itself

Every place of the animal lies on exactly one pane, so nothing is doubled and nothing is lost. `planes
from` and `planes to` say which part of the stack the row spans.

## Where it is weak

The gaps are drawn, not measured. Dark smooth skin gives the depth map little to hold, and its slices
have ragged edges.

## Where it comes from

First tried on Cyphogastra: [the record of that round](../../experiments/agent-toolbox-4/compose.md). It
was written anew here, so that it asks for files and holds no number of that animal.
