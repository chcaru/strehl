"""Complete captures.json of the day session with the fields the brief asks for: identifier, what it is
for, shutter, ISO, aperture, planes, step, focus range, start time, heater and lamp state, frames on disk
and stored size. Heater state comes from the session's switch times (HEATER below, from the driver's log).

    python annotate.py C:/strehl-scratch/impl/rig/caps/captures.json
"""
import json
import pathlib
import sys
import time

FOR = [('roomlight', 'room light with the lamp off (the brief: lamp-off frame at the longest shutter)'),
       ('lit-ref', 'the lit level at the room-light frame settings'),
       ('lamp-', 'C5 step 1: lamp steadiness series (20 single RAWs of the defocused field)'),
       ('B', 'C1 acceptance: the equal-time product pair (today 1 s against C1 3.2 s)'),
       ('C-hold', 'C3 / C8 step 6: stillness probes, heater held off against running'),
       ('D-', 'P4: a fresh f/8 2 s product stack between the marks'),
       ('E-', 'P6: flats for the filled blue rows')]


def heater_at(t, switches):
    mode = switches[0][1]
    for ts, m in switches:
        if t >= ts:
            mode = m
    return mode


def main():
    p = pathlib.Path(sys.argv[1])
    j = json.loads(p.read_text())
    sw = json.loads((p.parent / 'heater-switches.json').read_text())  # [[unix, 'Heat'|'Off'], ...] in order
    for r in j['captures']:
        folder = pathlib.Path(r['folder'])
        r['id'] = folder.name
        r['for'] = next((w for k, w in FOR if r['tag'].startswith(k)), r.get('what'))
        frames = sorted(folder.glob('frame-*.straw'))
        r['frames_on_disk'] = len(frames)
        r['stored_gb'] = round(sum(f.stat().st_size for f in folder.rglob('*') if f.is_file()) / 1e9, 3)
        pos = r.get('positions')
        if isinstance(pos, list) and len(pos) == 3 and r.get('step') and pos[2] == r['step']:
            lo, hi, st = pos
            r['planes'] = len(range(lo, hi + 1, st))
            r['focus_range'] = [lo, hi]
        elif isinstance(pos, list) and pos:
            r['planes'] = len(pos)
            r['focus_range'] = [min(pos), max(pos)]
            r.setdefault('step', None)
        r['start_local'] = time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(r['began_unix'])) if r.get('began_unix') else None
        if r.get('began_unix'):
            r['heater_mode'] = heater_at(r['began_unix'], sw)
        st = r.get('state') or {}
        r['lamp'] = {'requested_on': r.get('lamp_on_requested', True), 'plug_on_at_end': st.get('light_on'),
                     'plug_w_at_end': st.get('light_w')}
        if r.get('began_unix') and r['lamp']['requested_on']:
            on = [t for t in sw_lamp if t <= r['began_unix'] + 2]
            r['lamp']['on_since_local'] = time.strftime('%H:%M:%S', time.localtime(on[-1])) if on else None
    p.write_text(json.dumps(j, indent=1))
    print(len(j['captures']), 'rows')


sw_lamp = []
if __name__ == '__main__':
    lamp_file = pathlib.Path(sys.argv[1]).parent / 'lamp-on.json'
    sw_lamp = json.loads(lamp_file.read_text()) if lamp_file.exists() else []
    main()
