"""Fold the reviewed decisions of the frontier implementation (2026-12-10 to 2026-12-15) into
SYNTHESIS section 4 as facts 1996-2011, after fact 1995.

Scope: `documentation-audit.md`, section 2. Built, refused, parked and overturned alike, so that the
refusals are part of the decision record. Rows follow the table's header (# | Fact | Consequence |
Source). Each source cites the commit on main that carries the record or review as read (the last
first-parent commit to change the file before c54f5895f). The record of this fold is `fold.md`.

    python -I fold-synthesis.py --check   # collision and content checks only; writes nothing
    python -I fold-synthesis.py           # the same checks, then the insertion

Prose for `experiments/ORCH-drift-check/fold_check.py` is in NEW_FACTS (fact and consequence
columns). The source column is in SOURCES and is checked by `check-sources.py` instead (commit
identities, not measurements).
"""
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
P = ROOT / "docs" / "research" / "SYNTHESIS.md"
ANCHOR = 1995
FIRST = 1996

NEW_FACTS = [
    (1996,
     "**The default four-shot gate now reads each group's offsets from its own windows first "
     '("windows-first"); the old witness read them too high by a factor that depends on '
     "content.** The witness takes green's gradient from the diagonal greens one photosite either "
     "side, so a pair shift at detail frequency f reads 2 pi f / sin(2 pi f) of the truth (1.32 "
     "at 0.20 cycles a photosite; 1.29 measured on gratings); on real groups it read 1.28 to 1.32 "
     "in lane p4a, and in this lane 1.34 to 1.37 on the product stack, B5 and B7 but 1.04 to 1.06 "
     "on the butterfly and the ladder. Good groups were refused for that alone (lane p4a: 4 of 52 "
     "on the product stack, 3 on the 1 s dense stack), but of the 53 groups that change fate over "
     "six stacks only 5 were refused for it; 37 were groups the witness could not measure (16 on "
     "B5, 19 on case g) and 9 read as a slip. On two captures of one plan (B5, B6, 1 s), with the "
     "restoration and the lateral-colour refinement off on both arms, on lit-texture tiles, "
     "windows-first carries 0.484 to 0.535 of the old gate's noise power by ring over 0.05-0.50 "
     "cycles/px and 1.019 to 1.085 of its detail amplitude in the three coarser rings, counting "
     "only detail that repeats between the two captures (the finest ring's 1.138 rests on almost "
     "no shared detail and is not a claim); the three newly assembled groups inspected at native "
     "pixels (B5, the worst residual among them) show no doubled edge or colour error.",
     "**Default on since the owner's yes of 2026-12-12**, which accepted a capture's first render "
     "11 to 18 % slower on the CPU fold (4 % slower to 15 % faster on the GPU fold; later renders "
     "faster on both), timed on the product stack and case g on the build before the flip; the "
     "shipped tip's first-render run is incomplete (8 of 24 renders; product +6 % GPU, +17 % CPU "
     "on one repeat). The capture checker journals only the witness, so a capture's first render "
     "still pays the windows estimator (open). `STREHL_PIXEL_SHIFT_OFFSETS=witness` restores the "
     "old gate. **Rejected on the way:** a first form that borrowed today's restoration plan by "
     "running the old path first, a second render (rule 51). The shipped form plans the "
     "restoration from member 1 of every group, which the gate cannot move (since candidate 9 "
     "with the merged-plane fallback of fact 1998), and keys its three caches on the running "
     "binary's hash read through a handle opened at start (rule 52). As shipped, with a seeded "
     "store (the product stack's screened fit), B5 and B6 are restored on a stored fit (fact "
     "1997) and read detail 1.07 / 1.18 / 1.35 / 1.80 and noise power 0.60 / 0.58 / 0.49 / 0.63 "
     "of the `witness` gate's restored render by ring; with an empty store they are written "
     "unrestored (7 usable tiles). The instrument counts a restoration halo as detail, and that "
     "the owner sees it so is UNVERIFIED. **A side finding:** the lateral-colour refinement "
     "measured on one-shot demosaiced planes, which already copy green, and cancelled most of the "
     "profile's red correction (net about -36 ppm on B5 and case g); under windows-first it "
     "measures assembled planes, and in camera colour it is better or equal on the 1 s stacks "
     "(B5, B6, case g); in output colour it is a wash (case g's red 0.22 px worse at the corner, "
     "blue 0.15 px better)."),
    (1997,
     "**A short stack (1 to 7 usable restoration tiles) is now restored on a stored, screened fit "
     "of the same gear instead of not at all; stacks that pass keep their bytes.** The stored "
     "value is a joint fit of the same camera, lens, converter and f-number within 1 000 focus "
     "units that passed a screen (grid ends, red over green, effective tiles, signal past the "
     "cutoff; the red-over-green and effective-tile thresholds fitted to one subject, ARGUED). "
     "The short path is today's restoration at that cutoff with the blend transfer at 1, nothing "
     "more (VERIFIED by bytes). The reviews lowered the lane's claims: \"a property of the gear\" "
     "rests on one scene repeated at each focus (VERIFIED from the manifests); the stored value "
     "is another stack's joint fit, 5 to 13 % above the DERIVED physical cutoff at 56 360 and 59 "
     "800, as today's passing stacks' own values are, and the beetle's seeds at 62 738 are 16 to "
     "26 % above the sweep's value there (a gentler lift; DERIVED); its 1.10 to 1.39 lift over a "
     "blind unsharp mask is the noise gate's credit, which any gated lift gets (DERIVED); "
     "designed noise rise x6.8 to x6.9 on B5 and B6, over budget at the widest target like "
     "today's passing stacks (MEASURED); the dark rim at lamella edges is 1.2 to 1.4 times a "
     "passing stack's in count and about 1.5 times as deep (MEASURED), not visible at normal "
     "viewing size (ARGUED). In the reviewer's words: about as strong as today's restoration "
     "treats stacks that pass; no better founded in the cutoff, better founded in the blend.",
     "**Default on since the owner's yes of the night of 2026-12-11**; "
     "`STREHL_RESTORE_STORED_WHEN_SHORT=off` restores the old rule. Rule 51: on the GPU fold the "
     "added time (+1.6 s mean) is no more than the restoration's own 1.93 s, to within about a "
     "second (MEASURED); the CPU fold's part is ARGUED. Seeds come only from rich f/8 stacks "
     "(roughly 13 or more usable tiles of even power), so a gear with no seed (every f/5.6 stack "
     "measured so far) is still written unrestored when short, and the log says why. A fit that "
     "fails the screen is no longer stored. A short stack's first value is recorded and reused on "
     "its later renders and is not updated when a better value arrives; the record lives in the "
     "engine's cache: a cache clear resets it, and `strehl session` renders with its own cache. "
     "One subject and one lens; the cutoff's physical value waits for the sweep, and \"a property "
     'of the gear" for a second subject at the same gear and focus.'),
    (1998,
     "**Under windows-first the restoration plans its tiles from member 1 of every group, and a "
     "highlight-ladder stack lost its restoration: member 1 holds no fused ceiling, so every "
     "in-focus tile read near clipping.** A fallback judges the tiles on the merged planes when "
     "member 1 leaves under 8 cool tiles and the merged planes leave 8 or more. The ladder stack "
     "E1 is restored again (83 usable tiles; green's own fit 1.02 to 1.05 of the sweep's physical "
     "value at its focus), lifting slightly less than the build of 2026-12-09 and darkening "
     "beside glints no more (MEASURED). Off equals main, and every stack tried that is restored "
     "today keeps its bytes (VERIFIED).",
     "Default on since candidate 9; `STREHL_RESTORE_MEMBER_FALLBACK=off` for before. **Caveat "
     "(ARGUED from the code):** a stack with no rungs, 1 to 7 cool tiles in member 1 and 8 or "
     "more in the merged planes also takes the branch and changes from today, restored on its own "
     "fit; none of the stacks tried is in that class."),
    (1999,
     "**A short stack comes out unrestored for want of span, or for glints, not for want of "
     "planes: the span in through-focus widths decides.** The engine's focus-peak test counts "
     "frames (`axial-colour.rs` `peak`) and needs each curve to rise well above its own floor "
     "within the stack, so contrast falls with the span. Evidence by span: every case that failed "
     "spanned 8 widths or less (a 6.3-width beetle slab, which planned 79 and 19 tiles and was "
     "restored at 0.2 and 0.4 of its width, but only 4 at 0.6; a 7.2-width weevil window, where "
     "23 of 28 areas were near clipping; an 8.0-width golden beetle window, unrestored even at "
     "the whole's step), every case at 10 or more held, and the owner's four whole stacks span 37 "
     "to 68 widths and keep the restoration at every second plane (15 to 117 usable tiles). A "
     "span of 8 widths or less does not always fail: the slab restores at a fine enough step. The "
     "tile counts are MEASURED; the threshold is ARGUED from eight cases, two of which failed for "
     "glints as much as for span.",
     "A skipped restoration now says why in plain words (`STREHL_RESTORE_SAY_WHY`, on; no pixel "
     "changes). **Refused:** a stand-in that reads unscreened stored fits for short stacks. It "
     "reproduces the long path, but a planted wrong record is used without a word to the owner, "
     'the log saying only "not screened" (MEASURED), so it stays off and documented unsafe '
     "(`STREHL_RESTORE_SHORT_STAND_IN`). The review's better cure is to re-measure the source "
     "stack of the old f/5.6 fit so that it carries a screen; that writes the owner's store (the "
     "owner's decision), may not pass the screen (its joint fit sat 0.004 under the ceiling), and "
     "would serve short f/5.6 stacks only within 1 000 units of its focus 22 667, so not the "
     "weevil window at 25 357 (the lane's, ARGUED). `STREHL_DEPTH_PEAK_FOCUS` (the peak test in "
     "focus distance) stays in, off, as the vehicle for a different cure, of the cutoff fit's "
     "fall with the step (reference frames chosen in focus distance), and comes out if that cure "
     "is not taken up; on its own it restores a coarse slab harder than its whole (the beetle at "
     "step 27: own fit 0.408 against 0.476, MEASURED by the lane). A planner's guard is the span: "
     "fact 2011. The lane's statement that the build of 2026-12-09 restores none of its four "
     "short cases either (not a regression) was not re-checked by the review."),
    (2000,
     "**The exact four-shot assembly is right and stays off: the restoration, not the assembly, "
     "makes it read softer.** Measured against the default of 2026-12-11, the witness gate before "
     "windows-first: with the restoration off, `exact` carries as much detail that repeats "
     "between captures (B5, B6) as the default, or more, in green and blue, and far less that "
     "does not repeat; flat-tile noise 0.58 to 0.86 of the default's on stack D and 0.4 to 0.7 on "
     "the dense stack (VERIFIED); on the 2 s product stack about level in green and 5 to 9 % more "
     "in red and blue (the lane's, not re-run by the review). Its lower red at 0.15-0.25 "
     "cycles/px is the default filling red from green: on a planted truth the exact kernel "
     "returns red's power within 0.2 %, and the default's first-order compensation gives 1.12 to "
     "1.15 of it (MEASURED). With the restoration on, `exact` reads 0.70 to 0.96 of the default's "
     "detail on D, because the restoration fits its cutoff on every render and gates its lift on "
     "one frame's modelled noise, so it lifts a quieter master less; B5 under `exact` planned 7 "
     "tiles against that default's 8 and was not restored (VERIFIED as a reading; the mechanism "
     "ARGUED).",
     "`STREHL_PIXEL_SHIFT_ASSEMBLY=exact` stays off; it cannot be a default before three "
     "restoration changes, in the review's order: the gate keyed on the master's own noise, the "
     "cutoff fitted once per gear, and the tile rule falling back to a stored fit (the last is "
     "now fact 1997). Against the windows-first default, the screen of 2026-12-14 found it "
     "measurable and not visible (fine-band power 0.89 to 1.03 of the default's, p5 to p95, on "
     "two moved stacks; the eye ARGUED), and on a stack whose members moved it still rebuilt 9 of "
     "16 groups: it is not the cure for a moving stand. Its guard, which replaces the witness's "
     "local test, was reworked after the review found it diluted: it now judges only tiles with "
     "detail and falls back on a cluster of 4 such tiles, on over 10 % of them (at least four), "
     "or on any one when the subject has fewer than four. On plants it catches 0.1 photosite on "
     "subjects as detailed as the product stacks' but only 0.5 to 1.0 at half that contrast, and "
     "a soft-edged leg moved 0.3 slips (a faint echo, ARGUED not visible); still groups from five "
     "stacks at ISO 100, 1 to 3.2 s raise no false alarm bar B6 plane 7, a real difference "
     "between its shots (MEASURED; VERIFIED by the review, one fix made). Of the moved stack's 12 "
     "groups not assembled exactly, 5 fell back by the guard and 7 for a member the windows could "
     "not place (MEASURED from the log)."),
    (2001,
     '**C1 ("expose by capture time") as built is a stillness guard: on every survey tried it '
     "keeps today's exposure, or shortens it on measured motion, and never lengthens it.** "
     "Today's base is already the survey's full exposure at the camera's ISO (`base_s = t_long * "
     "0.8 / body_top`, uncapped; the 1.3 s limit caps only the calibration's long test frames; "
     'only "Body first" holds the base under it for stillness), and the full exposure is every '
     "candidate's ceiling (VERIFIED by reading; MEASURED by the reviewer with a temporary test on "
     "CLI-shaped surveys at full exposures of 0.3, 1, 2, 5 and 10 s and one recorded survey at "
     "ISO 100, a still stand, each admitting one candidate, today's). At about equal capture time "
     "on the scarab, 3.2 s at step 20 against 1 s at step 9 on candidate 7, without rungs, detail "
     "is level (0.99 to 1.01) and the noise power on noise-dominated tiles about 0.70 of the 1 s "
     "arm's (0.68 to 0.71 in B2 and B3): the light's share. The plan's \"a third\" (0.32 to 0.36) "
     "was the old gate folding 7 and 10 groups of the 1 s captures as one shot; re-rendered with "
     "`witness` the pair reads 0.32 / 0.37 again (MEASURED).",
     "`plan.exposure` stays off. With rungs every second plane at truly equal time the gain is "
     "about 0.82 to 0.88 (DERIVED from measured times). The long arm's glint loss is in the data, "
     "not in the desktop's picture. On night 5's beetle the lane's 0.52 to 0.59 was one "
     "estimator's reading; two others read 0.76 to 0.80; as installed the extra light went into "
     "sharper fine detail, not lower noise, and at the owner's Web size the arms could not be "
     "told apart; a subject with broad specular areas and no stored fit can lose its restoration "
     "at a longer base, which rungs do not give back. A planner change that may choose a base "
     "past the full exposure (never for subjects whose clipping covers areas) was reviewed fit to "
     "merge behind the switch, not fit for the owner to switch on, and is parked on "
     "`impl/expose-long`, not on main: the owner's stacks already sit at or just past the "
     "survey's full exposure (ISO 100, bases of 0.4 to 2.5 s), so it would almost never act. "
     "**Open, not built:** the calibration inherits the camera's ISO; a survey left at ISO 800 "
     "planned three stops fewer photons than ISO 100 would, and the guard does not lengthen such "
     "a base back."),
    (2002,
     "**Matched fusion (F2, with F1's depth product) gets no engine work now: on a repaired "
     "planted-truth harness even a perfect estimator gains less than planned, and no estimator "
     "that reads its weights from energies beats the election where the noise-limit gate lets it "
     "act.** The plan's \"about half the election's sensor-noise power above 0.30 cycles/px\" came "
     "from best-case tiles and split scores that favour averaging. On the repaired plant the "
     "oracle removes about a third of the election's B3 noise power at matched transfer (0.641) "
     "and about 30 % of its B3 error against the scene (0.701, flat butterfly row) (MEASURED by "
     "the review; the lane's tables, its 0.70 among them, reproduced exactly). The full arm F-A "
     "reads B3 error over the election 0.953 (flat), 1.336 (rough), 3.107 (unequal planes) and "
     "1.091 (dim) against bars of 0.85 (0.83 dim), and an independent Python estimator fails the "
     "same rows; the only row where an energy-read estimate beat the election (the Python one, "
     "0.631 on bright flat texture) is where the gate keeps the election (ARGUED from two "
     "implementations, one plant, one seed). With the depth known or the plane variances given a "
     "matched filter reaches 0.599 (rough) and 0.635 (unequal). The plant has no member mismatch, "
     "glints, second layers or occlusion; how much of a real subject its regions stand for is not "
     "known. The first harness rewarded shrinkage (a 0.5 px blur of the election read 0.48 in B3) "
     "and was rebuilt before any verdict.",
     "**Refused for now.** Later only in its depth-guided form (F-B), after F1's depth product "
     "and the planes' variance scales exist, and only after a measurement shows that a real "
     "subject holds enough noise-limited fine detail. Do not tune F-A further. The cheap arm A8 "
     "is dropped (no gain per ring). Criterion 0b is dropped as a gate. P1 (one level per plane, "
     "`STREHL_PLANE_LEVEL`) changes no byte when off and gives the same master on the GPU and CPU "
     "folds when on, on the product stack (VERIFIED); its control A1 fails with `wander` as "
     "specified, a fault of the specification (MEASURED by the lane; ARGUED, the review agrees); "
     "not merged. The lane's round 3 came after the review's last pass and is not folded "
     "(UNVERIFIED, not reviewed): F-A's own noise unit for lifted planes, built on the injected "
     "model, reads the typical real lifted coefficient at about half its noise, cause not "
     "separated; and given the true depth the engine's per-level form of the arm stays far from "
     "the oracle and is biased with no noise, so the lane would prototype F-B per frequency "
     "before building it."),
    (2003,
     "**On this rig, while the house's furnace runs, its heating smears every frame; after it "
     "stops the frames return to still at a time that varied by subject and by stop: the beetle's "
     "from 10 to 12 minutes, the scarab's only at 11.3 to 12.3 minutes after one stop and not by "
     "14 minutes after another. A 13-minute settle proposed from night 6 was overturned by its "
     "review.** Night 4, the beetle: with the furnace running, 128 of 128 frames in two forced "
     "runs lost most of their detail along one axis (Qa 0.37 to 0.40 against still frames; bright "
     "points smeared at least about 7 photosites, along about 87 degrees; the 72 degrees first "
     "published was a fit artefact); the review re-measured from the kept RAWs the running block "
     "that survives (96 frames of F-on 2). After the stops the beetle was soft at 8.5 and 9.7 "
     "minutes and still from 10.3 and 11.5 (two series and one point, from the lane's stored "
     "rows, the frames deleted); with the furnace held off, the PC's load and the lamp on for 1 h "
     "24 min did not smear (MEASURED). The minutes are counted from the hold going on, not from "
     "the blower stopping. The scarab's losses are shallow (2 to 4 %), and whether they are "
     "motion or drift is not shown; night 6's boundary coincides with the lamp's first minutes; a "
     "long run on a cold morning was never tested. Not shown: burner, blower or moving air; stand "
     "or pinned specimen (no rigid target was shot); 79 of 824 frames were mildly soft with the "
     "furnace idle over 12 minutes, cause unknown. The soft window ends abruptly, like a machine "
     "stopping (ARGUED from MEASURED).",
     "**For the product:** a hold is optional and defined per rig, with a settle, a cap and a "
     "release on every path; its settle is set by the rig's owner from measurements on that rig. "
     'The right rule is "after the machine stops", which nothing in the product can see today '
     "(the heating's control reports the call, not the blower). **For this rig:** the owner's "
     "heating hold settles 900 s (15 minutes) since 2026-12-13, on the owner's yes, and stays so "
     '(ARGUED): it is the wait the reviews would defend, "and longer while unproven", not a wait '
     "shown sufficient. It leaves 2.7 minutes over the latest return seen (12.3, the scarab) "
     "against 0.7 for 13 minutes; the scarab not back by 14 on night 2 and the untested "
     "cold-morning run lie inside that doubt. Night 5's Start, after a 15-minute settle, was soft "
     "in its first members for a few seconds, a ring-down whose cause is unverified, not the "
     "furnace's tail. A hold kept standing between a session's stacks pays the settle once: "
     "supported by the records (night 5's stand held through ten arms, every report silent), not "
     "yet shown over three product stacks or against the 90-minute cap; built since on a branch, "
     'reviewed "fit after named changes", not on main. One stand, one house; not a product '
     "constant."),
    (2004,
     "**On this rig a household fan, on during the earlier rig nights, shows no sign of shaking "
     "the stand.** Read at each area's own best focus across three nights, the fan-off night is "
     "within 0.5 % of the two fan-on nights on detail along y against x and within 1.5 % on "
     "overall detail, and the two fan-on nights differ from each other as much. A planted smear "
     "about the size of the heating's after-stop smear (kernel a 0.02) would have shown; a smear "
     "smaller than about a 0.01 to 0.02 along one axis, a smear along x, or an isotropic loss "
     "under about 1.5 % cannot be ruled out, and the nights' lamp, focus and temperature were not "
     "held equal (MEASURED / ARGUED by the review; the analysis had said only that the data "
     "cannot tell). The capture checker's in-group measures cannot see a steady smear alike in "
     "every frame, so its silence says nothing about the fan.",
     "No product item. Leave the fan off on capture nights; a same-night test (ABBA blocks, the "
     "lamp warm, about 35 minutes) only if the owner wants it on. The lamp's first minutes "
     "coincide with softer frames twice, cause not shown: night 6's first two blocks, also inside "
     "the heating's after-stop window, lost 2 to 5 % of detail in every direction beyond their "
     "smear along y, and night 5's A1 read 1.4 % low on overall detail. Rig day 7's first look at "
     "that question (by day, on the checker's in-group scores only: the cold lamp not softer, but "
     "the day's still block itself softer than night 6's) is UNVERIFIED and not reviewed, and is "
     "not folded."),
    (2005,
     "**On a stand that shakes through a whole stack, retaking or leaving out smeared frames does "
     'not cure it; the "Moved while shooting" check stays a report.** On three beetle stacks from '
     "one shaking night (night 3), 358 of 392 frames were softer along y than a still stack on an "
     "absolute measure; the in-group detector (each member against its group) finds the members "
     "smeared worse than their partners, with recall 0.44 against the absolute measure, and "
     "cannot see a smear alike in every member. Leaving flagged members out recovers 14 to 36 % "
     "of the loss in detail along y against x at 1.1 to 2.2 times the noise power, because the "
     "group is rebuilt from three members (random members left out move it by -16 to +23 %); "
     "keeping the better of two whole captured groups at every plane, standing in for a retake on "
     "the same stand, recovers 0.10 / 0.03 of the loss in B2 / B3, the same as a random pick "
     "(MEASURED); that a retake gains little on such a stand is ARGUED from these. Out of sample "
     "the detector false-flags up to about 12 per thousand members.",
     "**Refused for now:** retakes and leaving frames out on a smear verdict, until a rig session "
     "shows that a retake on the stand comes back better. Shown only for a stand that smears "
     "every group; a smear of single members in an otherwise still stack (night 5's Start, the "
     "owner's capture of 2026-11-29) was not tested as a retake case. The cure is a still stand "
     "(fact 2003). The report, stated per stack, is on by default for stacks of 16 judged planes "
     "or more since candidate 11 (`STREHL_FOLLOW_SMEAR`; 8 to 15 planes only with `on`); its "
     "silence does not show a still stand, and the absolute check the review asked for is not "
     "built. Rule 51: +0.011 to +0.013 s a plane on the capture checker, no measurable change in "
     "a render on either fold (MEASURED; the rules met, ARGUED from VERIFIED). The owner's yes to "
     "the default, accepting about 0.012 s a plane, is relayed by the root and no record holds "
     "his words; the review also asked that the cheaper ranking (which changes the flags) and the "
     "render's reads of the checker's journal and the capture's records be put to him, and no "
     "record shows that they were."),
    (2006,
     "**D5 (reduced exports resized in linear light before the tone curve) is stopped: at the "
     "owner's only reduced preset it makes glints dimmer, not brighter, and the luminance loss it "
     "was to cure does not exist.** Today's reduced copy keeps the full picture's mean display "
     "light exactly (1.000 on four pictures); the plan's 6 to 8 % was the gap between two orders "
     "on a box-filter prototype (VERIFIED). At the owner's Web preset (HDR AVIF, 2546 px, "
     "sharpening 0.5) the linear-first copy's glints read 476 nits against today's 558 and a "
     "scene reference of 506 (scarab), and 161 against 183 and 168 (weevil); its specified 3 x 3 "
     "hold cancels the sharpening at every local peak, transfer through the product on a sinusoid "
     "0.809 / 0.605 against today's 0.956 / 0.777 at 0.25 / 0.375 cycles per output pixel "
     "(MEASURED). **D2** (one roll-off, white glint cores) was measured, not built: the existing "
     "Glints control already grades glint cores (Glints at 0 leaves 58 % of them flat and grades "
     "the rest while the rest of the subject moves 0.4 codes; the scarab's glint field at full "
     "size, the owner's recipe; not measured at the Web size); only a white core would be new.",
     "D5 stays on its branch behind `STREHL_RESIZE_ORDER=linear-first`, off, not merged: a "
     "corrected D5 would at best look the same at the owner's size (the architect's decision, "
     "2026-12-13). D2 is not built: the owner wants no control for what an existing control does. "
     "D5 is one of the cases behind engineering rule 57."),
    (2007,
     "**F4 (hairs drawn over the detail behind them) is not built, and P2 (single-frame photosite "
     "hits and ground islands) and F3 (red and blue at their own focus) are parked off on their "
     "branches: each was measurable, and the root (for F4 the architect) judged what it gives at "
     "native scale too small to spend a review and rule 51 timings on today. None of these "
     "records was independently reviewed: every figure here is UNVERIFIED, and every visibility "
     "judgement is the lane's or the root's eye, not the owner's.** F4: over about 16 px where a "
     "moth hair crosses a tuft (one exhibit) the master follows the hair's plane at 0.51 to 0.64 "
     "correlation, against 0.9 or more elsewhere; it shows at 3x with a gain of 4 and was not "
     "seen at 1x, while the prototype's own faults (dark specks, blotches at glints, notches "
     "along edges) were seen at 1x (the lane's eye, ARGUED). P2: ground specks 11 to 7 on the "
     "scarab and 6 to 4 on two others; of the specks left, 4 of the scarab's 7 were traced to "
     "dust and the rest are untraced, and the visible dots beside the subject sit among bristles, "
     "where a rule loose enough to clear them would take real detail (the lane's reading). F3: "
     "red +15 % / +22 % in B1 / B2 at the fold on a neutral target at closest focus (M1) and +4.5 "
     "% in B1 after the finish on the scarab, with three acceptance lines failing (false colour "
     "on M1 down 15 % against 20 % asked; the weevil's refinement residual up 0.06 px against "
     "0.03 allowed; tiles on the scarab's rim and setae losing up to 22 % of B1).",
     "F4: reopen only if the owner points at a broken hair; crops `owner-1` and `owner-4` were "
     "sent for the owner's last word on \"not visible\", and no answer is recorded; an engine "
     "version needs F1, which is stopped (fact 2002). P2 (`STREHL_SITE_HITS`, "
     "`STREHL_GROUND_ISLANDS`) and F3 (`STREHL_COLOUR_FOCUS`) are off and not merged; picking "
     "either up needs an independent review and rule 51 timings first. No looser automatic island "
     "rule (the root's decision): dust is for the blower before a capture or a by-hand tool; "
     "whether the dots beside the subject are dust or bristles is the owner's open question. P2, "
     "F3 and F4 are among the cases behind engineering rule 57 (show it at native scale in a "
     "finished picture before building it into the engine)."),
    (2008,
     "**R3 (a restoration target from the aperture's own transfer, so that the Detail control's "
     "safe and crisp differ) was built behind a switch and parked by the owner: shown two native "
     "crops (beetle n1: R3 safe, R3 crisp, today; the product stack's glints: today, R3 safe, R3 "
     "crisp), the owner answered \"i prefer today's in both crops.\"** With it, safe and crisp "
     "write different files on the three stacks rendered (product stack: safe g 0.82, crisp g "
     "0.67; today both are the Gaussian 0.70 px, whose designed rise of x5.27 is over both "
     "budgets, 1.7 and 3.3); at safe the lane reads R3 visibly softer on fine texture (0.71 to "
     "0.80 of today's amplitude at 0.15-0.35 cycles/px) with less grain. On the shipped path the "
     "Detail control writes one file at safe and at crisp wherever today's 0.70 px target already "
     "exceeds both budgets: the three f/8 close-focus stacks rendered read x3.35 to x5.57, and "
     "the product's safe and crisp masters hash equal. The record was not independently reviewed: "
     "the figures are UNVERIFIED; the owner's words are recorded there.",
     "Today's restoration strength stays. `STREHL_RESTORE_TARGET=aperture` stays off on "
     "`impl/restore-gear`, not merged. Open design point, not a task (ARGUED, nothing built): "
     "Detail with today's strength as its strongest step and softer steps below it."),
    (2009,
     "**D4 is built as Relief, an option in Develop and never a default; D3 (the hue held through "
     'the finish) is not built.** The owner, 2026-12-15: "I would make it an option in Develop. '
     "it's a tradeoff. but yes, my feedback still stands, but some other parts I do like. hence "
     'the optionality." Relief is one control, off by default and set per photograph; its value '
     "lives in `<name>.strehl-relief.json`, never in a recipe or a preset (rule 56). Off, or at "
     "0, every export equals the previous candidate's byte for byte bar the export time (VERIFIED "
     "by the review: through the desktops on its first build, and on the shipped code with the "
     "export tool, 13 of 13 files; MEASURED again through candidate 15's packaged desktop, 15 of "
     "15). At 1.00 it gives the approved look on the scarab and, after the hold over the "
     "brightest quarter, on the harlequin; the ground keyed to black stays code 0 at full size, "
     "but a visible ground that no key blacks is lifted (the row warns); the cost is in the "
     "darkest body tones, where the weevil's black scale band turns to blue-grey grain (fine "
     "noise in the darkest fifth 1.75 to 3.18 codes rms; MEASURED by the review), shown at 100 % "
     "and at the Web size in the review's owner crops.",
     "The refusal of a body lift as a default stands (Q47, "
     "`experiments/q47-body-tone-2026-11-28/`): Relief is an option only. Rule 51 applies, since "
     "Relief is in the installed desktop: with it on, frames stay at the base's and opening takes "
     "about 1.5 s longer (MEASURED / DERIVED by the review); the fit view follows another slider "
     "about 30 times a second against about 55, judged acceptable for an option (ARGUED by the "
     "review), and an export takes 2.1 to 2.9 s and 0.8 to 1.4 GB more (the lane's cells, not "
     "re-measured); owed: the view's rate while Relief itself is dragged and Develop's peak "
     "memory against off; no owner acceptance of the overhead is recorded. **D3:** the screen's "
     "first D3 pictures were a wrong proxy (they took the master's hue, stripping the owner's "
     "recipe, and clipped negative channels); at the specification's stage D3 is a small change "
     "of lightness and chroma in golds (median hue -0.5 degrees on the harlequin, +4.1 on the "
     "scarab, +6.2 on the moth), visible side by side on the harlequin's highlights but not one "
     "that shows plainly (MEASURED / DERIVED on proxies). The owner keeps today's hue, asked with "
     "the review's specification-stage pair: relayed by the root; no record holds the owner's "
     "words (UNVERIFIED as a record)."),
    (2010,
     "**D6, one Web file for SDR and HDR screens (an SDR AVIF base with an ISO 21496-1 gain map), "
     "is built and off.** The defect is real: in headless Edge 159, composited for an SDR screen, "
     "an HDR file written as the owner's Web preset writes it shows 0.51 to 0.53 of the SDR "
     "rendition's light on native crops of the moth and the scarab, and nearly the same picture "
     "where the peak stays near 203 nits (MEASURED). It reaches people sent the Web file or the "
     "original; the site's SDR visitors get the gallery's own tone map instead (0.82 to 0.85 of "
     "the light, 16 to 27 % less chroma; MEASURED by the review). As built (offsets 1/64, the "
     "ground 6 stops down, gamma 1): the base equals the SDR export to 0 codes; headless Edge 159 "
     "applies the map (an HDR screen not shown); through the lane's export example at the Web "
     "size the file is 22, 59 and 67 % larger than today's HDR file on three pictures (through "
     "the desktop, harlequin +57 % and moth +63 %, DERIVED from the unreviewed timing record's "
     "sizes). HDR side against the HDR rendition, decoded by libavif at full headroom, deltaE ITP "
     "median: from 1 to 203 nits 0.77 to 0.89 against today's 0.81 to 0.83; above 203 nits 0.59 "
     "to 0.64 against 0.75 to 0.77; under 1 nit 1.43 to 3.54 against 0.67 to 0.76, blotches and "
     "crushed patches near the black level rather than grain (MEASURED by the review). Only "
     "Chromium browsers are shown to apply an AVIF map (Safari 26 on secondary sources). No cheap "
     "cure closes the shadow gap; a closed loop on the encoder's own reconstruction is estimated "
     "at +78 to +111 % in size against today's HDR Web file (DERIVED, a stand-in on the harlequin "
     "and the moth). A malformed map payload makes libavif and Edge refuse the whole image, so "
     "the writer has no margin.",
     'Off behind `STREHL_GAIN_MAP`; the desktop offers "Both in one file" only with the switch '
     "on. The marks live in side files, so older builds read the strict formats unchanged (rule "
     "56; round trip VERIFIED). **To ship:** the open loop waits on the owner's look at the "
     "shadows on an HDR screen; the closed loop only if the owner sees the defect. **Not reviewed "
     '(UNVERIFIED):** the rule 51 export timing on the candidate 14 package: one "Both" file 1.57 '
     "to 1.81 times one SDR export's wall time, 12 to 25 % quicker than the SDR and HDR files "
     "written separately (DERIVED from separate runs), full-size private peak 6.27 to 6.53 GB "
     "against 4.54 to 4.74 GB."),
    (2011,
     "**The measured step (C2) is built off behind `plan.step`: 0.6 of the finest band's coherent "
     "width W, held so that a sharp surface stays over 30 % of its peak for 5 frames on a curve "
     "of `W / sqrt 2` (at most 0.559 W), and offered only when Start to End spans at least 20 "
     "widths, the travel past each end of the subject is at least 3 steps and 1.5 widths, and the "
     "plan saves at least 10 % of the capture time.** On the owner's four recent stacks (W 18.2 "
     "to 21.1 lens units, read from the stacks themselves) every second plane holds on rung-free "
     "windows with no visible loss at native size; every third plane is a small real loss outside "
     "the 0.3 to 1.1 % spread (the lane's \"within the null\" overturned); every sixth is first "
     "visible, at 2x; every second plane raises the noise power in defocused areas 1.6 to 2.0 "
     "times, under half a level rms in the product's display and not visible (MEASURED; what the "
     "eye sees ARGUED). That is the opposite direction to fact 1820 (a deeper stack made flat "
     "fields 17 % noisier), measured on a merge older than fact 1983's ensemble gate, which "
     "blends toward the mean where every test reads noise; consistent with that gate (ARGUED), "
     "fact 1820's own protocol not re-run. With highlight groups every second plane of the halved "
     "plan the scarab keeps 0.975 of the whole's mid-band detail at full depth (0.993 without the "
     "groups), and a clipped glint's green fringe turns crenellated at native size; in a 41-plane "
     "window, restoration off, groups on every plane bring the glint tiles back to 0.994 against "
     "0.978, a cure not shown at full depth (MEASURED by the review). At every second plane the "
     "golden beetle is restored on its own fit (0.740, which the screen refuses) in place of the "
     "stored 0.876, yet its fine-band power stays within 1 to 8 % of the whole's (MEASURED by the "
     "second restore-short review). The planner plans the butterfly unchanged (it would save "
     "nothing), the scarab at step 10, the golden beetle and the weevil at 11, saving 18, 24 and "
     "36 % of capture time with highlight groups on every plane where the stack has them (the "
     "weevil has none), before any widening of the calibration's bounds for travel, unknown "
     "because the readouts were deleted (DERIVED from the journals).",
     "Off. Not behind the switch: the desktop's capture minutes now price a highlight group at "
     "4.1 s, not 6.0, and count every rung of a ladder (on, no switch; estimates only). "
     "**Overturned on the way:** a margin of 0.7 of the width (no room after rounding); the "
     "review's own \"6 or 7 frames at 0.6 W\" and \"a ring model about twice too narrow\", withdrawn "
     "once the engine's curve was measured narrower than the estimator's tile fits; and earlier "
     "savings (the lane's 1, 14 and 29 %, the review's 12, 23 and 34 %), priced on a timing model "
     "that overcounted a highlight group. **Owed before it is offered:** one rig night on one of "
     "the owner's usual subjects over its whole depth, at today's step and at the planner's, "
     "showing that the coarser stack restores, cannot be told from today's at 100 % on its glints "
     "and finest hairs, and takes the shorter time. The span guard is fact 1999's finding. Not an "
     "amendment of fact 1159 (M84b, DERIVED and conditional on the circle of confusion), which "
     "judged a bracket's step against a thin-lens depth of field; this row judges the owner's rig "
     "stacks by the finished picture, a different criterion on different captures."),
]

