import json, pathlib, sys, time
sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench
s = bench.state()
out = {'local': time.strftime('%Y-%m-%d %H:%M:%S'), 'plan': s['plan'], 'roi': s['roi'],
       'error_correction': s['error_correction'], 'retakes_max': s['retakes']['max'],
       'manage_stack': s['power']['manage_stack'], 'start_set': s['start_set'], 'end_set': s['end_set'],
       'shots_per_plane': s['shots_per_plane'], 'phase': s['phase'], 'connected': s['connected'],
       'camera_on': (s['power']['camera'] or {}).get('on'), 'light_on': (s['power']['light'] or {}).get('on')}
p = pathlib.Path(__file__).resolve().parent / 'found.json'
assert not p.exists()
p.write_text(json.dumps(out, indent=1) + '\n', encoding='utf8')
print({k: v for k, v in out.items() if k != 'plan'}, 'subject' , bool(out['plan'].get('subject')), 'step', out['plan']['step'])
