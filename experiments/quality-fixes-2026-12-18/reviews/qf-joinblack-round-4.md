# Review of qf-joinblack, round 4: the bound and the room

**Verdict: it may merge behind the off switch after five mends of words and one of values. `bounded`
does not replace `on`. The half of round 4 that cures the veils is the room under the ceiling. The
other half, the bound in filled light, costs more than it cures. The rule with room and without the
bound is the better rule by nearly every look here. No value asks for it, and it is one line of code away
(part G).**

2026-12-26. Read: `cf3167b90` on `impl/qf-joinblack`, its record and its whole code difference. Every
picture is a preview of a place from one kept window of each subject, never a whole render. Labels:
MEASURED (I ran it), READ, DERIVED, ARGUED. Scripts, logs and sheets are in
[`qf-joinblack/round4/`](qf-joinblack/round4/). The finished arrays are the author's, but for one arm
of part G. "Round 3" is the value `on`, "round 4" is `bounded`.

## A. The blind look

The rule for the places was written before any was drawn (`blind5.py`): 32 a subject, 12 where round 3
and round 4 differ as shown, 8 where today and round 4 differ, 8 glints, 4 from anywhere. None within
40 px of a place that any record or review names: 1,684 places are spent. The beetle has only 21,
because no more differ there and are unspent. Half are with the glint layer, half without. Two fresh
judges saw one sharp plane and three pictures in a hidden order. They found the blurred picture in 6
of 6 checks, and said the same again at 6 of 6 repeats.

| | better | alike | worse |
| --- | --- | --- | --- |
| Round 4 against today | 46 | 34 | 5 |
| Round 3 against today | 47 | 33 | 5 |
| **Round 4 against round 3, all 85** | **9** | **62** | **14** |
| dragonfly, 32 | 6 | 22 | 4 |
| scarab, 32 | 2 | 22 | 8 |
| beetle, 21 | 1 | 18 | 2 |
| with the layer, 43 | 6 | 32 | 5 |
| without the layer, 42 | 3 | 30 | 9 |

- **Brief 4 asks for 1 of 32 at the most: missed on all three subjects** (4, 8 and 2 of 21).
- **Where round 4 loses:** more glow beside a glint (scarab 4177,4551; 4360,4346; 4442,4885), a lit
  thing darker (dragonfly 2775,2928; beetle 4130,3829; 4601,4588). The losses are small ones.
- **The pool leaves out what round 4 was made for.** The nine veils are spent places. They are up to
  60 px wide, and round 4 wins there. So 9 to 14 is a fair figure for new places, not for the picture.
- At glints the two are alike at 24 of 24.

## B. The same by measure, at spent and at unspent places

`truth5.py`: every patch where an arm's colour changes by over 25 of 255, held against the sharpest
plane. Nearer or farther means by over 8 of 255. Ten made veils are found in ten of ten, in five of
the six runs. In the first run, the dragonfly's with the layer, they were laid too faint, and none was
found.

| Round 4 against round 3, with the layer | all: nearer, farther | unspent: nearer, farther |
| --- | --- | --- |
| Dragonfly | 19 (5,902 px), 27 (4,627 px) | 3 (186 px), 9 (1,211 px) |
| Scarab | 2, 7 | 1, 6 |
| Beetle | 4, 8 | 1, 1 |

**This is how much the figures at spent places can be trusted: they show what the mends were made to
do, and not what they cost.** On the dragonfly round 4 wins by area only through the spent places.

Against today both rules hold up at unspent places: with the layer round 4 is nearer at 19, 42 and 3,
farther at 6, 0 and 1 (dragonfly, scarab, beetle).

**The largest loss is not in the record.** Two lit things beside the brightest blue, which earlier
records name as gains of round 3 (green, DN):

| Place | sharpest plane | today | round 3 | round 4 |
| --- | --- | --- | --- | --- |
| dragonfly 2828,3106 | 7,105 | 1,464 | 7,074 | 1,557 |
| dragonfly 2834,3014 | 8,912 | 720 | 8,840 | 684 |

