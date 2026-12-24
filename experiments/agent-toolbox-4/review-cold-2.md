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
