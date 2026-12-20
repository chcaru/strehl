"""qf-review-depthwin: run batch files through arms.py one after another; when a batch ends early (the owner came
back, the watchdog), wait and run again only the jobs the ledger does not show as done (exit 0, not stopped).

    python -I supervise.py <batch> [...]
"""
import pathlib
import re
import subprocess
import sys
import time

ROOT = pathlib.Path('C:/strehl-scratch/impl/qf-review-depthwin')
LEDGER = ROOT / 'ledger.txt'


def done_tags():
    if not LEDGER.exists():
        return set()
    out = set()
    for line in LEDGER.read_text(encoding='utf-8').splitlines():
        m = re.match(r'\S+ \S+ (\S+) \S+ (stack|develop) exit 0 ', line)
        if m and 'STOPPED' not in line:
            out.add(m.group(1))
    return out


def main(batches):
    for b in batches:
        while True:
            jobs = [ln for ln in open(b, encoding='utf-8') if ln.split('#', 1)[0].strip()]
            todo = [ln for ln in jobs if ln.split()[1] not in done_tags()]
            if not todo:
                break
            rest = ROOT / 'scripts' / ('rest-' + pathlib.Path(b).name)
            rest.write_text(''.join(todo), encoding='utf-8')
            with open(ROOT / 'logs' / 'supervise.out', 'a', encoding='utf-8') as log:
                log.write('%s running %d jobs of %s\n' % (time.strftime('%H:%M:%S'), len(todo), b))
                log.flush()
                subprocess.run([sys.executable, '-I', str(ROOT / 'scripts' / 'arms.py'), str(rest)], stdout=log,
                               stderr=subprocess.STDOUT)
            time.sleep(60)


if __name__ == '__main__':
    main(sys.argv[1:])
