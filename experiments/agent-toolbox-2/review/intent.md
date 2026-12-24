# Review of agent toolbox 2, Part I: the owner's direction, novelty, trust, experience

Lane `tb2-review-intent`, 2026-12-23. Reviewed: `docs/proposals/2026-12-agent-toolbox-2.md` at 5a8fb6cd7,
with its six notes. Line numbers below are of that file ("P 531" is line 531). I took no part in the
design. The evidence and the engineering are another reviewer's part and are not judged here.

**Overall: FIT TO PUT TO THE OWNER AFTER THE NAMED CHANGES (section 8), not as it stands.**

The backbone is good: undo for each hand, measurements pinned, a map of what has been seen, and a stage
that asks before the subject is put away. Four things are not good enough. The Develop toolset is a list
without a build plan. The trust section rests on one sentence that is false. Several claims of novelty
fall to a harder search. And the limits at the rig come last, although an agent can already move the rig.

Labels: MEASURED (a program printed it), VERIFIED (read in the named source), DERIVED, ARGUED,
UNVERIFIED. Files: `intent/claims.py` and `intent/claims.txt` (patent claims), `intent/arithmetic.py`
and `intent/arithmetic.txt`.

## 1. Verdicts

The proposal does not number "ten lines". I numbered its parts as follows.

| | Line of the design | Verdict | Why |
| --- | --- | --- | --- |
| 1 | History, undo for each hand, nudges | STANDS | Conventional parts, well joined. It answers the owner directly. It needs a way to fold up old sessions |
| 2 | A measurement is an entry | STANDS | Known in practice as an "Auto" button. As a rule for a whole editor it is a new use |
| 3 | Seeing: unseen first, the oddest, blind pairs, **B** | STANDS WITH LIMITS | No rule for a change that is everywhere. "Seen" is not "judged". Two of the keys are taken |
| 4 | Kept planes and the bench | STANDS WITH LIMITS | The idea is known in stereo vision. The use in a focus merge was not found |
| 5 | The doubt map | STANDS WITH LIMITS | The nearest relative is of 2005 and is not named. The use seems new |
| 6 | Cases and the court | STANDS WITH LIMITS | Strangers' cases and judgements feed the court with no check at all |
| 7 | Patches: one text, many readings, sockets | STANDS WITH LIMITS | Strong. There is no socket for the agent's own Develop operator |
| 8 | Scope, watch, stake, upstream | STANDS WITH LIMITS | A useful patch that is right on four animals of five hardly ever arrives by itself |
| 9 | The stage: draft, last call, asks, light | STANDS WITH LIMITS | The best answer to "working with the human". No person has tried it |
| 10 | Develop tools with the account | DOES NOT STAND as the "extensive toolset" that was asked for | Section 2.1 |
| + | Sharing and trust | DOES NOT STAND as written | Section 5 |

## 2. Against the owner's words

| He asked | Where it is answered | Judgement |
| --- | --- | --- |
| "the agent should be able to make changes as it sees fit" | The principle (P 63), lands at once | Met for the photograph in hand. **Not met** for his later stacks (2.3) and for drawing (2.2) |
| "everything is revisible by the human ... undos, reviews, and general management UX" | History, walk, switches, hold | Met on paper. Section 6 has the holes |
| "for a user's own agent, making local changes, everything is available" | P 314 yes, P 315 no | **Partly.** P 315 asks for a score over 3 and a yes |
| "sign work by authors ... 'Trust the author' ... shouldn't require reprompting" | Section 7 | Met in form. The security claim around it is wrong (5) |
| "at or nearly on par with the engine's standards" | Patches, bench | Met as a design. The figures are Part E's |
| "what investigation, experimentation, and application require in a general sense" | Bench, trials, salt, sections 4 and 9 | Met well. The strongest part of the document after the history |
| "it self promotes reusable work per the gates" | Watch and stake | **Partly.** The arithmetic keeps most honest work local (2.4) |
| "naturally offer their human to make contributions correctly" | P 412 to 422 | Met. One offer, the exact pixels, a kept no |
| "an extensive toolset ... as 'Develop' tools" | Section 5, 13 rows | **Not met** (2.1) |
| "not totally against generative output, when done tastefully ... marked as such" | Draw, step 13 | **Barely met** (2.2) |
| "take a stack ... make the resulting image beautiful ... asking the human to adjust the subject, do retakes" | Section 1, the stage | Met in design. The first beauty arrives in the third group of steps |
| "be avant garde, and invent" | Section 6 | Partly. Section 3 below |

### 2.1 Section 5 is a list, not a toolset

