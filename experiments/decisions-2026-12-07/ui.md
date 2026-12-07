# ui lane, decisions of 2026-12-07

The ui lane of [the round](README.md): the owner's item 1 (the camera warm-up as a continuous
slider with its trade-off shown) and the half of item 2 about the aperture picker ("the dropdown
looked broken though (smooshed width-wise), so fix that").

Commits on main: `c79767641` (the pickers), `19c405c1b` (the slider), `91b7d0f27` (the
smoothness harness can drag the slider; built and measured as `3078c0a5c` before a rebase over the
gs4 lane's record, the same tree for every file this lane touched), and the one carrying this record. Desktop only: no
host change, **no Pi deploy needed**. The desktop is not installed (the root installs).

Screenshots for the owner, before and after, are in `C:\strehl-scratch\day\shared\ui\`
(`picker-*-before|after-*.png`, `warm-up-before|after-1440.png`, `warm-up-slider-after-3x.png`).

## Item 2: the exposure pickers

**Reproduced** (VERIFIED, offscreen): a new fixture variant opens one picker's list,
`scripts/strehl-control.py screenshot --route capture --capture-fixture plan+picker-aperture
--size 1440x1700` (also `-iso`, `-shutter`; the tall canvas reaches the Exposure step, as the
column scrolls). At 1440 and at 1920 px wide (the inspector column is the same width at both) the
**fields** were fine: ISO 100, 1/8 s and f/5.6 each whole in a third of the row. The **open
lists** were the fault:

| List | Before | After |
| --- | --- | --- |
| Aperture (13 values) | about 38 px wide under an 87 px field; every value broken after each character ("f/", "5.", "6") | the field's width; one value a line; f/5.6 marked |
| Shutter (long list) | the same: "1/", "25", "s" | the same as the aperture; scrolled to 1/8 s, marked |
| ISO (6 values) | values whole, but 60 px under an 87 px field | the field's width; ISO 100 marked |

The two highlight-group shutter pickers (Then / And then, 86 px) share the code and had the same
fault (ARGUED from the code: they list the camera's shutters, long enough to scroll).

**Cause.** `picker_with_hover` put egui's `selectable_label`s in a vertical `ScrollArea` inside
`Popup::menu(..).width(w)`. The popup's width is not a minimum: a list long enough to scroll was
laid out in egui's sizing pass at no width, the labels wrapped at every character, and the popup
remembered that width. A short list (ISO) sized to its text.

**Fix** (`crates/strehl-ui/src/capture-plan.rs`). The list's content takes at least the field's
width less the menu margins, never wraps a value, and its rows are drawn in the station's own
style: square, 24 px, the field's 13 px type, the current value in the accent with a 2 px accent
rule at its left, the control colour on hover. Each list scrolls to the current value once when it
opens. Callers pass the current value (ISO, shutter, aperture, the highlight groups' shutters).

Test `a_picker_list_is_as_wide_as_its_field` (aperture and ISO lists, 96 px field): with the old
list body put back it fails, "test-aperture: list 39.6 px wide under a 96 px field", exit 101
(VERIFIED); with the fix it passes, and also checks every drawn value is one line.

## Item 1: the camera warm-up slider

**Choice (ARGUED).** The three modes stay (Off / Drift / By hand), each with its own slider, so
the host's semantics and the shipped default (Drift, under 0.2 px/min, at most 20 min) are
unchanged: Drift follows the host's law (a later law, or another camera's, moves the wait with
it), By hand is a time on that does not depend on the law. Both sliders run left to right from a
short wait to a long one, and both readouts are in the same three terms, so the modes read alike.
One slider in minutes with the rate derived would have made Drift and By hand the same thing under
one law and dropped the law-following mode.

**The slider** (Rig settings, Camera warm-up, Drift):

- Header: "Until drift under" at the left, the setting at the right ("0.2 px/min"; accent while
  dragged). By hand: "Until the camera is on", "15 min".
- Track: Drift 1 to 0.05 px/min on a log scale, which under the law is linear in the wait
  (2.9 to 23 min); By hand 1 to 45 min. A hairline with the wait as an accent run from the left, a
  tick at the default, the part past the longest wait (20 min) dashed, minute marks under it
  ("5 10 15 20 min"; By hand "10 20 30 40 min"), a thin square handle. Click or drag sets;
  double-click puts the default back (hover: "Drag to set; double-click for the default").
- Values: the drift to two figures (0.2, 0.13, 0.051), the minutes to the half minute, so the
  host's own words stay short ("drift under 0.13 px/min", "14.5 min on").
- Readout, live as it moves, in three cells with fixed-width figures (nothing jumps while
  dragging), computed from the rule's law from a cold camera:

  | WAIT | DRIFT THEN | WALK TO COME |
  | --- | --- | --- |
  | 13.7 min | 0.20 px/min | 1.3 px |

  then one line: "From switch-on; 0.9 px of the walk during this plan (6.9 min)." (the plan's
  share, `A e^(-t/tau) (1 - e^(-D/tau))` over the marked plan's planes and highlight groups), and
  when the 20 min cap stops the wait short, in the warning colour: "The longest wait, 20 min,
  stops it short of the setting."
- The rule's line under it keeps the law's words and source, and says: "Before the first plane
  the stack waits until the predicted drift is under the setting, at most 20 min; a camera already
  on that long waits nothing. Further right: a longer wait, less walk left for the alignment.
  Start now skips it."

**Values the readout gives** (DERIVED from the 2026-12-07 law, |walk| = 10.4 exp(-t / 6.7 min)
px; asserted in `the_warm_up_slider_shows_what_each_setting_costs_and_buys`, except the walk to
come in the last two rows):

| Setting | Wait from switch-on | Drift then | Walk to come |
| --- | --- | --- | --- |
| 0.2 px/min (default) | 13.7 min | 0.20 px/min | 1.3 px |
| 0.1 px/min | 18.4 min | 0.10 px/min | 0.7 px |
| 0.05 px/min | 20.0 min, capped | 0.08 px/min | 0.5 px |
| By hand 10 min | 10.0 min | 0.35 px/min | 2.3 px |

The capture lane's record wrote 18.3 min for 0.1 px/min; the law gives 18.37, shown as 18.4.

**Sending.** A drag sends nothing until release, then one `camera_warm_up` command with the new
rule; a click sends at once. The slider shows the sent rule until the host reports it (at most
5 s), so it does not jump back while the reply is on its way. Test
`dragging_the_warm_up_slider_sends_once_on_release` drags the handle to the right end over six
frames: nothing sent while dragging, the readout's wait reads "20.0 min" by the end, exactly one
`SetCameraWarmUp` (0.05 px/min) on release, and "0.05 px/min" still shown before the host has it
(VERIFIED).

**Host.** No change: `WarmUpRule` takes any drift of 0.01 to 5 px/min and 0 to 60 minutes, so
the slider's values are valid as they are (`rule.validate()` in the test). The pre-flight chip
(the host's predicted drift and wait from its stored rule), the in-flight line (the host's
`target()`, "drift under 0.33 px/min") and the Rig step's summary all read the host's rule, so
they follow the slider once it is sent.

## Checks

- `cargo test --locked -p strehl-ui`: 1690 passed, 0 failed, 57 ignored (VERIFIED, after both
  feature commits; Compiling strehl-ui seen), and the same again at `3078c0a5c`.
- `cargo clippy --locked -p strehl-ui --all-targets --no-deps -- -D warnings`: clean, "Checking
  strehl-ui" seen after a touched source (VERIFIED).
- `cargo fmt -p strehl-ui -- --check`: clean (VERIFIED). rustfmt wrote LF; the working files were
  put back to CRLF and the index is LF as before.
- Screenshots (VERIFIED by inspection), debug build of each arm: `plan+picker-iso|shutter|aperture`
  at 1440x1700 and 1920x1700; `plan` and `plan+program` at 1440x1700 (and `plan` at 1440x900).

## Smoothness

MEASURED with `scripts/check-smoothness.py run`, offscreen (frame out = GPU done), release
builds: `base` = `a41162315` (origin/main before this lane), `cand` = `3078c0a5c`. Host-quiet
lock held 11:45:19 to 11:47:07; `Wow.exe` not running; the installed desktop open but idle. Another
lane's `cargo`/`rustc` started during runs 3, 4, 5 and slider runs 1 and 2 (marked *); CPU load
from 1 to 22 % before a run (run 4: 19.5/21.7 %).

**Capture in flight** (`--capture-fixture flight`, the default Capture script: drag along the
plane strip, zoom and pan the plane picture; 1680 x 1050; order A B B A A B). p95 in ms:

| Run | Arm | scrub latency | scrub frame | zoom latency | zoom frame | pan latency | pan frame |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | base | 19.00 | 3.01 | 16.16 | 1.43 | 17.85 | 1.56 |
| 2 | cand | 18.91 | 3.08 | 16.26 | 1.42 | 17.24 | 1.51 |
| 3* | cand | 18.84 | 3.22 | 15.81 | 1.34 | 17.52 | 1.54 |
| 4* | base | 18.79 | 3.54 | 16.21 | 1.59 | 17.79 | 1.65 |
| 5* | base | 18.58 | 3.28 | 17.43 | 3.27 | 17.31 | 1.51 |
| 6 | cand | 18.89 | 2.99 | 16.07 | 1.40 | 17.24 | 1.48 |

`compare` base against cand, run pairs (1, 2), (4, 3), (5, 6): PASS, exit 0, each. No change, as
expected: neither change draws in flight.

**Dragging the warm-up slider** (cand only; the stepper it replaces cannot be dragged:
`--capture-fixture plan+program --size 1440x1700` with a pressed scrub, 240 moves 8 ms apart,
two passes, across the slider). p95 in ms, max in brackets:

| Run | latency | frame time | interval | update (CPU), p50 / p95 |
| --- | --- | --- | --- | --- |
| 1* | 17.95 (45.6) | 1.88 (33.5) | 17.23 | 0.92 / 1.20 |
| 2* | 17.83 (22.6) | 1.68 (11.5) | 17.45 | 0.72 / 1.02 |
| 3 | 17.55 (20.3) | 1.78 (2.1) | 17.55 | 0.74 / 1.10 |

Every frame of the drag fits the 60 Hz grid (latency p95 one frame, as the plane-strip scrub
above); the readout's arithmetic is a few exponentials a frame. Run 1's one slow frame (update
32.8 ms) was the drag's first frame while another lane's build ran; runs 2 and 3 have none over
16.7 ms. A probe before the lock (11:36, three lanes building and another process rendering)
showed GPU-stage spikes to 48 ms with the update stage at 1.4 / 2.6 ms: the host's load, not the
slider; it is not used as evidence.

## Left

- The fixture shows Drift only; By hand and a capped setting are covered by the tests, not by a
  screenshot.
- Nothing on the rig: the slider sends the same command the stepper sent, through the same intent.
