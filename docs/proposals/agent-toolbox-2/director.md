# Director: one session from staging to plate, by a human and an agent

**Status:** design note for the second round on the agent toolbox. Nothing here is built. Not reviewed.
**Date:** 2026-12-23. **Ledger row:** `agent-toolbox-2-design-2026-12-23`. **Topic:** 6, `director`.
**Probes:**
[experiments/agent-toolbox-2/director](../../../experiments/agent-toolbox-2/director/captions.txt).
Captures were only read. No rig was touched. Times are rough, because other lanes were at work.

Labels: MEASURED, VERIFIED (read in code or a source), DERIVED, ARGUED, UNVERIFIED. Ideas are marked
**NEW** (nothing like it found in the search of section 12), **ADAPTED** or **KNOWN**.

## In short

1. **Once the focus range is known, the finished plate can be seen in under a minute.** Seven single
   frames of the newest beetle, 20 s of shooting and 7 s of reading, gave an outline that agrees with the
   long capture's to 0.99, and all eight places where the animal leaves the frame. At phone size they
   look like the finished plate (MEASURED).
2. **The program's own outline was wrong that day and nothing said so.** It covered 23 % of the frame;
   the beetle fills 67 % (MEASURED). No line in the product says that a subject is cut by the frame
   (VERIFIED by search of the crates).
3. **A request can be rehearsed before it is made.** On the first jewel beetle a turn of about 12
   degrees, found from the survey alone, takes a third off the depth: 107 planes become about 71. On the
   second beetle a turn gains 1 %, and the right thing is to ask for nothing (MEASURED on both).
4. **So the director's core is not a chat.** It is a draft plate, a small number of conditions with a
   meter, and a clear answer to one question: how long can the agent go on before it needs hands again.

## 1. The case: the newest unattended session

Records: `experiments/quality-fixes-2026-12-18/qf-sternocera.md`, its `plan.md` and `settings.md`. Two
passes, 3 h 35 min of rig, 71 GB. Technically nearly faultless. What was missing afterwards was no fault
of the capture.

| What was missing | When it could have been known | Who could mend it | What happened |
| --- | --- | --- | --- |
| The rear of the body is cut, and six legs and an antenna | In the search for focus, hours before the first pass | Hands: a smaller magnification | "The staging stays as the third look saw it" |
| A black body under two mirror patches | The same frames | Hands: paper round it, other light | More exposure was tried: four times the light shows nothing |
| The polariser "about 10 degrees from crossed" | While it was turned | Hands | Nobody knows the angle |
| Whether a step of 8 beats 24 | From 30 planes | The agent alone | 169 planes, 61 min, 40 GB: no gain |

The agent also had to find the subject alone. Two looks showed only blur, because the host puts the lens
back to a remembered place; a search of the whole travel then found it 23,000 units away. It could not
know what the owner wants to show, whether the cut is meant, or whether paper was to hand.

**The lesson (ARGUED).** The agent asked for power, heat and time, and got them right. It never asked
for the one thing that only hands could give, because no screen, no command and no habit exists for
asking. The interface has `annotate` and `suggest`, for text about a photograph (VERIFIED,
`agent-interface.rs`). It has nothing about the stage.

## 2. What the probes measured

### 2.1 How few frames tell the staging

`cells.py`, `verdict.py`. Frames of the calibration surveys, thinned, against the first shots of all
planes of the long capture. The outline is where fine detail stands over the ground's noise in the best
frame. Agreement is shared area over joint area. "Sides" are the places where the animal runs off the
frame.

| Frames | Second beetle: agreement | Sides found of 8 | First beetle: agreement | Sides found of 5 |
| --- | --- | --- | --- | --- |
| 1 | 0.75 | 1 | 0.46 | 2 |
| 3 | 0.75 | 4 | 0.84 | 3 |
| 5 | 0.98 | 6 | 0.94 | 4 |
| **7** | **0.99** | **8** | **0.94** | 4 |
| 17 | 0.995 | 8 | 0.95 | 4 |
| All (84, 88) | 0.995 | 8 | 0.94 | 4 |

