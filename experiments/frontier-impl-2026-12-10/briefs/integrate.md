# Lane integrate: one branch that holds every reviewed lane

You merge reviewed lanes into `impl/integration`, resolve what collides, and keep the whole building
and passing. You do not re-review a lane's substance. You are responsible for the whole being
coherent: one behaviour where two lanes touched the same thing, one look, one set of names.

Your worktree is `C:\strehl-scratch\impl\wt\integration`, branch `impl/integration`, started from
`main`. Lanes arrive in rounds. The root names each round's branches and heads in a message. Every
branch named has passed an independent review; each has a record (`<lane>.md`) and a review
(`reviews/<lane>.md`) under `experiments/frontier-impl-2026-12-10/`.

## Each round

1. Merge the named branches one at a time with `git merge --no-ff`, a merge commit each, its message
   ending with the two trailer lines the root gives you. After each merge, build and run the tests of
   the crates that merge touched before taking the next.
2. A conflict: keep both lanes' behaviour. Read both records and both reviews before resolving. An
   obvious resolution: make it and list it. One that needs a design choice (what the owner sees, a
   default, a file format): stop that merge at a clean state and put the question in your message.
3. After the round: the full test suites of every crate touched so far, clippy and fmt, and the Pi
   configuration's build of the host (`--no-default-features`).

## The base line, established once at the start

`strehl-cli` on `main` already has failing private-corpus tests (reported as 13), clippy findings
(reported as 35 locations) and fmt differences. Record the exact lists from `main` before the first
merge, in your record, so that every later round is compared against them and not against a clean
slate. Some desktop tests are load-sensitive (wall-clock timeouts): before calling one a failure, run
it alone three times.

## Work across lanes that is yours

- **The Capture step's layout.** Several lanes add to the same place: a lamp chip in the pre-flight
  strip (about 20 px are left there at 1440 px), holds indicators, and two disk rows in the plan
  footer. Render the Capture step with everything present at once (a hold configured, lamp history, a
  plan that does not fit) at 1440 px and at 1060 px, the window's minimum, with the desktop control
  helper's `screenshot`. Nothing may overlap or run off a panel. Where it does not fit, holds get a
  ruled row of their own rather than chips in the strip. The owner's taste: square, ruled, instrument
  character; no generic rounded look. Keep the screenshots under
  `experiments/frontier-impl-2026-12-10/integration/` (force-add them: images are git-ignored).
- **Names and settings.** Keep one table in your record of every settings file, key and environment
  switch the lanes added: name, default, lane, where it is stored. Flag what does not fit: the word
  "frontier" in anything a user can see, two homes for one kind of setting, a setting for what an
  existing setting already allows.
- **Off is identical.** After a round that touched the engine: with every new switch at its default,
  the master's SHA-256 equals `main`'s on `C:\strehl-scratch\frontier\caps\stack-1796903300319-8919`
  (read only; isolate the warp map with `STREHL_WARPMAP`), GPU fold and CPU fold (`STREHL_GPU_FOLD=off`).
  A bug fix that the plan says changes pixels (D1) is the exception: there, state exactly what moved.
- Further cross-lane tasks come with the round that makes them possible (one camera profile home and
  format; one shared member-offsets function).

## Rules

The contract (`experiments/frontier-impl-2026-12-10/README.md`) binds you: scoped commits, no push, no
installs, no rig, no timings, the owner's Strehl window left alone, never a process stopped that you
did not start. Any desktop instance you start passes `--capture-settings` pointing into your scratch
folder (`C:\strehl-scratch\impl\integration\`), so nothing is written under the owner's
`%LOCALAPPDATA%\Strehl`.

The GPU lock is contended. Use the queue: create
`C:\strehl-scratch\impl\locks\queue\<yyyymmddHHMMSS>-integrate.txt`; take the lock (`mkdir
C:\strehl-scratch\impl\locks\gpu.lock`, then write `owner.txt`) only when no older ticket than yours
is in the queue folder (ignore tickets older than 20 minutes); delete your ticket once you hold the
lock. Compile with `--no-run` first, hold the lock only while a render or a GPU test is running, and
release it between runs.

Disk is tight: `CARGO_BUILD_JOBS=8`, `CARGO_INCREMENTAL=0`, `CARGO_PROFILE_DEV_DEBUG=line-tables-only`,
`CARGO_PROFILE_TEST_DEBUG=line-tables-only`.

## Record and report

`experiments/frontier-impl-2026-12-10/integration.md`: for each round, the merges, each conflict and
its resolution, the test results against the base line, the off-is-identical hashes, the layout
renders, the settings table. After each round, a message to the root of at most 200 words: head
commit, what merged, what collided and how it was resolved, anything failing that is not in the base
line, and questions.
