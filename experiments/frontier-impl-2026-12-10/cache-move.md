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
relative path under `C:\Users\chris\AppData\Local\strehl\warpmaps\`, with the desktop closed. This also
undoes the second move below.

## Second move: the 107 infocus survey files (2026-12-16, 22:26)

The first move left 107 `.survey` files under `warpmaps\infocus\` that carry the test stacks' identities.
At 22:20 on 12-16 the owner said yes to moving them too. That answer covers `.survey` files under
`warpmaps\infocus` whose stack id is one of the six test stacks of rig nights 3 and 5 named above, and
nothing else.

### Result of the second move

- **Moved 107 of 107** (100 677 584 bytes) to
  `C:\strehl-scratch\impl\rig\owner-cache-moved\nights-3-5\warpmaps\infocus\`, keeping their relative paths.
  Left: none of the selected files.
- By folder: `stack-1797078314399-12054-7fb7b86f474c4c09` 32, `stack-1797078967033-12054-efa4fe18f0840291`
  33, `stack-1797079348439-12054-900518b1043ae8c6` 33 (night 3), `stack-1797248726810-52011-8457e0a1533f6196`
  9 (night 5). The other two test stacks have no `infocus` folder. Written times run from 2026-12-12
  04:27:43 to 2026-12-14 04:01:48, all inside the two nights.
- The count and the id list were the same as at 13:18. The selection script required exactly 107 files,
  each named `<64 hex>-<16 hex>.survey`, and no other file anywhere in `infocus` with one of the six ids.
- The six other `infocus` folders (stacks 1796994066012, 1796995132082, 1797061834694, 1797104111017,
  1797105125169 and 1797164253225; 70 files) were not touched.
- **VERIFIED:** before 892 files (192 996 005 bytes), after 785 files (92 318 421 bytes). After equals before
  minus exactly the 107. All 785 others are unchanged in size, modified time to the nanosecond and SHA-256.
  At the destination all 107 have the before-listing's size and SHA-256 and kept their modified times.
- The before listing is byte-equal to the first move's after listing (`cmp` exit 0): nothing in the folder
  changed between 13:18 and 22:25.
- The four stack folders under `infocus` are now empty and remain in place; nothing was deleted.

### The check fails when it should

Two failing inputs, made after the move and run through the same `compare.py`:

1. One moved file (`...7fb7b86f474c4c09\04e22945...-0921d953b50bc84b.survey`) was copied to scratch, byte
   470 456 of the copy was flipped, the copy was hashed and its row put into a copy of the destination
   listing. `compare.py` printed "FAIL: moved file differs", "dest_hash_and_size_equal=106/107", "FAIL (1)",
   exit 1. The changed copy was then removed.
2. One other file's hash was changed by one character in a copy of the after listing. `compare.py` printed
   "FAIL: changed warpmaps\100MSDCF-...warpmap.txt", "others_unchanged=784/785", "FAIL (1)", exit 1.

### Checks before the second move

The owner was using the PC. The only Strehl process from `%LOCALAPPDATA%\Programs\Strehl` was the receiver
(PID 32716, `--capture-receiver`, no main window). Another lane's test desktop and headless host from
`C:\strehl-scratch\impl\integration\c17\` were running; they were not touched. The move script ran only
after a check, in the same call, that no non-receiver process from the owner's install was running.

### Listings of the second move

| Listing | Files | SHA-256 of the listing |
| --- | --- | --- |
| [cache-move/before2.tsv](cache-move/before2.tsv) | 892 | `a38940407c50e402ae04a6fdc99873509fa8f89acdd94e9099904ed2efa4afd2` |
| [cache-move/after2.tsv](cache-move/after2.tsv) | 785 | `837d0f35770c123beccccaf0d5bbdb9dc86a0f43fc4e88374a77295033301c95` |

Kept in scratch only, in `C:\strehl-scratch\impl\cache-move\r2\`, with their SHA-256:

- `moved2.tsv`, the destination listing: `f6d9277c771a03ee562ef8a5dab1711a59e5490716ad6831c439256bb911e7a6`.
- `match2.tsv`, the 107 selected rows: `abd1bb2b5e70f020122d72ce972167f70e7e4fb2b574368fe8469f0d23b9232e`.
- `move2.ps1`: `193733aeea2b440dda1da75be96f09e67557c00c028f4d0091e216fec6105f48`.
- `move2.log`: `d78f63704125ac4eda930196045e095d039595d685808fd31659f9fbeb6c8e1f`.
- The scripts `check2.py` and `control2.py`, and the two failing inputs `moved2-bad.tsv` and
  `after2-bad.tsv`. `listing.py` and `compare.py` are the first move's, unchanged.

### Commands of the second move, with exit codes

1. `Get-CimInstance Win32_Process`, `Get-Process`: the owner's receiver only, from the owner's install.
2. `python -I listing.py <owner warpmaps> <owner strehl> before2.tsv`: files 892, hash errors 0, exit 0
   (22:25). `cmp before2.tsv after.tsv`: exit 0.
3. `python -I check2.py before2.tsv ...`: "selected=107 bytes=100677584 left_with_id=0", exit 0; wrote
   `match2.tsv` and `move2.ps1` (one `Move-Item -LiteralPath` per file).
4. Owner-desktop check, then `pwsh -NoProfile -ExecutionPolicy Bypass -File move2.ps1`: "total moved 107",
   exit 0 (22:26).
5. `python -I listing.py ... after2.tsv`: files 785, exit 0. `python -I listing.py` on the destination's
   `infocus` to `moved2.tsv`: files 107, exit 0.
6. `python -I compare.py before2.tsv after2.tsv moved2.tsv match2v.tsv`: "before=892 after=785 moved=107
   others_unchanged=785/785 dest=107 dest_hash_and_size_equal=107/107 dest_mtime_equal=107/107
   moved_bytes=100677584", "PASS", exit 0. (`match2v.tsv` is `match2.tsv` with a `MOVE` column added.)
7. The two failing inputs above: exit 1 each.
