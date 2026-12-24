# Review of agent toolbox 4: the pictures (R3)

Read: the final text at 1b35b42c7 (`D:` below, by line), its five side files, and the three records. This
reviewer wrote the lens note `pictures.md`, so findings 1 and 2 also correct that note.

## Verdict: FIT AFTER THE CHANGES LISTED

The three stations hold, and section 2 is honest about the choices. What must change: the claw is told wrongly
in four places, the loop to the stage lacks its first step, and the solo order keeps the stage waiting for weeks.

## Findings

**1. The claw was neither out of focus nor lost by the merge. It is black, and no light falls on its edge.**
(MEASURED here, on one animal.) ![One sharp frame, the master, the plain picture, C
finished](claw-same.png)

- The rig lane read every fourth plane of one of the four shots and found the foot sharp inside the grid. Its
  sharpest frame was laid over the same foot in the master, at half size: they agree at 0.97 (1 is the same).
  C finished agrees at 0.96. Controls: the sharp frame shifted by six pixels gives 0.42; a blurred frame at the
  same place 0.83, and in fine detail alone 0.14 against 0.65. (*Corrected:* 0.42 stood here for the blurred
  frame too. My search had laid that one on a wrong place.)
- **The sharp frame shows the same broken dots.** They are the glints on a black claw. Between them it stands
  only 10 codes of 255 over the ground; the skin of the foot stands 31 over it. So the record, my note, and the
  later guess that "something after the capture loses it" are all wrong.
- The merge adds one thing: two faint blurred patches beside the claw. C finished has nearly hidden them.
- The claw stays one of the eight faults of the stage, but as a fault of *light*. What could mend it is an edge
  of light, or a small lift by hand of the little that is there, not more planes (ARGUED; nobody has tried).
- *Which way this can be fooled:* half size, 8 bits, one shot. A finer loss at full size would not show.

**2. The loop to the stage, as written, would not have caught it. It would have shot the wrong thing.**
(DERIVED) `asks(S)` would have carried "the claw is out of focus" (D: 404 to 406), and the answer is more planes.
They would have cost a session and brought back the same dots. `peek` as listed (D: 389 to 391) gives edges,
ends, light and burnt places, and none of them speaks of a black leg on black ground. Two small steps make the
loop real. Before a fault goes on the list, the agent opens its place in the shots. And `peek` looks at the thin
dark ends, lifted by some stops. Of the eight faults of the stage `peek` would surely have shown two, both at the
frame's edge (ARGUED).

**3. Section 9 claims too much twice.** (VERIFIED)
- D: 398 gives the turned polariser all of the gain from 62 to 317 electrons. The record says: "The turn, the
  framing and the smaller magnification all have a part in it" (`qf-sternocera.md`, 113).
- D: 386 says that no program can mend the eight. One did: the softer band was evened and the cut end was sunk
  into black, both in chosen pictures. They were hidden, not won back.

**4. The build order does not yet begin with the next picture.** (ARGUED) What would have changed these three
most: the true look, a window at one place, a look at the stage, and the agents' own few lines for colour and
light. P1 and S1 stand rightly first. Then the solo list (D: 662) puts P2, "weeks, the longest here", before M1,
"days". An animal stands on the pin only for a while, and scripts for M1 exist. The shelf (M2) can hand round
`pure`, `light-map` and `dust-list` as plain scripts, long before `layer` is in Develop. So M1 and M2 belong
before P2. That costs the owner his undo in Develop for one or two weeks more, and he should see that price.

**5. Two parts of the published form are in no step.** (VERIFIED, by search in D and `words.md`)
- `offer`, and the file of choices that section 2 rests on, is named in no row of the build table.
- HDR is promised (D: 336; wishes 12 and 43) and "not known" (D: 629). No row asks anybody to look at one on an
  HDR screen. None of the three chosen pictures exists in HDR. For three mirror beetles that is the largest
  untried gain (ARGUED).

**6. The pair with and without glare has no step either.** (VERIFIED) D: 408 to 410 calls it the way before any
computed lamp. D: 666 puts "lamps as faders" under *Later*. Two masters on one placement can be mixed with plain
arrays tonight. One line should say so, or a reader waits for a tool that is not needed.

**7. Drawing is tasteful and marked. Its trial is neither fair nor aimed at the right thing.**
- Amber, a switch, the maker's name, "outside the mask not a bit changes": good, nothing to add there.
- The trial (D: 380) takes the wrong claw: the front claw is the whole twin, the right *middle* one is broken.
  Its reason, "out of focus", is wrong too.