E = "frontier-impl-2026-12-10"
SOURCES = {
    1996: E + " (`gate-windows.md` @ 809d464c9; `reviews/gate-windows.md`, six passes @ 634ac8023; "
          "`reviews/p4a.md`, second review, finding 4 @ c2dd82664; `README.md` (the owner's yes, the "
          "timing table) @ f2069593c). VERIFIED (noise and detail, reproduced by the review; counts, "
          "bytes, caches, the flip); MEASURED (the witness on gratings and real groups, timings); "
          "DERIVED (the refinement's net correction)",
    1997: E + " (`restore-gear.md` @ 23deecfbc; `reviews/restore-gear.md`, passes 1 to 5 @ 9088350b9; "
          "`README.md` (the owner's yes) @ f2069593c). VERIFIED (bytes, code, one scene); DERIVED "
          "(cutoff margins, gate credit); MEASURED (designed rise, rim, timing); ARGUED (screen "
          "thresholds, fit for a default, the rim not visible, CPU timing)",
    1998: E + " (`restore-plan.md` @ edbbf5f41; `reviews/restore-plan.md` @ 0c7610aa3). MEASURED (E1); "
          "VERIFIED (off and unchanged stacks); ARGUED (the no-rung class)",
    1999: E + " (`restore-short.md` @ 4b25d1d6e; `reviews/restore-short.md` and "
          "`reviews/restore-short-2.md` @ 4b25d1d6e). MEASURED (tiles, the planted record); ARGUED "
          "(the span threshold, eight cases; the cure's reach, the lane's section 9); the 2026-12-09 "
          "comparison the lane's, not re-checked",
    2000: E + ' (`p4b.md` @ 121e9313a; `reviews/p4b.md`, bar 6 and "The guard after rework" @ ac05c99cb; '
          "`reviews/screen-rest.md`, \"P4\" @ 4871f2353). VERIFIED (noise, bytes, the guard's rework); "
          "MEASURED (plant, moved members, guard plants); ARGUED (mechanism)",
    2001: E + " (`reviews/rework-c6-c1.md`, S1 @ 2212fef81; `expose-long.md` and `reviews/expose-long.md` "
          "@ b3d76ea8c). VERIFIED (code read); MEASURED (surveys, the pair, the old gate's re-render); "
          "DERIVED (equal time with rungs)",
    2002: E + " (`matched-fusion.md` @ 48fe6bc65; `reviews/matched-fusion.md`, both passes @ ce79cf662). "
          "MEASURED on a plant (VERIFIED by reproduction); P1 VERIFIED; round 3 not reviewed, not "
          "folded",
    2003: E + " (`rig-night4.md` @ 23deecfbc; `reviews/frame-blur.md`, sixth and tenth passes @ 4b25d1d6e; "
          "`night6-analysis.md` @ dbae2475b; `reviews/night6-analysis.md` @ 4c67b7eab; `README.md` "
          "(the 900 s settle, the session hold) @ f2069593c). MEASURED on one rig (the running smear "
          "re-measured from RAWs; the beetle's return from stored rows); the window's shape ARGUED "
          "from MEASURED; the settle ARGUED; a rig policy, not a product constant",
    2004: E + " (`night6-analysis.md` @ dbae2475b; `reviews/night6-analysis.md`, section 4 @ 4c67b7eab). "
          "MEASURED / ARGUED on one rig; rig day 7 (`rig-day7.md`) not reviewed, not folded",
    2005: E + " (`frame-blur.md` @ 1e5ce2ab6; `reviews/frame-blur.md`, first, tenth and twelfth passes @ "
          "4b25d1d6e; `README.md` (candidate 11; the owner's yes) @ f2069593c). MEASURED; the retake "
          "verdict ARGUED from MEASURED; rules 51 and 53 to 55 ARGUED from VERIFIED; the owner's "
          "acceptance UNVERIFIED as a record",
    2006: E + " (`finish-export.md` @ 23deecfbc; `reviews/finish-export.md` @ 23deecfbc). MEASURED / "
          "VERIFIED; the stop is the architect's decision recorded in `finish-export.md`",
    2007: E + " (`f4-proto.md`, `p2-hits.md`, `f3-focus.md` @ 23deecfbc; none reviewed). UNVERIFIED, not "
          "reviewed",
    2008: E + " (`restore-gear.md`, \"R11\" @ 23deecfbc; not reviewed). The owner's decision as recorded; "
          "figures UNVERIFIED, not reviewed",
    2009: E + ' (`relief.md` and `reviews/relief.md`, three rounds, and `integration.md`, "Candidate 15" @ '
          "d54de24be; `README.md` (the owner's words, from `briefs/relief.md`; \"Decided on "
          '2026-12-15", item 4) @ f2069593c; `reviews/screen-rest.md`, section 5 @ 4871f2353). '
          "VERIFIED (off); MEASURED (the trade); speed and memory partly the lane's; D3's owner "
          "decision UNVERIFIED as a record",
    2010: E + " (`d6-gainmap.md` @ 4b25d1d6e; `reviews/d6-gainmap.md`, four reads @ 4b25d1d6e; "
          "`reviews/screen-rest.md`, second pass @ 4871f2353; `d6-gainmap-timing.md` @ bf90e6bf6, not "
          "reviewed). MEASURED / VERIFIED; closed loop DERIVED; timing and desktop sizes UNVERIFIED, "
          "not reviewed",
    2011: E + " (`step-thin.md` and `reviews/step-thin.md`, final delta read @ 4b25d1d6e; "
          "`reviews/restore-short-2.md` @ 4b25d1d6e, sections 1 to 3). MEASURED (planes, glint tiles, "
          "the golden fit); DERIVED (plans, savings); ARGUED (the 20-width guard, visibility, the link "
          "to fact 1983)",
}


