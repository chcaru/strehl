# The synthetic subject: thirty touch-ups on paper, and three done

For the final author of `docs/proposals/2026-12-agent-toolbox-4.md` ("the text", read at 509dc0272).

1. **It can be done, tonight, with plain arrays, and it looks real.** A torn foot is whole again and six legs
   stand in one pose, at full size, with no model: [whole animal](synthetic/whole.jpg),
   [foot](synthetic/torn-foot-completed.jpg).
2. **The trial that the text names cannot be done in its obvious form.** The "other front claw" does not exist:
   the left front foot is torn off after its third segment. No record of this animal says so.
3. **As the text stands, `draw` cannot do it.** It has no word for *where the joints go*. By my count it serves
   11 of thirty touch-ups, 7 by half, and 12 not at all. All 12 lack the same thing: moving pixels by points.
4. **One new idea closes that: a part has joints.** Then `draw` completes, straightens, poses and evens.
5. **What a stump cannot tell is the pose.** Size, grain and detail came out right. The foot was 7 L* too dark,
   and it pointed 30 degrees off.
6. **No likeness of pixels can judge a drawn part.** In fine light the best one scores like the true foot moved
   by 30 px.

Code and all figures: [`synthetic/`](synthetic/) (`numbers.txt`). One agent did, measured and judged all of it.
Nobody has checked it.

## 1. The trial

On the finished 16-bit picture "C finished", 6444 x 8412, at full size. Places are `x, y` of that file; the
upright master is that plus (100, 604). Light was made linear with a power of 2.2. NumPy and OpenCV only.

**A. The front claw, as named.** The right front foot was covered whole. Its twin is a stump
([picture](synthetic/front-claw-trial.jpg), top right). So it was drawn from the right middle foot, turned and
bent to seven joints (bottom left), and from the left middle one, mirrored (bottom right).

**B. The fair one.** The middle feet are both whole. The right one was covered and drawn from the left,
mirrored, in three ways that differ only in how much is known of the covered foot
([picture](synthetic/middle-foot-trial.jpg)):

| Right middle foot (MEASURED, `middle.py`) | Outline shared | Light, r at full size | r, blurred 48 px | Colour error, mean |
| --- | --- | --- | --- | --- |
| the captured foot moved 3 px both ways | 0.96 | 0.83 | 1.00 | 13.8 |
| the captured foot moved 30 px both ways | 0.80 | 0.24 | 0.92 | 31.6 |
| drawn, only what the stump tells | 0.12 | -0.41 | -0.62 | 37.8 |
| drawn, one more point: where the foot ends | 0.61 | -0.09 | 0.41 | 37.0 |
| drawn, all seven joints | 0.83 | 0.26 | 0.79 | 27.7 |
| covered, nothing drawn | 0 | 0 | -0.13 | 40.7 |

- **The two feet are true twins.** Segments one to three measure 197, 190, 159 px and 193, 186, 157 (MEASURED by
  hand-read joints). The shin gives the scale, 1.09. The last segment is 19 % longer on one side: it is tilted.
- **The pose is not shared.** The left foot goes on straight from its shin. The right one bends out by 30
  degrees (DERIVED). So the drawn claw would lie about 500 px from the true one.
- **The row with seven joints knows the answer.** It shows the best that the material can do. The first drawn
  row is what an agent would have for an animal that lost the foot.
- **Matching the light did not help.** The drawn foot's median is L* 24, the captured one's 31. The shins' ratio
  (0.82, 0.99, 1.15 in red, green, blue) pointed away from the true one (1.22, 1.36, 1.07), and even with the
  true one the colour error rose (27.7 to 28.9).
- **Grain needed nothing:** 9.8 captured, 9.5 drawn, in thousandths of the shown range.

**A second number, and its limit.** A foot's fingerprint: three lightnesses, chroma, share of orange, detail at
five sizes, in units of their spread over five captured feet (`finger.py`). Blur of 2 px moves a foot 4.1 from
itself, half a stop 2.1; captured feet lie 0.7 to 2.3 apart. The drawn front foot lies 0.65 from the captured
one and the drawn middle one 1.06. **That is so by construction:** each *is* another captured foot. The number
shows only that the laying did no harm. It is blind to pose and to a wrong shape.

**My eye** (ARGUED). By itself, at full size, I would not find the middle foot's drawn version. Beside the
captured one I see three things: the last segment is too short and broad, the green flash is weaker, the hooks
open differently. The front foot drawn from a middle one is worse: its first segment is kinked, and all its pads
hang on one side. Front and middle feet are not the same shape. A stranger would accept it.

