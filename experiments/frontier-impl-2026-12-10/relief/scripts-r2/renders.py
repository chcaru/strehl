"""Lane relief, round 2 (rule 58): before the renders are deleted, the SHA-256 of every dump file, so a rebuild
can be checked. The renders are deterministic: `relief-dump` (r2/bin) on the lane's scratch copies of the four
masters (`C:\\strehl-scratch\\impl\\relief\\photos`, kept) with the commands in `dump-r2.sh`, and round 1's
`relief-measure-r2.exe` with `dump-r1.sh`.

  python renders.py <r2 scratch dir> <out.txt>
"""
import hashlib
import sys
from pathlib import Path

root, out = Path(sys.argv[1]), Path(sys.argv[2])
lines = []
for folder in ('m', 'm1', 'm-half', 'm-default', 'm-view'):
    for p in sorted((root / folder).rglob('*')):
        if p.is_file() and p.suffix in ('.u16', '.u8', '.f32', '.json'):
            h = hashlib.sha256()
            with p.open('rb') as f:
                for b in iter(lambda: f.read(1 << 22), b''):
                    h.update(b)
            lines.append(f'{h.hexdigest()}  {p.relative_to(root).as_posix()}  {p.stat().st_size}')
out.write_text('\n'.join(lines) + '\n', encoding='utf-8')
print(len(lines), 'files')