Round 3 brings them back whole. Round 4 puts today's dark hole in their place. Fine lines say the same
(`thin5.py`): against round 3, round 4 loses 19 and wins 3 on the dragonfly, 2 and 0 on the beetle, 0
and 0 on the scarab. Against today it wins 127 and loses 3, 32 and 0, 99 and 3.

## C. The room under the ceiling, by the code and by made data

- **Sound for every order of the planes.** Twelve planes in four orders: 0.008 DN of a top of 68,178
  apart, as `on` is (MEASURED, `probe-round4.rs`). A weight depends on its own plane only (READ).
- **Ratios stay** where neither end cuts: all planes of a size share one reference (DERIVED).
- **It does change merges that had no tie, at the lower end.** 24 planes, faint texture, no shorter
  exposure: 9 to 73 % of the pixels change, by 0.13 of one plane's noise at the most. What is kept of
  the texture and the distance from the truth are the same to three digits, at 27 kinds of texture. No
  harm.
- **So `bounded` and `room` change a stack that has no shorter exposure; `on` does not** (0 px). The
  test `without_a_shorter_exposure_nothing_changes` holds only `on`. The record and the register do
  not say it.
- **A number is wrong.** Planes tie at the lower end under 3.7 times their noise power, and not under
  5.4: the cut is at 24 x 64 x e^(-60/8) = 0.85 of the floor, over a floor of twice the noise. Before
  2.07.

## D. The bound in filled light

**"Twice" is no property of light.** It is the ratio with which the fold pools sizes. What a true
thing does from size to size (DERIVED, noise power falls to a quarter at each): the evidence of a
sharp edge grows 4 times, that of a smooth round light up to 64 times, below its own width. A bound of
2 cuts both. An edge survives because its rivals are cut as well. A smooth light has nothing at the
finer sizes, so it falls back to its true noise, which is today's fault again.

Made data (24 planes, a round smooth light, sharp in one plane; its top as a share of the true top):

| Top, DN | Width, px | today | round 3 | round 4 |
| --- | --- | --- | --- | --- |
| 60,000 | 1.5 | 0.21 | 0.96 | 0.88 |
| 60,000 | 3 | 0.26 | 0.95 | **0.65** |
| 60,000 | 6 | 0.32 | 0.95 | **0.50** |
| 60,000 | 12 | 0.41 | 0.93 | **0.58** |
| 60,000 | 20 | 0.39 | 0.95 | 0.75 |
| 20,000 | 6 to 20 | 0.67 | 0.94 | **0.67** |
| 400,000 | 1.5 to 20 | 0.95 | 0.95 | 0.95 |

Grain of 3 % on the light does not help. **So for a broad glow round 4 gives back most of what the
rule won.** On the kept windows it is rare, because real glints have edges (`broad5.py`, joined areas
over the clip, 150 px or more): round 4 is under round 3 by over 0.05 of the sharp plane at 5 of 44
areas of the dragonfly, 6 of 41 of the beetle, 2 of 33 of the scarab. The worst: dragonfly 2213,3799
from 0.84 to 0.66 (today 0.52), and without the layer 1811,5571 from 0.98 to 0.56. It is not always a
loss: at scarab 5116,5376 the sharpest plane has 14,789 DN, round 3 21,620, round 4 15,367.

## E. The veils that remain and that come back

| Place | lighter than the sharp plane: today, round 3, round 4 | What it is |
| --- | --- | --- |
| dragonfly 2777,3206 | +5, +39, +29 | a thin dark seam that light bridges; the rule's own; stays with every rule |
| dragonfly 2784,3266 | -67, -16, -23 | **not proved**: my sharp plane has bright light across the seam, and all three rules are nearer to it than today |
| dragonfly 3020,3098, no layer | +5, +2, +38 | red glow out of a pink glint; **the bound's**: round 3 has none |
| dragonfly 2396,4744, no layer | +2, -12, +32 | white light over the dirt under a glint, in place of the purple; **the bound's; not in the record** |
| scarab 3726,4260, no layer | +7, +4, +47 | glow under a glint; **the bound's** |
| scarab 4324,5268, no layer | -5, -20, +22 (under my limit of 25) | glow beside a glint, plain by eye; **the bound's** |
| dragonfly 2123,4670 | +44, +2, +26 | back; without the layer +35 |
| dragonfly 2676,3144 | +27, -10, +23 | back |
| dragonfly 2130,4053 | +40, -7, +18 | back; without the layer +29 |
| dragonfly 2818,3724 | +25, -4, +16 | back; a purple rim; not in the record |
| dragonfly 1799,4149, no layer | +30, +4, +20 | back by measure, hardly by eye |
| scarab 3764,5300 and 4018,5214 | +28 and +40, 0 and +11, +13 and +12 | back; not in the record; two more without the layer |

