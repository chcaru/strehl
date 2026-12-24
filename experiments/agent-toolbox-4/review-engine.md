# Review of the final design: the engine (R5)

Of `docs/proposals/2026-12-agent-toolbox-4.md` and its side files at 1b35b42c7, by a reviewer who had no part in
any round. Line numbers without a file are the design's. Code is main's unless a branch is named.

## Verdict: FIT AFTER THE CHANGES LISTED
Most of what it says of today's code is true. It is wrong or silent in the seven places below.

## Findings that matter most

**1. The first example tries the wrong switch** (lines 88 to 93). It opens the Cyphogastra's pit and tries the
haze rule. That rule acts from the third size of detail upwards (`FINEST = 2`, `pyramid-relative-evidence.rs`);
the pit's fault lies in the two finest and the last clamp. The lane's record says: "helps the patches, much less
the pits" (`qf-pitfloor.md`, 4; MEASURED by its author).

**2. The depth brush is refused on all three best masters, and the text calls it today's way** (lines 297, 474;
wish 17 "tonight"). `coarse-evidence.rs::preflight` and `original_without_rule` refuse every region repair with
the haze rule (VERIFIED). The rest of the sentence is too dark: the desktop first repairs the painted area alone
(`app-develop.rs::region_only_source`, `region-only.rs`), and outside it the old bytes stay, restoration
included (VERIFIED by reading).

**3. A changed engine can alter other pictures through the shared cache.** The desktop gives every render one
cache folder (`jobs.rs::run_render`). The placement map in it is keyed on folder, settings and a hand-kept
`SOLVE_GENERATION`, not on the program (`align_cmd.rs::sidecar_path`, `solve_config_key`); nor is the store of
lens fits, which may stand in for *another* stack's (`optical-cutoffs.rs`) (VERIFIED). So a changed placement
either reads the old map and does nothing, or leaves its own where the installed engine reads it next: rule 52's
own incident. Lines 312 and 638 are then false. The cure is a folder for each changed engine.

**4. `--engine` is no beginning for one photograph** (317, 647). It replaces the engine for the whole session:
`app-station-capture.rs` hands `self.engine` to the checker that follows a capture, and `capture-tools.rs`
starts the capture page's jobs with it (VERIFIED). S5 must set `RenderRequest.executable` for that photograph's
stacking and repairs, and leave `App.engine` alone.

**5. A step handed back in the middle has nothing to go on with** (245, 256). The restoration needs the merge's
two half stacks and single planes at chosen tiles; the glint layer needs its own sum over all planes
(`optical-restore.rs`, `glint-layer.rs`; VERIFIED). None of it is kept. So "glint layer, restoration and Develop
go on from it" costs a whole render, and the restoration would judge another's merge by the noise of Strehl's
own halves.

**6. A rule beside the haze rule needs more than a free place on the card** (291). The exclusion is real
(`the-hand.patch`; VERIFIED). But the haze rule weighs each plane against the *sharpest* one, known only after
the last plane (`evidence-slots.rs`). A plane that `vote` silences would still set that mark and push the
allowed planes down (DERIVED). The vote must act before the evidence is kept (`relative_evidence::Kept::add` and
its shader), or S3 fails on the legs.

**7. Layers need Python inside the installed desktop, and disk** (324 to 342, 443). No crate links or starts
Python (VERIFIED by search). A layer at `'picture'` stands above every slider, so by line 342 each drag runs its
code again. One kept whole-picture float layer is 0.72 GB (DERIVED), for every version of it; question 5's 60 GB
does not count them.

## "What to type tonight", tried

| Line | Result |
| --- | --- |
| master and depth file | MEASURED: 6,336 rows, 9,504 columns, float, -0.26 to 14.2; `np.rot90` stands it up; depth in two pages of 396 x 594 |
| `develop`, and `layer` as a float TIFF | both true, on a crop of 1,024 px: a layer 1.5 times brighter came out 13.3 codes brighter in the mean; a second run over the same file is refused |
| `look.py`, `see.py` | both run; `see.py` refuses a float master, as said. **A trap:** `develop` writes a file that lies on its side, and a place outside a file is moved inside without a word (y 5,000 on a file of 1,024 rows: a picture, exit 0). Row 6,575 does not exist in the lying file |
| `strehl stack ...` | arguments are real (help and `jobs.rs::render_command`). "Under the PC's shared lock" helps nobody: no file of `docs/` or `scripts/` on main says where it is. Not run |

