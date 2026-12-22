# qf-javanica: a jewel beetle captured whole, three times over, with its glints held

> **Status, 2026-12-22: done, author-run, not reviewed**, the exposure test included. The finished picture is
> in [qf-javanicafinish.md](qf-javanicafinish.md), the exposure test's pictures in
> [qf-unionnoise.md](qf-unionnoise.md).

Lane `impl/qf-javanica`, ledger row `quality-fixes-qf-javanica-2026-12-21`, base main 2159156b4. One session
on 2026-12-22, on a new subject: *Cyphogastra javanica*, a shiny jewel beetle behind a crossed
polariser. Written before the session: [plan.md](qf-javanica/plan.md) and
[settings.md](qf-javanica/settings.md). This record covers the capture. The finished picture and its crops are another
lane's work, so nothing here says how the picture looks. Not reviewed.

## In short

- **The whole depth was captured three times**, 107 planes each, four shots at f/8, the passes a third of a step apart.
  Every plane reached its focus and every frame arrived (MEASURED, [planes.csv](qf-javanica/tables/planes.csv)).
- **The glints are held at capture.** The 6 s base pins them (448 cells on one test plane); the 0.6 s highlight group
  never does, on any of its 54 planes in any pass. The brightest reaches 0.48 of full scale, in green (MEASURED).
- **The exposure is short.** The beetle is so dark behind the crossed polariser that the calibration asked for a 25 s
  base. 6 s is what 107 planes allow in an hour: 2.1 stops less light a plane (DERIVED).
- **About one base group in five slipped by a whole photosite**: 16, 26 and 24 of 107. The product rebuilds these from
  their measured positions. Night 11 had 11 of 64.
- **The first restore left one line undone**, the lens and the host's plan. Everything that matters for safety was
  already done. See [The restore](#the-restore).

## The three passes (MEASURED)

| | Pass 1 | Pass 2 | Pass 3 |
| --- | --- | --- | --- |
| Folder under `caps/javanica` | `stack-1797937805213-651` | `stack-1797942814101-651` | `stack-1797948399444-651` |
| Focus, step 45 | 56900 to 61670 | 56915 to 61685 | 56930 to 61700 |
| Planes, groups, frames | 107, 161, 644 | 107, 161, 644 | 107, 162, 648 |
| Size | 20.7 GB | 20.9 GB | 21.1 GB |
| First to last frame | 56.8 min | 56.5 min | 57.3 min |
| Base groups slipped and rebuilt | 16 | 26 | 24 |
| Highlight groups the checker rates `demote`, of 54 | 31 | 32 | 30 |
| Retakes | 0 | 0 | 1 (plane 54, moved 0.62 px; the second try passed) |
| Brightest glint in the 0.6 s group | 0.47 | 0.48 | 0.47 |
| Light against pass 1, median over planes | 1 | 1.034 | 1.057 |
| Largest change between neighbouring planes | 1.0 % | 1.0 % | 0.8 % |
| Lamp | 204.7 to 207.0 W | 204.1 to 206.2 W | 203.8 to 205.7 W |

- **Settings, the same in all three:** ISO 100, f/8, four shots, 6 s base, 0.6 s highlight group on every second plane
  with the reaction on, error correction on, lens moving from far to near.
- **The passes brighten one after the other while the lamp's power falls slightly.** The cause is not known. Each pass
  is steady in itself. In a joined stack neighbouring planes differ by up to 5.7 %.
- **The bulb is new** and draws about 205 W; the one before drew 172 to 182 W on night 11. Six groups a minute apart
  agreed within 0.9 % ([bulb.json](qf-javanica/tables/bulb.json)).

## What the calibration missed, and what was done

- **Both ends of the depth.** The survey ended at 57974 and 61429 with the subject still sharp at both. A map of where
  each part peaks in the survey's frames, then eight single planes beyond the ends, put them at 56900 (the antenna's
  base) and 61700 (the near edge of the wing cases).
- **The proof group** at 25 s, taken with the heating not held, slipped by a whole photosite.
- The focus step came out at 19 against the prior subject's 15 to 17. Three times 19 is over the cap of 45, so the cap
  set the passes' step.

## What disturbed pass 2

Other lanes read pass 1's frames and rendered while pass 2 ran. The PC's check of an arriving group takes about 0.4 s;
it rose to between 8 and 94 s. At plane 24 the host found no check for 60 s, and switched error correction and the
highlight reaction off for the rest of the pass, as it is built to. The other work was stopped, and the checks were
fast again 13 planes later (0.38 s, MEASURED).

Nothing was lost. The checker went on judging every plane and asked for no retake, and no glint was pinned in the
highlight group. That the other lanes' load was the cause is ARGUED from the timing, not measured.

**For later sessions:** no decoding, rendering or building on the PC while a capture runs.

## The restore

The heating was held for each pass by the product's own hold, and given back after each with a read-back equal to the
setting found. A hold keeps the blower still only because the thermostat's fan is set to Auto. The calibration ran
without a hold; the host's Heating tick was off for it, on again after it, and read back at the end as found.

| Line | Read back |
| --- | --- |
| Camera plug, lamp plug | off at 0 W, twice, 50 s apart |
| Plug timers, plugs' saved settings | none left; as found |
| Heating | given back; hold check clear; equal to the setting found |
| Heating tick | as found |
| Lens focus, camera settings | as found |
| Host's plan | as found, no marks set; the unset start and end fields still hold this session's last numbers |
| Dead-man, test desktop | disarmed; closed |
| Owner's receiver | untouched, running |

