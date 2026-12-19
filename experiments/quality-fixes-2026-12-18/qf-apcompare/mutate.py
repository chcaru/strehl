"""Lane qf-apcompare, control 3: each rule disabled alone must fail its test. Applies one wrong edit, runs the
named tests through the lane's test script, records the exit code and the failing test names, and writes the file
back byte for byte (checked by SHA-256) before the next.

    python -I mutate.py OUT.txt [M1 M2 ...]
"""
import hashlib
import pathlib
import re
import subprocess
import sys

WT = pathlib.Path(r'C:\strehl-scratch\impl\wt\qf-apcompare')
TEST = r'C:\strehl-scratch\impl\qf-apcompare\test.ps1'
CLI = 'crates/strehl-cli/src/aperture-check-cmd.rs'
UI = 'crates/strehl-ui/src/capture-measure.rs'

MUTANTS = {
    # The old choice: the widest aperture within the error of the best, the reference too.
    'M1': (CLI, """    let tied = tied_with_best(reference, compared);
    if tied.contains(&reference) {
        return reference;
    }
    tied.into_iter().min().unwrap_or(reference)""", """    let tied = tied_with_best(reference, compared);
    tied.into_iter().min().unwrap_or(reference)""", 'cli', 'aperture_check_cmd'),
    # The old words: "finest detail" from a fixed 10 %, whatever the error.
    'M2': (CLI, """        let words = if !tied && x > 1.0 {""", """        let words = if x >= 1.0 + TIE_SHARE {""", 'cli', 'aperture_check_cmd'),
    # No frames' error.
    'M3': (CLI, """            (c.fine_error_frames, c.fine_leave_one_out) =
                frame_error(fit, &ref_fit, &arm_out, &ref_out, idx);""",
           """            (c.fine_error_frames, c.fine_leave_one_out) =
                frame_error(fit, &ref_fit, &arm_out, &ref_out, idx);
            c.fine_error_frames = 0.0;""", 'cli', 'aperture_check_cmd'),
    # The width grid's old top.
    'M4': (CLI, """        S_MAX.max((hi - lo) / 3.0)""", """        S_MAX""", 'cli', 'aperture_check_cmd'),
    # The old arms: nine, 0.6 sharp depths apart.
    'M5': (UI, """pub(crate) const ARM_POSITIONS: usize = 17;""", """pub(crate) const ARM_POSITIONS: usize = 9;""", 'ui',
           'arms'),
    'M6': (UI, """    (ARM_SPACING_DEPTHS * width).max(4.0)""", """    (0.6 * width).max(4.0)""", 'ui', 'arms'),
    # The planned sharp depth instead of the measured one.
    'M7': (UI, """        .and_then(|v| v["step"]["width"].as_f64())
        .filter(|w| w.is_finite() && *w > 0.0)
        .unwrap_or(planned)""", """        .and_then(|_| None::<f64>)
        .unwrap_or(planned)""", 'ui', 'arms'),
    # The summary not restated.
    'M8': (UI, """    if from != to
        && let Some(measured) = survey["summary"].as_str()""", """    if from != to
        && false
        && let Some(measured) = survey["summary"].as_str()""", 'ui', 'restatement'),
    # The readout's sharp depth not named as restated.
    'M9': (UI, """                (Some(from), Some(to), Some(measured)) if from != to => format!(""",
           """                (Some(from), Some(to), Some(measured)) if from != to && false => format!(""", 'ui',
           'restatement'),
}


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    out = pathlib.Path(sys.argv[1])
    names = sys.argv[2:] or list(MUTANTS)
    lines = []
    for name in names:
        rel, old, new, crate, filt = MUTANTS[name]
        path = WT / rel
        original = path.read_bytes()
        before = sha(path)
        text = original.decode('utf-8')
        crlf = '\r\n' in text
        o, n = (old.replace('\n', '\r\n'), new.replace('\n', '\r\n')) if crlf else (old, new)
        assert text.count(o) == 1, (name, text.count(o))
        path.write_bytes(text.replace(o, n).encode('utf-8'))
        try:
            tag = 'mut-%s' % name
            what = '%s-filter:%s' % (crate, filt)
            p = subprocess.run(['pwsh', '-NoProfile', '-File', TEST, '-Tag', tag, '-What', what],
                               capture_output=True, text=True)
            log = pathlib.Path(r'C:\strehl-scratch\impl\qf-apcompare\logs\%s.log' % tag).read_text(
                encoding='utf-8', errors='replace')
            failed = re.findall(r'^test (\S+) \.\.\. FAILED', log, re.M)
            compiled = bool(re.search(r'Compiling strehl-(cli|ui)', log))
            result = re.findall(r'^test result: .*$', log, re.M)
            lines.append('%s %s exit %d compiled %s failed %s %s' % (name, rel, p.returncode, compiled, failed,
                                                                    result[-1:] if result else ''))
        finally:
            path.write_bytes(original)
            assert sha(path) == before
        print(lines[-1], flush=True)
    out.write_text('\n'.join(lines) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