**Fifteen figures by a seeded shuffle** (seed 20261224; the draw covered window, planes, register, Relief,
judges, scripts, lightness, pits and sizes). Fourteen agree with their records. **One is wrong:** "one whole
grade 42 s, later 13 s" (600) was tried at 2,250 x 3,000 (`no-kit/log.md`, 11), a ninth of the picture.

## The two prototypes

**`window`: described truly, but for what was not tried.** Its figures are in its logs, all with the haze rule
off; the one fold logged under it stopped on an error since mended. The same stack's whole renders there took
108 and 121 s, not "about 50" (MEASURED by its author, busy PC). `strikes` cannot be tried on a window (267): it
repairs shots as they are decoded (`site-hits.rs`). The recipe's register files it under *merge*; S2 must settle it.

**The recipe: further than the text says.** The black beetle's master came back from its recipe with the
recorded hash (MEASURED in that lane's ledger, unreviewed). S2's test may be asked of all three animals.

## The first steps under the repository's rules

| Step | What it needs that the row does not say | Its test |
| --- | --- | --- |
| **S1** | `w.why` can be put together from what exists: a fold with `--winner`, one `--without clamp`, the least plane. `w.shots` needs the way back through the map | names no figure |
| **S3** | Finding 6. Its gain shows in a *merge* look only, so rule 57 (a finished picture first) keeps it off main until S4, unless said | "shown before and after" cannot fail |
| **P1** | A program that stays open (a master is 0.7 GB to load). **And a note of how each master was made:** on main only two of the three switches reach a file beside the picture (`four-shot-groups.json`: haze, strikes), so `renders` would say UNKNOWN. S2 has that note, and the lone builder's list puts S2 fifth | the scarab half fails without it |
| **P2** | One hook that Develop's view, the export, its preview, HDR and `strehl develop` all pass. An older Strehl that "ignores" the file exports the photograph without its layers and says nothing; `develop_cmd.rs::refuse_silent_drop` is the pattern to follow | good |
| **M1** | A shot: a hand, or the rig, whose limits come with M3. So it does not "need nothing from anybody" | can fail; good |

## Rule 52's sentence, and a changed engine in the installed desktop

**The sentence is sound in kind.** Naming a window is not a cache hit, and `strehl window` already folds another
build's window with a note (VERIFIED). **It lacks one thing.** A window holds the other engine's placement,
decoding, noise and gate thresholds. If the agent's change lies there, the fold shows nothing, and a good cure
looks like a failed one.

**The rendering is sound under three terms:** a cache folder of its own; that photograph's stacking and repairs
only; and the built program stays in the house, since it links the LGPL decoder (`docs/raw-decoder-notice.md`).
Nothing today checks that two programs fit. **Cost** (MEASURED by both lanes, busy PC): about 5 minutes a build
after a change, 7 to 8 the first time, 18 GB of build folder.

## Exact changes (seventeen)

1. **88 to 92.** The place becomes "`at=(3168, 6575)`", "`w.planes[114]`" becomes "`w.planes[k]`" with the note
   "k: the plane you find sharp", and the search "`shelf('flat patches in dark skin')`". There the haze rule is
   on record as the cure.
2. **126.** Add: "**Stand every file up first** (`np.rot90`): `develop` writes it lying on its side, and a place
   outside a file is moved inside without a word."
3. **128.** For "under the PC's shared lock": "through `scripts/bench/render.py fold` on the branch
   `impl/tb3-recipe`, which waits for the PC's lock and for free memory". **131.** Add: "It needs a program
   built from that branch, 4 GB for each place, and one whole render."
4. **215.** For "against about 50 s for a whole render": "against 108 and 121 s for that stack's whole renders
   on the same busy PC". After "one animal, busy PC)" add: "*Untried:* a fold under the haze rule, which all
   three best masters carry."
5. **267 and 276.** "`fold(w, haze='relative-contrast')   # this photograph's recipe, plus one switch`"; and
   after "another placement": ", the strike rejection (it repairs the shots)".
6. **291.** After "exactly the best pictures." add: "Sharing the card's memory is not enough. The haze rule
   measures each plane against the sharpest one, so a plane that your rule silences must be silent there too."
