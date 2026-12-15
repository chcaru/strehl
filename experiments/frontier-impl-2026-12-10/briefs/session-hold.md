# Lane session-hold: the heating hold stays on between the stacks of one session

Allocated on 2026-12-15 as `frontier-impl-session-hold-2026-12-15`.

## The owner's word

Asked on 2026-12-15: "Build the heating hold stays on between the stacks of one session, so only the first
stack waits the 15 minutes?" Answer: "yes". That is the word to build it. Installing it on the PC and the Pi
is a separate question that the root puts to the owner when it has passed review.

## Why

Reviewed (`reviews/night6-analysis.md`, point F): the settle after a furnace stop stays at 15 minutes, and
shortening it is not safe. What costs the owner time is paying that settle on every stack. Today a Start
takes the hold, waits the settle, shoots, and releases the hold at its end; the next Start begins again.
The product can already adopt a standing hold with no settle (night 5's product stack; ten arms shot under
one stand over an hour, all still). So a session of several stacks should pay the settle once.

## What to build

Read first: the hold's records, `c8a.md`, `c8b.md`, `hold-state.md` and `reviews/hold-state.md`, and the
rig hand-over's section on the hold, `rig-handover.md` section 3. Then the code they name in
`strehl-capture` and the desktop. Say in the record, with file and function, how a hold is taken, adopted,
released and capped today, and every path that releases it (the end of a Start, Stop, a fault, the cap,
the host stopping, the link dropping).

The behaviour wanted, in the owner's terms:

1. When a stack ends and the hold was on, the hold stays on for a while. A Start made in that time begins at
   once, with no settle, because the furnace has not run since. If no Start comes, the hold is released when
   that time is up, and the heating goes back as found.
2. The cap stays. Today it is 90 minutes from hold-on (75 minutes of shooting). The house must not go cold
   because stacks follow one another: decide from the records what the cap should mean across a session
   (the same cap from the first hold-on is the safe default), and what the owner sees when a Start would run
   past it (it must say so plainly before starting, and never cut a stack's frames silently). A stack that
   cannot finish inside the cap is the existing case; keep its behaviour.
3. A by-hand release, always available: one action in the desktop that gives the heating back now, and the
   by-hand path the hold already has for rigs without a driver.
4. It is generic and optional, like the hold itself (plan item C8): no word about furnaces or thermostats
   in the product's text, no behaviour that assumes the owner's house. The owner's rule: no new setting for
   what existing settings already allow. If the lingering time needs a value, find whether an existing value
   already implies it (the settle, the cap) before adding one; if one must be added, it has a sound default
   and off (zero) is today's behaviour exactly.
5. The settle rule after a real interruption is unchanged: if the hold was released, or the furnace ran, the
   next Start pays the full settle. The product must be able to tell; if it cannot tell, it pays the settle.

## Safety: this switches a house's heating

- The hold is never left on. Every path that releases it today must still release it, and the lingering time
  adds no path that keeps it: the desktop closing, the PC sleeping, the link dropping, the host restarting,
  a crash. The release must not depend on the desktop being alive; the host owns the timer. Show each path
  with the hold fixture (`hold-fixture.exe`) and a test that fails first.
- What the owner sees while the hold lingers: that the heating is held, until when, and how to give it back.
  If a release fails, the existing "check it by hand" notice.
- Never print or log the hold's commands or any secret. The thermostat pairing file stays private. No test
  reads the owner's settings or the Pi's `holds.json`: tests use the fixture and scratch settings only.

## Saved state, rule 56

The Pi's `holds.json` and the capture settings are the owner's files. If a field is added to either, older
hosts and desktops (candidates 7, 10 and 14) must still read the file and must not drop the field on
rewrite, or the value goes in its own file. Show the round trip. With the new value absent or zero the host
and desktop behave as candidate 14 byte for byte where that can be shown (the host's hold log lines, the
plan, the journal).

## Evidence

- Host and desktop tests for: a second Start inside the lingering time (no settle), one after it (full
  settle), the cap across a session, Stop during the linger, by-hand release, each failure path, the
  adoption of a hold taken by hand.
- The on-rig acceptance is not this lane's to run. Write the exact session the rig lane should run and what
  each line of the host's log must show: three short product stacks in a row under one hold (the first pays
  the settle, the next two do not), a pause longer than the lingering time (release, then a full settle), the
  by-hand release, the cap. The root schedules it on the owner's word.
- The Pi payload changes with this lane: say so, build it, and give its hash against `c8\pi\`.

## Limits

- Hand-made worktree `wt\session-hold`, branch `impl/session-hold`, from the main commit that holds this
  brief; record `experiments/frontier-impl-2026-12-10/session-hold.md`.
- No rig, no install, no deploy to the Pi, no push. Every host or desktop started uses a scratch
  `--capture-settings` and the fixture, never the owner's settings: a test instance that read them could
  switch the house heating.
- Cargo: never `-q`, `--locked`, exit codes captured before filtering, "Compiling" seen. Tests, clippy and
  fmt for the crates touched. Time-bounded tests must not be flaky under load: use a controllable clock where
  the code allows it, and say where it does not.
- Clean up scratch and `target` at the end.

## Hand-back

What the owner gets, in two sentences. Then: the behaviour as built against points 1 to 5, any value added
and why no existing one served, every release path and its test, the saved state and its round trip, test
counts with exit codes, the Pi payload's hash, the rig session to run, what is not done. An independent
review follows; a reviewer will try to leave the hold on.