**C. The real use.** The torn left front foot, completed from the right one ([before and
after](synthetic/torn-foot-completed.jpg)). No answer is known. Its two whole segments and the shin stay
captured. It reads as a foot at full size. *Still wrong:* a dark notch at the upper joint, a pointed scrap of
pad at the lower one, a green flash brighter than its neighbours, and a pose that is a guess. *What betrays such
work:* the giver's own crumb and one round dark spot came along, mirrored. Both had to be covered first.

**D. The harder thing, on all six legs.** Every bone was turned at its joint to the mean direction of left and
right, by 27 degrees at most. Lengths were kept. Before it, the hind feet ended 429 px apart when one is laid on
the other mirrored; after it 241, since their lengths differ. The front pair went from 418 to 192. The middle
pair's *directions* agree now, but its ends went from 293 to 380: the longer shin shows more. The outline laid
on its own mirror image rose from 0.77 to 0.81 by the best middle line, and not at all by the seam. The size of
moved pixels stayed within 0.96 to 1.12 (all MEASURED). 0.8 % of the animal is drawn, 15 % moved. I found no
seam at full size in eight places. The animal stands even. The fourth picture on the sheet is what a cheap
program does: one half laid over the other. It gives two torn feet, two red scratches and a false seam.

**What cannot be turned:** the right hind foot shows its side, the left its back. A turn out of the picture's
plane needs skin that was never seen, so it is drawing.

## 2. What plain arrays did not let me do

1. **Find a joint.** I read about 85 points off lifted sheets with a grid, and typed about 90 more for outlines.
2. **Know what lies on what.** On an exactly black ground a leg can be cut and laid with no edge. Where a
   segment lies over a pad, black skin and black ground are one, and I had to draw the edge. On paper or on grey
   it needs an outline.
3. **Keep the sliders.** I worked on a finished file. On the master, a light map, a mirror mask or a held place
   lies where the leg *was*. Moving a part has to move every mask that belongs to it.
4. **Keep the address.** After the move the claw's place is not its place in the master: `window` would open
   black ground.
5. **Hand the pose to a person**, though it is the one thing that is a guess.

## 3. Thirty touch-ups

[The table](synthetic/thirty.md): for each the call, the steps, whether pixels move, the material, the mark, the
trial with a known answer, and whether the text can do it. Undo is the same for all: one step, one switch.

- **Yes, 11:** crumbs, a list of dust, a scratch, a pin hole, grease, bristles the outline cut, a faded colour,
  the ground, a body rolled on its pin (turn the pin), a part only a model can give, and pure invention.
- **By half, 7:** a fibre across a mirror, a hair across the seam and a crust round the pin want a *direction*
  for the skin that covers them; the pin itself, a foot seen from its side, a sunken eye, the whole animal made
  even.
- **No, 12:** a deposit covered from the other half, a broken bristle, a torn foot, a cut antenna, a bent
  antenna, one pair of legs, six legs, a dent, gaping wing cases, a torn wing, half a wing, a part of another
  specimen. A cut antenna also needs room beyond the frame; half a wing needs to be seen through; another
  specimen needs a scale.

## 4. Tasteful, and false

**Tasteful** (ARGUED, from what I saw go wrong):
- **Turn before you draw, draw before you invent.** Itself, its twin, a sister part, another specimen, a model.
- **Look at the giver first.** Is it whole? What crumb, scar or spot of its own must not appear twice?
- **Cut where the animal has an edge.** At a joint or under a rim no blend is needed. Across skin one always
  shows.
- **Bones turn, they do not stretch.** Let lengths differ as they do.
- **Even the pose, never the pattern.** Evenness of the outline is calm. Evenness of pits and scratches is a
  kaleidoscope, and the eye finds it at once along the middle line.
- **Light is a handle, not a habit.** Under one lamp from one side a mirrored part is lit from the wrong side.

**When must a plate say it?** A mark in the picture's one line, always. Words on the plate itself, if a reader
could take a fact about the animal from what was changed: how many segments, how long, what pattern, which side,
hurt or whole. So: *"Left front foot completed from the right. Legs set in one pose."* Pinned legs were posed by
a hand already, so a pose needs few words. Wing cases made alike need them always: unevenness may be the very
thing that somebody studies. Dust needs none beyond the line. Nothing here is refused.

