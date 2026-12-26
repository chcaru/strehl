"""The library tests side by side, N times: which fail beyond the thirteen known, and why. race.py <test program> N"""
import collections, os, re, subprocess, sys
S = 'G:/strehl-work/qf-glintlines'; E = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | dict(LOCALAPPDATA=S+'/local', TEMP=S+'/tmp', TMP=S+'/tmp', STREHL_CAPTURES=S+'/none', STREHL_FOURSHOT_CAPTURES=S+'/none')
KNOWN = re.compile(r'gatefloor::|joint_pupil_bridge::|noise_pupil_bridge::'); C = collections.Counter()
for i in range(int(sys.argv[2])):
    p = subprocess.run([sys.argv[1]], cwd='C:/strehl-scratch/impl/wt/qf-glintlines/crates/strehl-cli', env=E, capture_output=True); s = (p.stdout+p.stderr).decode('utf8', 'replace'); f = re.findall(r'^test (?!result)(\S+) .*FAILED', s, re.M); new = [t for t in f if not KNOWN.search(t)]
    print(i, re.findall(r'test result.*', s)[0][:75], '| known', len(f)-len(new), 'beyond', len(new), flush=True)
    for t in new: m = re.search(re.escape(f"thread '{t}'")+r"[^\n]*panicked at [^\n]*\n([^\n]*)", s); C[t, m[1].strip()[:110] if m else '?'] += 1
for (t, m), n in C.most_common(): print(n, t, '|', m)