7. **297.** For "*Today* the depth brush ... (VERIFIED).": "*Today* the depth brush does a first form of this.
   It refuses a master made with the haze rule, so all three best ones. On others the mended area loses the
   restoration, and the rest keeps it (VERIFIED)." Wish 17: "tonight, on a master without the haze rule; S4".
8. **257.** Add: "**What this costs.** The restoration and the glint layer need sums that Strehl makes while the
   planes pass. So a step handed in before them costs one whole render, and the restoration takes its noise from
   Strehl's own merge. The mark says so."
9. **312.** Add: "A changed engine has a cache folder of its own, so that nothing it measured reaches another
    picture; the placement that the recipe names is copied in. It renders this photograph and nothing else:
    never a capture. The built program never leaves the house; only the patch may."
10. **317.** After "with another engine (`--engine`, VERIFIED in `main.rs`)" add: ", but then the capture side
    uses it too. So the choice belongs to one photograph's render".
11. **319, 600, 601.** "about 5 minutes a build and 8 for the first, 18 GB while you work (MEASURED, busy PC)";
    "a grade at a ninth of the pixels, 42 s, later 13 s"; and for "nothing": "a build of 5 minutes".
12. **342.** Add: "So the desktop needs a Python of its own, which it lacks today. While a slider below a layer
    is dragged, its last change is laid over and marked *quick*; the code runs when the hand rests. A
    whole-picture layer keeps 0.7 GB, and counts in question 5."
13. **643.** S1's test: "A second and a third animal, one with short exposures, **under the haze rule**, agree
    with their whole renders: no value on the place more than 1 sensor step off; a fault put back on purpose
    fails that."
14. **645 and 669.** S3's test: "... and at the twelve known places the pits keep more of the captured grain
    than today, no hair or spark of the refused rule's list is lost, and the empty rule gives the same bytes."
    After "(rule 57)": "An instrument that changes no picture, such as a window or a rule nobody uses yet, owes
    only the same bytes when off."
15. **647.** S5: "There already": "a render request that names its program". Test: "You flip between *installed*
    and *changed*, and the installed engine's next stack has the bytes it had before."
16. **650 and 659.** P1 begins with "a note beside each master of the program and switches that made it (from
    S2)". In "needs nothing from anybody" drop M1 and add: "M1 can be written at once; its test needs an animal
    and a yes for the shots." P2's test gains: "an older Strehl or `strehl develop` never exports it without its
    layers in silence".
17. **690.** The sentence for rule 52: "A changed engine may fold a window that another engine filled, for a
    look and never as a cache hit. The look names both programs, and says that placement, decoding, noise and
    the gate's thresholds are the filler's. A finished picture is always one whole render by one program, with a
    cache of its own."

## What I could not check

- Nothing was rendered, built or folded, and the desktop was not started; `strehl develop` ran on a crop only.
- Both prototypes were still being worked on; their state is that of their logs and files when read.

## Second look

At 555de9426, 720 lines, with its side files. Line numbers are the new ones. **Fit for the owner once the five
sentences below are changed.** None of them alters the design.

**My seventeen.** Fifteen are made or met in other words. Number 1 gave way to the pit story and number 8 to
"left out for an array, a function run three times, untried". Both are sound. The restoration does stop without
two halves (VERIFIED, `optical-restore.rs`, 2348), and the text claims no more for the cure than it should.

**The new claims.** True to the code or the records: which doors are open today, their costs, the shared
placement maps and lens fits, the depth brush's limits, a rule's `range` as the replay had it, and the pit
figures (`tables/floor-cyA.txt`). `.written_by`, `placebo=`, `inside=` and `engine=` are not in the prototype, and
the text does not say they are. The prototype has since filled a window of a second animal; no comparison is in
its logs, so "untried" stands.

**The build steps** can be built as said, except that S1 leaves out something the opening example needs (5).

**Exact changes (five).**

1. **104 and 105.** The array `near` came from the fold *under the haze switch* (`scripts/stage.py`, `depth()`).
   Without it that size leads to plane 139 at this pit, with it to 112 (`tables/cyA-floors.txt`). The 94 % is
   from the fold without it. And a filter of 65 px over the whole picture takes 9 to 11 minutes (DERIVED from a
   timed piece). 104's note: "`# how much did the lower clamp write? Without the haze switch, 94 %`". 105:
   "`lead = field(S, 'winner')[4]   # needs the haze switch in S: without it, plane 139 here; with it, 112`" and
   "`near = median_filter(lead[::32, ::32], 3).repeat(32, 0).repeat(32, 1)   # one value for 32 x 32 px`".