- No false side in any row. The missing side on the first beetle is an antenna that lay deeper than the
  survey went.
- **Inputs that must fail do fail:** three frames 23,000 units out of focus agree to 0.03 to 0.21 and
  show false sides. Fourteen frames over the whole lens travel find one side of eight: the depth must be
  known roughly first.
- **One frame is never enough.** The third look's single frames, at a sharp focus, agree to 0.38 at
  best. Longer exposure made it worse. Two survey frames did worse than one (0.44 and 0.20).
- **Caveat:** the truth is found by the same rule from many more frames. By eye it is right on both
  beetles.
- **The product's outline** on the same survey: 0.34 against the long capture, 66 % of the animal missed
  ([product-outline.png](../../../experiments/agent-toolbox-2/director/product-outline.png): green
  found, red missed). It drew the brightest third. The survey also reads the body's light inside that
  outline: 67 DN at 1.3 s, where the median over the whole animal is about 21 (DERIVED; the two are not
  read quite alike). So its exposure advice spoke of the wrong part.
- **The live view is not enough yet.** A stand-in (1,024 px, 8 bits, JPEG) agrees to 0.95 on the second
  beetle with a limit chosen there. On the first, unseen beetle it calls nearly the whole frame subject.
  That rule is refuted.

### 2.2 The draft plate

![Draft plates of 7, 17 and 84 frames, and the same picture from the 131 planes](../../../experiments/agent-toolbox-2/director/draft-plate.jpg)

The same display for all four, 16 sensor px a dot, two stops brighter than the plate. Left to right: 7,
17 and 84 survey frames, then the long capture. `draft.py`, MEASURED:

| | 7 frames | 17 frames | 131 planes |
| --- | --- | --- | --- |
| Median body light, DN at 2.5 s | 50 | 42 | 42 |
| Stops under full scale | 8.3 | 8.5 | 8.6 |
| Share of the body's light in its brightest hundredth | 0.50 | 0.52 | 0.43 |

