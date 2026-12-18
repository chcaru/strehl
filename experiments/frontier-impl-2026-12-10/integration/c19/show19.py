"""Candidate 19: print a cross cell's result (cross19.py) in short lines.   python -I show19.py OUT.json"""
import json
import sys

r = json.load(open(sys.argv[1], encoding='utf-8'))
skip = {'seen', 'log_a', 'log_b', 'log_c', 'log_c-first', 'local_files', 'exe', 'host_load_before'}
for k, v in r.items():
    if k not in skip:
        print(f'{k}: {json.dumps(v)[:400]}')
print('host load before:', r.get('host_load_before'))
for s in r.get('seen') or []:
    lk, w = s.get('look') or {}, s.get('words') or {}
    print(f"{s['s']:6} mv={s.get('moves')} row={s['row'].get('state')}/{s['row'].get('ended')} phase={s.get('phase')} "
          f"stage={lk.get('stage')} err={lk.get('error')} cerr={lk.get('command_error')} q={lk.get('queued')} "
          f"pend={lk.get('pending')} req={s.get('requests')}")
    print(f"        caps={w.get('caps')}")
    print(f"        held={w.get('held')} standing={w.get('standing')} alerts={w.get('alerts')}")
for k in r:
    if k.startswith('log_'):
        print(f'--- {k} ({len(r[k])} lines)')
        for line in r[k][:40]:
            print('   ', line[:260])
