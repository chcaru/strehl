# CONFIRMED: the filled blue rows draw the bars. But the cure as worded dims small lights, and its gate lets a blur pass

**What an engine lane should build.** Where a group of four is put together, blue whose sample lies on a
filled row is written new from the nearest rows that are not filled, **led by the green and red that the
group holds at that very px**. Not plainly from the blue beside it, and not from the next plane.
**By which measure.** The filled rows must come out like the rows of the same rest of six that are not
filled: neither more bars nor fewer, neither too blue nor too green. And the same cure, done to those plain
rows, must give back what was read there. "From 124 to about 6" is not enough (point 7).
**How much it is worth.** At full size a person sees nothing of it. See point 6 before a lane is given to it.

Read at 6cc33e9db. All here is run by me with my own code (`probes/`), on planes of kept windows, read only:
no fold, no fill, no render, no capture. Places are x, y of the finished file. "Bar of half" is the author's:
green over blue at a px, 1.5 times or more what it is at both px beside it. Rates are in a million lights.

## 1. The two counts, and the null

MEASURED, `count.py`, `bars26.py`; my own way from the picture to the sensor.

| | filled | same rest, not filled | all others |
| --- | --- | --- | --- |
| bars of half, px | 346 | 4 | 64 |
| in a million lights | 124.4 | 1.4 | 5.7 |
| upright bars of the window | 17 of 20 | 1 | 2 |

- Both counts come out the same, to the px. The 346 lie in 248 separate lights, so they are no few lights
  counted often. But ten of the 66 planes hold 291 of them.
- **"Chance gives 3" is right.** Of the lit px on usable rows .165 have their blue from a filled row: 3.3 of 20.
  17 or more by lot: p 3e-11. The hardest null I can think of is that only rows of this rest of six could hold
  a bar, half of which are filled: 10 of 20, and 17 or more has p .001.
- **The list slid along the sensor.** If the rows are the cause, only the true place of the list may have the
  bars. Slid by 2 or 4 rows it has 3 to 13 in a million, where it stands 124. Slid by 6, 12, 18 or 30, where
  about half of it falls on filled rows again, 37 to 72 on both halves alike.

## 2. Something else at the same rows? No

- **A class of the pattern:** no. Rows of the same rest, the same parity, the same shot have 1.4.
- **The edge of the window, line noise:** no. Both would go with neither the list nor its slides.
- **A step of the engine:** no. VERIFIED in the source: the list is read only under
  `STREHL_FILLED_SITES=noise`, which is off by default and is named in none of the kept windows' switches;
  even then it changes the noise model and no value. `assemble` refuses. No other stage knows sensor rows of
  this kind. So the engine has no way to make a fault at these 520 rows and at no others.
- **Other programs, other animals.** The dragonfly's window: 364 against 50 and 71. The scarab's third place:
  382 against 138 and 143. Both were filled by clean programs. MEASURED.

It is a camera fault, and the cure belongs where the shots are put together.

**The control that the author did not draw out.** Of the 5.7 on "all others", most stands beside filled rows and
leaks from them when a plane is laid in place. Rows that touch no filled one have **1.6**. MEASURED, `cure.py`.

## 3. An independent sign in the shots: two, and they are strong

The list came from the noise of flat fields. Neither of these uses it but to sort.

**Noise in this stack's own even places** (`sign.py`, four levels of light, 1.15 million sites on filled rows).
Blue on the filled rows has **.53 to .56** of the noise of other blue rows; the same rest, not filled, 1.01 to
1.02; green and red at the same px .99 to 1.00. Slid by six rows it falls apart (.87 and .68). MEASURED.

**What the blue follows at small lights** (`follow.py`). A plain row's blue goes with the green of its own px. On
a filled row it does not at all, and goes with the green of the px beside it:

| Weight of | green here | green beside, along | green beside, across |
| --- | --- | --- | --- |
| filled, beetle | **-.08** | +.52 | +.60 |
| same rest, not filled | +.48 | +.22 | +.23 |
| all others | +.43 | +.24 | +.26 |

MEASURED, 620,000 to 2.5 million px, halves of the planes agree to .02. The scarab gives -.08 against +.38 and
+.39. So the value there does not know its own place. That is the bar, both ways: a green px between two violet
ones gets too little blue, a violet px between two green ones too much.

**It is not a mean of the four nearest blue px.** Such a mean would have a quarter of the noise, not half, and P6
found that a filled site shares little of its noise with any neighbour. How the camera makes it stays open.
`rule.py` and `form.py` tried to read the rule against planes farther off as the truth: too few px, no answer.

## 4. What rests on the uncommitted program

- **Not the cause.** It is counted on stored planes: sensor values put together and laid in place. The same
  signs stand in the two windows of clean programs, one of them filled with `STREHL_SITE_HITS=reject`.
- **The figures of the beetle do:** 124, 1.4, 5.7, 26 bars. A clean fill may move them a little. A gate should
  be read before and after on one program.
