# Cache move: the 43 test files out of the owner's warp-map cache (2026-12-16)

Test desktops on rig nights 3 and 5 wrote 43 files into the owner's warp-map cache,
`C:\Users\chris\AppData\Local\strehl\warpmaps`. They are listed in
[rig-handover.md](rig-handover.md) section 6, "Left in the owner's `warpmaps` by nights 3 and 5". The owner
was asked "Move the 43 old test cache files out of your Strehl warp-map cache folder into my scratch?" and
answered "sure" on 2026-12-16. That answer covers those 43 files and nothing else.

## Result

- **Moved 43 of 43** (635 642 bytes) to `C:\strehl-scratch\impl\rig\owner-cache-moved\nights-3-5\`, each
  under its own relative path (for example `nights-3-5\warpmaps\follow\...`). Left: none.
- Every listed file was present and matched the handover on name, size in bytes and written minute. All
  written times fall on 2026-12-12 (night 3, 04:15 to 04:53) or 2026-12-14 (night 5, 03:27 to 04:01).
- **VERIFIED:** before 935 files (193 631 647 bytes), after 892 files (192 996 005 bytes). After equals
  before minus exactly the 43 moved paths. All 892 others are unchanged in size, modified time (to the
  nanosecond) and SHA-256. At the destination all 43 have the before-listing's size and SHA-256, and kept
  their modified times.
- Nothing was copied, deleted or renamed. No other file of the owner's was opened or changed.

## Odd things seen, left alone

- 107 files under `warpmaps\infocus\` carry four of the same stack identities (night 3's
  `stack-1797078314399`, `-1797078967033` and `-1797079348439`, 32 + 33 + 33 files; night 5's
  `stack-1797248726810`, 9 files). They are `.survey` files of about 0.9 MB each and are not on the
  handover's list, so they stay. The owner may want to be asked about them.
- `warpmaps\member-plans` is an empty folder. It was empty before this move; none of the 43 came from it.
- The folder also holds other files written on 2026-12-12 to 12-14 with other stack identities. They are
  not on the list either and were not looked into further.

## Checks before the move

- The owner's Strehl desktop was not running. The only Strehl process was PID 32716,
  `C:\Users\chris\AppData\Local\Programs\Strehl\Strehl.exe --capture-receiver ...`, with no main window: the
  receiver. Checked twice, the second time just before the move. No test desktop was running.

## Listings

Both listings have the columns: path relative to `C:\Users\chris\AppData\Local\strehl`, bytes, modified
time (ns since the epoch, and local), SHA-256.

| Listing | Files | SHA-256 of the listing |
| --- | --- | --- |
| [cache-move/before.tsv](cache-move/before.tsv) | 935 | `5342ba2899b04810b183920718dc0c413c7e1f390990cbf777b8f37166e282ec` |
| [cache-move/after.tsv](cache-move/after.tsv) | 892 | `a38940407c50e402ae04a6fdc99873509fa8f89acdd94e9099904ed2efa4afd2` |

Kept in scratch only, in `C:\strehl-scratch\impl\cache-move\`, with their SHA-256:

- `moved.tsv`, the destination listing: `8f74441d62f2d64e005b6d599a694cebb969122a4ffd3a36a8d366ee32bd05d9`.
- `match.tsv`, the 43 rows with the verdict: `89366eb0a0f7b2210384d4848bcc17630d346813fa0e3a24610aa304ca6d5cb4`.
- `move.ps1`: `38e9a69980074261e1511014fd81d9a8a42636ab402ef2230a5269d15bcb4a42`.
- `move.log`: `886bb9d4812cebf7a7c8993a7eee7bad0ba577b54db14472e8bf25edd7eb3d0d`.
- The scripts `listing.py`, `check.py` and `compare.py`.

## Commands, in order, with exit codes

All times are local on 2026-12-16.

1. `python -I listing.py <owner warpmaps> <owner strehl> before.tsv`: files 935, hash errors 0, exit 0
   (13:17).
2. `python -I check.py rig-handover.md before.tsv ...`: parsed 43 listed rows, 43 to move, 0 left; wrote
   `match.tsv` and `move.ps1`; exit 0. `move.ps1` holds one `Move-Item -LiteralPath` per file, after a
   `New-Item -ItemType Directory -Force` for its destination folder, with `$ErrorActionPreference = 'Stop'`.
3. `Get-CimInstance Win32_Process` and `Get-Process`: the receiver only, as above.
4. `pwsh -NoProfile -ExecutionPolicy Bypass -File move.ps1`: "total moved 43", exit 0 (13:18).
5. `python -I listing.py ... after.tsv`: files 892, hash errors 0, exit 0. `python -I listing.py` on the
   destination to `moved.tsv`: files 43, exit 0.
6. `python -I compare.py before.tsv after.tsv moved.tsv match.tsv`: "before=935 after=892 moved=43
   others_unchanged=892/892 dest=43 dest_hash_and_size_equal=43/43 dest_mtime_equal=43/43
   moved_bytes=635642", "PASS", exit 0 (13:18).

## To undo

Move each file under `C:\strehl-scratch\impl\rig\owner-cache-moved\nights-3-5\warpmaps\` back to the same
relative path under `C:\Users\chris\AppData\Local\strehl\warpmaps\`, with the desktop closed.
