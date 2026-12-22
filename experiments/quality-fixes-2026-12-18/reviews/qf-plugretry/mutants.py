"""Review of qf-plugretry, item (h): do the tests fail for the right reason? Two mutants of the lane's
power.rs, run in a scratch copy of the lane (never the lane's own tree), sources restored byte for byte.

    python -I mutants.py SCRATCH_CHECKOUT OUTDIR

'cache-address': a set keeps the address verified on its first try and skips the identity check on
later tries (what "no address cache" forbids). 'retry-everything': every error counts as unanswered, so
a refusal, a mismatch or a protection fault is tried again. Each runs the lane's tests (filter 'retry')
and the review's power tests that are not timings.
"""
import hashlib
import os
import subprocess
import sys

WT = sys.argv[1]
OUT = sys.argv[2]
POWER = os.path.join(WT, 'crates', 'strehl-capture', 'src', 'power.rs')

MUTANTS = {
    'cache-address': [
        ("        let mut sent_once = false;\n",
         "        let mut sent_once = false;\n        let mut cached: Option<Ipv4Addr> = None;\n"),
        ("                let ip = self.address(device)?;\n                let before = self.reading(ip)?;\n",
         "                let ip = match cached { Some(ip) => ip, None => { let ip = self.address(device)?; "
         "cached = Some(ip); ip } };\n                let before = self.reading(ip)?;\n"),
    ],
    'retry-everything': [
        ("pub(crate) fn unanswered(e: &anyhow::Error) -> bool {\n",
         "pub(crate) fn unanswered(e: &anyhow::Error) -> bool {\n    if e.chain().count() < usize::MAX { return true; }\n"),
    ],
}
FILTERS = ['retry', 'review_a_device', 'review_a_name', 'review_a_protection', 'review_a_refusal',
           'review_a_switch', 'review_dropping']


def digest(path):
    return hashlib.sha256(open(path, 'rb').read()).hexdigest()


def main():
    os.makedirs(OUT, exist_ok=True)
    before = digest(POWER)
    saved = open(POWER, 'rb').read()
    report = []
    env = dict(os.environ, CARGO_TARGET_DIR=r'C:\strehl-scratch\impl\wt\qf-plugretry\target', CARGO_INCREMENTAL='0')
    try:
        for name, edits in MUTANTS.items():
            text = saved.decode('utf-8')
            crlf = '\r\n' in text
            for old, new in edits:
                if crlf:
                    old, new = old.replace('\n', '\r\n'), new.replace('\n', '\r\n')
                assert text.count(old) == 1, (name, old, text.count(old))
                text = text.replace(old, new)
            open(POWER, 'wb').write(text.encode('utf-8'))
            log = os.path.join(OUT, 'mutant-%s.txt' % name)
            with open(log, 'w') as f:
                code = subprocess.call(['cargo', 'test', '--locked', '--jobs', '6', '-p', 'strehl-capture', '--lib',
                                        '--', '--test-threads', '6'] + FILTERS,
                                       cwd=WT, stdout=f, stderr=subprocess.STDOUT, env=env)
            lines = open(log, encoding='utf-8', errors='replace').read().splitlines()
            failed = sorted(l.split()[1] for l in lines if l.startswith('test ') and l.endswith('FAILED'))
            compiled = any('Compiling strehl-capture' in l for l in lines)
            result = [l for l in lines if l.startswith('test result:')]
            report.append('%s exit=%d compiled=%s %s' % (name, code, compiled, result[-1] if result else ''))
            report += ['  FAILED ' + t for t in failed]
            open(POWER, 'wb').write(saved)
    finally:
        open(POWER, 'wb').write(saved)
    report.append('restored byte for byte: %s' % (digest(POWER) == before))
    open(os.path.join(OUT, 'mutants.txt'), 'w').write('\n'.join(report) + '\n')
    print('\n'.join(report))


if __name__ == '__main__':
    main()
