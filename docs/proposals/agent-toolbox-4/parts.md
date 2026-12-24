# Agent toolbox 4: parts, joints and touch-ups

The detail behind "Retouch" in section 8 of [the final design](../2026-12-agent-toolbox-4.md). It rests on [one
lens's note](../../../experiments/agent-toolbox-4/synthetic.md) and its [table of thirty
touch-ups](../../../experiments/agent-toolbox-4/synthetic/thirty.md), done with plain arrays by one agent on one
animal, and checked by nobody.

## One list of parts: the body

**A part is a mask with a name. It may have joints.** It is made once, by code or by hand, and serves everything
that hangs on the subject:

| Use | How it reaches the part |
| --- | --- |
| a look, a handle, a map | `inside=foot` |
| a merge of its own | `fold(S, ..., inside=foot)` |
| a hold | `keep(S, hold=foot)` |
| a label, a detail, a measure | `c.pane('foot', 'left front foot', on='beetle', at=foot)`; the length along its joints |
| a pose | `retouch(S, foot, by=foot, joints=new)` |
| completing it | `retouch(S, foot, by=twin(right_foot))` |

```python
foot = field(S, 'left front foot', outline, joints=[(1247, 1884), (1108, 1889), (950, 1854)])
new = [(1247, 1884), (1110, 1850), (965, 1790)]
retouch(S, foot, by=foot, joints=new)
retouch(S, foot, by=twin(right_foot), light='own')
retouch(S, foot, by=other('second specimen', their_foot))     # another stack, which is named; it needs both scales
```

**The *body* is all of them at once,** each with the part it hangs on, the later on top:

```python
body = field(S, 'body', {
    'shield':     dict(points=p1, hangs_on=None,         joints=[(3200, 2100)]),
    'left thigh': dict(points=p2, hangs_on='shield',     joints=[(2300, 2900), (1800, 2700)]),
    'left claw':  dict(points=p3, hangs_on='left thigh', joints=[(1247, 1884), (950, 1854)]),
})
body['left claw']                                # a mask, with joints and a length
```

