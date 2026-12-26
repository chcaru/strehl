# Taken apart

![what comes out](preview.jpg)

The animal laid out like the parts of a watch. Each part is lifted out of the one photograph and moved
outward until it stands free, and a hairline leads back to its place.

## Make it of your photograph

```
python scripts/studies.py taken-apart --master PICTURE
```

What each of these files is: `python scripts/studies.py taken-apart`, which prints the card, and which
animals it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the camera
level, and not on its side? Then add `--turn 0`.

Numbers that you may change, each as `--name=value`:

- `room`: the free space round a part, as a share of the animal
- `thick`: without outlines: how thin a limb must be, as a share of the thickest place
- `names`: True writes the names of the parts

## How it tests itself

`lost percent`: put back, the parts must be the whole animal again, no light missing and none there
twice. It is 0 by the way it is built, and measured all the same.

## Where it is weak

With `--places` the parts are outlines of three corners or more that somebody typed, as {"left_wing":
[[x, y], [x, y], [x, y]]}. Without them a rule parts what is thin from what is thick; it cuts near the
body and knows no joint. What lies under another part is not there: a hole stays a hole. `parts that
found no free place` counts those that had to be laid over another.

## Where it comes from

First tried on the green scarab: [the record of that
round](../../experiments/agent-toolbox-4/invent-agent.md). It was written anew here, so that it asks for
files and holds no number of that animal.