**Everything the plate was later found to lack can be read from the second picture.** It took 49 s of
frames (2.9 s each in that survey) and about 11 s of reading (DERIVED from the whole survey's times).

### 2.3 Rehearsing a turn

`rehearse.py`. The survey gives a relief: the focus at which each part is sharpest. A plane is fitted to
it, and the turn that lays the plane flat is the turn to ask for. It is **planned on the survey and
judged on the long capture**.

| | First beetle | Second beetle |
| --- | --- | --- |
| Relief of the survey against the long capture's, median error | 39 units | 19 units |
| The same with places shuffled (control) | 806 | 380 |
| Depth of the body as it stood | 3,735 units | 1,771 |
| After the survey's turn | **2,478** | 1,756 |
| The turn | 12 degrees one way, 4 the other | under 0.4 |
| A planted turn of 5 degrees comes back as | 4.9 | 5.0 |

- For the first beetle this is 107 planes to about 71. In the same hour each plane could have had about
  10 s and not 6 (DERIVED). That capture was "2.1 stops short", and nobody had said that the animal
  leaned.
- **The angle in degrees is soft** (about a quarter either way, ARGUED): it rests on an assumed aperture
  at the subject. The gain in depth does not. Section 3.3 says how the first touch settles the angle.
- ![As it stood, and after the turn](../../../experiments/agent-toolbox-2/director/rehearsal-first-beetle.jpg)

  Left as it stood, with the outline asked for in amber. Right the rehearsal (`ghost.py`), from survey
  frames only. The view hardly changes. That is what the human needs to see before they touch a brittle
  specimen.

### 2.4 Light by depth, and planes placed by hand

- **An exposure for each plane** by what is sharp in it: the medians by depth lie within two stops of
  one another, and only 42 of 131 planes hold bright parts alone. It would save about 5 of 46 minutes
  (DERIVED). **Not worth building now.**
- **No driver:** can the pictures alone say where a plane stands? (`byhand.py`.) Planes were placed by
  their pattern of sharp parts among 17 peek frames. **Order: always right.** Place: median error 0.6 of
  a step on one beetle and 1.4 on the other. Of gaps left by a clumsy hand it saw 11 of 16 with 6 false,
  and 7 of 8 with 6 false;
  with 9 or about 30 peek frames it did worse. **Good enough to say "you are going the wrong way" and "past the end". Not
  good enough to call single gaps.** Section 7 names a better ruler.

## 3. Ideas

### 3.1 The draft plate is judged before the capture is allowed. NEW

**Statement.** No long capture starts before its finished plate has been looked at. The draft goes
through the **same** crop, ground key, develop recipe and critic as the real plate will (topic 5 owns
the critic). Each fault gets one of four cures:

| Cure | Example on the second beetle | What follows |
| --- | --- | --- |
| **Your hands** | Rear cut; mirrors; antenna | An ask, now, while hands are near |
| **The agent, before** | Step, exposure, highlight rungs | A small trial (3.6) |
| **The agent, after** | A fibre, tone, the ground | Noted for Develop |
| **Nobody** | The scratched patch: it is the beetle's | Said once, never mended |

**Why it matters.** The critic normally speaks when the animal is back in its drawer. Here it costs a minute.
**Refuted if** drafts of five subjects miss more than one in five
faults that the finished plate shows at phone size. Small faults (square glints, false patches, hot
sites) are outside its reach by nature: they are made by the fold. **Existing piece:** the proof picture
(`capture-proof-picture.rs`), one frame at f/22. It shows composition. It has no depth, no critic, and
nothing depends on it.

### 3.2 Never ask for what you cannot show: the rehearsed ask. NEW

**Statement.** A request to move the specimen is sent only with (a) a picture of the result made from
this animal's own frames, (b) what it buys in planes, light or framing, (c) what it costs the view. If
the rehearsal gains less than a set amount, **the agent must not ask**. On the second beetle that rule
stays silent, rightly.

What can be rehearsed from a survey:

| Move | Rehearsed by | State |
| --- | --- | --- |
| Turn up to about 15 degrees | Relief, turned (`ghost.py`) | MEASURED on two beetles, against no real turn yet |
| Shift, rotate in the frame, smaller magnification | The draft moved in the frame; parts never seen are drawn as an empty outline | ARGUED |
| Paper drum, lamp moved | **Cannot be drawn from one light.** A ten second trial instead (3.5) | ARGUED |
| Leg or antenna moved | Not rehearsed. Ask with the draft and an arrow | n/a |

What the camera never saw stays grey. A rehearsal that invents the hidden side would be a lie in the one
place where the human decides about a real object.

### 3.3 An ask is a condition with a meter, not an instruction. ADAPTED, with a new part

From closed-loop task guidance and from sound guidance in surgery. **Statement.** An ask names a
measured quantity, its band and how it is read. It closes by itself. There is no "Done" button. Any way
of reaching the band is right.

| Ask | Meter | Closes when | Read from |
| --- | --- | --- | --- |
| Fit the animal | Smallest clear margin, px | No side cut, margin over 3 % | A peek of 7 RAW frames (tested) |
| Level it | Lean of the relief | Under 2 degrees, or no more gain | A peek (tested). Live: 3.4 |
| Cross or open the polariser | Light of the mirrors between its least and greatest | At the angle asked for | Live view (ARGUED) |
| Spread the light | Share of the light in the brightest hundredth | Under a figure the owner has accepted before | A peek (0.50 measured here) |
| Keep still | Movement of marks | Under 0.3 px for 60 s | The existing stillness probe |

**The polariser needs no scale.** Turn the ring once through dark and bright. The least and the greatest
light are then known, and the law of Malus turns every later reading into an angle: `sin(angle)^2 = (now
- least) / (greatest - least)`. The session's "about 10 degrees" would have been a number (ARGUED,
untested). It fails if the lamp drifts during the turn.

**The first touch calibrates the ask. NEW.** A turn moves marks sideways by an amount that depends on
their height and the angle. It changes the lean by an amount that depends on the angle and on the
unknown scale of depth. Two readings, two unknowns. So the agent may say "about 12 degrees, that way",
and after the first small touch it knows how large the hand's degree is on this rig, with this lens. No
calibration sheet is needed.

