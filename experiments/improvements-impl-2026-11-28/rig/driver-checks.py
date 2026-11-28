"""Rig checks of the driver additions (54b03cae7): connect settings, aperture, sixteen-shot
selection refused at capture, the property dump. Leaves aperture, shot mode and lens as found.

  python driver-checks.py
"""
import json
import pathlib
import sys
import time
import uuid

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent.parent / 'outputs/shelly-power-2026-11-18'))
import bench  # noqa: E402

LOG = HERE / 'host-checks.jsonl'
out = {'check': 'driver additions 54b03cae7'}


def settled(timeout=150):
    return bench.wait(lambda s: s['editable'] and not s['busy'], timeout)


def raw_cmd(op, **p):
    s = settled()
    body = {'id': str(uuid.uuid4()), **{k: s[k] for k in ('camera_revision', 'plan_revision', 'sequence_id')},
            'command': dict(op=op, **p)}
    r = bench.client.post(bench.URL + '/api/command', json=body, timeout=10)
    return r.status_code, (r.json().get('error') if not r.ok else None)


s = settled()
ident = s.get('identity') or {}
out['connect_message'] = s.get('message')
out['capabilities'] = {k: s['capabilities'].get(k) for k in ('aperture', 'sixteen_shot')}
out['pixel_shift_options'] = s.get('pixel_shift_options')
ex = s.get('exposure') or {}
f0, shots0, pos0 = ex.get('f_number'), s.get('shots_per_plane'), s.get('position')
out['f_number_before'], out['f_number_options'] = f0, ex.get('f_number_options')

# Aperture: f/8 then back, and a value not offered.
steps = []
for f in (800, f0):
    code, err = raw_cmd('aperture', f_number=f)
    s = settled()
    steps.append({'asked': f, 'http': code, 'error': err, 'reads': (s.get('exposure') or {}).get('f_number'),
                  'message': s.get('message')})
out['aperture'] = steps
out['aperture_not_offered'] = raw_cmd('aperture', f_number=1200)

# Sixteen shots: selected, then a one-position test capture must be refused before any exposure.
code, err = raw_cmd('pixel_shift', shots=16)
s = settled()
out['sixteen_selected'] = {'http': code, 'error': err, 'shots': s.get('shots_per_plane')}
seq = s['sequence_id']
code, err = raw_cmd('capture_positions', positions=[s['position']], keep_power_on=True, kind='test')
time.sleep(3)
s = settled()
out['sixteen_capture'] = {'http': code, 'error': err, 'sequence_moved': s['sequence_id'] != seq,
                          'phase': s['phase'], 'message': s.get('message'), 'uncertain': (s.get('failure') or {})}
code, err = raw_cmd('pixel_shift', shots=shots0)
s = settled()
out['shots_restored'] = s.get('shots_per_plane')

# Property dump.
t0 = time.time()
r = bench.client.get(bench.URL + '/api/camera-properties', timeout=60)
d = r.json() if r.ok else {'error': r.text[:200]}
props = d.get('properties') or []
out['dump'] = {'http': r.status_code, 'seconds': round(time.time() - t0, 1), 'count': d.get('count'),
               'has_5007': any(p.get('code') == '0x5007' for p in props)}
r2 = bench.requests.get(bench.URL + '/api/camera-properties', timeout=10) if hasattr(bench, 'requests') else None
out['dump_without_key'] = r2.status_code if r2 is not None else None
s = settled()
out['after'] = {'f_number': (s.get('exposure') or {}).get('f_number'), 'shots': s.get('shots_per_plane'),
                'position': s.get('position'), 'position_before': pos0}
out['unix'] = time.time()
with LOG.open('a') as f:
    f.write(json.dumps(out) + '\n')
print(json.dumps(out, indent=1))
