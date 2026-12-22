"""Second delta review: three variants of the review's own, each on the crate's whole suite.

    python -I review3-variants.py COPY OUTDIR TARGETDIR

  under-a-command   the timer does not look whether a command is waiting.
  usb-not-reread    the cut after a kept standby does not count the USB devices again.
  first-exposure    a run's first exposure does not take the camera's debt and memory.
"""
import os, re, subprocess, sys
WT, OUT, TARGET = sys.argv[1:4]
W = os.path.join(WT, 'crates', 'strehl-capture', 'src', 'worker.rs')
raw = open(W, 'rb').read()
text = raw.decode('utf-8').replace('\r\n', '\n')
V = {
    'under-a-command': ("        if v.command_pending {\n            return;\n        }\n        (\n            v.manage_power\n", "        (\n            v.manage_power\n"),
    'usb-not-reread': ("        standby && rig.camera_usb_count()? == 0,", "        standby,"),
}
at = [m.start() for m in re.finditer(r"run_takes\((?:ctx\.)?s, Outlet::Camera\);", text)]
print('places where a run takes the camera:', len(at))
os.makedirs(OUT, exist_ok=True)
env = dict(os.environ, CARGO_TARGET_DIR=TARGET, CARGO_INCREMENTAL='0')
report = []
def run(name, changed):
    open(W, 'w', encoding='utf-8', newline='\n').write(changed)
    log = os.path.join(OUT, 'variant-%s.txt' % name)
    with open(log, 'w') as f:
        code = subprocess.call(['cargo', 'test', '--locked', '--jobs', '6', '-p', 'strehl-capture', '--', '--test-threads', '6'],
                               cwd=WT, stdout=f, stderr=subprocess.STDOUT, env=env)
    t = open(log, encoding='utf-8', errors='replace').read()
    res = re.findall(r'^test result: .*$', t, re.M)
    report.append('%s exit=%d compiled=%s %s' % (name, code, 'Compiling strehl-capture' in t, res[-1] if res else 'NO RESULT'))
    report.extend('    FAILED ' + x for x in sorted(set(re.findall(r'^test (\S+) \.\.\. FAILED', t, re.M))))
try:
    for name, (old, new) in V.items():
        assert text.count(old) == 1, (name, text.count(old))
        run(name, text.replace(old, new))
    changed = re.sub(r"run_takes\((?:ctx\.)?s, Outlet::Camera\);", "", text)
    run('first-exposure', changed)
finally:
    open(W, 'wb').write(raw)
open(os.path.join(OUT, 'variants.txt'), 'w').write('\n'.join(report) + '\n')
print('\n'.join(report))