**A driver is a hand that answers faster. NEW as a rule.** The same condition is offered to whoever can
meet it: a motor, a gimbal, a plug, or a person. The rig's file says who can do what. So the automatic
path and the by-hand path are one path, and a rig that gains a motor loses an ask. Nothing else changes.

### 3.4 Eyes on the specimen, not on the screen. ADAPTED

A person who turns a pin under a lens must not look at a monitor. **The meter is a sound:** slow clicks
that close up as the needle nears the band, then silence. In a surgical study, guidance by sound was as
accurate as by screen, and heads stayed down (section 12). The PC or the phone plays it. The sound stops
for good when the hands leave.

**The live meter must be fast, and it is not proven.** For a turn of 5 degrees marks move about 22 to 43
px of the sensor, 2 to 5 px of the live view, after the common shift is taken out. The depth across the
body changes by 570 to 1,070 units, thirty times the relief's error (DERIVED from the relief). So depth
reads the turn far better, but costs a sweep of the lens. Hence two speeds: marks give the running
sound, and a short peek confirms when the hands leave.

### 3.5 The stage has an undo. NEW use of known parts

**Statement.** Before any ask, and before any pass, the program keeps a **bookmark** of the stage: the
draft, the relief, the lens, the lamp, the polariser's reading and **the pattern of glints**. "Put it
back as it was" then becomes an ask like any other, with the bookmark as its ghost and a meter.

- **The glints are the compass of the lamp.** On a shiny beetle a small move of a lamp moves every
  mirror patch. Bringing the live glints onto the bookmark's glints brings the lamp back, with nothing
  measured on the lamp. Guided return of a camera and of a light to an earlier state is known in the
  study of paintings; here the subject itself is the instrument.
- **It answers a question the re-shoot tool cannot answer today:** may a retake join the old stack?
  `app-reshoot.rs` lists as not built "a probe group comparing the rig with a stored group". The
  bookmark is that. Returned within the limit: join. Not: a new plate.
- **It makes trying cheap.** A human who can go back dares to try. "Ten seconds of paper" is one frame
  before, one after, and the choice of either. The owner asked that every change of the agent can be
  undone. This gives the same to the human's own hands, as far as things allow: dust removed stays
  removed, a broken leg stays broken, and such asks say so.

**Refuted if** a person cannot bring a displaced pin back within 1 px of the live view in two minutes.

### 3.6 Fork small, do not ask. ADAPTED (value of information), with a new order

**Statement.** Before any question, the agent goes down this list and stops at the first line that fits.

1. **Can a picture decide it?** Shoot both ways **on ten planes**, not on the whole. The session did
   this once and it was its best quarter of an hour: 2.5 s against 10 s, ten planes, answer "nothing to
   see". It did not do it for the step. A slab of 30 planes would have answered that in about 11 minutes
   and not 61 (DERIVED).
2. **Can both be afforded whole?** Shoot both and show two plates.
3. **Can it be undone later?** Decide, and mark it "yours to change".
4. **Has this person answered it before?** Use the answer and say so.
5. **Only then ask.** That leaves: what only hands can do, what cannot be undone, what goes beyond the
   mandate, and taste that no trial settles.

**Every question carries what happens if nobody answers, and when.** Silence is then an answer and
nobody is held up. A question without a harmless default may not be asked of an absent person. It must
be asked earlier (3.7), or the thing must not be done.

### 3.7 Last call: order the session by who is needed. NEW

**Statement.** The plan of a session is a chain of steps, each marked **hands**, **agent** or
**either**. The agent moves every hands step as early as it can. The **hand-free time** is the stretch
after the last of them. It is one number, always on screen: *"After these two things I need nobody for 3
h 35 min."*

When a person is about to go ("I am leaving", or no hands for some minutes with a long pass planned),
the agent makes a **last call**: a peek, a draft, the critic, and the list of what only hands can mend.
One screen, about a minute. If nothing is on it, it says "Go." and no more.

![Last call](../../../experiments/agent-toolbox-2/director/last-call.jpg)

This is the screen the session of section 1 lacked. Its figures come from the probe; minutes and words
are drawn.

