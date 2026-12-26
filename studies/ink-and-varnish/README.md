# Ink and varnish

![what comes out](preview.jpg)

Two plates for a print. The first is the body in ordinary ink, its shine held back. The second is the
shine alone, for clear gloss varnish on matt paper. On the wall the picture is quiet from the front, and
its shell lights up as somebody walks by: the glints are made by the room's own lamp.

## Make it of your photograph

```
python scripts/studies.py ink-and-varnish --master PLAIN --crossed CROSSED
```

What each of these files is: `python scripts/studies.py ink-and-varnish`, which prints the card, and
which animals it was made of so far. It needs a dark ground round the animal, or `--outline`. Was the
camera level, and not on its side? Then add `--turn 0`.

## How it tests itself

The passes are laid on each other first, and what they have in common is told: `the passes agree`. Two
passes of different poses, or two that were lit alike, are refused.

## Where it is weak

No print was made. How much varnish a grey of the second plate gives depends on the printer: ask for a
strip with steps first. Where the crossed capture is very dark, its own noise shows in the ink.

## Where it comes from

First tried on Cyphogastra: [the record of that
round](../../experiments/agent-toolbox-4/invent-outputs.md). It was written anew here, so that it asks
for files and holds no number of that animal.
