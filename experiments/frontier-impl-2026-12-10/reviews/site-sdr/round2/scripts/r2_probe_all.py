"""Round 2 review: would the new open check (ffmpeg_cannot_open, as committed) stop a full build of
any album that builds today? Runs it, with this PC's ffmpeg, on every HDR source of every album in
ALBUMS at 34038912 (folder albums in full, the macro sources), reading only. Also checks that the old
tone map's own ffmpeg call would open the same files (ffmpeg -i ... -frames:v 1 -f null).

  python -B r2_probe_all.py OUT.json
"""
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, r'C:\strehl-scratch\impl\wt\review-site\tools\photos')
import build_photos as bp  # noqa: E402

rows = []
for album in bp.ALBUMS:
    if album.files is not None:
        srcs = [p for p in album.files.values() if p.is_file()]
    else:
        srcs = sorted(p for p in album.source.iterdir() if p.is_file() and p.suffix.lower() in bp.SOURCE_EXTS)
    n_hdr = n_fail = n_decode_fail = 0
    fails = []
    for p in srcs:
        if not bp.source_is_hdr(p):
            continue
        n_hdr += 1
        why = bp.ffmpeg_cannot_open(p)
        dec = subprocess.run(['ffmpeg', '-hide_banner', '-v', 'error', '-i', str(p), '-frames:v', '1', '-f', 'null', '-'],
                             capture_output=True).returncode
        if why:
            n_fail += 1
        if dec:
            n_decode_fail += 1
        if why or dec:
            fails.append({'file': str(p), 'check': why, 'decode_exit': dec})
    row = {'album': album.id, 'enabled': album.enabled, 'sources': len(srcs), 'hdr': n_hdr,
           'check_refuses': n_fail, 'decode_fails': n_decode_fail, 'fails': fails[:10]}
    rows.append(row)
    print(json.dumps(row), flush=True)
Path(sys.argv[1]).write_text(json.dumps(rows, indent=1), encoding='utf-8')