**The first restore did not finish.** One step failed: putting back the lens's focus and the host's plan. By then the
heating was back, and the plugs went off right after it. The cause was the test desktop: when a pass completes it
starts stacking by itself, and its state then changes between reading it and sending a command, so commands are refused
(ARGUED from the refusal's words, "Workspace changed"). The guard was armed again, the camera was woken alone for about
25 s with the lamp off, and the whole restore ran a second time without a failure.

- The same automatic stack kept the desktop from closing when asked, after every pass. It was ended by its process id.
  Once this left the desktop's catalogue lock behind, and the next start was refused until the lock was removed.
- The rehearsal could not show either: its stand-in delivers no frames, so nothing was ever stacked.
- **What would fix it in the product (proposal, not built):** let the control interface switch "stack when done" off,
  as the window can; and let a command to the capture host pass when only the stack's state has changed.

## The joined folder

`C:\strehl-scratch\impl\rig\caps\javanica-union\passes-1-2-3`, made by [join.py](qf-javanica/join.py): 321 planes from
56900 to 61700 in steps of 15, 484 groups, 1,936 frames.

- **Order:** by focus, renumbered from 1. Joined plane = 3 x (plane - 1) + pass. Frames are renumbered in that order.
- **The frames are hard links** to the passes' files, each verified to be the same file. Writing to one would change the
  pass. The journal, receipts, manifest and result are new files.
- **No group is left out.** 66 of the 321 base groups are slipped, at most four planes in a row (4 to 7). Whether a stack
  is better without them is not measured.
- **The rung reach is changed.** Highlight groups sit on three planes in a row, then none on three. The engine lends a
  plane its neighbour's highlight group only within the manifest's `every`. At the capture's 2, one plane in six would
  have got none, so the script sets 3 (VERIFIED in `highlight-fusion.rs`, not rendered).
- **Proof of the script:** night 11's 64 planes split into two halves and joined again stack to the known master, byte
  for byte (`cc01f466...`, MEASURED). That was before the rung reach was added; for night 11 the reach comes out
  unchanged. No render of the joined beetle has been made here.

## The exposure test: the same ten planes at 6 s and at 25 s

Taken later, as a separate session, to show what the missing two stops cost. Everything but the shutter
is equal: f/8, ISO 100, four shots, no highlight groups, error correction and the reaction off by plan. The stacks and
the picture comparison are another lane's work.

| | Arm A | Arm B |
| --- | --- | --- |
| Folder under `caps/javanica` | `stack-1797966867078-651` | `stack-1797968031987-651` |
| Shutter | 6 s | 25 s |
| Planes, frames | 10, 40 | 10, 40 |
| Time a plane | 28.5 s | 105.1 s |
| Light in the subject's lit part, over black | 243 DN | 962 DN, 3.96 times arm A: 2.0 stops |
| Lamp | 202.8 to 203.7 W | 202.5 to 203.7 W |
| Photosites pinned a frame, mean | 1,004 | 15,147 |
| Groups that pass the check | 7 | 2 (planes 6 and 7) |
| Slipped by a whole photosite | 2 (planes 3, 4) | 8 (planes 1 to 5, 8 to 10) |
| Moved inside the group | 1 (plane 5, 0.55 px, limit 0.51) | 0 |

All MEASURED, per plane in [arms.csv](qf-javanica/exposure-test/arms.csv).

- **The planes:** 59915 to 60320, step 45. They are pass 1's planes 68 to 77. On the calibration survey's focus map this
  stretch holds the most sharp tiles in the middle of the frame, on the dark pronotum. Every plane reached its focus.
- **The arms differ in more than light.** In arm B the image creeps steadily during a group: by the fourth shot it is
  0.60 photosites from its intended place, against 0.30 in arm A (means of ten groups). Four of five groups in arm B
  therefore slip and are rebuilt. A comparison of detail is not a comparison of light alone; one of noise is fairer.
  The creep is even from shot to shot, which speaks against single shocks (ARGUED).
- **Without highlight groups the glints clip in arm B,** 15 times as many photosites as in arm A. Compare where neither
  arm is pinned.
- **The light is 6.5 % above pass 1** on the same planes and the same region, so the slow rise seen over the three passes
  has not gone back.
- **No repeat of arm A was taken;** the time did not allow it. Pass 1's planes 68 to 77 are the nearest thing to one:
  the same focus and shutter, hours earlier and 6.5 % darker.
- **The restore ran once without a failed step,** every line read back. The automatic stack was kept off by making the
  test desktop's cache folder unusable, so that its checker, and with it the stack, never started. The groups were
  checked afterwards with the packaged program.
- The lamp plug's power reading failed for a moment several times during the settle. The lamp stayed lit: the plug's own
  timer ran on unbroken.

## Kept, and not known

- Kept under `caps/javanica`: the three passes; `survey-kept`, a copy of the calibration's 105 survey frames (the product
  removes its own); the bulb's, the ends' and the glint reading's groups.
- Not known: how the picture looks; whether the light steps between passes show; what the 2.1 missing stops cost;
  whether the three passes together beat pass 1 alone.

## Scripts and tables

`jav.py` (the driver), `deadman.py` (the guard), `world.py`, `plug-fixture.py`, `rehearse.sh` and
`stand-in-four-shots.patch` (the rehearsal), `look.py` (light, glints, completeness), `join.py`, `render.py`. Tables:
`planes.csv` (every plane of the three passes), `bulb.json`, `glint-headroom.json`; the exposure test's scripts and
table are in `exposure-test/`.
