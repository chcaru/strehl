# Candidate 26: the rule of relative evidence and the Plate tool, packaged

> **Status: packaged as `desktop-638aa1ba3679f2ba`. With every switch off and no plate it gives
> candidate 24's pictures (section 4). Not timed: the timings are prepared (section 5) and wait for a quiet PC. Not
> installed.**

Lane `impl/qf-c26`, from main `bcb605ca0`, row `quality-fixes-qf-c26-2026-12-23`. It is main with two parts that had
never been compiled together:

- candidate 25: the rule of relative evidence, off unless `STREHL_PYRAMID_COARSE_EVIDENCE=relative` ([qf-c25.md](qf-c25.md));
- the Plate tool in Develop ([qf-plate.md](qf-plate.md)), which does nothing until a plate is set.

**Nothing becomes a default.** Candidate 25 itself is not installed; the timings it owed run on this package.

## 1. Does main build?

Yes (MEASURED). On `bcb605ca0`, release, `--locked`: both programs of the package, and the whole workspace, with no warning in
the package's build.

**Examples of the command line.** Six did not compile on main: `lightwarn-read`, `blend-render`, `build-demosaic-truth`,
`build-gatefloor`, `cover-reference` and `native-cfa-develop`. No package, test or script of this lane uses them.

- `lightwarn-read` is mended here (`experiments/quality-fixes-2026-12-18/qf-lightwarn/read-light.rs`). It called names of
  the light reading that candidate 24 had changed. Seven lines. The field `range` is gone from the reading, so the example now
  prints the drift over at most 16 planes in its place. It compiles (MEASURED); it was not run.
- The other five are not mended. They fail on names that they do not find (`StillClipped`, a field `body`). The files concerned
  are the same as in candidate 24 (VERIFIED), so this candidate did not break them.

## 2. Tests (MEASURED, on the code of the package)

| Crate | Passed | Failed | Ignored |
| --- | --- | --- | --- |
| strehl-core | 1,181 | 0 | 13 |
| strehl-edit | 277 | 0 | 4 |
| strehl-cli | 772 | 13 | 37 |
| strehl-ui | 2,087 | 0 | 66 |

The 13 are the same ones by name that fail on main without this candidate. The five frozen renders of strehl-cli hold.

## 3. The package (MEASURED; `package26.ps1`, `pkgcheck.py`)

`desktop-638aa1ba3679f2ba`, from this branch's commit `d04dec131` (main and the mended example). The receipt's 9 files match, and
its 1,339 source files are those of the worktree. First 16 of the SHA-256: `strehl-cli.exe` `fc01530b56dd074d`, `Strehl.exe`
`6a674cd2ca852d65`.

`install26.py` is candidate 25's script with this candidate's names and paths. It has two modes, `check` and `install`, and
stops at any other word (VERIFIED by reading). It has not been run in any mode.

## 4. Proofs

**Every switch off, no plate, device fold: candidate 24's masters (MEASURED).** The package's own `strehl-cli.exe`, eight stacks,
whole files compared by SHA-256; every capture folder unchanged.

| Stack | Master, first 16 | Equal |
| --- | --- | --- |
| Close-up | `cc01f466981193a7` | yes |
| Dragonfly | `754588422a1482eb` | yes |
| Green-gold scarab | `704a43aa6ca53337` | yes |
| Green scarab | `af2f8af5f5405132` | yes |
| Green weevil | `20206763fa66fb21` | yes |
| Jewel beetle, pass 1 | `d8cc0d6c4dcadf16` | yes |
| Jewel beetle, pass 2 | `66d7ee0917e0b69e` | yes |
| Blue butterfly | `542524b15043f69c` | yes |

**Exports (MEASURED).** The green-gold scarab with its published edits and the owner's HDR and Web presets:

| Export | Compared | Equal, whole files |
| --- | --- | --- |
| HDR without a plate | candidate 24's command line, this one's | yes, 23,211,125 bytes |
| Web without a plate | the same | yes, 1,963,157 bytes |
| HDR with a plate | this candidate's desktop, its command line | yes, 22,018,010 bytes |
| Web with a plate | the same | yes, 1,736,736 bytes |

The plate is the trial's: 6,762 x 10,143 px, turned 0.7 degrees.

**The desktop (MEASURED).** Every run was headless or offscreen, with a scratch library, cache, settings and `LOCALAPPDATA`.

- It imported the close-up and stacked it by itself: the master is `cc01f466981193a7`, as from the command line.
- Its HDR and Web exports of the green-gold scarab without a plate equal the command line's.
- **The catalogue goes back and forth unchanged** between this candidate and candidate 24, headless, in the orders 26, 24, 26
  and 24, 26, 24: every step opened without an error, saved, and left the same content. The control, a catalogue with another
  format number, is refused and not written, as with candidate 25.
- An older build and the plate's own file were tested by the Plate lane and its review, not again here.

## 5. The quiet slot, prepared and not run

`night26.py`, about 92 minutes in all (DERIVED from earlier runs). Its parts, in this order:

| Part | Cells | Minutes |
| --- | --- | --- |
| `settle`: later renders of this candidate, sampled, until the driver's compiler is quiet; 8 at most | up to 8 | 4 |
| `later`: later device renders, close-up, dragonfly, jewel beetle, both programs, 3 runs, shuffled | 18 | 9 |
| `export`: HDR and Web without a plate, both programs, and this candidate with a plate, 3 runs, shuffled | 18 | 14 |
| `cpu`: the dragonfly on the CPU fold, in the order 24, 26, 26, 24 | 4 | 65 |

- Before every cell it asks for the quiet flag, 300 s without input, no game and enough memory. If the owner comes back
  during a cell, it ends that cell at once and stops. Started again it goes on with what is missing.
- Each row holds wall time, processor seconds, the processor's clock, peak memory and the output's hash.
- **How the CPU fold is read was fixed before** (by the independent reading of candidate 25's timings): the means within 1 % are
  closed; this candidate slower by more than 1 % in both halves is a real cost; anything else is drift and needs two more pairs.
- **The script was tried with stand-ins** for the flag, the lock and the idle time (`nighttest.py`, MEASURED). It ran exports, a
  sampled and a later render. It ended a render at once when the stand-in owner came back, and would not start with the owner
  there, with a game running or without the flag. The lock was given back each time. No figure of it is a timing.
- In that trial the driver's compiler took 1.1 thousand million cycles in a later dragonfly render of this package. So the
  driver had already settled on this PC.

## 6. Owed before an install

1. The quiet slot of section 5, and above all the four dragonfly renders on the CPU fold.
2. After the install, one later render of the installed command line, sampled, to see whether the graphics driver compiles the
   shader again for the installed programs.

What candidate 25 owes before the rule can become a default is in its own record, section 10.
