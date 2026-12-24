**Fit once ten sentences change.** Three of them (3, 5, 6) need a decision first: the text can be read two ways.
Read: the main text of pass A (5a20b403d), its nine side files, `AGENTS.md`, two embedded pictures. Nothing was run.

## The ten changes (line numbers of the main text unless a file is named)
1. **234, `look`.** Add: "Every look carries the master's `x, y` along its edges, so a place can be read off it." All
   three sessions begin with typed places, and no sentence says where they come from. Pointers missed by 80 and 280 px.
2. **466 to 468, the page.** Add: "`box=` is left, top, width, height, in mm. `on=` with `at=` is where a pointer ends, in
   the master's `x, y`; a `box=` beside them is where its words stand. Without it Strehl places them."
3. **467, what the beetle's pane holds.** Write `c.pane('beetle', S, ...)` and: "`S` is the photograph as it stands now, and
   the plate follows it. A kept name, `'deep'`, never changes." Today `compositions.md` 48 says the plate is drawn
   again when its picture changes, but the picture shown is a kept version, and that cannot change.
4. **479, the hand.** "What your hand has moved, retyped or taken away stays so when the code runs again, as long as the
   pane keeps its name. The run lists what it left alone." Today only *moved* is promised, here and in P5 (749).
5. **484 to 487, a pane taken out.** Add: "Taking a step's pane out, `d.pane('dust', None)`, shows the picture without that
   step in this composition only. `undo(S, step=)` takes it out of the photograph." Today 484 says the steps run again,
   and 486 says a pane changes no pixel. I could not tell whether I had just altered the picture.
6. **514 to 519, the mix.** There is no call for the mixing itself; `how=` (`words.md` 18) has no values. Put three lines:
   `S = stack(['harsh', 'crossed'], name='two lights')`, `soft = field(S.passes[1], 'master')`,
   `layer(S, soft, inside=pits, name='pits from the crossed light')`, and: "`S` begins as its first pass. What you
   take from another is a layer with a mask, so it is a pane too." Then 515, "was made this way, by hand", sent me
   wrong: write "was made without this call, from two masters and a mask". Name `use('mix')` here.
7. **428, completing.** Add: "Of a torn part, the mask holds only what is missing, and its joints start at the break. The
   stump stays as captured." I had to guess what to outline where there is nothing, and whether the stump is replaced.
