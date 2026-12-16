"""Lane restore-level: the restoration's lines from each render's log, for the record.

    python -I lines.py <out.txt> <tag> [<tag> ...]

Reads C:/strehl-scratch/impl/restore-level/render/<tag>/log.txt and sha256.txt and keeps: the head line (capture,
environment, executable, memory, idle), the plan log's level line, the member-1 and fallback lines, the near-clip
lines, the restoration's report (tiles, target, R/G/B cutoffs and blend transfers, the Detail line, the cutoff
source with the screen), and the exit and master hash.
"""
import pathlib
import re
import sys

RENDER = pathlib.Path('C:/strehl-scratch/impl/restore-level/render')
KEEP = re.compile(r'^(capture:|reference tiles :|optical restore : (ON|this render|EXPERIMENT|blend)|\s+\d+ in-focus tiles|'
                  r'\s+[RGB]: cutoff|detail\s+:|\s+cutoffs R/G/B|STREHL_UI_PROGRESS event=optical-restore|exit )')


def main(out, *tags):
    with open(out, 'w', encoding='utf-8', newline='\n') as fh:
        for tag in tags:
            d = RENDER / tag
            fh.write('=== %s\n' % tag)
            for line in (d / 'log.txt').read_text(encoding='utf-8', errors='replace').splitlines():
                if KEEP.search(line):
                    s = line.strip()
                    if s.startswith('reference tiles : this render') or 'planner:' in s:
                        continue
                    fh.write(s[:600] + '\n')
            if (d / 'sha256.txt').exists():
                fh.write('sha256 ' + (d / 'sha256.txt').read_text().splitlines()[0] + '\n')
    print(open(out, encoding='utf-8').read())


if __name__ == '__main__':
    main(*sys.argv[1:])
