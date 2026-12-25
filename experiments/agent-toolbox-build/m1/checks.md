# Step M1: the checks, written before the calls

Row M1 of [the design](../../../docs/proposals/2026-12-agent-toolbox-4.md), section 15. Each line has
the input that makes it fail. Written and committed before `peek`, `ask` and the page were. The results
stand in [README.md](README.md); nothing below is changed after a result, and what turned out wrong is
said there.

## A. `peek`, on shots before a long capture

Built on two animals, a black jewel beetle that the frame cuts and a green scarab that lies whole in it.
Then every number is frozen, and it runs once on each other stack of the lane's `stacks.json`, and on
the made beetle.

- **A1** Passes when: every side of the frame that cuts the animal is named, and no other; it asks which
  are meant. *What fails it:* the scarab, cropped by me through its left legs: *left* must come, alone.
  The scarab whole: a side named there is a fault.
- **A2** Passes when: a part that is darkened towards the ground is named, with a place inside it. *What
  fails it:* one leg of the scarab, its light over the ground brought down along the leg: a place within
  400 px of the darkened stretch must come that the untouched scarab does not give.
- **A3** Passes when: a part without its partner is named, with its place and on the right side. *What
  fails it:* one antenna of the jewel beetle painted out with ground; one front leg of the scarab
  painted out.
- **A4** Passes when: on a whole animal nothing is said of cut sides and of partners. *What fails it:*
  the scarab. What it says of melting parts there is looked at by eye, for a real leg may melt.
- **A5** Passes when: where there is no middle line it says that it cannot tell, and names no missing
  part. *What fails it:* shots of bare ground; an animal drawn without a middle line.
- **A6** Passes when: it asks, and decides nothing: each finding of A1 to A3 comes with a question, and
  `ask` can take it. *What fails it:* a finding without a question.
- **A7** Passes when: it needs no rig: no file of the bench imports or starts anything of the capture
  programs, and `peek` runs in a process where sockets and serial ports raise an error. *What fails it:*
  a file that imports `strehl-capture-control`, planted in a copy: the test must find it.

## B. One word

- **B1** Passes when: `B`, `b`, `the word of a version` are on disk as typed, with who said it, when,
  and who handed it in, read by another process; the version is chosen. *What fails it:* a reader that
  trims or changes case; `asks` in a new process that shows nothing.
- **B2** Passes when: a word that names no version is kept as typed and chooses nothing: `Neither`, `the
  darker one`, `B or C`. *What fails it:* a rule that takes the first letter it meets.
- **B3** Passes when: the answer is a line of the history, by the author who handed it in, and says
  whose words they are. *What fails it:* with no history program: the answer is on disk, and it says
  that the history has not got it. With one later, the line comes.

## C. What leaves the house

- **C1** Passes when: a RAW file, a stored RAW file, a DNG, a float master, a built program, each under
  its own name and under the name of a picture, are refused before anything is on disk: no folder, no
  page. *What fails it:* the same bytes behind a list of endings only: a renamed one would pass.
- **C2** Passes when: no path, folder name, serial number or position is in the page. Each is planted in
  the question, in the name of a version, in the note of a picture, and inside the picture's own tags.
  *What fails it:* a page made without the last look: the planted texts are in it.
- **C3** Passes when: the page names no address outside itself, and loads nothing. *What fails it:* a
  page with one `https://` in it is refused.

## D. A painted answer

**The 0.02 is a share of what was painted:** the sum of the differences between the two masks, over the
sum of the mask that was painted, both at the full size of the photograph's frame. A share of the whole
picture would be no reading: a lost dot on an eye is a thousandth of a picture and would pass. The mask
that was painted is the path of the finger as the page got it, before the page makes the text shorter,
drawn with the brush that the hand had.

- **D1** Passes when: thin strokes, a dot on one eye, a whole wing, a stroke that runs off the edge, and
  one that is rubbed out in part: each comes back within 0.02. *What fails it:* the text of another
  drawing: far over 0.02; each drawing moved by a fifth of its brush.
- **D2** Passes when: the same after a chat: lines broken elsewhere, spaces lost or doubled, a mark
  before every line, quotation marks curled, two hyphens made one long dash, small letters for capitals,
  words before and after. *What fails it:* a bare decoder that reads lines as they were sent.
- **D3** Passes when: a text with one letter changed, one lost, two swapped, one line lost, or cut off,
  at 200 places each: *damaged*, every time, and no mask. *What fails it:* the check sum left out: masks
  come that nobody painted.
- **D4** Passes when: a text of another offer is refused as that. *What fails it:* the same text with
  the offer's own mark left out of the sum.

## E. The page

- **E1** Passes when: under 6 MB for two, three and five versions of a picture of 54 million pixels.
  *What fails it:* a budget that is not looked at.
- **E2** Passes when: every version is packed alike: the same size, places and quality. *What fails it:*
  one version at another quality.
- **E3** Passes when: where the page says *true pixels*, a pixel of its place is within the loss that
  the page states of the finished file. *What fails it:* a place one pixel aside.
- **E4** Passes when: without its script it still shows the question, every version and what to type.
  *What fails it:* the page with its script taken out shows nothing.
- **E5** Passes when: at the width of a telephone nothing hangs over the side, and every button is 44 px
  or larger. *What fails it:* a button of 30 px.
- **E6** Passes when: its script flips, enlarges, paints, rubs out, takes back and gives the text,
  driven by touches in a browser with no network. *What fails it:* the same with the painting switched
  off gives no mask.

## F. Round two: `peek` alone

Written and committed after round one failed the first sentence of the row, and before `peek` was
changed. All the animals have been seen by now, so nothing here is "an animal its author has not seen".
Run with `peek_runs.py named` and `limbs`.

Two of round one's three plants that "fade to nothing" did not: the front leg and the hind leg of the
scarab ran out of the box that was darkened, and their ends stood in full light. They are drawn again
here along the leg itself (F2, F3).

- **F1 to F3** Passes when: the scarab's right middle foot, left front leg and right hind leg, each
  fading evenly to nothing: a question within 45 cells of the place where it is lost. *What fails it:*
  `peek` as it stood after round one.
- **F4** Passes when: a leg of the Cyphogastra that fades along its whole length. *What fails it:* the
  same.
- **F5** Passes when: an antenna that fades, its last third at the ground's level. *What fails it:* the
  same antenna gone within three cells (F5b): it looks like a shorter one. What comes is reported, and
  no more is asked.
- **F6** Passes when: a wing edge that fades like clear glass. *What fails it:* the untouched wing: no
  question there.
- **F7** Passes when: a dark leg that is whole, at 0.4 and 0.3 of its light: silent. *What fails it:* a
  rule that takes any dark end for a lost one.
- **F8** Passes when: a part that touches another, and its mirror: no question about a partner. With the
  part painted out, and its mirror: the question comes. *What fails it:* a rule that is silent wherever
  anything stands beside the body.
- **F9** Passes when: a frame full of one thing: it says that there is no ground, and asks nothing about
  partners. *What fails it:* round one's answer: "Is the focus on the animal?".
- **F10** Passes when: the number of false questions on whole animals, every stack of the lane, one run
  each after the numbers are frozen. *What fails it:* a table that leaves out a stack.

"Every limb" (`limbs`): each limb of a stack that ends inside the frame, faded from its root, faded from
half way, and evenly dark at 0.5 and 0.3. The numbers are set on the scarab and the black beetle; on the
Cyphogastra and the made beetle it runs once, after they are frozen.
