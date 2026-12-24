# Review of agent toolbox 3: the engine

**Verdict: fit after the changes listed.** The port does what its designer says. The reasons given for
it, and some of the prices, do not hold as written. The three changes that matter most:

1. **Picture 3's scratches already come back on main, without an agent's program.** The haze rule does
   it behind its switch, and keeps the tones. Picture 3 is not "the best reason to open the engine", and
   its "first step" is done.
2. **A true look at the whole picture exists and is fast.** The export's own pixels at screen size took
   0.26 s, or 0.6 s with Relief. The table's 1600 x 1000 rows are *quick* views and do not say so.
3. **Say what the port runs on, and what its guard is.** Only four-shot stacks on the card, `share` only
   with the restoration off, never with the haze rule. "Checked" can be walked past, and a very slow
   program can reset the card for every program on the PC.

Reviewed: `docs/proposals/2026-12-agent-toolbox-3.md` at `591de4e02`; line numbers are its lines. This
record covers the engine, the costs and the build order (part Y). Taste and expression belong to the
other review. Labels as in the proposal. All times are on a busy PC, for orientation; none is a rule 51
timing.

Programs of this review: `base.exe` (`ef4d8976`, the branch's engine without the port), `hand.exe`
(`c1fc669e`) and `hand-replay.exe` (`75203289`), both with `the-hand.patch`. Card: RTX 5090, 32 GB. The
scripts, texts and raw outputs lie in [`engine/`](engine/). Whole renders: the Sternocera, 131 planes,
four shots a plane, device fold.

## 0. What is still open in the revision `5cf381448`

The author revised the text while this review ran and took in its early message about picture 3. I read
the engine's parts of that revision. Settled there: picture 3's claim (now picture 8), the binding
shared with the haze rule, "the files exist today", the lifted ground, the restoration being off, the
window called *quick*, and the guard called "a first try".

**Still to change, strongest first** (line numbers of `5cf381448`):

| Line | Now | Asked | Why |
| --- | --- | --- | --- |
| 347, 396 | full-size crops of the finished file are "the only true look there is tonight"; "No *true*" | the function exists: `render_export_preview`, 0.3 to 0.6 s for the whole; it wants a door | 2 |
| 624 | handle on a 1600 x 1000 view | "*quick*: a piece at quarter size"; or the native view, 26 and 16 ms | 2 |
| 626, 634 | "The gap to close"; a true `look` is unmeasured | add the row "true look at the whole: 0.3 to 0.6 s by Develop, about 1 s by a program" | 2 |
| 670 | "Picture 7, on any stack" | "on a four-shot stack, on the card, restoration off" | 6 |
| 227-229 | the agent "found in an evening what took a lane of work days" | delete. Its note names the haze work as known, and its tones are three times further off than the rule's | 1 |
| section 9 | a fold program may run unasked "once it is checked: no files, no calls, a limit of time" | the card has no limit that a program can be stopped at: time it on a small window *first*; until then one yes, as for Python | 4 |
| section 12 | never says what may be kept of a stack | one sentence with sizes | 5 |
| 674 | sums: "about 60 MB for each number" | "for picture 5 about 2 GB" | 5 |
| 628 | `things` 3.4 s | "a whole picture about 20 s" | 7 |
| 607 | the port's controls | "rerun by a second build: the same bytes" | 3 |

The rest of this record is written against `591de4e02`, with its line numbers.

## 1. Picture 3 is already on main (question 7, and the heart of the case)

**The proposal:** "This picture is the best reason to open the engine" (107-108). "The first step on the
bench, days: a rule that saves this detail without changing the tones, then a second animal" (614-615).

**Found.** Main holds that rule: `STREHL_PYRAMID_COARSE_EVIDENCE=relative`, and since the last merge
`relative-contrast`, which adds a floor. It was built against this same fault. Its own record tests it
on eight subjects, not one. The haze lanes had rendered this very stack, so nothing new had to be
rendered.

`recover.py` compares the fine detail of each finished master with that of captured plane 106, the sharp
plane that the gallery shows. The place is the picture's own crop, its upper 280 rows. "Lost rows" are
the 110 rows where today's picture is flattest. MEASURED:

| Master | Match with plane 106 | Lost rows | Placebo, 24 px off | Broad light off, stops |
| --- | --- | --- | --- | --- |
| today, restoration off (the gallery's "today") | 0.81 | 0.73 | 0.04 | 0.20 |
| today, the owner's default | 0.83 | 0.73 | 0.04 | 0.19 |
| evened after the fold | 0.82 | 0.73 | 0.03 | 0.29 |
| **haze rule** | 0.89 | 0.87 | 0.03 | **0.13** |
| **haze rule with floor** | 0.90 | 0.87 | 0.02 | **0.12** |
| picture 3's program | 0.92 | 0.89 | 0.01 | 0.39 |

![five masters](engine/pictures/picture-3-and-the-rule-on-main.png)

*Left to right: today without restoration; today's default; the haze rule; the rule with its floor;
picture 3's program. 400 x 400 native px, turned, origin 2700,3608, one transform (`show.py crops`, 3.4
EV, black 0.004). Captured light.*

The program is a little ahead in detail. It pays with tones three times further off, a purple stain and
a lifted ground. What could have shown the opposite: the rule could have failed here, or the match could
have come from anything sharp. The placebo rules out the second. The rule is not clean either: without
its floor it adds green patches of its own (third panel, centre), and the floor dims most of them. It is
off by default, and its cost has not been timed.

**The two exclude each other today.** MEASURED: `the-hand.patch` does not apply to main `dc6ef5431`
(`git apply --check`: `crates/strehl-gpu/src/lib.rs:2468`, among the rule's own lines). VERIFIED: the
port refuses to start with the rule on (`hand.rs`, "the hand does not fold with relative evidence"), and
`share` uses the rule's binding 12. So a port shipped as it is would switch off the better repair of
picture 3. "Nothing in the proposal depends on the rule" is true of the text and false of the engine.

**Change asked.**
- Lines 107-108: replace the last sentence by "Main has a rule, behind a switch, that brings back nearly
  as many of these scratches and keeps the tones. What only the port can do is picture 1."
- Add the rule's panel to picture 3. It is honest, and it is good news for the owner.
- Lines 607-615: delete "Neither is finished. The first step on the bench, days: ...". Write: "The rule
  is built, tested on eight subjects and reviewed. It is off by default and not timed yet."
- Row 8 (597): "Pictures 1 and 3" becomes "Picture 1, and pearls in one render". Under "must be measured
  first" add: "that it runs together with the haze rule; today they exclude each other".

## 2. The eye: a true look is there already, and quick is worse than stated (question 5)

**The proposal:** "a true `look` in the desktop" is unmeasured (556). A kit's true view took 12 s: "The
gap to close" (547). Turning a handle on a 1600 x 1000 view takes 27 to 58 ms (542).

**Found, first the good news.** `render_export_preview` in `strehl-edit` runs the export's own staged
buffer: develop everything, resize, sharpen, code. The desktop's Export view already uses it. A native
region from `render_display_region` equals the export where nothing is resized (VERIFIED in the code and
its tests). MEASURED with `true-look.rs` on the Sternocera's default master, 60 million px:

| Look | Default develop | With Relief 0.5 |
| --- | --- | --- |
| native 400 x 400, true | 1 ms | 1 ms (2.7 s the first time) |
| native 1600 x 1000, true | 5 ms | 9 ms |
| the whole at 1188 x 792, quick (stride 8) | 15 ms | 28 ms |
| **the whole at 1188 x 792, true, sharpened** | **0.26 s** | **0.58 s** |

So yes, a true look is affordable for the hundredth question. Heals, a crop or a plate were not timed.

**An agent's own program is slower but still affordable.** With picture 2's program in the designer's
session, the whole beetle at full size in tiles, then made small: 1.4 s inside the session on the
processor, 0.6 to 0.7 s on the card (`whole-look.py`; Python's shrinking added 1.3 s, which a session
need not pay). It ends at developed pixels: the export's resize filter and sharpening are not in it, so
it is not yet the export "in every bit" (590-591).

**The table's view is quick.** `make-numbers.py` asks for its 1600 x 1000 view at `zoom=2`, a piece of
the quarter-size picture. I repeat the times: 25 ms on the processor, 16 ms on the card. But the row
does not say *quick*, in a document that says every look must. A native view of the same size costs the
same (26 and 16 ms), so the table can simply give that one.

**Quick is further off than lines 289-291 say.** On this glittering animal, on lit pixels only,
MEASURED:

| Quick against true, one eighth size | Mean | 99 in 100 within | Worst |
| --- | --- | --- | --- |
| Develop, stride 8 against the resized export | 4.9 codes of 255 | 62 | 142 |
| picture 2's program, session `zoom=3` against full size made small | 2.1 codes | 23 | 87 |

A few glints per cell carry the light. Averaging before the tone curve is not the same as averaging
after it. The first row also contains the difference between two resize filters.

**Change asked.**
- Speed table: mark rows 542 and 543 "quick, quarter size", or give the native view. Add: "A true look
  at the whole: 0.3 to 0.6 s by today's Develop, about 1 s for a program".
- Line 556: take the true `look` off the unmeasured list. Name `render_export_preview` in step 7.
- Section 10: the true look can be a **step of its own before step 7**, and small: hand the agent the
  existing function, with a mask and a place. It goes at the largest group of frictions, 21 of 88. It is
  hidden today in a step of "weeks".

## 3. The port's controls, rerun independently (question 1)

**The proposal:** "Mended, every comparison came out equal, and the fault put back on purpose was
caught" (521-522).

**Confirmed, by another build on another branch.** MEASURED, `run.py stack`, `renders.py`:

| Render | Restoration | Master | Reads |
| --- | --- | --- | --- |
| **engine without the patch** | off | `6c05b3b7` | the designer never had this one; it is equal |
| three neutral functions | off | `6c05b3b7` | 0 of 180,652,032 values differ |
| the same, sums dropped on purpose | off | `021dca6e` | 55.8 % of values differ; caught |
| light, vote and share all times two | off | `4dfb549f` | exactly twice, to rounding; see below |
| neutral `light` and `vote` | on | `c4ca359d` | equal to an unpatched render of another lane |

**A neutral program is a weak control**, since it only writes a value back. So stronger ones were run on
the kept window (`windows.py`; 7,077,888 values):

| Program | Must give | Found |
| --- | --- | --- |
| none, this build against the designer's window | the same | 0 values differ |
| `light` times two | twice the picture | 0 differ |
| `vote` times two | no change | 0 differ |
| `share` times two | no change | 0.25 % differ, by 0.00002 DN at most: rounding |
| only plane 60 votes and shares | captured plane 60 | 0.008 DN off at worst; plane 61 instead: 1,273 DN |

In the whole render the factor two also holds to rounding, except in 213 pixels of 60 million. These are
the brightest flashes, over 31 times white, and they came out less than doubled. Something after the
fold holds them back; I did not trace what. A program that lifts light can meet that ceiling.

**Off.** Without a program the *patched* engine gives today's bytes with restoration on and off (the
designer's renders, hashes checked here against unpatched ones). Time neutrality is **not** shown and
the proposal does not claim it. In the code an idle port costs one test a plane (VERIFIED).

**Where things live.** Each port of section 10, against the code:

| Port | Place in the engine | Is the data there? |
| --- | --- | --- |
| 8 `light`, `vote`, `share` | `strehl-gpu/src/lib.rs`, after the placed plane's noise and evidence, before `accum` | yes, on the card, one plane at a time |
| 9 window | the same place, a copy of the twelve merge planes of a rectangle | yes |
| 10 gain, mask | `strehl-edit`, before the tone curve | the engine side is a new input |
| 11 several pictures | the second accumulator that the restoration uses | yes; 3.6 GB each, and **the restoration already takes one** |
| 12 `sums` | nothing yet | no: new kernel, new buffer (section 5) |
| 13 placement field | the gather's position | yes; it takes a map a plane |
| 14 pass number | grouping at decode | frames, not code, are missing |
| `field('winner')` | not kept today | must be written during the fold |

Patch size: 79 lines in the engine's files and 792 in two new ones, plus a 95-line example. "About 80
... 780" holds.

**Change asked.** Line 522: add "An independent rerun with another build gave the same bytes, and
programs with a known answer gave it." The debt that the author left out is paid and can be left out for
good.

## 4. An agent's program inside the merge (question 4)

**The proposal:** "a fold program is checked and cannot reach the PC's files ... a very slow one can end
a render. It cannot harm a capture" (447-449).

**What holds.** WGSL has no way to a file or a network. A capture is only read: its files were unchanged
after every render of mine. No-number results and negative votes are caught.

**What does not.** All MEASURED on the window, except where marked:

| Text | What it does | Result |
| --- | --- | --- |
| [`evade-binding`](engine/programs/evade-binding.wgsl) | declares the fold's sums again under another name and writes 0 | accepted; 1.76 million values changed |
| [`evade-comment`](engine/programs/evade-comment.wgsl) | hides the fold's `work` behind `/* // */` on the same line | accepted; 1.19 million changed |
| [`evade-field`](engine/programs/evade-field.wgsl) | makes up a field's address and reads the engine's own tables | accepted |
| [`huge`](engine/programs/huge.wgsl) | returns 3e38, a finite number | accepted; **half of the window is not a number** |
| [`paint`](engine/programs/paint.wgsl) | ignores the stack and paints a disc | accepted; the words table calls a `fold` *chosen* |
| `bad-nonsense` (the designer's) | returns no number | caught |

The guard looks for five words in the text, after cutting each line at `//`. The compiler's own bounds
checks are switched off (`strict.rs` uses naga's defaults for SPIR-V, *unchecked*; VERIFIED). Behind it
stands only the driver's. So "checked" means "it compiles". It is enough for the owner's own agent,
which has no motive. It is not enough for "what a stranger sends".

**Slow is worse than "can end a render".** Windows allows about two seconds of card work in one piece.
After that it resets the card for **every** program on the PC, the desktop included (ARGUED; not
provoked, since others were using the card). The engine then waits ten seconds and runs the same pass
again (VERIFIED, `gpu-lost.rs`), so a second reset follows. Then it falls to the processor's fold, where
the port refuses and the render stops with an error.

How near is an honest program? MEASURED: picture 3's text, 441 looks a pixel, takes 34 ms of card for
131 window planes; 6,561 looks take 457 ms. DERIVED for the whole picture: 6.5 ms and 89 ms a plane. The
limit then lies near 380 x 380 looks. "The mean of the light round here", over 2 % of the picture's
width and written the plain way, comes within a factor of four. naga bounds an endless loop at 2^64
turns, which is no bound (VERIFIED).

**Out of card memory.** Fields are stored as `f64`: a full-size mask costs 482 MB a channel, against 60
MB in the table's row 10 (DERIVED). Nothing limits them and nothing catches a refusal by the card
(VERIFIED).

**Change asked.**
- Lines 447-449: "A fold program cannot reach files or the network. It can read and spoil the merge's
  own memory, so it can make any wrong picture. A very slow one makes Windows reset the card for every
  program, twice."
- Row 8, "must be measured first": time every new text on a small window and refuse it above a ceiling;
  no second attempt with a program on; compile with bounds checks; bindings not nameable by the guest;
  clamp results to the camera's range.
- Say that a stranger's fold program needs the same one yes as Python until then.

## 5. The engine's rules, and what may be kept (question 2)

**One plane at a time: kept** by ports 8, 11, 13, 14. No aligned volume is made, arithmetic is f32,
geometry is fitted at run time. The text of the proposal never states the rule, though, and offers
`field('planes')`, a "kept window", a "reel" and "placed planes as files". An implementer could read
these as leave to keep the stack. Sizes, DERIVED from twelve f32 planes at 4752 x 3168 merge px:

| Kept | One plane | 131 planes | 199 planes |
| --- | --- | --- | --- |
| the whole picture, placed | 723 MB | 95 GB | **144 GB** |
| window of 1536 x 1536 finished px | 28.3 MB | 3.7 GB | 5.6 GB |
| window of 1024 x 1024 finished px | 12.6 MB | 1.6 GB | 2.5 GB |
| reel of 1080 x 1350, as in the note | 6.8 MB | 0.9 GB | 1.35 GB |

**Line 124 is wrong as written:** "the placed planes of the stack as files, which exist today". What
exists are the RAW archive, the placement file and the depth map. The material script *makes* placed
planes from them: every second plane, one shot in four, half size, stored as float16
(`material/planes.py`). At "four shots a plane and full size" (step 4) the same way needs 95 GB. It must
be a stream: read a plane, take from it what the surface asks, drop it.

**The noise model is not told.** `light` runs after the plane's noise and evidence were measured. A
program that lifts a plane six times lifts its noise six times, and the gate does not know (VERIFIED).
Also `vote` is not the last word: the engine still mixes toward the plain mean by its own evidence,
measured before the program. That is a choice, and a fair one, but the user of the words should read it
once.

**`sums` costs more than its row says.** "About 60 MB for each number a program keeps" (601) is right
for one number a merge pixel. The one program named, `unmix`, keeps two complex pictures of the light in
three colours and four of the lens, in tiles that overlap by half. DERIVED from `unmix.py`: about 130
bytes a pixel, so about **2 GB** over the picture at merge size and 8 GB at full size.

**Change asked.**
- One sentence in section 4 or 10: "The stack is never kept whole. A program may keep one window of at
  most 1536 px square or one small reel, in memory, until the picture is closed; 199 planes make 5.6
  GB."
- Line 124 and step 4 as above. Row 12: "for `unmix` about 2 GB".
- Row 8: "A gain on a plane also lifts its noise, and the noise gate is not told."

## 6. "On any stack", and which "today" (question 1)

**The proposal:** row 8 says "Pictures 1 and 3, on any stack". Pictures 1 and 3 say "today".

**Found (VERIFIED, `hand.rs` and the patch to `merge_cmd.rs`).** The port refuses:
- any stack that is not four-shot with colour carried ("the hand needs the twelve planes", `l.planes !=
  12`);
- any render not prepared on the card, so the whole processor fold;
- `share` with the restoration on, and all of it with the haze rule on.

Both pictures use renders with the **restoration off** on both sides (`captions.txt`). That is a fair
control and not the owner's "today". I looked: at picture 3's place the default shows the same lost
scratches (section 1). For picture 1, whose text uses `share`, nobody has seen it beside the default.
The restoration and the glint layer do not obey a vote: they would lay sharp glints on a back that was
asked to be soft (`engine-ports`, 8). The proposal says this in nine words in a table (597), and it is
the real work of step 8.

**Change asked.** Row 8: "on a four-shot stack, on the card, with the restoration off". Captions 1 and
3: "today, without the restoration". Say in step 8 that making the restoration and the glint layer obey
is the larger half of the step.

## 7. The speed table, row by row (question 3)

| Row | Source | Verdict |
| --- | --- | --- |
| handle, 1600 x 1000 | median of 30, two sessions | repeated: 25 and 16 ms. **Quick, unsaid** |
| the same, nothing kept; 400 x 400 crop | the same | consistent with my native views |
| a fold as a text, 512 x 512 | two runs | consistent; the card's first run was 2.0 s |
| open a master, 1.1 s | one run; `device.txt` has 0.31 s | too slow: here 0.6 s with depth and a first crop |
| kit's quick 0.5 s, true 12 s | Python, whole picture | true of the kit. **Not** the gap: section 2 |
| `aim` 1 s; `move` 0.3 s | the notes, no command found | UNVERIFIED |
| `things` 3.4 s | one probe | the note's next words are "a full picture is some 20 s". Say so |
| reel 115 s, fold 26 s | one run each, six threads | plausible, not repeated |
| program in a render, 0.5 s | one traced pair | see below |
| ready in 0.13 s | one text repeated | repeated with a text that changes every 50 ms: 0.11 to 0.14 s |
| over a kept window, 0.45 to 0.65 s | three rounds a text | repeated: 0.38 to 0.59 s, without a program 0.34 s |

**On the render's cost.** The designer withdrew the first claim, rightly. The new text gives raw numbers
and the one pair, and is honest. The 5.8 s of waiting is explained by the logs: the two runs found
different shares of their files in the cache. The card's own clock agrees with "small": the three
neutral functions take 7.4 ms for 131 window planes, about 0.2 s a render; picture 3's text about 0.9 s
(DERIVED).

**One figure is worded too strongly.** "In the window looked at, 46.6 % of the greens lie on that clamp"
(611). It is a replay on the window without the noise floor, the restoration and the glint layer, 13 %
rms from the render. It is not a figure of a finished picture. Add "in a replay of".

## 8. Depth (question 6)

The proposal is careful here: "Smooth forms only" (475), 0.98 agreement and still wrong (338-339). I
checked who leans on more.

- **Pictures 6, 7 and 10** use the smooth form or cast shadows from heights. They keep to the finding.
  Picture 7 calls itself "not yet earned". Good.
- **Picture 11** gives "heights to 10 in 100" on its face. The number is DERIVED, "leans on the nominal
  f/5.6" and is one lens state. It is not a measured error. The text (248) should say so.
- **`trust` is no uncertainty.** It is the contrast at the focus peak. The table's gloss, "how clear the
  focus peak was", is right. But line 12 promises "how sure it was", and no field gives an error of the
  depth in planes. On a shiny shell `trust` is highest where the depth is wrong, at the glints (ARGUED
  from line 339).
- The depth file has one value for 16 x 16 finished pixels. A hair or a claw's edge has no depth of its
  own. `reach` and picture 10's feet live with that; a reader should know it.

**Change asked.** Line 12: "how clear each focus was". `form` in the table: "one value for 16 x 16 px".
Line 248: "heights by the lens's nominal opening, not checked".

## 9. The build order (question 7)

- **Steps 1 to 3 and 5** need no engine and are useful alone. Step 1 is the best line in the document.
- **Missing: the haze rule's yes.** It belongs in "First: no engine change". You see the scratches of
  picture 3, on a dark beetle, a dragonfly and a green-gold scarab. From the owner: one yes, after
  timing.
- **Missing: the true look as its own step** (section 2).
- **Step 4** needs a stream, not files (section 5). "Days" stands if the shift is one number.
- **Step 7 is the first that can fail badly.** It holds eight pieces of work, "weeks", and ends in two
  tests. If a fresh agent does no better with the words than with three files and Python, the weeks are
  lost; the proposal says so itself (section 11, point 5). Run that test **first**, with the eye and the
  fields alone, before the words are made to run.
- **Step 8 before step 7** is right if the owner wants picture 1. How it fails: the restoration and the
  glint layer sharpen what the program made soft, and the honest result is then a render without either.
- **Row 11** says 3.6 GB fits "beside the restoration". VERIFIED from the log's sizes: 8.7 GB with
  restoration, so two more pictures make 16 GB of 32. It fits this card, and not a 12 GB one.
- **There because a designer liked it:** none in the first six. In the second table, row 13 ("a beetle
  that turns, made by the fold") has a cheaper answer on the page above it: `move` on a master, 0.3 s a
  frame.
- **Not stated as the owner's need:** step 8 needs a yes to ship pictures without the restoration, or
  patience until it obeys.

## 10. The words of honesty, seen from the engine

- The table says a `fold` is *chosen* (319). `light` may return any number, and `paint` drew a disc with
  it. Picture 3 is rightly called *toned*. **Ask:** "*chosen* with `vote` and `share` alone; *toned* or
  stronger once `light` is used".
- "An array of light that an agent hands in is *added* until somebody says otherwise" (441). *Added* is
  the second strongest. A model's output comes in by exactly this door, and it is *drawn*. **Ask:** the
  default for unknown light is the strongest word, *drawn*, and the agent may argue it down.
- **The black ground.** Picture 3's program triples the ground: its darkest quarter rises from 0.00047
  to 0.00158 of white, 1.2 stops nearer to the body (MEASURED, `even` against `plain`). `lantern-held`
  does the same. The owner requires black. This does belong in the document, as a line in picture 3's
  *Wrong here*: "the black ground is lifted, and Develop's key would have to take it down again".

## 11. Learned models (question 8)

The proposal plans none, and says that they "did not help" (496). That is consistent. If one comes
later:

- **Licences.** Checked on the source pages: FLUX.2 klein 4B is Apache-2.0; BiRefNet and its weights are
  MIT; MI-GAN has a separate licence file for its weights, and that is MIT as well. All could stand
  beside MIT OR Apache-2.0. The note's table (`drawing`, 5) is right on these three.
- **What the licence does not settle.** BiRefNet's own page says that some of its training sets are
  "non-commercial / research-only". MI-GAN's repository trains on Places2 and FFHQ. The note owes that
  check for LaMa only; it is owed for all three.
- **Size.** 16 GB on the card for klein cannot stand beside a render with restoration and a second
  picture on a 24 GB card.
- **Marking.** A model's picture is not marked by itself: see section 10.

**Change asked.** One line at 496: "Licences of the models tried are in `drawing`, 5; the terms of their
training pictures are not checked. None is proposed for the product."

## 12. What I tried that could have sunk it, and did not

- The port's bytes against an engine that never saw the patch: equal.
- Programs with a known answer other than "nothing": right, to rounding.
- A text that changes while the fold runs, eight rounds: each compiled in 0.11 to 0.14 s, none failed.
- Restoration on with a program: equal to today's master.
- The hash table of the note: every master hashed again, all as printed.
- "No plane is kept": true of the patch, which copies a window only when asked.

**Not done.** No endless loop and no card reset, to spare the others. No processor fold. No quiet
timing. The weevil and a stack of one shot a plane were not rendered with the port. Of the gallery I
judged the engine's claims, not the taste. The rule of section 1 was compared on one place of one
beetle; its wider record is the haze lanes'.

## 13. How to run it again

```
python -B run.py stack <tag> base|hand STREHL_OPTICAL_RESTORE=off [STREHL_HAND=<text>]     whole renders, under the lock
python -B run.py script windows windows.py      controls and guard, on the kept window    -> windows.txt, again.txt
python -B run.py script true-look true-look.py  the product's true and quick looks        -> true-look.txt
python -B run.py script whole-look whole-look.py  the session's                            -> whole-look.txt
python -B renders.py                            hashes and differences of the renders      -> renders.txt
python -B recover.py <name>=<master.tiff> ...   section 1                                  -> recover.txt
ROWS=3788,110 python -B recover.py ...          the lost rows alone                        -> recover-low.txt
```

## 14. Check of the revision e522c65e0

Dated 2026-12-24. Text and existing files only: no render, no build, no timing. Line numbers are the
revision's. **Fit once the eight changes below are made.** They are sentences; none needs another round.

| From section 0 | State | Where |
| --- | --- | --- |
| true look exists | MENDED | 345-349, 396; own step 3 (648) |
| 1600 x 1000 row | MENDED | 622: the native view, 26 and 16 ms, as in `whole-look.txt` |
| true look in the table | MENDED | 623, 632: 0.26 s, 0.6 s, 0.6 to 1.4 s, as in `true-look.txt` and `whole-look.txt` |
| "on any stack" | MENDED | 669 |
| "found in an evening" | MENDED | gone |
| a stranger's fold program | MENDED | 545-548 |
| what may be kept | IN PART | 685-687: sizes right, the small reel forgotten (change 6) |
| sums | MENDED | 673 |
| `things` | IN PART | 626: 20 s is an estimate, and the table says "taken" (change 7) |
| the port's controls | MENDED | 604 |

| Finding | State | What is left |
| --- | --- | --- |
| 1 haze rule | IN PART | the figures are right for both strips; step 2, the panels and the rule's own faults are not (1, 2) |
| 2 true look | IN PART | the quick view's size is missing (5) |
| 3 port rerun | MENDED | |
| 4 guard | MENDED | 605-608, 669; the card's reset is rightly ARGUED |
| 5 port's limits | IN PART | the list is spread out and not whole; the first bench step contradicts row 10 (3, 4) |
| 6 what may be kept | IN PART | change 6 |

**The glare figures** (225-229) agree with `recover-low.txt` and `recover.txt`. "Three times nearer" holds
for the 280 rows; on the 110 it is 0.13 against 0.30. I had chosen the 110 rows by eye. Tested now at eight
places down the crop, they have the lowest likeness of all (0.73; the next 0.74).

**The panels are not what the text says.** `panels.py` compares picture 8 with each arm after the same JPEG
coding (rms codes; `panels.txt`, MEASURED). Top left is today *with* the restoration (0.14; without it 7.03).
Bottom right is the rule *without* its floor (2.61; with it 4.43), and shows the green patches it adds.

**Step 2 is where I meant it, but reads as fit to switch on.** The lane's record says that nobody should use the
switch until the processor's fold of a ladder stack gives the device's bytes, and that the rule should not be
used without its floor.

**A slip of mine.** Section 9 calls "two more pictures fit on this card" VERIFIED. It is a sum of sizes: DERIVED.

**Changes, by weight:**

1. Line 647, the row: `| **2. The haze rule with its contrast floor**: built, reviewed, off. **Not fit to
   switch on yet** | The scratches of picture 8, on dark shells and wings; a few false green patches stay |
   eight subjects tested, a gain on six | owed first: the processor's fold on a stack with an exposure ladder,
   which must give the card's bytes; the timings | Your look at three animals, then one yes |`
2. Line 221, "(top left, without the restoration; with it, the same)": "(top left, with the restoration;
   without it, much the same)". Line 231, after "stains it.": "It ran without the restoration. The rule has
   faults too: it adds green patches (below right, centre). That panel is the rule without its floor; the
   floor dims most of them."
3. Lines 679-682, from "It refuses" to the end: "It refuses to run beside the haze rule (both use the same
   binding on the card), on the processor's fold and on stacks of one shot a plane, and it refuses `share`
   while the restoration is on. So: build the port again on the engine as it then stands, with the haze rule;
   then picture 7 on a second animal, with a black ground. The same picture with the restoration on is the
   larger half of the work, and not days."
4. Lines 684-685, "the restoration and the glint layer. A guest must not break them.": "the restoration and
   the glint layer. No guest's code runs in them. Strehl's own code there must learn to obey a program's vote."
5. Lines 366-367: "on the black beetle, shown 1,188 px wide, Develop's own quick view of the whole is 4.9
   codes of 255 off the export in the mean, and 1 lit pixel in 100 is off by more than 62 (MEASURED by a
   review; the export's own way of resizing is part of it, and a larger window was not measured)."
6. Line 687, "or sums inside the fold.": "or one small copy of the stack at film size (1.35 GB for 199 planes
   at 1080 x 1350), or sums inside the fold."
7. Line 626, "about 20 s": "about 20 s (DERIVED from 3.4 s for 11.6 million px)". Line 672, last cell: "That
   two more fit beside the restoration: about 16 of this card's 32 GB (DERIVED); not on a card of 12".
8. Line 3, "**Nothing in it is built.**": "**None of its four layers is built.**" The haze rule and the
   true look's function are.