- A fair trial has an answer that is known beforehand. Cover the *whole* front claw, draw it, and lay the
  drawing beside the captured one. That can be done tonight and needs no new shot (DERIVED).
- Missing: the set that is offered must hold the picture *without* the drawn part. My note had dropped this
  sentence, so the author could not take it over.
- Question 4 asks about "a claw that no plane shows". A plane does show this one, as dots.

**8. The brush and the rule: two examples that contradict the text.**
- D: 282 to 284 uses `DEPTH` "on the legs". D: 124 says that this file is rubbish along the legs. `words.md`, 61,
  has the same example.
- D: 99 asks for "a brush over the shield" to save 56 places. They lie all over the animal, from the head to the
  end of the wing cases (VERIFIED in `code/hand.py`). "The whole animal" would be right.

**9. What the text sells that the pictures did not need.** Little is left, and this is the best change since the
last round. The skin example now goes *deeper*. "What an agent measures as a gain is a proposal" (D: 67) is the
right lesson from B-deep and A2. Lamp, pearls and plates are gone from the front. Two rests:
- "Nobody needed the depth file" (D: 69) is too wide: the scarab's version B used it, and was passed over. That
  says more than the sentence does.
- "The largest gain at full size came from the merge, by three switches" (D: 66): none of the three is on in the
  installed Strehl. The owner should read that here, since this gain is the nearest to hand.

**10. The figures from `parts.py` are quoted rightly.** (MEASURED, run again from its new place: the same
figures.) They count lightness only, and the one curve takes all it can. `evidence.md` should say so.

## Exact changes (20)

1. D: 17. "The left claw is out of the frame, and there is a" → "The left claw is out of the frame, one black
   foot has no light on its edge, and there is a". And D: 18, "A nudge and a brush, and then I need nobody." You
   nudge and brush. → "A nudge, a white card and a brush, and then I need nobody." You do all three.
2. D: 34. "a soft claw to the stage" → "a claw without light to the stage".
3. D: 66. "by three switches. On a phone it hardly shows." → "by three switches that are still off in your
   installed Strehl. On a phone it hardly shows."
4. D: 69. "Nobody needed the depth file." → "None of the three chosen pictures used the depth file; one that you
   passed over did."
5. D: 104. "Nobody photographed it: `ask` for a shot, or `draw` it." → "No shot shows it: `ask` for one, or
   `draw` it. Look at the shots before you say so."
6. D: 282 to 284. "on the legs, only planes near the true depth" → "in the pits, only planes near the measured
   depth". The same words in `words.md`, 61.
7. D: 375. "another plane; a new shot, while the animal stands;" → "another plane (then it is not drawn at all); a
   new shot, while the animal stands;".
8. D: 379. Add after "(ARGUED)": "The versions you are offered always include the picture without the drawn
    part."
9. D: 380 to 381. "**The fair first trial is the Cyphogastra's front claw**, which was out of focus. It has a
    whole twin, and a true shot could judge the drawing. Nobody has done it." → "**The fair first trial has a
    known answer:** cover the Cyphogastra's whole front claw, draw it from another claw and by a model, and lay both
    beside the captured one. Nobody has done it. The first real use is the black beetle's end, which the frame
    cut off."
10. D: 386. "and no program can mend them." → "and no program can win back what was not captured. It can only
    hide it."
11. D: 391. Add a line of code after it: "look(p.at(feet), stops=5)      # a black claw on black: is there an
    edge of light, or only dots?"
12. D: 398 to 399. "The polariser was turned by about ten degrees, and its middle tones went from 62 to 317
    electrons (MEASURED)." → "The polariser was turned by about ten degrees and the view was widened. Together
    they took its middle tones from 62 to 317 electrons (MEASURED)."
13. D: 405 to 406. From "By hand this failed" to the end → "**A row says what the shots show there**, so
    `window` comes first. One claw taught both halves. An agent wrote that it was out of focus. The animal still
    stood there, and the next plan did not mention it (VERIFIED). Then its sharpest frame was opened: the claw is
    in focus, black, and shows little but its glints (MEASURED). More planes would have been shot for nothing. It wants
    light on its edge."
14. D: 410. Add: "Two masters on one placement can be mixed tonight, with plain arrays and a mask. No step of
    the build waits for it."
