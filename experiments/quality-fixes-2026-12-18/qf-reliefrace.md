# Lane qf-reliefrace: the relief test that failed in parallel runs (hunt log Q58)

Status: fixed in test code. Worktree `C:\strehl-scratch\impl\wt\qf-reliefrace`, branch
`impl/qf-reliefrace`, base main `2006aba73`. Logs, the loop script and the control's source are in
`qf-reliefrace/` beside this record.

## Cause

Test set-up, not the product. `relief::tests::a_look_edit_keeps_the_field` calls `relief()` twice
and asserts that both calls got the same field (`Arc::ptr_eq`). Fields live in a process-wide cache
that keeps eight (`REMEMBERED`, `relief.rs`). The library's tests run in parallel in one process and
share that cache; when the tests beside it make eight more fields between its two calls, the first
field is forgotten and the second call rebuilds it. The review's reading (`reviews/qf-hdrneg.md`
section B) is right.

VERIFIED by a deterministic control (`qf-reliefrace/control-tests.rs.txt`, built into a scratch
binary, never committed): one thread makes a field, builds nine others itself, then asks again
after a look edit. Without the pin the field is rebuilt (`same field = false`); with the pin it is
kept (`same field = true`). Command: `control-tests.exe qf_reliefrace_control --ignored
--test-threads=1 --nocapture`, exit 0 (`qf-reliefrace/control.txt`).

## Fix

The test pins its field. `relief-tests.rs` gains `PINNED`, a `Pin` guard and `keep_pinned`; the
cache's `slot()` calls `keep_pinned` under `#[cfg(test)]` only, which puts a pinned slot back if
the cache forgot it. So every call for the pinned key meets the same slot. The assertion is
unchanged and still bites: the same test's stronger-strength and keyed-ground calls must, and do,
get other fields. No retry, no serial run.

Product code: the only line in `relief.rs` is the `#[cfg(test)]` statement (with its comment), so a
non-test build compiles the same code as before. Line numbers after it in `relief.rs` move by four,
which changes panic locations only. No render was made (ARGUED from the diff; the product binary
was not built or hashed).

## Counts (MEASURED)

`python flaky.py <exe> <runs> <log>`: the release `strehl-edit` library test binary, all tests,
default parallel threads, run whole each time (`cargo test --locked --release -p strehl-edit --lib
--no-run`, NASM on `PATH`, "Compiling strehl-edit" seen for each build).

| Binary (sha256 prefix) | Runs | Failed | Failing test |
| --- | --- | --- | --- |
| base `ec21f198` | 300 | 19 (6.3 %) | `a_look_edit_keeps_the_field`, every time |
| fixed `d5ddbbdc` | 400 | 0 | none |
| base again, after the fixed runs | 150 | 12 (8.0 %) | `a_look_edit_keeps_the_field`, every time |

At the base's combined rate (31 of 450) the chance of 400 clean runs is about 10^-12 (DERIVED). The
fixed runs overlapped a clippy and a debug test build, so the machine was loaded for part of them.

Checks on the fixed tree, exit codes captured before filtering: `cargo clippy --locked -p
strehl-edit --all-targets --no-deps -- -D warnings` exit 0 ("Checking strehl-edit");
`cargo test --locked -p strehl-edit` exit 0 (139 lib tests passed, 4 ignored; every other binary
passed); `cargo fmt -p strehl-edit -- --check` exit 0.

## Seen in the product, not fixed (ARGUED)

`slot()` may forget a slot that is still empty: between `slot()` returning it and its caller marking
it as building, another caller's `slot()` can evict it. Two callers can then build the same field
at once. What a user would see: a slower Relief update in that rare case (more than eight field
requests in flight), not different pixels, if a field build is deterministic. Not checked.

## Not verified

- Whether a field build is bit-for-bit repeatable under rayon's scheduling.
- The other timing-dependent test named in Q58
  (`display_region::tests::cancellation_during_development_publishes_no_partial_pixels`): it did not
  fail in these 850 runs; not investigated.
