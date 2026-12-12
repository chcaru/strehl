"""Failing input first for the camera-safe tests: each behaviour is put back to what e74f4a401 did (or
disabled), the tests are run, and they must fail (exit 101) naming the expected tests; the file is then restored
from git. A control run without a mutation must pass.

    python -I mutations.py <worktree> <log folder>

Cargo runs with the lane's environment (CARGO_BUILD_JOBS=8, CARGO_INCREMENTAL=0, line-table debug info).
"""
import os
import pathlib
import re
import subprocess
import sys

tree, logs = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
logs.mkdir(parents=True, exist_ok=True)
SRC = 'crates/strehl-capture/src/'
FILTER = ['camera_safe', 'power_tests', 'after_a_cut']  # includes the shut-down tests
MUTATIONS = [
    ('m1-nothing-done-when-silent', 'worker.rs',
     '    error: &anyhow::Error,\n) {\n',
     '    error: &anyhow::Error,\n) {\n    let _ = (rig, camera, s, failed, error);\n    #[allow(unreachable_code)]\n    return;\n',
     ['a_connect_that_fails_with_managed_power_cuts_the_camera_once',
      'a_fault_after_which_the_camera_does_not_answer_cuts_its_power',
      'without_managed_power_no_plug_is_called_and_only_words_change',
      'a_cut_that_fails_says_so_and_asks_for_the_hand',
      'the_state_says_what_was_done_with_the_power']),
    ('m2-no-record', 'hold.rs',
     '        let Some((plugs, lan)) = inner.power_plugs.clone() else {',
     '        let Some((plugs, lan)) = None::<(Vec<Plug>, String)> else {',
     ['the_managed_power_record_switches_the_plugs_off_when_its_owner_dies',
      'the_start_up_sweep_switches_off_what_a_dead_host_managed']),
    ('m3-record-switches-nothing', 'hold.rs',
     '            let failed: Vec<String> = plugs\n',
     '            let failed: Vec<String> = plugs[..0]\n',
     ['the_managed_power_record_switches_the_plugs_off_when_its_owner_dies',
      'the_start_up_sweep_switches_off_what_a_dead_host_managed']),
    ('m4-start-says-nothing', 'worker.rs',
     '        if let Some(words) = holds.power_at_start() {',
     '        if let Some(words) = None::<String> {',
     ['the_start_up_sweep_switches_off_what_a_dead_host_managed']),
    ('m5-reconnect-leaves-power-off', 'worker.rs',
     '                                (before.manage_power || before.not_answering.is_some())',
     '                                false && (before.manage_power || before.not_answering.is_some())',
     ['a_connect_that_fails_with_managed_power_cuts_the_camera_once']),
    ('m6-raw-in-memory-taken-for-silence', 'worker.rs',
     '        (Failed::Connect, _) => !refused_before,',
     '        (Failed::Connect, _) => !refused_before || true,',
     ['a_raw_left_in_memory_is_not_a_silent_camera']),
    # After the rig's day-2 evidence: the clean reconnect.
    ('m7-faulted-camera-kept-when-unpowered', 'worker.rs',
     '                            .is_some_and(|rig| rig.status()["camera"]["on"] == false)',
     '                            .is_some_and(|rig| rig.status()["camera"]["on"] == false && false)',
     ['a_faulted_camera_whose_plug_reads_off_is_let_go_and_reconnects']),
    ('m8-old-bridge-not-released-after-the-cut', 'worker.rs',
     '        c.release_after_cut(BRIDGE_AFTER_CUT);\n    }\n    *camera = None;\n    update(s, |v| {\n        let error = v.failure.clone().unwrap_or_else(|| v.message.clone());\n        let kind',
     '        let _ = c;\n    }\n    *camera = None;\n    update(s, |v| {\n        let error = v.failure.clone().unwrap_or_else(|| v.message.clone());\n        let kind',
     ['the_cut_comes_before_the_old_connection_is_let_go']),
    ('m9-a-stuck-bridge-is-not-ended', 'backend.rs',
     '        if ended {\n            let _ = child.kill();\n        }\n        let _ = child.wait();',
     '        if ended {\n            return ended;\n        }\n        let _ = child.wait();',
     ['after_a_cut_the_bridge_is_waited_for_then_ended']),
]
env = dict(os.environ, CARGO_BUILD_JOBS='8', CARGO_INCREMENTAL='0', CARGO_PROFILE_DEV_DEBUG='line-tables-only',
           CARGO_PROFILE_TEST_DEBUG='line-tables-only')


def run(name):
    cmd = ['cargo', 'test', '--locked', '-p', 'strehl-capture', '--lib', '--'] + FILTER
    p = subprocess.run(cmd, cwd=tree, env=env, capture_output=True, text=True)
    out = p.stdout + p.stderr
    (logs / (name + '.log')).write_text(out + '\nexit %d\n' % p.returncode)
    failed = sorted(set(re.findall(r'^test \S+::(\w+) \.\.\. FAILED', out, re.M)))
    compiled = 'Compiling strehl-capture' in out
    panics = re.findall(r"panicked at [^\n]*\n([^\n]*)", out)
    return p.returncode, failed, compiled, panics


ok = True
code, failed, compiled, _ = run('control')
print('control: exit %d, failed %s, compiled %s' % (code, failed, compiled), flush=True)
ok &= code == 0 and not failed
for name, file, old, new, want in MUTATIONS:
    path = tree / SRC / file
    text = path.read_text(encoding='utf-8')
    assert text.count(old) == 1, (name, text.count(old))
    path.write_text(text.replace(old, new), encoding='utf-8')
    try:
        code, failed, compiled, panics = run(name)
    finally:
        subprocess.run(['git', 'checkout', '--', SRC + file], cwd=tree, check=True)
    caught = code == 101 and set(want) <= set(failed) and compiled
    ok &= caught
    print('%s: exit %d, compiled %s, failed %s, expected %s: %s' % (
        name, code, compiled, failed, want, 'CAUGHT' if caught else 'MISSED'), flush=True)
    for line in panics[:6]:
        print('    ' + line[:200], flush=True)
diff = subprocess.run(['git', 'status', '--short', '--', SRC], cwd=tree, capture_output=True, text=True).stdout
print('sources restored:', 'yes' if not diff.strip() else diff, flush=True)
code, failed, compiled, _ = run('control-after')
print('control after: exit %d, failed %s, compiled %s' % (code, failed, compiled), flush=True)
ok &= code == 0 and not failed
sys.exit(0 if ok else 1)
