"""Write a render queue of single planes through the stack's own map (as the audit's merge lane).

  python planes.py <subject tag> <capture> <first> <last> [step] >> queue.txt

For each plane k: a planted map (experiments/audit-2026-12-08/merge/mkmap.py) from <tag>-def's log and
the capture's cache, every other plane refused; rendered with the cover-map binary
(STREHL_AUDIT_COVER_MAP = the full map, so the single plane lands on the full render's lattice),
STREHL_REUSE_CA_FROM = the default's log (the same lateral-CA refinement), restoration and glint
layer off. Queue lines go to stdout; the maps are written under scratch/maps/.
"""
import pathlib
import re
import subprocess
import sys

S = pathlib.Path('C:/strehl-scratch/sw/edges')
MKMAP = pathlib.Path(__file__).resolve().parents[2] / 'audit-2026-12-08' / 'merge' / 'mkmap.py'
tag, cap = sys.argv[1], sys.argv[2]
first, last = int(sys.argv[3]), int(sys.argv[4])
step = int(sys.argv[5]) if len(sys.argv) > 5 else 1
log = S / 'out' / f'{tag}-def' / 'log.txt'
cache = S / 'cache' / pathlib.Path(cap).name
text = log.read_text(errors='replace')
m = re.search(r'alignment +: ON \(sidecar\), reference frame (\d+), (\d+) placed', text)
n, ref = int(m.group(2)), int(m.group(1))
full = [p for p in cache.glob('*.warpmap.txt')
        if f'\nframes {n}\n' in p.read_text() and f'\nreference {ref}\n' in p.read_text()
        and (('infocus' in re.search(r'^strategy (\S+)', p.read_text(), re.M).group(1))
             == ('in-focus map chosen' in text))]
assert len(full) == 1, full
(S / 'maps').mkdir(exist_ok=True)
for k in range(first, last + 1, step):
    mp = S / 'maps' / f'{tag}-p{k}.warpmap.txt'
    if not mp.exists():
        subprocess.run([sys.executable, str(MKMAP), str(log), str(cache), str(mp), str(k)], check=True,
                       stdout=subprocess.DEVNULL)
    print(f'{tag}-p{k} {cap} STREHL_WARPMAP={mp.as_posix()} STREHL_AUDIT_COVER_MAP={full[0].as_posix()} '
          f'STREHL_REUSE_CA_FROM={log.as_posix()} STREHL_OPTICAL_RESTORE=off STREHL_GLINT_LAYER=off '
          f'--cli={(S / "bin" / "strehl-edges-cov.exe").as_posix()}')