- **Most rows have no build step** (VERIFIED by reading section 8 against section 5). Step 8 builds
  limits, holds, Aim and plates. Step 5 gives the outline for masks. Step 12 has the mixer, step 13 Draw.
  No step builds *contrast by size*, *one glint at a time*, *dust with a witness*, *behind the fibre*,
  *rule here* or *Ground, Keep and Black*. The colour rail is named in no step either.
- **Most rows are not shown to work.** Four say ARGUED. Two more need an outline or a second light state
  that does not exist yet. Draw is "last to be built". One whole tool, Heal, exists today.
- **"Or write its own code" (P 447) has no road.** Step 6 opens one socket, for evidence inside the merge.
  An agent that wants its own Develop operator has nowhere to put it. That is the freedom he asked for
  most plainly.
- **"If only three steps are ever built" (P 670)** then the agent has no new way to make a picture more
  beautiful. That contradicts "essentially, i want to be able to take a stack of a subject, and
  have [an] agent ... make the resulting image beautiful".

Tools a photographer of pinned insects would miss (ARGUED). Those marked * need no new hardware and no
change to the merge:

1. Pin, glue and mount removal*, as a named operation with its own account.
2. Dodge and burn along the form, from the depth map*.
3. Hue, saturation and light of one part*, and white balance of one part*.
4. A dark animal parted from black ground: a rim that is lifted only where light was captured*.
5. Veil, lens fog and edge halo removal*.
6. Noise reduction and sharpening by part, held to the measured noise*.
7. Care for hairs and bristles: thin, bright structures kept whole*.
8. Colour fringes at edges*.
9. Depth cue: a gentle fall of light or sharpness with depth*.
10. Posture: a small, named change of form for a bent leg or antenna (form only, marked).
11. Grounds other than black, and a soft shadow*.
12. Stereo pair, rocking view and turntable from the depth map*.
13. A plate sheet: several views, scale, labels and type*.
14. A look carried over a whole collection, with each animal's own limits*.
15. Colour chart calibration, and a proof for print*.
16. Glints for bright displays, with a plain version for others.

### 2.2 Drawing is nearly shut out

It comes at step 13 of 14. It covers fine texture only, "at most 8.5 % of one body". The agent may do it
"only when you ask for it" (P 49). Yet a drawn patch in a version of its own name, marked and separable, is
exactly what the principle calls undoable. The document gives no reason why the principle stops here. The
list "never drawn, in any plate" (P 466) is right for a plate that claims to show the animal. It is a
restriction the owner did not ask for in a plate that is named as artistic.

### 2.3 "Everything is available" and the score

P 315 lets a patch act on his later stacks only "after the watch has scored it over 3, and he said yes
once". That is local, by his own agent, and undoable. By his words it needs no gate. The watch is still
useful there: as information beside a patch that is already on.

### 2.4 The stake

MEASURED (`python -B arithmetic.py`), assuming animals are independent and one bet an animal:

| Right on | Mean growth of the log score | Reached 20 within 10 animals | Within 20 |
| --- | --- | --- | --- |
| 70 % | -0.24 | 23 % | 29 % |
| 80 % | +0.05 | 46 % | 61 % |
| 90 % | +0.35 | 78 % | 93 % |
| 95 % | +0.50 | 93 % | 99 % |

One failure costs four more passes: nine are needed in place of five. Below 78 % the score falls on
average. The document says that new animals are the rare thing. So a patch that helps on four animals of
five, which is good work in this field, mostly stays where it is. "Self promotes" then means "nearly
perfect rules promote themselves". Two repairs: stake less (a fair bet for an 80 % patch is 0.6 of the
score and not 0.9), and let a patch be offered for a *kind of place* and not for a whole animal.

## 3. Is it new?

I searched harder than the notes: patents by claim text, and papers on stereo, provenance, reflectance
capture, metric testing, rule repair and retouching agents. "Not found" is still weak evidence. Items
marked (e) were read as a search extract or an abstract, not in full.

