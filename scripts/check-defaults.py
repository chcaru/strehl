#!/usr/bin/env python3
"""Audit every runtime switch in the crates, and refuse to let a new one hide.

# Why this exists

On 2026-08-25 three separate lanes discovered, within two hours of each other,
that a measured and tested subsystem was not reachable in the product's default
path:

  * lateral-CA correction (`STREHL_FIX_CA`) was unset in `gallery.ps1`, in
    `render_all.ps1`, and in **every render the owner had ever seen**. Commit
    b914f31: "The algorithm was finished months ago; nothing turned it on."
  * the gear-aware optical profile (`profile_for_capture_env`, 283ccf4) was
    written, tested, and called by nothing.
  * the multi-band merge (d4b8644) removed the cut-out rim on both polarities
    and was "not wired into the CLI".

The owner's verdict on the resulting gallery was "horrible" and "entirely
unusable". He was looking at a binary running with its best measured machinery
switched off. None of those three defects was an algorithm defect, none was
visible in any test, and all three were invisible in the source unless you went
looking for the absence of a caller.

A prose note saying "remember to wire things up" would have rotted within a
week. This is a ratchet instead: every switch must be declared here with its
intended default, and an undeclared switch is a hard failure. A new feature
cannot be added behind a dark switch without this script noticing.

# What it does NOT do

It does not prove a switch is honoured. Static analysis cannot tell you that,
and this script does not pretend to: `STATUS_WIRED` below is a *declaration of
intent by a human*, cross-checked by hand against the call sites named in
`evidence`. The only instrument that can prove a switch reaches output pixels is
rendering the same stack two ways and diffing the result, and that belongs in a
verifier, not here.

So this script answers exactly one question — "is there a switch nobody has
thought about?" — and it answers it exhaustively.

# The summary contract

Every switch found is counted into exactly one outcome, and the outcomes sum to
the total found. A switch that was skipped must never be able to read as a
switch that passed. See the note in `main` for why that rule is written down.

Usage:  python scripts/check-defaults.py          (from the repo root)
Exit:   0 = every switch accounted for, no quality switch dark
        1 = an undeclared switch, or a quality switch defaulting off
"""

from __future__ import annotations

import re
import sys
from dataclasses import dataclass
from pathlib import Path

# --------------------------------------------------------------------------
# The declared registry.
#
# KIND:
#   "diagnostic" - writes a debug artifact or restricts the run for diagnosis.
#                  Default-off is CORRECT; these must never be on in a product
#                  render.
#   "quality"    - changes output pixels in a way that was measured to be
#                  better. Default-off is a DEFECT: it is the exact class of
#                  bug this script exists to catch.
#   "control"    - selects between arms for a controlled comparison, or is
#                  infrastructure (cache location, test gating). Default-off is
#                  correct, but the reason must be stated.
#
# BACKEND: which merge backend the switch actually reaches. This field exists
#          because the script reported two switches as dark defaults of the
#          shipping product when the shipping backend does not implement the
#          stages they control at all. `STREHL_PHOTOMETRIC` and
#          `STREHL_FIX_HALO` are ESTIMATOR-path stages; the default backend is
#          the PYRAMID, whose own run banner lists "photometric gain, clip
#          census, outlier rejection, halo correction, through-focus
#          statistics" under `not applied`. A switch that cannot run on the
#          default path is INAPPLICABLE there. That is a different fact from
#          "off", it has a different remedy, and conflating the two sent two
#          agents after a promotion that would have changed nothing.
#
#   "any"        - reaches pixels on whichever backend runs.
#   "pyramid"    - only on the default backend.
#   "estimator"  - only on `--merge estimator`. NOT dark when it is off on the
#                  default path; it is simply not there. Report it, count it,
#                  and do not call it a defect.
#
# DEFAULT: what the product does when the variable is unset, as a human read it
#          from the code cited in `evidence`. Not inferred by this script.
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Declared:
    kind: str
    default: str
    evidence: str
    note: str
    # How the value in `default` was established. This field exists because
    # this script failed exactly the way it was written to prevent.
    #
    # `STREHL_PHOTOMETRIC` was declared here with `default="auto"`. The code
    # resolves it to `Off` (`merge_cmd.rs:1965`, `_ => Ok(PhotometricMode::Off)`).
    # The declaration was a guess, and its own `note` said so -- it read
    # "Verify the resolved default is genuinely 'auto' and not None-means-off."
    # Nobody verified it, and because the script TRUSTS the declaration, the
    # switch was classified "quality, reachable" and never counted as dark. It
    # was in fact off, and an independent verifier later priced it at +1415 DN
    # of recovered background on the owner's worst artifact.
    #
    # A registry of human-entered values is a checklist, not a ratchet. So the
    # provenance is now first-class and unverified is the default:
    #
    #   "measured" - the binary was run with the switch unset and with each
    #                value, and the outputs compared. This is the only level
    #                that actually proves a default.
    #   "code"     - a human read the resolving expression at the cited line.
    #                Good, but it is still a reading.
    #   "assumed"  - nobody has checked. For a `quality` switch this is a
    #                hard failure: you may not claim a quality default you
    #                have not looked at.
    verified: str = "assumed"
    # Which backend the switch reaches. See the BACKEND note above. Defaults to
    # "any" so an unclassified switch is still audited on the default path --
    # the permissive value has to be the one that gets CHECKED, or forgetting
    # the field would silently excuse a switch.
    backend: str = "any"


REGISTRY: dict[str, Declared] = {
    "STREHL_AXIAL_CA": Declared(
        kind="control",
        default="off (red and blue are gathered at green's elected frame, as before)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/axial-colour.rs mode(): unset, empty, `0` or `off` -> "
            "Mode::Off and install_if_requested returns None, so apply() is a "
            "no-op; `on` measures per-channel focus offsets and reads the "
            "coarse part of red and blue from the frames where they focus, "
            "registered to the borrowing frame on green; `unregistered` skips "
            "the registration and `placebo` reverses the offsets (control "
            "arms); anything else is an error. The estimator refuses it."
        ),
        note=(
            "Opt-in until measured on more than one A7CR subject; see "
            "experiments/a7cr-full-potential-2026-11-14/results.md."
        ),
    ),
    "STREHL_FUSION": Declared(
        kind="control",
        default="off (the shipping per-coefficient election)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/depth-guide.rs requested_mode(): unset, empty, `0`, "
            "`off` or `election` -> false and install_if_requested returns None, "
            "so no guide is set and BandMerge folds exactly as before; `depth` "
            "measures per-band focus planes and coherent widths and weights "
            "every frame by its transfer (pyramid-depth-guide.rs); "
            "`calibrated` (2026-11-17, merge_cmd/fusion-calibrated.rs) folds the "
            "election, then the fusion, and writes the fusion's bands up to "
            "16 plane px brought to the election's amplitude over the "
            "election's coarse remainder; `prior` (specular-subject plan GS2, "
            "2026-12-04) measures the same depth map and multiplies the "
            "election's own weights by exp(-j^2 / 2 a^2), a the level's width "
            "capped at 6 frames, keeping the ensemble gate; `surface` (GS1, "
            "2026-12-05, merge_cmd/surface-depth.rs) is the prior on a depth map "
            "from capped contrast energy with an uncertainty and a ground label, "
            "exp(-j^2 / 2 (a^2 + u^2)); anything else is an "
            "error. Refused with the GPU fold, temporal energy, hard-max "
            "selection and the estimator."
        ),
        note=(
            "Opt-in: on the A7CR scarab it reads 0.53x the default's "
            "fine-band noise but 0.78x its finest detail; worthwhile with "
            "restoration, which is not ported yet. See "
            "experiments/a7cr-full-potential-2026-11-14/results.md."
        ),
    ),
    "STREHL_PIXEL_SHIFT_OFFSETS": Declared(
        kind="quality",
        default="windows-first (every four-shot group measured from its own windows first); `witness` is off",
        verified="code",
        backend="pyramid",
        evidence=(
            "pixel-shift-offsets.rs OffsetsMode::parse()/from_env(): unset, empty or `windows-first` -> "
            "WindowsFirst; `witness` -> Witness (the witness alone, the default before lane gate-windows' "
            "flip); `windows` -> Windows (the witness, its own windows where it failed); anything else "
            "refused. Only a render that assembles four-shot groups (STREHL_PIXEL_SHIFT=remosaic) reads it "
            "(pixel_shift_cmd::windows_first_in_force for the member-1 plan, the kept refinement and the "
            "preview's measurement). MEASURED on the parent of the flip with the value set: `witness` gives "
            "the candidate's masters (product 8a3fde3a, butterfly 3b5c42fe, scarab 7b7dcaf4, B7 with a "
            "seeded store a13e6baf), `windows-first` round 5's on eight stacks, GPU and CPU fold, cold and "
            "warm cache (experiments/frontier-impl-2026-12-10/gate-windows.md, fifth review)."
        ),
        note=(
            "Lane gate-windows: the gate judges each group at its own windows' positions, so fewer groups "
            "are refused and rebuilt; the restoration plans from member 1. On by default since the owner's yes of 2026-12-12."
        ),
    ),
    "STREHL_PIXEL_SHIFT_RESIDUAL": Declared(
        kind="quality",
        default="compensate (members' measured residual corrected; gate on what is left)",
        verified="measured",
        backend="pyramid",
        evidence=(
            "pixel-shift-cmd.rs ResidualMode::from_env(): unset, empty or "
            "`compensate` -> Compensate; `off` restores the integer-offset "
            "assembly and the raw-witness gate; `negate` is the placebo. "
            "MEASURED (2026-11-16): an unset render under "
            "STREHL_PIXEL_SHIFT=remosaic is byte-identical to an explicit "
            "`compensate` one (A7CR scarab, odd half); only read when "
            "pixel-shift assembly is on."
        ),
        note=(
            "Rescues the groups the 0.2-photosite raw gate demoted for "
            "member motion: 1.43x fine-detail SNR on the A7CR scarab."
        ),
    ),
    "STREHL_GROUP_CHECK_GAIN": Declared(
        kind="quality",
        default="on (each member of a four-shot group fitted with a gain term; `off` or `0` is the fit of before)",
        verified="code",
        backend="pyramid",
        evidence=(
            "pixel-shift-cmd.rs group_check_gain_from(): unset or empty -> GROUP_CHECK_GAIN_DEFAULT (on, candidate 20); "
            "`off` or `0` -> off; `on` or `1` -> on; "
            "any other value is an error where the group journal is opened (a render's and `follow`'s start) "
            "and in `strehl pixel-shift`, else off. On: each member is fitted with a gain from the fit's own "
            "sums (pixel_shift::gain_normal) in the group check on the CPU and the device and in the windows' "
            "start; a member whose light lies outside 1/1.15 to 1.15 of member 1's is refused, retake true, "
            "'members differ in light'; measurements are journaled at their own version. Off byte-identical "
            "(lane qf-gate; review qf-review-gate; candidate 20's integration)."
        ),
        note=(
            "Lane qf-gate (quality fixes of 2026-12-18, Q13): a change of light of a few per cent between a "
            "group's members no longer reads as offsets unmeasurable. On by default since candidate 20, after its "
            "review and rule 51 timings (integration.md section 11): no measurable cost on either fold."
        ),
    ),
    "STREHL_CARRY_RGB": Declared(
        kind="control",
        default="on under pixel-shift assembly (STREHL_PIXEL_SHIFT=remosaic), off otherwise",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/colour-carry.rs setting(): `0` or `off` -> off; unset or "
            "empty -> on only when pixel_shift_cmd::assembly_requested() and no "
            "blocker (not --demosaic, axial colour, region repair, "
            "STREHL_RESTORE, temporal energy, GPU fold) applies, else "
            "band_planes() stays 4 and the gather carries nothing; `on` folds "
            "12 planes and writes full-resolution RGB. MEASURED 2026-11-16: a "
            "single-shot scarab render is byte-identical to the build before "
            "the default changed; a pixel-shift render with nothing set equals "
            "an explicit on+restore one byte for byte. With it on, "
            "the native-site channels are bit-identical to the plain render "
            "(A7CR scarab four-shot, 60,217,344 samples, 2026-11-15)."
        ),
        note="On by default for pixel-shift stacks (owner decision 2026-11-16); still to be measured on a second subject.",
    ),
    "STREHL_CA_COMPONENTS": Declared(
        kind="control",
        default="off (one lateral-colour scale per channel, the profile's)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/colour-components.rs mode(): unset, empty, `0` or `off` "
            "-> Mode::Off and split_for() returns None, so the banded gather "
            "builds its sites from the profile exactly as before (site_profile "
            "= ca, no share); `on` gathers four-shot groups' red and blue less "
            "the profile's green-band share at the own bands' scales and adds "
            "the share back at green's coordinates; `placebo` reverses the "
            "share. Only groups with measured channels are touched."
        ),
        note=(
            "Opt-in (proposal item 8, 2026-11-16): shares and own-band scales "
            "from one A7CR subject under one light."
        ),
    ),
    "STREHL_SELF_FLAT": Declared(
        kind="control",
        default="off (no response-pattern correction)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/self-flat.rs mode(): unset, empty, `0` or `off` -> "
            "Mode::Off and install_if_requested returns None, so map_for() "
            "returns None, WarpScratch::flat stays None and the banded gather "
            "reads every sample by the unchanged expression; `on` builds "
            "cross-fitted response maps from every raw frame before the fold "
            "and divides each sample by its photosite's map at the gather; "
            "`placebo` applies the map rolled by (5, 3) photosites."
        ),
        note=(
            "Opt-in (proposal item 1, 2026-11-16): one pass over every raw "
            "frame before the fold."
        ),
    ),
    "STREHL_REFINE_FRAMES": Declared(
        kind="control",
        default="off (the alignment's placements are gathered as solved)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/frame-refine.rs mode(): unset, empty, `0` or `off` -> "
            "Mode::Off, install_if_requested returns None, CORRECTION stays "
            "None and adjust() returns the placement unchanged; `on` gathers "
            "every frame once, measures each against the frames 2-4 planes "
            "before it, fits one rate of scale and translation per plane and "
            "composes rate x (frame - anchor) into each placement; `placebo` "
            "reverses it."
        ),
        note=(
            "Opt-in (proposal item 10, 2026-11-17). MEASURED harmful on the scarab "
            "run: under fusion green fine signal 0.814 to 0.783 of the election's, "
            "signal-to-noise down in every channel (experiments/a7cr-fourshot-impl-"
            "2026-11-17/results.md). Keep off."
        ),
    ),
    "STREHL_REFINE_FRAMES_DUMP": Declared(
        kind="control",
        default="unset (nothing is written)",
        verified="code",
        backend="pyramid",
        evidence="merge_cmd/frame-refine.rs: when set under STREHL_REFINE_FRAMES, writes the measured frame pairs as JSON; changes no render.",
        note="Experiment hook for inspecting the frame refinement's measurement.",
    ),
    "STREHL_OPTICAL_RESTORE_GATHER": Declared(
        kind="control",
        default="off (the restoration's model omits the gather kernel)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs gather_in_model(): unset, empty, `0` "
            "or `off` -> false, ChannelModel::gather is None and system_mtf() "
            "and the cutoff fits read exactly as before; `on` multiplies the "
            "system transfer by the phase-averaged Catmull-Rom response per "
            "axis and divides the reference spectra by its power before the "
            "cutoff fit. Read only when the optical restoration runs."
        ),
        note="Opt-in (proposal item 5, 2026-11-16): raises restored fine detail and its grain together.",
    ),
    "STREHL_CHROMA_FILTER": Declared(
        kind="control",
        default="smooth (colour differences smoothed at 1 px)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs chroma_measured(): unset, empty or "
            "`smooth` -> false, restore() returns false and the write calls "
            "colour_carry::smooth_chroma as before; `measured` filters each "
            "colour difference with a Wiener filter designed from the restored "
            "halves' spectra inside the restoration and skips the smoothing "
            "(falls back to it when the restoration does not run)."
        ),
        note="Opt-in (proposal item 3, 2026-11-16); wants STREHL_CA_COMPONENTS=on first.",
    ),
    "STREHL_OPTICAL_RESTORE": Declared(
        kind="control",
        default="on under pixel-shift assembly with colour carry, off otherwise",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs setting(): `0` or `off` -> off; unset "
            "or empty -> on only under pixel-shift assembly with the colour carry "
            "active and no blocker, and then a stack it cannot measure is "
            "written unrestored with a warning (MEASURED: one-frame and "
            "out-of-focus-range renders completed); off, no half-stack "
            "accumulator is created, the depth measurement is skipped unless "
            "STREHL_FUSION=depth, and the write takes the shipping branch."
        ),
        note="Default for pixel-shift stacks (owner decision 2026-11-16; second subject pending). Explicitly on, it refuses a stack whose diffraction cutoff it cannot measure.",
    ),
    "STREHL_DETAIL": Declared(
        kind="control",
        default="safe (noise budget 1.7 x the unrestored in 0.30-0.50 cycles/px)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs Detail::from_env(): unset or `safe` "
            "-> budget 1.7, `crisp` -> 3.3, a number in 1.0-6.0 -> that budget, "
            "`natural` -> the fixed 0.70 px target with no budget; restore() "
            "takes core::choose_sigma on green unless "
            "STREHL_OPTICAL_RESTORE_SIGMA gives the target. Published by "
            "`stack --detail`; read only when the optical restoration runs."
        ),
        note="Plan D2 (2026-11-24): the owner's Detail control, safe by default (owner decision).",
    ),
    "STREHL_SUBJECT": Declared(
        kind="control",
        default="unset (the capture manifest's plan.subject, if any)",
        verified="code",
        backend="pyramid",
        evidence=(
            "image_out/tone-subject.rs activate(): unset -> manifest.json "
            "plan.subject; a JSON file -> its rings; `off` -> none. With no "
            "subject, place() returns the frame tone unchanged and the write "
            "is byte-identical. Published by `stack --subject`."
        ),
        note="Plan S4/X6 (2026-11-24): white from the subject's diffuse level with a highlight shoulder.",
    ),
    "STREHL_COLOUR_LIMIT": Declared(
        kind="control",
        default="unset (the edge of pure colour is measured on the whole picture)",
        verified="code",
        evidence=(
            "crates/strehl-edit/src/gamut-limit.rs given(): unset or empty -> "
            "Given::default(), so gamut.rs measures and prints nothing. `say` "
            "prints each measured edge; `srgb=<eight hex digits>` uses one. "
            "Anything else ends the program. Unset, TIFF and JPEG of two "
            "masters have the bytes of the program before the change (MEASURED)."
        ),
        note=(
            "Agent toolbox, step P1 (2026-12-24): scripts/bench develops one "
            "place with an agent's own code and has no whole picture to measure "
            "the edge on. Record: experiments/agent-toolbox-build/p1/."
        ),
    ),
    "STREHL_TONE_BODY": Declared(
        kind="control",
        default="off (white on the subject's diffuse top, as STREHL_SUBJECT places it)",
        verified="code",
        backend="pyramid",
        evidence=(
            "image_out/tone-subject.rs body_mode_from_env(): unset, empty or "
            "`off` -> BodyMode::Off; `on` -> Global; anything else is an "
            "error. Off, measure_with() does not compute the body, place() "
            "returns placed_tone() as before with Tone.body None, and "
            "develop_pixel() skips the curve: the write is byte-identical "
            "(MEASURED on the 2026-11-26 dragonfly, "
            "experiments/q47-body-tone-2026-11-28/). Needs a subject; without "
            "one it does nothing."
        ),
        note=(
            "Survey Q47 (2026-11-28): when the subject's body (median brightest "
            "colour of the kept samples) lies 5 or more stops under the diffuse "
            "top, place it at 0.0531 and compress the range above with one "
            "global curve so the top still lands at 0.85. Off because the look "
            "is the owner's decision and not yet seen; the desktop's view of "
            "the master keeps the subject tone (the baseline cannot carry the "
            "curve). Record: experiments/q47-body-tone-2026-11-28/."
        ),
    ),
    "STREHL_GROUP_JOURNAL": Declared(
        kind="control",
        default="on (pixel-shift group measurements are kept in cache_root()/groups/)",
        verified="code",
        backend="pyramid",
        evidence=(
            "pixel-shift-cmd.rs journal_enabled()/GroupJournal: unset, empty, "
            "`on` or `1` -> each group's measurement is read from, or appended "
            "to, a per-folder journal beside the warp maps, keyed by the code "
            "version, the four archives' SHA-256 and the noise model, every "
            "float stored as exact bits; `off` or `0` measures every group in "
            "every process. The measurement is the same either way, so the "
            "output is byte-identical."
        ),
        note="Performance plan stage P2 (2026-11-18).",
    ),
    "STREHL_EDGE_JOURNAL": Declared(
        kind="control",
        default="on (alignment edges are kept in cache_root()/edges/)",
        verified="code",
        backend="pyramid",
        evidence=(
            "align-edge-journal.rs enabled()/EdgeJournal: unset, empty, `on` or "
            "`1` -> a solve reads each ladder pair from, or appends it to, a "
            "per-folder journal keyed by both archives' SHA-256 and the "
            "estimator's version and configuration, every float stored as exact "
            "bits (refusals too), and decodes only the frames an unjournalled "
            "pair needs; `off` or `0` measures every pair. The edges are the "
            "same either way, so the warp map and output are byte-identical."
        ),
        note="Round-2 performance plan stage Q12 (2026-11-18).",
    ),
    "STREHL_REFERENCE_CAPTURE": Declared(
        kind="control",
        default="on (the optical restoration's reference crops are captured during a GPU fold)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs capture_enabled(): unset, empty, `on` or "
            "`1` -> the lateral-colour preview measures depth on the device, "
            "predicts the restoration's candidate tiles and their focus, and the "
            "main GPU fold copies those tiles' windows of its gathered planes "
            "(fold.wgsl `crop`) for the frames within 3 of each prediction; the "
            "plan takes captured crops and gathers only the rest again. `off` or "
            "`0` gathers every planned frame after the fold. The crops are the "
            "fold's own planes, so the output is byte-identical "
            "(STREHL_CAPTURE_CHECK)."
        ),
        note="Round-2 performance plan stage Q18 (2026-11-18).",
    ),
    "STREHL_REFERENCE_PREDICT": Declared(
        kind="control",
        default="cool (the preview predicts the tiles the restoration keeps)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs predict_cool() (PREDICT_ENV): unset, "
            "empty or `cool` -> predict() takes every tile at the preview's "
            "filled focus, ranked by confident cells, keep_cool_predictions() "
            "drops those near clipping in the preview's merged planes and keeps "
            "at most MAX_PREDICTED (250), and capture_windows() captures 3 "
            "frames before to 6 after; `confident` -> the confident tiles within "
            "3 frames, as before; anything else is an error (capture_enabled()). "
            "It decides only whether a crop is captured during the fold or "
            "gathered after it, from the same samples, so the output is "
            "byte-identical (STREHL_CAPTURE_CHECK). MEASURED 2026-12-07: both "
            "values write the same master and photograph on the butterfly f/8 "
            "and the green scarab, GPU fold."
        ),
        note="Perf lane, software round 2026-12-07 (experiments/software-round-2026-12-07/perf.md).",
    ),
    "STREHL_CAPTURE_CHECK": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs observe(): `1` captures as usual but "
            "uses no captured crop, gathers every planned frame after the fold, "
            "and fails the render unless each captured crop it would have used "
            "equals the gathered one bit for bit; output unchanged."
        ),
        note="Round-2 performance plan stage Q18 (2026-11-18).",
    ),
    "STREHL_FOLLOW_ALIGN_MB": Declared(
        kind="control",
        default="10240 (strehl follow measures alignment pairs as planes arrive)",
        verified="code",
        backend="pyramid",
        evidence=(
            "align_cmd.rs LiveLadder::open: the memory `strehl follow` may hold "
            "for its window of alignment planes; the window is the largest span "
            "(128 planes) unless the budget holds fewer. `0` measures no pairs "
            "during the capture, leaving them to the render. Affects only when "
            "pairs are measured, never their values."
        ),
        note="Round-2 performance plan stage Q12 (2026-11-18).",
    ),
    "STREHL_FOLLOW_SMEAR": Declared(
        kind="control",
        default="auto (the smear report on: `strehl follow` measures every four-shot group; the line is given from 16 judged planes)",
        verified="code",
        backend="any",
        evidence=(
            "follow-smear.rs parse()/switch()/mode_or_warn(): unset, empty or `auto` -> Mode::Auto (the report "
            "from MIN_PLANES = 16 judged planes); `on` -> Mode::On (also 8 to 15 planes, one flagged frame in four); "
            "`off` -> Mode::Off (nothing measured, recorded, read or said: the behaviour before 2026-12-14); "
            "anything else -> a warning, then Off. follow-cmd.rs run() measures only when not Off; "
            "follow-smear.rs recorded_words() returns before any read when Off (merge_cmd prints the `moved` line); "
            "strehl-ui capture-checks.rs render_env() tells a render the desktop's mode explicitly. Report only: "
            "no retake, no frame left out, no pixel changed (lane frame-blur, rounds 5 to 15)."
        ),
        note="Lane frame-blur round 15: on by default from 16 planes after the review of rig night 5.",
    ),
    "STREHL_HOLD_CLOSE": Declared(
        kind="control",
        default="on (a clean desktop close gives its kept or standing holds back, then tells the host; `off` is the close before)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-ui capture-client.rs hold_close_off(): only `off` (trimmed, any case) turns it off; unset or any "
            "other value is on. Read when a close begins (the window's or headless `shutdown`); off, the close ends the process "
            "as before and the watchdog helper releases the hold. On, hold-desktop.rs Agent::begin_close() gives back "
            "only holds the host shows standing for this desktop, then close_state() tells the host "
            "hold_release_now; a failed release is never told. Desktop only: the host binary is unchanged (the Pi "
            "cross-build equals candidate 16's ed5946aafd4a). No saved state."
        ),
        note="Lane hold-close (reviewed, impl/review-hold-close 861d6bc43), candidate 17: on by default as a bug fix.",
    ),
    "STREHL_CAP_WORDS": Declared(
        kind="control",
        default="on (the plan view times a hold's cap by the plan's own estimate and says when and during which plane it is released; at the cap the hold's line says its cap released it and from which plane; `off` is the host's cap line and \"Heating released\" as before)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-ui capture-hold-cap.rs cap_words_off()/cap_words_on(): only `off` (trimmed, any case) turns it "
            "off. On, capture-holds.rs View::plan_cap_words() uses plan_cap_lines(): stack_times() lays out "
            "stack_seconds_at()'s parts plane by plane (plus the camera's warm-up wait and the sentinel visits, as "
            "seconds_to_end does), cap_fall() finds the plane under way at the cap (a kept or standing hold: its "
            "until_unix_ms; a fresh one: max_minutes from its hold-on, its settle inside; \"about plane N\"); a "
            "standing hold is offered release-now only when a fresh one would last the plan, else split the "
            "stack or a longer limit named where it is set; no estimate, the host's line. held_words() gives "
            "capped_line() for a row ended `cap`, the plane from Snapshot.cap_marks (capture-client.rs "
            "read_cap_marks(): the run's journal, hold_marked reason cap, only its new whole lines, read only "
            "while a row ended `cap` stands and its mark is not yet found, cap_marks_complete()). run-events.rs: "
            "the report's summary gives the cap mark's plain reason. Off, every path is main's. Words only: no "
            "host request, hold state or saved state changes."
        ),
        note="Lane cap-words (2026-12-17, rig day 10 step 7): on by default as a bug fix.",
    ),
    "STREHL_SWEEP_EXTEND": Declared(
        kind="control",
        default="on (the calibration's sweep grows its window where the subject runs off an end and stops at the lens's end; `off` is the window moved once as before)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-ui capture-sweep.rs extend_off()/extend_on(): only `off` (trimmed, any case) turns it off. "
            "Read once when a pass starts (capture-workspace.rs start_pass -> Pass.extend). On, poll_pass reads "
            "every sweep of one place together (sweep::union) and next_extending() adds a window beside it, at "
            "most MAX_EXTENSIONS = 3, on the side the subject runs off unless that side is the lens's known end "
            "(lens_travel), which is named (Facts.lens_cut, snapshot `lens_cut`), surveyed to and offered as the "
            "limit (plan.rs lens_end_line). Off, the code path before is unchanged. Desktop only; no saved state."
        ),
        note="Lane closeup-cal (2026-12-17): on by default as a bug fix (rig night 9's close-up calibration).",
    ),
    "STREHL_PLAN_BYTES": Declared(
        kind="control",
        default="on (the plan's expected size counts every RAW, highlight groups too, each at what the newest size sample of the camera at the plan's ISO stored for its exposure; `off` is the base groups' RAWs at the run's mean as before)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-ui capture-client.rs plan_bytes_off()/plan_bytes_on(): only `off` turns it off. On, a thread "
            "of its own (start_stored_reader) reads the registry every 5 s; size_sample() takes a finished capture "
            "stack (manifest capture_kind `plan`, result.json, at least SAMPLE_MIN_RAWS = 8 RAWs at one ISO) and "
            "pairs its receipts with its journal (stored_by_shutter); Snapshot.samples / `size_samples`. "
            "capture-plan.rs expected_stack_bytes() prices stack_raws() from the sample at the plan's ISO by "
            "sample_at_stops() (an unstored exposure x UNSTORED_MARGIN 1.05), held under host_bound(); no sample, "
            "no figure. Used by step_row (the step table and the strip's summary) and the review card. Off, those "
            "read as before, on the client thread, and no journal is read. The host's admission (`needs up to`) is "
            "unchanged. Desktop only; no saved state."
        ),
        note="Lane closeup-cal (2026-12-17): on by default as a bug fix (night 9's estimate 38.6 GB against 29.8 stored); round 3 after rig day 10 (an ISO 800 stack priced ISO 100 plans; the worst case stood in).",
    ),
    "STREHL_REQUEST_QUEUE": Declared(
        kind="control",
        default="on (a control request made while another is pending waits in line and is sent after it; `off` is one request at a time and the second refused, as before)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-ui capture-outbox.rs off()/on(): only `off` (trimmed, any case) turns it off; read at each "
            "send, at the client thread's start and by the pass. On, capture-client.rs Connection::send_in_order "
            "puts every request in Snapshot.outbox (at most MAX_WAITING = 16; Stop, Pause and releases ahead of "
            "ordinary requests, a Stop taking the waiting ordinary ones; the same request twice in a row kept "
            "once), the client thread takes them in order (take_waiting; a request that waited keeps its own "
            "revisions unless the only change since was this desktop's own request; one older than MAX_AGE = 30 s "
            "is not sent), each answer is kept by id (Snapshot::outcome) and the log gets a timed line for each "
            "request and each hold request and answer. capture-pass-requests.rs: the pass follows its hold "
            "request and its moves (refused or not sent: the pass ends at once with the reason; a hold request "
            "the host refused: the pass stops unless every enabled hold says continue) and its waiting requests "
            "are dropped when it ends. Off, the code paths before are unchanged and no log lines are written. "
            "Desktop only; no saved state."
        ),
        note="Lane no-drop (2026-12-17): on by default as a bug fix (the review's fourth pass: the calibration's first lens move was lost behind its hold request on every build).",
    ),
    "STREHL_HOLD_LEAVING": Declared(
        kind="control",
        default="on (a clean close ends with one hold heartbeat that lists no holds, so the host sends the next hold request to the desktop opened after it; `off` posts nothing more at a close, as before)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-ui capture-hold-link.rs leaving_off()/leaving_on(): only `off` (trimmed, any case) turns it off; "
            "read once when the capture client starts. On, HoldLink wraps the holds agent's poster, keeps this "
            "desktop's hold id and last state from its own `hold_desktop` heartbeats, and begin_leaving() posts "
            "`hold_desktop {names: [], desktop: <id>}` on a thread of its own; the agent's later heartbeats are not "
            "posted (REVOKE_AFTER = 10 s, then they are again). app-editing.rs leave_pending(): only at the close's "
            "last check, after the hold-close give-back has confirmed or given up; the close waits for it at most "
            "LEAVE_WAIT = 3 s; a second close closes at once. The host (hold.rs desktop_for) then picks only a "
            "desktop that lists the hold. Off, nothing is posted at a close. A killed or crashed desktop sends "
            "nothing. Desktop only; no saved state."
        ),
        note="Lane no-drop (2026-12-17, second commit): on by default as a bug fix (rig day 10's A3a: a desktop closed and opened again within 15 s had its pass's hold request sent to the closed one, failing after 41 s).",
    ),
    "STREHL_CAPTURE_CHECKS": Declared(
        kind="control",
        default="unset (no library copy; the desktop names its capture-checks.json to a render when the smear switch is not off)",
        verified="code",
        backend="any",
        evidence=(
            "follow-smear.rs LIBRARY_ENV and recorded_words(): a JSON file of stored smear records keyed by "
            "capture folder name, read only when the engine cache holds no standing record and the switch is not "
            "off; strehl-ui capture-checks.rs render_env() sets it. Never written by the engine."
        ),
        note="Lane frame-blur round 10: the verdict kept with the capture in the library.",
    ),
    "STREHL_FOLLOW_RETAKE_PLANES": Declared(
        kind="diagnostic",
        default="unset (no plane is forced)",
        verified="code",
        backend="pyramid",
        evidence=(
            "follow-cmd.rs forced_retakes(): a comma list of plane numbers whose "
            "first checked group `strehl follow` reports as needing a retake, so "
            "error correction's in-place retake can be exercised on the rig. "
            "Only the follow journal (and the camera host reading it) sees it; "
            "the stack judges every group itself. The desktop strips STREHL_* "
            "from the checker, so it never applies there."
        ),
        note="Error correction during capture (2026-11-19).",
    ),
    "STREHL_ARCHIVE_FORMAT": Declared(
        kind="diagnostic",
        default="unset (format 2 for plain-CFA RAWs)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-raw-codec archive.rs default_format(): `1` makes the receiver "
            "and `strehl-raw-archive pack` write archive format 1 instead of 2. "
            "Readers accept both formats whatever it says; renders of either "
            "format are byte-identical (scarab reference renders, 2026-11-19)."
        ),
        note="Archive format 2, plan stage Q19 (2026-11-19).",
    ),
    "STREHL_DEPTH_PASS": Declared(
        kind="control",
        default="fused (the restoration's depth map is measured during the fold where eligible)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/depth-guide.rs prepass_forced()/begin_tap(): unset, empty "
            "or `fused` -> the band energies come from the fold's own luma and "
            "the reference tiles' frames are prepared again after the fold, "
            "when restoration is on, fusion off, STREHL_FRAME_PARITY unset and "
            "no defect plan or temporal energy; otherwise, or with `prepass`, "
            "the separate pre-pass runs as before. Both routes give "
            "byte-identical output."
        ),
        note="Performance plan stage P3 (2026-11-18); `prepass` is the comparison route.",
    ),
    "STREHL_DEPTH_MAP": Declared(
        kind="control",
        default="off (nothing is written)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/depth-guide.rs map_requested()/write_map(): `on` keeps "
            "the depth map finish_tap() measured for the optical restoration and "
            "writes it beside the output (<stem>.depth.tif, two float pages, and "
            "<stem>.depth.json); nothing in the render reads it, so the output "
            "pixels are unchanged. Only renders that measure depth during the "
            "fold (restoration on, fusion off) have one."
        ),
        note="Survey item O1 (2026-11-28): the depth map as an output.",
    ),
    "STREHL_PLACEMENT_CHECK": Declared(
        kind="control",
        default="off (nothing is measured or written)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/placement-check.rs parse_mode()/run_if_requested(): "
            "unset, empty, `0` or `off` -> Mode::Off and an immediate return "
            "(refusing a stray STREHL_PLACEMENT_CHECK_PLANT); `on` gathers every "
            "frame again through the render's map after the finish and registers "
            "its in-focus tiles against the merged planes, writing "
            "<stem>.placement.json; `self` is the null (the frame against itself). "
            "It reads the planes and writes only its report, so the output "
            "pixels are unchanged. Not run for a lateral-colour preview."
        ),
        note=(
            "Survey item Q6 (2026-11-28): an instrument, default off. Reachable by "
            "default only after rule 51's timings. "
            "Record: experiments/q6-placement-2026-11-28/README.md."
        ),
    ),
    "STREHL_PLACEMENT_CHECK_PLANT": Declared(
        kind="control",
        default="unset (no plant)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/placement-check.rs parse_plants()/planted_map(): "
            "`frame:dx:dy[,...]` moves those frames' content in the check's own "
            "gather only; the render's map and pixels are untouched. Refused "
            "unless STREHL_PLACEMENT_CHECK is on."
        ),
        note="Control for survey item Q6: a known shift the check must read back.",
    ),
    "STREHL_DEMOTED_MEMBERS": Declared(
        kind="control",
        default="off (a demoted four-shot group is folded as its member 1 alone)",
        verified="code",
        backend="pyramid",
        evidence=(
            "demoted-members.rs Mode::parse()/from_env(): unset, empty, `0` or "
            "`off` -> Mode::Off, and StackGroups::prepare_with keeps no members "
            "and fold_demoted() returns at once; `fold` decodes a demoted group's "
            "members and combines them into member 1's mosaic at their measured "
            "offsets plus residuals, noise-gated against member 1; `negate` is "
            "the placebo (residuals reversed). Only read under "
            "STREHL_PIXEL_SHIFT=remosaic or remosaic-ungated; the member1 arm "
            "ignores it."
        ),
        note=(
            "Survey item Q26, first step (2026-11-28): a demoted group keeps its "
            "light. Reachable by default only after rule 51's timings and a "
            "second subject. Record: experiments/q26-demoted-members-2026-11-28/."
        ),
    ),
    "STREHL_DEMOTED_NOISE": Declared(
        kind="control",
        default="off (every frame of the fold gated against the stack's one model)",
        verified="code",
        backend="pyramid",
        evidence=(
            "demoted-noise.rs Mode::parse()/from_env(): unset, empty, `0` or `off` "
            "-> Mode::Off, and frame_model() returns None, so prepare_frame_into() "
            "and gpu_finish() use the stack's model unchanged; `model` scales each "
            "frame's model (NoiseModel::with_variance_scale) to its own noise "
            "(assembled four-shot planes 0.5, single exposures 1, demoted planes "
            "with folded members 1 / samples per site); `relative` the same ratios "
            "with assembled planes at 1; `placebo:I,J,...` scales only the listed "
            "frames by 2. Changes nothing unless STREHL_PIXEL_SHIFT assembles."
        ),
        note=(
            "Survey item Q26 follow-up (2026-11-28): single-exposure planes of a "
            "four-shot stack win plain ground under one model. Default off until "
            "rule 51's timings, a second subject and the owner's decision. Record: "
            "experiments/q26-demoted-noise-2026-11-28/."
        ),
    ),
    "STREHL_GUIDE_TONE": Declared(
        kind="control",
        default="off (the merged planes are written as the fold collapsed them)",
        verified="code",
        backend="pyramid",
        evidence=(
            "guide-tone.rs parse()/mode(): unset, empty, `0` or `off` -> Mode::Off; "
            "merge_cmd.rs run_pyramid_prepared_with_sensor calls "
            "guide_tone::apply_if_requested only when mode() != Mode::Off, so off "
            "reads no guide frame and touches no plane. `on`, `before`, `after` "
            "take bands STREHL_GUIDE_TONE_LEVEL and coarser and the base from the "
            "stack's guide frames; `shift:DX,DY` and `far` are placebos."
        ),
        note=(
            "Survey item N4 (2026-11-29): low-frequency truth from stopped-down "
            "guide frames. Default off pending the owner's look and rule 51's "
            "timings. Record: experiments/n4-guide-tone-2026-11-29/."
        ),
    ),
    "STREHL_GUIDE_TONE_LEVEL": Declared(
        kind="control",
        default="4 (guide-tone.rs DEFAULT_LEVEL; only read when STREHL_GUIDE_TONE is on)",
        verified="code",
        backend="pyramid",
        evidence="guide-tone.rs level_from(): unset or empty -> DEFAULT_LEVEL; 1..=7 accepted, anything else refused.",
        note="Survey item N4: the finest band taken from the guide reference.",
    ),
    "STREHL_GUIDE_TONE_SOURCE": Declared(
        kind="control",
        default="<stack>/guide/guide.json (guide-tone.rs discover(); only read when STREHL_GUIDE_TONE is on)",
        verified="code",
        backend="pyramid",
        evidence="guide-tone.rs apply_if_requested(): unset or empty -> discover(stack_dir, None).",
        note="Survey item N4: a guide.json, its folder, or one RAW.",
    ),
    "STREHL_GUIDE_TONE_DEBUG": Declared(
        kind="diagnostic",
        default="unset (no dump)",
        verified="code",
        backend="pyramid",
        evidence="guide-tone.rs apply_if_requested(): dump() only when the variable is set and non-empty.",
        note="Survey item N4: the reference, masks and correction as raw f32 with meta.json.",
    ),
    "STREHL_PIXEL_SHIFT_ASSEMBLY": Declared(
        kind="control",
        default=(
            "refused (groups the four-shot gate refuses, incomplete and other-sized "
            "groups rebuilt from their members' measured positions; passing groups "
            "assembled as before)"
        ),
        verified="code",
        backend="pyramid",
        evidence=(
            "measured-assembly.rs Mode::parse()/from_env(): unset, empty or "
            "`refused` -> Mode::Refused: only groups the gate refuses, incomplete "
            "and other-sized groups are rebuilt from their members' measured "
            "positions (robustness-weighted stencils) and handed to the fold as a "
            "virtual four-shot group; a stack whose groups all pass is unchanged "
            "(same file, rule 51 arms 2026-11-29). `gated` (the earlier default): "
            "StackGroups::discover keeps no extra groups, prepare_with keeps no "
            "members, assemble_measured() and assembles_measured() return at once, "
            "recorded_scale() returns None without a lock. `measured` every group "
            "of two or more members; `negate` is the placebo (residuals reversed, "
            "every group); `measured-unscaled` is a diagnostic arm (`measured` "
            "without the per-frame variance scale). Only read under "
            "STREHL_PIXEL_SHIFT=remosaic or remosaic-ungated; the member1 arm "
            "ignores it."
        ),
        note=(
            "Survey item N11 (2026-11-29): one assembly on measured positions for "
            "any burst. Default refused since 2026-11-29 on the owner's word once "
            "its cost came down (experiments/n11-perf-2026-11-29); the desktop's "
            "Merge option turns it off per stack (passes `gated`). Record: "
            "experiments/n11-measured-assembly-2026-11-29/."
        ),
    ),
    "STREHL_READ_MODE": Declared(
        kind="control",
        default="auto (each file's first 64 KiB timed: cached files read through the cache, others unbuffered)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-raw-codec/src/preload.rs ReadMode::from_env()/read_whole(): "
            "unset or any other value -> auto; `buffered` reads through the "
            "file cache; `unbuffered` bypasses it (Windows "
            "FILE_FLAG_NO_BUFFERING; elsewhere buffered). Applies to whole-file "
            "reads of the serial decode and its reader threads. Bytes are "
            "bytes: byte-identical output in every mode."
        ),
        note="Round-2 performance plan stage Q4 (2026-11-18).",
    ),
    "STREHL_ARCHIVE_VERIFY": Declared(
        kind="control",
        default="recorded (a full decode skips the SHA-256 of an archive a transfer receipt or an earlier verification vouches for)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-raw/src/trust.rs trusted_sha256(): `always` -> every full "
            "decode hashes the original file, as before; otherwise an `ok`, "
            "durable receipt of the same length saved no earlier than the file's "
            "modification time, or a record of a verified decode with the same "
            "length and modification time (cache_root()/verified), lets the "
            "decode skip the hash when the envelope declares that hash. "
            "Decoding is a pure function of the file: byte-identical output."
        ),
        note="Round-2 performance plan stage Q5f (owner, 2026-11-18: verify at ingest, not at every render).",
    ),
    "STREHL_REFERENCE_CHECK": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd.rs gather_restoration_references(): `1` prepares every "
            "column-windowed reference frame again over whole bands and fails "
            "the render unless every crop is bit-identical; output unchanged."
        ),
        note="Round-2 performance plan stage Q2 (2026-11-18): 153 of 153 scarab frames checked.",
    ),
    "STREHL_GPU_FOLD": Declared(
        kind="control",
        default="auto (the GPU fold when the device passes its self-test; the CLI builds with `gpu` by default)",
        verified="measured",
        backend="pyramid",
        evidence=(
            "merge_cmd.rs gpu_fold_requested(): unset, empty or `auto` -> the "
            "device folds when strehl_gpu::self_test passes (a synthetic fold "
            "compared bit for bit with the CPU, kept per adapter, driver and "
            "shader in cache_root()/gpu) and the configuration is eligible, "
            "else the CPU with the reason printed; `on` requires the device; "
            "`off` or `0` the CPU. Bit-identical output on every route "
            "(scarab reference SHA-256 on both; A7C II byte-freeze 5/5 under "
            "auto and off)."
        ),
        note="Round-2 performance plan stage Q0; owner's decision 2026-11-18.",
    ),
    "STREHL_NO_WIDE_VECTORS": Declared(
        kind="control",
        default="off (CPU kernels with independent lanes use AVX-512 where the CPU has it)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-core/src/align.rs wide_vectors(): set (any value) keeps the "
            "baseline copy of the NCC offset lanes and of the N11 assembly's "
            "per-site loops (strehl-cli measured-assembly.rs). The lanes never "
            "combine, so both copies give the same bits (tested)."
        ),
        note="Round-2 performance plan stages Q9a and Q0 (run-time dispatch).",
    ),
    "STREHL_RESTORE_DEVICE": Declared(
        kind="control",
        default="on (the optical restoration's convolutions on the device when there is one)",
        verified="measured",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs convolve(): `off` (or "
            "STREHL_GPU_FOLD=off) keeps core::convolve on the CPU; unset, empty, "
            "`on` or `1` use the device and any other value is an error since "
            "2026-11-28 (restore_device_off_from, survey T4); otherwise "
            "strehl_gpu::convolve, the same live taps in (ky, kx) order, a "
            "multiply then an add each, mirrored borders. Bit-identical: device "
            "test at radii 4/5/17/32 and every scarab convolution under "
            "STREHL_RESTORE_CHECK=1."
        ),
        note="Round-2 performance plan stage Q8 (2026-11-18).",
    ),
    "STREHL_RESTORE_CHECK": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs convolve(): `1` runs every device "
            "convolution on the CPU too and fails unless bit-identical."
        ),
        note="Round-2 performance plan stage Q8 (2026-11-18).",
    ),
    "STREHL_FOLD_TRACE": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/fold-trace.rs: `1` times the GPU fold's steps (waiting "
            "for decodes, upload, probe, fold submit, luma hand-off) and the "
            "decoder threads' busy and idle time, printed after the fold (and "
            "the restoration's phases). Clock reads only. Unset, empty, `0` or "
            "`off` -> off; anything else is an error since 2026-11-28 "
            "(fold_trace::requested_from, survey T4)."
        ),
        note="Round-2 performance plan stage Q6b (2026-11-18).",
    ),
    "STREHL_DEVICE_FINISH": Declared(
        kind="control",
        default="on (a single-chunk GPU fold is resolved, collapsed and clamped on the device)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd.rs device_finish_wanted(): a GPU fold of one canonical "
            "chunk with no region repair reads back only den, the ensemble sums, "
            "the null windows (and the green planes' num/usum when the desktop "
            "observes) into a BandMerge::new_device_finish merge; the host "
            "computes the blend maps (BandMerge::finish_plan) and the device "
            "resolves, collapses and clamps each plane (GpuFold::finish_planes; "
            "fold.wgsl resolve, expand_add_v, clamp_hull) and absorbs the "
            "half-stacks (combine). `off` (any case) reads every total back and "
            "finishes on the CPU as before; unset, empty, `on` or `1` keep the "
            "device finish; anything else is an error since 2026-11-28 "
            "(device_finish_off_from, survey T4). Bit-identical: strehl-gpu "
            "tests/fold.rs the_device_finish_is_finish_with_report and "
            "STREHL_FINISH_CHECK."
        ),
        note="Round-3 performance plan stage R2 (2026-11-19).",
    ),
    "STREHL_FINISH_CHECK": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd.rs finish_check(): `1` also reads every total of a "
            "device-finished pass back, finishes on the CPU and fails unless "
            "each half-stack's planes, the stack's planes and the ensemble "
            "report are bit-identical. Unset, empty, `0` or `off` -> no check; "
            "anything else is an error since 2026-11-28 (finish_check_from, "
            "survey T4)."
        ),
        note="Round-3 performance plan stage R2 (2026-11-19).",
    ),
    "STREHL_FOLD_POOL_THREADS": Declared(
        kind="control",
        default="8 (the GPU fold's pool)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd.rs: 1..=256, at most the render's workers, sizes the pool "
            "the GPU fold stages uploads and records depth on. Threads only. "
            "MEASURED 2026-11-18: 16 was slower than 8."
        ),
        note="Round-2 performance plan, a quantity of the supervisor's plan (section 7).",
    ),
    "STREHL_DEPTH_DEVICE": Declared(
        kind="control",
        default="on (a GPU-prepared fold measures the restoration's depth energies on the device)",
        verified="measured",
        backend="pyramid",
        evidence=(
            "merge_cmd.rs / strehl-gpu enable_depth(): `off` reads each frame's "
            "luma back and measures on the CPU (depth_guide::record), as before. "
            "The device mirrors blur_into and cell_energy_of_difference operand "
            "for operand: 196 of 196 scarab frames bit-identical under "
            "STREHL_DEPTH_CHECK=1."
        ),
        note="Round-2 performance plan stage Q6a (2026-11-18).",
    ),
    "STREHL_DEPTH_CHECK": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd.rs LumaTap: `1` reads the luma back beside the device's "
            "depth energies and fails the render unless the CPU's energies of "
            "it are bit-identical; output unchanged."
        ),
        note="Round-2 performance plan stage Q6a (2026-11-18).",
    ),
    "STREHL_READ_AHEAD_MB": Declared(
        kind="control",
        default="3072 (MB of files read ahead and not yet decoded)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-raw-codec/src/preload.rs limit(): a positive integer of MB, "
            "at least one file; readers wait for room. Scheduling only."
        ),
        note="Round-2 performance plan stage Q4 (2026-11-18).",
    ),
    "STREHL_OPTICAL_RESTORE_SIGMA": Declared(
        kind="control",
        default="unset (the target is chosen by the Detail budget, STREHL_DETAIL)",
        verified="code",
        backend="pyramid",
        evidence="merge_cmd/optical-restore.rs sigma_t(): unset -> None and the Detail budget chooses; a value in 0.3-3.0 px is used as given; read only when the optical restoration runs.",
        note="Experiment knob for the target sharpness.",
    ),
    "STREHL_RESTORE_FROM": Declared(
        kind="control",
        default="unset (each render designs its own restoration)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/restore-from.rs taken(): unset or empty -> None, and optical_restore::activate_if_requested() "
            "leaves State::given empty, so restore() measures as before. A path -> the kernels of that record are "
            "handed to restore(), which then measures nothing; refused in words by preflight() and ensure_it_acts() "
            "where the file holds none, is of another stack, or this render does not restore."
        ),
        note=(
            "An experiment (experiments/agent-toolbox-build/engine-recipe/README.md), not timed: one restoration for "
            "two renders of a stack. Two whole renders still differ a little all over the picture, for each measures the "
            "level of its own glint layer."
        ),
    ),
    "STREHL_OPTICAL_RESTORE_CUTOFF": Declared(
        kind="control",
        default="unset (the cutoff is measured on the stack)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs cutoff_override(): unset -> None and "
            "the fitted cutoffs are used if measurable; three numbers replace "
            "them, and the log says so. Read only under STREHL_OPTICAL_RESTORE=on."
        ),
        note="For single-shot stacks: cutoffs measured on a four-shot run of the same setup.",
    ),
    "STREHL_OPTICAL_RESTORE_DUMP": Declared(
        kind="control",
        default="unset (nothing is written)",
        verified="code",
        backend="pyramid",
        evidence="merge_cmd/optical-restore.rs: when set, writes the measured spectra and fits as JSON; changes no render.",
        note="Experiment hook for inspecting the restoration's measurement.",
    ),
    "STREHL_FUSION_WIDTH": Declared(
        kind="control",
        default="1 (the measured coherent widths)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/depth-guide.rs width_scale(): unset -> 1.0; a positive "
            "finite number multiplies every level's transfer width; only read "
            "under STREHL_FUSION=depth."
        ),
        note="Experiment knob for the width trade-off; not a setting to ship.",
    ),
    "STREHL_FUSION_COARSE": Declared(
        kind="control",
        default="guide (every level takes the depth guide's weights)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/depth-guide.rs coarse_election(): unset, empty or "
            "`guide` -> false and the guide covers every level; `election` "
            "builds it with_guided_levels(3), so coarser levels keep the "
            "soft election. Read only under STREHL_FUSION=depth."
        ),
        note=(
            "Experiment knob: on the A7CR scarab it trims the near-edge glow "
            "(0.94-0.99 against 1.00-1.04 of plain pixel shift) for 10 % of "
            "the fusion's signal-to-noise; the fusion's general ~10 % "
            "shadow lift is unchanged."
        ),
    ),
    "STREHL_FUSION_DUMP": Declared(
        kind="control",
        default="unset (nothing is written)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/depth-guide.rs: when set under STREHL_FUSION=depth, "
            "writes the per-band depth maps and band 0's peak confidence as "
            "raw f32; changes no render."
        ),
        note="Experiment hook for inspecting the depth maps.",
    ),
    "STREHL_AXIAL_DUMP": Declared(
        kind="control",
        default="unset (nothing is written)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/axial-colour.rs dump_if_requested(): returns at once "
            "unless the variable is set; set, it writes each gathered frame's "
            "red, green-site-1 and blue planes to that directory before the "
            "axial correction. It changes no render."
        ),
        note=(
            "Experiment hook: the input of axial-probe.py in "
            "experiments/a7cr-full-potential-2026-11-14/. About 180 MB per "
            "A7CR frame."
        ),
    ),
    "STREHL_PIXEL_SHIFT": Declared(
        kind="control",
        default="off (every RAW is an ordinary frame; four-shot groups are not assembled)",
        verified="measured",
        backend="pyramid",
        evidence=(
            "pixel-shift-cmd.rs StackGroups::from_env: unset, empty or `off` "
            "returns None and merge_cmd stacks crate::raw_paths as before; "
            "`remosaic` discovers groups; `remosaic-ungated` and `member1` are "
            "comparison arms (assemble every lattice-covering group; fold every "
            "group as member 1); any other value is an error. "
            "MEASURED 2026-11-14: A7C II byte-freeze 5/5 unchanged with it "
            "unset; on the synthetic truth run remosaic lowered green RMSE "
            "118 -> 106 DN (experiments/a7cr-impl-2026-11-14/results.md)."
        ),
        note=(
            "Plan stage E. Opt-in until real static groups (capture 2) set "
            "the witness thresholds and an independent review has run."
        ),
    ),
    "STREHL_TIMING_PLANE": Declared(
        kind="control",
        default="3516x2344 (bug-7 geometry)",
        verified="code",
        backend="any",
        evidence="strehl-gpu/tests/timing.rs plane(): test-only geometry for the ignored device timing tests.",
        note="Diagnostic; never read by the engine.",
    ),
    # ---------------- control / infrastructure ----------------
    "STREHL_BUILD_ID": Declared(
        kind="control",
        default="unset (build.rs derives the stamp from git)",
        verified="measured",
        backend="any",
        evidence=(
            "RESOLVING EXPRESSION READ, AND MEASURED. build.rs:101, `if let "
            "Ok(forced) = std::env::var(\"STREHL_BUILD_ID\")` -- a non-empty "
            "explicit stamp is emitted verbatim and build.rs returns early "
            "(:103-104). UNSET falls through to build.rs:108, `git rev-parse "
            "--short=12 HEAD` plus a `-dirty` suffix, and to the literal "
            "\"unknown\" (:110) when git is unavailable, so the variable can "
            "never resolve to nothing. Consumed at main.rs:34 and main.rs:55 "
            "by `env!(\"STREHL_BUILD_ID\")`, which is a COMPILE-TIME read and "
            "fails the build outright if the value is absent. MEASURED: the "
            "stamp moved 6e8c3898b2da-dirty -> fd02b6e063e8-dirty across two "
            "builds of this tree, and `--version` and TIFF tag 305 both "
            "carried the new value."
        ),
        note=(
            "BUILD-TIME, NOT RUNTIME -- the one entry in this registry that is "
            "not a switch on a render. MEASURED BOTH WAYS, because the first "
            "version of this note asserted both directions from the mechanism "
            "(`env!` bakes at compile time, build.rs returns early) under a "
            "verified='measured' label, which is the exact posture the fleet "
            "flagged: a mechanism that explains why a measurement must hold is "
            "when people stop measuring. RUNTIME: the pinned binary "
            "16EB215F6264DB69 printed `strehl 0.0.0 (c082a9860c66-dirty)` both "
            "unset and with STREHL_BUILD_ID=BOGUS-RUNTIME-VALUE -- identical, "
            "so runtime really is inert. BUILD TIME, which is the POTENCY "
            "CONTROL that null needs: a clean clone of HEAD b36260640de4 built "
            "with STREHL_BUILD_ID=OVERRIDE-PROBE-42 printed `strehl 0.0.0 "
            "(OVERRIDE-PROBE-42)`, and rebuilt with it unset printed `strehl "
            "0.0.0 (b36260640de4)`. The same variable moves the value through "
            "the build channel and not through the run channel, so the null "
            "above is a real null and not a dead probe. (The clean clone also "
            "carried no `-dirty` suffix while the working tree does, which "
            "exercises dirty_suffix() in both directions for free.) It "
            "is declared here anyway because this script scans for STREHL_* "
            "literals and finding one undeclared is a FAIL by design, and "
            "because leaving it undeclared would have made the count of "
            "undeclared switches read 1 forever -- a permanently red check is "
            "one nobody reads. The override exists so a build outside a git "
            "checkout (release tarball, container) can still name its source; "
            "unset is correct for every ordinary build because the derived "
            "value is the trustworthy one. DECLARED BY THE LANE THAT SHIPPED "
            "IT, LATE: this variable landed in 02564395 nineteen minutes after "
            "this registry was committed, and the author did not re-run this "
            "script before committing. The check was red from 15:51 and said "
            "so; nobody was looking."
        ),
    ),
    # ---------------- quality ----------------
    "STREHL_FIX_CA": Declared(
        kind="quality",
        default="on (gear-matched)",
        verified="measured",
        evidence=(
            "MEASURED, not read: ran the shipping binary "
            "(target/release/strehl.exe, built 2026-08-26 09:34) as "
            "`stack D:\\personal\\macro\\bee-3-cpl --srgb --auto-exposure "
            "--limit 6`, i.e. the shipping flags with NO --fix-ca. rc=0 and "
            "its own banner printed: `camera: ILCE-7CM2` / `lateral CA: "
            "CORRECTING, profile \"a7c2-fe100gm-2xtc-x4cpl\" (gear matched; "
            "default on)`. `stack --help` agrees in prose: \"This is "
            "DEFAULTED ON when the gear matches.\" "
            "Also optics.rs:470 (CA_ENV); main.rs:183-185,619 (--fix-ca)"
        ),
        note=(
            "Lateral-CA correction. Removes 61-67% of corner colour fringing "
            "(b914f31, R^2=0.9969) and 0.363px -> 0.059px of blue displacement "
            "(283ccf4). "
            "THIS ENTRY USED TO READ `default=off` AND CALL THIS 'THE ORIGINAL "
            "DARK FEATURE'. THAT WAS WRONG, and it is the most consequential "
            "wrong value this file has carried. The orchestrator inferred it "
            "from a provenance argv that contained no --fix-ca and concluded "
            "the shipping masters were rendered without the correction. An "
            "argv records what the CALLER said; only the run's own banner "
            "records what the PROGRAM did. Running the binary took one command "
            "and printed the answer in one line. "
            "INDEPENDENTLY CORROBORATED ON THE PROVENANCE SUBJECT ITSELF: "
            "re-ran the full argv the orchestrator quoted -- `stack "
            "D:/personal/macro/pencil-steep-angle-cpl --merge pyramid "
            "--pyramid-gate 4.5 --srgb --auto-exposure`, no --fix-ca, plus "
            "--limit 4 -- on target/release/strehl.exe built 2026-08-26 13:52. "
            "rc=0 and the banner printed `camera: ILCE-7CM2` / `lateral CA: "
            "CORRECTING, profile \"a7c2-fe100gm-2xtc-x4cpl\" (gear matched; "
            "default on)`. So the correction was active on the very render the "
            "'every image the owner has looked at was rendered without it' "
            "claim was built from. "
            "It is default-ON behind the EXIF gear guard, which reads body and "
            "composed lens id out of the file and declines on a mismatch -- "
            "because applying this profile to a different optical path would "
            "ADD an aberration. `--fix-ca off` is the supported escape hatch."
        ),
    ),
    "STREHL_PHOTOMETRIC": Declared(
        kind="quality",
        default="on (correction applied)",
        verified="measured",
        backend="estimator",
        evidence="merge_cmd.rs, `pub const DEFAULT_PHOTOMETRIC_MODE: "
        "PhotometricMode = PhotometricMode::On` -- cited by CONST NAME, not by "
        "line number, for the reason in the note. Pinned from the other side by "
        "merge_cmd.rs::the_merge_environment_channels_behave, which asserts "
        "DEFAULT_PHOTOMETRIC_MODE == On and says out loud that moving it must "
        "move this file too. MEASURED, two arms, one pinned binary, "
        "109MSDCF, `--merge estimator --srgb`: with NOTHING set the banner "
        "prints `mode : on`; against `--photometric off` the outputs differ by "
        "SHA-256 (05BCF2FB84298B0F vs E8B97B559CD7C13B). BACKEND CONFIRMED BY "
        "RUN: the default-path banner (pyramid) says nothing about photometric "
        "and the pyramid arm's own report lists `photometric gain` under "
        "`not applied` -- the stage is INAPPLICABLE there, not off.",
        note=(
            "Per-frame affine photometric normalisation. Three-valued "
            "off|on|auto; the flag wins over the env var and 'neither can mean "
            "ON by accident'. "
            "THE DEFAULT IS ON. It was declared `auto` here once and `off` "
            "here later; both were wrong, and this is the THIRD time this one "
            "entry has misreported its own default. "
            "WHAT MOVED IT: V-TONE resolved the contest the previous note left "
            "open. M122 returned KEEP-OFF on a 14-stack promotion test while a "
            "verifier measured `on` recovering +1415 DN of aura on M122's own "
            "worst-harm subject, flower-bud-alone-cpl. Both could not be right "
            "about the same pixels, and V-TONE found M122's 'lost fine "
            "structure' was election-seam step edges -- the artifact -- which "
            "a whole-frame energy statistic with no spatial argument cannot "
            "tell from signal. The default then moved to On. "
            "HOW THE DECLARATION ROTTED, which is the transferable part: this "
            "entry was marked verified='code' and cited `merge_cmd.rs:1965 "
            "(_ => Ok(PhotometricMode::Off))`. That expression NO LONGER "
            "EXISTS anywhere in the file, and line 1965 is now unrelated doc "
            "prose. A citation to a bare line number rots silently when the "
            "file moves, and 'code' then certifies a reading nobody can "
            "reproduce -- which is indistinguishable from an unexamined guess "
            "while looking stronger than one. Cite a const or a function name, "
            "which grep can still find after the line number is wrong."
        ),
    ),
    "STREHL_EDGE_AWARE": Declared(
        kind="quality",
        default="on (EdgeArm::Acuity)",
        verified="code",
        evidence=(
            "edge_aware_arm() in merge_cmd.rs (:1848 at time of reading; cite "
            "the symbol, the line drifts). The resolving match is "
            "`None | Some('') | Some('1') | Some('on') | Some('true') | "
            "Some('acuity') => EdgeArm::Acuity` -- unset falls in the FIRST "
            "arm, so the default is ON in the Acuity arm, not merely 'not "
            "off'. An unknown value panics rather than falling back."
        ),
        note=(
            "Adaptive-radius edge handling. The shipped merge's winner field "
            "has its depth step displaced outward by exactly one window "
            "radius, and that displacement IS the halo. Three arms exist "
            "(Off/Acuity/Layer) and only Acuity ships."
        ),
    ),
    "STREHL_EDGE_TAU": Declared(
        kind="quality",
        default="derived per image from the guide field (no constant)",
        verified="code",
        evidence=(
            "edge_tau(guide) in merge_cmd.rs (:1901 at time of reading). When "
            "the variable is absent it does NOT return a constant: it filters "
            "the guide field for k != u16::MAX and derives tau from that "
            "image's own distribution. A set value must parse and be > 0 or "
            "it panics."
        ),
        note=(
            "Depth-step tolerance, in frames. The previous declaration here "
            "said 'built-in', which read as a fixed constant; it is not one. "
            "This is data-derived per image, so it cannot drift with a "
            "constant but it also cannot be quoted as a single number in any "
            "report."
        ),
    ),
    "STREHL_EDGE_CONF": Declared(
        kind="quality",
        default="2.0",
        verified="code",
        evidence=(
            "edge_conf() in merge_cmd.rs (:1737 at time of reading) is "
            "`env_num(EDGE_CONF_ENV, 2.0)`, and env_num returns its `default` "
            "argument on Err(_). A set value that does not parse panics."
        ),
        note="Confidence veto, in multiples of the plane's low-percentile guide response.",
    ),
    "STREHL_EDGE_FEATHER": Declared(
        kind="quality",
        default="the built-in FEATHER constant",
        verified="code",
        evidence=(
            "feather() in edgeaware.rs, a OnceLock whose initialiser matches "
            "env::var(FEATHER_ENV) and returns `Err(_) => FEATHER`."
        ),
        note="Feather width for the edge-aware support.",
    ),
    "STREHL_FIX_HALO": Declared(
        kind="quality",
        default="off",
        verified="code",
        backend="estimator",
        evidence="merge_cmd/halo.rs:69 (FIX_ENV), :71 (DELTA_ENV). "
        "RESOLVING EXPRESSION READ (halo.rs:113): the match returns "
        "`Err(_) => false`, so unset is off; a set value is on unless it "
        "trims to ''/0/off/false/no. "
        "BACKEND CONFIRMED BY RUN: the default-path banner (pyramid, "
        "bee-3-cpl, --limit 3) says nothing about halo correction, and the "
        "pyramid arm's own report lists `halo correction` under `not "
        "applied`. It is an ESTIMATOR stage. The shipping product does not "
        "run it and cannot be fixed by turning it on.",
        note=(
            "Veiling-glare subtraction. DARK. Two instrument defects reported "
            "and unresolved: report()/report_statistics() at merge_cmd.rs:2083-2085 "
            "run BEFORE the halo pass at :2088, which would make every A/B on "
            "printed statistics null by construction; and '=1' without --out is "
            "a silent no-op that still prints an ON banner. BUILD-HALO owns both."
        ),
    ),
    "STREHL_WINDOW_RADIUS": Declared(
        kind="quality",
        default="13",
        verified="code",
        evidence=(
            "window_radius() in focus.rs (WINDOW_RADIUS_ENV at :101), a "
            "OnceLock whose initialiser returns `Err(_) => WINDOW_RADIUS`. "
            "The doc comment states the default is bit-identical when unset, "
            "and that a malformed value PANICS rather than falling back to "
            "13 -- deliberately, because a dose-response that silently "
            "rendered every rung at the default would look like a flat curve "
            "and refute the mechanism it was built to test."
        ),
        note="Focus-measure window radius. Unset uses the shipped WINDOW_RADIUS=13.",
    ),
    "STREHL_MERGE": Declared(
        kind="quality",
        default="pyramid",
        verified="measured",
        evidence="merge_cmd.rs (MERGE_BACKEND_ENV, resolve_merge_backend, "
        "DEFAULT_MERGE_BACKEND = MergeBackend::Pyramid); "
        "main.rs (--merge, and the wrong-backend refusal table)",
        note=(
            "WHICH MERGE PRODUCES THE PIXELS. `pyramid` or `estimator`, and an "
            "unrecognised value is a hard error in BOTH the flag and the env "
            "channel -- neither can mean a backend by accident. THE DEFAULT "
            "MOVED to `pyramid`; `--merge estimator` still reproduces the "
            "pre-switch bytes exactly, which is why every row in the "
            "byte-freeze registry names it explicitly and why ZERO freeze rows "
            "moved when the default flipped. "
            "THIS IS NOT A DARK QUALITY SWITCH, and the distinction matters "
            "for this script's purpose. `pyramid` was 1898 lines that no "
            "shipped binary could reach at all until it was wired -- every "
            "good render in the corpus came from it through an EXAMPLE. It is "
            "now the default, on a measurement rather than by taste. Measured "
            "through ONE binary with both arms camera-linear (--demosaic) and "
            "CA and photometric explicitly unset, at the STOCK band gate 2.00 "
            "with no --pyramid-gate anywhere, so the arms differ in the merge "
            "and nothing else. On flower-bud-alone-cpl: clip 0.0001 -> 0.0000, "
            "acuity 126.9 -> 223.4, microC 54.21 -> 117.55, p1 1028 -> 1042. "
            "On couch-fibers-cpl, the do-no-harm guard with no silhouette at "
            "all: clip 0.0000 both ways, acuity 290.3 -> 324.4, microC "
            "274.76 -> 322.1. "
            "The clip that blocked the flip was 1.4043% and is now 0.0000%; "
            "Hull::InputRange in pyramid.rs fixed it at the source. The halo "
            "the owner has complained about since the project started is the "
            "estimator's: scored through ONE mask taken from the estimator arm "
            "so both columns read identical pixels, its backdrop sits 4739 DN "
            "below its own far field across the 80-200 px aura zone, against "
            "the pyramid's 166 DN. Levels, not ratios, because an "
            "upper-envelope estimator on this project was measured to carry a "
            "+0.845 sigma upward bias that can null a veiling ERROR metric "
            "without improving the picture; the discriminator is that the "
            "pyramid's FAR FIELD moves -113 DN, opposite in sign to the "
            "+4452 DN it moves near the silhouette. The 109MSDCF placebo, "
            "which has no depth separation, moves +0 DN median and +5 DN mean. "
            "NOT CLEAN: accept.py still fails coffee-bean on microC at 67.2%, "
            "and the pyramid doubles white-rail clipping there, 1.17% -> "
            "2.86%. Both are recorded against DEFAULT_MERGE_BACKEND and are "
            "BUILD-BLEND's to fix in pyramid.rs."
        ),
    ),
    "STREHL_ACUITY": Declared(
        kind="quality",
        default="on",
        verified="code",
        evidence=(
            "merge_cmd.rs:1882 (ACUITY_ENV) and acuity_shrink() at :1884, "
            "which returns true unless the value trims to one of "
            "'0'/'off'/'no'/'false' -- so unset is ON. The doc comment above "
            "it states 'Default ON.' in terms."
        ),
        note=(
            "Exists only so both arms are renderable from ONE binary: 57e4554 "
            "deleted the acuity term after measuring a single subject's "
            "background noise, and a 26-subject gallery delta then charged "
            "the deletion -6.6% gradient RMS. Keeping the switch is what "
            "prevents that comparison re-acquiring the build-drift confound "
            "that made the original deletion look free."
        ),
    ),
    "STREHL_DEMOSAIC": Declared(
        kind="quality",
        default="malvar (non-directional)",
        verified="code",
        evidence=(
            "demosaic.rs:321 (DEMOSAIC_ENV); use_directional() at :323 is a "
            "OnceLock initialised to "
            "env::var(..).map(|v| v.eq_ignore_ascii_case('directional'))"
            ".unwrap_or(false) -- unset resolves to false, i.e. Malvar."
        ),
        note=(
            "The directional arm is Hamilton-Adams. It was landed as the "
            "default (d67fe13b) and REVERTED (0c236d85) after being rendered "
            "on the owner's real stacks: it raised HF power 1.50x in the "
            "FLATTEST 5% of tiles while returning 0.99x mean gradient at the "
            "SHARPEST 5%, and the added energy was a correlated maze pattern "
            "rather than noise. Correlated false texture reads as detail and "
            "survives print, which is the same defect class as a halo. The "
            "1.297x that motivated it was measured on a full-contrast grating "
            "at f_out=0.35, a stimulus this rig cannot deliver. Keep this "
            "switch: both arms must stay in one binary so the comparison "
            "never needs two builds."
        ),
    ),
    "STREHL_RESTORE": Declared(
        kind="quality",
        default="off",
        verified="measured",
        evidence=(
            "restore.rs:1233 gain_cap_from_env() returns Option and yields "
            "None when the variable is unset, empty, '0', 'off', or not "
            "above 1.0. Both call sites guard the stage on it: "
            "merge_cmd.rs:4006 inside fn run_estimator (defined :2680) and "
            "merge_cmd.rs:4641 inside fn run_pyramid (defined :4341). "
            "MEASURED, not only read: the shipping default banner from "
            "`strehl stack D:/personal/macro/109MSDCF --srgb --auto-exposure` "
            "on the pinned binary prints 'merge backend : pyramid (default)' "
            "and lists 'not applied : photometric gain, clip census, outlier "
            "rejection, halo correction, through-focus statistics' -- "
            "restoration is not in that list because it is not mentioned at "
            "all."
        ),
        note=(
            "DARK, and on the DEFAULT backend -- run_pyramid calls it, so "
            "this is not an absent stage that needs building. It is a "
            "finished stage nobody switched on. That is the exact shape of "
            "the three defects in this file's header, one of which produced "
            "the gallery the owner called unusable. Its own doc comment says "
            "the flag 'is meant to be temporary -- it exists to carry a "
            "measured trade curve to whoever sets the default', and nobody "
            "has set the default. THE MOTIVATING NUMBER IN THIS NOTE HAS "
            "SINCE BEEN RETRACTED, and the retraction is recorded here rather "
            "than deleted, because a gate that quietly changes the reason it "
            "is closed is a gate nobody can audit. This row used to say 'an "
            "independent head-to-head found strehl 17-27% behind two external "
            "stackers at 3-5 px features, which is the band restoration "
            "targets'. V-HEADTOHEAD2 s0 retracts that twice over: once on "
            "instrument grounds, and again on VARIABLE grounds -- a tone curve "
            "fitted to strehl's own pixels from 4x4 BLOCK AVERAGES ALONE, "
            "carrying no information above 0.125 cyc/px and therefore none "
            "about resolution at all, reproduces Zerene's 0.25-0.30 cyc/px "
            "band power to 0.02% (0.037147 vs 0.037138), accounting for 100.0% "
            "of the apparent gap there, 89.1% at 0.20-0.25 and 212% at "
            "0.30-0.40; a bare gamma of 1.25 moves the same statistic +8.5%. "
            "The comparators were fed Lightroom TIFFs at Contrast2012=+100. "
            "The honest current statement is 'undecidable on this corpus, in "
            "either direction' -- explicitly NOT 'behind'. So restoration has "
            "lost its motivating deficit. It has also lost confidence in its "
            "TARGET: V-LINEAR measured that a tile in focus carries the same "
            "0.20-0.48 cyc/px power as the same tile 20 frames OUT of focus "
            "(1.015, 1.043, 1.004, 1.138 across four frame pairs), so on this "
            "corpus that band may hold no focus-dependent scene signal for a "
            "restoration to restore. What survives unchanged is the second "
            "condition: the stage has been measured INERT at the calibrated "
            "sigma^2 it is given -- gain caps of 1.4, 1.7 and 2.5 produce "
            "BYTE-IDENTICAL output, so the cap is never the limiter -- and "
            "flipping it on today may change nothing. Do not flip it to clear "
            "this check. Measure it, then set it."
        ),
    ),
    "STREHL_GATE_FLOOR": Declared(
        kind="quality",
        default="on (the merge gate's per-band noise floor is MEASURED per frame)",
        verified="measured",
        backend="pyramid",
        evidence=(
            "RESOLVING EXPRESSION READ AND BOTH ARMS MEASURED. GATE_FLOOR_ENV "
            "at merge_cmd/gatefloor.rs:89; enabled() returns false only for "
            "the literal `white`, so UNSET is ON by falling through the same "
            "arm as any other value. MEASURED on wrapped-text-1 --limit 10: "
            "the banner's new `measured floor` line reads 1.0215-1.0224 at "
            "band 0 against the compile-time 0.88980, i.e. 1.149x, and "
            "STREHL_GATE_FLOOR=white restores 0.88980 exactly. The two render "
            "differently, so unset is demonstrably not `white`. IDENTITY NULL "
            "as the positive control for the probe itself: run on a REAL frame "
            "with its real white balance and real CA profile but an identity "
            "transform, the probe returns 1.0000x/0.9995x/0.9998x white at "
            "band 0 and at worst +0.583% across bands 0-3 -- so the correction "
            "is measuring the warp and not the instrument."
        ),
        note=(
            "WHAT IT CONTROLS: the constant 0.88980 in BandGain is E[L_0^2]/"
            "sigma_0^2 for a frame of INDEPENDENT per-photosite noise. A warped "
            "frame does not have that: resampling correlates neighbours and "
            "moves power between bands, so the constant is exact only for an "
            "unwarped frame. The error is not small and it is not one-signed -- "
            "on the shipping fullres-gather arm the true floor measures 1.149x "
            "white (gate too LOW, noise clears it and selects) and on the plane "
            "arm 0.620x (gate too HIGH, real detail is averaged away). It is "
            "also NOT correctable by a closed-form kernel ratio: the transfer "
            "is a function of per-frame warp PHASE, with period 1 plane-px on "
            "the plane arm against 1/2 plane-px on fullres, and the two curves "
            "CROSS -- so any single analytic factor is fitted to one phase and "
            "wrong at the others. Hence a probe: real noise pushed through the "
            "real warp with the frame's own transform. SCOPE OF THE "
            "CORRECTION: bands 0-3 only (CERTIFIED_BANDS), because the identity "
            "null's own error at bands 4-5 is the same size as the effect there "
            "and band 6 on this sensor is reconstructed across a level-size "
            "truncation seam (49 -> 24) that reads 12.6x. Beyond band 3 the "
            "white constant is kept, deliberately and visibly."
        ),
    ),
    "STREHL_FULLRES_GATHER": Declared(
        kind="quality",
        default="on (frames are gathered on the full output lattice)",
        verified="measured",
        evidence=(
            "RESOLVING EXPRESSION READ AND THREE ARMS MEASURED ON ONE PINNED "
            "BINARY. FULLRES_ENV at align_cmd.rs:956; fullres_gather_enabled() "
            "is `fullres_from_raw(&std::env::var(FULLRES_ENV)"
            ".unwrap_or_default())`, and unwrap_or_default() turns the unset "
            "case into the EMPTY STRING, which fullres_from_raw matches in its "
            "FIRST arm `\"\" | \"1\" | \"on\" | \"true\" | \"yes\" => true`. "
            "Unset is therefore ON by falling through the same arm as an "
            "explicit `on`, not by a fallback. MEASURED by "
            "experiments/ORCH-drift-check/fullres_default.py against pin "
            "9b05d0b7 (sha256 44C2F2CD2E5B2894), bee-3-cpl --limit 3, "
            "identical flags, variable the only difference: unset rendered "
            "A04795AD895B1452 and `off` rendered 3C267DDC46F60AD5, so unset is "
            "demonstrably not off. POSITIVE CONTROL FOR THE READ ITSELF: "
            "STREHL_FULLRES_GATHER=maybe exits 101 with 'Refusing to guess: "
            "this switch selects which resolution every pixel is gathered at', "
            "which is what makes the first pair interpretable -- without it, "
            "two identical renders could mean 'the default is off' or 'the "
            "variable is never read', and those are different facts."
        ),
        note=(
            "The largest measured quality behaviour in the product, and it was "
            "UNDECLARED here until 2026-08-27 while this file enumerated eight "
            "of its neighbours. That omission is not cosmetic: it is precisely "
            "the completeness of the rest of this registry that licenses a "
            "reader to treat an absence as evidence, and a reader did -- the "
            "26 shipped provenance sidecars list STREHL_ALIGN, STREHL_COVER, "
            "STREHL_SMOOTH and five others as unset while never naming this "
            "switch at all, and it took a byte search of five pinned binaries "
            "to establish that the shipping masters had it ON. WHAT IT "
            "CONTROLS: gathering on the CFA plane lattice rather than the "
            "output lattice band-limits every frame to the PLANE Nyquist, "
            "0.25 cyc/output px, before any election runs, so no later stage "
            "can recover it. V-NYQUIST measured the loss common-mode as 51% of "
            "band correlation at 0.20-0.30 cyc/output px, 88% at 0.30-0.40, "
            "and ANTI-CORRELATED (-0.0022) at 0.40-0.48. The flip also made "
            "the product FASTER -- 27.7->20.1 s at 79 frames, 110.3->97.1 s at "
            "299 -- against a prior analysis predicting +549 ms/frame slower; "
            "free-and-better is the shape of an artifact, so it was checked "
            "rather than banked. HONEST LIMIT ON THE CLAIM, from the lane's "
            "own follow-up: the gain is established as coherent power in the "
            "band it was aimed at (2.10x/3.58x/3.46x, 95% CIs excluding 1), "
            "NOT as recovered scene resolution, because V-LINEAR then measured "
            "that focus itself barely moves those bands on this corpus. Two "
            "overshoot statistics also disagree about ringing and that "
            "disagreement is recorded as OPEN, not resolved. The old path "
            "stays reachable deliberately: a quality change that cannot be "
            "declined is a tax rather than a default."
        ),
    ),
    "STREHL_VEIL": Declared(
        kind="quality",
        default="off",
        verified="code",
        backend="estimator",
        evidence=(
            "merge_cmd.rs:2513 `const DEFAULT_VEIL_ON: bool = false;`, "
            "returned by veil_enabled() at :2525 when the variable is unset. "
            "BACKEND: the only caller is merge_cmd.rs:3580, inside fn "
            "run_estimator (defined :2680). run_pyramid (:4341) never calls "
            "it, and the default-path banner does not mention a veil stage."
        ),
        note=(
            "Absent on the shipping backend rather than dark on it, so the "
            "remedy is to BUILD it on the pyramid, not to flip a flag. Worth "
            "prioritising on evidence rather than taste: a corpus-wide "
            "bimodality census found the veiling signature concentrated in a "
            "subject class rather than spread thin -- multi-peak fraction "
            "0.324 on bee-1-cpl and 0.199 on bee-3-cpl against a corpus "
            "median of 0.007 -- and those are subjects the project holds up "
            "as print-worthy. A correction that is absent on the default "
            "backend is absent hardest exactly where it is most needed."
        ),
    ),
    "STREHL_VEIL_MARGIN": Declared(
        kind="quality",
        default="3.0",
        verified="code",
        backend="estimator",
        evidence=(
            "merge_cmd.rs:2554 `const DEFAULT_VEIL_MARGIN: f32 = 3.0;`, "
            "returned by veil_margin() at :2558 on Err(_). A non-numeric or "
            "negative value warns on stderr and falls back rather than "
            "failing."
        ),
        note=(
            "How far above the gated mean the veil envelope must sit before "
            "it is believed, in single-frame sigmas. Inert while STREHL_VEIL "
            "is off and while the stage is absent from the default backend."
        ),
    ),
    "STREHL_VEIL_FLOOR": Declared(
        kind="quality",
        default="0.5",
        verified="code",
        backend="estimator",
        evidence=(
            "merge_cmd.rs:2575 `const DEFAULT_VEIL_LUMA_FLOOR: f32 = 0.5;`, "
            "returned by veil_luma_floor() at :2579 on Err(_). Values outside "
            "[0,1] warn and fall back."
        ),
        note=(
            "Fraction of the estimated backdrop level below which no pixel "
            "may be raised. Inert while STREHL_VEIL is off and while the "
            "stage is absent from the default backend."
        ),
    ),
    # ---------------- control ----------------
    "STREHL_RESTORE_SIGMA": Declared(
        kind="control",
        default="1.0 (the calibrated sigma^2, unscaled)",
        verified="code",
        evidence=(
            "restore.rs:1266 sigma_scale_from_env() returns 1.0 when the "
            "variable is unset or empty; applied at :1313 as "
            "`self.noise.variance(..) * scale * scale * sigma_scale_from_env()`."
        ),
        note=(
            "Classified control rather than quality on the authority of its "
            "own doc comment: 'This is not a quality knob and must not become "
            "one.' It exists because RESTORE_ENV's gain cap is measured never "
            "to bind, so sigma^2 is the only variable that actually changes "
            "the filter's strength and a trade curve has to be swept along "
            "it. Note the deliberate design: it PANICS on a non-finite or "
            "non-positive value rather than silently substituting 1.0, "
            "because an instrument that quietly repairs its own "
            "misconfiguration produces a curve that is wrong in a way nobody "
            "can see. If this switch ever acquires a shipped non-1.0 default "
            "it has become a quality knob and must be reclassified here."
        ),
    ),
    "STREHL_SOFT_GATE": Declared(
        kind="control",
        default="off (None -- the shipped top-hat Gate)",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: SOFT_GATE_ENV at merge.rs:476 is read "
            "at :628 via `kernel_from_setting(std::env::var(SOFT_GATE_ENV).ok()"
            ".as_deref())`, and `kernel_from_setting` at :596 opens `let raw = "
            "match value { None => return Ok(None), .. }` -- unset is None is "
            "the top-hat. An empty value, `0`, `off` or `false` also return "
            "Ok(None) (:603-609); an unrecognised key is Err(UnknownSoftKernel), "
            "not a silent default."
        ),
        note=(
            "DELIBERATE. merge.rs states it: 'None is the shipped top-hat Gate "
            "and must remain the default. Every byte-freeze in the corpus is "
            "taken against it; making a soft kernel default would break the "
            "entire regression net in one commit.' Selects kernel SHAPE over an "
            "unchanged calibrated z-axis, which is what makes M111 15.7 a "
            "controlled comparison."
        ),
    ),
    "STREHL_ROBUST_ELECTION": Declared(
        kind="control",
        default="off (no robust arm)",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: ROBUST_ENV at merge.rs:652 is read at "
            ":669 by `active_arm()` as `arm_from_setting(std::env::var("
            "ROBUST_ENV).ok().as_deref())`, and `arm_from_setting` at :654 "
            "opens `let Some(raw) = raw else { return Ok(None) }` -- unset is "
            "None is off. '' | '0' | 'off' | 'false' also map to Ok(None) "
            "(:657); an unknown key returns Err(UnknownArm) (:661-663), which "
            "is the rigour the note below describes, present in the code."
        ),
        note=(
            "Four-valued: off | soft | hard | ungated, and an unknown key is a "
            "hard error, not off - 'a typo that disables a gate you believe is "
            "running looks exactly like the gate doing nothing.' 'ungated' runs "
            "the whole ring and declines only to let weight reach the argmax, "
            "which is the control separating 'the gate changed the picture' from "
            "'the new plumbing changed the picture'."
        ),
    ),
    "STREHL_ALIGN_EDGES_OUT": Declared(
        kind="diagnostic",
        default="unset (nothing is written)",
        verified="code",
        evidence=(
            "align_cmd.rs run(): `if let Some(report) = "
            "std::env::var_os(rotation::EDGES_OUT_ENV)` -- unset skips the block. "
            "Set, `strehl align` writes align-rotation.rs EdgeReport JSON: the "
            "rebased per-frame placements, every component edge's residual "
            "against the solve, and each held-out edge's residual against the "
            "training solve. The sidecar is written exactly as without it. Read "
            "by `strehl align` only, never by the merge."
        ),
        note=(
            "Survey item Q2 (2026-11-28): the pair-residual record for comparing "
            "rotation arms. Record: experiments/q2-rotation-2026-11-28/."
        ),
    ),
    "STREHL_ALIGN_ROTATION": Declared(
        kind="control",
        default="free (the ordinary solve, on its ordinary code path)",
        verified="code",
        evidence=(
            "align-rotation.rs rotation_from_env(): NotPresent -> "
            "RotationModel::Free; `free`/`off`/empty -> Free; `zero`, `linear`, "
            "`drift=<w>` -> the constrained arms; anything else is an error. "
            "strehl-core align.rs solve_global_in_component_with_rotation() "
            "returns solve_global_in_component() unchanged for Free (unit test "
            "free_is_bit_identical_to_the_ordinary_solve). Read by `strehl "
            "align` and by the merge's own solve (finish_measured_map); hashed "
            "into solve_config_key only when set, so unset keys and cached maps "
            "are unchanged."
        ),
        note=(
            "Survey item Q2 (2026-11-28): constrain the global solve's rotation "
            "to zero or a linear drift in plane index, to test the V-shaped "
            "rotation the dragonfly solve shows. A research arm; off is right "
            "because no arm has been shown to place frames better where the "
            "merge consumes them. Record: experiments/q2-rotation-2026-11-28/."
        ),
    ),
    "STREHL_ALIGN_TILES": Declared(
        kind='quality',
        default='on (infocus: the in-focus solve, kept when it beats the ordinary map on a held-out census)',
        verified='measured',
        backend='any',
        evidence=(
            'align-infocus.rs enabled(): unset, empty, `infocus`, `in-focus` or '
            '`on` -> true (default since 2026-12-04); `off` or `ladder` -> false; '
            'anything else is an error. Off, align_cmd.rs load_or_solve_observed() '
            'uses the ordinary key and sidecar exactly as before and '
            'infocus::hash_into adds nothing. On, the ordinary map is solved or read '
            'under its own key, then infocus::solve measures translations on '
            'in-focus, glint-masked tiles (surveys read from the follower\'s journal '
            'where it made them), solves an information-weighted track, and keeps '
            'whichever of it and the ordinary map scores lower on a held-out census. '
            'MEASURED: the build with it `off` writes the same bytes as the build '
            'before the default.'
        ),
        note=(
            'Specular-subject plan GA (2026-12-04). MEASURED: scarab census span 4 '
            '0.26 px against 0.42, placement-check median frame rms 0.131 against '
            '0.282; wing 0.144 against 0.184. Rule 51: costs a closing render (no '
            'cached map) the tile pass; a later render reads the cached map and pays '
            f'nothing. Record: experiments/specular-subject-impl-2026-12-04/README.md (section Performance)'
        ),
    ),
    "STREHL_ALIGN_INFOCUS_FLOOR": Declared(
        kind='control',
        default='4 (a cell is content only when its survey energy is over 4 x the band\'s noise energy)',
        verified='code',
        backend='any',
        evidence=(
            'align-infocus.rs tuning_from_env(): a positive multiple of '
            'noise_energy(), the band\'s analytic energy for unit noise (0.0566; '
            'measured quiet cells read 0.0599 to 0.0602); anything else is an '
            'error. Read only when STREHL_ALIGN_TILES is on, and hashed into the '
            'in-focus sidecar key only then.'
        ),
        note=(
            'Without it a cell of noise alone was "in focus" at its own best, and '
            '92.6 % of the scarab\'s tiles were fitted only to fail significance '
            '(tile fits 526 thread-seconds, 54 with the floor; census unchanged '
            f'within 0.01 px). Record: experiments/specular-subject-impl-2026-12-04/README.md (section Performance)'
        ),
    ),
    "STREHL_ALIGN_CAP": Declared(
        kind='control',
        default="unset (8 x the outlined subject's median, not below 0.02 of full scale)",
        verified='code',
        backend='any',
        evidence=(
            'align-infocus.rs tuning_from_env(): a fraction of full scale in (0, '
            '1]; anything else is an error. Read only when STREHL_ALIGN_TILES is '
            'on, and hashed into the in-focus sidecar key only then.'
        ),
        note=(
            'GA: the level above which alignment samples are capped and glints '
            'masked. Arms 0.08 and 0.25 measured worse than the subject rule on the '
            'scarab.'
        ),
    ),
    "STREHL_ALIGN_GLINTS": Declared(
        kind='control',
        default='mask (zero weight within 6 px of a capped sample)',
        verified='code',
        backend='any',
        evidence=(
            'align-infocus.rs tuning_from_env(): `mask` or `keep`; anything else is '
            'an error. Read only when STREHL_ALIGN_TILES is on, and hashed into the '
            'in-focus sidecar key only then.'
        ),
        note=(
            'GA arm: `keep` scored 0.726 px against 0.507 with the mask (scarab, '
            'cap 0.25).'
        ),
    ),
    "STREHL_ALIGN_INFOCUS": Declared(
        kind='control',
        default='0.3 (a cell is in focus at 0.3 of its best energy through focus)',
        verified='code',
        backend='any',
        evidence=(
            'align-infocus.rs tuning_from_env(): a fraction in (0, 1); anything '
            'else is an error. Read only when STREHL_ALIGN_TILES is on, and hashed '
            'into the in-focus sidecar key only then.'
        ),
        note=(
            'GA tuning knob for the in-focus mask.'
        ),
    ),
    "STREHL_ALIGN_INFOCUS_ROTATION": Declared(
        kind='control',
        default='zero (rotation held at zero in the in-focus track)',
        verified='code',
        backend='any',
        evidence=(
            'align-infocus.rs tuning_from_env(): `zero` or `free`; anything else is '
            'an error. Read only when STREHL_ALIGN_TILES is on, and hashed into the '
            'in-focus sidecar key only then.'
        ),
        note=(
            'GA: the rotation arm of the in-focus track (Q2 found no rotation to '
            'fit).'
        ),
    ),
    "STREHL_ALIGN_SCALE": Declared(
        kind='control',
        default="auto (Chebyshev degree 3 kept if its held-out score is within 5 % of the track's)",
        verified='code',
        backend='any',
        evidence=(
            'align-infocus.rs tuning_from_env(): `auto`, `track` or `poly`; '
            'anything else is an error. Read only when STREHL_ALIGN_TILES is on, '
            'and hashed into the in-focus sidecar key only then.'
        ),
        note=(
            'GA: the scale model of the in-focus solve.'
        ),
    ),
    "STREHL_ALIGN_CHOICE": Declared(
        kind='control',
        default='census (the lower held-out census score wins)',
        verified='code',
        backend='any',
        evidence=(
            'align-infocus.rs tuning_from_env(): `census`, `infocus` or `ladder`; '
            'anything else is an error. Read only when STREHL_ALIGN_TILES is on, '
            'and hashed into the in-focus sidecar key only then.'
        ),
        note=(
            'GA: forces either map for comparisons.'
        ),
    ),
    "STREHL_ALIGN_CENSUS_PLANT": Declared(
        kind='diagnostic',
        default='unset (no plant)',
        verified='code',
        backend='any',
        evidence=(
            'align-infocus.rs tuning_from_env(): `frame:dx:dy` moves that frame of '
            "the ordinary map in the census only, and reports the planted edges' "
            'residuals. Read only when STREHL_ALIGN_TILES is on, and hashed into '
            'the in-focus sidecar key only then.'
        ),
        note=(
            'GA control: a 0.5 px plant on frame 60 reads back as -0.50 and +0.50 '
            'px on its two edges (scarab).'
        ),
    ),
    "STREHL_ALIGN_INFOCUS_REPORT": Declared(
        kind='diagnostic',
        default='unset (no report)',
        verified='code',
        backend='any',
        evidence=(
            'align-infocus.rs write_report(): a directory receives '
            'infocus-outcome.json, infocus-tiles.csv and infocus-tracks.csv; the '
            'map is the same with or without it. Read only when STREHL_ALIGN_TILES '
            'is on, and hashed into the in-focus sidecar key only then.'
        ),
        note=(
            'GA research record.'
        ),
    ),
    "STREHL_ALIGN_INFOCUS_STOP": Declared(
        kind='diagnostic',
        default='unset (the render continues)',
        verified='code',
        backend='any',
        evidence=(
            'align-infocus.rs: set, `strehl stack` stops with an error after the '
            'in-focus solve has printed its census. Read only when '
            'STREHL_ALIGN_TILES is on, and hashed into the in-focus sidecar key '
            'only then.'
        ),
        note=(
            'GA research arm for alignment-only variants.'
        ),
    ),
    "STREHL_HIGHLIGHT_SHIFT": Declared(
        kind='quality',
        default='fallback (a companion that fails the structure test is fused at its measured shift when trustworthy, else at zero)',
        verified='measured',
        backend='pyramid',
        evidence=(
            'highlight-fusion.rs shift_fallback(): unset, empty, `fallback` or `on` '
            '-> true (default since 2026-12-04): a failed structure test takes the '
            'measured shift when pixel_shift::Fit::se <= SHIFT_SE_MAX (0.15 '
            'photosite) and it is at most SHIFT_FALLBACK_MAX (0.5 photosite), else '
            'zero shift, and the summary counts both; `refuse` or `off` -> false and '
            'measure_shift returns its error exactly as before; another value is '
            'reported and falls back. MEASURED: `refuse` writes the same bytes as '
            'the build before the default.'
        ),
        note=(
            'Specular-subject plan GH1: planes whose dark content cannot register '
            'an 80x shorter companion are fused instead of left unfused. MEASURED on '
            'the green scarab: 182 of 182 planes fused against 94. Rule 51: the cost '
            'is the fusion of the planes it adds, at or under the per-plane cost the '
            f'default already paid. Record: experiments/specular-subject-impl-2026-12-04/README.md (section Performance)'
        ),
    ),
    "STREHL_GROUND_REGION": Declared(
        kind='quality',
        default='robust (on since 2026-12-09; `off` restores the first ground-region rule)',
        verified='measured',
        backend='any',
        evidence=(
            'strehl-edit finish-switches.rs ground_region_robust(): unset, empty, `robust` '
            'or `on` -> true; `off` -> false; anything else is reported and read as the '
            'default (on). Read in ground-key.rs ground_region/measure_ground_key (the '
            'desktop seed) and in strehl-cli tone-subject.rs measure_ground_region and '
            'tone-ground.rs Key::measure (the engine photograph). Off: byte-identical '
            'photographs (byte-freeze 5/5) and the same seeds. MEASURED 2026-12-09 (root, '
            'build 61a428e6e + flips): the new default photograph of s650 equals the timed robust '
            'arm pixel for pixel (STREHL_RESTORE_NOISE_GATE=off to isolate it); rule 51 on s650 '
            'GPU fold 19.84 -> 19.78 s, CPU fold 151.13 -> 152.02 s (medians of 3); desktop '
            'develop drag frame time p50 10.1 -> 1.0 ms, seeding 0.28 s once on opening.'
        ),
        note=(
            'fix-finish-2026-12-09 DEFAULT ON since 2026-12-09 after the review lane phase 2 '
            '(FLIP WITH CONDITIONS: faint subject light at codes 1-3 beside keyed ground goes to '
            'black, witness crops for the owner). (requirement: the ground renders pure '
            'black). Robust: floor scan p5..p25 past an under-black rim, union of ground '
            'pockets, largest >= 4 %, share >= 5 %. Seeds the key on the butterfly, striped '
            'scarab and life-size weevil where the first rule failed; ground at exactly 0 '
            'desktop 82/87/23 % -> 98/99/100 %, photograph 36/29/17 % -> 99/100/100 %, '
            'near-edge b0 kept >= 99.3 %. '
            f'Record: experiments/fixes-2026-12-09/finish.md, review.md, experiments/fixes-2026-12-09/README.md'
        ),
    ),
    "STREHL_DITHER": Declared(
        kind='control',
        default='off (8-bit codes rounded, no dither)',
        verified='code',
        backend='any',
        evidence=(
            'strehl-edit finish-switches.rs dither_on(): `tpdf` or `on` -> true, else off. '
            'Read by display-region.rs render_display_region_mode (the desktop view), '
            'image.rs render_region_sdr8, export.rs JPEG and export-preview.rs; dither.rs '
            'code8 is `(v * 255 + 0.5) as u8` (and `(v + 128) / 257`) when off.'
        ),
        note=(
            'fix-finish-2026-12-09: NOT a candidate on current evidence. Deterministic '
            'monochrome TPDF of one code, amplitude zero under half a code and over 254.5 so '
            'black and white are kept. Treads >= 8 px fall 17-41 % -> 2-6 % on five subjects, '
            'but the low-frequency quantisation error (the review lane estimator) is already at '
            'the noise floor without it on the owner masters; it adds 0.21 code rms. '
            'Record: experiments/fixes-2026-12-09/finish.md'
        ),
    ),
    "STREHL_GAIN_MAP": Declared(
        kind='control',
        default=(
            'on (since lane gain-map-on, 2026-12-16: the desktop offers "Both in one file" and the '
            'command line accepts `--gain-map`; `off` hides the choice and refuses the flag, the '
            'build before)'
        ),
        verified='code',
        backend='any',
        evidence=(
            'strehl-edit finish-switches.rs gain_map_offered(): unset, empty or `on` -> true; `off` '
            '-> false; anything else reported and read as on. Read by strehl-cli develop_cmd.rs, '
            'which refuses `--gain-map` when off, and by strehl-ui gain-map-marks.rs offered(): the '
            'Export station Range row, the marks files, the agent export. The engine writes a gain '
            'map only when ExportSettings::gain_map is set (avif-gainmap.rs); an export that does '
            'not choose it is byte-identical either way (tests/export-freeze.rs; MEASURED through '
            'the desktop batch in experiments/frontier-impl-2026-12-10/gain-map-on.md).'
        ),
        note=(
            'd6-gainmap: offers one AVIF with the SDR rendition as base and an ISO 21496-1 gain map '
            'to the HDR rendition. A new export format chosen per preset, not a pixel change, so '
            'on changes no existing export. Records: experiments/frontier-impl-2026-12-10/'
            'd6-gainmap.md, d6-gainmap-timing.md, gain-map-on.md'
        ),
    ),
    "STREHL_AVIF_EXIF": Declared(
        kind='quality',
        default='one-extent (on since lane avif-exif, 2026-12-14; `off` writes the Exif item in two extents)',
        verified='measured',
        backend='any',
        evidence=(
            'strehl-edit finish-switches.rs avif_exif_one_extent(): unset, empty, `one-extent` or '
            '`on` -> true; `off` -> false; anything else reported and read as on. avif.rs '
            'export_avif_job -> exif_item: on hands avif-serialize the Exif item already framed (4 '
            'zero bytes, then the TIFF block), which it stores as one iloc extent; off hands it the '
            'raw block, which it stores as two. tests/avif-container.rs (on) and '
            'tests/avif-exif-off.rs (off). MEASURED 2026-12-14 on real exports against candidate '
            '13: off byte-identical; on equal to the same file with the Exif item merged into one '
            'extent (8 bytes shorter), AV1 payload and Exif bytes identical, opens in ffmpeg 8.1.1.'
        ),
        note=(
            'avif-exif: a fault repair, on by default. ffmpeg 8.1.1 refuses an AVIF whose iloc gives '
            'an item more than one extent, so no Strehl AVIF export since 2026-11-21 opened in it. '
            'Container only; no pixel changes. The gain-map file has its own writer, always one '
            'extent, and does not read the switch. '
            'Record: experiments/frontier-impl-2026-12-10/avif-exif.md'
        ),
    ),
    "STREHL_HDR_GAMUT": Declared(
        kind='quality',
        default='blend (on since 2026-12-09; `off` clamps each channel to 0..peak)',
        verified='measured',
        backend='any',
        evidence=(
            'strehl-edit finish-switches.rs hdr_gamut_blend(): unset, empty, `blend` or '
            '`on` -> true; `off` -> false; anything else reported and read as on. avif.rs export_avif_job: hdr_gamut (gamut_map in the output '
            'space, scaled to the peak) before the PQ encode instead of the clamp. MEASURED '
            '2026-12-09: the twelve HDR AVIF cases of tests/export-freeze.rs moved and were '
            're-recorded; with the switch off all reproduce their previous bytes. Cost: +45 ms '
            'per 60 MP export (3.02 -> 3.06 s for the clamp-and-PQ loop, release, 5 reps).'
        ),
        note=(
            'fix-finish-2026-12-09 DEFAULT ON since 2026-12-09 (review lane phase 2: FLIP; hue '
            'error p95 falls from 9.4-25.1 to 5.2-6.2 degrees CIELAB). Hue-keeping blend of HDR '
            f'export light outside 0..peak. Record: experiments/fixes-2026-12-09/finish.md, experiments/fixes-2026-12-09/README.md'
        ),
    ),
    "STREHL_LANCZOS_CLAMP": Declared(
        kind='quality',
        default='on since 2026-12-09 (a Lanczos 3 resize is clamped; `off` unclamped; Mitchell, the default filter, never clamps)',
        verified='measured',
        backend='any',
        evidence=(
            'strehl-edit finish-switches.rs lanczos_clamp(): unset, empty or `on` -> true; '
            '`off` -> false; anything else reported and read as on. '
            'resample.rs resize_rgb: a Lanczos 3 resize goes through resize_clamped '
            '(each output held inside the min/max of its main-lobe source rectangle). MEASURED '
            '2026-12-09: 9504x6336 -> 2048 px 30 -> 62-85 ms, -> 4752 px 50 -> 118-133 ms '
            '(release, 5 reps); no export-freeze case uses Lanczos 3.'
        ),
        note=(
            'fix-finish-2026-12-09 DEFAULT ON since 2026-12-09 for the optional Lanczos 3 filter '
            '(review lane phase 2: FLIP): removes the dark rims beside glints. '
            f'Record: experiments/fixes-2026-12-09/finish.md, experiments/fixes-2026-12-09/README.md'
        ),
    ),
    "STREHL_TONE_GROUND": Declared(
        kind='quality',
        default='on (key: a dark ground is keyed to exactly black on a toned render)',
        verified='measured',
        backend='any',
        evidence=(
            'tone-ground.rs enabled(): unset, empty, `key` or `on` -> true (default '
            'since 2026-12-04); `off` -> false and apply_if_requested returns before '
            'measuring anything; anything else is an error. On a toned render the '
            'background is keyed to exactly black on the developed photograph '
            '(image_out.rs write_demosaiced_with_master_coverage and write_rgb_full, '
            'after development) when Key::measure finds a dark ground (median under '
            '1/128 of display white, at least 10 % of the frame); otherwise it says '
            'why and leaves the photograph alone. The linear master is never touched. '
            'MEASURED: `off` writes the same bytes as the build before the default.'
        ),
        note=(
            'Specular-subject plan GT1, a key measured from the picture: the capture '
            'outline cuts off claws and setae (scarab) and is a region of interest '
            'across the wing, so it cannot be a matte. The desktop\'s Develop and '
            'export start from the linear master and do not carry the key yet (the '
            'Develop backdrop "Clean to black" is the by-hand route). Never paired '
            'with STREHL_TONE_BODY by default. Rule 51: about 0 s. Record: '
            f'experiments/specular-subject-impl-2026-12-04/README.md (section Performance)'
        ),
    ),
    "STREHL_RESTORE_TILES": Declared(
        kind='control',
        default='whole (a tile with any merged sample over 0.8 of range is refused, as before)',
        verified='code',
        backend='pyramid',
        evidence=(
            'optical-restore.rs tiles_capped(): unset, empty or `whole` -> false; '
            'the masks are all None and masked() borrows each crop unchanged, so '
            'the spectra see the same values; `capped` keeps a hot tile whose '
            'near-clip mask (all four images and the merge, grown 4 px) covers at '
            'most 5 %, the masked samples replaced by each plane\'s median in every '
            'image alike; anything else is an error.'
        ),
        note=(
            'Specular-subject plan GR2: on the green scarab 162 to 170 of 200 '
            'restoration tiles held a glint and the fit fell back to another '
            'stack\'s stored cutoffs. Record: '
            'experiments/green-scarab-quality-2026-12-04/'
        ),
    ),
    "STREHL_RESTORE_GLINTS": Declared(
        kind='quality',
        default='carry (since 2026-12-05; `guard` is the old behaviour)',
        verified='measured',
        backend='pyramid',
        evidence=(
            'optical-restore.rs glints_carried(): `guard` or `off` -> false and '
            'the per-channel loop is the old one; unset, empty, `carry` or `on` (plan '
            'GR1) splits each '
            'channel\'s square-root samples at the root of 4 x the local body level '
            '(32 px block medians, 3 x 3 maximum), filters the capped part, adds the '
            'excess back and uses no guard; anything else is an error.'
        ),
        note=(
            'Specular-subject plan GR1. Record: '
            'experiments/specular-subject-impl-2026-12-04/README.md (third round)'
        ),
    ),
    "STREHL_GAMUT_KNEE": Declared(
        kind='quality',
        default='on (since 2026-12-05; `off` is the grey blend alone, as before)',
        verified='measured',
        evidence=(
            'image_out.rs gamut_knee_wanted(): unset, empty or `on` -> true; `off` -> false '
            'and Develop::gamut_knee stays None, so develop_pixel runs gamut_map(v) as '
            'before; with_gamut_knee() measures strehl_edit::lattice_limit (the desktop\'s '
            'own limit) on toned pictures only; measurement renders keep their clamp.'
        ),
        note=(
            'Specular-subject plan GT3, the engine half of the desktop\'s knee (record '
            'gt2-gt3-gu.md): on the scarab\'s elytra clipped channels 13.7 % -> 0.3 %, '
            'hue of the brightest 1 % within 0.23 degrees. Record: '
            'experiments/specular-subject-impl-2026-12-04/README.md (third round)'
        ),
    ),
    "STREHL_COLOUR_MATRIX": Declared(
        kind='control',
        default='daylight (the D65 matrix, as before)',
        verified='code',
        evidence=(
            'strehl-raw lib.rs matrix_interpolated(): unset, empty or `daylight` -> false '
            'and xyz_to_cam_rgb_with_source() is unchanged; `interpolate` returns '
            'Frame::interpolated_matrix() (illuminant A and D65 in inverse colour '
            'temperature at the as-shot white) when the decoder offers both.'
        ),
        note=(
            'Survey Q44 / plan GT3. Off by default: which matrix is closer needs a colour '
            'target under the rig\'s lamps. Record: '
            'experiments/specular-subject-impl-2026-12-04/README.md (third round)'
        ),
    ),
    "STREHL_FUSION_PRIOR_CAP": Declared(
        kind='control',
        default='6 (the surface prior\'s widest window, frames)',
        verified='code',
        backend='pyramid',
        evidence=(
            'merge_cmd/depth-guide.rs prior_cap(): unset -> PRIOR_CAP 6; a number 1 to 30 '
            'otherwise; read only under STREHL_FUSION=prior or surface.'
        ),
        note='Experiment knob for GS2 (specular-subject plan).',
    ),
    "STREHL_RESTORE_GLINTS_CAP": Declared(
        kind='control',
        default='4 (the carried layer starts at 4 x the local body level)',
        verified='code',
        backend='pyramid',
        evidence=(
            'optical-restore.rs body_cap(): unset -> BODY_CAP 4; a number 1 to 64 '
            'otherwise; read only when STREHL_RESTORE_GLINTS carries.'
        ),
        note='Experiment knob for GR1.',
    ),
    "STREHL_HIGHLIGHT_CEILING": Declared(
        kind='control',
        default='image (the develop ceiling raised by the smallest fused ratio, as before)',
        verified='code',
        evidence=(
            'highlight-fusion.rs ceiling_factor(): unchanged unless a plane was left on '
            'the base exposure, which is then logged; `guarded` keeps the ceiling at the '
            'base pin in that case (plan GH3).'
        ),
        note=(
            'Specular-subject plan GH3. No stack in hand leaves a pinned plane '
            'unfused under GH1. Record: '
            'experiments/specular-subject-impl-2026-12-04/README.md (third round)'
        ),
    ),
    "STREHL_PLACEMENT_CHECK_GLINTS": Declared(
        kind='control',
        default='keep (every tile registered, as before)',
        verified='code',
        evidence=(
            'placement-check.rs exclude_glints(): unset, empty or `keep` -> false; '
            '`exclude` skips a tile when the merged result or the frame reaches 0.75 '
            'of the pin within 9 px; an error unless STREHL_PLACEMENT_CHECK is on.'
        ),
        note=(
            'Next-work item 1 (2026-12-05): GH1\'s placement rise was glints scored '
            'as placement. Record: '
            'experiments/specular-subject-impl-2026-12-04/README.md (third round)'
        ),
    ),
    "STREHL_GUIDE_ALIGN": Declared(
        kind="control",
        default="off (the ordinary solve, on its ordinary code path)",
        verified="measured",
        evidence=(
            "guide-align.rs enabled()/parse_switch(): NotPresent, empty, `off` or "
            "`0` -> false; `on`/`1` -> true; anything else is an error. Off, "
            "align_cmd.rs solve_map_observed() and run_with_frames() build no "
            "guide Session, pass no frame hook to measure_ladder_streaming_hooked "
            "(None is the ordinary ladder) and call finish_measured_map(); "
            "extend_key() returns the solve key unchanged. MEASURED: on "
            "stack-1795860804269-14989 the default sidecar and the default render "
            "are byte-identical to the build before (record)."
        ),
        note=(
            "Survey item N3 (2026-11-29): guide frames (stopped-down exposures "
            "recorded in <stack>/guide/guide.json) as nodes of the global solve, "
            "each plane with direct edges to the guide frames near it in focus on "
            "its own sharp tiles. Record: experiments/n3-guide-align-2026-11-29/."
        ),
    ),
    "STREHL_GUIDE_FRAMES": Declared(
        kind="control",
        default="unset (the stack's own guide/guide.json, if any)",
        verified="code",
        evidence=(
            "guide-frames.rs record_path(): unset or empty -> "
            "<stack>/guide/guide.json if it is a file, else no guide frames; set "
            "-> that guide.json (or <folder>/guide.json), which must exist. Read "
            "only behind STREHL_GUIDE_ALIGN or STREHL_GUIDE_REPORT."
        ),
        note="N3: names a guide record kept outside the capture.",
    ),
    "STREHL_GUIDE_SWEEP": Declared(
        kind="control",
        default="both (every recorded guide frame)",
        verified="code",
        evidence=(
            "guide-align.rs tuning_from_env(): NotPresent/empty/`both` -> "
            "Sweep::Both; `before`, `after` select by the record's `when`; "
            "anything else is an error; a sweep that selects nothing is an "
            "error. Read only behind STREHL_GUIDE_ALIGN or STREHL_GUIDE_REPORT."
        ),
        note="N3: which guide sweeps enter the guided solve.",
    ),
    "STREHL_GUIDE_WINDOW": Declared(
        kind="control",
        default="600 focus units (DEFAULT_WINDOW)",
        verified="code",
        evidence=(
            "guide-align.rs tuning_from_env(): number_env(GUIDE_WINDOW_ENV, "
            "DEFAULT_WINDOW), a finite number > 0. A plane pairs with a guide "
            "frame within this many focus units. Read only behind "
            "STREHL_GUIDE_ALIGN or STREHL_GUIDE_REPORT."
        ),
        note="N3: the guide frame's depth of field at f/22 (survey section 3.10).",
    ),
    "STREHL_GUIDE_SHARP": Declared(
        kind="control",
        default="0.5 (DEFAULT_SHARP)",
        verified="code",
        evidence=(
            "guide-align.rs tuning_from_env(): number_env(GUIDE_SHARP_ENV, "
            "DEFAULT_SHARP), finite and >= 0; sharp_mask() admits a tile when the "
            "plane's band energy is at least this fraction of the tile's best "
            "over the stack (0: every tile). Read only behind STREHL_GUIDE_ALIGN "
            "or STREHL_GUIDE_REPORT."
        ),
        note="N3: the sharp-tile gate of the plane-to-guide edges.",
    ),
    "STREHL_GUIDE_GRID": Declared(
        kind="control",
        default="24x16 (DEFAULT_GRID)",
        verified="code",
        evidence=(
            "guide-align.rs tuning_from_env(): NotPresent -> DEFAULT_GRID; "
            "`<columns>x<rows>`, each 2..=64, else an error. The guide edges' "
            "fine tile grid; the ladder keeps its own. Read only behind "
            "STREHL_GUIDE_ALIGN or STREHL_GUIDE_REPORT."
        ),
        note="N3: a denser grid gives each plane enough in-focus tiles.",
    ),
    "STREHL_GUIDE_REPORT": Declared(
        kind="diagnostic",
        default="unset (nothing is measured or written)",
        verified="code",
        evidence=(
            "align_cmd.rs run_with_frames(): `std::env::var_os(GUIDE_REPORT_ENV)` "
            "unset -> no guide Session unless STREHL_GUIDE_ALIGN is on. Set, "
            "`strehl align` measures the guide edges and writes the arms report "
            "(guide-align.rs write_report()); the sidecar is the one "
            "STREHL_GUIDE_ALIGN alone decides. Read by `strehl align` only."
        ),
        note="N3: held-out, consistency, placebo and plant record for comparing arms.",
    ),
    "STREHL_GUIDE_PLACEBO": Declared(
        kind="control",
        default="off (guide frames at their recorded positions)",
        verified="code",
        evidence=(
            "guide-align.rs tuning_from_env(): NotPresent/empty/`off` -> offset 0; "
            "`offset:<units>` adds that to every guide frame's recorded position; "
            "anything else is an error. Hashed into the guided solve key."
        ),
        note="N3 placebo: guide frames paired with the wrong planes.",
    ),
    "STREHL_GUIDE_PLANT": Declared(
        kind="control",
        default="unset (no plant)",
        verified="code",
        evidence=(
            "guide-align.rs plant_from_env(): unset -> None; `ppm:mrad:dx:dy` -> "
            "every guide edge is measured a second time against guide frames "
            "warped by that similarity, for the report's recovery check only; "
            "the solve and sidecar never read the planted edges."
        ),
        note="N3 control: a known transform the guide edges must read back.",
    ),
    "STREHL_ALIGN": Declared(
        kind="control",
        default="on (registration runs)",
        verified="measured",
        evidence=(
            "MEASURED, AND IT CORRECTED THIS ENTRY. `align_enabled()` at "
            "align_cmd.rs:941-949 is `match std::env::var(ALIGN_ENV) { Ok(v) => "
            "!matches!(v.trim().to_ascii_lowercase().as_str(), \"0\"|\"off\"|"
            "\"false\"|\"no\"), Err(_) => true }` -- unset falls in the "
            "`Err(_) => true` arm, so registration is ON. Confirmed by running "
            "ONE binary (target/release/strehl.exe, built 2026-08-26 13:52) "
            "twice over bee-3-cpl --limit 3 with identical flags, differing "
            "only in the variable. Unset printed `alignment : ON (sidecar), "
            "reference frame 1, 3 placed / 0 refused`; STREHL_ALIGN=off printed "
            "`alignment : OFF -- frames are combined unregistered. M86 measured "
            "232.7 px of drift on bee-3-cpl.` The two renders differ (SHA-256 "
            "D9BE3CEC..3BBA564F unset against 00E70E4B..C2ABAC14 off), so unset "
            "is demonstrably not off. Same binary both arms, so no cross-build "
            "hazard applies. A second read at align_cmd.rs:1338 gives the value "
            "`zoom` a third meaning (fit the cover scale but apply nothing "
            "else), which is why the default is stated as an arm and not a bool."
        ),
        note=(
            "Selects the alignment arm. THIS ENTRY WAS DECLARED `off` AND WAS "
            "WRONG -- the same shape as the STREHL_PHOTOMETRIC defect this "
            "file's header was written about: a plausible-sounding default that "
            "nobody read the resolving expression for, trusted by a script that "
            "trusts declarations. It mattered more than PHOTOMETRIC's did, "
            "because it described the product's REGISTRATION -- the stage that "
            "makes a focus stack a focus stack rather than an average of "
            "misaligned frames -- as off by default, on a subject where turning "
            "it off genuinely costs 232.7 px of drift. Nothing in the SHIPPED "
            "PRODUCT was broken by it: alignment was running the whole time. "
            "The DECLARATION was broken, which is bad in one specific way -- "
            "this file is what the project reads to find out what it ships, so "
            "a wrong row here is a wrong answer to the only question the file "
            "exists to answer, and it is wrong with the script's blessing."
        ),
    ),
    "STREHL_SMOOTH": Declared(
        kind="control",
        default="built-in (DEFAULT_SMOOTH_LAMBDA)",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: `apply_smooth_env()` at align_cmd.rs:584 "
            "opens `match std::env::var(\"STREHL_SMOOTH\")` at :585 whose FIRST "
            "arm is `Err(_) => DEFAULT_SMOOTH_LAMBDA` (:586) -- unset is the "
            "built-in lambda, not zero. `off` maps to 0.0 at :587, and the "
            "guard `if lambda <= 0.0 { return; }` at :599-601 then leaves "
            "`opts` untouched, so `off` also suppresses the huber read below it."
        ),
        note=(
            "Warp-field smoothness lambda override. Its own doc comment defends "
            "the prior as 'a strictly better registration at the span the merge "
            "selects across, at no cost' -- not as a sharpness fix."
        ),
    ),
    "STREHL_SMOOTH_HUBER": Declared(
        kind="control",
        default="built-in (DEFAULT_SMOOTH_HUBER_PX)",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: align_cmd.rs:603 `match "
            "std::env::var(\"STREHL_SMOOTH_HUBER\")` closes on `Err(_) => "
            "Some(DEFAULT_SMOOTH_HUBER_PX)` at :610, so unset is the built-in "
            "threshold. NOT INDEPENDENT OF STREHL_SMOOTH: this read sits after "
            "the `if lambda <= 0.0 { return; }` guard at :599, so with "
            "STREHL_SMOOTH=off it is never reached at all. A set value that "
            "does not parse, or is non-finite or <= 0, silently becomes None "
            "via `.ok().filter(..)` at :608-609 rather than failing."
        ),
        note=(
            "Huber threshold, in pixels, for the smoothness term. Registered in "
            "SOLVE_ENV (align_cmd.rs:993) so it lands in the alignment cache "
            "key; that list's own comment warns that extending "
            "`apply_smooth_env` without adding the variable there reopens the "
            "defect `solve_config_key` exists to close."
        ),
    ),
    "STREHL_CACHE_DIR": Declared(
        kind="control",
        default="platform default",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: `cache_root()` at align_cmd.rs:1065 is "
            "`std::env::var_os(\"STREHL_CACHE_DIR\").map(PathBuf::from)"
            ".unwrap_or_else(..)`, so unset takes the fallback branch -- "
            "%LOCALAPPDATA%\\strehl\\warpmaps on Windows, "
            "$XDG_CACHE_HOME/strehl/warpmaps elsewhere, then the temp dir."
        ),
        note="Alignment sidecar cache location. Infrastructure, not quality.",
    ),
    "STREHL_PYRAMID_MEAN_COARSE": Declared(
        kind="control",
        default="0 (no Laplacian band averaged; base band is a mean regardless)",
        verified="measured",
        evidence="pyramid.rs (MEAN_COARSE_ENV, DEFAULT_MEAN_COARSE, "
        "mean_coarse_default); applied in the band loop, tested by "
        "averaging_the_coarse_bands_is_not_the_same_merge",
        note=(
            "How many of the COARSEST Laplacian bands the pyramid merge "
            "averages instead of selecting. Built to answer ORCH's registered "
            "criteria on the far-field bowl, measured on a 4-rung ladder over "
            "flower-bud-with-background-fern-cpl, and DELIBERATELY LEFT AT 0. "
            "Off is the right default and it was measured, not assumed: "
            "criterion (a), the bowl, ALREADY PASSES at 0 -- the residual bowl "
            "is +191 DN at d=550, which is +0.35 of 255 at ORCH's operating "
            "point against their 1.00 bar -- while every rung that closes the "
            "bowl further fails criterion (b), retaining only 44.3% (mc=2) and "
            "25.2% (mc=3) of the mid-field win against an 88.6% bar. ORCH "
            "pre-registered the response to exactly that outcome: report it as "
            "a failure and do not ship. mc=1 is a genuine trade rather than an "
            "improvement (better than mc=0 on every row from d=2 to d=90, "
            "worse by 142-194 DN across d=112-225) and is left available. "
            "ORCH's much larger measured bowl came from a toned+sRGB pair "
            "whose blend arm carried a collapsed black point; on untoned "
            "linear renders the control arm's rows transfer at 1.40x and the "
            "blend arm's at 4.79x, a 3.42x discriminating ratio. "
            "COMMISSIONED: rung 0 is byte-identical (SHA-256 84A4661D...D655C) "
            "to the render made before this knob existed, so the default "
            "cannot move a byte, and rungs 1-3 all differ from it, so the env "
            "var demonstrably reaches pixels. Full ladder and both instruments "
            "in docs/research/BUILD-BLEND.md and experiments/BUILD-BLEND/."
        ),
    ),
    "STREHL_PYRAMID_WORKERS": Declared(
        kind="control",
        default="solved from the memory budget alone",
        verified="measured",
        evidence="merge_cmd.rs (BAND_WORKERS_ENV, band_workers); "
        "MEMORY_BUDGET_BYTES at stack.rs:50",
        note=(
            "Worker count for the pyramid merge's fold. Unset it is "
            "min(MEMORY_BUDGET_BYTES / per-worker bytes, frames) -- 5 on the "
            "205-frame flower stack at 1070 MB per worker against the 6144 MB "
            "budget. Infrastructure, not quality: it chooses how the fold is "
            "partitioned and nothing else. IT NONETHELESS MOVES THE OUTPUT "
            "BYTES, which was measured rather than assumed and is the reason "
            "this entry exists in the shape it does: float addition is not "
            "associative and `BandMerge::absorb` sums the per-worker "
            "accumulators, so a different worker count is a different "
            "reduction order. On flower-bud-alone-cpl, 2 workers against 7 "
            "differ on 0.2573% of pixels at max |delta| = 1 DN with ZERO "
            "pixels above 1 DN -- last-bit rounding, against a control on the "
            "same pair of images (the two backends) of 99.9895% of pixels and "
            "a mean of 1820 DN. Because of this, the default deliberately does "
            "NOT consult available_parallelism(): every input to it is a "
            "property of the build and the stack, never of the host, so the "
            "shipped default merge is reproducible across machines. Setting "
            "this variable therefore leaves the byte-freeze net; that is what "
            "it is for."
        ),
    ),
    "STREHL_CAPTURES": Declared(
        kind="control",
        default="unset",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: byte-freeze.rs:739 is `if let Some(p) = "
            "std::env::var_os(\"STREHL_CAPTURES\")`, so unset takes no branch "
            "and the net has no corpus to check against."
        ),
        note="Points the byte-freeze net at the corpus. Test infrastructure.",
    ),
    "STREHL_FOURSHOT_CAPTURES": Declared(
        kind="control",
        default="unset (D:\\StrehlCaptures, if it is there)",
        verified="code",
        evidence=(
            "crates/strehl-cli/tests/byte-freeze.rs capture_library(): `std::env::var_os(FOURSHOT_ENV)` "
            "None -> DEFAULT_FOURSHOT_LIBRARY; no directory there -> the four-shot rows are skipped "
            "loudly, or fail under STREHL_FREEZE_REQUIRE=1."
        ),
        note="Points the byte-freeze net's four-shot rows at their captures. Test infrastructure.",
    ),
    "STREHL_FREEZE_REQUIRE": Declared(
        kind="control",
        default="unset (a missing corpus SKIPS)",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: byte-freeze.rs:800-802 is "
            "`std::env::var(\"STREHL_FREEZE_REQUIRE\").map(..).unwrap_or(false)` "
            "-- unset is `false`, i.e. absent captures skip rather than fail."
        ),
        note=(
            "Forces the byte-freeze net to fail rather than skip when captures "
            "are absent. Unset means a missing corpus SKIPS - so a green "
            "byte-freeze run does not by itself mean the net ran."
        ),
    ),
    # ---------------- diagnostic ----------------
    "STREHL_ONLY_FRAME": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: ONLY_FRAME_ENV is declared at "
            "merge_cmd.rs:1709 and read at :1731 as `let Ok(raw) = "
            "std::env::var(ONLY_FRAME_ENV) else { .. }`, so unset takes the "
            "else branch and no single-frame render happens. A set value that "
            "is not a frame index PANICS at :1737 rather than falling back -- "
            "the rigour this file asks for, already present here."
        ),
        note=(
            "Renders one frame with no election. TRAP: it changes the digest, so "
            "the alignment sidecar is rejected and alignment re-solves."
        ),
    ),
    "STREHL_DUMP_ELECTION": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: ELECTION_ENV at merge_cmd.rs:2346, read "
            "at :2365 as `let raw = std::env::var(ELECTION_ENV).ok()?` -- the "
            "`?` returns None when unset, so nothing is dumped. (The cited line "
            "had drifted from :1839; the const is the durable anchor.)"
        ),
        note=(
            "Dumps the pass-one winner field. The elected frame index IS a depth "
            "ordering, which is what BUILD-HALO's depth-coherence silhouette is "
            "built on (017e7c6). Also available as --election-map."
        ),
    ),
    "STREHL_DUMP_NEFF": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: NEFF_ENV at merge_cmd.rs:2426, read at "
            ":2612 as `let raw = std::env::var(NEFF_ENV).ok()?` -- None when "
            "unset. (Cited line had drifted from :1919.)"
        ),
        note="Dumps the n_eff map. Env twin of a flag.",
    ),
    "STREHL_DUMP_MERGE_STATE": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: DUMP_ENV at merge_cmd/dump.rs:42, read "
            "at :50 as `let raw = std::env::var(DUMP_ENV).ok()?` -- None when "
            "unset."
        ),
        note="Dumps merge internals.",
    ),
    "STREHL_BIMODAL_DUMP": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: BIMODAL_DUMP_ENV at merge_cmd.rs:1950, "
            "read at :1953 as `std::env::var_os(BIMODAL_DUMP_ENV)"
            ".map(std::path::PathBuf::from)` -- None when unset, so no path and "
            "no dump. (Cited line had drifted from :1443.)"
        ),
        note="Dumps the through-focus bimodality statistic.",
    ),
    "STREHL_WARPMAP": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: WARPMAP_ENV at merge_cmd.rs:2280, read "
            "at :2297 as `let Some(explicit) = std::env::var_os(WARPMAP_ENV) "
            "else { .. }` -- unset takes the else branch. (Cited line had "
            "drifted from :1773.)"
        ),
        note="Dumps the per-frame warp field.",
    ),
    "STREHL_FIX_HALO_DELTA": Declared(
        kind="diagnostic",
        default="built-in DELTA (and the stage reading it is gated off)",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ, AND THE DECLARED `off` WAS IMPRECISE: "
            "DELTA_ENV at merge_cmd/halo.rs:85 is read at :124-128 as "
            "`std::env::var(DELTA_ENV).ok().and_then(|v| v.trim()"
            ".parse::<u16>().ok()).unwrap_or(DELTA)` -- unset resolves to the "
            "built-in DELTA constant, NOT to nothing. The product-level "
            "behaviour is still 'no delta image written', but for a different "
            "reason than this row used to give: the whole stage is gated off by "
            "STREHL_FIX_HALO (halo.rs:113, `Err(_) => false`), which is itself "
            "estimator-only. DEFECT WORTH NAMING: `.unwrap_or(DELTA)` swallows "
            "a malformed value silently, so STREHL_FIX_HALO_DELTA=abc renders "
            "at the default delta while the operator believes they moved it. "
            "That is the pattern main.rs:649 bans for --photometric ('neither "
            "can mean ON by accident'). Low stakes because the switch is "
            "diagnostic and doubly gated, but it is the same shape."
        ),
        note="Writes the halo correction's delta image, for inspection.",
    ),
    # ---- previously UNDECLARED; declared 2026-08-26 after reading each
    # ---- resolving expression. An undeclared switch is one nobody has decided
    # ---- the default for, which is how this file's header says three measured
    # ---- fixes shipped turned off.
    "STREHL_COVER": Declared(
        kind="control",
        default="on (the coverage fit is applied)",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: COVER_ENV at align_cmd.rs:936, read at "
            ":1317-1324 as `let skip_fit = std::env::var(COVER_ENV).map(|v| "
            "matches!(.., \"0\"|\"off\"|\"false\"|\"no\")).unwrap_or(false)` -- "
            "unset gives `skip_fit = false`, so the fit RUNS. Note the "
            "inversion: the variable names the thing it can turn OFF, so "
            "`STREHL_COVER=0` skips the fit. Its own doc comment at :930 states "
            "'the coverage enlargement, which is **on** by default', and the "
            "banner from an unset run agrees -- the pencil-steep-angle-cpl "
            "render printed `coverage : field of view scaled to 0.9954 so that "
            "EVERY frame covers every pixel`."
        ),
        note=(
            "Skips only the cover fit, keeping the identical solve, per-frame "
            "warp and merge. Its own comment insists this is a MEASUREMENT "
            "CONTROL and not a shipping option, because a render made with it "
            "has edge pixels no frame covers; anything measured through it must "
            "stay well inside the frame. Distinct from STREHL_ALIGN=off, which "
            "removes registration entirely and lands ghosting in the band under "
            "test."
        ),
    ),
    "STREHL_HIGHLIGHT_KNEE": Declared(
        kind="quality",
        default="on (knee at 0.60 of the container ceiling)",
        verified="measured",
        evidence=(
            "RESOLVING EXPRESSION READ AND A/B MEASURED: KNEE_ENV at "
            "highlight.rs:113; `knee()` "
            "at :151 is a OnceLock whose initialiser opens `match "
            "std::env::var(KNEE_ENV)` at :152 with FIRST arm `Err(_) => "
            "Some(DEFAULT_KNEE)` at :153 -- unset is ON at the built-in knee, "
            "not off. DEFAULT_KNEE = 0.60 (highlight.rs:131). `off` or `0` "
            "yields None, which the doc records as 'the state the render was in "
            "before this module existed'. A set value outside (0,1) warns on "
            "stderr and falls back to 0.60 rather than failing."
        ),
        note=(
            "Chroma roll-off near the highlight container ceiling. ON BY "
            "DEFAULT BECAUSE IT IS A DEFECT FIX, per the module doc at "
            "highlight.rs:107. The 0.60 knee is anchored on the corpus's "
            "unsaturated stacks rather than tuned to the residual, so stacks "
            "that never approach saturation are bit identical with margin -- "
            "the module's own placebo arm. REACH ON THE DEFAULT BACKEND IS "
            "MEASURED, not argued: one binary (target/release/strehl.exe, built "
            "2026-08-26 13:52), dry-erase-marker-head-cpl (the corpus's worst "
            "clipper, chosen because the module's own null says an unsaturated "
            "stack MUST come back identical and so could not tell reach from "
            "no-op), --srgb --auto-exposure --limit 6, default pyramid backend, "
            "differing only in the variable: unset gave SHA-256 1CED2444.."
            "B8B36013 and STREHL_HIGHLIGHT_KNEE=off gave 7876A8DC..7C67D810. "
            "The stage therefore reaches pixels on the path that ships."
        ),
    ),
    "STREHL_VEIL_DISPERSION": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        backend="estimator",
        evidence=(
            "RESOLVING EXPRESSION READ: merge_cmd.rs:3600-3602, "
            "`std::env::var(\"STREHL_VEIL_DISPERSION\").map(|v| v != \"0\" && "
            "!v.is_empty()).unwrap_or(false)` -- unset is false. BACKEND: the "
            "read sits inside fn run_estimator (defined :2680), not run_pyramid "
            "(:4341), so the shipping default backend never reaches it."
        ),
        note=(
            "Diagnostic arm of the veil stage. Its own comment states why it is "
            "off and must stay off: debiasing by the OBSERVED spread is the "
            "right diagnosis of the far-field lift and the WRONG OPERATOR at a "
            "veiled pixel, because the observed spread there is mostly the veil "
            "signal itself. Off is a decision, not neglect."
        ),
    ),
    "STREHL_CONFIDENCE_MAP": Declared(
        kind="diagnostic",
        default="off",
        verified="measured",
        evidence=(
            "RESOLVING EXPRESSION READ AND MEASURED. CONFIDENCE_ENV at "
            "merge_cmd.rs:4273, read at :4280 as `let raw = "
            "std::env::var(CONFIDENCE_ENV).ok()?` -- None when unset. MEASURED "
            "on one binary over bee-3-cpl: with the flag the run wrote a "
            "3516x2344 u16 map and partitioned every pixel (graded 8241504 + "
            "saturated 0 + unreached 0 = 8241504); with and without the flag "
            "the RENDERED IMAGE was SHA-256 identical, which is the property "
            "that makes it safe as a diagnostic -- asking for the artifact "
            "cannot change the picture."
        ),
        note=(
            "Env twin of --confidence-map. Emits the per-pixel centrality rank "
            "on the DEFAULT pyramid backend: for each pixel, how far the merged "
            "value sits from the middle of the observation cloud that produced "
            "it, in milli-units. OFF IS THE RIGHT DEFAULT ON COST, NOT ON "
            "DOUBT: it costs a second full traversal of every frame (85.8 s "
            "against the fold's 148.2 s on bee-3-cpl), so it roughly halves "
            "throughput for an artifact most renders do not need. Not `quality` "
            "-- it writes a file and provably does not touch the image."
        ),
    ),
    "STREHL_CONFIDENCE_DEBUG": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        evidence=(
            "RESOLVING EXPRESSION READ: merge_cmd.rs:5091, `let debug_dir = "
            "std::env::var(\"STREHL_CONFIDENCE_DEBUG\").ok()` -- None when "
            "unset, and the debug branch is taken only for Some(dir)."
        ),
        note=(
            "MEASUREMENT SCAFFOLDING, deliberately retained. Set to a directory "
            "to have the confidence pass emit all five candidate statistics "
            "(dmin, dsharp, spread, centrality, withinfrac) from ONE traversal, "
            "which is how centrality was chosen over the other four rather than "
            "asserted: on the known veiled tarsus in bee-3-cpl at matched "
            "subject contrast, dmin 0.848 / dsharp 0.909 / spread 0.911 all "
            "read the KNOWN merge failure as MORE confident, and only "
            "centrality (1.453) read it as worse. Kept so a verifier can re-run "
            "the comparison instead of taking that on trust."
        ),
    ),
    "STREHL_DEFECT": Declared(
        kind="control",
        default="off",
        verified="measured",
        backend="pyramid",
        evidence=(
            "RESOLVING EXPRESSION READ AND THREE ARMS MEASURED ON ONE PINNED "
            "BINARY. stack.rs:884 `match std::env::var(\"STREHL_DEFECT\")` "
            "closes on `Err(_) => false` at :895, and that false falls through "
            "to `Ok(DefectRequest::Off)` at :906, so unset is OFF by an "
            "explicit branch rather than by a fallback. `\"off\"` returns early "
            "at :886 and beats everything else that may be set; `\"on\"` at "
            ":887; ANY OTHER VALUE bails at :888 rather than degrading to off. "
            "MEASURED by experiments/BUILD-DEFECT/src/44-default-arms.ps1 "
            "against pin f30ffdf8, coffee-bean --limit 10, pyramid backend, "
            "identical flags, the variable the only difference: unset rendered "
            "E15D9ED90A1C36B4 and `on` rendered 8E4D18ED4A4E9B7F -- same length "
            "(197801290 bytes), different bytes, so the switch moves pixels and "
            "unset is demonstrably not `on`. POSITIVE CONTROL FOR THE READ "
            "ITSELF: STREHL_DEFECT=bogus exits 1 with 'is not a setting; it is "
            "\"on\" or \"off\"', which is what makes the pair interpretable -- "
            "without it, two differing renders still could not separate 'unset "
            "is off' from 'unset is some third thing'. The unset arm's own "
            "banner reads `defect map      : off (STREHL_DEFECT=off)`; the `on` "
            "arm reads 2/2 sites confirmed from 8 frames (not significant 0, "
            "too shallow 0, not stationary 0, unmeasurable 0) and corrects "
            "(3434, 2305) at -14.945% depth, p 0.0025. BACKEND: the correction "
            "is applied by stack.rs's `load_frame`, the PYRAMID loader; the "
            "estimator loads through `field_for`/`Scratch` and "
            "`merge_cmd::preflight_defect_backend_support` refuses an estimator "
            "run with a map configured rather than silently dropping it."
        ),
        note=(
            "DECLARED `control` UNDER PROTEST, AND THE PROTEST IS THE POINT. "
            "This is a measured quality correction -- it is not `control` "
            "because off is intrinsically right, it is `control` because ORCH "
            "has ruled it must not default on while its COORDINATE IS "
            "DISPUTED, and this file's own contract is that a switch held off "
            "must say out loud why. WHY OFF IS RIGHT TODAY: a second lane "
            "hunting the same mote read -0.78% at 1:1 where this lane reads "
            "-13.28% to -14.945%, a 17x disagreement, and THREE coordinates "
            "for one mote are in circulation ((3434,2305) quad, (7008,4450) "
            "master, 6776_4322). If the coordinate is wrong, default-on does "
            "not merely fail to correct -- this lane's own MANUFACTURE "
            "commissioning arm injects +8.64% to +16.44% at a clean site, i.e. "
            "it would stamp a defect into every frame on the default path, in "
            "a product whose owner has already rejected one round of output. "
            "WHAT MAKES IT SAFE ENOUGH TO SHIP AT ALL: the map only NOMINATES "
            "a site; the amplitude is fitted from the stack's own frames and "
            "the site must be confirmed there first, so a stale map cannot "
            "manufacture a defect it is required to observe. That guard has a "
            "measured zero -- 26 masters examined = 17 corrected + 9 skipped + "
            "0 failed, every skip 'not significant', never 'too shallow'. "
            "SUPPORTING MEASUREMENT ON DATA THAT NEEDS NO STATISTIC: on 256 "
            "usable flat fields the site reads -3.483% over its core (odd "
            "-3.470% / even -3.590% split-half) as a resolved ~30-quad disc "
            "against a +0.5% background, and the shipping SiteValidator reads "
            "-3.235% of that, ratio 0.93, so the instrument does not "
            "over-read. RETRACTION KEPT DELIBERATELY: this lane earlier "
            "asserted the sensor coordinate indexes a specific master pixel; "
            "it withdrew that, because the master domain is underpowered "
            "(local residual sd 2.2-4.7% against the effect sought). WHAT "
            "WOULD MOVE THIS TO `quality`: V-REVIEW confirming the coordinate "
            "against the flats, plus a powered master-domain measurement. Do "
            "not flip it to clear this check; the reason it is off is written "
            "above and it is not a scheduling problem. CONSISTENCY WITH THE "
            "FREEZE HARNESS, CHECKED RATHER THAN ASSUMED: byte-freeze.rs "
            "hardcodes STREHL_DEFECT=off in `Freeze::env()`, but every "
            "registry row also hardcodes `--merge estimator` in `argv`, so no "
            "freeze row can reach this code path at all -- the hardcode spells "
            "out the value those rows already render under (the RENDER_ENV "
            "header requires unset be a spelled-out VALUE, never an empty "
            "field) rather than suppressing a feature to keep a hash still. "
            "Harness and product therefore agree that unset means off. The day "
            "a pyramid row is added, that hardcode must become a registry "
            "column and that row WILL differ from today's bytes."
        ),
    ),
    "STREHL_DEFECT_MAP": Declared(
        kind="control",
        default="unset (no sidecar; the embedded per-body map is used)",
        verified="code",
        backend="pyramid",
        evidence=(
            "RESOLVING EXPRESSION READ: stack.rs:897 "
            "`std::env::var_os(\"STREHL_DEFECT_MAP\")`, returning "
            "`DefectRequest::Sidecar(path)` at :900 for a non-empty path and "
            "otherwise falling through to `Embedded` (:904) or `Off` (:906). "
            "NOT GATED THE WAY ITS SIBLINGS ARE, AND THE ASYMMETRY IS "
            "DELIBERATE: this read sits inside `defect_request_from_env` "
            "BEFORE the `if requested` test, so naming a sidecar IMPLIES `on` "
            "-- setting only this variable turns the correction on. The one "
            "thing that suppresses the read is an explicit STREHL_DEFECT=off, "
            "which returns at :886 before line 897 is reached. So `off` beats "
            "a named map, but unset does not."
        ),
        note=(
            "Overrides the embedded per-body defect map with a sidecar file. "
            "Reason it implies `on`: requiring both STREHL_DEFECT=on AND a map "
            "path would make the single most likely invocation -- naming a map "
            "-- a SILENT NO-OP, which is the failure mode this project keeps "
            "shipping. A path that does not exist or does not parse is a hard "
            "error, not a fall back to the embedded map, on the same reasoning "
            "as `a_typod_override_errors_rather_than_falling_back_to_the_"
            "default`: falling back would leave the caller believing a "
            "different map was applied. FORMAT VERSION IS ENFORCED: the reader "
            "REJECTS a map that does not record which raw array its "
            "coordinates index, rather than guessing -- a guess already cost "
            "this lane a +54.8% misreading from an optical-black offset, and a "
            "loud failure on an old map is cheaper than a silent 54.8% error. "
            "Unset is the right default because the embedded map is the one "
            "that was commissioned; a sidecar is by construction unreviewed."
        ),
    ),
    "STREHL_DEFECT_ARM": Declared(
        kind="control",
        default="dust",
        verified="code",
        backend="pyramid",
        evidence=(
            "RESOLVING EXPRESSION READ: stack.rs:911 `let arm = "
            "std::env::var(\"STREHL_DEFECT_ARM\").unwrap_or_else(|_| "
            "\"dust\".into())`, so unset is the string \"dust\", parsed at :912 "
            "by `Correction::parse`. An unrecognised arm is an error at :913 "
            "naming the four legal values, not a fall back to dust. NOT "
            "INDEPENDENT OF STREHL_DEFECT: the only call to "
            "`defect_arms_from_env` is stack.rs:959, which sits AFTER the "
            "`if !req.wants_correction()` early return at :955-957, so with "
            "STREHL_DEFECT unset or off THIS VARIABLE IS NEVER READ AT ALL. "
            "Same shape as STREHL_SMOOTH_HUBER behind STREHL_SMOOTH."
        ),
        note=(
            "Selects which defect classes are corrected: \"none\", \"hot\", "
            "\"dust\", \"both\". Default `dust` and not `both` because the hot "
            "arm is the weaker evidence -- the dust site is confirmed on flat "
            "fields where it needs no statistic to be seen, while the hot-pixel "
            "population is inferred from darks and has never been shown to "
            "change a delivered master. READ THE GATING ABOVE BEFORE SETTING "
            "THIS: because the master switch defaults OFF, setting only "
            "STREHL_DEFECT_ARM changes NOTHING and produces no diagnostic, so "
            "a caller who sets it alone will believe they moved something. "
            "`none` is honoured rather than treated as a mistake -- it returns "
            "at stack.rs:961-962 with `no arms selected`, which is a counted, "
            "named outcome and not a silent skip."
        ),
    ),
    "STREHL_DEFECT_HOT_FLOOR": Declared(
        kind="control",
        default="8 e- (HotFloor::default())",
        verified="code",
        backend="pyramid",
        evidence=(
            "RESOLVING EXPRESSION READ: stack.rs:915 `match "
            "std::env::var(\"STREHL_DEFECT_HOT_FLOOR\")` closes on `Err(_) => "
            "HotFloor::default()` at :919, which is 8 electrons -- CONFIRMED "
            "BY BANNER, the measured `on` arm of 44-default-arms.ps1 printed "
            "`arms dust (floor 8.0 e-, gain 0.22894 DN/e-)`. A set value that "
            "does not parse as f32 is an error at :917, not a fall back. "
            "DOUBLY GATED, so unset is doubly unreachable by default: (1) it "
            "is read inside `defect_arms_from_env`, called only at stack.rs:959 "
            "AFTER the early return at :955-957, so STREHL_DEFECT unset means "
            "it is never read; and (2) even when read, it parameterises the "
            "HOT arm only, which the default STREHL_DEFECT_ARM=dust does not "
            "select."
        ),
        note=(
            "Electron floor above which a dark-frame pixel counts as hot. 8 e- "
            "is the reproducibility floor -- the level at which a candidate "
            "recurs across dark frames rather than appearing once -- so it is a "
            "statement about what the darks can support, not a taste setting. "
            "READ THE DOUBLE GATING ABOVE BEFORE SETTING THIS: on the shipped "
            "default path this variable is inert twice over, and lowering it "
            "alone will change no output and print no diagnostic saying so. To "
            "make it do anything a caller needs STREHL_DEFECT=on AND "
            "STREHL_DEFECT_ARM=hot or =both. Lowering it is not free: the hot "
            "arm's population grows fast below the reproducibility floor, and "
            "correcting a pixel that is not reliably hot spends the same "
            "interpolation on a good pixel as on a bad one."
        ),
    ),
    # ---- previously UNDECLARED; declared 2026-11-28 (survey item T4) after
    # reading each resolving expression. Many are desktop benchmark, fixture
    # and test variables; each note says so. None was measured here.
    "STREHL_ARCHIVE_PACKED": Declared(
        kind="control",
        default="unset (the ignored test panics if run without it)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-raw/tests/archive.rs full_cfa_and_metadata_equal_original() (line 30 at time of "
            "reading): `PathBuf::from(std::env::var_os(\"STREHL_ARCHIVE_PACKED\").unwrap())` -- unset PANICS "
            "via unwrap; any value is taken as the path of a `.straw` archive and compared with "
            "STREHL_ARCHIVE_RAW (original bytes, CFA data and metadata must be equal). No product code reads it."
        ),
        note=(
            "Test-only: input fixture for the #[ignore] test full_cfa_and_metadata_equal_original in "
            "crates/strehl-raw/tests/archive.rs (real capture comparison, read-only)."
        ),
    ),
    "STREHL_ARCHIVE_RAW": Declared(
        kind="control",
        default="unset (the ignored test panics if run without it)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-raw/tests/archive.rs full_cfa_and_metadata_equal_original() (line 29 at time of "
            "reading): `PathBuf::from(std::env::var_os(\"STREHL_ARCHIVE_RAW\").unwrap())` -- unset PANICS "
            "via unwrap; any value is taken as the path of the original ARW. No product code reads it."
        ),
        note=(
            "Test-only: the original-RAW half of the pair for the #[ignore] test "
            "full_cfa_and_metadata_equal_original in crates/strehl-raw/tests/archive.rs."
        ),
    ),
    "STREHL_REGION_RECIPE": Declared(
        kind="quality",
        default="repairs: --region-recipe only for a recipe with an enabled source-range region",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-ui/src/jobs.rs render_command() -> RegionRecipeSending::from_env_value(): unset "
            "or anything but `always` -> Repairs; render_command_with() passes --region-recipe only when "
            "the request's recipe has_source_repairs() (or always, with `always`). The engine reads the "
            "recipe only for enabled source-range regions (merge_cmd/region-repair.rs Repairs::regions), and "
            "its presence alone turns colour carry and the optical restoration off "
            "(merge_cmd/colour-carry.rs and optical-restore.rs activate_if_requested: 'region repair is on'). "
            "Tested in jobs.rs the_engine_gets_the_recipe_only_for_a_source_range_repair."
        ),
        note=(
            "Lane spot-tool round 6 (2026-12-14): a Start with the photograph open (idle, or queued) sent its "
            "development as --region-recipe and lost colour carry and restoration on pixel-shift stacks. "
            "`always` restores that old sending, for a before and after from one build."
        ),
    ),
    "STREHL_FRAME_TRACE_DELAY_MS": Declared(
        kind="control",
        default="0 (no delay); read only under --frame-trace",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/frame-trace.rs FrameTrace::open() -> delay_from(): unset, empty or `0` "
            "-> Duration::ZERO; a whole number of ms up to 200 -> that delay; anything else refuses the "
            "launch (exit 2). FrameTrace exists only when the desktop is launched with --input-script and "
            "--frame-trace (U63 smoothness harness); end_update() then sleeps the delay once per update "
            "while the script runs. scripts/check-smoothness.py strips every other STREHL_* variable and "
            "sets only this one, from `run --delay-ms`."
        ),
        note=(
            "Test-only: an artificial per-frame delay so the smoothness gate "
            "(check-smoothness.py compare) can be shown to fail. Never read by a normal launch."
        ),
    ),
    "STREHL_BENCH_FIXTURE": Declared(
        kind="control",
        default="flight (the 61-plane flight fixture)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/app-station-capture-tests.rs capture_plane_view_frames(): "
            "`std::env::var(\"STREHL_BENCH_FIXTURE\").unwrap_or_else(|_| \"flight\".into())` -> `flight` when unset; "
            "the value is a --capture-fixture name passed to station() and on to load_fixture() "
            "(e.g. `flight`, `flight+long`, `flight+retakes`). An unknown base name is not a panic: "
            "load_fixture() returns Err, StrehlApp::from_launch stores it in capture.error, and the "
            "benchmark runs on a station with no fixture; an unknown `+suffix` is silently ignored."
        ),
        note=(
            "Benchmark-only: read by the ignored GPU benchmark capture_plane_view_frames in "
            "app-station-capture-tests.rs; never read by the shipping desktop."
        ),
    ),
    "STREHL_BENCH_KEEP_TEXTURES": Declared(
        kind="control",
        default="unset (retired tiles are destroyed)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-planes.rs deck_worker(): under `#[cfg(test)]`, "
            "`std::env::var_os(\"STREHL_BENCH_KEEP_TEXTURES\").is_some()` -> retired tiles and overview "
            "are mem::forget-ed instead of dropped; any value (even empty or `0`) counts as set. "
            "Compiled only into test builds."
        ),
        note=(
            "Benchmark-only: isolates texture destruction cost in the plane-view benchmark "
            "(capture_plane_view_frames); absent from the shipping binary."
        ),
    ),
    "STREHL_BENCH_NORMAL_PRIORITY": Declared(
        kind="control",
        default="unset (plane workers run below normal priority)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-planes.rs lower_priority(): under `#[cfg(test)]`, "
            "`std::env::var_os(\"STREHL_BENCH_NORMAL_PRIORITY\").is_some()` returns before "
            "draft_preview::lower_thread_priority(); any value counts as set. Compiled only into test builds."
        ),
        note="Benchmark-only: lets plane-view benchmarks run the deck workers at normal priority; absent from the shipping binary.",
    ),
    "STREHL_BENCH_NO_BUILD": Declared(
        kind="control",
        default="unset (plane pictures are built)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-planes.rs deck_worker(): under `#[cfg(test)]`, "
            "`var_os(\"STREHL_BENCH_NO_BUILD\").is_some()` skips the full build (reads no RAW). "
            "Also app-station-capture-tests.rs capture_plane_view_frames(): presence makes the settle loop "
            "not wait for plane_view_settled(). Any value counts as set."
        ),
        note="Benchmark-only: a baseline of the plane-view benchmark without RAW builds; absent from the shipping binary.",
    ),
    "STREHL_BENCH_NO_DECK": Declared(
        kind="control",
        default="unset (the plane deck runs)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-station.rs load_fixture_planes(): under `#[cfg(test)]`, "
            "`var_os(\"STREHL_BENCH_NO_DECK\").is_some()` sets station.planes = None; any value counts as set. "
            "Compiled only into test builds."
        ),
        note="Benchmark-only: the flight-view baseline without the plane view's workers; absent from the shipping binary.",
    ),
    "STREHL_BENCH_NO_UPLOAD": Declared(
        kind="control",
        default="unset (built pictures are uploaded and shown)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-planes.rs send_image(): under `#[cfg(test)]`, "
            "`var_os(\"STREHL_BENCH_NO_UPLOAD\").is_some()` returns before upload_overview(), so pictures "
            "are built but never shown. Also app-station-capture-tests.rs capture_plane_view_frames(): "
            "presence makes the settle loop not wait for plane_view_settled(). Any value counts as set."
        ),
        note="Benchmark-only: separates build cost from upload cost in the plane-view benchmark; absent from the shipping binary.",
    ),
    "STREHL_BENCH_OVERLAYS": Declared(
        kind="control",
        default="on (sharp and check overlays drawn)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/app-station-capture-tests.rs capture_plane_view_frames(): "
            "`var(\"STREHL_BENCH_OVERLAYS\").map_or(true, |v| v != \"0\")` -> overlays on when unset; only the "
            "exact string `0` turns them off; any other value (e.g. `off`, `false`) silently leaves them on."
        ),
        note="Benchmark-only: read by the ignored GPU benchmark capture_plane_view_frames.",
    ),
    "STREHL_BENCH_SECONDS": Declared(
        kind="control",
        default="15 (seconds a benchmark phase)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/app-station-capture-tests.rs capture_plane_view_frames(): "
            "`var(\"STREHL_BENCH_SECONDS\").ok().and_then(|s| s.parse().ok()).unwrap_or(15.0)` -> 15 when unset; "
            "an unparseable value silently falls back to 15."
        ),
        note="Benchmark-only: read by the ignored GPU benchmark capture_plane_view_frames.",
    ),
    "STREHL_BENCH_SIZE": Declared(
        kind="control",
        default="1680x1050 (the offscreen canvas)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/app-station-capture-tests.rs capture_plane_view_frames(): `WxH` split on `x` "
            "and parsed as u32; unset or unparseable silently falls back to [1680, 1050]."
        ),
        note="Benchmark-only: read by the ignored GPU benchmark capture_plane_view_frames.",
    ),
    "STREHL_CAPTURE_EVIDENCE": Declared(
        kind="diagnostic",
        default="unset (nothing is written)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-aids.rs test qr_has_black_modules_and_complete_quiet_zone(): "
            "`if let Ok(folder) = std::env::var(\"STREHL_CAPTURE_EVIDENCE\")` writes `phone-qr-fixture.png` into "
            "that folder (unwrap: panics if the folder does not exist); unset -> nothing written."
        ),
        note=(
            "Test-only: an evidence picture from a normal (not ignored) unit test in capture-aids.rs; "
            "never read by the shipping desktop."
        ),
    ),
    "STREHL_CAPTURE_RUNS": Declared(
        kind="control",
        default="unset (the ignored test panics)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-client.rs test real_runs_are_listed(): "
            "`PathBuf::from(std::env::var_os(\"STREHL_CAPTURE_RUNS\").unwrap())` -> panics when unset; any value "
            "is a folder whose run subfolders (with result.json) are judged, read only."
        ),
        note="Test-only: the ignored test real_runs_are_listed in capture-client.rs reads real capture folders.",
    ),
    "STREHL_DECODE_PIN": Declared(
        kind="control",
        default="pinned (each decoder thread gets a physical core of its own, Windows only)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/merge_cmd/decode-ahead.rs DECODE_PIN_ENV / pin_decoder(): "
            "`std::env::var(DECODE_PIN_ENV).is_ok_and(|v| v.trim().eq_ignore_ascii_case(\"off\"))` "
            "returns early (no pinning); unset or ANY other value pins decoder i of n to a "
            "physical core via SetThreadGroupAffinity (no-op off Windows, or with fewer than "
            "two cores). A typo such as `of` is silently treated as pinned. Called from the "
            "pyramid fold's decode-ahead pool (merge_cmd.rs, decode_ahead::pin_decoder)."
        ),
        note=(
            "Scheduling only: decoding is a pure function of the file, so output cannot change "
            "(module docs). The doc comment records a 2.6 s -> 1.95 s batch measurement on the "
            "9950X3D; not re-measured here."
        ),
    ),
    "STREHL_DECODE_THREADS": Declared(
        kind="control",
        default="auto (4 decoders; under GPU preparation half the logical cores, clamped 4..16)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/merge_cmd/decode-ahead.rs DECODERS_ENV / decoders(gpu_prep): "
            "`std::env::var(DECODERS_ENV).ok().and_then(|v| v.trim().parse::<usize>().ok())"
            ".filter(|n| (1..=64).contains(n))` -> that count; unset, unparseable, 0 or >64 are "
            "SILENTLY ignored and fall to the default (DECODERS=4, or (cores/2).clamp(4, 16) when "
            "gpu_prep). Read by the pyramid fold (merge_cmd.rs, decode_ahead::decoders)."
        ),
        note=(
            "Decoder thread count for the decode-ahead pool. Scheduling only; the module docs "
            "argue output cannot change because decode is a pure function of the file."
        ),
    ),
    "STREHL_DETACHED_ANCHOR": Declared(
        kind="control",
        default="unset (the ignored test panics if run without it)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/session-lighting-fusion.rs detached_placement_from_dump() (line 2198 at "
            "time of reading): `std::env::var_os(\"STREHL_DETACHED_ANCHOR\").expect(..)` -- unset PANICS; "
            "any value is a lighting-fusion dump directory whose group 0 is the anchor (load_dump(..).unwrap())."
        ),
        note=(
            "Test-only: input to the #[ignore = \"needs lighting-fusion dumps\"] test "
            "detached_placement_from_dump (multi-stack build), offline study of detached-layer placement."
        ),
    ),
    "STREHL_DETACHED_AS_LIGHTING": Declared(
        kind="control",
        default="unset (placed layers fuse as LayerKind::Detached)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/session-lighting-fusion.rs detached_placement_from_dump() (line 2214 at "
            "time of reading): `if std::env::var_os(\"STREHL_DETACHED_AS_LIGHTING\").is_some()` -> "
            "LayerKind::Lighting else LayerKind::Detached. ANY value, including `0` or `off`, selects "
            "Lighting; a typo or `0` is silently treated as set."
        ),
        note=(
            "Test-only arm selector for the #[ignore] test detached_placement_from_dump: fuse placed "
            "detached layers as if they were lighting groups, for comparison."
        ),
    ),
    "STREHL_DETACHED_LAYER": Declared(
        kind="control",
        default="unset (the ignored test panics if run without it)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/session-lighting-fusion.rs detached_placement_from_dump() (line 2199 at "
            "time of reading): `std::env::var(\"STREHL_DETACHED_LAYER\").expect(..)` -- unset or non-Unicode "
            "PANICS; the value is split on `;` into one-group dump directories, each loaded with "
            "load_dump(..).unwrap() (a bad path panics)."
        ),
        note=(
            "Test-only: the layers to place onto the anchor in the #[ignore] test "
            "detached_placement_from_dump."
        ),
    ),
    "STREHL_DETACHED_OUT": Declared(
        kind="diagnostic",
        default="unset (nothing is written)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/session-lighting-fusion.rs detached_placement_from_dump() (line 2242 at "
            "time of reading): `if let Some(out) = std::env::var_os(\"STREHL_DETACHED_OUT\")` writes the fused "
            "planes as a one-group dump via dump(..).unwrap(); unset writes nothing; any value is a directory."
        ),
        note=(
            "Test-only artifact of the #[ignore] test detached_placement_from_dump; its output can be "
            "developed with STREHL_LIGHTING_FROM_DUMP (per the doc comment on the test)."
        ),
    ),
    "STREHL_DETACHED_PLACED_OUT": Declared(
        kind="diagnostic",
        default="unset (nothing is written)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/session-lighting-fusion.rs detached_placement_from_dump() (line 2222 at "
            "time of reading): `if let Some(out) = std::env::var_os(\"STREHL_DETACHED_PLACED_OUT\")` dumps the "
            "anchor plus every placed layer (before fusion) via dump(..).unwrap(); unset writes nothing."
        ),
        note="Test-only artifact of the #[ignore] test detached_placement_from_dump: the placed, unfused groups.",
    ),
    "STREHL_DIRECT_CFA": Declared(
        kind="control",
        default="off (the original full-resolution gather path)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/direct-cfa-gather.rs enabled() (line 5 at time of reading): NotPresent or "
            "exactly `off` -> false; exactly `on` -> true but ensure! fails unless built with the "
            "direct-cfa-gather feature; anything else (including `0`, `1`, `ON`, non-Unicode) -> bail! "
            "\"expects off or on\". preflight() then requires fullres gather and alignment, refuses active "
            "STREHL_GPU_GATHER/TEMPORAL_ENERGY/SPATIAL_NOISE_FLOOR/DIRECT_PLANES and any "
            "STREHL_LOCAL_PLACEMENT_FILE. merge_cmd.rs run() calls preflight() and then requires --merge "
            "pyramid and no region recipe, printing \"EXPERIMENTAL direct original-CFA lattice gather; no "
            "photographic quality promotion\"; align_cmd.rs warp_frame_in_place_fullres_outputs() also calls "
            "preflight() per gather."
        ),
        note=(
            "Experimental arm (Cargo feature direct-cfa-gather, not in default builds): samples the original "
            "CFA lattice directly instead of the existing gather. No quality claim in code."
        ),
    ),
    "STREHL_DIRECT_PLANES": Declared(
        kind="control",
        default="off (no direct gather-to-plane handoff)",
        verified="code",
        backend="pyramid",
        evidence=(
            "Resolver is outside crates/: experiments/native-direct-planes/implementation.rs "
            "direct_plane_mode(), include!d into align_cmd.rs only under feature native-direct-planes: "
            "NotPresent or `off` -> Off, `rounded` -> Rounded, `float` -> Float, anything else -> Err "
            "(cached in a OnceLock). In crates/ the literal appears only in guards: direct-cfa-gather.rs "
            "preflight() refuses anything but unset/`off`; lens-research.rs validate_overrides() refuses "
            "anything but `off`/`0` under STREHL_RESEARCH_LENS_MAP; known-scene-benchmark.rs allows it in the "
            "benchmark environment only in native-direct-planes builds; lens-research-tests.rs requires it "
            "unset. In a build WITHOUT native-direct-planes (the default) a set value is never parsed and is "
            "silently ignored unless one of those guards runs."
        ),
        note=(
            "Experimental arm (Cargo feature native-direct-planes, \"Default-off rounded or floating direct "
            "gather-to-plane experiment\"); prerequisite for STREHL_LOCAL_PLACEMENT_FILE."
        ),
    ),
    "STREHL_DISPLAY_ROUNDS": Declared(
        kind="control",
        default="200 (capability queries per display)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/hdr-display-windows.rs test "
            "display_capability_replies_are_stable_while_nothing_changes(): "
            "`var(\"STREHL_DISPLAY_ROUNDS\").ok().and_then(|v| v.parse().ok()).unwrap_or(200usize)`; "
            "unparseable silently falls back to 200."
        ),
        note="Test-only: the ignored Windows display-query test in hdr-display-windows.rs; run explicitly on a desktop.",
    ),
    "STREHL_EXPERIMENT": Declared(
        kind="control",
        default="unset (never read)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/jobs.rs test command_routes_spaces_as_arguments_and_only_explicit_processing_options(): "
            "`(\"STREHL_EXPERIMENT\".into(), \"enabled\".into())` is sample input to remove_experimental_overrides(), "
            "which env_remove()s every inherited name starting with STREHL_ (case-insensitive) from the child "
            "command; the test asserts it is removed. No code anywhere in crates/ reads this variable."
        ),
        note=(
            "Test fixture name only: proves the desktop strips arbitrary STREHL_* overrides from the child CLI "
            "(renders and the follow checker). Setting it does nothing."
        ),
    ),
    "STREHL_EXPLORER_BENCH": Declared(
        kind="control",
        default="unset (the ignored benchmark panics)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/explorer-preview-cache-tests.rs "
            "measure_explorer_cold_and_warm_navigation_derivatives(): "
            "`var_os(\"STREHL_EXPLORER_BENCH\").expect(\"set STREHL_EXPLORER_BENCH\")` -> panics when unset; the "
            "value is a TIFF path read only."
        ),
        note="Benchmark-only: the ignored explorer preview timing test in explorer-preview-cache-tests.rs.",
    ),
    "STREHL_FIXTURE_JOURNAL": Declared(
        kind="control",
        default="unset (synthetic fixture planes)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-station.rs load_fixture_planes(): "
            "`var_os(\"STREHL_FIXTURE_JOURNAL\").and_then(|j| std::fs::read_to_string(j).ok())`; only when both it "
            "and STREHL_FIXTURE_RUN are set (and the file reads) does the fixture show that run's RAWs. An "
            "unreadable path silently falls back to the synthetic planes."
        ),
        note=(
            "Fixture harness, compiled into the shipping desktop but reached only under "
            "`--capture-fixture flight|glance` (not plan); used by the plane-view benchmark and offscreen checks."
        ),
    ),
    "STREHL_FIXTURE_REPLAY_MS": Declared(
        kind="control",
        default="unset (the whole run is shown at once)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-station.rs load_fixture_planes(): read only when STREHL_FIXTURE_RUN and "
            "STREHL_FIXTURE_JOURNAL took effect; `var(..).ok().and_then(|m| m.parse().ok()).map(Duration::from_millis)` "
            "-> Some starts a ReplaySource at that pace, None (unset or unparseable, silently) uses "
            "PlaneDeck::for_run. app-station-capture-tests.rs capture_plane_view_frames() tests only presence "
            "(`var_os(..).is_some()`) to pick the following phases, so an unparseable value runs the "
            "following phases against a run that is not replayed."
        ),
        note="Fixture harness under `--capture-fixture flight|glance`; used by the plane-view benchmark.",
    ),
    "STREHL_FIXTURE_RUN": Declared(
        kind="control",
        default="unset (synthetic fixture planes)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-station.rs load_fixture_planes(): "
            "`var_os(\"STREHL_FIXTURE_RUN\").map(PathBuf::from)` - a capture folder read only; takes effect only "
            "together with a readable STREHL_FIXTURE_JOURNAL, otherwise silently ignored."
        ),
        note=(
            "Fixture harness, compiled into the shipping desktop but reached only under "
            "`--capture-fixture flight|glance`; shows a real run's RAWs in the plane view."
        ),
    ),
    "STREHL_FIXTURE_SHOW": Declared(
        kind="control",
        default="unset (no plane is shown)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-station.rs load_fixture_planes(): "
            "`var(\"STREHL_FIXTURE_SHOW\").ok().and_then(|p| p.parse().ok())` -> plane_view.show(plane, None) for "
            "that plane's last try; unparseable silently ignored."
        ),
        note="Offscreen-check harness under `--capture-fixture flight|glance`.",
    ),
    "STREHL_FIXTURE_SIZE": Declared(
        kind="control",
        default="6000x4000 (about 24 MP; 960x640 in test builds)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-station.rs load_fixture_planes(): on the synthetic branch only (when "
            "RUN/JOURNAL did not take effect), `WxH` parsed as u32; unset or unparseable silently falls back to "
            "`if cfg!(test) { [960, 640] } else { [6000, 4000] }`."
        ),
        note="Fixture harness under `--capture-fixture flight|glance`; sizes the synthetic planes for benchmarks.",
    ),
    "STREHL_FIXTURE_ZOOM": Declared(
        kind="control",
        default="unset (fit)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-station.rs load_fixture_planes(): `<screen px a photosite>,<u>,<v>` "
            "split on commas, each part parsed as f32 with filter_map (unparseable parts silently dropped), "
            "accepted only if exactly three remain -> plane_view.set_zoom(Some(z), pos2(u, v)); otherwise ignored."
        ),
        note="Offscreen-check harness under `--capture-fixture flight|glance`.",
    ),
    "STREHL_FOCUS_EVIDENCE": Declared(
        kind="diagnostic",
        default="off (no focus-evidence pass; nothing is written)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/merge_cmd/focus-evidence.rs ENV / mode(): if `--focus-evidence` "
            "was given (REQUESTED) -> On regardless of the variable; else unset, ``, `off`, `0` -> "
            "Off; `on`, `1` -> On; `placebo` -> runs the whole pass and writes nothing; any other "
            "value -> error (`use on, off or placebo`). Run by focus_evidence::run_pending() at the "
            "end of run_pyramid(), after the photograph is written."
        ),
        note=(
            "Harness twin of `stack --focus-evidence` (the flag wins): appends a compact focus "
            "field (kinds 7-9) to evidence.strehl; the photograph's bytes are unchanged (module "
            "docs, checked by hash on/off/placebo per ledger rule 26). The desktop opts in through "
            "the flag (\"Save focus evidence\"), not this variable; jobs.rs strips STREHL_* from "
            "its child processes."
        ),
    ),
    "STREHL_FOCUS_EVIDENCE_MEMORY_GIB": Declared(
        kind="control",
        default="16 (GiB, DEFAULT_MEMORY_GIB, the multi-stack sessions' limit)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/merge_cmd/focus-evidence.rs MEMORY_ENV / budget_bytes(): unset "
            "(any VarError) -> 16.0 GiB; a value parsing as a finite f64 in 1..=4096 -> that many "
            "GiB; anything else -> error (`use GiB in 1..4096`). Read only when the focus-evidence "
            "pass runs (STREHL_FOCUS_EVIDENCE / --focus-evidence on or placebo)."
        ),
        note=(
            "Memory reservation limit for the focus-evidence pass; over budget the pass records "
            "Reason::Memory instead of running. Changes no render pixels."
        ),
    ),
    "STREHL_FOLLOW_TEST_OVERRIDE": Declared(
        kind="control",
        default="unset (never read)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-follow.rs test checker_runs_follow_with_the_shared_cache_and_no_overrides(): "
            "the test set_var()s it to `1`, builds command(), then asserts the child env removes it; command() "
            "calls jobs::remove_experimental_overrides(), which strips every inherited STREHL_* name. Nothing reads it."
        ),
        note="Test-only fixture name proving the follow checker child gets no inherited STREHL_* overrides.",
    ),
    "STREHL_FRAME_PARITY": Declared(
        kind="control",
        default="unset (every frame is folded)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/merge_cmd.rs frame_parity_keeps() (~7744 at time of reading): "
            "unset -> Ok(true) for every index; `even` / `odd` keep that index parity; `A-B` keeps "
            "the inclusive index range; anything else -> bail (`is not even, odd or A-B`). Called "
            "from prepare_frame_into(), the GPU prep path and depth-guide.rs; fold_decode_plan() "
            "uses `.unwrap_or(true)` so a bad value only errors at the fold. Also read by "
            "ca_refine::on_stride() (preview start index) and depth-guide.rs (var_os presence "
            "disables in-fold depth measurement)."
        ),
        note=(
            "Experiment-only (merge_cmd.rs doc): folds a subset of frames under the whole stack's "
            "geometry so two half-stack renders are pixel-aligned replicates. tests/byte-freeze.rs "
            "lists it among the variables cleared from the freeze render environment; jobs.rs "
            "strips it from desktop renders."
        ),
    ),
    "STREHL_FREEZE_IDS": Declared(
        kind="control",
        default="unset (every byte-freeze row is rendered)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/tests/byte-freeze.rs FREEZE_IDS_ENV / selected_freezes(): "
            "`std::env::var(FREEZE_IDS_ENV)` Err -> all rows; otherwise a comma-separated list of "
            "row IDs (trimmed, empties dropped); an empty selection panics (`was set but selected "
            "no byte-freeze rows`) and an unknown ID panics (`requested unknown row`)."
        ),
        note=(
            "Test-only: shards the byte-freeze render arm (crates/strehl-cli/tests/byte-freeze.rs) "
            "across long-running hosts. Typos fail loudly rather than passing vacuously."
        ),
    ),
    "STREHL_FUSION_STRUCTURE": Declared(
        kind="control",
        default="unset (FusionConfig::default() structure parameters)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/session-lighting-fusion.rs detached_placement_from_dump() (line 2226 at "
            "time of reading): `if let Ok(text) = std::env::var(\"STREHL_FUSION_STRUCTURE\")` splits on `,`, "
            "parses each as f32 with `.unwrap()` and assigns v[0..4] to structure_sigma, structure_radius "
            "(as usize), structure_reject, structure_accept. A non-number PANICS; fewer than four values PANICS "
            "on index; extra values are silently ignored."
        ),
        note=(
            "Test-only parameter override for the #[ignore] test detached_placement_from_dump; the product "
            "fuse() path does not read it."
        ),
    ),
    "STREHL_GATE_FLOOR_SCALE": Declared(
        kind="control",
        default="unset (no scaling; byte-exact no-op)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/merge_cmd/gatefloor.rs GATE_FLOOR_SCALE_ENV / scale() (OnceLock) "
            "and Probe::apply_scale(): unset -> empty Vec, apply_scale returns immediately; else a "
            "comma-separated list of per-band multipliers, bands extended with the white floor "
            "first, missing entries 1.0; a non-number PANICS (`is not a number`) and a non-finite "
            "or non-positive entry PANICS. Applied only through gatefloor::Probe, which exists only "
            "when gatefloor::enabled() (STREHL_GATE_FLOOR not `white`, merge_cmd.rs Probe::new "
            "call sites); under `white` the variable is silently unused."
        ),
        note=(
            "Experiment knob (BUILD-GATE-4): per-band multiplier on the measured gate floor; all "
            "ones reproduces the unset render (its negative control). No quality claim in code. "
            "lens-research.rs validate_overrides() refuses it in any value."
        ),
    ),
    "STREHL_GATHER_BANDS": Declared(
        kind="control",
        default="on (the banded full-resolution gather)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/align_cmd.rs const GATHER_BANDS_ENV, banded_gather_enabled() (lines "
            "3780-3796 at time of reading): NotPresent -> true; trimmed `` / `on` / `1` -> true; trimmed "
            "`off` / `0` -> false; anything else -> Err \"expected on or off\" (OnceLock, bailed at the first "
            "gather). Consumed in warp_frame_in_place_fullres_outputs(), where the banded route also needs "
            "Catmull-Rom, the non-directional demosaic and no research lens pull."
        ),
        note=(
            "A/B execution switch: `off` restores the whole-plane gather. The doc comment says both produce "
            "the same bytes; pixel-shift assembly refuses the whole-plane route."
        ),
    ),
    "STREHL_GPU_GATHER": Declared(
        kind="control",
        default="off (the CPU full-resolution gather)",
        verified="code",
        backend="any",
        evidence=(
            "Resolver is outside crates/: experiments/native-gpu-gather/integration.rs gpu_gather_enabled(), "
            "include!d as align_cmd::native_gpu_integration only under feature native-gpu-gather: NotPresent "
            "or `off` -> false, `on` -> true, anything else -> Err \"expected off or on\" (OnceLock); "
            "merge_cmd.rs run() calls it at entry in those builds. In crates/ the literal appears otherwise "
            "only in guards: direct-cfa-gather.rs preflight() and lens-research.rs validate_overrides() refuse "
            "an active value. In a build WITHOUT native-gpu-gather (the default) a set value is silently "
            "ignored unless one of those guards runs."
        ),
        note=(
            "Experimental GPU gather equivalence arm (feature native-gpu-gather, \"Optional current fullres "
            "GPU gather equivalence controls\"); distinct from the shipping STREHL_GPU_FOLD."
        ),
    ),
    "STREHL_GPU_PREP": Declared(
        kind="control",
        default="on (a GPU fold also prepares frames when gpu_prep_refusal() finds no reason not to)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd.rs gpu_prep_refusal() / gpu_prep_off_from() (GPU_PREP_ENV): "
            "unset, empty, `on` or `1` -> no refusal from the switch, and the route "
            "checks in gpu_prep_refusal_of_route() decide; `off` -> refused with "
            "\"STREHL_GPU_PREP=off\", so preparation stays on the CPU while the GPU "
            "folds; anything else is an error since 2026-11-28 (survey T4; it used to "
            "be read as on). Only `off` itself is case-sensitive, as before."
        ),
        note=(
            "Performance route; the device preparation mirrors only the default "
            "full-resolution route (Catmull-Rom, Malvar, integral black level, no "
            "defect correction, no research consumer). Reached from the CLI's GPU fold "
            "only; the desktop strips STREHL_* from its render child."
        ),
    ),
    "STREHL_GPU_PROFILE": Declared(
        kind="diagnostic",
        default="off (no GPU timestamp profiling)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-gpu/src/lib.rs const PROFILE_ENV (line 603 at time of reading); read in "
            "crates/strehl-gpu/src/context.rs build(): `std::env::var_os(PROFILE_ENV).is_some() && "
            "adapter.features().contains(TIMESTAMP_QUERY)`. ANY value, including `0` or `off`, enables it; "
            "on an adapter without timestamp queries it is silently not enabled. GpuFold::profile_report() "
            "returns None when not profiling."
        ),
        note=(
            "Per-kernel GPU timing of the fold; the doc comment says each dispatch then runs in its own pass "
            "and every submit waits, so throughput drops: \"a diagnostic, never a default\"."
        ),
    ),
    "STREHL_GPU_SYNC": Declared(
        kind="diagnostic",
        default="off (submissions are not waited on)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-gpu/src/lib.rs GpuFold::submit_with() (line 1939 at time of reading): "
            "`if std::env::var_os(\"STREHL_GPU_SYNC\").is_some()` polls the device with wait_indefinitely "
            "after every submit. ANY value, including `0` or `off`, turns it on (silently)."
        ),
        note=(
            "Serialises the GPU fold submit by submit, for timing or fault isolation; changes no arithmetic "
            "as read, only waiting."
        ),
    ),
    "STREHL_HIGHLIGHT_FUSION": Declared(
        kind="quality",
        default="on (fuses a capture's highlight-tier groups when any are recorded)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-fusion.rs ENV / enabled(): unset -> Ok(true); ``, "
            "`on`, `1` -> true; `off`, `0` -> false (banner: `NOT fused ... the stack is the base "
            "exposure alone`); any other value -> error. Read only in pair(), from companions(), "
            "called by pixel_shift_cmd StackGroups::discover (not in the Member1 arm) and only "
            "AFTER at least one complete highlight group is found, so on a stack without "
            "highlight tiers even an invalid value is never checked. Companions are consumed in "
            "the pyramid fold's frame preparation (merge_cmd.rs run_pyramid / Render::begin, "
            "GPU and CPU prep)."
        ),
        note=(
            "Plan X4 highlight fusion. Docs report measured gates, not an author claim here: "
            "experiments/subject-highlights-detail-2026-11-23/impl/fusion/results.md (bytes "
            "identical without tiers; hand-over 0.975-1.005; unpinned areas within 0.15 DN beyond "
            "1024 px; 30-68 % per colour of the base render's pinned photosites read above the pin "
            "fused) and docs/a7cr-status.md (default on; 151 of 151 dragonfly planes fused). "
            "Ledger rule 51 incident: it shipped on before its cost was fixed."
        ),
    ),
    "STREHL_HIGHLIGHT_LADDER": Declared(
        kind="quality",
        default="on (a plane's shorter highlight groups are fused into its longest)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-fusion.rs LADDER_ENV / ladder_enabled(): unset, ``, "
            "`on`, `1` -> true; `off`, `0` -> false; any other value -> error. Read only in "
            "pair(), and only when the capture has a complete four-shot highlight group. On: "
            "pixel_shift_cmd::highlight_ladders orders a plane's highlight groups longest first "
            "(the last of each shutter) and merge_ladder fuses the shorter ones into the longest "
            "at decode. Off: each plane's last highlight group alone (tier_groups), as before. A "
            "plane with one highlight shutter is the same either way."
        ),
        note=(
            "Survey N13 exposure ladder. Unit test on known truth: "
            "a_shorter_rung_restores_what_the_longest_pinned (pinned sites 0.8 % from the truth "
            "fused, 25 % clipped). Record: experiments/exposure-ladder-2026-12-04."
        ),
    ),
    "STREHL_HIGHLIGHT_REBUILD_FIELDS": Declared(
        kind="diagnostic",
        default="unset (a rebuilt highlight group is placed by its members' whole-frame fits)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-fusion.rs rebuild_companion(): exactly `measure` -> "
            "measure_fields() as a base group's are; anything else (unset included) -> no fields. "
            "Read only when a refused highlight group is rebuilt (STREHL_PIXEL_SHIFT_ASSEMBLY "
            "rebuilding refused groups)."
        ),
        note=(
            "To compare the rebuilt members' agreement with and without fields "
            "(experiments/exposure-ladder-2026-12-04: no difference, s29 0.9788 against 0.9779, "
            "s28 0.9825 against 0.9827, median robustness weight; measuring cost 15 s on s29)."
        ),
    ),
    "STREHL_HIGHLIGHT_ROW_TERM": Declared(
        kind="control",
        default="off (highlight members and ladder rungs placed by whole-frame translation, as before A23)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-fusion.rs ROW_TERM_ENV / row_term_mode(): unset, ``, "
            "`off`, `0` -> Off; `refused`, `on`, `1` -> Refused; `rows`, `translation`, `negate` "
            "-> those arms; any other value -> error. Read in decode_group() (which highlight "
            "groups are rebuilt), rebuild_companion() (row terms through "
            "measured_assembly::measure_row_terms) and fuse_ladder() (the shorter rung's term "
            "against the longer). Off takes none of the new paths; byte-freeze unchanged."
        ),
        note=(
            "Survey A23/A24 (experiments/software-round-2026-12-07/a23.md). The row term places "
            "short members better at held-out glints (0.13-0.21 px removed at 1/200-1/20 s, "
            "the reversed term worse on every member) but the glint-core image metrics barely "
            "moved against the same assembly by translation (chroma high-pass ratio 1.00 on both "
            "butterflies, 0.953 on the green-and-gold scarab's brightest 37 tiles only), while "
            "the reversed term was seen (+2 to +18 %). `refused` costs +35 % wall time "
            "(butterfly f/5.6, GPU fold, 42.7 -> 58.1 s median). Off by default: no image gain "
            "to pay for and over the cost bound. "
            "`rows`, `translation` and `negate` rebuild every highlight group and are comparison "
            "arms only."
        ),
    ),
    "STREHL_HIGHLIGHT_ROW_TERM_TRACE": Declared(
        kind="diagnostic",
        default="unset (no trace)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-fusion.rs rebuild_companion() and fuse_ladder(): "
            "set to anything -> one `row term` / `row term pair` line per group on stderr, only "
            "when STREHL_HIGHLIGHT_ROW_TERM is not off."
        ),
        note="For experiments/software-round-2026-12-07/a23/engine-terms.py, which scores the traced terms at glints.",
    ),
    "STREHL_HIGHLIGHT_RATIO_PLANT": Declared(
        kind="diagnostic",
        default="unset (factor 1.0; the commanded ratio is the start)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-fusion.rs PLANT_ENV / plant(): unset or blank -> 1.0; "
            "otherwise parsed as f64, error if not a number or not finite and positive. Read in "
            "pair() only when highlight groups exist and STREHL_HIGHLIGHT_FUSION is on; a value "
            "other than 1 adds a `starting ratio is planted` line to the banner."
        ),
        note=(
            "Gate plant: multiplies the starting exposure ratio so the ratio estimator's bounds "
            "can be exercised (results.md: 5 % corrected on 19 of 21 planes, 25 % refused on 21 of "
            "21). Must be unset in a product render; jobs.rs strips it from desktop renders."
        ),
    ),
    "STREHL_HIGHLIGHT_WARM": Declared(
        kind="control",
        default="pool (each frame's fusion planning spreads its loops over the shared pool)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-fusion.rs WARM_ENV / warm_mode(): unset, empty or `pool` "
            "-> false (the shared pool); `one-thread` -> true (a one-thread pool per decoder); "
            "anything else -> error, asked once by companions() before the render."
        ),
        note=(
            "Scheduling only: the same arithmetic in the same order (pixel identity checked in "
            "experiments/fusion-perf-2026-11-29). Default pool until timed on an idle PC."
        ),
    ),
    "STREHL_HIGHLIGHT_PLAN_JOURNAL": Declared(
        kind="control",
        default="on (later renders read the highlight plan's shifts and ratio fits back; `off` measures them every render)",
        verified="measured",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-plan-journal.rs ENV / enabled(): unset, empty, `on` "
            "or `1` -> true; `off` or `0` -> false; anything else -> error (PlanJournal::open, "
            "called by highlight-fusion.rs pair() before anything is read). On: each companion's "
            "shift, each base frame's ratio fit and each ladder rung's pair measurement are kept "
            "in <cache root>/highlight-plans/<capture>-<digest>.jsonl, keyed by the files' "
            "archive SHA-256, the exact inputs and a fingerprint of the settings (version, build, "
            "every STREHL_* variable but the listed output/scheduling ones), and read back by a "
            "later render."
        ),
        note=(
            "On since 2026-12-08 by the owner's decision: 46-76 KB per capture, a later render "
            "11-15 s faster, writing it costs no measurable time (experiments/round-2026-12-08/"
            "plan.md). Pixels are bit-identical either way (VERIFIED there)."
        ),
    ),
    "STREHL_HIGHLIGHT_LOADERS": Declared(
        kind="control",
        default="3 (companion loaders of a fold pass)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-fusion.rs LOADERS_ENV / loader_plan(): unset or "
            "empty -> LOADERS (3); a number from 1 to 16 is used; anything else is said and the "
            "default kept. begin_pass() starts that many loader threads."
        ),
        note="Scheduling only: a companion's decode is a pure function of its files.",
    ),
    "STREHL_HIGHLIGHT_LOAD_AHEAD": Declared(
        kind="control",
        default="0 (the loaders reach as far past the fold as the decoders' window)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-fusion.rs LOAD_AHEAD_ENV / loader_plan(): unset or "
            "empty -> 0; a number from 0 to 64 is used; anything else is said and the default "
            "kept. begin_pass() lets the loaders decode a companion once its first frame is "
            "within window + this many plan positions of the fold, and sizes the cache for it."
        ),
        note="Scheduling only: a companion's decode is a pure function of its files.",
    ),
    "STREHL_FUSION_BENCH": Declared(
        kind="diagnostic",
        default="unset (the ignored bench returns at once)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-fusion.rs test bench_planning_steps (#[ignore]): "
            "`let Ok(dir) = std::env::var(..) else { return }`; any value is a stack folder, read only."
        ),
        note="Times each step of one frame's fusion planning on a real capture; test only.",
    ),
    "STREHL_FUSION_BENCH_PLANE": Declared(
        kind="diagnostic",
        default="0 (the first plane with its own laddered companion)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-fusion.rs test bench_ladder_steps (#[ignore]): "
            "`var(..).ok().and_then(|v| v.parse().ok()).unwrap_or(0)`; the n-th such plane."
        ),
        note="Times a laddered companion's planning steps on a real capture; test only.",
    ),
    "STREHL_FUSION_BENCH_DUMP": Declared(
        kind="diagnostic",
        default="unset (nothing written)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-fusion.rs test bench_ladder_steps (#[ignore]): a "
            "folder the fused companion's samples and the read-tile mask are written to, for the "
            "plan journal's size estimate (experiments/round-2026-12-08/plan.md); test only."
        ),
        note="Diagnostic of the plan lane, round of 2026-12-08; test only.",
    ),    "STREHL_HIGHLIGHT_REPORT": Declared(
        kind="diagnostic",
        default="unset (nothing is written)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/highlight-fusion.rs REPORT_ENV, note_fused() / note_refused(): "
            "`if let Ok(path) = std::env::var(REPORT_ENV) && !path.trim().is_empty()` appends one "
            "JSON line per fused (or first-refused) plane to that path; unset or blank -> nothing. "
            "A file that cannot be opened or written is SILENTLY skipped (`let _ = writeln!`, "
            "`if let Ok(file)`)."
        ),
        note=(
            "Per-frame highlight-fusion trace (ratio fit, sites, timings) for gate evidence. "
            "Changes no pixels."
        ),
    ),
    "STREHL_HULL": Declared(
        kind="quality",
        default="input-range (the reconstruction is clamped to the input frames' range)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs hull_default() / hull_from() (HULL_ENV), cached in a "
            "OnceLock and read by MergeConfig::default(): unset -> Hull::InputRange; "
            "`input-range`, `per-level` or `unclamped` select that mode; anything else "
            "is refused (an error exit from pyramid::check_environment(), which "
            "run_from calls before any command; a panic for an in-process caller that "
            "skips it)."
        ),
        note=(
            "Hull::InputRange is the fix that took clipping from 1.4043% to 0.0000% "
            "(see STREHL_MERGE's note). `unclamped` exists so the clamp's effect can be "
            "measured interventionally on a real subject; `per-level` is the earlier arm."
        ),
    ),
    "STREHL_SITE_HITS": Declared(
        kind="control",
        default="off",
        verified="measured",
        backend="pyramid",
        evidence=(
            "MEASURED 2026-12-21: with it unset this build gives candidate 23's master of the "
            "32-plane arm of night 11 byte for byte (experiments/quality-fixes-2026-12-18/"
            "qf-specks.md). Code: strehl-cli site-hits.rs parse(): unset, empty, `0` or `off` -> "
            "Mode::Off; `reject` -> Mode::Reject; anything else is refused."
        ),
        note=(
            "`reject` repairs particle strikes: a photosite bright in one shot of a four-shot "
            "group only, on a background much dimmer than itself. Off because it has had no "
            "independent review and no rule 51 timing, and does not reach single-shot stacks, "
            "planes folded as one shot or highlight groups. An arm until then, not a lost default."
        ),
    ),
    "STREHL_SITE_LIFT": Declared(
        kind="quality",
        default="on (twelve-plane merges on the default route fold their site planes lifted)",
        verified="measured",
        backend="pyramid",
        evidence=(
            "MEASURED 2026-12-06: target/release/strehl.exe built from the W7 commit, "
            "`stack D:/StrehlCaptures/stack-1796555766941-2293 --merge pyramid` with every "
            "STREHL_* variable unset except the harness's STREHL_PIXEL_SHIFT/STREHL_CACHE_DIR "
            "and STREHL_OPTICAL_RESTORE=off "
            "(experiments/opportunities-impl-2026-12-05/analysis/render.py): its banner printed "
            "`site lift       : on (STREHL_SITE_LIFT)` and its linear master equals the "
            "STREHL_SITE_LIFT=on master of the switch-off build bit for bit (0 of 180652032 "
            "samples differ); STREHL_SITE_LIFT=off prints `off` and equals that build's "
            "default master (0 differ). "
            "Code: strehl-core pyramid.rs site_lift_default() / site_lift_from() "
            "(SITE_LIFT_ENV), cached in a OnceLock and read by BandMerge::site_lift_for() at "
            "construction: unset or `on` -> on for a twelve-plane (four-shot colour carry) "
            "merge whose configuration config_refusal() accepts (never four planes, never the "
            "per-level hull); `off` -> off; anything else is refused (check_environment()). "
            "Both folds read it from the merge: PlaneCache::ensure / finish_with_report on "
            "the CPU, GpuFold::record_fold / finish_planes (site_haar, site_predict) on the "
            "device."
        ),
        note=(
            "The four-shot zipper fix (docs/proposals/2026-12-site-lift-fold-spec.md): each "
            "colour's four site planes folded as their mean and three gradient-predicted "
            "details, the prediction restored from the merged mean. Ladder scarab, site 3 dark "
            "side, column: -2.31/-2.02/-2.50 % -> -0.02/-0.02/-0.01 %; green column blocks over "
            "3/6/12 % of level 894/171/19 -> 698/113/8 (record: experiments/"
            "opportunities-impl-2026-12-05/README.md, 'The site lift, implemented'). "
            "`off` is the controlled-comparison arm."
        ),
    ),
    "STREHL_SITE_LIFT_DETAIL": Declared(
        kind="control",
        default="sizes",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs site_detail_from() (SITE_DETAIL_ENV): unset or `sizes` is false, `whole` is true, "
            "anything else is an error exit via pyramid::check_environment(), and so is `whole` beside "
            "STREHL_SITE_LIFT=off. Read by BandMerge::site_lift_decision() at construction, for twelve planes only. Both "
            "folds: PlaneCache::ensure on the CPU (Pyramid::keep_whole), GpuFold::record_fold on the device. A stack with "
            "STREHL_PYRAMID_PITS refuses it (PitRead::refusal)."
        ),
        note=(
            "An experiment (experiments/quality-fixes-2026-12-18/qf-glintnet.md), not timed: the three differences "
            "between a colour's four sites are folded whole with the finest size's weights, not size by size. It takes "
            "away the net of 2 px beside glints."
        ),
    ),
    "STREHL_GREEN_PAIR_LIFT": Declared(
        kind="quality",
        default="on (four-plane merges on the default route fold their green pair lifted)",
        verified="measured",
        backend="pyramid",
        evidence=(
            "MEASURED 2026-12-07: target/release/strehl.exe built with the default on; the "
            "byte-freeze rows coffee-bean-20-gate2-pyramid and -pyramid-sidecar moved and were "
            "re-baselined: each row's command with STREHL_GREEN_PAIR_LIFT=off reproduces its "
            "previous hash exactly (27077917..., 8CC35892...), with it unset the new one "
            "(F0AA963E..., E8BEBDE4...); the three estimator rows held. "
            "Code: strehl-core pyramid.rs green_pair_default() / green_pair_from() "
            "(GREEN_PAIR_ENV), cached in a OnceLock and read by BandMerge::site_lift_for() at "
            "construction: unset or `on` -> a four-plane (Bayer) merge whose configuration "
            "config_refusal() accepts folds green as the pair's mean (slot 1) and half their "
            "difference less the part the mean's gradient predicts (slot 2), restored after the "
            "collapse; `off` -> off; anything else is refused (check_environment()). "
            "Both folds: PlaneCache::ensure / finish_with_report on the CPU, "
            "GpuFold::record_fold / finish_planes (site_haar, site_predict in pair mode) on the "
            "device; the render banner prints `green pair lift : on|off`. SessionMerge (opt-in "
            "multi-bracket sessions) has its own fold and does not lift."
        ),
        note=(
            "The four-plane analogue of STREHL_SITE_LIFT: the two green sites share one weight "
            "map, so the fold leaves a green checker where it hands over across a steep ramp. "
            "Ladder scarab folded four-plane (STREHL_CARRY_RGB=off), dark D: pair offset -85.5 % "
            "of level -> +0.2 % (one frame 0.2 %); blocks over 6 % cleared / new: A 186 / 44, "
            "B 253 / 31, C 4674 / 336, native bee 21 / 0. Rule 51: GPU fold unchanged; CPU fold "
            "+0.9 % on A's pass 2, 0 on coffee-bean (record: experiments/"
            "opportunities-impl-2026-12-05/README.md, 'The green pair'). `off` is the "
            "controlled-comparison arm."
        ),
    ),
    "STREHL_GLINT_LAYER": Declared(
        kind="control",
        default="on (`depth`: glints drawn from their own focus, RESTORE=split; `off` is the election's picture)",
        verified="measured",
        backend="pyramid",
        evidence=(
            "On by default since 2026-12-08 (merge_cmd/glint-layer.rs DEFAULT_ON = true): "
            "MEASURED experiments/round-2026-12-08/glint-ship.md: split4 masters equal the gs3c "
            "masters by sha256 (scarab off f60451b2f063, split4 350c6dd9c412); glint size over "
            "own focus 1.164 against off 1.921; frame-anchored gate (rims.md) passes on scarab, "
            "wing and both butterflies; 0 ghost blocks at 10x, 0 samples changed outside the "
            "mask; weevil GS5 0.999; rule 51 +2.0 to +4.4 % (scarab and f/8 butterfly, GPU and "
            "CPU fold, first and later). "
            "Before: DEFAULT_ON = false since the independent review "
            "(experiments/software-round-2026-12-07/review.md): MEASURED 229 16 px blocks on the "
            "green scarab and 156 on a dragonfly wing where `depth` is over 10x brighter than "
            "`off` (pasted defocused light beside silhouettes and over dark membrane), and the "
            "layer undoes the restoration inside its mask. Earlier, on by default: "
            "MEASURED 2026-12-07 (experiments/night-2026-12-07/gs3.md, section 5): the default "
            "build's banner prints `glint layer     : on (STREHL_GLINT_LAYER, default; =off "
            "disables it)` on the green scarab and the butterfly, and their linear masters equal "
            "the STREHL_GLINT_LAYER=depth masters of the timed build bit for bit; "
            "STREHL_GLINT_LAYER=off equals the previous default's masters (the switch-off "
            "build's hashes). Code: merge_cmd/glint-layer.rs settings(): unset or empty -> "
            "DEFAULT_ON (then true), `depth`/`on`/`1` -> on, `off`/`0` -> off, anything else is "
            "refused. begin() runs it only where depth_guide::tap_active() (the optical "
            "restoration's depth tap: four-shot colour carry) and not in the CA preview or the "
            "temporal consumer; a defaulted render without the tap prints nothing. Both folds: "
            "glint_layer::add on the host, gl_cells / gl_accum (fold.wgsl) on the device, "
            "masters bit-identical between them."
        ),
        note=(
            "Reworked by lane gs3b (experiments/software-round-2026-12-07/gs3b.md), still off "
            "by default: noise-excess weight, the election must hold the core, light "
            "conservation, the layer restored with the picture, a low-pass ring, and the "
            "development (tone, knee, ground key) measured without the layer; 0 ghost blocks "
            "and 0 linear and sRGB samples changed outside the mask on the scarab, wing and "
            "butterfly. "
            "GS3 of docs/proposals/2026-12-specular-subject-quality-plan.md as the night of "
            "2026-12-07 built it: render over own-focus glint size, scarab 0-1 plane bin "
            "2.12 -> 1.04, butterfly 1.23 -> 1.04; 0 samples differ outside the layer's mask; "
            "rule 51 GPU fold +0.5 % / +1.1 %, CPU fold +3.0 % / +0.6 %. `off` is the "
            "comparison arm."
        ),
    ),
    "STREHL_GLINT_LAYER_POWER": Declared(
        kind="control",
        default="4",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs settings(): parse_env::<u32>(POWER_ENV) unwrap_or(POWER = "
            "4); 1 to 4 accepted, anything else refused. The power of the layer's weight."
        ),
        note="Experiment arm of the glint layer (gs3.md parameter search); 4 measured best.",
    ),
    "STREHL_GLINT_LAYER_CORE": Declared(
        kind="control",
        default="8 (times the local body level)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs settings(): parse_env::<f32>(CORE_ENV) unwrap_or(CORE = "
            "8.0); 2 to 64 accepted, anything else refused. The mask's core threshold."
        ),
        note="Experiment arm of the glint layer (gs3.md parameter search).",
    ),
    "STREHL_GLINT_LAYER_RADIUS": Declared(
        kind="control",
        default="4 (plane px)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs settings(): parse_env::<usize>(RADIUS_ENV) unwrap_or("
            "RADIUS = 4); at most 16. The mask's growth around each core."
        ),
        note="Experiment arm of the glint layer; radii 0-2 leave the election's disc rims.",
    ),
    "STREHL_GLINT_LAYER_RING": Declared(
        kind="control",
        default="lowpass (the picture less the low-pass part of its excess over the layer)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs settings(): unset, empty or `lowpass` -> Ring::LowPass; "
            "`min` -> Ring::Min (the first build); `layer` -> Ring::Layer; anything else "
            "refused. Read by layered()."
        ),
        note=(
            "gs3b (experiments/software-round-2026-12-07/gs3b.md): `min` is the first build's "
            "ring. Its note that `layer` lifts a veil in the ring (body level x1.4-1.7 on the "
            "scarab) was for an earlier layer. Today's, MEASURED by the review of 2026-12-24 "
            "(reviews/qf-glintring.md section 3, veil.py; six stacks): the level of the ring's zone "
            "rises by 1 to 7 % at the median; against the glint's own plane it goes from 0.91-0.97 "
            "to 0.95-0.99 on five stacks and from 1.02 to 1.11 on the green scarab, a small veil."
        ),
    ),
    "STREHL_GLINT_LAYER_RING_SIGMA": Declared(
        kind="control",
        default="0.6 (master px)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs settings(): parse_env::<f32>(RING_SIGMA_ENV) unwrap_or("
            "RING_SIGMA = 0.6); 0.5 to 8 accepted. The ring's low-pass sigma."
        ),
        note="gs3b arm: 2 leaves dark rims around compacted glints on the scarab pronotum.",
    ),
    "STREHL_GLINT_LAYER_RIM": Declared(
        kind="control",
        default="off (red and blue smoothed against the cut green)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs settings(): word_env(RIM_ENV), off or measured. `measured` -> "
            "smooth_chroma keeps the layer's red and blue as measured to 1 px of a sample "
            "RESTORE=split cut, back to the smoothed values by 3 px. Read only with RESTORE=split."
        ),
        note=(
            "Candidate, off until reviewed and timed (rule 51). Lanes qf-glintsquares, qf-glintring: removes the pale outline round bright glints of four-shot stacks; "
            "experiments/quality-fixes-2026-12-18/qf-glintsquares.md."
        ),
    ),
    "STREHL_GLINT_LAYER_SPARE": Declared(
        kind="control",
        default="off (the layer is drawn over lit lines and small glints beside a brighter one)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs settings(): word_env(SPARE_ENV), off or vouched. `vouched` -> "
            "each pixel keeps the shot that shows the most of a thin lit thing (glint-spare.rs, "
            "`gl_open` and `gl_line` on the device), and layered() lowers the cores and the mask by "
            "glint_spare::guard()."
        ),
        note=(
            "Candidate, off until reviewed and timed (rule 51). Lane qf-glintlines; "
            "experiments/quality-fixes-2026-12-18/qf-glintlines/README.md."
        ),
    ),
    "STREHL_GLINT_LAYER_SPLIT_CAP": Declared(
        kind="control",
        default="4 (optical_restore::BODY_CAP, GR1's cap; read only with RESTORE=split)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs settings(): parse_env::<f32>(SPLIT_CAP_ENV) unwrap_or("
            "optical_restore::BODY_CAP); 1 to 64 accepted. The cap of RESTORE=split, a multiple "
            "of the local body level (optical_restore::body_blocks on the layered rows, at least "
            "the restoration's root offset)."
        ),
        note="gs3c arm; the cap search and gates are in experiments/software-round-2026-12-07/gs3c.md.",
    ),
    "STREHL_RESTORE_NOISE_GATE": Declared(
        kind="quality",
        default="on, lambda 1 (since 2026-12-09; `off` keeps the restoration's increment whole everywhere)",
        verified="measured",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs noise_gate(): `off` or `0` -> None; unset, empty, `on` "
            "or `1` -> lambda 1; a number 0.25 to 16 -> lambda; anything else refused. restore(): with "
            "Some, each channel's increment is scaled by gate_weights() (the injected model, "
            "set_noise). MEASURED 2026-12-09 (root): the life-size weevil's linear master with "
            "the new default equals the reviewed gate arm (75eed9c8198d...) and with `off` the old "
            "default (3558eff305e1...). Rule 51, medians of 3: close weevil GPU fold 17.74 -> "
            "17.87 s, CPU fold 146.64 -> 146.45 s; butterfly GPU fold 35.66 -> 36.95 s; the "
            "restoration phase +0.6-1.0 s. Byte-freeze 5/5 unchanged (no row restores)."
        ),
        note=(
            "Edges lane (experiments/fixes-2026-12-09/edges.md): DEFAULT ON since 2026-12-09 after "
            "the review lane's phase 2 (FLIP WITH CONDITIONS; lambda 0.5 is the fallback if dim "
            f"surfaces look flattened). Record: experiments/fixes-2026-12-09/README.md"
        ),
    ),
    "STREHL_RESTORE_NOISE_GATE_SIGMA": Declared(
        kind="control",
        default="2 px (read only with STREHL_RESTORE_NOISE_GATE on)",
        verified="code",
        backend="pyramid",
        evidence="merge_cmd/optical-restore.rs noise_gate(): NOISE_GATE_SIGMA_ENV parsed, 0.5 to 8 accepted, unwrap NOISE_GATE_SIGMA.",
        note="Edges lane experiment knob.",
    ),
    "STREHL_RESTORE_MEMBER_FALLBACK": Declared(
        kind="quality",
        default="on (a windows-first member-1 plan leaving fewer than 8 cool tiles is judged on the merged planes)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs member_fallback() and refuse_hot_tiles_in(): under windows-first the "
            "near-clip verdicts are member 1's at the base's range; when they leave fewer than MIN_TILES (8) tiles "
            "cool and the merged planes at STREHL_RESTORE_CLIP's level leave 8 or more, `on` clears the member-1 "
            "plan and judges the same tiles there, as the witness path does; otherwise member 1's verdicts; `off` "
            "keeps them always (lane restore-plan, 2026-12-13: E1 restored again)."
        ),
        note="Lane restore-plan: the restoration lost on highlight-ladder stacks under windows-first, restored.",
    ),
    "STREHL_RESTORE_CLIP": Declared(
        kind="quality",
        default="step (the base's range unless it leaves fewer than MIN_TILES tiles, then the next fused ceiling)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs clip_mode(): unset, empty or `step` -> Step; `fused` -> "
            "Fused; `base` -> Base; anything else refused. near_clip()/clip_level(): Base and any "
            "render without fusion (fused_ceilings() == [1]) test CLIP_FRACTION of the base's range; "
            "Step keeps it while at least MIN_TILES (8) planned tiles stay under it. Author-MEASURED "
            "(experiments/fixes2-2026-12-09/highlights.md): master and result bytes unchanged on five "
            "stacks where the base leaves 8 tiles; E1 arm B restored (was NOT APPLIED)."
        ),
        note=(
            "Highlights lane, fix round 2 of 2026-12-09; reviewed in "
            "experiments/fixes2-2026-12-09/review.md. `fused` measured worse (blend transfer "
            "0.93 -> 0.79) and is an experiment arm."
        ),
    ),
    "STREHL_CA_PREVIEW_DUMP": Declared(
        kind="diagnostic",
        default="unset (nothing is written)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd.rs ca_refine::capture(): when set to a path, writes the lateral-colour refinement "
            "preview's measured mosaic there (f32 little-endian) and its size beside it (extension json); "
            "changes no render (lane gate-windows: B5 and g masters identical with and without it)."
        ),
        note="Lane gate-windows diagnostic for the refinement's preview, read by gw-ca-probe.",
    ),
    "STREHL_CA_PREVIEW_MEASURE": Declared(
        kind="control",
        default="band on a four-shot render under windows-first (the default); mosaic otherwise",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd.rs ca_refine::preview_measure(): unset or empty -> Band when "
            "pixel_shift_cmd::windows_first_in_force() (a four-shot render, STREHL_PIXEL_SHIFT_OFFSETS "
            "unset or windows-first), else Mosaic; `mosaic`, `rgb` or `band` choose; anything else "
            "refused. Mosaic is the witness-era own-site "
            "measurement (capture()); rgb and band measure the carried full colour (capture_rgb())."
        ),
        note="Lane gate-windows experiment knob for the refinement preview's measurement.",
    ),
    "STREHL_CA_PREVIEW_GROUPS": Declared(
        kind="control",
        default="unset (the preview folds the render's own groups)",
        verified="code",
        backend="pyramid",
        evidence=(
            "pixel-shift-cmd.rs StackGroups::for_ca_preview(): `member1` under windows-first folds every "
            "group as its member 1 in the refinement preview (lane gate-windows round 2's withdrawn fix)."
        ),
        note="Lane gate-windows control arm, refuted by review at the master.",
    ),
    "STREHL_RESTORE_PLAN_LOG": Declared(
        kind="diagnostic",
        default="unset (nothing is logged)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/optical-restore.rs refuse_hot_tiles(): `1` logs the restoration's tiles, frames "
            "and near-clip verdicts; changes no render (B5 today's master identical with it)."
        ),
        note="Lane gate-windows diagnostic for comparing the restoration's plan between arms.",
    ),
    "STREHL_MEMBER_PLAN_CHECK": Declared(
        kind="diagnostic",
        default="unset (no check)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/member-plan.rs check_cpu()/record(): `1` measures each frame's member-1 plan on the CPU "
            "beside the device's and logs how many values differ (lane gate-windows round 5); changes no render."
        ),
        note="Lane gate-windows diagnostic: the member-1 plan measured on the device against the CPU.",
    ),
    "STREHL_RESTORE_GEAR_PROBE": Declared(
        kind="diagnostic",
        default="unset (nothing is written)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/restore-gear-probe.rs and optical-restore.rs restore(): a path writes each usable "
            "tile's radial spectra and the restoration's design as JSON; changes no render."
        ),
        note="Lane restore-gear measurement round: estimator noise against tile count, offline.",
    ),
    "STREHL_RESTORE_MIN_TILES": Declared(
        kind="control",
        default="unset (8, the shipped limit)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/restore-gear-probe.rs min_tiles(): 1 to 8 sets restore()'s least number of usable "
            "tiles; the near-clip level's step search keeps 8."
        ),
        note="Lane restore-gear experiment: the eight-tile check bypassed, with pinned measurements.",
    ),
    "STREHL_RESTORE_BLEND_PIN": Declared(
        kind="control",
        default="unset (the blend transfer is measured on the tiles)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/restore-gear-probe.rs blend_pin(): three constants or a JSON file replace the "
            "measured blend transfer per channel, unclipped."
        ),
        note="Lane restore-gear experiment: what a stored blend transfer would do, right or wrong.",
    ),
    "STREHL_RESTORE_STORED_WHEN_SHORT": Declared(
        kind="quality",
        default="on (a stack with 1 to 7 usable tiles takes a screened stored cutoff of its gear; off: not restored)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/restore-gear.rs short_rule() and optical-restore.rs choose_cutoffs_short(): `on` "
            "restores a stack with 1 to 7 usable tiles on the nearest stored cutoff of its gear, with a blend "
            "transfer of 1 on that path only; none, or no tile, not restored. A stack with 8 or more usable "
            "tiles is as before. `off` byte-identical to the build before the flip (lane restore-gear rounds 4, 5 "
            "and the flip)."
        ),
        note="Lane restore-gear: on by default since the owner's yes of 2026-12-11; `off` restores no short stack.",
    ),
    "STREHL_DEPTH_PEAK_FOCUS": Declared(
        kind="quality",
        default="off (the focus-peak test smooths and counts in frames, as before)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/depth-guide.rs peak_scale()/scale_for() and axial-colour.rs peak_scaled(): `on`, in a stack "
            "whose manifest step is coarser than PEAK_REF_STEP (20 lens units) and whose frames are its planes, the "
            "peak test's smoothing and its run over 30 % are kept in focus distance and the contrast reads the "
            "fitted vertex; at 20 units or finer the test is today's, unchanged. Off byte-identical (lane "
            "restore-short)."
        ),
        note="Lane restore-short: the focus-peak test in focus distance for coarse steps; an experiment, off.",
    ),
    "STREHL_DEPTH_PEAK_WIDTHS": Declared(
        kind="diagnostic",
        default="unset (nothing is written)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/depth-guide.rs write_peak_widths(): a path writes, per cell with a finest-band peak, the "
            "smoothed curve's width over 30 % of its peak in frames (f32) and a JSON sidecar; changes no render."
        ),
        note="Lane restore-short diagnostic: the engine's own focus-curve width, for the planner's step guard.",
    ),
    "STREHL_RESTORE_SAY_WHY": Declared(
        kind="diagnostic",
        default="on (a picture written without its defaulted restoration says why in plain words; `off`: candidate 10's text)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/restore-short.rs say_why(), on unless `off`, and optical-restore.rs not_applied()/abandon()/"
            "the activation blockers: one log line 'optical restore : NOT RESTORED -- <plain words>' and a plain= "
            "token on the desktop's event=optical-restore state=off line, which the Stack station's checks show in "
            "place of the reason; every skipping branch has its own sentence; changes no pixel. `off`: the log and "
            "the event are candidate 10's byte for byte (lane restore-short, the root's ruling after its review)."
        ),
        note="Lane restore-short: the plain line for a picture written without its restoration; on by default.",
    ),
    "STREHL_RESTORE_SHORT_STAND_IN": Declared(
        kind="quality",
        default="off (a short stack with no screened stored fit within 1 000 units is not restored)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/restore-short.rs own_fit_cannot_measure() and optical-restore.rs choose_cutoffs_short(): "
            "`on`: a stack with 1 to 7 usable tiles, no screened stored fit, and an own fit that cannot measure "
            "the cutoff either (the long path's stand-in condition) takes stand_in()'s fit, the one a long stack "
            "of the gear takes then; blend transfer 1. Off byte-identical (lane restore-short)."
        ),
        note=(
            "Lane restore-short: NOT OFFERED. It reads unscreened stored values, which is unsafe: the review planted "
            "an unscreened 0.55 and it was taken silently (designed rise x2.07 against x1.61). Kept off."
        ),
    ),
    "STREHL_RESTORE_STEADY_CUTOFF": Declared(
        kind="quality",
        default="off (a long stack restores on its own joint fit whether or not it passes the screen, as before)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/restore-steady.rs decide() and optical-restore.rs steady_cutoffs(): `on`, a joint fit that "
            "measures and passes the screen is used and stored as before; otherwise a screened stored fit of the "
            "gear within 1 000 focus units, else green's own fit when it stands on its own (not at its ceiling, a "
            "zero inside the fit window, no signal past it), else not restored; never another focus band's or an "
            "unscreened fit; a short stack never takes the long path's stand-in. Adds a 'steady cutoff' log line "
            "and tokens to event=optical-restore. Off byte-identical (lane qf-cutoff)."
        ),
        note="Lane qf-cutoff (quality fixes of 2026-12-18, Q16): one capture restores alike in every render; off.",
    ),
    "STREHL_HIGHLIGHT_EDGE": Declared(
        kind="control",
        default="off (a shorter exposure takes every site within two photosites of its pull's sixteen samples, as before)",
        verified="code",
        backend="pyramid",
        evidence=(
            "highlight-edge.rs held() and LongTiles, Fusion::apply_planes, the device's hl_blend (flag 32) and hl_four: "
            "`long`, the shorter exposure is let in by the brightest of the four photosites round the site, the long "
            "exposure's pull is kept between those four samples, and the shorter one's at the least of them or above, and "
            "at the most of them or below where none of the four is clipped. `colour` goes by the brightest of the four in the "
            "site's own colour, and by all colours as far as the two exposures disagree at the photosite (edge::apart, the "
            "device's hl_apart); without the carried colours it is `long`. A demoted base group and the lateral-colour preview blend "
            "as off; anything but off, long or colour fails the render. Off byte-identical (lane qf-joinblack)."
        ),
        note="Lane qf-joinblack: black and one-coloured pixels beside a clipped glint; off, not timed.",
    ),
    "STREHL_HIGHLIGHT_PINNED_HUE": Declared(
        kind="quality",
        default="auto (a fused frame lifts only when its companion holds a photosite at its pin; "
        "`off` gives the render of before)",
        verified="code",
        backend="pyramid",
        evidence=(
            "highlight-fusion.rs pinned_hue() and Fusion::apply_planes, the device's hl_pin_max and hl_blend "
            "(flag 8): `lift`, at a photosite where any colour's companion sample reaches the companion's pin, "
            "each colour at 0.9 of that pin or more is raised to the largest white-balanced level of the "
            "photosite's colours under that share (all its colours' when every one is clipped), never lowered; the lateral-colour preview blends as off. "
            "`auto` (lane qf-pinned-auto): a fused frame takes lift only when its companion holds one or more "
            "photosites at its own pin in its shortest fused rung (auto_choice, AUTO_MIN_CLIPPED = 1, clipped_photosites; the Checks sentence keeps its own 256), else the off "
            "path exactly; anything but off, lift or auto fails the render at its start. Off byte-identical."
        ),
        note="Lane qf-pinned (quality fixes of 2026-12-18, Q17): violet inside white where every rung pins; "
        "default auto since lane qf-pinned-auto's default commit (the owner's yes).",
    ),
    "STREHL_RESTORE_BLEND": Declared(
        kind="quality",
        default="measured (the blend transfer measured on the usable tiles)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/restore-gear.rs blend_for() and optical-restore.rs restore(): `one` sets the blend "
            "transfer to 1 at every frequency and logs the measured one, unused (lane restore-gear round 4); "
            "`floor` holds the measured transfer at no less than 0.95 (round 5). Experiment arms. "
            "STREHL_RESTORE_BLEND_PIN takes precedence."
        ),
        note="Lane restore-gear round 4, switch 2; changes shipped stacks when on (deep subjects lift more).",
    ),
    "STREHL_RESTORE_CUTOFF_CHECK": Declared(
        kind="diagnostic",
        default="off (no check)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/restore-gear.rs cutoff_check() and optical-restore.rs restore(): `on` logs check A "
            "(green's own fit over a stored or given green cutoff, outside 0.90-1.10) and check B (green "
            "reference signal-to-noise past the cutoff used, over 1) and adds check= to the desktop's "
            "report; changes no pixel."
        ),
        note="Lane restore-gear round 4, switch 3; the desktop shows a flagged check on the Checks line.",
    ),
    "STREHL_HIGHLIGHT_HANDOVER": Declared(
        kind="quality",
        default="window (7 x 7 photosite window sums at flat sites, every 6 photosites)",
        verified="code",
        backend="pyramid",
        evidence=(
            "highlight-fusion.rs handover_mode(): unset, empty or `window` -> Window; `site` -> "
            "the per-photosite test as before; anything else refused (checked in pair()). "
            "handover_samples() compares k*companion/base summed over a window where the base "
            "is flat (max <= HANDOVER_FLAT 1.5 x min) and its mean lies in the band. "
            "Author-MEASURED (experiments/fixes2-2026-12-09/handover.md): masters byte-identical "
            "on E1, M1 and the 99-plane stack; the 1.6 s overexposed capture fuses 16 planes "
            "(5 refused under `site`) with neutral highlights; unit test reads a 1/3-photosite "
            "shifted, softer companion at 0.9996 (site 0.862) and a planted 5 % ratio at 1.0496."
        ),
        note=(
            "Fix round 2, evening of 2026-12-09 (owner yes to a hand-over robust to "
            "registration, experiments/fixes2-2026-12-09/longbase.md item 1). `site` is the "
            "previous test, kept as an arm."
        ),
    ),
    "STREHL_TONE_PIN": Declared(
        kind="control",
        default="base (pinned judged at the base exposure's ceiling); `step` is an experiment arm",
        verified="code",
        backend="pyramid",
        evidence=(
            "tone-subject.rs Pins::new(): `step` -> stepped; unset, empty or `base` -> the base's "
            "ceiling only; anything else refused. Stepped only when the render is fused "
            "(Render::unfused_ceiling) and the published ceilings (set_fused_ceilings, merge_cmd.rs "
            "write_merged_observed_with_reconstruction) end at the writer's headroom; measure_with() "
            "takes the first level with at most PIN_SHARE_LIMIT of the subject. Acts only with a "
            "subject outline. Author-MEASURED: bytes unchanged on five stacks under the limit."
        ),
        note=(
            "Highlights lane, fix round 2 of 2026-12-09; reviewed in "
            "experiments/fixes2-2026-12-09/review.md (the 2.5 % limit is fitted on one stack that "
            "fires, measured with another framing's outline; a planted sheen over 3 % of a correctly "
            "exposed body moves white +3.06 stops). Default returned to `base` by the root on the "
            "review; a body test is owed before `step` is a candidate."
        ),
    ),
    "STREHL_GLINT_LAYER_WEIGHT": Declared(
        kind="control",
        default="excess (band-0 energy above 1.25 x its expected noise, the injected model)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs settings(): unset, empty or `excess` -> WEIGHT_EXCESS; "
            "`snr` -> WEIGHT_SNR; `energy` -> WEIGHT_ENERGY (the first build); anything else "
            "refused. cell_weights() on the host, gl_var / gl_cells (fold.wgsl) on the device."
        ),
        note=(
            "gs3b: `energy` (raw energy, brightness-biased in noise) is the first build's; "
            "`snr` draws the scarab's glints as defocused discs (fused glint pixels carry the "
            "ratio squared in their variance and divide the in-focus frame's weight down)."
        ),
    ),
    "STREHL_GLINT_LAYER_BRIGHT": Declared(
        kind="control",
        default="0 (no brightness test)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs settings(): parse_env::<f32>(BRIGHT_ENV) unwrap_or("
            "BRIGHT = 0.0); 0 to 4 accepted. A fraction of the white level the election's "
            "green must reach at a core."
        ),
        note="gs3b arm: at 0.8 of white it kept the scarab's pronotum glints out (median 0.09).",
    ),
    "STREHL_GLINT_LAYER_CONSERVE": Declared(
        kind="control",
        default="2 (the layer's box mean at most twice the election's)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs settings(): parse_env::<f32>(CONSERVE_ENV) unwrap_or("
            "CONSERVE = 2.0); 0 (off) or 1 to 8 accepted. Read by layered()."
        ),
        note="gs3b: q = box(layer)/box(election) reads 1.0-2.0 at the scarab's glints, 17-30 at the review's ghosts.",
    ),
    "STREHL_GLINT_LAYER_CORE_TEST": Declared(
        kind="control",
        default="held (the larger green, the election holding at least half the core level)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs settings(): unset, empty or `held` -> CoreTest::Held; "
            "`election` -> Election; `either` -> Either (the first build); anything else "
            "refused."
        ),
        note="gs3b arm; `either` lets a bright layer value qualify itself (the review's ghosts).",
    ),
    "STREHL_GLINT_LAYER_RESTORE": Declared(
        kind="control",
        default="split (cap STREHL_GLINT_LAYER_SPLIT_CAP, 4: the body restored, the peaks carried)",
        verified="measured",
        backend="pyramid",
        evidence=(
            "Default `split` since 2026-12-08 (experiments/round-2026-12-08/glint-ship.md): "
            "scarab glint size 1.164 against `on` 1.230 with the frame-anchored gate passing "
            "for both. merge_cmd/glint-layer.rs settings(): unset or `split` -> split; `on` -> "
            "restore; `ring` -> "
            "restored, then the cores take back the values the layer drew (carry_cores); "
            "`split` -> under the mask each sample above STREHL_GLINT_LAYER_SPLIT_CAP x its "
            "local body level is cut to that cap before the development and the excess added "
            "back unfiltered at blend() (gs3c); "
            "`off` -> blended after the restoration, unrestored (the first build); anything "
            "else refused. merge_cmd.rs passes layered() rows to optical_restore::restore()."
        ),
        note=(
            "gs3b arm; `off` undoes the restoration's gain inside the mask (review section "
            "1.3); restoring widens the compacted glints (scarab render over own focus: on "
            "1.23, ring 1.16, off 1.06)."
        ),
    ),
    "STREHL_GLINT_LAYER_CUT": Declared(
        kind="control",
        default="on (the same bits as `off`, the layer's work where it is read)",
        verified="measured",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs settings(): unset, empty or `on` -> cut; `off` -> the "
            "work as lane gs3b built it; anything else refused. Cut: frame_cells() on the "
            "threads that prepare a frame (FramePrep::prepare), add_cells() on the fold thread "
            "(one pass, skipping samples whose weight is exactly 0 and whose planes are "
            "finite); after the fold optical_restore::carry_where (core::convolve_where), "
            "colour_carry::smooth_chroma_where, axial_colour::blur_where and "
            "body_blocks_where on the 64 px tiles the mask reads. Unit tests: "
            "the_carried_restoration_at_its_tiles_equals_the_whole_images, "
            "the_chroma_smoothing_at_its_tiles_equals_the_whole_images, "
            "tiled_convolution_equals_the_row_sweep (sparse arm), "
            "adding_prepared_weights_equals_adding_the_frame. MEASURED 2026-12-08 (lane "
            "glint-ship, sha256 of linear masters): cut = `off` = the published uncut masters, "
            "GPU fold, on the green scarab (RESTORE=split 350c6dd9c412, on 1f5b2aefab62) and "
            "the dragonfly wing (7344f92bdd88, 1ec01d7f1217); CPU fold cut and `off` = the GPU "
            "fold on the scarab, CPU fold cut = GPU fold on the wing and the f/8 butterfly "
            "(1ec38ca1bbcb). Fold thread on the CPU fold, scarab: 79.7 -> 19.2 ms a frame "
            "(host not quiet); rule 51 timings in the lane record."
        ),
        note=(
            "Lane glint-ship (experiments/round-2026-12-08/glint-ship.md): `off` is the "
            "control for the cost cut; masters bit-identical between the two on both folds."
        ),
    ),
    "STREHL_GLINT_LAYER_DUMP": Declared(
        kind="diagnostic",
        default="unset (nothing written)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/glint-layer.rs layered(): a non-empty prefix writes <prefix>-mask.f32, "
            "<prefix>-g.f32 (the layer's green), -core.f32, -e.f32 (the election's green), "
            "-body.f32 and <prefix>.json; output unchanged."
        ),
        note="Measurement hook of experiments/night-2026-12-07/gs3/gates.py.",
    ),
    "STREHL_LENS_TEST_CHILD": Declared(
        kind="control",
        default="unset (the child test returns immediately)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/lens-research.rs artifact_tests: "
            "map_only_defect_selector_is_refused_without_mutating_the_test_environment() re-executes the test "
            "binary with `.env(\"STREHL_LENS_TEST_CHILD\", mode)` (line 1601) for modes `map-only`, "
            "`explicit-off`, `invalid-zero`; defect_environment_child() (line 1626) returns when unset, "
            "expects an Err for `invalid-zero`, Ok for `explicit-off`, and treats ANY other value as the "
            "map-only case (asserts the guard refuses). No product code reads it."
        ),
        note=(
            "Test-only process-isolation marker so the defect-environment guard can be tested without "
            "mutating the parent test process's environment (research-lens-warp tests)."
        ),
    ),
    "STREHL_LIGHTING_DUMP": Declared(
        kind="diagnostic",
        default="unset (nothing is written)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/session-consumer.rs (multi-stack build), lighting/pose layer block of the "
            "session render: line 1409 at time of reading `if let Some(dir) = "
            "std::env::var_os(\"STREHL_LIGHTING_DUMP\")` calls session_lighting_fusion::dump(..)? on the "
            "captured groups before fuse() -- a write failure FAILS the render; line 1317 also dumps each "
            "detached pass's planes to `<dir>/detached-N`, ignoring write errors. Any value is a directory; "
            "unset writes nothing. Only reached when there are two or more lighting groups or a detached pass "
            "and no --only-pass."
        ),
        note=(
            "Writes meta.json plus raw planes so lighting fusion can be studied without re-merging "
            "(read back by STREHL_LIGHTING_FROM_DUMP and the ignored dump tests). The desktop strips every "
            "STREHL_* variable from render children (jobs.rs remove_experimental_overrides)."
        ),
    ),
    "STREHL_LIGHTING_DUMP_GROUPS": Declared(
        kind="diagnostic",
        default="unset (every group in the dump is used)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/session-consumer.rs (line 1205 at time of reading), read only under "
            "STREHL_LIGHTING_FROM_DUMP: `std::env::var(\"STREHL_LIGHTING_DUMP_GROUPS\").ok().and_then(|v| "
            "v.parse::<usize>().ok())` then `loaded.truncate(n.max(1))`. A value that is not a usize (typo, "
            "negative, `all`) is SILENTLY IGNORED and every group is kept; `0` keeps one group."
        ),
        note="Restricts a develop-from-dump diagnostic run to the dump's first N lighting groups.",
    ),
    "STREHL_LIGHTING_DUMP_IN": Declared(
        kind="control",
        default="unset (the ignored test panics if run without it)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/session-lighting-fusion.rs lighting_fusion_from_dump() (line 2258 at time "
            "of reading): `std::env::var_os(\"STREHL_LIGHTING_DUMP_IN\").expect(..)` -- unset PANICS; any "
            "value is a dump directory read with load_dump(..).unwrap()."
        ),
        note=(
            "Test-only input to the #[ignore = \"needs a lighting-fusion dump\"] test lighting_fusion_from_dump "
            "(multi-stack build), which re-runs fuse() offline on a STREHL_LIGHTING_DUMP."
        ),
    ),
    "STREHL_LIGHTING_DUMP_OUT": Declared(
        kind="diagnostic",
        default="unset (the ignored test panics if run without it)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/session-lighting-fusion.rs lighting_fusion_from_dump() (line 2259 at time "
            "of reading): `std::env::var_os(\"STREHL_LIGHTING_DUMP_OUT\").expect(..)` -- unset PANICS; any "
            "value is the directory the fused planes are dumped to (dump(..).unwrap())."
        ),
        note="Test-only output artifact of the #[ignore] test lighting_fusion_from_dump.",
    ),
    "STREHL_LIGHTING_FROM_DUMP": Declared(
        kind="diagnostic",
        default="unset (lighting groups are merged as usual)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/session-consumer.rs (line 1201 at time of reading, multi-stack build): "
            "`if let Some(dir) = std::env::var_os(\"STREHL_LIGHTING_FROM_DUMP\")` loads a previous dump with "
            "session_lighting_fusion::load_dump(..)? (a bad path is an error), ensure!s its size matches the "
            "canvas, and then merges NO lighting groups (merge_groups is empty), developing from the dump. "
            "Any value is a directory; unset merges normally."
        ),
        note=(
            "Restricts the session render for diagnosis: develop/fuse from a STREHL_LIGHTING_DUMP instead of "
            "re-merging; optionally truncated by STREHL_LIGHTING_DUMP_GROUPS."
        ),
    ),
    "STREHL_LOCAL_PLACEMENT_FILE": Declared(
        kind="control",
        default="unset (global alignment placement only)",
        verified="code",
        backend="pyramid",
        evidence=(
            "Resolver is outside crates/: experiments/full-context-placement/implementation.rs "
            "(include!d as align_cmd::local_placement under feature native-direct-planes) const ENV and "
            "configuration(): unset -> None; otherwise must be an absolute JSON path, requires "
            "STREHL_DIRECT_PLANES not off and fullres gather, refuses the directional demosaic and "
            "STREHL_GATE_FLOOR=debug, and parses JSON with deny_unknown_fields (errors, not defaults). "
            "merge_cmd.rs run(): with the feature, local placement requires --merge pyramid; WITHOUT it any "
            "value is refused (ensure!, line 3181). Guards: direct-cfa-gather.rs preflight() and "
            "lens-research.rs validate_overrides() refuse any value (even `off`); "
            "merge_cmd/sensor-master.rs Provenance::capture() hashes the named file as an auxiliary input; "
            "many experiments/ adapters refuse it."
        ),
        note=(
            "Experimental stack-scoped local source placement (\"Geometry is runtime data\"); input file "
            "naming per-frame source deltas. No quality claim in code."
        ),
    ),
    "STREHL_M194B_": Declared(
        kind="control",
        default="unset (the ignored M194b tests fail with `missing STREHL_M194B_<NAME>`)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/merge_cmd/known-scene-benchmark.rs (#[cfg(test)] module in "
            "merge_cmd.rs) const PREFIX, a format! prefix: env(name) reads `STREHL_M194B_` + "
            "MANIFEST, MANIFEST_SHA256, PLAN, MODE, PLAN_SHA256, SUBSET, OUTPUT, RECEIPT, "
            "CONFIDENCE, DIAGNOSTIC (only `white-floor-isolation` accepted, paired with "
            "STREHL_GATE_FLOOR=white). controlled_environment_configured() refuses other STREHL_* "
            "render overrides but accepts ANY key starting with the prefix, so a misspelt "
            "STREHL_M194B_ suffix is silently ignored (a required one then fails as missing)."
        ),
        note=(
            "Test-only prefix for the ignored M194b known-scene benchmark tests "
            "(m194b_known_scene_consumer and feature-gated siblings); production arithmetic "
            "unchanged."
        ),
    ),
    "STREHL_M194D_ADMISSION": Declared(
        kind="control",
        default="unset (the ignored M194d test errors `missing STREHL_M194D_ADMISSION`)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/merge_cmd/band-admission-benchmark.rs ADMISSION_ENV / "
            "parse_admission(): `hard-floor` or `floor-pedestal-v1`, anything else -> bail. "
            "known-scene-benchmark.rs run_known_scene_consumer_modes() checks the variable equals "
            "the mode under test and controlled_environment_configured() admits it only for M194d."
        ),
        note=(
            "Benchmark-only: selects the band-admission arm for the ignored test "
            "m194d_known_scene_consumer (merge_cmd tests). Production MergeConfig default stays "
            "AdmissionMode::HardFloor (m194d_defaults_and_explicit_option)."
        ),
    ),
    "STREHL_M194F_": Declared(
        kind="control",
        default="unset (the ignored M194f bridge test fails with `missing STREHL_M194F_<NAME>`)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/merge_cmd/joint-pupil-bridge.rs const F_PREFIX, a format! "
            "prefix (env(name) at ~1051). The environment check (~1089) rejects any "
            "`STREHL_M194F_<suffix>` not in its key list (MODE, PLAN, OBSERVER, CONFIDENCE, "
            "EXPOSURE, WB_MODE, PLAN_SHA256, OUTPUT, RECEIPT, CONFIDENCE_OUTPUT, ...) with "
            "`unknown bridge environment`, so typos fail."
        ),
        note=(
            "Test-only prefix for the ignored M194f admitted-input bridge test "
            "m194f_production_bridge; the production fold/writer is unchanged (file header)."
        ),
    ),
    "STREHL_M194G_BRIDGE_": Declared(
        kind="control",
        default="unset (the ignored M194g bridge tests fail with `missing STREHL_M194G_BRIDGE_<NAME>`)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/merge_cmd/noise-pupil-bridge.rs const GP, a format! prefix "
            "(~1058). The environment check (~1038) rejects any `STREHL_M194G_BRIDGE_<suffix>` "
            "outside its allowed list (SCENE, SEED, SUBSET, ADMISSION, OBSERVER, PLAN, PLAN_SHA256, "
            "OUTPUT, RECEIPT, PRIVATE_OUTPUT, ...) with `bridge unknown namespaced environment`, so "
            "typos fail."
        ),
        note=(
            "Test-only prefix for the ignored M194g noisy-CFA bridge tests "
            "(m194g_noise_production_bridge, m194g_private_production_outputs); no alternate "
            "production arithmetic (file header)."
        ),
    ),
    "STREHL_MAGIC_REVIEW_ENCLOSURE": Declared(
        kind="control",
        default="unset (a fixed ellipse at 0.749, 0.48)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/edit-magic-tests.rs magic_real_photo_receipt(): "
            "`var(\"STREHL_MAGIC_REVIEW_ENCLOSURE\").map(|json| serde_json::from_str::<RegionShape>(&json)"
            ".expect(..))` -> invalid JSON panics; unset -> RegionShape::Ellipse center [0.749, 0.48] radius [0.045, 0.09]."
        ),
        note="Test-only: the ignored manual real-photo receipt test in edit-magic-tests.rs.",
    ),
    "STREHL_MAGIC_REVIEW_INPUT": Declared(
        kind="control",
        default="unset (the ignored test panics)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/edit-magic-tests.rs magic_real_photo_receipt(): "
            "`var_os(\"STREHL_MAGIC_REVIEW_INPUT\").expect(\"review TIFF path\")` -> panics when unset; the value is "
            "a TIFF path loaded with strehl_edit::load_tiff."
        ),
        note="Test-only: the ignored manual real-photo receipt test in edit-magic-tests.rs.",
    ),
    "STREHL_MAGIC_REVIEW_OUTPUT": Declared(
        kind="control",
        default="unset (the ignored test panics)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/edit-magic-tests.rs magic_real_photo_receipt(): "
            "`var_os(\"STREHL_MAGIC_REVIEW_OUTPUT\").expect(\"receipt JSON path\")` -> panics when unset; the "
            "segmentation receipt JSON is written to that path."
        ),
        note="Test-only: the ignored manual real-photo receipt test in edit-magic-tests.rs.",
    ),
    "STREHL_MAGIC_TRACE": Declared(
        kind="diagnostic",
        default="unset (nothing is written)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/edit-magic.rs segment(): under `#[cfg(test)]`, "
            "`if let Some(directory) = var_os(\"STREHL_MAGIC_TRACE\")` creates the directory and writes "
            "candidate-mask.png and candidate.json (threshold, centers, component areas, score quantiles); "
            "write errors ignored. Any value is a directory path. Compiled only into test builds."
        ),
        note="Test-only trace of the magic-selection candidate mask; absent from the shipping binary.",
    ),
    "STREHL_P4_CATALOG": Declared(
        kind="control",
        default="unset (the ignored tests panic)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/catalog-removal-tests.rs owner_catalog_copy_delete_plans_are_cheap() and "
            "catalog-subjects-tests.rs owner_catalog_copy_migrates_without_loss(): "
            "`var_os(\"STREHL_P4_CATALOG\").expect(..)` -> panics when unset; the value is a copy of a catalog file. "
            "The migration test asserts the path is not under %LOCALAPPDATA%\\Strehl."
        ),
        note="Test-only: two ignored tests on a copy of the owner's catalog (Desktop Studio 2 P4).",
    ),
    "STREHL_P4_SHOTS": Declared(
        kind="diagnostic",
        default="unset (the ignored tests panic)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/app-station-library-tests.rs offscreen_library_rig_and_subject_pictures() and "
            "library-station-tests.rs offscreen_list_rows_with_signatures(): "
            "`var_os(\"STREHL_P4_SHOTS\").expect(..)` -> panics when unset; the value is a folder (created) that "
            "receives offscreen PNGs."
        ),
        note="Test-only: ignored GPU tests writing look-check screenshots against the mockups.",
    ),
    "STREHL_P5_SHOTS": Declared(
        kind="diagnostic",
        default="unset (the ignored test panics)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/activity-tray-tests.rs offscreen_tray_pictures(): "
            "`var_os(\"STREHL_P5_SHOTS\").expect(..)` -> panics when unset; the value is a folder (created) that "
            "receives the tray's offscreen PNGs in each theme."
        ),
        note="Test-only: an ignored GPU test writing look-check screenshots against capture-flight-jobs.png.",
    ),
    "STREHL_PAIR_TRACE_DIR": Declared(
        kind="diagnostic",
        default="unset (the ignored test returns without tracing)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/session-align.rs tests session_align_trace_real_guide_pair() (line 2502 at "
            "time of reading): `let Some(dir) = std::env::var_os(\"STREHL_PAIR_TRACE_DIR\") else { return; }` "
            "-- unset returns (passes vacuously); any value is a directory holding two real ARW copies."
        ),
        note=(
            "Test-only: #[ignore = \"requires private RAW copies\"] diagnostic test (multi-stack build) that "
            "traces the guide estimator's termination at several contrast floors on a real pair."
        ),
    ),
    "STREHL_PLANECHECK_FIXTURES": Declared(
        kind="control",
        default="unset (the ignored test panics via `expect`)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/pixel-shift-cmd.rs test planted_faults_on_real_groups (~2543): "
            "`std::env::var(\"STREHL_PLANECHECK_FIXTURES\").expect(..)`; value is "
            "`<run dir>|<plane>;...`, each item must split on `|` and the plane parse as u64 or "
            "the test panics."
        ),
        note=(
            "Test-only: the #[ignore]d plan Q5 gate that plants faults on real four-shot groups, "
            "read-only over the capture folders named."
        ),
    ),
    "STREHL_PLANE_COUNT": Declared(
        kind="control",
        default="6 (tries spread over the run)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-planes-tests.rs plane_build_cost(): "
            "`var(\"STREHL_PLANE_COUNT\").ok().and_then(|c| c.parse().ok()).unwrap_or(6)`; unparseable silently "
            "falls back to 6. Used only when STREHL_PLANE_LIST yields no plane numbers."
        ),
        note="Benchmark-only: the ignored plane build cost test in capture-planes-tests.rs.",
    ),
    "STREHL_PLANE_JOURNAL": Declared(
        kind="control",
        default="unset (no comparison with the checker)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-planes-tests.rs plane_build_cost(): "
            "`var_os(\"STREHL_PLANE_JOURNAL\").and_then(|j| read_to_string(j).ok())`, lines parsed as JSON; an "
            "unreadable path or unparseable lines are silently dropped (empty journal, no comparison)."
        ),
        note="Benchmark-only: the ignored plane build cost test compares its verdicts with the checker journal copy.",
    ),
    "STREHL_PLANE_LIST": Declared(
        kind="control",
        default="unset (STREHL_PLANE_COUNT tries)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-planes-tests.rs plane_build_cost(): comma list parsed as u64 with "
            "filter_map (unparseable entries silently dropped); if empty, falls back to STREHL_PLANE_COUNT tries."
        ),
        note="Benchmark-only: the ignored plane build cost test in capture-planes-tests.rs.",
    ),
    "STREHL_PLANE_RUN": Declared(
        kind="control",
        default="unset (the test returns and passes)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-planes-tests.rs plane_build_cost(): "
            "`let Some(run) = var_os(\"STREHL_PLANE_RUN\").map(PathBuf::from) else { return; }` -> unset makes the "
            "ignored test pass without doing anything; the value is a capture folder read only."
        ),
        note="Benchmark-only: the ignored plane build cost test in capture-planes-tests.rs.",
    ),
    "STREHL_PROBE_FILL": Declared(
        kind="control",
        default="parallel (row-seeded fill, equal to serial)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/merge_cmd/gatefloor.rs PROBE_FILL_ENV / parse_fill_mode(), read "
            "in fill_probe_noise() and Probe::external_request(): unset or `parallel` -> Parallel; "
            "`serial` -> Serial; anything else -> error (`must be unset, serial, or parallel`). "
            "Read only when the measured gate-floor probe runs (STREHL_GATE_FLOOR not `white`)."
        ),
        note=(
            "Execution schedule of the probe's noise fill, never a different noise law: rows are "
            "seeded so the parallel fill equals the serial one (code comment in external_request)."
        ),
    ),
    "STREHL_PROBE_GATHER": Declared(
        kind="control",
        default="green (omits only the unused full-resolution R/B outputs)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/merge_cmd/gatefloor.rs PROBE_GATHER_ENV / "
            "probe_gather_uses_green() (OnceLock): unset or `green` (case-insensitive) -> true; "
            "`rgb` -> false (the original four-site warp); anything else -> error. Used by "
            "Probe::run_impl(), i.e. only when the measured gate-floor probe runs."
        ),
        note=(
            "Probe work selector. lens-research-tests.rs asserts equal floor coefficients for "
            "green, rgb and default (feature research-lens-warp); not re-run here."
        ),
    ),
    "STREHL_PROOF_OUT": Declared(
        kind="diagnostic",
        default="unset (nothing is written)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/draft-preview.rs test proof_follows_a_real_run(): "
            "`var_os(\"STREHL_PROOF_OUT\").map(PathBuf::from)` -> each proof update is saved as "
            "proof-NNN-M.png in that folder (unwrap: panics if it does not exist). Read only after STREHL_PROOF_RUN is set."
        ),
        note="Test-only: pictures from the ignored proof test in draft-preview.rs.",
    ),
    "STREHL_PROOF_PACE_MS": Declared(
        kind="control",
        default="150 (ms between replayed receipts)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/draft-preview.rs test proof_follows_a_real_run(): "
            "`var(\"STREHL_PROOF_PACE_MS\").ok().and_then(|v| v.parse().ok()).unwrap_or(150u64)`; unparseable "
            "silently falls back to 150. Read only after STREHL_PROOF_RUN is set."
        ),
        note="Test-only: the ignored proof test in draft-preview.rs.",
    ),
    "STREHL_PROOF_RUN": Declared(
        kind="control",
        default="unset (the tests return and pass)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/draft-preview.rs proof_follows_a_real_run() and capture-station-tests.rs "
            "the_station_proof_follows_a_real_run(): `let Some(run) = var_os(\"STREHL_PROOF_RUN\")... else { return; }` "
            "-> unset makes both ignored tests pass without doing anything. The value is a SCRATCH copy of a run: "
            "the tests rewrite its transfer-receipts.jsonl, events.jsonl and delete result.json."
        ),
        note="Test-only: two ignored proof tests; never point it at a real capture corpus (they write into it).",
    ),
    "STREHL_PYRAMID_ENSEMBLE": Declared(
        kind="quality",
        default="on (the ensemble gate averages where the stack shows no signal)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs ensemble_gate_default() / ensemble_gate_from() "
            "(ENSEMBLE_ENV), OnceLock, read by MergeConfig::default(): unset, empty, "
            "`1`, `on` or `true` -> true; `0`, `off` or `false` -> false; anything else "
            "is refused (error exit via pyramid::check_environment(); panic in process). "
            "Applies to SelectMode::SoftPower only."
        ),
        note=(
            "Measured in experiments/image-quality-2026-11-02/results.md (per the doc "
            "comment): stops a single frame's noise being selected where no frame of "
            "the stack shows signal. `off` is the comparison arm."
        ),
    ),
    "STREHL_PYRAMID_ENSEMBLE_Q": Declared(
        kind="control",
        default="unset (ramp percentiles 0.99 and 0.999, NULL_Q_LO / NULL_Q_HI)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs null_quantiles() / null_quantiles_from() "
            "(ENSEMBLE_Q_ENV), OnceLock: unset -> (NULL_Q_LO, NULL_Q_HI) = (0.99, "
            "0.999); `lo,hi` with 0 < lo < hi < 1 replaces them; a value that does not "
            "give exactly two such numbers is refused (error exit via "
            "pyramid::check_environment(); panic in process). Lenient in one way, kept "
            "as it was: comma-separated parts that do not parse are dropped before the "
            "count, so `0.9,x,0.99` reads as 0.9,0.99."
        ),
        note=(
            "Commissioning only, per its doc comment: the shipped ramp is the "
            "conservative one of a measured trade (results.md of image-quality-2026-11-02)."
        ),
    ),
    "STREHL_PYRAMID_LOOKAHEAD": Declared(
        kind="control",
        default="unset (min(workers, 4 GiB / 128 B per site) clamped to 1..=8 frames prepared ahead)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd.rs prepare_lookahead() (LOOKAHEAD_ENV): an active temporal "
            "render or a research consumer build returns 1 first; otherwise a "
            "non-empty value must parse as an integer >= 1 (else an error) and is used "
            "as given; unset or empty -> the memory-bounded default. A GPU-prepared "
            "fold uses 1 regardless (run_pyramid_prepared_with_sensor). Frames are "
            "still folded one at a time in index order."
        ),
        note=(
            "Execution only: speed and memory, never arithmetic (doc comment; bug-4 "
            "102MSDCF identical pixels at 1 and 4 slots, as recorded there)."
        ),
    ),
    "STREHL_PYRAMID_POOLED_EVIDENCE": Declared(
        kind="quality",
        default="on (each band selects on its own and every finer band's evidence)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs pooled_evidence_default() / pooled_evidence_from() "
            "(POOLED_EVIDENCE_ENV), OnceLock, read by MergeConfig::default(): unset, "
            "empty, `1`, `on` or `true` -> true; `0`, `off` or `false` -> false; "
            "anything else is refused (error exit via pyramid::check_environment(); "
            "panic in process)."
        ),
        note=(
            "Default since 2026-11-02 with the weighted base band: against truth, a "
            "held-out burst and a tilted slide composite, better than per-band "
            "evidence (experiments/image-quality-2026-11-02/results.md, cited in "
            "MergeConfig::default()). `off` restores per-band selection, which draws a "
            "glow beside bright edges."
        ),
    ),
    "STREHL_PYRAMID_POOLED_RATIO": Declared(
        kind="quality",
        default="2.0 (each finer level counts twice its next coarser one)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs pooled_evidence_ratio_default() / "
            "pooled_evidence_ratio_from() (POOLED_EVIDENCE_RATIO_ENV), OnceLock: unset "
            "-> 2.0; a finite number >= 1 is used as given; anything else is refused "
            "(error exit via pyramid::check_environment(); panic in process). Ignored "
            "when pooled evidence is off."
        ),
        note=(
            "MergeConfig::pooled_evidence_ratio's doc records the measurement "
            "(image-quality-2026-11-02 section 1e): 2.0 lowered synthetic truth error "
            "to 0.922x and halved the glow 8-16 px beside a bright edge on bug-4; 4.0 "
            "made coarse texture up to 1.48x worse."
        ),
    ),
    "STREHL_PYRAMID_COARSE_EVIDENCE": Declared(
        kind="control",
        default="off (the fold's own coarse weights)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid-relative-evidence.rs coarse_evidence_default() / "
            "coarse_evidence_from() (COARSE_EVIDENCE_ENV), OnceLock: unset or `off` -> off; "
            "`relative` -> on; `relative-contrast` -> on with the contrast floor "
            "(evidence-slots.rs ContrastFloor::reviewed()); anything else, the empty string too, "
            "is refused (error exit via "
            "pyramid::check_environment()). strehl-cli lib.rs puts it into the stack command's "
            "MergeConfig::relative_evidence; MergeConfig::default() is None whatever the "
            "environment says. The lateral-colour preview folds without it "
            "(merge_cmd/coarse-evidence.rs for_pass()); renders it cannot fold are refused "
            "(preflight())."
        ),
        note=(
            "An experiment (experiments/quality-fixes-2026-12-18/qf-hazerule.md): at the coarse "
            "levels a plane loses weight where another plane shows fine detail that it lacks. A "
            "render with it on says so in its log and in <output>.four-shot-groups.json, and "
            "keeps no restoration cutoff for other renders."
        ),
    ),
    "STREHL_PYRAMID_COARSE_EVIDENCE_CONTRAST": Declared(
        kind="control",
        default="0.04,0.08 with STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast, else nothing",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid-relative-evidence.rs coarse_evidence_from() "
            "(COARSE_EVIDENCE_CONTRAST_ENV): two contrasts, the lower first; refused where the "
            "switch is not `relative-contrast`, and for anything that is not two such numbers "
            "(error exit via pyramid::check_environment())."
        ),
        note=(
            "For experiments with the contrast floor "
            "(experiments/quality-fixes-2026-12-18/qf-hazefloor.md): under the first contrast a "
            "plane gives the rule no evidence, over the second all of it."
        ),
    ),
    "STREHL_PYRAMID_COARSE_EVIDENCE_FINEST": Declared(
        kind="control",
        default="2 where STREHL_PYRAMID_COARSE_EVIDENCE asks for the rule, else nothing",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid-relative-evidence.rs coarse_evidence_from() "
            "(COARSE_EVIDENCE_FINEST_ENV): 1 or 2, the finest level the rule acts on; refused "
            "where the switch does not ask for the rule, and for anything else (error exit via "
            "pyramid::check_environment())."
        ),
        note=(
            "An experiment (experiments/quality-fixes-2026-12-18/qf-hazefine.md): 1 lets the rule "
            "choose at the second finest size as well."
        ),
    ),
    "STREHL_PYRAMID_ONE_EXPOSURE": Declared(
        kind="control",
        default="off",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid-one-exposure.rs one_exposure_from() (ONE_EXPOSURE_ENV): unset or `off` is no form; `on` and "
            "`untied` are theirs; anything else is an error exit via pyramid::check_environment(). Asked by strehl window (window.rs "
            "run_window()) and strehl stack (merge_cmd/one-exposure.rs preflight() and for_pass()); strehl session refuses "
            "it (session-cmd.rs), and so does a stack with STREHL_PYRAMID_PITS, a depth guide or temporal energy."
        ),
        note=(
            "An experiment (experiments/quality-fixes-2026-12-18/qf-joinblack.md, round 2): a plane's detail is held "
            "against the long exposure's noise, and a shorter exposure's extra noise is taken off it 6 times over. "
            "`untied` (round 4) is that rule with room at the top of the weight scale, so that strong planes do not tie."
        ),
    ),
    "STREHL_PYRAMID_PITS": Declared(
        kind="control",
        default="off",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid-pit-floors.rs pits_from() (PITS_ENV): unset or `off` is false; "
            "`two-reads` is true; anything else is an error exit via pyramid::check_environment(). "
            "Asked by strehl window (window.rs run_window()) and strehl stack (merge_cmd/pits.rs "
            "follows()); strehl session refuses it (pits.rs not_here()), and so does a stack "
            "whose card does not prepare the planes or hold the sums (pits.rs preflight_card())."
        ),
        note=(
            "An experiment (experiments/quality-fixes-2026-12-18/qf-pitfit.md): the fine sizes are "
            "merged a second time by how well each plane fits the first picture. It needs "
            "STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast. On either fold every shot is read twice."
        ),
    ),
    "STREHL_PYRAMID_SIGNIFICANCE": Declared(
        kind="control",
        default="off (0.0: the shipping merge, byte for byte)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs significance_scale_default() / "
            "significance_scale_from() (SIGNIFICANCE_ENV), OnceLock, read by "
            "MergeConfig::default(): unset, `0`, `off` or `false` -> 0.0; `1`, `on` or "
            "`true` -> 1.0; another finite non-negative number is the multiplier; "
            "anything else (empty included) is refused (error exit via "
            "pyramid::check_environment(); panic in process)."
        ),
        note=(
            "Control, not a dark quality switch: its doc comment records that it moves "
            "every byte of a shipping render while failing the criterion it was built "
            "for, so it stays off; kept as the instrument behind the band-0 result."
        ),
    ),
    "STREHL_PYRAMID_WEIGHT_DUMP": Declared(
        kind="diagnostic",
        default="unset (nothing is written)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs weight_dump_prefix() / weight_dump_from() "
            "(WEIGHT_DUMP_ENV): unset -> None, and the dump buffers (dmax, darg, dsq) "
            "stay empty; a non-empty value is the path prefix of the per-band weight "
            "dumps; set but empty is refused (error exit via "
            "pyramid::check_environment(); panic in process). A write failure during "
            "the dump still panics. Since 2026-11-28 (Q26 noise follow-up) the dump "
            "also writes each band's ensemble blend, per-frame per-tile energy in "
            "noise units (dztile) and the frames' stack indices (labels, from "
            "label_next_frame(), a no-op with the buffers empty)."
        ),
        note="Instrument for the per-pixel weight concentration claim; changes no output pixel.",
    ),
    "STREHL_RAW_DECODER": Declared(
        kind="control",
        default="unset (the native lossless-JPEG decoder where it applies)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-raw/src/lib.rs const DECODER_ENV (line 636 at time of reading) and "
            "native_decoder_enabled(): `std::env::var(DECODER_ENV).map_or(true, |v| "
            "!v.trim().eq_ignore_ascii_case(\"rawler\"))` cached in a OnceLock. Only `rawler` (trimmed, any "
            "case) selects the linked decoder for every pixel; ANY other value (typo, `off`, `linked`) is "
            "SILENTLY IGNORED and the native decoder stays on."
        ),
        note=(
            "A/B switch between the native lossless-JPEG decoder and the linked rawler decoder; the doc "
            "comment says both produce the same samples and the switch exists to show it "
            "(tests/lossless-jpeg.rs compares them)."
        ),
    ),
    "STREHL_RAW_VERIFY_DIRS": Declared(
        kind="control",
        default="unset (the ignored test panics if run without it)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-raw/tests/lossless-jpeg.rs the_native_decoder_matches_the_linked_decoder_on_every_file() "
            "(line 92 at time of reading): `std::env::var(\"STREHL_RAW_VERIFY_DIRS\").expect(..)` -- unset "
            "PANICS; the value is split on `;` (blank entries skipped) into directories searched for .ARW "
            "files, and the test asserts at least one is found."
        ),
        note=(
            "Test-only corpus list for the #[ignore = \"needs RAW captures\"] test that checks the native "
            "decoder against the linked decoder on every file."
        ),
    ),
    "STREHL_RC": Declared(
        kind="control",
        default="unset (build.rs searches for rc.exe / llvm-rc, or windres on GNU)",
        verified="code",
        backend="any",
        evidence=(
            "BUILD-TIME variable. crates/strehl-ui/build.rs compilers(): "
            "`env::var_os(\"STREHL_RC\").or_else(|| env::var_os(\"RC\"))` -> when set, its value "
            "is the ONLY resource compiler tried (any value is a path; a wrong path fails the "
            "build in main() with the panic that names STREHL_RC). Unset falls through to `RC`, "
            "then rc.exe / llvm-rc on PATH and the Windows SDK roots (MSVC) or "
            "<target>-windres / windres (GNU). Listed in main()'s cargo:rerun-if-env-changed "
            "loop; only read when CARGO_CFG_TARGET_OS is windows. Not present in "
            "crates/strehl-cli/build.rs. Also named in crates/strehl-ui/assets/README.md."
        ),
        note=(
            "Build infrastructure: overrides the Windows resource compiler that embeds the "
            "desktop icon and version info; never read by the running program."
        ),
    ),
    "STREHL_RECYCLE_SCRATCH": Declared(
        kind="control",
        default="unset (the by-hand test panics with `set it`)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/library-delete-tests.rs "
            "recycling_a_scratch_folder_moves_it_to_the_recycle_bin(): "
            "`std::env::var_os(\"STREHL_RECYCLE_SCRATCH\").expect(\"set it\")` -> panics when "
            "unset; any value is a folder path, asserted to lie under C:\\strehl-scratch "
            "(path_within) or the test fails."
        ),
        note=(
            "Test-only: the #[ignore]d by-hand test that moves a scratch folder to the Recycle "
            "Bin (cfg(test) module of library-delete.rs)."
        ),
    ),
    "STREHL_REFINE_CA": Declared(
        kind="quality",
        default="on (preview pass, measured residual installed, full render; skipped where not applicable)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/merge_cmd.rs mod ca_refine, ENV / requested() (~9795): "
            "NotPresent -> Ok(true); ``, `0`, `off` -> false; `on`, `1` -> true; other -> bail "
            "(`is not on or off`). run_pyramid() runs run_refined() when requested() && "
            "applicable() (demosaic output, alignment on, a matching CA profile with --fix-ca not "
            "off); session-consumer.rs reads it too. FLAG: lib.rs `--refine-ca on|off` is checked "
            "(other values error) and written into this variable with set_var before any thread "
            "starts, so the flag overrides the environment; absent flag leaves the environment."
        ),
        note=(
            "Per-capture lateral-CA refinement, MEASURED and shipped default on (owner decision "
            "2026-11-03, experiments/image-quality-2026-11-02/results.md section 3c). The desktop "
            "passes --refine-ca=off only when its control is unticked (jobs.rs) and strips "
            "STREHL_*. STALE COMMENT: tests/byte-freeze.rs still calls it `OFF by default`."
        ),
    ),
    "STREHL_RESEARCH_LENS_MAP": Declared(
        kind="control",
        default="unset (no research lens warp)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/lens-research.rs const ENV (line 24 at time of reading). lib.rs run (line "
            "1165): if set, ensure! a research-lens-warp feature build and the `stack` command. merge_cmd.rs "
            "run() (line 3127): without the feature any value is refused; with it lens_research::preflight() "
            "returns Ok when unset, else validate_modes() requires --merge pyramid, --cover crop, Catmull-Rom, "
            "fullres, no repairs/subset; defects must be off; validate_overrides() refuses several other "
            "switches. load_for_render() treats the value as an envelope path that STREHL_WARPMAP must also "
            "name (canonicalized). Any value is a path, so `0`/`off` is an error, not silently off."
        ),
        note=(
            "Hash-bound nonlinear lens research consumer (feature research-lens-warp); module header says "
            "\"Default-off ... No calibration/quality claim\". lens-research-tests.rs "
            "lens_research_actual_consumer_commission requires it unset."
        ),
    ),
    "STREHL_REUSE_CA_FROM": Declared(
        kind="control",
        default="unset (the render measures its own refinement)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-cli/src/merge_cmd.rs ca_refine::REUSE_ENV / reused() (~9977): "
            "`std::env::var_os(REUSE_ENV).filter(|v| !v.is_empty())` -> None when unset or empty; "
            "otherwise a render-log path that must open and parse (parse_reused) or the render "
            "errors. When Some, run_pyramid() installs it and renders once with no preview, "
            "regardless of STREHL_REFINE_CA. FLAG: lib.rs `--reuse-ca-from <RENDER_LOG>` is "
            "written into this variable with set_var, so the flag overrides the environment."
        ),
        note=(
            "Reproduces an earlier render's lateral-CA refinement (from its log's exact line) so "
            "a region-only repair gathers exactly as the original; run_pyramid() refuses "
            "--region-only with refinement on unless this is given."
        ),
    ),
    "STREHL_RIG_STILL": Declared(
        kind="control",
        default="unset (the test returns without checking anything)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-stillness.rs tests::stillness_on_the_rigs_frames(): "
            "`std::env::var_os(\"STREHL_RIG_STILL\")` -> unset returns early (passes vacuously); "
            "any value is a folder of still-<seconds>.jpg plus still.json (`ratio`), unwrap()s "
            "panic if those are missing."
        ),
        note=(
            "Test-only: the #[ignore]d rig-frames test for plan Q7's stillness gate; prints what "
            "the check would say."
        ),
    ),
    "STREHL_RIG_STOPPED": Declared(
        kind="control",
        default="unset (the test returns without checking anything)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-client.rs tests::a_rig_capture_stopped_by_hand_is_offered(): "
            "`std::env::var_os(\"STREHL_RIG_STOPPED\")` -> unset returns early (passes "
            "vacuously); any value is a capture folder passed to verify_stopped()."
        ),
        note=(
            "Test-only: the #[ignore]d test of plan Q6's stopped-capture gate on a real capture "
            "stopped by hand."
        ),
    ),
    "STREHL_RIG_SWEEP": Declared(
        kind="control",
        default="unset (the test returns without checking anything)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-auto-subject.rs tests::auto_on_the_rigs_sweep(): "
            "`std::env::var_os(\"STREHL_RIG_SWEEP\")` -> unset returns early (passes vacuously); "
            "any value is a folder whose *.jpg files (live-<focus>.jpg) are read."
        ),
        note=(
            "Test-only: the #[ignore]d test of plan S2/S3's live Auto subject outline on the "
            "rig's recorded sweep; prints a summary."
        ),
    ),
    "STREHL_S4_FIXTURES": Declared(
        kind="control",
        default="unset (the ignored test cannot run)",
        verified="code",
        backend="any",
        evidence=(
            "subject-use.rs test planted_backdrop_and_subject_faults_on_real_groups "
            "(#[ignore]): `std::env::var(\"STREHL_S4_FIXTURES\").expect(..)`, so the "
            "test panics when it is unset; the value is `<run dir>|<plane>|<subject "
            "json>;...`, and a malformed item panics on its unwrap. Read-only on the "
            "capture folders."
        ),
        note="Test-only: plan S4's checker gate, planting a 2 px shot-3 shift on real groups.",
    ),
    "STREHL_SONY_FOCUS_AUDIT": Declared(
        kind="control",
        default="on (the read-only focus-metadata preflight runs)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/sony-focus-cmd.rs print_preflight() (line 591 at time of reading) and "
            "preflight_enabled(): `setting != Some(OsStr::new(\"0\"))`. Only the exact value `0` disables it; "
            "unset and ANY other value (including `off`, `false`, empty) leave it on -- so `off` is silently "
            "ignored (pinned by the test normal_stack_preflight_is_on_unless_explicitly_disabled). Called from "
            "merge_cmd.rs at lines 3408 and 9603."
        ),
        note=(
            "Nonfatal, read-only Sony focus-metadata audit printed on the normal stack path; changes no pixels "
            "(\"pixel decoding and frame selection continue unchanged\"). Opt-out, default on."
        ),
    ),
    "STREHL_SONY_FOCUS_RAW": Declared(
        kind="control",
        default="unset (the ignored test panics if run without it)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-raw/src/sony-focus.rs tests real_first_witness_agrees_with_independent_python_decode() "
            "(line 694 at time of reading): `std::env::var_os(\"STREHL_SONY_FOCUS_RAW\").expect(..)` -- unset "
            "PANICS; the value is the path of the private first-witness ARW."
        ),
        note=(
            "Test-only: #[ignore] test that checks the Sony focus-metadata reader against an independent "
            "Python decode on 119MSDCF/DSC00024.ARW."
        ),
    ),
    "STREHL_SOURCE_PREVIEW_CACHE": Declared(
        kind="control",
        default="unset (a source-previews folder beside the workspace history; none in unit tests)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/source-preview-disk.rs root(): a test/benchmark set_root() "
            "override wins; else `std::env::var_os(\"STREHL_SOURCE_PREVIEW_CACHE\")` -> the exact "
            "value `off` disables the disk tier, ANY other value (including `OFF`, `0` or an "
            "empty string) is used as the folder path. Unset -> "
            "workspace_history::default_path()'s parent joined with `source-previews` in the "
            "product, None under cfg(test). A typo of `off` is silently taken as a relative path."
        ),
        note=(
            "Cache location for the desktop's persistent camera-preview derivatives (160 MiB / "
            "1,024 entries); `off` lets benchmarks measure cold and reopened stacks apart. Read "
            "by the desktop process itself, not the render child."
        ),
    ),
    "STREHL_SPATIAL_NOISE_FLOOR": Declared(
        kind="control",
        default="off (Mode::Off; and not compiled in default builds)",
        verified="code",
        backend="pyramid",
        evidence=(
            "crates/strehl-core/src/spatial-noise-floor.rs Mode::from_environment(): unset, "
            "`off`, `0` -> Off; `on`, `1` -> On; `shift` -> Shift; `smooth` -> Smooth; anything "
            "else PANICS. Read by Scratch::prepare()/is_off() unless a mode override is set; the "
            "module exists only with the non-default `spatial-noise-floor` feature (strehl-core "
            "lib.rs cfg, strehl-cli default = [\"gpu\"]), so in a default build any value is "
            "silently unused, except guards that refuse it: direct-cfa-gather.rs preflight "
            "(anything but unset/`off`), lens-research.rs validate_overrides (anything but "
            "`off`/`0`), temporal-cpu.rs (feature-gated)."
        ),
        note=(
            "Experimental spatial correction of the first two bands' noise floor (module doc: "
            "`runtime default is off`); no quality claim in code. jobs.rs strips it from desktop "
            "renders (temporal-energy-tests.rs asserts the removal)."
        ),
    ),
    "STREHL_SWEEP_FRAMES": Declared(
        kind="control",
        default="unset (the test returns without checking anything)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-sweep.rs tests::the_recorded_dragonfly_sweep_finds_its_range(): "
            "`std::env::var(\"STREHL_SWEEP_FRAMES\")` -> unset returns early (passes "
            "vacuously); any value is a folder of <position>-<k>.jpg files; names that do not "
            "parse as <position>-... are skipped."
        ),
        note=(
            "Test-only: the #[ignore]d replay of the dragonfly's 2026-11-27 focus sweep against "
            "spec S1's rig gate."
        ),
    ),
    "STREHL_TEMPORAL_ENERGY": Declared(
        kind="control",
        default="off (the ordinary fold; the desktop sends `off` unless Temporal detail smoothing is checked)",
        verified="code",
        backend="pyramid",
        evidence=(
            "ENGINE: crates/strehl-cli/src/merge_cmd.rs run() (line 3130 at time of reading) reads it; "
            "NotPresent -> None, non-Unicode -> error. preflight_temporal_dispatch(): None or `off` -> Ok; "
            "`on`/`shift` require a temporal-energy feature build and --merge pyramid (estimator refused); "
            "anything else -> bail! \"use off/on/shift\". merge_cmd/temporal-cpu.rs const ENV, parse_mode() "
            "(None/`off` -> Off, `on` -> On, `shift` -> ShiftNeighbors, else bail!) and environment_mode(), "
            "called in run_pyramid_prepared_with_sensor(); when active it forces the MEAN base band for that "
            "render and temporal_cpu::preflight() requires SoftPower/HardFloor/Mean and refuses GPU gather, "
            "spatial noise floor, region repair and sensor-master output. Inactive during a lateral-CA "
            "preview. DESKTOP: crates/strehl-ui/src/jobs.rs configure_render_environment() first strips every "
            "inherited STREHL_* (remove_experimental_overrides) and then always sets `on` or `off` from "
            "RenderSettings.temporal_energy (default false; checkbox \"Temporal detail smoothing\" in "
            "controls.rs); the desktop never sends `shift`. temporal-energy-tests.rs "
            "temporal_energy_worker_environment_comes_from_recipe_even_with_inherited_shift pins this."
        ),
        note=(
            "Experimental temporal-energy guide arm (feature temporal-energy; the desktop compiles it). The "
            "engine banner says \"EXPERIMENTAL ... weak single-frame detail can be lost. Default remains "
            "Off\"; no measured quality promotion in code, so it is an opt-in arm, not a dark quality default."
        ),
    ),
    "STREHL_TEST_DEFAULT_OUTPUT_RECEIPT": Declared(
        kind="control",
        default="unset (the witness test is a no-op)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/output-destination.rs tests, const RECEIPT: "
            "default_output_launch_witness() returns when `std::env::var_os(RECEIPT)` is None; "
            "any value is a path the child writes default_output() to as JSON. Set by the parent "
            "test default_output_ignores_application_launch_directory() via `.env(RECEIPT, "
            "&receipt)` on a re-invocation of the test binary."
        ),
        note=(
            "Test-only: parent/child fixture proving the default output folder ignores the "
            "launch directory."
        ),
    ),
    "STREHL_TEST_FOCUS_REFUSAL": Declared(
        kind="control",
        default="unset (the child test fails its assertion; it is #[ignore]d so never runs alone)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/lib.rs tests: "
            "the_focus_selector_is_on_stack_and_is_refused_under_the_pyramid() strips every "
            "STREHL_* variable from a child test process and sets `STREHL_TEST_FOCUS_REFUSAL=1`; "
            "focus_wrong_backend_child() asserts `std::env::var(\"STREHL_TEST_FOCUS_REFUSAL\")"
            ".as_deref() == Ok(\"1\")`, so any other value or unset fails the child. It then runs "
            "the real CLI entry with `--merge pyramid` and `--focus` on a nonexistent source."
        ),
        note=(
            "Test-only: guard that the isolated child test runs only when launched by its parent, "
            "which checks the CLI refuses --focus under the pyramid before source I/O."
        ),
    ),
    "STREHL_TEST_METADATA_JSON": Declared(
        kind="control",
        default="unset (only read when STREHL_TEST_METADATA_MODE is set)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/camera-metadata-tests.rs metadata_child_fixture(): read only "
            "under STREHL_TEST_METADATA_MODE; "
            "`std::env::var_os(\"STREHL_TEST_METADATA_JSON\").unwrap()` -> panics if unset then; "
            "any value is the report path the child writes. Set by child() for the parent tests."
        ),
        note=(
            "Test-only: the output path of the fake metadata child in the camera-metadata worker "
            "tests."
        ),
    ),
    "STREHL_TEST_METADATA_MODE": Declared(
        kind="control",
        default="unset (the child fixture test is a no-op)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/camera-metadata-tests.rs metadata_child_fixture(): "
            "`std::env::var(\"STREHL_TEST_METADATA_MODE\")` -> unset returns (no-op in a normal "
            "test run). `failure` exits 7; `wait` writes `child started` and sleeps 15 s; "
            "`mutate` writes the report then changes the source; any other value (including "
            "`success` and typos) silently behaves as success and writes the report. Set by "
            "child() for camera_metadata_worker_success_failure_mutation_and_cancellation()."
        ),
        note=(
            "Test-only: selects the fake metadata child's behaviour in the camera-metadata worker "
            "lifecycle tests."
        ),
    ),
    "STREHL_TEST_METADATA_SOURCE": Declared(
        kind="control",
        default="unset (only read when STREHL_TEST_METADATA_MODE is set)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/camera-metadata-tests.rs metadata_child_fixture(): read only "
            "under STREHL_TEST_METADATA_MODE; "
            "`std::env::var_os(\"STREHL_TEST_METADATA_SOURCE\").unwrap()` -> panics if unset "
            "then; any value is a RAW file or folder to report on. Set by child()."
        ),
        note="Test-only: the source path given to the fake metadata child.",
    ),
    "STREHL_TEST_TMP": Declared(
        kind="control",
        default="unset (std::env::temp_dir())",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/session-cmd.rs session_single_pass_publication_checks_census_hashes_and_completion(), "
            "session-independent-views-tests.rs Fixture::new(), session-transfer-cache.rs "
            "session_transfer_cache_exact_bits_hit_corruption_and_changed_operator(), "
            "session-transfer-prefetch.rs TestRoot::new(): each `std::env::var_os(\"STREHL_TEST_TMP\")"
            ".map(PathBuf::from).unwrap_or_else(std::env::temp_dir)` -- unset uses the system temp dir; any "
            "value is a directory under which a per-process test root is created."
        ),
        note=(
            "Test-only scratch-root override for session tests (multi-stack build), e.g. to keep fixtures on "
            "a chosen disk."
        ),
    ),
    "STREHL_UI_BENCH_CACHE": Declared(
        kind="control",
        default="unset (the benchmark runs with the disk preview tier disabled)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/source-browser-resident-benchmark.rs "
            "long_stack_scrub_publication(): `std::env::var_os(\"STREHL_UI_BENCH_CACHE\")"
            ".map(PathBuf::from)`; when set the folder is DELETED (`remove_dir_all`, error "
            "ignored) and then passed to source_preview::disk::set_root(); unset passes None, "
            "which disables the disk tier. Any value is a path."
        ),
        note=(
            "Benchmark-only: the ignored long-stack scrub benchmark in "
            "source-browser-resident-benchmark.rs (included from source-browser-v26-tests.rs). "
            "It removes whatever folder it names."
        ),
    ),
    "STREHL_UI_BENCH_EXPORT": Declared(
        kind="control",
        default="unset (the export comparisons run)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/photo-viewport-bench.rs zoom_benchmark_on_a_real_master(): "
            "`std::env::var(\"STREHL_UI_BENCH_EXPORT\").as_deref() != Ok(\"0\")` -> only the "
            "exact value `0` skips compare_with_export/compare_export_view; any other value or "
            "unset runs them."
        ),
        note=(
            "Benchmark-only: the ignored real-master zoom benchmark (cfg(test) module of "
            "photo-viewport.rs); `0` skips its export-equality comparisons."
        ),
    ),
    "STREHL_UI_BENCH_FRAMES": Declared(
        kind="control",
        default="130 (the baseline fixture's capture count)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/process-theater-v26-perf-tests.rs static FRAMES: "
            "`std::env::var(\"STREHL_UI_BENCH_FRAMES\").ok().and_then(parse).filter(> 65)"
            ".unwrap_or(130)` -> unset, non-numeric or <= 65 all silently fall back to 130."
        ),
        note=(
            "Test/benchmark fixture size for the process-theater workspace tests (cfg(test) "
            "module of process-theater.rs). Fixture::new() reads it, so it also changes the "
            "non-ignored tests that build the fixture, not only the ignored benchmarks."
        ),
    ),
    "STREHL_UI_BENCH_OUT": Declared(
        kind="control",
        default="unset (`bench-out`, relative to the current directory)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/photo-viewport-bench.rs zoom_benchmark_on_a_real_master(): "
            "`std::env::var(\"STREHL_UI_BENCH_OUT\").unwrap_or_else(|_| \"bench-out\".into())` -> "
            "any value is the report folder, created with create_dir_all. Read only when "
            "STREHL_UI_BENCH_RUN is set."
        ),
        note="Benchmark-only: output folder of the ignored real-master zoom benchmark.",
    ),
    "STREHL_UI_BENCH_PAN_REPEAT": Declared(
        kind="control",
        default="0 (no repeated pans)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/photo-viewport-bench.rs run_interactions(): "
            "`std::env::var(\"STREHL_UI_BENCH_PAN_REPEAT\").ok().and_then(|v| v.parse().ok())"
            ".unwrap_or(0)` -> a usize count; unset or unparsable silently means 0."
        ),
        note=(
            "Benchmark-only: repeated pan count in the ignored real-master zoom benchmark (read "
            "only under STREHL_UI_BENCH_RUN)."
        ),
    ),
    "STREHL_UI_BENCH_REPORT": Declared(
        kind="control",
        default="unset (the benchmarks panic via expect)",
        verified="code",
        backend="any",
        evidence=(
            "`std::env::var_os(\"STREHL_UI_BENCH_REPORT\").expect(...)` in "
            "crates/strehl-ui/src/source-browser-resident-benchmark.rs "
            "benchmark_real_stack_scrub_publication(), source-preview-v25-tests.rs "
            "benchmark_real_source_tiers() and source-preview.rs tests::"
            "benchmark_real_filmstrip_parallel() -> panics when unset; any value is the JSON "
            "report path."
        ),
        note=(
            "Benchmark-only: JSON report path for three #[ignore]d source-preview benchmarks; "
            "paired with STREHL_UI_BENCH_SOURCE."
        ),
    ),
    "STREHL_UI_BENCH_RUN": Declared(
        kind="control",
        default="unset (the benchmark prints `not set` and returns)",
        verified="code",
        backend="any",
        evidence=(
            "`std::env::var(\"STREHL_UI_BENCH_RUN\")` in crates/strehl-ui/src/"
            "photo-viewport-bench.rs zoom_benchmark_on_a_real_master() and "
            "app-station-develop-tests.rs benchmark_develop_latency_on_a_real_master() -> unset "
            "prints `STREHL_UI_BENCH_RUN is not set` and returns (passes vacuously); any value "
            "is a render folder (result.tiff, master.tiff)."
        ),
        note=(
            "Benchmark-only: names a COPY of a render folder for the ignored zoom and develop "
            "latency benchmarks; the editor may write recovery/sidecar files beside it."
        ),
    ),
    "STREHL_UI_BENCH_RUN_LOG": Declared(
        kind="control",
        default="unset (only the synthetic cases run)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/app-station-stack-tests.rs "
            "benchmark_stack_station_pointer_sweeps(): "
            "`std::env::var_os(\"STREHL_UI_BENCH_RUN_LOG\").map(PathBuf::from)` -> when set, "
            "adds a `real` case whose render log benchmark_app() streams into PipelineProgress "
            "(read-only; panics if unreadable); unset runs the three synthetic lengths only."
        ),
        note=(
            "Benchmark-only: the ignored Stack station paint/tessellation benchmark (file has "
            "uncommitted edits by another lane at time of reading)."
        ),
    ),
    "STREHL_UI_BENCH_SOURCE": Declared(
        kind="control",
        default="unset (the benchmarks panic via expect)",
        verified="code",
        backend="any",
        evidence=(
            "`std::env::var_os(\"STREHL_UI_BENCH_SOURCE\").expect(...)` in "
            "crates/strehl-ui/src/source-browser-resident-benchmark.rs "
            "benchmark_real_stack_scrub_publication(), source-preview-v25-tests.rs "
            "benchmark_real_source_tiers(), source-preview-v25-image-tests.rs "
            "export_real_source_preview_pairs() and source-preview.rs tests::"
            "benchmark_real_filmstrip_parallel() -> panics when unset; any value is a RAW folder "
            "(the v25 and filmstrip benchmarks require exactly twelve .arw files)."
        ),
        note=(
            "Benchmark-only: read-only RAW sample folder for four #[ignore]d source-preview "
            "benchmarks/exports."
        ),
    ),
    "STREHL_UI_BENCH_SYNTH_FROM": Declared(
        kind="control",
        default="unset (the generator prints `not set` and returns)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/photo-viewport-bench.rs make_synthetic_four_shot_render(): "
            "`(std::env::var(\"STREHL_UI_BENCH_SYNTH_FROM\"), "
            "std::env::var(\"STREHL_UI_BENCH_SYNTH_TO\"))` -> unless BOTH are set it prints and "
            "returns; FROM is a render folder whose master.tiff is upsampled 2x."
        ),
        note=(
            "Benchmark-only: source render of the ignored fixture generator that writes a 1.6 GB "
            "synthetic four-shot master for the zoom benchmark."
        ),
    ),
    "STREHL_UI_BENCH_SYNTH_TO": Declared(
        kind="control",
        default="unset (the generator prints `not set` and returns)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/photo-viewport-bench.rs make_synthetic_four_shot_render(): read "
            "together with STREHL_UI_BENCH_SYNTH_FROM; both must be set. TO is the destination "
            "folder, asserted not to contain master.tiff, then created."
        ),
        note=(
            "Benchmark-only: destination of the ignored synthetic four-shot master generator "
            "(writes about 1.6 GB)."
        ),
    ),
    "STREHL_UI_CHROME_TRACE": Declared(
        kind="diagnostic",
        default="off (no chrome trace lines)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/window-native.rs trace(): `std::env::var(\"STREHL_UI_CHROME_TRACE\")"
            ".is_ok_and(|value| value == \"1\")`, cached in a OnceLock -> only the exact value "
            "`1` enables; any other value (`true`, `on`, typos) is silently off. When on, prints "
            "at most 32 `STREHL_CHROME ...` lines to stderr."
        ),
        note=(
            "Desktop product code (Windows native window chrome / drag subclass): traces the "
            "custom title-bar message handling for diagnosis."
        ),
    ),
    "STREHL_UI_COMPARE_OUTPUT": Declared(
        kind="control",
        default="unset (the export panics via expect)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/source-preview-v25-image-tests.rs "
            "export_real_source_preview_pairs(): "
            "`std::env::var_os(\"STREHL_UI_COMPARE_OUTPUT\").expect(...)` -> panics when unset; "
            "the value must be an absolute path under the workspace's outputs/ folder or an "
            "assertion fails."
        ),
        note=(
            "Test-only: output folder for the #[ignore]d before/after source-preview image export "
            "(writes images, no timings)."
        ),
    ),
    "STREHL_PROOF_RAW": Declared(
        kind="control",
        default="unset (the #[ignore]d test panics via unwrap)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-proof-picture-tests.rs "
            "a_real_raw_develops_for_the_canvas(): `std::env::var(\"STREHL_PROOF_RAW\").unwrap()` "
            "-> panics when unset; the RAW is decoded read-only. #[ignore]d, so a normal test run "
            "never reads it."
        ),
        note="Test-only (survey N1 proof picture): the RAW the by-hand develop check reads.",
    ),
    "STREHL_PROOF_PNG": Declared(
        kind="control",
        default="unset (the #[ignore]d test panics via unwrap)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/capture-proof-picture-tests.rs "
            "a_real_raw_develops_for_the_canvas(): `std::env::var(\"STREHL_PROOF_PNG\").unwrap()` "
            "-> panics when unset; the developed preview is written there as an 8-bit PNG."
        ),
        note="Test-only (survey N1 proof picture): where the by-hand develop check writes its PNG.",
    ),
    "STREHL_UI_E2E_ENGINE": Declared(
        kind="control",
        default="unset (the test panics via expect)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/jobs.rs tests::desktop_render_of_a_real_capture(): "
            "`std::env::var_os(name).expect(name)` -> panics when unset; any value is the engine "
            "executable assigned to request.executable."
        ),
        note=(
            "Test-only: engine binary for the #[ignore]d end-to-end desktop render of a real "
            "capture."
        ),
    ),
    "STREHL_UI_E2E_OUT": Declared(
        kind="control",
        default="unset (the test panics via expect)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/jobs.rs tests::desktop_render_of_a_real_capture(): "
            "`std::env::var_os(\"STREHL_UI_E2E_OUT\").expect(...)` -> panics when unset; any "
            "value is the output parent folder passed to request()."
        ),
        note="Test-only: output parent for the #[ignore]d end-to-end desktop render.",
    ),
    "STREHL_UI_E2E_STACK": Declared(
        kind="control",
        default="unset (the test panics via expect)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/jobs.rs tests::desktop_render_of_a_real_capture(): "
            "`std::env::var_os(\"STREHL_UI_E2E_STACK\").expect(...)` -> panics when unset; any "
            "value is the capture folder rendered with all workers and a retained master."
        ),
        note="Test-only: capture folder for the #[ignore]d end-to-end desktop render.",
    ),
    "STREHL_UI_GEOMETRY_LOG": Declared(
        kind="control",
        default="unset (the test panics via expect)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/process-output-space.rs "
            "tests::retained_writer_receipt_matches_its_decoded_tiff(): "
            "`std::env::var_os(\"STREHL_UI_GEOMETRY_LOG\").expect(\"fixture log path\")` -> "
            "panics when unset; any value is an existing render log read into PipelineProgress."
        ),
        note=(
            "Test-only: render log for the #[ignore]d manual check that the writer receipt "
            "matches its decoded TIFF extent."
        ),
    ),
    "STREHL_UI_GEOMETRY_TIFF": Declared(
        kind="control",
        default="unset (the test panics via expect)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/process-output-space.rs "
            "tests::retained_writer_receipt_matches_its_decoded_tiff(): "
            "`std::env::var_os(\"STREHL_UI_GEOMETRY_TIFF\").expect(\"fixture TIFF path\")` -> "
            "panics when unset; any value is the TIFF whose dimensions are read."
        ),
        note="Test-only: TIFF paired with STREHL_UI_GEOMETRY_LOG in the same #[ignore]d check.",
    ),
    "STREHL_UI_PROGRESS": Declared(
        kind="control",
        default="off on the CLI (no progress lines); the desktop always sets `1` for its render child",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/ui-progress.rs const ENV and enabled_value(): `value == "
            "Some(\"1\")` -> only the exact value `1` enables; unset, `0`, `placebo`, empty and "
            "any typo are silently off (a test asserts None/0/placebo/empty are off). "
            "Progress::new() caches it in a OnceLock and honours set_muted(); fringe_preview(), "
            "optical_restore() and highlights() re-read it. When on, STREHL_UI_PROGRESS event "
            "lines go to stderr and ui-evidence.rs writes evidence.strehl / live.strehl beside "
            "the output. crates/strehl-ui/src/jobs.rs configure_render_environment() first "
            "strips every STREHL_* variable (remove_experimental_overrides) then sets "
            "`STREHL_UI_PROGRESS=1`. The same literal is also the line prefix the desktop parses."
        ),
        note=(
            "The observation protocol between the desktop and its CLI render child; it supplies "
            "no value back to the pipeline, and output equality is checked by on/off/placebo "
            "hashes (scripts/verify-ui-progress.py, ledger rule 26)."
        ),
    ),
    "STREHL_UI_TEST_CHILD": Declared(
        kind="control",
        default="unset (the fixture panics: it requires an explicit child mode)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/jobs.rs tests::engine_fixture(): "
            "`std::env::var(\"STREHL_UI_TEST_CHILD\").as_deref()` -> `success` prints and "
            "returns, `failure` exits 7, `wait` loops writing its pid to STREHL_UI_TEST_READY; "
            "unset or any other value panics. Set by child_command() for "
            "owned_child_lifecycle_observes_success_failure_and_cancellation_without_shell()."
        ),
        note=(
            "Test-only: mode of the #[ignore]d fake engine child used by the render-process "
            "lifecycle test."
        ),
    ),
    "STREHL_UI_TEST_READY": Declared(
        kind="control",
        default="unset (only read in `wait` mode, where it panics via expect)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-ui/src/jobs.rs tests::engine_fixture(): read only under "
            "STREHL_UI_TEST_CHILD=wait; `std::env::var_os(\"STREHL_UI_TEST_READY\")"
            ".expect(\"readiness path\")`; any value is a file path the child writes its pid to "
            "every 25 ms. Set by the lifecycle test's worker thread."
        ),
        note=(
            "Test-only: readiness file proving the fake child started before the lifecycle test "
            "cancels it."
        ),
    ),
    "STREHL_WARP_WRITEBACK": Declared(
        kind="control",
        default="parallel (independent destination rows written in parallel)",
        verified="code",
        backend="any",
        evidence=(
            "crates/strehl-cli/src/align_cmd.rs warp_writeback_mode() (line 3198 at time of reading): "
            "NotPresent -> Parallel; `parallel` or `serial` (any case) -> that mode; anything else -> Err "
            "\"expected serial or parallel\" (OnceLock, bailed at the first gather). Read in "
            "warp_frame_in_place_fullres_outputs(), direct-cfa-gather.rs warp(), and "
            "experiments/native-gpu-gather/integration.rs. lens-research-tests.rs "
            "lens_research_actual_consumer_commission requires it unset."
        ),
        note=(
            "Execution choice for the full-resolution writeback; the enum's doc comment says the arithmetic "
            "is identical, so `serial` is an A/B or debugging arm."
        ),
    ),
    "STREHL_WEIGHT_MATH": Declared(
        kind="control",
        default="portable (crate::portable_math ln/exp, which the GPU reproduces bit for bit)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs platform_weight_math() / platform_weight_math_from() "
            "(WEIGHT_MATH_ENV), OnceLock: unset, empty or `portable` -> false; "
            "`platform` -> the C runtime's ln and exp, as every render before "
            "2026-11-08; anything else is refused (error exit via "
            "pyramid::check_environment(); panic in process). BandMerge::config_refusal "
            "declines the external (GPU) fold under `platform`, so the CPU folds."
        ),
        note="Exists to attribute the one-time output change of 2026-11-08, not as a mode (doc comment).",
    ),
    # ---- Declared 2026-12-16 (docs round 6, the documentation audit): the 23 switches the frontier
    # ---- implementation (2026-12-10 on) added without a declaration. Defaults read from the code.
    "STREHL_GPU_LOST": Declared(
        kind="control",
        default="retry (a lost graphics device: the pass runs again on a fresh device; a second loss finishes on the CPU fold)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/gpu-lost.rs parse_policy(): unset, empty or `retry` -> Policy::Retry; `cpu` -> "
            "Policy::Cpu (the first loss finishes on the CPU fold); `fail` -> Policy::Fail (the render stops "
            "with the cause); anything else refused. Read only when a GPU fold loses its device."
        ),
        note=(
            "Frontier X1, a bug fix, so on by default since 2026-12-11: the retried master equals an "
            "undisturbed one (experiments/frontier-impl-2026-12-10/x1.md, reviews/x1.md). Control, not quality: "
            "it decides how a render survives a lost device and changes no pixel. It has no off value; `fail` "
            "(the render stops with the cause) is the nearest to the behaviour before X1."
        ),
    ),
    "STREHL_GPU_ROOM_WAIT": Declared(
        kind="control",
        default="30 (seconds a GPU fold waits for device memory before folding on the CPU, or stopping under STREHL_GPU_FOLD=on)",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd/gpu-lost.rs room_wait(): unset -> ROOM_WAIT_DEFAULT (30 s); a whole number of seconds "
            "otherwise. Set but empty or not a whole number: room_wait() errs, room_refusal() returns it, and "
            "try_gpu() refuses the GPU for that fold (merge_cmd.rs: under the default `auto` the fold runs on "
            "the CPU; under STREHL_GPU_FOLD=on the render stops). It never falls back to 30."
        ),
        note="Frontier X1: the room check before a GPU fold allocates. Infrastructure, no pixel change.",
    ),
    "STREHL_GPU_LOSE_AT": Declared(
        kind="control",
        default="unset (no device is destroyed; one atomic load a frame)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-gpu lost.rs LOSE_AT_ENV (doc hidden): `N[,M...]` destroys the process's device when a fold "
            "has folded its N-th frame, `0` as a fold is created; each count used once."
        ),
        note=(
            "A test hook: the hook that proves X1's retry. Not build-gated: a release binary honours it too "
            "(lost.rs reads it in every build; malformed entries are dropped silently)."
        ),
    ),
    "STREHL_HOT_SITES": Declared(
        kind="control",
        default="off (no site is looked for, no sample changes)",
        verified="code",
        backend="pyramid",
        evidence=(
            "hot-sites.rs parse(): unset, empty, `0` or `off` -> Mode::Off, and install_if_requested returns before "
            "it reads a frame; `stack` -> the sites that stand out in all four shots of most of eight sampled "
            "groups, and that the photosites beside them do not see, are taken out of the base frames as they "
            "are decoded, in the shots that show them; anything else is refused."
        ),
        note=(
            "Opt-in, lanes qf-hotsites and qf-hotguard (experiments/quality-fixes-2026-12-18/qf-hotguard.md). Not "
            "offered: rule 51 timings, the CPU fold and an independent review are owed."
        ),
    ),
    "STREHL_FILLED_SITES": Declared(
        kind="control",
        default="off (the noise model carries no filled-sites map)",
        verified="code",
        backend="pyramid",
        evidence=(
            "filled-sites.rs parse(): unset, empty, `0` or `off` -> nothing changes; `noise` -> the injected noise model "
            "carries the body's filled-sites map from its data profile; `assemble` is refused (it needs the "
            "exact four-shot assembly, not built)."
        ),
        note=(
            "Opt-in, frontier P6: the A7CR's 520 filled blue rows of 3168 (experiments/frontier-impl-2026-12-10/"
            "p6.md, reviews/p6.md). Built and off; not offered."
        ),
    ),
    "STREHL_C5_RPC_LOG": Declared(
        kind="control",
        default="unset (the test writes nothing)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-capture worker.rs, the test plug_requests_are_unchanged_and_groups_carry_the_lamp: when "
            "set, appends the plug requests it saw to that file, for the C5 lane's record."
        ),
        note="Test only (frontier C5). Read inside a unit test, never by the host.",
    ),
    "STREHL_D1_MASTER": Declared(
        kind="control",
        default="unset (the ignored D1 census test does not run)",
        verified="code",
        backend="any",
        evidence="strehl-edit d1-census-tests.rs d1_census (#[ignore], by hand): the master to census.",
        note="Test only (frontier D1): a by-hand census of the desktop's HDR and identity-knee SDR outputs.",
    ),
    "STREHL_D1_OUT": Declared(
        kind="control",
        default="unset (the ignored D1 census test does not run)",
        verified="code",
        backend="any",
        evidence="strehl-edit d1-census-tests.rs d1_census (#[ignore], by hand): the folder the census writes.",
        note="Test only (frontier D1).",
    ),
    "STREHL_HOLD_TOKEN": Declared(
        kind="control",
        default="set by Strehl, not by a user (a hold's token, given to its release and check programs)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-capture hold.rs TOKEN_ENV: the first line `hold` printed (up to 256 bytes) is passed to "
            "`release` and `check` in this variable and as their last argument; examples/hold-fixture.rs reads it."
        ),
        note="An interface to hold programs (frontier C8), documented in docs/pi-capture.md, 'Optional holds during capture'.",
    ),
    "STREHL_HOLD_WATCHDOG_EVERY_MS": Declared(
        kind="control",
        default="5000 (the hold watchdog helper checks every 5 s)",
        verified="code",
        backend="any",
        evidence="strehl-capture hold.rs, the watchdog helper's loop: unset or unparsable -> 5 s; a number of milliseconds otherwise.",
        note=(
            "Test infrastructure (frontier C8): process tests shorten the period. Not build-gated: a release "
            "host reads it too (hold.rs, the watchdog helper); no product path sets it."
        ),
    ),
    "STREHL_HOLD_TEST_REFUSE_WMI": Declared(
        kind="control",
        default="unset (Windows debug builds only; a release build never reads it)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-capture hold.rs test_hooks::wmi_refused(): `1` makes Windows' process service refuse to "
            "start the watchdog helper, in debug builds on Windows only."
        ),
        note="Test only (frontier C8): the notice that release after a crash is not guaranteed. Documented in docs/pi-capture.md.",
    ),
    "STREHL_TEST_CAMERA_WEDGE": Declared(
        kind="control",
        default="unset (the demo rig's simulated camera answers)",
        verified="code",
        backend="any",
        evidence="strehl-capture demo-rig.rs WEDGE_ENV: a file; while it exists the simulated camera answers nothing.",
        note="Test only (frontier camera-safe): the demo host's wedged-camera case.",
    ),
    "STREHL_TEST_CAPTURE_MS": Declared(
        kind="control",
        default="unset (the demo rig's own capture time)",
        verified="code",
        backend="any",
        evidence="strehl-capture demo-rig.rs CAPTURE_MS_ENV: how long a simulated capture takes, ms, its RAW's download included.",
        note="Test only (frontier camera-safe).",
    ),
    "STREHL_TEST_PLUG_PROXY": Declared(
        kind="control",
        default="unset (debug builds only; a release build never reads it)",
        verified="code",
        backend="any",
        evidence=(
            "strehl-capture power.rs TEST_PLUG_PROXY_ENV: in a debug build routes every plug request through a "
            "loopback proxy, for process tests of the demo host and its watchdog against a simulated plug."
        ),
        note="Test only (frontier camera-safe).",
    ),
    "STREHL_TEST_FILL_GB": Declared(
        kind="control",
        default="unset (the ignored fill test returns at once)",
        verified="code",
        backend="pyramid",
        evidence="strehl-gpu tests/room.rs fill_the_card_for_a_room_check (#[ignore]): GiB of device memory to hold.",
        note="Test only (frontier X1): fills the card so a render beside it meets the room check.",
    ),
    "STREHL_TEST_FILL_SECS": Declared(
        kind="control",
        default="60 (seconds the fill test holds the memory)",
        verified="code",
        backend="pyramid",
        evidence="strehl-gpu tests/room.rs fill_the_card_for_a_room_check: unset or unparsable -> 60.",
        note="Test only (frontier X1).",
    ),
    "STREHL_SMEAR_TIMING_RUN": Declared(
        kind="control",
        default="unset (the ignored timing test is not run)",
        verified="code",
        backend="any",
        evidence="strehl-ui capture-checks-tests.rs the_checkers_end_timed (#[ignore]): the capture run timed.",
        note="Test only (frontier frame-blur, rule 51's desktop cell).",
    ),
    "STREHL_SMEAR_TIMING_CACHE": Declared(
        kind="control",
        default="unset (the ignored timing test is not run)",
        verified="code",
        backend="any",
        evidence="strehl-ui capture-checks-tests.rs the_checkers_end_timed: the checker's cache.",
        note="Test only (frontier frame-blur).",
    ),
    "STREHL_SMEAR_TIMING_STORE": Declared(
        kind="control",
        default="unset (the ignored timing test is not run)",
        verified="code",
        backend="any",
        evidence="strehl-ui capture-checks-tests.rs the_checkers_end_timed: the record store.",
        note="Test only (frontier frame-blur).",
    ),
    "STREHL_GAINMAP_CHECK": Declared(
        kind="control",
        default="unset (the ignored check is not run)",
        verified="code",
        backend="any",
        evidence="strehl-edit avif-gainmap-tests.rs: `both|sdr` pairs of exported files for the strict gain-map check.",
        note="Test only (frontier D6).",
    ),
    "STREHL_GAINMAP_FIXTURE": Declared(
        kind="control",
        default="unset (the ignored fixture writer returns)",
        verified="code",
        backend="any",
        evidence="strehl-edit avif-gainmap-tests.rs write_swapped_fixture: the path of the viewer fixture to write.",
        note="Test only (frontier D6): the fixture that shows whether a viewer applies Strehl's map.",
    ),
    "STREHL_GAINMAP_FIXTURE_BITS": Declared(
        kind="control",
        default="unset (10 bits; 8 is the control of a viewer's 10-bit path)",
        verified="code",
        backend="any",
        evidence="strehl-edit avif-gainmap-tests.rs write_swapped_fixture: the fixture's bit depth.",
        note="Test only (frontier D6).",
    ),
    "STREHL_GAINMAP_FIXTURE_GAMMA": Declared(
        kind="control",
        default="unset (map gamma 1; 10-bit only)",
        verified="code",
        backend="any",
        evidence="strehl-edit avif-gainmap-tests.rs write_swapped_fixture: the fixture's map gamma.",
        note="Test only (frontier D6).",
    ),
    "STREHL_GAINMAP_FIXTURE_OFFSET": Declared(
        kind="control",
        default="unset (offsets 0; linear, 1 = SDR white)",
        verified="code",
        backend="any",
        evidence="strehl-edit avif-gainmap-tests.rs write_swapped_fixture: the fixture's map offsets.",
        note="Test only (frontier D6).",
    ),
    # Declared by the integrator of candidate 23 (2026-12-20): the 14 switches the check found undeclared on
    # main of 2026-12-20, each at the default its resolving code gives. No behaviour changed.
    "STREHL_ALIGN_INFOCUS_MASK": Declared(
        kind="control",
        default="shifted (frame j's mask read where its band is; on since survey 2, A6)",
        verified="code",
        backend="pyramid",
        evidence=(
            "align-infocus.rs, the settings reader: `match var(MASK_ENV)?` -> `None | Some(\"shifted\") => "
            "true`, `Some(\"same\") => false`, anything else refused."
        ),
        note="`same` is the first build's reading, kept as a control arm (experiments/opportunities-impl-2026-12-05).",
    ),
    "STREHL_ALIGN_INFOCUS_PASSES": Declared(
        kind="control",
        default="1 (one in-focus solve)",
        verified="code",
        backend="pyramid",
        evidence=(
            "align-infocus.rs, the settings reader: `match var(PASSES_ENV)?` -> `None | Some(\"1\") => 1`, "
            "`Some(\"2\") => 2`, anything else refused."
        ),
        note="Survey 2, A5: a second solve tied the census and was not kept, for 11.6 s more. Not the default.",
    ),
    "STREHL_BAND_NOISE_SCALE": Declared(
        kind="control",
        default="off (every band keeps the noise model)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs band_noise_scale_from(): `None | Some(\"\" | \"off\") => Vec::new()`; "
            "a list multiplies band k's model by its k-th factor. CPU fold only."
        ),
        note="Survey 2, E3 apply half: refused, it raises the ground's noise power 1.29-2.46x (the ground stays black).",
    ),
    "STREHL_ENERGY_LOO": Declared(
        kind="control",
        default="off (the 5 x 5 energy keeps its centre tap)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs energy_leave_one_out(): `None | Some(\"\" | \"off\" | \"0\") => false`, "
            "`on` or `1` true, anything else panics. CPU fold only."
        ),
        note="Survey 2, E5: measured both ways; the subject's cross power falls with the noise. Not the default.",
    ),
    "STREHL_ENSEMBLE_N_REF": Declared(
        kind="quality",
        default="17 (on since 2026-12-05; `off` restores fixed coherence thresholds)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs ensemble_n_ref_from() with ENSEMBLE_N_REF_DEFAULT = 17.0: unset, empty or "
            "`on` gives Some(17), `off` or `0` gives None (fixed thresholds), a number sets the depth."
        ),
        note="Survey 2, E2: ground noise power 35-65 % lower in the coarse bands, subject unchanged (measured).",
    ),
    "STREHL_GROUP_CHECK_DEVICE": Declared(
        kind="control",
        default="auto (the four-shot group check runs on the device when eligible; on since 2026-12-07)",
        verified="code",
        backend="any",
        evidence=(
            "pixel-shift-cmd.rs group_check_device_from(): `None | Some(\"\") => "
            "Ok(GROUP_CHECK_DEVICE_DEFAULT)` (true), `auto` true, `off` false, anything else refused. "
            "Device and CPU give the same numbers bit for bit."
        ),
        note="Plan stage Q13: first renders 16-30 % faster on the GPU fold, masters identical (experiments/night-2026-12-07/q13.md).",
    ),
    "STREHL_GROUP_CHECK_PROFILE": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        evidence=(
            "strehl-gpu group-check.rs: `std::env::var_os(PROFILE_ENV).is_some()` gates the step-time lines; "
            "unset prints nothing."
        ),
        note="Prints when each device group check's steps ended.",
    ),
    "STREHL_GROUP_CHECK_VERIFY": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        evidence=(
            "pixel-shift-cmd.rs: set to 1, every device group check is also made on the CPU and compared bit for "
            "bit; a difference is fatal. Unset, no CPU check."
        ),
        note="A self-check of the device group check.",
    ),
    "STREHL_HALVES_DUMP": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        backend="pyramid",
        evidence=(
            "merge_cmd.rs dump_halves(): `let Ok(dir) = std::env::var(\"STREHL_HALVES_DUMP\") else { return "
            "Ok(()) }`; unset writes nothing."
        ),
        note="Writes the even and odd half-stacks for the gate's noise measurements (survey 2, E1 to E3).",
    ),
    "STREHL_NOISE_UNIT_MIN": Declared(
        kind="control",
        default="1.0 DN^2 (every render before survey 2, E1)",
        verified="code",
        backend="pyramid",
        evidence=(
            "strehl-core pyramid.rs noise_unit_min_from(): `None | Some(\"\" | \"off\") => "
            "NOISE_UNIT_MIN_DEFAULT` (1.0); `on` gives 1e-6; a positive number sets it."
        ),
        note="Survey 2, E1: `on` lowers coarse ground noise but narrow bright detail loses level. Not the default.",
    ),
    "STREHL_PERF_OUT": Declared(
        kind="control",
        default="unset (read by no engine code)",
        verified="code",
        evidence=(
            "Appears only in highlight-plan-journal.rs's IGNORED list, the names that do not enter the "
            "journal's fingerprint. No read site in crates/."
        ),
        note="Listed so that setting it for a measurement does not invalidate a plan journal.",
    ),
    "STREHL_THUMB_TIMING": Declared(
        kind="diagnostic",
        default="off",
        verified="code",
        evidence=(
            "strehl-edit image-thumbnail-tests.rs: an #[ignore] timing test reads it as a list of photographs; "
            "unset, the test prints that it is not set and returns. Not in a shipped binary."
        ),
        note="Times the explorer's thumbnail decode.",
    ),
    "STREHL_TIFF_COMPRESS": Declared(
        kind="control",
        default="off on the command line (uncompressed); the desktop sets `deflate` for the library",
        verified="code",
        evidence=(
            "image_out.rs compress_wanted(): NotPresent -> None, and compress_from() gives false for unset, "
            "empty or `off`, true for `deflate`, refuses anything else."
        ),
        note="Survey 2, E12: about 38 % smaller files; pixels unchanged.",
    ),
    "STREHL_UI": Declared(
        kind="control",
        default="not a switch (a line prefix)",
        verified="code",
        evidence=(
            "strehl-ui pipeline.rs: `trimmed.starts_with(\"STREHL_UI\")` skips such lines when parsing a "
            "child's output. No environment read."
        ),
        note="The literal is a prefix match, found by the scan's pattern.",
    ),
    "STREHL_EDIT_HISTORY": Declared(
        kind="control",
        default="off (no edit history is read or written; Develop is as it was before the history)",
        verified="code",
        evidence=(
            "strehl-ui edit-history.rs switched_on(): `std::env::var(SETTING).is_ok_and(|v| "
            "v.trim().eq_ignore_ascii_case(\"on\"))`, so unset and every other value are off. strehl-edit "
            "history-door.rs history_answer(): the call `layer` is refused unless the value is exactly `on`; "
            "the other calls of strehl-history do not read it."
        ),
        note=(
            "The history of a photograph's edits, for the desktop and the bench. Read once, at the desktop's "
            "start. Off until its smoothness is measured on a quiet PC (rule 51). It changes no pixel by "
            "itself: a layer, which does, is a step that somebody lays."
        ),
    ),
    "STREHL_NEW_IDEA": Declared(
        kind="control",
        default="not a switch (a test's made-up name)",
        verified="code",
        evidence=(
            "Only in strehl-cli switches-tests.rs the_scan_sees_a_new_read_and_leaves_comments_alone(), as text "
            "that the test hands to its own scan. No environment read."
        ),
        note="This scan reads test files too and has no way to leave out a name that only they have.",
    ),
}

# Matches a STREHL_* literal anywhere in the crates. Deliberately broad: the
# point is to find switches nobody declared, so a narrow pattern that only
# matched the tidy `pub const X_ENV` form would miss exactly the ad-hoc
# `std::env::var("STREHL_SMOOTH")` cases that are most likely to be forgotten.
SWITCH_RE = re.compile(r'"(STREHL_[A-Z0-9_]+)"')


def find_switches(crates: Path) -> dict[str, list[str]]:
    """Every STREHL_* literal in the crates, mapped to where it appears."""
    found: dict[str, list[str]] = {}
    for rs in sorted(crates.rglob("*.rs")):
        try:
            text = rs.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            print(f"  ! could not decode {rs}, skipping", file=sys.stderr)
            continue
        for lineno, line in enumerate(text.splitlines(), start=1):
            for name in SWITCH_RE.findall(line):
                found.setdefault(name, []).append(f"{rs.name}:{lineno}")
    return found


# The clap-derive flag surface, which SWITCH_RE cannot see by construction: no
# `--flag` is spelled `STREHL_*`, so every partition above sums over env
# switches ONLY and reads exactly the same whether the flag surface is fully
# declared or entirely unexamined.
#
# That blind spot is not hypothetical: `--photometric` shipped with its help
# text and its default disagreeing, which is the defect this script was written
# to catch and which was invisible to it, because the property that decides
# whether it can see a switch -- being spelled as a quoted STREHL_ literal --
# was never varied.
#
# THE HISTORY OF THIS COMMENT IS ITSELF THE LESSON, AND IT HAS TWO RETRACTIONS
# IN IT. Both are kept.
#
# ROUND 1. This comment claimed, unsourced, that "`--exposure` and
# `--auto-exposure` reach no pixel while the banner announces `+2.61 stops
# (gain 6.105x)`".
#
# ROUND 2 (commit 4f2633bb) WITHDREW THAT CLAIM. I rendered five arms, found
# four distinct SHA-256s, and wrote a long retraction here concluding "The path
# is LIVE". THAT WITHDRAWAL WAS WRONG AND IS ITSELF NOW WITHDRAWN. Round 1 was
# substantively correct.
#
# ROUND 3, MEASURED, and the one to believe. Same four renders, but regressed
# instead of hashed: LSQ through the origin, all pixels, estimator commissioned
# first on planted 2.0x / 0.5x / 1.0x and returning each to nine decimals -- the
# 0.5x arm present specifically so an estimator bounded below at 1.0 could not
# pass. (experiments/BUILD-DEFECT/src/48-delivered-gain.py, /49-*.py.)
#
#     pair                       commanded      DELIVERED   samples differing
#     -3 stops vs +3 stops          64.000      1.0000000   0 of 98,898,048
#     --auto-exposure vs none        6.105      1.0000000   326,612, max 1 count
#
# A commanded 64x span delivers 1.0000000 and leaves every one of 98,898,048
# samples BIT-IDENTICAL. The flags are not ignored -- they are CANCELLED, and
# the cancellation is localised to the tone stage by a third, independent
# channel: the tone anchors each file embeds in its own ImageDescription scale
# by exactly the commanded gain (8.0000, 0.1250, 6.1050) while the pixels do
# not move. The tone stage receives the exposure in full and then divides it
# straight back out.
#
# WHY, ALGEBRAICALLY, from image_out.rs Tone::from_luminance and Tone::gain
# (read-only, not this lane's file). Both tone percentiles are linear in the
# data, so an upstream gain g gives black -> g*black and white -> g*white, hence
# s -> s/g while the normalised y = (l-black)*s is INVARIANT. TONE_TOE is a
# constant in that same normalised space, so the toe is invariant too, and the
# min(., s) cap cancels because both branches carry 1/g. Output is
# (g*v)*(gain/g) = v*gain: the original pixel, exactly, term by term.
#
# WHY THE HASH TEST LIED, which is the part worth carrying elsewhere. The +3
# and -3 files differ in TEN bytes, every one of them BEFORE the pixel data
# begins at offset 3,404. The differing run is 21 bytes at offset 339 and it is
# the ImageDescription's own record of the tone rendering. The instrument
# reported the file's SELF-DESCRIPTION as evidence about the file's CONTENT.
# The bytes being hashed contained the banner.
#
#     argv -> banner -> bytes moved -> the commanded quantity was delivered
#
# "The bytes moved" proves NOT INERT. It does not prove IT DID WHAT IT SAID.
# An argv records the request, a banner records the claim, a hash records that
# something somewhere is different, and only a calibrated measurement against
# an unmodified arm records the behaviour. Round 1's error was asserting
# without measuring; round 2's error was measuring the wrong quantity and
# mistaking sensitivity for specificity. Round 2 was the more dangerous, because
# it came with numbers.
#
# STATUS FOR THE PRODUCT: `--exposure` and `--auto-exposure` are INOPERATIVE
# controls. They are refused without `--srgb` (measured: exit 1), and `--srgb`
# is precisely the path that installs the tone stage that cancels them, so no
# combination tested can make either flag change the delivered image. This is
# not "the masters are under-exposed" -- the tone stage exposes them. It is
# that the exposure knob does nothing and says otherwise. Do not clear this by
# flipping anything; the fix re-renders the deliverable and is ORCH-sequenced.
#
# Most flags are derived from the field name (`pub auto_exposure` gives
# `--auto-exposure`); a few name themselves with `long = "..."`. Both forms
# count, because the whole point is to find the ones nobody tidied.
#
# THE ATTRIBUTE BODY MUST TOLERATE ONE LEVEL OF NESTING. The first version of
# this pattern used `[^\]]*` and its comment said nested brackets were rare, so
# it dismissed them without checking. `align_cmd.rs:109` is
# `#[arg(long, value_delimiter = ',', default_values_t = [1usize, 2, 4, ...])]`
# -- the ARRAY LITERAL closes before the attribute does, the class stopped
# early, and `--spans` was invisible. It occurs exactly once in the crates, and
# once is enough to make a coverage number wrong by one in the direction that
# flatters it. Caught by asking the shipped binary how many flags it has and
# differencing the two sets, which is a magnitude; the commissioning harness
# that scored this scanner 5/5 could not catch it, because it only ever tested
# forms its author had already thought of.
_ATTR_BODY = r"(?:[^\[\]]|\[[^\[\]]*\])*?"
CLI_ARG_RE = re.compile(
    rf"#\[arg\((?P<attr>{_ATTR_BODY})\)\]"  # the clap attribute
    rf"(?:\s*#\[{_ATTR_BODY}\])*"  # further attributes between it and the field
    r"\s*(?:pub\s+)?(?P<field>[a-z0-9_]+)\s*:"
)
CLI_LONG_NAME_RE = re.compile(r'long\s*=\s*"([a-z0-9\-]+)"')


def find_cli_flags(crates: Path) -> dict[str, list[str]]:
    """Every derived or explicit `--flag`, mapped to where it is declared."""
    flags: dict[str, list[str]] = {}
    for rs in sorted(crates.rglob("*.rs")):
        try:
            text = rs.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for m in CLI_ARG_RE.finditer(text):
            attr = m.group("attr")
            if "long" not in attr:
                continue  # a positional or short-only argument is not a --flag
            explicit = CLI_LONG_NAME_RE.search(attr)
            name = explicit.group(1) if explicit else m.group("field").replace("_", "-")
            lineno = text.count("\n", 0, m.start()) + 1
            flags.setdefault(f"--{name}", []).append(f"{rs.name}:{lineno}")
    return flags


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    crates = root / "crates"
    if not crates.is_dir():
        print(f"FAIL: no crates/ under {root}", file=sys.stderr)
        return 1

    found = find_switches(crates)
    cli_flags = find_cli_flags(crates)

    undeclared = sorted(set(found) - set(REGISTRY))
    stale = sorted(set(REGISTRY) - set(found))
    known = sorted(set(found) & set(REGISTRY))

    # A quality switch that is off AND cannot run on the default backend is not
    # dark -- it is absent. Both facts are "the product does not apply this",
    # but they have different remedies: a dark switch is turned on, an absent
    # stage has to be BUILT. Conflating them sent two agents after a promotion
    # that would have changed no pixel, because the default backend is the
    # pyramid and the stages in question are the estimator's.
    DEFAULT_BACKEND = "pyramid"

    def reaches_default_path(n: str) -> bool:
        return REGISTRY[n].backend in ("any", DEFAULT_BACKEND)

    quality_dark = [
        n
        for n in known
        if REGISTRY[n].kind == "quality"
        and REGISTRY[n].default == "off"
        and reaches_default_path(n)
    ]
    quality_inapplicable = [
        n
        for n in known
        if REGISTRY[n].kind == "quality"
        and REGISTRY[n].default == "off"
        and not reaches_default_path(n)
    ]
    quality_on = [
        n for n in known if REGISTRY[n].kind == "quality" and REGISTRY[n].default != "off"
    ]
    control = [n for n in known if REGISTRY[n].kind == "control"]
    diagnostic = [n for n in known if REGISTRY[n].kind == "diagnostic"]

    # A quality switch whose default nobody has checked is not "fine", it is
    # UNEXAMINED -- and an unexamined default is indistinguishable from a
    # correct one until someone looks. That indistinguishability is what let
    # STREHL_PHOTOMETRIC sit here misdeclared while it was worth +1415 DN.
    quality_unverified = [
        n for n in known if REGISTRY[n].kind == "quality" and REGISTRY[n].verified == "assumed"
    ]

    # ---- evidence first, verdict last. -----------------------------------
    # A verdict line must never be a script's only output. An earlier detector
    # on this project returned a confident false negative that was caught ONLY
    # because it printed its rows above the verdict; a wrong conclusion has to
    # be visible without a re-run.
    print("=" * 74)
    print("RUNTIME SWITCH AUDIT")
    print("=" * 74)

    if quality_dark:
        print("\n--- QUALITY SWITCHES DEFAULTING OFF (the defect class) ---")
        for n in quality_dark:
            d = REGISTRY[n]
            print(f"  {n}")
            print(f"      default : {d.default}")
            print(f"      code    : {d.evidence}")
            print(f"      seen at : {', '.join(found[n])}")
            print(f"      {d.note}")

    if quality_inapplicable:
        print("\n--- QUALITY SWITCHES NOT ON THE DEFAULT BACKEND (absent, not dark) ---")
        print(f"    The default backend is `{DEFAULT_BACKEND}`. These control stages")
        print("    it does not implement, so turning them on changes nothing. The")
        print("    remedy is to BUILD the stage on this backend, not to flip a flag.")
        for n in quality_inapplicable:
            d = REGISTRY[n]
            print(f"  {n}")
            print(f"      default : {d.default}   backend: {d.backend}")
            print(f"      code    : {d.evidence}")

    if quality_on:
        print("\n--- QUALITY SWITCHES REACHABLE BY DEFAULT ---")
        for n in quality_on:
            print(f"  {n:28s} default={REGISTRY[n].default:16s} {REGISTRY[n].evidence}")

    if control:
        print("\n--- CONTROL / INFRASTRUCTURE (default-off is correct) ---")
        for n in control:
            print(f"  {n:28s} default={REGISTRY[n].default:16s} {REGISTRY[n].evidence}")

    if diagnostic:
        print("\n--- DIAGNOSTIC (default-off is required) ---")
        for n in diagnostic:
            print(f"  {n:28s} {REGISTRY[n].evidence}")

    if undeclared:
        print("\n--- UNDECLARED (nobody has thought about these) ---")
        for n in undeclared:
            print(f"  {n}")
            print(f"      seen at : {', '.join(found[n])}")

    if stale:
        print("\n--- DECLARED BUT NO LONGER IN THE CODE ---")
        for n in stale:
            print(f"  {n:28s} {REGISTRY[n].evidence}")

    # ---- the partition. --------------------------------------------------
    # Every switch found lands in exactly one bucket and the buckets sum to the
    # total. A count that does not move is the same glyph whether nothing was
    # wrong or nothing was examined, so a skipped switch must never be able to
    # read as a passed one.
    total = len(found)
    partition = (
        len(quality_dark)
        + len(quality_inapplicable)
        + len(quality_on)
        + len(control)
        + len(diagnostic)
        + len(undeclared)
    )

    print("\n" + "=" * 74)
    print(f"  quality, dark (DEFECT)     {len(quality_dark):3d}")
    print(f"  quality, not on default    {len(quality_inapplicable):3d}  (absent stage, not a dark flag)")
    print(f"  quality, reachable         {len(quality_on):3d}")
    print(f"  control / infrastructure   {len(control):3d}")
    print(f"  diagnostic                 {len(diagnostic):3d}")
    print(f"  undeclared (FAIL)          {len(undeclared):3d}")
    print(f"  {'-' * 40}")
    print(f"  partition sums to          {partition:3d}")
    print(f"  switches found in crates/  {total:3d}")
    print(f"  declared but absent        {len(stale):3d}  (not counted above)")

    # ---- the SECOND partition: how well do we know these defaults? --------
    # Orthogonal to kind, and it also sums to the total, so an unchecked
    # declaration cannot be read as a checked one.
    by_v = {v: [n for n in known if REGISTRY[n].verified == v] for v in ("measured", "code", "assumed")}
    print()
    print("  how the declared defaults were established")
    print(f"    measured (ran the binary)  {len(by_v['measured']):3d}")
    print(f"    code     (read the line)   {len(by_v['code']):3d}")
    print(f"    assumed  (UNEXAMINED)      {len(by_v['assumed']):3d}")
    print(f"    {'-' * 38}")
    print(f"    sums to                    {sum(len(v) for v in by_v.values()):3d}")

    # ---- the THIRD accounting: the DOMAIN. -------------------------------
    # The two partitions above are rigorous, and both sum over `found`, which
    # is every STREHL_* env literal and nothing else. Neither one states what
    # it excluded, so a clean run has always been able to mean "I examined the
    # whole switch surface" or "I examined half of it and the half I skipped
    # is the half your defects are in" -- printing the identical glyph.
    #
    # The governing question, which cost this fleet three separate findings
    # tonight before anyone asked it: WHAT PROPERTY OF THE INPUT DECIDES
    # WHETHER THIS CHECK CAN SEE ANYTHING, AND HAVE I VARIED IT? Here that
    # property is the spelling of the switch, and varying it -- from env
    # literal to clap flag -- takes coverage from complete to half.
    declared_flags = sorted(n for n in REGISTRY if n.startswith("--"))
    unaudited = sorted(set(cli_flags) - set(declared_flags))
    print()
    print("  DOMAIN -- what this script does NOT look at")
    print(f"    env switches audited       {len(found):3d}")
    print(f"    CLI --flags declared       {len(declared_flags):3d}")
    print(f"    CLI --flags in the source  {len(cli_flags):3d}")
    print(f"    CLI --flags UNAUDITED      {len(unaudited):3d}  <- outside every count above")
    if unaudited:
        for i in range(0, len(unaudited), 4):
            print("      " + "  ".join(f"{n:22s}" for n in unaudited[i : i + 4]).rstrip())
        print("    These are not passing. They are unexamined. A dead --flag")
        print("    cannot be reported by this script in its present form.")

    if partition != total:
        print("\nFAIL: the partition does not sum to the total found.")
        print("      This script's own bookkeeping is broken; fix it before")
        print("      believing any other line it printed.")
        return 1

    rc = 0
    if undeclared:
        print(f"\nFAIL: {len(undeclared)} switch(es) are not declared in REGISTRY.")
        print("      Add each one with its kind, its default and the code that")
        print("      proves the default, then re-run. A switch nobody has")
        print("      declared is a switch nobody has decided the default for,")
        print("      and that is how three measured fixes shipped turned off.")
        rc = 1
    if quality_dark:
        print(f"\nFAIL: {len(quality_dark)} quality switch(es) default to OFF.")
        print("      Each one is a measured improvement the product does not")
        print("      apply. Either wire it on, or change its kind to 'control'")
        print("      and state in `note` why off is the right default.")
        rc = 1
    if quality_unverified:
        print(
            f"\nFAIL: {len(quality_unverified)} quality switch(es) have an "
            f"UNEXAMINED default."
        )
        for n in quality_unverified:
            print(f"      {n}")
        print("      Nobody has confirmed what the product does when these are")
        print("      unset. Read the resolving expression and set verified=")
        print("      'code', or run the binary unset vs set and compare output")
        print("      and set verified='measured'. This check exists because")
        print("      STREHL_PHOTOMETRIC was declared default='auto' here while")
        print("      the code returned Off, so it was never counted as dark.")
        rc = 1
    if rc == 0:
        print("\nPASS: every ENV switch accounted for, no quality switch dark.")
        if unaudited:
            print(
                f"      Scope: this verdict covers {len(found)} env switches and "
                f"says NOTHING about {len(unaudited)} CLI --flags."
            )
    return rc


if __name__ == "__main__":
    sys.exit(main())
