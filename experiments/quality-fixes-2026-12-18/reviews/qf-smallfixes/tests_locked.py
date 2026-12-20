"""Review qf-smallfixes: the lane's new strehl-cli and strehl-ui tests on head, under the lock (one turn), and
the read-ahead tests (Q45) run 20 times over.

    python -I tests_locked.py

Uses the test binaries built by build-tests.ps1 (the newest strehl_cli-*.exe and strehl_ui-*.exe in the lane's
target). Exit codes are recorded before any filtering. --test-threads 6.
"""
import pathlib
import subprocess
import sys
import time

import run as myrun

DEPS = pathlib.Path(r'C:\strehl-scratch\impl\wt\qf-smallfixes\target\debug\deps')
OUT = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-smallfixes\t4-locked.log')
CLI = ['highlight_fusion::tests::the_auto_count_reads_every_member',
       'highlight_fusion::tests::the_highlights_line_names',
       'highlight_fusion::tests::still_clipped_planes',
       'align_cmd::tests::align_makes',
       'depth_guide::tests',
       'optical_restore::tests::a_spectrum_without_roll_off',
       'optical_restore::tests::a_failed_channel_cannot_lift',
       'decode_ahead::tests']
UI = ['a_queued_restack_carries', 'the_optical_restoration_report', 'the_restoration_row_looks',
      'the_record_keeps_which', 'run_record']


def newest(prefix):
    return max((p for p in DEPS.glob(prefix + '-*.exe')), key=lambda p: p.stat().st_mtime)


def run(exe, filt, log):
    r = subprocess.run([str(exe), filt, '--test-threads', '6'], capture_output=True, text=True, cwd=str(
        pathlib.Path(r'C:\strehl-scratch\impl\wt\qf-review-smallfixes') / ('crates/strehl-cli' if 'cli' in exe.name
                                                                            else 'crates/strehl-ui')))
    code = r.returncode
    summary = [l for l in r.stdout.splitlines() if l.startswith('test result') or ' ... ' in l]
    log.write('%s %s exit %d\n  %s\n' % (exe.name, filt, code, '\n  '.join(summary)))
    log.flush()
    return code


def main():
    cli, ui = newest('strehl_cli'), newest('strehl_ui')
    ticket = myrun.acquire('tests')
    t0 = time.time()
    try:
        with open(OUT, 'w', encoding='utf-8') as log:
            log.write('cli %s %s\nui %s %s\n' % (cli, time.ctime(cli.stat().st_mtime), ui, time.ctime(
                ui.stat().st_mtime)))
            for f in CLI:
                run(cli, f, log)
            for f in UI:
                run(ui, f, log)
            fails = 0
            for i in range(20):
                if time.time() - t0 > 13 * 60:
                    log.write('repeat stopped at %d: the lock turn is near 15 minutes\n' % i)
                    break
                fails += run(cli, 'decode_ahead::tests', log) != 0
            log.write('decode_ahead repeats failed: %d\n' % fails)
    finally:
        myrun.release(ticket)
        myrun.note('tests turn done in %.0f s' % (time.time() - t0))


if __name__ == '__main__':
    sys.exit(main())