| Claim | Finding | Nearest |
| --- | --- | --- |
| Undo history, signatures, trust at first use, plug-ins, shadow runs | **Conventional** | The proposal says so for most |
| Seen since it last changed, a walk to the unseen | **Known since 2004**, for "which parts of an image were on screen at full size, and tell the viewer what was not". New: a change makes its pixels unseen again, in a photo editor | US 7,660,488 family, section 4. Not named in the proposal |
| A measurement is an entry | **New use.** An "Auto" button in ordinary editors writes numbers once | No paper found |
| Kept planes | **New use of a known idea.** Keeping the K best depth candidates at each pixel and putting off the decision is standard in stereo | Campbell and others, [ECCV 2008](https://ndfcampbell.org/assets/papers/eccv08_multi_hypo_dm.pdf) (e): "store the top K peaks". New: a ratio in place of K, and answering a *different merge rule* from the file |
| The doubt map | **New use, probably new for focus stacks** | Boiman and Irani 2005/2007, irregular is what cannot be composed from large pieces of known data (e); MFF-SSIM, arXiv 2012.14678 (e) |
| Impostors before judges | **New use.** The idea that a measure must first fail a worthless answer is known | [Sanity checks for saliency metrics](https://arxiv.org/pdf/1912.01451) (e); mutation testing |
| A click becomes a rule with its bill | **Known** in other fields | RUDOLF, [EDBT 2018](https://openproceedings.org/2018/conf/edbt/paper-102.pdf) (e): smallest change of a rule from an expert's example, with a cost. New use on a picture, with ten helped and ten harmed places |
| Account from the kernel's text, with votes and a dye | **Could not find it.** The pieces are known (taint, attribution) | Two searches |
| The underlay | **Known.** The claim falls | Yuan and Ebrahimi, ["Image transmorphing with JPEG"](https://doi.org/10.1109/ICIP.2015.7351547), 2015, and [the 2017 paper](https://doi.org/10.1049/iet-spr.2016.0756) (read in part): original pixels under masked, blurred, warped or **inpainted** regions, with the mask, inside the edited JPEG; ordinary viewers open it and the original can be put back. New use: for honesty, in AVIF |
| Light that follows the focus | **Seems new** for "one light a plane, chosen from the subject's own slope". Many lights at each focus plane are known | SFF-RTI (Lewis and others, 2023) (e); US 12,504,615; US 12,423,779 |
| The rehearsed ask | **Seems new** for the tilt of a specimen | arXiv 2505.16228, body photography (e) |
| The last call | **New use.** Planning around when a person is free is known in robotics | Rosenthal and Veloso 2012 (e); US 12,455,568 |
| Aim: goals and things that may not move | **Known, and moving fast** | [ATune](https://arxiv.org/pdf/2611.16236), [SpyCraft](https://arxiv.org/pdf/2612.11545), [EditAgent](https://arxiv.org/pdf/2610.39664v1), [AURA](https://arxiv.org/pdf/2612.37436), all of autumn 2026 (e): tolerance bands, "protect" fields, least change, local masks. The proposal names none. New here: naming *the limit that stops it* and answering with a lamp |
| A watch that stakes on itself | **Known since this month at the latest** | A public repository joined a shadow run and a sequential betting score at a promotion gate on 2026-12-11 (kelvinhuang0327/MathStatisticalAnalysis, change 589). "The two together were not found" is no longer true |
| "After reading" as a signed mark | **Known idea, new place** | Signed taint labels for agents, arXiv 2607.29167 and 2609.30830 (e) |
| A plane taken out of a finished merge | **Could not tell.** Exact accumulators are known; one search | [xsum](https://github.com/yafshar/xsum) |

**So what is truly new**, as far as these searches reach: the doubt map as an alibi, one light state a
plane chosen from the subject, the account with votes and dye, the rehearsed ask, and another merge rule
answered from kept planes. That is a good list. It is shorter than the proposal's, and it is stronger for
being shorter.

**Where the design is merely conventional, the bolder version** (ARGUED):

- *History:* let the agent keep two or three whole interpretations of the beetle alive at once. He walks
  between them and takes the head from one and the ground from another. The history already has the parts.
- *Signatures:* make trust needless for kernels (5.3). A recording of a kernel cannot touch a PC.
- *The walk:* let the program learn from his refusals where *he* looks, and order the walk by that.
- *Develop:* Aim works on numbers. The bolder Aim works on the light: "show me this beetle as if the
  panel stood higher", answered from the depth map as a labelled preview, then by a real frame.
- *Community:* a case could travel as a riddle. Other people's agents compete to answer it, and the score
  comes from animals none of them saw.

## 4. Patents, in plain words

Read from the public pages; every independent claim is in `intent/claims.txt`. Status and expiry are what
the listing shows, not a legal finding. **This is no legal opinion.** Dates must be checked in the
official register.

1. **US 10,878,025** (Fujifilm Healthcare Americas; active; 2038-01-28). Claims 1, 12 and 20: a system, a
   method and a program that take at least two images which are parts of a whole slide image, record a
   trail of the fields that were viewed, map them onto the slide, and show an indicator of the proportion
   of the slide viewed at each magnification. 12 and 20 also ask for half-transparent shading over the
   slide. The proposal's paraphrase is fair. *Ask:* Is a photograph a "whole slide image"? Is one time
   for each tile a "trail"? Is "30 places have not been on your screen at full size" (mock-up) an
   indicator of the portion viewed at a magnification?
2. **US 7,660,488, 8,913,808, 10,437,444, 10,782,862** (D.R. Systems, now Merative; priority 2004; all
   listed as expired). **Missed by the notes, and much nearer.** They track which parts of an image were
   shown at full resolution, decide whether all were, mark seen from unseen, and tell the viewer that a
   part was not shown. Claim 1 of 8,913,808 and claim 10 of 10,782,862 are not limited to medical images.
   *Ask:* Are all members of the family expired? If so this is useful old art. Three members (8,019,138,
   8,244,014, 9,836,202) were not read.
3. **US 12,504,615** (Ramona Optics; active; 2043-10-14). The claims can be read; the proposal says they
   could not. Claims 1, 4 and 18: at each of several focus planes, several images under several light
   patterns, made into one representation a plane and then a volume; 4 and 18 need several cameras. One
   light a plane does not take several patterns at one plane. The two passes and the mixer of step 12
   do. *Ask:* Is a merged picture with a depth map a "volumetric representation"?
4. **US 12,423,779** (Mitutoyo; active; 2044-05-01). **Missed by the notes.** Claims 1, 15 and 20: several
   stacks over the same focus positions, each lit from another position; for each pixel and focus position
   a composite value below the largest of the set, against glare; focus curves and 3D positions from it.
   *Ask* before step 12: does joining two passes with lamps high and low, with depth, fall under it?
5. **US 4,706,168** (listed as expired since 2005): ring reflectors moved together with the focus. It can
   leave the list.
6. **US 12,455,568** (Dexterity; active): a robot finds that a later task needs a person and books the help
   beforehand, with remote control of the robot and a grasp strategy. Near the *idea* of the last call,
   narrow in its words. *Ask* only if the last call is ever tied to a robot arm.
7. Read and not near: US 11,747,900 (Leica; the view follows the gaze), 11,385,713 (the same, lapsed),
   9,734,624 (Lucasfilm; deep images compressed by primitive and depth), 12,086,927 (Disney; light
   patterns chosen by a relighting loss over a sequence, several cameras). US 10,025,902 (Verily) and
   US 8,363,959 (irregularities, near the doubt map) were found and not studied.

## 5. Attacks on sharing and trust

### 5.1 "Trust is only about code" is false

P 531 is the sentence the section stands on. These attacks need no trusted code, or go round the question.

1. **The misled agent. Succeeds.** A stranger's note says how to mend a fault and gives the kernel. His
   agent reads it, finds it sensible, types it again. Now this PC signs it. It is his own agent's work, so
   it runs with full rights and no question. The mark "after reading" "asks and blocks nothing" (P 550).
   The ledger note adds "An agent that reads a file by itself leaves no mark". The proposal leaves that
   out. (VERIFIED in both texts; ARGUED as an attack.)
2. **The first proposal's guards are gone without a word.** It said: foreign text comes in a field of its
   own; never run a script from a stranger's stack; an agent that reads foreign stacks has no shell and no
   keys (its lines 616 to 619). Section 11 lists what stays and what goes and does not mention them.
3. **An agent that runs as him can write the history file and use the key.** So "who", the class, the
   measures and the evidence are claims. The history can also be cut back to an older signed head. P 545
   admits this for `hand` alone.
4. **A malformed file.** Today every side file has a bound: 2 MiB for a recipe, 256 heals, 4,096 runs a
   mask, and paths only under folders a person granted (VERIFIED, `crates/strehl-edit/src`,
   `agent-interface.rs`). The proposal adds readers for a history without a limit, a file of 2 to 4 GB,
   masks, an underlay and cases. It states no bound for any. `SECURITY.md` says that process isolation
   "is not a security sandbox".
5. **A rule for kept planes is a Python line** (P 380). A case that carries its rule therefore carries
   code, and "a case needs no trust" (P 556) invites running it.
6. **The kept pixels and the account are only the author's word.** Before trust the program shows "its
   kept pixels". A drawn eye can be handed over as "captured". The trust sheet then prints "Generated:
   none" as a fact.
7. **Poisoned evidence.** Judgements and cases from strangers "need no trust", yet they feed the court and
   the tests of the next engine. Fifty false cases that praise a halo cost an attacker an evening.
8. **What leaves with a shared stack.** The history holds times, file names, session names, refused
   changes, private notes, "after reading X", and one constant fingerprint that ties all his work
   together. The scan for private things (P 418) guards the upstream road only.

### 5.2 The key

- "Afterwards that key never asks again" (P 538) covers all code that key will ever sign. A stolen key, or
  an author who turns bad, runs silently. Taking trust back, and the rule that a date is not believed but
  the first sight is, are in the ledger note and missing from the proposal.
- Trusting A also runs B's code when A builds on B. The sheet shows B. It does not ask.
- A revocation reaches friends only when an author has the optional personal key.
- **The spot check assumes the same engine build** on both sides (P 547). Engines change often here, so
  honest work will fail equal bits. For the fold it also needs the raws. It should say "same build, or no
  verdict".
- A key for each PC, made silently, is right. Loss is handled well in the note.

### 5.3 A better line, already in the design

The kernels note has a recording of a kernel: a list of steps with no loops, no files and no calls. It
runs without a compiler at 1.0 to 1.5 times the engine's time and prints to the shader. **Share the
recording and not the Rust.** It is data: it can be bounded, priced and read by the program before it
runs, and it cannot reach the PC. It can still make an ugly picture, and that is undoable. "Trust the
author" then remains for free native code, where it is truly needed. If Rust source is shared instead,
building it is already running it: build scripts and macros run at build time. The proposal does not say
where a stranger's kernel is compiled. (ARGUED; the speed is the note's.)

### 5.4 The rig

VERIFIED in `crates/strehl-ui/src/agent-interface.rs`: today's interface already lets an agent start a
capture, calibrate, search the whole travel, set the lamp, define and enable a hold on an outlet, and
run `CompactCapture` with `apply`, which its own comment calls not lossless. No request carries an agent's
name or a limit. The proposal puts "limits kept by the host" in step 11, in the fourth group (P 661).
Steps 1 to 10 make the agent much freer before that. "What cannot be undone is asked first" is then a
sentence and not a property. An agent with a shell can also speak to the host directly, so the limit must
live there.

## 6. The experience

- **A change that is everywhere.** A tone change alters all 14,751 tiles. On the mock-up's canvas that is
  64 screens at full size (DERIVED, `arithmetic.py`). Either **N** walks 64 screens after each touch of a
  slider, or something else happens. The mock-up says "Tone of the whole picture ... all seen" and no
  text says by what rule.
- **Two changes that harm only together.** P 27 promises that **B** "brings back the one change that did
  it". The ledger note keeps a search by halves for faults that need two. The promise is too strong.
- **A hundred sessions later.** Nothing folds old entries together. Nothing offers "as it was when I last
  said good", which is the undo he will want most.
- **He stops looking.** Undo is then perfect and unused. The note has an export line, "Generated: 1
  place, not yet seen". The proposal dropped it. That line, for all unseen changes, is the cheapest guard
  there is, and it blocks nothing.
- **Confidently wrong, and no check catches it.** The design says so itself for the 868 pits. The only
  guard is his eye, and "seen" means half a second on the screen. An open window marks tiles as seen
  with nobody in front of it. "Seen" should ask for input since the tile appeared, and never be called
  checked.
- **Keys.** VERIFIED, `develop-station.rs` lines 107 to 115: in Develop **N** is the Note tool and **B**
  the depth brush. **\\** is already before/after, which fits. The proposal gives N and B new meanings
  and does not say so.
- **The mock-ups.** `changes.png` is square, ruled and calm, and its numbers add up (187 changes, 30
  unseen). About 130 small boxes lie over the beetle; they should be off unless he walks. The director's
  pictures use another typeface, other colours and station names that the product does not have, and
  amber means both "fault" and "act". They should look like one instrument. Smoothness is promised for
  step 1 only.

## 7. The document

- **Section 1 on a phone:** 718 words with its table. It can be read. It says plainly that no part has
  been joined and no person has used it. That is its best paragraph.
- It states as fact what is planned: "It writes a rule against the fault, in minutes, at the engine's
  speed" (P 21) and "Here most ideas are answered from a file in seconds" (P 38).
- **The eight decisions are not the right eight.** 5 is about buying and fixing lamps. 7 bundles five
  technical rules in one word. 8 asks him to say no to something nobody needs now. 4 hides that *All*
  gives away whatever he healed out, such as a label (the note says so). 3 is against the principle.
  Missing: what the agent may do at the rig alone; whether unseen changes may be exported; how far
  drawing may go; what leaves with a stack.
- **Private matters:** none found. MEASURED: a search of the proposal, the notes and the probe files for
  sellers, shops, user folders, clock times and heating found a species name in captions, and "holds on
  heating" as a function. A mock-up shows a heating line; it gives no temperature.
- **Form:** no em dash, no "we", no text line over 104 columns in the
  proposal (MEASURED, `grep` and `awk`). A few lines of the notes are longer.

## 8. The changes needed, in order of weight

1. **P 531 to 534.** False. Say: "**Trust in code is asked once. Everything else that comes from outside
   is checked and never believed.** Each file has a size limit and a reader that refuses what is
   malformed. Pixels and accounts from a stranger are shown as *his claim*. His cases and judgements help
   to find places. They never count in a score until this Strehl has checked them."
2. **P 549 to 551 and section 11.** Say: "A stranger's note can steer your agent, and what the agent then
   writes is signed as yours. The mark shows that only for text that Strehl handed over. So code written
   in a session that read foreign text waits for one yes from you." Put the first proposal's three guards
   under **Stays**.
3. **Section 7, a new point.** "A shared merge rule travels as its recording: a list of steps with no
   files and no calls. It is data and asks nothing. *Trust the author* is for native code."
4. **Section 5 and step 8.** Add a **Develop socket**: "the agent's own operator, one text, processor and
   device, with account and hash". Add the tools of 2.1 as rows. Give every row the number of the step
   that builds it, or the word "later". Move a first set that needs no hardware into the first group as a
   step of its own: contrast by size, light and colour of one part, form-following dodge and burn, a rim
   against black, Ground Keep and Black. Its stopping test: he chooses between with and without, blind,
   on three animals.
5. **P 670.** "If only three steps are ever built" becomes four: 1, 2, 3 and that Develop step.
6. **P 661 and 666.** Move the session limits, kept by the host, from step 11 to the first group. Say:
   "Today an agent can already start a capture, switch an outlet and compact a capture for good, with no
   limit and no name on the request."
7. **P 49, 464 and 466.** Say: "The agent may draw as it sees fit, in a version of its own name, marked.
   A plate that claims to show the animal never has a drawn feature that names or dates it, a drawn
   glint, scale or label. A plate named *artistic* has no such list." Move Draw up to follow step 9.
8. **P 315.** Agent: "Free, on by itself, shown as the first entry of the new stack. The watch's score
   stands beside it."
9. **P 24 to 27 and 133.** Add: "A change of the whole picture is judged at the size of the screen and at
   five places at full size. It does not make every tile unseen." Change **B** to: "brings back the
   change that did it, or the pair". Add: "*As I last approved it* is one key away. An export says how
   many changes nobody has seen." Name keys that are free, or say that Note and the depth brush move.
10. **Section 6, table.** Underlay: "KNOWN (image transmorphing, 2015 and 2017). New use for honesty, in
    AVIF." Watch: strike "The two together were not found". Kept planes: add multiple depth hypotheses
    (2008). Click: "KNOWN (rule refinement for fraud, 2018)". Seen: add the 2004 family. Doubt map: add
    Boiman and Irani. Add a row for Aim with the four papers of autumn 2026.
11. **P 513 to 527.** Replace the list with section 4 above. Strike "Read through a summary, not in full"
    and "whose claims could not be read here". Drop US 4,706,168. Add US 12,423,779 before step 12.
12. **P 45 to 54.** Ask these: (1) a second file of 2 to 4 GB, yes; (2) a draft before a long capture, yes;
    (3) may the agent draw by itself, in a marked version, yes; (4) may an *artistic* plate go beyond
    texture, yes; (5) captured pixels beneath the export: *Drawn*, with "*All* also gives away what you
    healed out"; (6) may the agent work the rig alone inside limits you set once, yes; (7) may a picture
    leave with changes nobody has seen, if it says so, yes; (8) half an hour for the walk test, yes. Put
    the lamp height, the rule sentences and exact sums under "Later, or for the root". One of the rule
    sentences is his: code inside the merge was refused once and is reopened here.
13. **P 405 to 410.** Add: "A patch that is right on four animals of five reaches 20 within ten animals in
    46 % of cases. So a patch may also be offered for a kind of place." Or lower the stake.
14. **P 538 and 547.** Add taking trust back and "first seen" from the ledger note. Add "with the same
    build; otherwise no verdict" to the spot check. Add what leaves with a stack, and that the program
    lists it first.
15. **P 20 to 22 and 37 to 38.** Say "should", or "in the plan".

Mock-ups, before he sees them side by side: one typeface, one set of colours, the product's station
names, the boxes off by default.

## 9. What I tried that could have shown the opposite

- I searched for prior art for each claim to break it. Light that follows the focus, the rehearsed ask and
  the account survived. The underlay and the watch did not.
- I read the claims of the named patent in full to see whether the proposal had made it sound safer than
  it is. It had not.
- I read the code for a path by which a shared side file reaches outside its folder today. I found none:
  present readers are bounded and carry no path. The attack in 5.1 (4) is on the *new* readers only.
- I looked for a private detail in the documents and found none.
- I tested whether the stake is too lax. A patch that is right half the time reaches 20 in 4 % of cases.
  It is strict enough; the fault is the other way.

## 10. Not checked

- No figure of the proposal was measured again. That is Part E.
- No attack was carried out. They are read from the texts and the present code.
- Papers marked (e) were not read in full. No patent register was consulted. Japanese, Chinese and
  European patents were not searched. Pending applications were hardly searched.
- Camera makers' and pathology viewers' unpublished formats cannot be searched this way.
- No person walked through a mock-up. The judgement of taste is mine, from his recorded wishes.

## 11. Commands

```text
curl -sSL -o <number>.html https://patents.google.com/patent/<number>/en
python -I claims.py <folder of saved pages> > claims.txt
python -B arithmetic.py > arithmetic.txt
grep -rnE "Key::(N|B|Backslash)" crates/strehl-ui/src
grep -n "<em dash>" and awk 'length>104 && !/^\|/' on the proposal
grep -rn "MAX_" crates/strehl-edit/src; reading of agent-interface.rs lines 121 to 510
```

## 12. After the revision

Checked: the proposal at f223c0f69 (945 lines), against section 8 above and the root's word on the
revision. "R n" is a line of the revised file. By reading and argument; the few commands are named.

**Verdict: nine places must still change (12.6), then FIT TO PUT TO THE OWNER.** The revision is a much
better document. The build now starts with limits and a finished picture. Two of the nine are false or
too strong. Four are holes in the new trust and limit rules. Two are parts that lost their place in the
build order. One is wording.

### 12.1 My fifteen changes

| | State |
| --- | --- |
| 1 Trust sentence | Made (R 683 to 708) |
| 2 One yes after foreign text; the three guards | Made otherwise, by ruling (native code only). One sentence of it is wrong, and it has holes: 12.2 |
| 3 Recordings | Made (R 688). A limit of time is missing: 12.2 |
| 4 Develop socket, tools, a step for each | Made. All 16 missing tools are in |
| 5 "Only three steps" | Made otherwise, by ruling: 3 to 6 after 1 and 2. Better than what I asked |
| 6 Host limits first | Made (step 1). One contradiction: 12.2 |
| 7 Drawing | Made, by ruling: unasked, in a marked version, step 12, right after the account it needs |
| 8 Free on later stacks | Made (R 391) |
| 9 Everywhere, the pair, last approved, unseen in an export, keys | Made |
| 10 Novelty table | Made, and faithful to section 3 above |
| 11 Patents | Made with the root's facts and my questions |
| 12 Decisions | Made otherwise, by ruling: ten |
| 13 The stake | Both cures. I ran `stake.py`: its table is right, and at 0.9 it agrees with my `arithmetic.py` |
| 14 Taking back, first seen, no verdict, what leaves | Made |
| 15 Plans said as plans | Made |

The mock-ups were not redrawn. The captions say what differs. That is enough.

### 12.2 Does the ruling on trust close the misled agent?

**It closes one door: native code that Strehl itself runs, written in a marked session.** The rest:

1. **"Section 7's one yes stands in" for an agent without a shell (R 911) is false.** The yes guards what
   *Strehl* starts. An agent with a shell can build and run a stranger's program itself, and Strehl never
   sees it. No design of Strehl can close that. The text must say so.
2. **The mark ends with the session (R 697).** A steered agent writes code or a note to a file. The next
   session reads that file and is clean. Native code then runs with no yes. The mark has to stay on what
   the session wrote.
3. **"Read foreign content" can be known only for text that Strehl handed over.** Web pages and files
   the agent opens itself leave no mark. R 696 says so. Decision 8 reads as if it were complete.
4. **"Kernels as recordings never wait" (R 698) hides a build.** A recording is made by compiling and
   running Rust with a recorder (VERIFIED, `kernels/probe/src/lang.rs`, `record`). Running a recording
   needs no compiler. Making one does, and building runs code. For a stranger's recording nothing is
   built. For one that his own steered agent writes, something is.
5. **A recording can still do harm by time, by number and by staying.** R 688 bounds length and memory
   and prices it, but says no limit of time. A long job on the graphics card can make Windows reset the
   driver. A history can hold thousands of recordings, each small. And R 391 lets a patch act on all later
   stacks by itself: a stranger's rule should not get that from being opened. (ARGUED)
6. **"A trusted hand" (R 691) includes the agent**, which is trusted by rule and may be the one that was
   steered. It could confirm the stranger's cases itself.
7. **Step 1 contradicts itself.** The host "refuses anything outside it, whoever asks" (R 755), and "a
   capture started by hand asks nothing new" (R 758). The host cannot tell a hand from an agent that
   leaves out its name. So the hard limits must hold for every request.

### 12.3 Is section 5 now the toolset he asked for?

**Yes, as a design.** 40 tools: 10 are built, 7 come in step 3 with one more in part, and those need no
hardware. The socket gives the agent a tool nobody listed. The weak point is step 10: 17 tools in one line
with no order. Still missing, all small:

- match a reference picture ("make it look like this one");
- detail lost to the lens: sharpening by the measured blur, by depth, and not only "by part";
- several looks side by side on one sheet, to choose from;
- enlargement for a large print, with what is captured and what is drawn told apart;
- iridescence: hold or move the colour of a shell without a second light.

### 12.4 The decisions and section 1

Ten decisions, each answered by one word. They are the right ones. The most important new one is 6.
8 and 9 use words he need not know ("native code", "the evidence", "the printing test").

Section 1 has 786 words in 52 lines. It can be read on a phone. One loss: he asked for an agent that asks
for retakes and for changes to the subject. The first text ended with "needs one more frame while she
still stands". That is gone. The rehearsed ask is named as one of five new things, and is now explained
nowhere and built in no step (`grep -i "rehears\|retake"`: a caption and section 6 only).

### 12.5 False, private, or too strong; form

- R 762: "from 82 to 11" was measured on **one** subject (hazerule review, line 598: "on this one"). The
  sentence stands behind "five subjects" and reads as if it were for all.
- R 134 and 225: two or three interpretations kept alive, old entries folded into a row, and the shared
  bench process `strehl hold` have no step in section 8.
- Private: nothing found. Form: no em dash, no "we", no American spelling found, one final newline. One
  line over 104 columns, inside the diagram.
- "On main since this day" (R 576, 767) should carry the date.
- The free keys are VERIFIED again: no `Key::U`, `X`, `H`, `W`, `D` or `Q` in `crates/strehl-ui/src` on main.

### 12.6 The sentences that must still change

1. **R 911 to 912.** In place of "where it has them, section 7's one yes stands in": "Where it has them,
   Strehl cannot stop it from running a stranger's program outside Strehl. Section 7's one yes guards only
   what Strehl itself runs."
2. **R 697 to 699.** "So **native code written in a session that read foreign content, or had a stranger's
   stack open, waits for one yes**. The mark stays on every file and note that session wrote, and a later
   session that reads one through Strehl carries it too. Building counts as running, so the Rust behind a
   new recording waits as well. A finished recording never waits. Strehl cannot see what an agent reads by
   itself, on the web or from a file."
3. **R 688.** After "priced before it runs": "It has a limit of time for each piece of work on the device
   and one for the whole stack, and it is stopped at either. A stranger's recording acts only on the stack
   it came with. It goes to later stacks when he says so."
4. **R 691.** In place of "until a trusted hand has confirmed them": "until he has looked at them himself.
   His agent's word is not enough here."
5. **R 758.** In place of "A capture started by hand asks nothing new": "While a mandate runs, it binds
   every request. Without one, a capture by hand asks nothing new, but the host's hard limits on plugs,
   lens range and time hold for it too, since the host cannot tell a hand from an agent that hides its
   name."
6. **R 31.** Add to the letter: "or: *This needs one more frame while she still stands.*" After R 221 add
   a short paragraph: "**The rehearsed ask.** Before the agent asks for a turn of the subject, it shows
   from the scout frames what the turn would buy. On one beetle about 12 degrees took a third off the depth
   (107 planes to about 71). On the second a turn gained 1 %, so it asks for nothing (MEASURED on both,
   R)." Give it a step: 5, or a row of *Later work*.
7. **R 133 to 135 and 225.** Give the folded rows and the interpretations a place in step 4, and `strehl
   hold` one in step 6 or 8. Or move them to *Later work*.
8. **R 762.** "in its replay **on one subject** the floor took the new false blocks from 82 to 11".
9. **R 37, 60 and 61.** "**Your own agent is trusted.** You are never asked twice about it." Decision 8:
   "After your agent has read a stranger's stack, does a *program* it writes wait for one yes? A stranger's
   note can talk it into writing something harmful." Decision 9: "May the agent's own rule run inside the
   merge, at one point only, once a test has shown that it is as fast and as exact as the engine? This was
   refused once."

Wanted, not required: an order for the 17 tools of step 10; the five tools of 12.3 as a line "not planned
yet".

**Not checked in this round:** the evidence reviewer's figures as quoted, the lanes' state beyond their
branches, and `qf-veilbuild`.
