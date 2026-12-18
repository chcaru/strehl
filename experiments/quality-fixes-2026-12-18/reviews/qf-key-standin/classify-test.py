"""classify() against command lines as the product and its scripts start Strehl (review
qf-review-key). python classify_test.py SCRIPT"""
import importlib.util
import os
import sys

os.environ['LOCALAPPDATA'] = r'C:\strehl-scratch\impl\qf-review-key\pc'
spec = importlib.util.spec_from_file_location('renew', sys.argv[1])
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
exe = r'"C:\Users\someone\AppData\Local\Programs\Strehl\Strehl.exe"'
default = r'C:\strehl-scratch\impl\qf-review-key\pc\Strehl\capture.json'
cases = [
    ('desktop', exe + ' --capture', 'Desktop shortcut (install-native.ps1:91)'),
    ('desktop', exe, 'no arguments'),
    ('receiver', exe + r' --capture-receiver --config "C:\x\receiver.json" --capture-settings "%s"'
     % default, 'receiver as the desktop starts it (capture-client.rs:1443-1447)'),
    ('receiver', exe + r' --capture-receiver --config "C:\x\receiver.json"',
     'receiver as the log-on script starts it (install-native.ps1:51)'),
    ('hold-watchdog', exe + r' --hold-watchdog C:\x\holds', 'hold watchdog (hold.rs:1653-1655)'),
    ('helper', exe + r' --engine-worker stack --x', 'engine worker (engine.rs:11)'),
    ('helper', exe + r' --mcp --session C:\x\s.json', 'MCP helper (agent-mcp.rs:15)'),
    ('desktop', exe + r' --control --session C:\x\s.json', 'control client (agent-control.rs:60)'),
    ('desktop', exe + ' --capture --capture-settings "%s"' % default, 'default path, quoted'),
    ('desktop', exe + ' --capture --capture-settings %s' % default.upper(), 'default path, upper case'),
    ('desktop', exe + ' --capture --capture-settings ' + default.replace('\\', '/'),
     'default path, forward slashes'),
    ('desktop', exe + r' --capture --capture-settings C:\strehl-scratch\impl\qf-review-key\pc\x\..\Strehl\capture.json',
     'default path with ..'),
    ('desktop', exe + ' --capture --capture-settings capture.json', 'relative path'),
    ('test-desktop', exe + r' --capture --capture-settings "C:\strehl-scratch\impl\lane\capture.json"',
     'scratch settings (strehl-control.py:108-109 resolves to absolute)'),
    ('test-desktop', exe + r' --headless --capture-settings C:/strehl-scratch/x/capture.json',
     'scratch settings, forward slashes'),
]
bad = 0
for want, cmd, why in cases:
    got = m.classify(cmd)
    flag = 'ok' if got == want else 'WRONG'
    bad += got != want
    print('%-5s want %-13s got %-13s %s' % (flag, want, got, why))
print('wrong: %d of %d' % (bad, len(cases)))