15. D: 653, P4. "`draw`, the claw first" → "`draw`, on a claw whose answer is known".
16. D: 655, M1, done when, add: "and which black ends have no edge of light".
17. D: 656, M2. "The shelf, opened full" → "The shelf, opened full, and `offer` with its file of choices; the
    tools of section 8 as plain scripts".
18. D: 651, P2, done when, add: "One chosen picture has an HDR version, and you have looked at it on an HDR
    screen".
19. D: 662. "P1, S1, P2, M1, S2, M2, S3, P3, S4, P4, S5, M3, S6." → "P1, S1, M1, M2, P2, S2, S3, P3, S4, P4, S5,
    M3, S6. The next animal is the test: after the first four it can be shot, merged and developed with less
    left over than these three. The price is that your undo in Develop comes one or two weeks later."
20. D: 680, question 4. "such as a claw that no plane shows" → "such as an end that the frame cut off".

## What could not be checked

- The claw at full size, in all four shots and in the planes between those read: the capture was not opened. The
  comparison uses a picture that the rig lane made.
- Whether an edge of light would show the claw whole, or spoil the mirrors. One plane with a white card tells.
- How any of the three looks in HDR or on paper. All were seen on JPEGs and crops.
- The count of 24 faults, sorted by one hand. It rests on what the developing agents noticed.
- The sizes in the build table. They are guesses, as the text says, and finding 4 leans on them.

## Second look, at 555de9426

**Fit for the owner once the eight sentences below are changed.** One wrong figure among them is mine.

**The twenty changes.** Made: 1, 2, 3, 4 (without its second half, which is no loss), 5, 7, 8, 9, 10, 11, 12, 14,
15, 16, 18. Met in other words: 6 (the rule is now for the pits, and needs no depth), 13, 17 (`offer` in P1, five
tools in M2a). Not made: 19 and 20. Both are accepted: M1 now comes third, before the longest step, and the drawn
part is answered by the owner's own note.

**The claw's story** is true in what it concludes. Three things in it are not. *0.42 for a blurred shot* is my
error (corrected in finding 1; MEASURED again at the right place). This also touches `lost`: over the whole crop a
badly blurred shot still agrees at 0.83, so the call must compare fine detail. Even there the frames on both sides
of the sharpest score 0.63, so a slight blur is not told by the number; the eye decides. *Who read what* is
mixed up: two readers said "out of focus", and only then the leader said "lost after the capture". *More planes*
were held ready on a condition, not ordered; the look at the shots stopped them.

**Would the loop have asked the right thing?** Yes (DERIVED). `lost` says *in both*, which leads to the stage or
the curve and not to more planes. `peek` with `p.dark_ends` would have shown dots without an edge, before the long
capture. The last word is left to an eye, and that is right.

**Broken, or still sold.** D: 302 and `words.md` 80 mend the claw by choosing its planes, which finding 1 rules
out. That could at most take away the two blurred patches beside it. One remark, no change asked: section 3 makes
the Cyphogastra's skin deeper, the direction that its owner passed over; the set also holds "even", which he took.

**Exact changes (8).**
1. D: 221 to 222. "Three agents and their leader read that as "lost after the capture", and more planes were
   already ordered. Then somebody laid" → "Two agents read that as "out of focus", then their leader as "lost
   after the capture", and more planes were held ready. Then somebody laid".
2. D: 226. "They agree at 0.97, and a blurred shot of the same claw at 0.42" → "In fine detail they agree at 0.65,
   and a blurred shot of the same claw at 0.14".
3. D: 302. "planes=range(82, 91), inside=claw)" → "planes=range(40, 91), inside=left_eye)" (wish 14).
4. D: 443 to 445. "The first plan after it forgot the claw, and the second asked for more planes, which would have
   been shot for nothing." → "The first plan after it forgot the claw. The second held more planes ready, which
   would have been shot for nothing."
5. D: 449 to 450. "Such a pair is being captured; that it helps is UNVERIFIED." → "Such a pair has been captured;
   that it helps is UNVERIFIED."
6. `evidence.md`, 22. "alike 0.97; a blurred shot 0.42; the sharp one moved by six pixels 0.42" → "alike 0.97, in
   fine detail 0.65; a blurred shot 0.83 and 0.14; the sharp one moved by six pixels 0.42".
7. `words.md`, 14. "how alike they are," → "how alike their fine detail is,".
8. `words.md`, 80. "only planes 82 to 90 in the claw" → "only planes 40 to 90 in the eye".