**Why they come back:** where the bound holds a filled plane down to its true noise, the fold weighs
it as today's merge does, and today's glow round the glint returns with it. The numbers of part G show
it: with the room and without the bound none of the bound's veils is there. The first row is another
thing.

By my count 4 of the 11 veils that round 3 takes from the dragonfly with the layer come back, 5 of 11
without it. The record names four, the register says "eight of fifteen": two measures, and the reader
cannot tell.

## F. Off, and `room`

- **O holds.** My own made stack (coloured glints, 12 planes, exposed twice), card and processor:
  unset against main's program (`0bc42abdc`), and `on` against round 3's. 0 of 983,040 values differ
  in the light, the picture and the depth. The master files are equal byte for byte. **The picture
  files differ in one tag, `Software`:** its text is six letters longer (`-dirty`), so two offsets
  move by six bytes. That was ARGUED in the record and is now MEASURED. `bounded`, `room` and `on`
  against unset differ in 805,960, 547,266 and 770,009 values, and one changed bit is found. Card and
  processor agree in all four.
- **`room` is no gain: right, and it should go as a value.** On the finished windows it moves no pixel
  by over 1 of 255 on the beetle and the scarab, and 566 px by over 5 on the dragonfly (the most 23).
  No glint, no line and no patch changes. The record says 0.15 % of the beetle over 5; I find none. A
  value that does nothing is one more thing to test and to explain. The constant stays, inside
  `bounded`.

## G. The arm that nobody had made: the rule with room and without the bound

The record tried the rule with both mends, and the first mend without the rule. It never shows the
rule with the first mend alone. Its Python copy had said that this cures all nine veils. I built it:
`cf3167b90` with one line changed (`OneExposure::rules()` is true for `room` too), run on the card on
the three kept windows (`roomy5.py`). The same build with `on` gives round 3's arrays: 0 values differ
on all three.

| Against round 3 | rule + room | round 4 (`bounded`) |
| --- | --- | --- |
| Scarab, px off by over 25 of 255 | **0** | 4,302 |
| Beetle, the same | **0** | 4,018 |
| Dragonfly, the same | 14,165 | 29,128 |
| Dragonfly patches, nearer the sharp plane | 10 (5,852 px) | 19 (5,902 px) |
| Dragonfly patches, farther from it | **3 (854 px)** | 27 (4,627 px) |
| Dragonfly: veils added; today's that come back | **1; 0** | 1; 4 |
| The same without the layer | **1; 0** | 3; 5 |
| Glints under 0.7 without the layer: scarab, dragonfly, beetle | **24, 21, 2**, as round 3 | 25, 29, 2 |
| Broad areas that lose over 5 % of their light: beetle, dragonfly, scarab | **0, 0, 0** | 7, 7, 2 |
| Hair 1820,5552 without the layer, of the shot | **0.74**, as round 3 | 0.49 |
| Lines lost, won against round 3, dragonfly | 9, 0 | 19, 3 |

With the layer where nothing else is said; away from the cut sides (`sum5.py`, `area5.py`,
`table5-roomy.txt`, `thin5-roomy-*.txt`). The one veil it adds is 2777,3206, which every rule has.

- **By eye** (`eye5-dragonfly-*.jpg`): the clouds at 2720,3514, 2826,3564 and 1670,1956 are gone; the
  lit things at 2828,3106 and 2834,3014 are whole; none of today's veils of part E is back.