## 5. Exact changes

**Section 4, "A mask says where", add after its first four sentences:**

> **A part is a mask with joints.** `foot = field(S, 'left front foot', outline, joints=[(1247, 1884), (1108, 1889), (950, 1854)])`
> gives a leg its bones. The joints are what lets it be turned, straightened, or lent to its other side. In Develop
> they are points that you drag.

**Section 8, "Draw", replace the code and add two bullets:**

> ```python
> draw(S, crumb)                                  # skin from near by; along=line gives a direction
> draw(S, foot, by=twin(right_foot))              # its other side, mirrored, laid joint on joint
> draw(S, leg, by=leg, joints=new)                # the leg itself, in another pose: moved, not drawn
> draw(S, end, by=model('any image model', 'the end of a jewel beetle'), grain=S)
> ```
>
> - **It can move pixels.** `joints=` says where each joint shall lie; bones turn and keep their length unless you say
>   otherwise. What the part leaves is ground, or is covered. `by=` takes any part of this animal or of another.
> - **What a moved part belongs to goes with it:** its masks, its depth, a held place. An address is traced back
>   through the move, so `window` still opens the shots that made the claw.

**Section 8, replace "The fair first trial has a known answer" to its end:**

> **It was tried, with plain arrays.** The beetle's left front foot is torn, and no record had said so. It was completed
> from the right one, and six legs were brought into one pose: [before, after, what was moved and what was
> drawn](../../experiments/agent-toolbox-4/synthetic/whole.jpg). On a middle foot whose answer is known, size, grain
> and detail came out like a captured foot's. The pose did not: it pointed 30 degrees off. So a drawn part comes with
> its joints as handles, and its pose is called a guess. A model has not been tried on it. The one that was tried
> drew some other dragonfly's wing.

**Section 8, first bullet, in place of "It takes the blur, the grain and the light of its place":** "It takes
the blur and the grain of its place. Its light is a handle: matching it to the neighbours made the trial no
better."

**Section 11, table of marks, *moved* and *drawn*:** "*moved*: the same captured part of the same animal, in
another place or pose; or a part of another stack, which is named. *drawn*: shown where it was not captured,
also when it was lent by its own other side. A drawn or moved step also says what stood there: *dirt*, *damage*,
*nothing*, or *the animal itself*." Today the text says *drawn* for a twin, and `words.md` leaves open which
word it gets (VERIFIED).

**Section 9, `peek`, one line:** `p.pairs   # left against right: a part that lacks its partner`. A torn foot
went through a capture, a development and the reading of its faults without a word (VERIFIED: no such line in
the record of the animal, the design or its side files). The left antenna also seems to lack its last segments
(ARGUED).

**`words.md`, row `draw`:** arguments `by=near(along=)`, `part`, `twin(part)`, `other(stack, part)`; `joints=`;
`light='own' / 'place'`. **Today:** "near by: script and the healing brush; parts and joints:
`experiments/agent-toolbox-4/synthetic/lay.py`". **`tonight.md`**, a row: "a missing or badly posed part:
`lay.py`, functions `bones` and `bend_map`. Read the joints off a crop with a grid. Needs an exactly black
ground, or an outline."

**Section 15, P4.** Size: weeks, not days. Done when: "A part moved and moved back differs from the start by no
more than two resamplings. A light map laid before the move sits on the leg after it. `window` at the moved claw
opens the right shots. On a covered foot you say, in ten pairs without names, which one is drawn; some pairs
hold two captured feet." It stands on P2 and on `outline`.

**Section 14, the judges:** "A drawn part cannot be scored by likeness to the lost one: no hair is the same
hair. The best foot scored like the true one moved by 30 px. Ask an eye that is not told which is which, and
have it look at pose, light and shape one by one."

**Cut to make room:** the third bullet of "Draw", replaced above, and the comment "every covered crumb is
drawn".

## 6. The change to fight for, and doubts

**A part has joints.** It costs one argument and no new call. Without it every wish of the owner's second point
beyond "blemishes" goes to an agent's own script, where no hand can touch it afterwards.

- **One animal, exact black ground, soft light from all sides.** Each made this easier. A hairy bee on white, or
  a shell under one lamp, may fail at the edge or in the light. UNTRIED.
- The joints were read by eye, once. The method is known work (moving least squares, Schaefer 2006, from
  memory).
- Whether the owner likes a posed animal is unknown. The files for him: `completed-2400.jpg` and
  `posed-2400.jpg`.