**Hands-in window.** Asks are not sent one by one. They wait until hands are at the stage anyway, seen
as a large moving blur in the live view, and are then offered together: "while you are there". While
hands are in the frame the lens and the lamp do not move. A dust brush does not cost a second walk.

**Refuted if** in ten sessions the last call names nothing that the human then does.

### 3.8 The prediction sheet: carry on while the world agrees. ADAPTED (surprise in autonomous laboratories)

**Statement.** Before a pass the agent writes what it expects, in numbers, with limits. The host reads
them against the journal while the pass runs. **Autonomy lasts as long as the predictions hold,** not
until a clock says so.

| From the real session | Expected | Found | By the sheet |
| --- | --- | --- | --- |
| Planes | 240 | 131 | Surprise. Plan again before the pass. It did |
| Seconds a plane with two rungs | 21.6 | 21.2 | Carry on |
| Base groups slipped by a photosite | 16 to 26 of 107, as on the first beetle | 0 of 301 | A pleasant surprise. Ask why: the shorter time is a candidate |
| Sites over 60 DN in a dark frame of 25 s | about 23 | 12,117 | **Surprise.** Take the dark set again now, not later |
| Animal within the frame | must be written down | cut in eight places | **Nobody would have written "cut" and gone on** |

The last row is the point. An agent that must fill in "the whole animal is inside: yes or no" cannot
leave it out. Surprises go three ways: within the mandate, plan again and note it; outside it, stop
safe; good ones, keep the clue for the laboratory (topic 4).

### 3.9 The mandate: what an unattended session may do. ADAPTED (the session's own guard)

One ruled form, agreed before the person leaves, **kept and enforced by the host and not by the agent**:
devices it may switch, lens range, shutter releases, disk, end time, highest exposure to light, what
stops it, and the state it must leave behind. The session had all of this as a driver script and a dead
man's switch on the PC, 46 KB of one agent's Python (`jav.py`, `deadman.py`). The next agent will copy
it again. It belongs in `strehl-capture`:

- the host refuses anything outside the mandate, whoever asks, and says so;
- it returns to the agreed end state when the mandate ends, when the agent's heartbeat stops, or on
  fault;
- never in a mandate: opening a hold for longer than its cap, a device not named, deleting a capture,
  another person's rig.

What an unattended agent **may** do freely inside it: focus, search, peek, survey, fork on ten planes,
passes, retakes, dark sets, renders, develop. What it may **not** decide: that the framing is good when
the critic says it is cut. It shoots what was agreed, says so, and leaves the retake ready.

### 3.10 Hands as labels: the quiet apprentice. NEW

People do not like to be asked about taste, but they show it. Each time a hand changes the stage without
being asked, the program has a draft before and a draft after: **a labelled pair, freely given.** "You
turned the head 6 degrees towards the lamp and let the left antenna go." Kept beside the subject, such
pairs teach what this person wants of a staging far better than stars or a questionnaire. The agent
proposes from them later: "You usually give the head a little more room."

It notes silently and never argues with a hand. **Refuted if** after thirty pairs a held-out pair is not
guessed better than the plain rubric does.

### 3.11 The letter and the questions not asked. NEW

An unattended session does not leave a log. It leaves **one picture, three lines and a few pins.** The
pins sit on the picture where the agent would have asked. Each says what it did instead and what
changing it costs *now*: free (Develop), a render, or a retake while the animal still stands. Pins that
need the stage come first, because the stage is the thing that goes away.

## 4. The model of the subject, and the plan of plates

**The chart** (ADAPTED: body plans are textbook, their use to plan a capture was not found). A plain
outline of the order the animal belongs to, with named parts, laid on the draft by the agent's eye and
corrected by a tap. For each part it holds what the draft measured, never what the book says:

| Part, second beetle | Inside the frame | Depth, focus units | Light at 2.5 s | Weight on the plate |
| --- | --- | --- | --- | --- |
| Head, pronotum | yes | about 34,400 to 35,600 | 31 to 55 DN, darkest | high: the pits |
| Wing cases | **rear cut** | 35,200 to 36,130 | 55 to 91 DN, two mirrors | high |
| Legs | **six cut** | from 33,700 | 86 to 120 DN | medium: the orange |
| Antennae | **one cut** | low | bright | low |