- **A second blind look**, one fresh judge, the same 85 places, which were drawn before this arm was
  made (`blind6.py`; 53 are alike by the numbers, 5 of 5 blurred pictures found): **against round 4
  better 24, alike 4, worse 4. Against round 3 better 8, alike 20, worse 4.** Round 4 against round 3
  here: 7, 4, 21. On the scarab this arm and round 3 are the same picture, and still the judge split 2
  to 2: that is the noise of these votes. On the dragonfly it is 6 to 2.
- **What it does not cure:** the purple patch at 2392,4741, the beetle's haze at 5062,3605, and the
  lost lines. The bound cures the first two.
- **What it is not:** tuned by me. It has no number but the author's 24. But the three subjects are
  the ones that 24 was chosen on.

## H. `on` or `bounded`

**Neither `bounded` nor both with a table: `on` stays until the rule with room has a value of its
own.** Until then, for a photograph's recipe:

| Subject | Reach for | Why |
| --- | --- | --- |
| Scarab, beetle | `on` | no veils to cure; `bounded` loses 8 and 2 blind places and wins 2 and 1 |
| Dragonfly | `bounded`, with the layer | the nine veils are the worst fault in the picture; blind 8 to 0 against today |
| A stack that nobody has looked at | `on` and `bounded`, and look | the veils were seen on one subject of three |

The rule with room would replace both lines.

## Before the merge

1. **Values.** Drop `room`. Let the rule with room and without the bound have a value instead (say
   `roomy`), so that the next lane need not build it. Merging without that is possible, but then the
   best arm has no name. If it comes, its own tests: the four orders, and off and `on` unchanged.
2. **The register's text and the record:** `bounded` and `room` change every stack, also one without a
   shorter exposure (by at most 0.13 of the noise on made data).
3. **The price of the bound:** a broad smooth light keeps 0.50 to 0.75 of its top where `on` keeps
   0.95, and the lit things at 2828,3106 and 2834,3014 are lost again. It is in neither text.
4. **The number** "under 5.4 times their noise" is 3.7, in the code's comment and in the record.
5. **"Eight come partly back"** and "four": one measure in both.
6. The record has lines of up to 136 columns; the house has 104. One word: "It cures the nine veils"
   is right for the nine, but the summary should say that at new places it is worse than round 3.

## The next round

**One short round, then stop.** (1) Give the rule with room its value, and drop `bounded` unless
somebody can bound only what part E's purple patch needs. The purple patch at 2392,4741 is the one
large fault that is left, and one place is no ground for a rule: lay today's picture back there, in
that photograph's recipe. (2) Try the arm on a subject that nothing was tuned on. That is the only
thing that can move it towards a default, together with rule 51's timings. (3) Then the lane should
stop. The lost lines (hair, beads, seam) come from the last clamp, which is no part of the join, and
`qf-pitcard` builds its cure. Nothing in this lane should be tuned on those three lines again. When
the card can read twice, the join of the two is the next question: today the program refuses
`STREHL_PYRAMID_PITS` beside the rule, and round 3's gain and the pit cure's gain lie partly at the
same places, the dark holes beside bright light (ARGUED).

## Not checked, and limits not kept

