"""watch3.py <seconds> <program's path> <out>: which connections, child programs and open files has every process of that program (looking only)?"""
import json, os, sys, time, psutil
end, exe, seen = time.time() + float(sys.argv[1]), os.path.normcase(os.path.abspath(sys.argv[2])), {'pids': set(), 'net': set(), 'children': set(), 'files': set(), 'env': set()}
while time.time() < end and not os.path.exists(sys.argv[3] + '.stop'):
    for p in psutil.process_iter(['pid', 'exe']):
        try:
            if os.path.normcase(p.info['exe'] or '') != exe: continue
            seen['pids'].add(p.pid); seen['net'] |= {(c.type.name, str(c.laddr), str(c.raddr), c.status) for c in p.net_connections()}
            seen['children'] |= {c.name() + ' ' + ' '.join(c.cmdline()[1:3]) for c in p.children(True)}
            seen['files'] |= {f.path for f in p.open_files()}
            v = p.environ(); seen['env'].add(tuple((k, v.get(k)) for k in ('LOCALAPPDATA', 'APPDATA', 'TEMP', 'TMP', 'STREHL_CACHE_DIR')))
        except (psutil.Error, OSError): pass
    time.sleep(.25)
S = 'g:\\strehl-work\\tb-review-history-on'
W = lambda f: os.path.normcase(f).startswith((S, 'c:\\windows', 'c:\\program files', 'c:\\programdata\\nvidia', 'c:\\programdata\\microsoft'))
json.dump({'desktops': len(seen['pids']), 'net': sorted(map(str, seen['net'])), 'children': sorted(seen['children']), 'files outside': sorted(f for f in seen['files'] if not W(f)), 'files in scratch': len([f for f in seen['files'] if os.path.normcase(f).startswith(S)]), 'env': sorted(map(str, seen['env']))}, open(sys.argv[3], 'w'), indent=1)
