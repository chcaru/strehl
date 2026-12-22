"""Review of qf-lightwarn: block sums of every capture with a reading (and, if asked, all four members).

    python -I dump-all.py <review-lightwarn-dump.exe> <out dir> <threads> <list file> [all-members]

<list file>: one capture folder a line, then optionally ` planes A B`. Read only; each capture's listing (names, sizes,
times) is compared before and after. Resumes: a capture whose summary is in <out dir>/summary.jsonl is skipped.
"""
import json
import pathlib
import subprocess
import sys


def listing(d):
    return [(p.name, p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(d.iterdir()) if p.is_file()]


def main():
    exe, out, threads, lst = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3], sys.argv[4]
    extra = sys.argv[5:]
    out.mkdir(parents=True, exist_ok=True)
    summary = out / 'summary.jsonl'
    done = {json.loads(x)['key'] for x in open(summary)} if summary.exists() else set()
    for line in open(lst):
        line = line.strip()
        if not line:
            continue
        path, _, planes = line.partition(' planes ')
        d = pathlib.Path(path)
        key = d.name + ('-p' + planes.replace(' ', '-') if planes else '') + ('-all' if extra else '')
        if key in done:
            continue
        before = listing(d)
        cmd = [exe, str(d), str(out / key), threads] + extra + (['planes'] + planes.split() if planes else [])
        r = subprocess.run(cmd, capture_output=True, text=True)
        v = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {'error': r.stderr[-300:]}
        v.update(key=key, path=str(d), exit=r.returncode, unchanged=before == listing(d))
        with open(summary, 'a') as f:
            f.write(json.dumps(v) + '\n')
        print(key, r.returncode, v.get('frames'), v.get('summary', v.get('error')), v['unchanged'], flush=True)
        assert v['unchanged'], 'a capture changed'


if __name__ == '__main__':
    main()