8. **539, one word for six legs.** Give `draw` the words `name=` and `why=` (`words.md` 21 has neither), and add: "`with
   step('legs'):` round several calls makes them one step; `undo(S, step='legs')` takes it back." Side files only split with it.
9. **469, the pen.** `my_drawing` is never shown, and the pen's words have no arguments anywhere. Put one:
   `def my_drawing(g): g.line([(2300, 5200), (3150, 5120)], width=0.1, colour='amber')`, and: "Places are the master's
   when the pane hangs on a subject; widths and type are always mm." "Just about anything" rests on this one line.
10. **165, handing on.** Replace "A second agent begins there" by: "`stack(name)` prints what is there: versions, named
    parts, compositions, open asks. `S.history()` tells how it came about. Each agent signs with its own name, and a
    bare `undo` reaches only that name's steps." No call lists parts or compositions, and nothing says how to sign.

**Smaller.** 143, "Which way?": add "Words, lines, a plate, a separation: `compose`. A part missing or badly posed: `draw`."
222: say how to type a scale (`S.scale = 4.1`). 437: say that after a move `x, y` is where the part lies *now*; 211 says
it is the master's. 476: add `story`, and that these tools are called with the page, `use('legend')(c)`. 488: a *record*
is named how? (`source='record: slide 3'`). 598: say that `story` writes that sentence and drops it after an undo.

## The three sessions
- **1. The plate. Began: yes. Finished: yes, with the shelf's tools; not with my own code (9).** `S = stack('beetle')`;
  `look(develop(S, version='theirs'), at='whole')`; looks at each part, places read by guess (1); `keep(S, 'for the plate')`;
  `c = compose(S, 'plate', page=(418, 356))`; `c.pane('beetle', 'for the plate', box=...)`; `use('pointers')(c, ...)`;
  `use('detail')(c, ...)` twice; ask the owner for a length, then `use('legend')(c, of='beetle')`; `look(c)`;
  `develop(c, out='plate.pdf')`. He drags a label; I run it all again and it stays, by 480. *Guessed:* `box`, the label's
  place, `S.scale`, whether `'theirs'` may lie on a pane. If all he has is a file, `stack('old.tiff')` stands in
  `assumptions.md` 42 and nowhere else. *Sent wrong:* nothing.
- **2. The moth. Began: yes. Finished: by half.** `whole = field(S, 'right antenna tip', points, joints=...)`; `gap =
  field(S, 'left antenna tip', guessed points, joints=...)`; `draw(S, gap, by=twin(whole))`; six parts, my own mean of left
  and right, six times `draw(S, leg, by=leg, joints=new)`; `offer(S, pairs, blind=True)`; the plate with `use('story')`.
  "Undo the legs": `S.history()` for six numbers, six undos. The antenna stays, clearly. But the plate shows the kept version,
  legs still posed, and a typed "legs set in one pose" would stay too (3). *Guessed:* the gap's mask, `leg.joints`, the
  middle line, whether a feathery antenna needs `ground` first. *Sent wrong:* `compositions.md` 48.
- **3. Two lights. Began: yes. The mix: only by guess (6). The rest: by half.** `S = stack(['harsh', 'crossed'])`; then I stood
  still, tried `fold(S, how=?)`, and fell back on two masters, a mask and `layer`. `lost(S, at='grid')`; `d = compose(S, 'how
  it was made', S.panes(show='did'))`; `d.apart, d.turn = 1, 52`; `d.pane('dust', None)`, effect unknown (5); `keep(d,
  'for tomorrow')`. The second agent opens a joined stack that has no name, and must be told the page's name (10).
  *Guessed:* the unit of `z`, the panes' names, where the two captures stand in the pile. *Sent wrong:* 484 to 487, 515.

## Doubts
- `lost(at='grid')` on two lights may list every glint that was dropped on purpose. Call it a list to look at, not a debt.
- *Layer*, `draw` and *pane* stayed apart for me, by 486. *Pass* and *stack* did too, by 184. *Part* and the tool `parts` (387) did not.

## Last look (22fcce914)
**Fit once six sentences change.** Sessions 1 to 3 can now be finished; session 4 cannot, for want of its way back. All
ten changes above are in, and none of the three old sentences sends me wrong any more. On paper only; nothing was run.

1. **520 to 523, the way back.** `offer` returns at once, he answers hours later, and nothing says what I type then. Put:
   `answer = offer(S, ['plain', crossed], ask='Where do you want the second light?', paint=True, out='page.html')`, then
   "The first side lies below, the finger lays the second. The page gives back a short text. `answer.read(text)` puts it
   into the history; `S.answers` finds it tomorrow, for another agent too."
2. **522, who makes the step.** "The answer is a mask, a step with you as its author" reads as if the step were there
   already; `words.md` 27 has me call `layer`. I would have laid it twice. Put: "The answer is a mask. The agent lays it,
   `layer(S, crossed, after='curve', inside=answer.mask)`, and the step names you as its author."
3. **535 to 538, a crumb comes back.** I cover a crumb on `S`, then lay the crossed picture over it: it has the same crumb,
   and `detail='finer'` takes whatever shows more. Add: "Covers are made on each pass, `retouch(S.passes[1], crumb)`, at
   the same address; where one was made on either, `detail='finer'` keeps out." The author should check this one.
4. **333, 531, 532, `calm`.** It is a mask in sections 7 and 9 and a function in section 8 (390), where a reader meets its
   only definition. Call the mask `dull`, and say once: `dull = field(S, 'dull', points)`, "where the crossed light goes".
5. **433 and `parts.md` 51, the twin's half.** Add: "Mark the same stretch on the twin, from the joint that answers to the
   break." I had a whole antenna to lend and half a one to fill. And `mirror(right_foot)` stands beside `field(S,
   'mirror')`, the shine, and the mask `mirrors`: write `joints=flipped(right_foot)`, and say over which line it flips.
6. **492, a word he retypes.** Add: "A word that your hand retypes becomes *given*, by you." Otherwise his correction
   keeps my mark, *seen, unchecked*.

**1. The plate: finished.** `S = stack('beetle')`; `S.scale = 4.1` when he has told me; `c = compose(S, 'plate', page=(418,
356))`; `c.pane('beetle', S, box=...)`; `pointers`, `detail`, `legend`, `story`; `look(c)`; `develop(c, out='plate.pdf')`. He
drags, retypes and removes; the same code again; all three stand, and the run lists them (481). *Guessed:* the colour of
the page itself. *Sent wrong:* nothing.
**2. The moth: finished.** `tip = field(S, 'right antenna end', ...)`; `gap = field(S, 'left antenna end', ...)`; `retouch(S,
gap, by=twin(tip), name='antenna')`; `with step('legs'):` six calls; `use('story')(c)`; then `undo(S, step='legs')`. The
antenna stays, the plate follows, its sentence goes (483). *Guessed:* the twin's half, and that `even` (423) is my own
table, made from `leg.joints`. *Sent wrong:* nothing; but `legs` is a mask at 199 and a list at 423.
**3. Two lights: finished.** The three lines at 529 to 531; `lost(S, at='grid')`; `d = compose(S, 'how it was made',
S.steps(show='did'))`; `d.pane('dust', None)`: the page only (487). Tomorrow `stack('two lights', author='second')` prints
steps, parts and pages. *Guessed:* the other values of `detail=`. *Sent wrong:* `calm` (4), and 535 for a covered crumb (3).
**4. The painted answer: begun, not finished.** Before: `crossed = develop(S.passes[1])`, and the `offer` of change 1; he says
*Send* (guard 2). After: the text is in my hand and I have no call for it. With 1 and 2: `answer.read(text)`, `layer(...)`,
`look(S, beside='plain')`, `keep(S, 'as you painted it')`, one more `offer`. *Guessed:* which side is painted, `answer`.

**Smaller.** 113: `leading` is nowhere on the first page; the comment should name `words.md`, "The pit, whole". The gallery
helped: its line on the finger (45) told me of the short text, which the main text does not.
