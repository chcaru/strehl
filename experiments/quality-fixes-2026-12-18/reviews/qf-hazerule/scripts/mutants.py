"""The reviewer's own broken versions of the device path, each held against the lane's test and against the reviewer's.

    python -B mutants.py [<part of a name>]        under locked.py: it uses the GPU

Works only in the reviewer's worktree; every file is put back after each version, and compared with git at the end.
"""
import os
import re
import subprocess
import sys

WT = 'C:/strehl-scratch/impl/wt/qf-review-hazerule'
os.chdir(WT)
G = 'crates/strehl-gpu/src/'
W, L, R = G + 'fold.wgsl', G + 'lib.rs', G + 'relative-evidence.rs'
M = [
    ('unbroken', W, 'fn rel_node(n: u32)', 'fn rel_node(n: u32)'),
    ('scale leaves the tail out', W, 'for (var slot = 0u; slot < REL_SLOTS; slot = slot + 1u) {\n            scale', 'for (var slot = 0u; slot < REL_LIVE; slot = slot + 1u) {\n            scale'),
    ('blend map ignored under the rule', W, 'let b = work[p.b.y + i];\n            if (b < 1.0) { o = mean', 'let b = work[p.b.y + i];\n            if (b < -1.0) { o = mean'),
    ('evidence of the other chain buffer', R, 'a: [weight, r.evidence(k), n as u32', 'a: [weight, r.evidence(k + 1), n as u32'),
    ('each half shares with itself', R, 'copy_at(1 - half, first)', 'copy_at(half, first)'),
    ('only the first half shares', R, 'for half in 0..2 {\n            let mut rec', 'for half in 0..1 {\n            let mut rec'),
    ('raised without moving the nodes', W, '    rel_rise(at, n, terms, i, had, greatest);\n    if (p.b.w != 0u) { return; }', '    if (p.b.w != 0u) { rel[at + i] = greatest; return; }\n    rel_rise(at, n, terms, i, had, greatest);'),
    ('join keeps its own greatest', W, '    rel_rise(at, n, terms, i, had, greatest);\n    let theirs', '    rel_rise(at, n, terms, i, had, had);\n    let theirs'),
    ('a plane reads its neighbour\'s sums', R, 'b: [b[0], b[1], b[2], 1 + c as u32]', 'b: [b[0], b[1], b[2], 1 + ((c + 1) % l.planes) as u32]'),
    ('the base takes the band\'s weight', L, 'rec.relative_add(l, l.coarse, nb);', 'rec.relative_add(l, l.weight, nb);'),
    ('the floor is 1 and not the gate', R, 'f: [inv_n, r.floor, start, width]', 'f: [inv_n, 1.0, start, width]'),
    ('least evidence not applied to a plane', W, 'let e = max(work[p.a.y + i], REL_LEAST);', 'let e = work[p.a.y + i];'),
    ('estimate forgets the slots', L, 'layout.acc_len.iter().sum::<u64>() + layout.relative_len()) * 4)', 'layout.acc_len.iter().sum::<u64>()) * 4)'),
    ('the join skips the last level', R, '        for (at, n) in levels {\n            if n * floats', '        for (at, n) in levels.into_iter().rev().skip(1) {\n            if n * floats'),
    ('read back replaces instead of joining', R, 'merge.put_relative_evidence(k, &held[0], join);', 'merge.put_relative_evidence(k, &held[0], join && k > 99);'),
]
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
env |= dict(CARGO_INCREMENTAL='0', CARGO_TARGET_DIR=os.environ.get('REVIEW_TARGET', 'G:/strehl-work/qf-review-hazerule/target'))
env['PATH'] += ';' + os.environ['LOCALAPPDATA'] + '/bin/NASM'
for name, p, a, b in [m for m in M if len(sys.argv) < 2 or sys.argv[1] in m[0]]:
    raw = open(p, 'rb').read()
    crlf = b'\r\n' in raw
    a, b = ((v.replace('\n', '\r\n') if crlf else v).encode() for v in (a, b))
    if raw.count(a) != 1:
        print(name, '| NOT APPLIED, found', raw.count(a), flush=True)
        continue
    open(p, 'wb').write(raw.replace(a, b))
    try:
        for test, flt in (('fold', 'relative_evidence'), ('relative-evidence-fuzz', 'the_rule')):
            t = subprocess.run('cargo test --locked --jobs 6 -p strehl-gpu --test %s %s -- --ignored --nocapture --test-threads 1' % (test, flt), env=env, capture_output=True, text=True, encoding='utf-8', errors='replace')
            o = t.stdout + t.stderr
            why = re.findall(r'panicked at [^\n]*\n([^\n]*)', o)
            print('%s | %s | exit %d | compiled %s | %s | %s' % (name, test, t.returncode, 'Compiling strehl-gpu' in o and 'could not compile' not in o,
                  (re.findall(r'test result: .*?ignored', o) or ['none'])[0], (why or re.findall(r'(places under[^\n]*)', o) or re.findall(r'(error[^\n]*)', o) or [''])[0][:170]), flush=True)
    finally:
        open(p, 'wb').write(raw)
print('worktree sources changed after the runs:', subprocess.run(['git', 'status', '--short', '--', 'crates/strehl-gpu/src'], capture_output=True, text=True).stdout.strip() or 'none')