2. **326.** After "0.64, 0.66 and 0.71": ", with an array read from the fold under the haze switch".
3. **323.** An array has no planes to be read 24 away in; a mask would have no placebo. "**`placebo=24`** runs the
   same rule, but tells it that every plane is the one 24 further on: if that helps as much, the rule was not the
   cause."
4. **283.** For "How slow this door is, nobody has measured.": "It needs about 56 GB of disk for 131 planes, kept
   as a window keeps them, or it reads all shots again for each row of tiles. How slow it is, nobody has
   measured." (DERIVED: 3.65 GB for 131 planes of about 1,980 x 1,980 px.)
5. **672, S1.** After "tile after tile": "; `winner` and `weights` of the whole picture". There already: "the
   processor's fold can write the winner of a whole picture (`STREHL_PYRAMID_WEIGHT_DUMP`)".

**One figure, not a sentence:** `tonight.md` gives -4.2 to 30.9 for the masters' values. On one master of each
animal I read -8.3 to 58.6 (MEASURED).

## Third look: pass A

At 5a20b403d, 788 lines. **Fit once ten sentences change.** Nothing new is impossible in the code; three things
are said more simply than they are: the order of steps, an address after a move, and what an older Strehl does.

**Statements about main** (VERIFIED). True: the scale and the bar, the Plate tool's turn, the Layers tab and its
notes, the limits of `session`, the two haze values, the one maker's files. 1.9 GB and 5 s for `develop` is the
dragonfly trial's own measurement; I did not repeat it. Two are true and leave out what matters (6 and 7 below).

**Ten figures sampled, all hold:** the claw's 0.65 and 0.14; 390 of 1,755 cells; 0.06 against 0.47; 19.8 % (the
light map's pane); 261,608 pixels; 0.8 and 15 %; 0.26 and 0.24; 0.49 and 0.35; 0.08 and 0.16 px; 118 hours.

**The picture after each step.** Today undo keeps settings and no pixels (`edit-workspace.rs`, 174). One set of
settings gives one picture, and nothing in between is kept: covers and ground run on the master
(`staged_for_finish`), then curve and regions pixel by pixel, then size, sharpening and bar. So a step's picture
is a second development with the later steps off, and its mask is the difference. DERIVED for 120 megapixels, half
of it for these masters: 1.4 GB for one float picture, 4.3 GB while three are held, 0.7 GB to keep one step at 16
bits; time about twice `develop`'s 5 s for each step. At screen size it is a fraction of a second. So keep the
changed pixels only, and make the rest again. The hook of P2 is four places: export with and without a buffer, the
desktop's tiles, and HDR.

**A moved part** can be followed. The trial's map (`lay.py`, `bend_map`) gives for each *new* pixel its *old*
place, so masks and layers are fetched through it like light. A label goes the other way, by its nearest bone.
The record must hold the mask, both sets of joints, the map's rule with its version, the step's place in the
order, and which part lies on top. The export already asks for a region by the place its light came from
(`export-pipeline.rs`, `sample`), so a move put there takes Strehl's own regions along. The tiles need the same.

**What `compose` needs and the desktop lacks:** a page in millimetres, lines and words as things a hand can pick
(regions can be), a view that turns, writers for PDF and layered files (no crate has one), a Python. A turn
without perspective is only slanted pictures and needs no new renderer (ARGUED).

**Exact changes (ten).**

1. **544, after "for life."** "It also has a place in the picture's own order: a cover runs before the curve,
   whenever it was made. Undo goes by number. `S.panes()`, and what must run again, go by place."
2. **546.** For "seconds to a minute for layers": "at the place you look at, at once; on the whole, seconds for
   Strehl's own steps and minutes for a slow Python layer". (13 s at a ninth of the pixels is 2 minutes: DERIVED.)
3. **437 and 214.** "Every place and mask remembers after which step it was read. One read off the posed picture
   is traced back through the move, and one read off the master goes forward with it. Where parts now overlap the
   upper one answers, unless you name the other." 214: "**The master's,** or the posed picture's, and it says
   which."
