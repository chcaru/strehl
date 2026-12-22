"""qf-lightwarn: the light measure over every capture within reach, read only, one capture at a time.

    python -I scan.py <lightwarn-read.exe> <out dir> <root> [<root> ...]

Every folder under each root (depth 4) holding `events.jsonl` and RAW files is read by the example
`lightwarn-read` (the checker's own code: member 1 of each base plane, links of 1 to 16 planes). Its lines go to
`<out>/<name>.jsonl` and its summary to `<out>/summary.jsonl` (one line a capture, with its path). A capture
already summarised is skipped, so the scan resumes. The capture's listing (name, size, mtime) is compared before
and after; nothing is written inside it. Pauses while idle.ps1 shows wow=1 (three decode threads otherwise).
"""
import json
import pathlib
import re
import subprocess
import sys
import time

IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'


def wow():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                       capture_output=True, text=True)
    m = re.search(r'wow=(\d+)', r.stdout)
    return int(m.group(1)) if m else 1


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(d.iterdir()) if p.is_file()]


def captures(root):
    root = pathlib.Path(root)
    for ev in sorted(root.glob('**/events.jsonl')):
        d = ev.parent
        if len(d.relative_to(root).parts) > 4:
            continue
        if any(p.suffix in ('.straw', '.ARW') for p in d.iterdir()):
            yield d


def main():
    exe, out = sys.argv[1], pathlib.Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    summary = out / 'summary.jsonl'
    done = set()
    if summary.exists():
        for line in summary.read_text(encoding='utf-8').splitlines():
            done.add(json.loads(line)['path'])
    for root in sys.argv[3:]:
        for d in captures(root):
            if str(d) in done:
                continue
            while wow():
                time.sleep(60)
            before = listing(d)
            tag = '%s-%s' % (d.parent.name, d.name)
            t = time.time()
            r = subprocess.run([exe, str(d), str(out / (tag + '.jsonl')), '3'], capture_output=True, text=True)
            same = before == listing(d)
            if r.returncode == 0:
                v = json.loads(r.stdout.strip().splitlines()[-1])
            else:
                v = {'error': (r.stderr or r.stdout).strip()[-400:]}
            v.update({'path': str(d), 'exit': r.returncode, 'input_unchanged': same, 'wall_s': round(time.time() - t, 1)})
            with open(summary, 'a', encoding='utf-8') as f:
                f.write(json.dumps(v) + '\n')
            print('%s exit %d planes %s step %s window %s range %s unchanged %s' % (
                d, r.returncode, v.get('planes'), v.get('largest_step_pct'), v.get('window16_pct'),
                v.get('range_pct'), same), flush=True)
            if not same:
                raise SystemExit('a capture changed: %s' % d)


if __name__ == '__main__':
    main()
