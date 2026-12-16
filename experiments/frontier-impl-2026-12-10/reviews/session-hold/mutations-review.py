"""Review of lane session-hold: three more mutations, beyond the lane's fourteen, to find what no test
covers. Each is written, the host's whole library suite is run ("Compiling" seen), and the file is
restored byte for byte. Run from the worktree root.

usage: python -I mutations-review.py   (one JSON line each: which tests failed, if any)
"""
import json, os, re, subprocess

MUTATIONS = [
    ('a hold marked during the stack is kept', 'src/hold.rs',
     '                        && !inner.marked.contains(&a.entry.name)\n', ''),
    ('retakes that were stopped keep the holds', 'src/worker.rs',
     '    // Lane session-hold: retakes that completed keep the holds, as a stack.\n'
     '    if let Some(h) = &holds\n'
     '        && let Err(e) = h.end_complete(&mut log, matches!(result, Ok(true)))',
     '    // Lane session-hold: retakes that completed keep the holds, as a stack.\n'
     '    if let Some(h) = &holds\n'
     '        && let Err(e) = h.end_complete(&mut log, result.is_ok())'),
    ('a capture that faults after its end keeps its holds', 'src/worker.rs',
     '            // saved) keeps nothing for the next Start.\n'
     '            if let Some(h) = &holds {\n'
     '                h.give_back_kept();\n'
     '            }\n',
     '            // saved) keeps nothing for the next Start.\n'),
]


def main():
    env = dict(os.environ, CARGO_BUILD_JOBS='8', CARGO_INCREMENTAL='0',
               CARGO_PROFILE_DEV_DEBUG='line-tables-only', CARGO_PROFILE_TEST_DEBUG='line-tables-only')
    for label, file, old, new in MUTATIONS:
        path = os.path.join('crates', 'strehl-capture', file)
        text = open(path, encoding='utf-8', newline='').read()
        nl = '\r\n' if '\r\n' in text else '\n'
        o, n = old.replace('\n', nl), new.replace('\n', nl)
        if text.count(o) != 1:
            print(json.dumps(dict(mutation=label, error='pattern not found once', count=text.count(o))), flush=True)
            continue
        open(path, 'w', encoding='utf-8', newline='').write(text.replace(o, n))
        try:
            p = subprocess.run(['cargo', 'test', '--locked', '-p', 'strehl-capture', '--lib'],
                               capture_output=True, text=True, env=env)
        finally:
            open(path, 'w', encoding='utf-8', newline='').write(text)
        out = p.stdout + p.stderr
        failed = re.findall(r'^    (\S+)$', out.split('failures:')[-1], re.M) if 'failures:' in out else []
        print(json.dumps(dict(mutation=label, exit=p.returncode, rebuilt='Compiling strehl-capture' in out,
                              compile_error='error[' in out, failed=failed,
                              result=[l for l in out.splitlines() if l.startswith('test result')][:1])), flush=True)


if __name__ == '__main__':
    main()
