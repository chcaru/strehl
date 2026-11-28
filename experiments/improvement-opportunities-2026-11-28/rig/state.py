"""Print the capture host's state (read-only)."""
import json
import sys

sys.path.insert(0, 'C:/dev/blog/death-of-software/projects/strehl/outputs/shelly-power-2026-11-18')
import bench  # noqa: E402

s = bench.state()
if len(sys.argv) > 1 and sys.argv[1] == 'full':
    print(json.dumps(s, indent=1)[:20000])
else:
    keep = ('phase', 'busy', 'connected', 'editable', 'failure', 'message', 'position', 'shots_per_plane',
            'error_correction', 'camera_model', 'usb_speed_mbps', 'sequence_id', 'lens_travel', 'roi')
    print(json.dumps({k: s.get(k) for k in keep}, indent=1))
    print('power', json.dumps(s.get('power')))
    ex = s.get('exposure') or {}
    print('exposure', {k: ex.get(k) for k in ('iso', 'shutter', 'f_number')})
    print('plan', json.dumps(s.get('plan'))[:1500])
    print('keys', sorted(s.keys()))