(Depth and light MEASURED by tile; which part they belong to is ARGUED from where they lie.) It keeps
three things apart that the session mixed: what is cut, what is dark, and what matters. The outline
fault of 2.1 shows why it must be **drawn on screen**: a human sees in a second that a third of a beetle
is not a beetle.

**The sheet that fills** (ADAPTED: shot lists). The plan of plates is the finished sheet itself, with
empty ruled frames. Each frame holds a ghost (the draft, turned), its price in minutes and planes, and
who is needed. For this beetle:

| Plate | Needs hands | Why |
| --- | --- | --- |
| The whole animal from above | Yes: smaller magnification. About 0.6 of this one, if it is 2.5 times as long as wide (ARGUED) | It is the plate the capture was meant to be |
| Head and pronotum | No: today's framing, cropped | The pits are what this magnification is good for |
| A close tile of the pits | Yes: closest focus | Its colour is made there |
| The side view | Yes: pinned again | The outline of the back |

The order follows the hands: all plates of one pinning first, the smallest magnification first, because
it finds the animal.

## 5. When the agent stops and asks

| It carries on by itself | It asks and goes on with a default | It stops, safe, and waits |
| --- | --- | --- |
| Anything it can show both ways | Taste after a trial; which plate first | Something touched or moved the specimen, twice |
| Anything undone by one click | A hands step that would help but is not needed | A surprise outside the mandate |
| Retakes of planes that failed their check | A better plan that spends more of the mandate | The picture is not the animal: no sharp part, or no outline |
| Its own mistakes: say it, mend it | | Any doubt about heat, lamp, plugs or a person's hands |

Limits: **one ask on the screen at a time, three in a staging,** none twice after "leave it" on the same
animal. If more than half of an agent's asks are refused over ten sessions, its threshold for asking
rises by itself.

## 6. The conversation

It should feel like a good assistant in a studio: quiet, one step ahead, never in the way.

- **Picture first.** An ask opens with the ghost. Words follow, twenty at most. "Why" is folded away.
- **It says what it will do if you say nothing.** That line is what makes silence comfortable.
- **Three answers, always the same:** *Leave it*, *You choose*, *Another way*. No yes or no about things
  it could have tried.
- **It owns its mistakes in one line:** "I read the outline as a third of it. Mended."
- **It credits the hand.** "That is better than what I asked for: 1,900 deep, and the eye is clear."
  Only if measured.
- **It is quiet when nobody is there.** Nothing sounds without hands at the stage. The glance screen
  changes colour, no more.
- **The human can take over at any point** by touching the specimen. The agent sees hands, drops its ask
  and watches.

![The ask on the desktop](../../../experiments/agent-toolbox-2/director/stage-ask.jpg)

![The same ask on the phone](../../../experiments/agent-toolbox-2/director/phone-ask.jpg)