One such map, [48 parts of a scarab](inventions.md#the-animal-taken-apart), gave a still, a film and a tray of
measured parts, and went together again with 0 values changed (MEASURED, by script). **Two limits.** A length
seen from above mixes pose with anatomy. And a name is an agent's reading, *seen*, until somebody has checked
it.

- **By hand** the joints are points in Develop. You drag one, and the part follows.
- **The strength of a move is how far the joints go,** from *as it lay* to *posed*, never two legs shown at
  once.
- **A part that is not there.** Its mask holds only what is missing: a rough outline where it should be. Its
  joints begin at the break, and they go where the part should be: dragged, typed, or turned over from the twin,
  `joints=flipped(right_foot)`, over the animal's middle line, two points that you give once. **Mark the same
  stretch on the twin,** from the joint that answers to the break. The stump stays as captured.
- **What lies on what.** Its depth says what a moved part passes over; `over=eye` and `under=leg` overrule it.
- **Beyond bones.** `joints=` also takes a field of shifts, two numbers a pixel, for a dent or a head a little
  wider, and everything follows it in the same way. `tilt=` turns a part out of the page by its depth; what
  comes into view is a hole for `retouch`. Both are ideas, untried.
- **What belongs to the part goes with it:** its masks, its depth, a held place, its labels. `window` still
  opens the shots that made it, by the rule below.
- **What it leaves behind** is ground, or is covered.
- **Its light is a handle,** `light='own'` or `'place'`. Matching it to the neighbours made the trial no better.
- **Finding the joints** was a hand's work: about 85 points read off crops with a grid.

## Two bodies laid on each other

`field(S, 'placement', onto=T)` between two animals bends. It goes by the parts and joints that both bodies
name, and is only as stiff as they ask for. It gives back three things: the bend, how far it misses at each
point, and the parts that only one of them has. *A script did it once,* [for two
beetles](inventions.md#on-the-form-of-two-beetles).

- **Print the miss.** Another fair pairing of the points moved lines by up to 1.7 squares.
- **Hide a bend of your own and read it back** before you believe one that you laid by eye.
- **A picture carried over is *moved*,** and this word travels inside the exported file. Today nothing puts it
  there, and off its page a crossed beetle passes for a species.

## An address after a move

It can be done, and nobody has built it (ARGUED by a review of the code). The trial's map gives for each *new*
pixel its *old* place, so masks and layers are fetched through it like light. A label goes the other way, by its
nearest bone.

- **A typed place is always the master's.** `S.where` traces one read off the posed picture back through the
  move. Masks and layers read off the master go forward with it.
- **A cover holds through a mix.** It hangs on the animal's place, so in every pass laid on the photograph the
  same place is covered, each pass from its own skin. Neither the mix's mask nor `detail='finer'` brings the
  crumb back, unless the person says so. *Not built.*
- **Where parts overlap** the upper one answers, unless the other is named.
- **What the step must record:** the mask, both sets of joints, the map's rule with its version, the step's
  place in the picture's order, and which part lies on top.
- Strehl's export already asks for a region by the place its light came from (VERIFIED, `export-pipeline.rs`),
  so a move put there takes Strehl's own regions along. The desktop's tiles need the same.

## The trial

![The torn foot, before and after](../../../experiments/agent-toolbox-4/synthetic/torn-foot-completed.jpg)

The Cyphogastra's left front foot is torn off after its third segment. It went through a capture, a development
and a list of faults, and nobody had written that down. So `peek` now gives `p.pairs`, left against right.

**A place whose answer is known.** Both middle feet are whole. The right one was covered, and drawn from the
left one, mirrored ([picture](../../../experiments/agent-toolbox-4/synthetic/middle-foot-trial.jpg)).

| Right middle foot (MEASURED) | Outline shared | Fine light, r |
| --- | --- | --- |
| the captured foot, moved 3 px both ways | 0.96 | 0.83 |
| the captured foot, moved 30 px both ways | 0.80 | 0.24 |
| drawn, only what the stump tells | 0.12 | -0.41 |
| drawn, with the place where the foot ends | 0.61 | -0.09 |
| drawn, all seven joints known | 0.83 | 0.26 |

- **The two are true twins** in size: segments of 197, 190, 159 px and 193, 186, 157. Grain needed nothing: 9.8
  captured, 9.5 drawn.
- **The pose is not shared.** One foot goes on straight, the other bends by 30 degrees. A stump cannot tell
  that.
- **It was too dark** by 7 L*, and the shins' colours pointed the wrong way.
- **So likeness cannot judge.** The best drawn foot scores like the true one moved by 30 px. The best judge is
  an eye that is not told which is which, on pose, light and shape one by one. Nothing waits for it. `offer(S,
  pairs, blind=True)` shows ten pairs, some with two captured feet, and writes the answers into the history.

**All six legs in one pose:** each bone turned to the mean of left and right, by 27 degrees at most. 15 % of the
animal moved, 0.8 % is drawn. Its outline laid on its mirror image rose from 0.77 to 0.81 by the best middle
line, and not at all by the seam. Its maker found no seam at full size in eight places. A foot seen from its
side cannot be turned to show its back: that would be drawing.

**An untold eye on covers.** Of 24 crops, half of them with a cover, one agent named 18 rightly; by guessing
that comes up about twice in a hundred (MEASURED, one picture). It also found a cover that shifts a seam.

**Still wrong in the completed foot:** a dark notch at one joint, a scrap of pad at another, a flash brighter
than its neighbours, and a pose that is a guess. The giver's own crumb came along, mirrored, and had to be
covered first.

## Good taste: advice, and no law

- **Turn before you complete, complete before you invent:** itself, its twin, a sister part, another specimen, a
  model.
- **Look at the giver first.** Is it whole? Which scar or crumb must not appear twice?
- **Cut where the animal has an edge,** at a joint or under a rim. Across skin a blend always shows.
- **Bones turn, they do not stretch.** Let lengths differ as they do.
- **Even the pose before the pattern.** One half laid over the other is a kaleidoscope, and the eye finds it at
  once along the middle line. Who wants the pattern even may have it.
- **Unless you mean it to, a cover adds or removes no vein, joint, hair or scale row.** On a wing the
  best-fitting patch brought a vein that the animal does not have. Look at each one before and after, at three
  times. What crosses the hole must run on.
- **Over a pattern, do not trust near by.** On a lanternfly the best-fitting patch over a loose scale [drew a
  vein that is not there](../../../experiments/agent-toolbox-4/trial-lanternfly/false-vein.jpg), and left the
  scale's stalk. Such a cover is shown at five times beside the captured place and marked *drawn over pattern*.
  **To leave the fibre is a good answer.**
- **Ask once about crumbs:** dirt, or the animal's own loose scale?

## When a plate must say it

The picture's one line of marks says it always. The plate says it in words when a reader could take a fact from
what was changed: how many segments, how long, what pattern, which side, hurt or whole. *"Left front foot
completed from the right. Legs set in one pose."* Wing cases made alike need the words always. Dust needs none.

## Thirty touch-ups

Against the text as it stood before parts had joints, `retouch` served 11 of thirty, 7 by half, and 12 not at
all. All twelve lacked one thing, moving pixels by points. With joints, by the same reading (ARGUED):

| Touch-ups | Served by |
| --- | --- |
| a crumb; fifty crumbs, one left alone; a scratch; a pin hole; grease; a faded patch; cut bristles; the ground | `retouch`, `dust-list`, `mend`, `layer`, `outline`, `ground` |
| a fibre across a mirror; a hair over the seam; a crust round the pin | `retouch(S, x, along=line)`: skin that runs with the band |
| a deposit covered from the other half; a dent; a sunken eye; a tear between two veins | `by=twin(...)` or a sister field, laid point on point |
| a torn foot; a broken bristle; a cut antenna, with room beyond the frame | `by=twin(...)`, `joints=` |
| a bent antenna; one pair of legs; six legs; gaping wing cases | `by=` itself, `joints=` |
| a part of another specimen | `by=other(stack, part)`, once both have a scale |
| a part that nobody can lend; horns it never had | `by=model(...)`, an array |

**Still open:** half a missing wing, since what lies behind must shine through; a pin that covers much; a foot
that shows its side; the whole body made even; and a body rolled out of the picture's plane, which needs a new
capture (turn the pin).

**Doubts.** One animal, exactly black ground, soft light from all sides: each made it easier. A hairy bee on
white is untried. Whether the owner likes a posed animal, nobody has asked.