4. **P4, "done when".** Add: "A leg laid over another leg still opens its own shots, and so does the one below."
5. **746 and 767.** An older Strehl does not see a new side file, and exports without it in silence; a field it
   does not know makes it refuse the settings with a warning (`recipe.rs`; `edit-workspace.rs`, 574). So rule 56's
   way alone fails P2's last test. 746: "An older Strehl says that it cannot read these settings". 767: "Only a
   photograph with layers saves its settings under a new number, which an older Strehl refuses aloud."
   The history keeps its own copy, for that Strehl may write over settings it could not read (UNVERIFIED).
6. **221.** Strehl's scale hangs on the *subject*, so a closer capture of it would print a wrong bar. "Strehl
   keeps one for each subject today (VERIFIED). Here each stack has its own, for a second capture may be closer."
7. **515.** Add the mode nearest to the mix: "and `auto`, which lays passes under different lamps on each other
   and averages them, but leaves out one whose colours differ. It chooses planes by an older form of the merge."
8. **398.** "An HDR version has no picture after the curve: such a layer is left out there, and the look says so."
9. **480, after "runs again."** "What the pen drew is kept as lines, areas and words, so a hand can move it while
   no code runs." `compositions.md`, `out='plate.pdf'`: "lines stay lines, and so does type: the fonts are the
   PC's own and may not travel" (`studio-fonts.rs`, 1).
10. **483.** Add: "A pane for a step of the merge needs the master before it: one render, if that is gone."

**Doubts.** Nothing was run. `lost(at='grid')` over a mix must judge fine detail beside its surround, or every
glint of the harsh pass counts as lost.

## Last look

**Fit once seven sentences change**, all in S7, the disk and two figures. Read at 22fcce914, 806 lines.

- **My ten** are all made.
- **S7.** `add_frame` is read rightly for the processor (VERIFIED). It asks more than the page says (1 to 4), and
  its noise control passes where it should fail (5). The placement fit reads RAW files, so planes come placed.
- **The disk** figure holds: on the finished Cyphogastra all seven steps changed 1.33 times the picture's pixels,
  about 0.5 GB at 16 bits (DERIVED from lens F's shares). Two things are not counted (6).
- **Five figures of `inventions.md` hold:** 18 and 8 of 24; 9,214 things; lines 0.39 planes away; 161 glints
  within 1 plane; the painted mask, 0.014 and 13 s.
- **The new primitives** fit. `mirror` and `matte` are sums of two registered masters, once P2 can lay a second
  pass. `along=` works on the prototype's `w.planes`, inside one window. The hunt needs only the finished file.

**Exact changes (seven).**

1. **`assumptions.md`, 72, after "at each pixel."** "The graphics card takes no such array: it makes its own from
   the second and third colour plane, the two greens. So a colour picture is cut into the twelve quarter pictures
   that a four-shot plane is folded as, and the sizes of detail keep their meaning."
2. **76, noise.** "given at each pixel, and its share left at each size of detail, since a plane that was shifted
   or came from a phone has smooth noise. Without that share it counts as white, and too much is averaged. The
   gate's thresholds are then the reckoned ones, not measured on the stack."
3. **77, a new row.** "colours and white | the caller says which colours they are and which value is white. A RAW
   file brings both, and a master is written in fixed colours with white at 1."
4. **78, storage.** Add: "At this size 131 planes of 32-bit colours take 95 GB. Every cache for them hangs on the
   arrays' own fingerprint, since there is no capture file to name."
5. **Main text, 760, "done when".** With the noise given too low the merge picks one plane where it should
   average, and that is still "within their noise": the control passes. A blend is also never the sharp picture
   at every edge. "From planes that a program wrote, flat ground comes back with the noise of the average of all
   planes, and detail as sharp as in its sharpest plane. Noise given ten times too low fails the first, ten times
   too high the second. A Strehl window, handed out with its noise at each size and its thresholds and in again,
   gives the same merge."
6. **Main text, 801, after "only changed pixels are kept."** "Not counted: the slow door's 56 GB while it is open,
   and a stack of your own arrays."
7. **`evidence.md`, 56.** "about 10 s", not 5: the 5 s were for one of these masters, at 60 megapixels. **57 and
   143:** 0.7 GB is for 120 megapixels; for these masters 0.36.

**Doubts.** P3's steel ball: at its rim a crossed filter lets some mirror light through (ARGUED), so a good tool
may miss a twentieth there; judge the ball's middle. Nothing was run.