- That hits were not taken out does not matter: a hit lights one site of one shot, not a list of rows.

## 5. The level bars

They do not weaken the cause; they fit it. In the planes, **118 of 125 level bars of half lie on filled rows
too**: 42 in a million against 0.0 and 0.6. MEASURED, `bars26.py`. Upright to level is 124 to 42, three to one,
and in the picture the author counted 92 to 29, which is the same. So a filled row draws both, as his made one
does, only in another measure.

None of the four level bars named in the window is one of them. Of the seven bars left, two stand one row beside
a filled one (4869,4378 and 4526,2912) and may be its leak. The other five have nothing to do with the rows.
Seven in 24 is about what the other rows give in a picture that has some green of its own. ARGUED.

## 6. How much it is for a picture

- "Too blue by half": 383 against 48 and 84, repeated. Beside no filled row it is 55. Right.
- Even light is spared: right.
- **What a person would see.** `seen.py`: each px of the window from its sharpest plane, as read and cured, with
  colour made stronger as the finish does. .7 % of the px change by more than 8 steps of 255, .12 % by more
  than 20; seen a little softer (1.2 px), .09 % and .006 %. It is no fold, only a stand-in for one. I laid the
  crops side by side: at full size I see **no difference**, at 3 times I find single px if I know where, at
  6 times green and blue specks go. My own eye, not blind.

So: nothing at full size; cleaner small lights for somebody who enlarges to 3 times or a print that does. It is a
true fault, in every picture of this camera, and a small one. Before a lane builds it in the engine, rule 57 asks
for one finished picture that shows it.

## 7. The gate

**The cure as worded fails its own second half.** "Blue should come from its neighbours", done plainly
(`cure.py`, by hand on the planes, one px to one side and two to the other):

| In a million lights, on filled rows | bars of half | by a tenth | too blue by half | small lights, against what was read* |
| --- | --- | --- | --- | --- |
| as it is | 126 | 919 | 389 | |
| blue from the rows beside | 19 | 378 | **502** | **.76** (lowest 5 %: .51) |
| the same, led by green and red | 0.0 | 1.8 | 2.2 | .93 (lowest 5 %: .79) |
| *rows of the same rest, not filled: the aim* | 1.4 | 448 | 49 | 1 |

(* the cure done to the rows that are not filled, where the truth is known.) MEASURED, every second plane, the
lead learned on others. Plainly, 11 of the 17 bars named in the window stay; led, 1 of 17 (`seventeen.py`).
Plainly, a small blue light loses a quarter of its blue.

**"Or from the next plane" does not work.** A place moves .36 of a row from plane to plane, so it stands on a
filled row in the next plane too at 80 %, two planes on at 60 %, four on at 33 %. MEASURED, `drift.py`. That is
also why the merge does not average the bars away.

**How the gate is fooled.** Each of these passes "124 to about 6":

- blue made smooth across all rows of the picture: 4.7. It dims every small light, filled row or not;
- green pulled down wherever it stands out: 0. No light "dims" if only blue is asked;
- the led cure itself: 0.0, where plain rows have 1.4, and 1.8 by a tenth where they have 448. It takes out
  the animal's own changes of colour from px to px on one row in six. The gate would call that perfect.

**An input that makes it fail:** the plain cure (19 and not 6), and the list slid by six rows. And "about 6" is a
figure of this beetle: the dragonfly's plain rows have 50, the scarab's 138.

**A fair gate**, on the beetle's and the dragonfly's window, one program with the switch off and on:

1. On filled rows, bars of half, bars by a tenth and "too blue by half" come to those of the same rest not
   filled, from both sides: not over 1.5 times, not under .5.
2. The same cure done to the rows of the same rest that are not filled, as a placebo: small lights keep a
   middle of .95 or more of the blue that was read, the lowest 5 % .80 or more. The led cure by hand has .93
   and .79: near, not there. Even light within .5 %.
3. Green, red, and every px that takes nothing from a filled row: byte for byte as before.
4. Must fail first: the plain cure, blue made smooth, the list slid by six rows.
5. One finished picture at full size and at 3 times, before and after, to somebody who is not told which.

The figures of 1 and 2 are my proposal, to be fixed before the lane's first run.

## Limits

- The window's planes are laid in place already. I used px that lie nearly on a sensor px; a single shot was not
  opened. The cures were made by hand on such planes, not in the assembly.
- The two finishes and the 95 bars outside the window were not looked at. That the same rows draw most of them
  is ARGUED, now better: three windows of three animals agree.
- I read the author's finding before I made my measure. The slides, the noise and "what the blue follows" could
  have broken it, and did not.

## Two numbers

1. By hand 239 lines, against 1 call of the bench (`window`, with `planes`, `whole` and `where`).
2. The first result that somebody can repeat with one command came about three minutes after the start:
   `python -B count.py 2` in `probes/`.