**The phone, as it is** (VERIFIED). The host serves one page (`strehl-capture/web`): live view, marks,
plan, Start. It knows no asks and no draft. It is plain HTTP on the home network. Browsers allow
notifications, service workers and keeping the screen awake only on secure pages
([MDN](https://developer.mozilla.org/en-US/docs/Web/Security/Defenses/Secure_Contexts/features_restricted_to_secure_contexts)).
So the page cannot call anyone. Sound after a tap should work (UNVERIFIED). **So the phone is the
instrument beside the stage, not a pager.** A pager needs another road, and that is a decision for the
owner.

**Pointing** is a tap on the draft: place from the picture, depth from the relief. "This eye" then means
a place in space, and the agent answers with planes, light and price.

## 7. Someone else's rig, and no driver at all

Nothing above needs a motor. A peek is a folder with seven files in it.

| | Rig with a driver | A camera, a rail and a hand |
| --- | --- | --- |
| Peek | The host shoots 7 frames | "Seven frames from the front leg to the back. Any spacing." The folder is watched |
| Draft, critic, rehearsal, last call | the same | the same: they read frames, not a host |
| Asks | the same, some met by motors | the same |
| Pass | The host's plan | One ask a plane, by sound: click, shoot, click. The file's arrival is the answer |
| Where is this plane? | The lens's number | From the picture (2.4), today only roughly |
| Mandate | Enforced by the host | None: a person is there |

**The better ruler for a hand (DERIVED, not tried).** The picture's scale changes with focus: 12.5 parts
in a million a unit on the second beetle (MEASURED by the product's survey), so 300 for a step of 24.
That is 1.4 px at the ends of the frame. The aligner places planes far better than that. So the scale
should give single steps where the pattern of sharp parts does not. A hand on a rail then gets "half a
turn too far, one more here", and a gap is found while the animal still stands.

**What another rig must state** is one small file: which moves have a motor, which have a hand, which
are missing, and how long each takes. Everything missing is offered as an ask or dropped from the plan.
No feature may depend on a motor.

## 8. Who does what

| | The agent, which the human cannot | The human, which the agent cannot |
| --- | --- | --- |
| Staging | Reads depth, margin and light of the whole animal in a minute; knows what a turn buys | Moves a leg; knows what will break; sees a story in a pose |
| Light | Weighs mirror against skin in numbers | Puts paper where it has to be |
| Capture | Hours of patience; notices 0.5 px | Can be absent |
| Plate | Compares ten drafts at once | Decides what the picture is about |

**What passes between them:** a ghost and a meter one way, hands and a tap the other. On the desktop's
Stage page and the phone at the stage; with nobody there on the glance screen; afterwards as the letter.

## 9. What it changes in the code (nothing was changed)

| Part | Today | Change |
| --- | --- | --- |
| `strehl-core/src/subject*.rs`, `survey-cmd.rs` | Outline from evidence; missed two thirds of a dark, shiny animal; silent on cut sides | Report cut sides and margin first. Then find why the outline failed: a lane of its own |
| `strehl-cli`, new `peek` command | n/a | Folder in; draft, relief, outline, cut sides, lean and light out, as files and JSON. The probes' method with the engine's own detail measure |
| `capture-measure.rs` | Sweep, test, survey, return | A `Peek` stage after the sweep; its frames are survey frames already |
| `capture-plan.rs`, `capture-preflight.rs` | Blockers about rig, light, disk | One more chip: the draft was looked at, by whom |
| `agent-interface.rs` | `annotate`, `suggest` | `ask`, `withdraw_ask`, `answer_ask`, `bookmark_stage`, `last_call`; `asks` and `hand_free_seconds` in the snapshot |
| `strehl-capture/src/session.rs` | Commands with revisions | `mandate`, `predictions`; refusals name the line of the mandate |
| `strehl-capture/web` | Marks and Start | The one open ask, its meter, its sound |
| `strehl-ui`, new `stage-station.rs` | n/a | The Stage page. Painting reads finished numbers only, so smoothness is not touched |

## 10. The hardest unknown, and the first experiment

**Will a hand meet the rehearsal?** Everything in 3.2 to 3.5 rests on a person turning a pinned insect
by a few degrees, guided by a sound, and the new survey showing the depth that was promised. No capture
on disk holds one animal before and after a known turn.

**The experiment,** one staging, no long capture: peek; rehearse; ask for the turn; the owner turns it
with the sound on; peek again; then "put it back" by the bookmark; peek a third time. Seven frames each.
**Fixed before the run:** depth after the turn within 15 % of the promise; the draft within the ghost's
outline to 1 % of the frame's length; back within 0.5 degrees and 10 px; under five minutes of hands. If
the first fails, the ask is a hint and no more. If the third fails, the stage has no undo. **Use a
common, sturdy specimen**, not a rare one.

Second: what the live view can carry. The stand-in failed on an unseen animal (2.1), and real live
frames are not kept today. Keep those of the next sweep. A few megabytes settle it.

## 11. The first step

**`strehl peek <folder>` and the last call as a page of its own.** Input: the survey every calibration
shoots and keeps already. Output: the draft plate, the outline drawn on it, cut sides, the lean and what
levelling would buy, mirrors against skin. No new rig action, no host change, no engine change, off by
default. The probes are its prototype, about 400 lines of Python.

**What it already makes possible:** the next session cannot begin with a cut animal unseen. An agent or
a person runs it on any folder, from any camera. **Its test:** the two beetles here, the weevil and two
subjects its author has not seen; cut sides marked by eye beforehand.

**After it, each only if the one before proved itself:** asks with meters on the desktop; the bookmark;
the mandate on the host; sound and phone; the pass by hand.

## 12. Prior art, as searched on 2026-12-23

| Known | Source | What is left |
| --- | --- | --- |
| Insect scanners with a motor gimbal and preset views | [DISC3D](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5968080/), [scAnt](https://peerj.com/articles/11155) | They move the animal by plan. None rehearses or asks |
| Guiding a person back to a photograph's viewpoint | [Computational Re-Photography](https://people.csail.mit.edu/soonmin/rephoto/rephoto.pdf) | The camera moves there. The ghost is a real old picture |
| Bringing a light back from one reference picture | [Active lighting recurrence](https://www.ijcai.org/proceedings/2018/690) | Used in 3.5; a hand and a beetle in place of a robot and a painting |
| Showing a user where more views are needed | [Error peaking](https://arxiv.org/html/2506.21009v1) | Asks for more views, not for a changed subject |
| Phone coaches for poses and framing | [Camera Coach](https://store.google.com/us/magazine/camera-coach?hl=en-US) and many apps | Advice from taste in general, with no measured gain and no silence when nothing is gained |
| Guidance by sound | [Seventeen surgeons, 2023](https://pubmed.ncbi.nlm.nih.gov/37045878/) | Used in 3.4 |
| Knowing when a step is done, from video | [STORM-PSR](https://arxiv.org/html/2510.12385v1) | Recognises steps. 3.3 measures a quantity |
| Ask when the gain is worth the interruption | [Value of Information](https://arxiv.org/abs/2601.06407), [when timing matters](https://arxiv.org/pdf/2605.07937) | 3.6 puts trials before questions, 3.7 moves questions before the person goes |
| Surprise as a signal | [Mutual Information Surprise](https://arxiv.org/html/2508.17403v1) | 3.8 needs only written limits |
| Small previews of a finished stack | [Helicon Focus](https://www.heliconsoft.com/focus/help9/english/HeliconFocus.pdf) | After the capture, to tune the software |

One or two searches a topic. "NEW" means that nothing was found, not that nothing exists.

## 13. What this note rejects

- **The seed's "quick peeks before a long capture" as an option.** It must be a condition. The session
  had its peeks and nobody read them for framing.
- **The seed's "a critique at the end".** The same critique belongs at the start.
- **A stream of yes and no.** And also **"it proposes, you accept"** from the first proposal, for
  anything a trial can settle or one click can undo. Where hands or things that break are concerned the
  first proposal's caution is right and stays.
- **"Re-shoot" as an answer the tool gives after a render** (first proposal, case 17). By then the
  animal has usually been moved. The bookmark and the letter keep the door open while it stands.
- **A chat column.** The place of an ask is the picture.

**Of my own ideas, three fell.** Levelling as the main lever: refuted on the second beetle. An exposure
for each plane: five minutes saved. A needle in the frame as a pointer: a tap on the draft does it
without anything near the specimen.

## 14. What is not settled

- Any real turn, any real sound, any person. All of 3.3 to 3.5 and 3.10 is argued.
- Two subjects, both dark, shiny beetles on black ground, one rig. Nothing here was tried on a hairy,
  pale or flat animal.
- Whether the drafts' numbers on mirrors and skin can carry a rule for "ask for paper". One accepted
  plate is not a scale.
- The aperture at the subject used for the angles (0.054) is an estimate, the same for both beetles, and
  they were shot at different magnifications. Depth gains do not depend on it.
- Whether hands can be seen reliably in a live view that is a few centimetres wide.
- How a mandate and the holds on heating share one end state. The hold program has its own rules and
  must keep them.