- Not checked: whole renders; timings; the suites (the author's runs are READ); a subject that nothing
  was tuned on. The lost device of the author's first run stays ARGUED.
- The judges of the blind looks are models, not the owner, and noticed that some places came twice.
- Scarab: the broad areas are 1.2 to 1.4 of the sharp plane in every arm with the rule. I did not find
  out why; so only the differences between arms count there.
- The first read of the places and one round of developing ran without a card ticket. The toolbox's
  Develop starts the program for it, on the processor. Later ones had a ticket.
- The author's developed pictures hold today's picture in a band of about 110 px along the window's
  cut sides. The "unspent" column
  of part B is the one figure that has patches from there.
- A light Python process waited in the card's queue while another one worked.

# Round 5: a short second look at `untied`

2026-12-26. Read: `92c9cecd7`. The merged head `0a465e3ac` carries the same lines of this lane in the
engine's files (compared line by line); it was not built or run here. Scripts: `round5/`.

**Verdict: may merge behind the off switch, as it stands.** The points of wording below are not
conditions.

**The code is the one line, and nothing more.** READ against `cf3167b90`: every form of the switch now
splits the noise as `on` does; `untied` alone has the room, from size 2 on; the bound is gone from the
processor's fold and from the card's (its flag 16 too), and the step that remains is the one from before
round 4. MEASURED: the kept `untied` windows against my arrays differ at 0 values on all three subjects,
with the glint layer and without. They differ from `on` at 7 to 25 million values, so the comparison
can fail. Card against processor, and off and `on` against round 3's program: the author's logs say 0
everywhere (READ).

**`bounded` and `room` are gone.** No branch, flag, register line or message names them. One test does,
to show that both are refused. Some of the lane's own scripts still do. `round4/flat-light.rs` no longer
builds and does not say so: it needs a word that it belongs to `40f743b20`, as `run.py` has.

**The record is true to round 4.** Every figure that it takes from parts A to G is right. It could add
one: `untied` has as many dim glints as `on` (24 on the scarab, 21 on the dragonfly and 2 on the beetle,
without the layer).

**The fresh subject is worded fairly.** Its last paragraph says what the window cannot show. Three
notes:

- **5 better, 12 alike, 3 worse is a result for the rule, not for `untied`.** `on` has the same votes,
  and as shown the two differ by at most 1 of 255, also two stops brighter (MEASURED). Whoever quotes
  the votes should say so. By layer: with it 4, 6 and 0; without it 1, 6 and 3.
- **"No veil comes" holds, and more widely than the record measured.** Its search reads colour only and
  would miss a grey veil. Mine reads light too: with the layer no patch of 25 px is over 25 of 255 off
  today's picture. Without it, against today's picture without it, six are. All six are glints that
  keep more light, and no gap is filled (by eye).
- **The three lost votes are the layer's: holds at two.** The record's numbers are means over a wide
  square, and close together. In a square of 16 px at 3577,5576 and 2899,4514 `untied` is 8.7 and 8.8
  of 255 off the sharp plane without the layer, and 4.3 and 2.6 with it. Today has 12.2 and 11.8
  without it, 4.3 and 2.6 with it. At 3692,5119 all arms are alike there (5.4 to 5.5), so that vote is
  not explained.

One gap in the tests: none in the suites folds `untied` on the card. The proof is the author's hand run.

## Which value for which photograph today

| Subject | Value | With it |
| --- | --- | --- |
| Scarab | `on` | no layer, by little, for the colour of the cores (the review of `qf-glintrule`) |
| Beetle | `on` | no layer, for the same reason; look at the haze at 5062,3605 |
| Dragonfly | `untied` | the layer on; today's picture laid back at 2392,4741; look round 2700,3500 |

On the scarab and the beetle `untied` gives the same picture. `on` is named because it has been looked
at more. For the dragonfly this replaces both `bounded` (part H) and today's merge (the review of
`qf-glintrule`). `untied` with the guard was not tried by anybody. A new photograph: `untied`, held
against today on kept windows first, because it is `on` without the one large fault that `on` has shown.

## Before `untied` could replace `on`

1. **A subject that has veils under `on`, and on which nothing was tuned.** `untied` must take them
   away and add none. Choose the window for it: bright light beside a dark gap, and not where the most
   glints are. If five more subjects show no veil, that is an answer too: then the choice matters little.
2. **The nine lines round 2700,3500** looked at beside the sharp planes, by the owner. They are the only
   known price.
3. **A real stack without a shorter exposure, or a part of one, looked at.** `on` leaves such a stack
   alone and `untied` does not. Only made planes were measured.
4. **One whole render** of the dragonfly with `untied`.
5. **A test in the suite that holds the card to the processor with `untied`.**

Replacing `on` needs no timings, as both stay behind the switch. A default needs rule 51's timings and
the owner's word as well.

**Not checked:** the suites, the merged head's build, whole renders, timings. No card job was run.