def unescaped_pipes(line):
    return len(re.findall(r"(?<!\\)\|", line))


def norm(s):
    s = re.sub(r"[*`\"]", "", s).lower()
    return re.sub(r"\s+", " ", s).strip()


def sections(lines):
    def find(prefix, start=0):
        return next(i for i, l in enumerate(lines) if i >= start and l.startswith(prefix))
    s4 = find("## 4. ")
    s5 = find("## 5. ", s4)
    s6 = find("## 6. ", s5)
    s10 = find("## 10. ", s6)
    return s4, s5, s6, s10


def checks(text):
    lines = text.split("\n")
    s4, s5, s6, s10 = sections(lines)
    numbers = [n for n, _, _ in NEW_FACTS]
    assert numbers == list(range(FIRST, FIRST + len(NEW_FACTS))), numbers
    assert set(SOURCES) == set(numbers), "a fact without a source, or a source without a fact"

    # Namespace collisions: facts are `| N |` rows (anywhere), disciplines are `N. ` items in section 5,
    # questions are `N. ` items in section 10. A new fact number must be free in all three, so that a
    # citation of it cannot resolve to an older item of another namespace.
    fact_rows = {int(m.group(1)) for l in lines for m in [re.match(r"^\| (\d+)[a-z]? \|", l)] if m}
    disc = {int(m.group(1)) for l in lines[s5:s6] for m in [re.match(r"^(\d+)\. ", l)] if m}
    ques = {int(m.group(1)) for l in lines[s10:] for m in [re.match(r"^(\d+)\. ", l)] if m}
    for n in numbers:
        assert n not in fact_rows, "fact %d already allocated" % n
        assert n not in disc, "discipline %d exists" % n
        assert n not in ques, "question %d exists" % n
    assert ANCHOR in fact_rows and max(fact_rows) == ANCHOR, (ANCHOR, max(fact_rows))
    print("collision check: facts %d-%d free (highest fact %d, discipline %d, question %d)"
          % (numbers[0], numbers[-1], max(fact_rows), max(disc), max(ques)))

    # Content before number: the first 70 characters of each proposed fact against all of section 4.
    body4 = norm("\n".join(lines[s4:s5]))
    for n, fact, _ in NEW_FACTS:
        head = norm(fact)[:70]
        hit = head in body4
        print("content check %d: %s  [%s]" % (n, "MATCH" if hit else "no match", head))
        assert not hit, "fact %d is already folded by content" % n

    # The anchor row is one line followed by the blank line that closes the table.
    idx = [i for i, l in enumerate(lines) if l.startswith("| %d |" % ANCHOR)]
    assert len(idx) == 1, idx
    assert s4 < idx[0] < s5
    assert lines[idx[0] + 1] == "", "fact %d is not the table's last row" % ANCHOR
    return lines, idx[0]


def build_rows():
    rows = []
    for n, fact, consequence in NEW_FACTS:
        row = "| %d | %s | %s | %s |" % (n, fact, consequence, SOURCES[n])
        assert "\n" not in row
        k = unescaped_pipes(row)
        assert k == 5, "fact %d: %d unescaped pipes" % (n, k)
        rows.append(row)
    return rows


def verify(text):
    """After the fold: the rows in SYNTHESIS are exactly the rows this script builds, in order, right
    after the anchor, and nothing else in section 4 carries their numbers."""
    lines = text.split("\n")
    rows = build_rows()
    at = [i for i, l in enumerate(lines) if l.startswith("| %d |" % ANCHOR)]
    assert len(at) == 1, at
    got = lines[at[0] + 1: at[0] + 1 + len(rows)]
    for want, have in zip(rows, got):
        assert want == have, "row differs from the script: %s" % have[:40]
    assert lines[at[0] + 1 + len(rows)] == "", "the table does not end after fact %d" % (FIRST + len(rows) - 1)
    for n, _, _ in NEW_FACTS:
        k = sum(1 for l in lines if l.startswith("| %d |" % n))
        assert k == 1, "fact %d appears %d times" % (n, k)
    print("verify: facts %d-%d in SYNTHESIS equal the script's rows" % (FIRST, FIRST + len(rows) - 1))


def main():
    check_only = "--check" in sys.argv[1:]
    with io.open(P, encoding="utf-8", newline="") as f:
        raw = f.read()
    if "--verify" in sys.argv[1:]:
        verify(raw.replace("\r\n", "\n"))
        return 0
    # The index stores LF; a Windows checkout with core.autocrlf writes CRLF. Work on LF and write the
    # file back with the line ending it was read with, so that no line is touched but the new ones.
    eol = "\r\n" if "\r\n" in raw else "\n"
    text = raw.replace("\r\n", "\n")
    assert "\r" not in text, "SYNTHESIS has mixed or bare CR line endings"
    assert text.endswith("\n") and not text.endswith("\n\n"), "SYNTHESIS final newline"
    lines, at = checks(text)
    rows = build_rows()
    print("rows built: %d, each with 5 unescaped pipes" % len(rows))
    if check_only:
        return 0
    new = lines[: at + 1] + rows + lines[at + 1:]
    out = "\n".join(new)
    assert out.endswith("\n") and not out.endswith("\n\n")
    with io.open(P, "w", encoding="utf-8", newline="") as f:
        f.write(out.replace("\n", eol))
    print("folded facts %d-%d after fact %d" % (FIRST, FIRST + len(rows) - 1, ANCHOR))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
