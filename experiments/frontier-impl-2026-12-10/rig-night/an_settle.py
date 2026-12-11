"""Lane rig-day2, part 3 item a: the settle curve of one series of single 1 s RAWs every 20 s.

    python an_settle.py TAG OUT_DIR [STREHL_CLI]

For each frame: `strehl stillness powers` (the installed build's CLI) gives the cross power of the frame's two green
lattices per tile (B1, B2). B2 is summed over the tiles clear (not clipped, B1 SNR above 4) in every frame of the
series, and divided by the mean of the frames taken before the heater was released ("still"). Furnace state from
the thermostat log (every 20 s). The furnace's stop is the first idle read after the last running read. "Back" is
the first frame after the stop from which the mean of it and the next two frames stays at or above 0.98 for the
rest of the series. Writes OUT_DIR/<TAG>-curve.json and .txt.
"""
import json
import os
import pathlib
import subprocess
import sys

import numpy as np

CAPS = pathlib.Path(os.environ.get('STREHL_RIG_KEEP') or 'C:/strehl-scratch/impl/rig/caps/day2') / 'captures.json'
SCR = pathlib.Path(os.environ.get('STREHL_RIG_SCR') or 'C:/strehl-scratch/impl/rig-day2/s')
CLI = r'C:\Users\chris\AppData\Local\Programs\Strehl\strehl-cli.exe'


def main():
    tag, out = sys.argv[1], pathlib.Path(sys.argv[2])
    cli = sys.argv[3] if len(sys.argv) > 3 else CLI
    out.mkdir(parents=True, exist_ok=True)
    rows = sorted([r for r in json.loads(CAPS.read_text())['captures'] if r['tag'] == tag], key=lambda r: r['began_unix'])
    pw = []
    for r in rows:
        js = out / ('pw-%s.json' % pathlib.Path(r['folder']).name)
        if not js.exists():
            p = subprocess.run([cli, 'stillness', 'powers', r['folder'], '--json', str(js)], capture_output=True, text=True)
            if p.returncode != 0:
                print('powers failed', r['folder'], p.returncode, p.stderr[-300:])
                continue
        g = json.loads(js.read_text())[0]
        pw.append((r, g))
    sw = [json.loads(x) for x in (SCR / 'switches.jsonl').read_text().splitlines() if x.strip()]
    t0 = rows[0]['began_unix'] * 1000
    t1 = rows[-1]['began_unix'] * 1000 + 30000
    rel = [e for e in sw if e.get('event') == 'heater' and t0 <= e['unix_ms'] <= t1]
    release_ms = next((e['command_unix_ms'] for e in rel if e['to'] == 'found'), None)
    hold_ms = next((e['command_unix_ms'] for e in rel if e['to'] == 'off'), None)
    reads = [json.loads(x) for x in (SCR / 'thermostat.jsonl').read_text().splitlines() if x.strip()]
    reads = [x for x in reads if x.get('state') is not None and t0 - 60000 <= x['unix_ms'] <= t1]
    running = [x['unix_ms'] for x in reads if x['state'] == 1]
    last_run = max(running) if running else None
    stop_ms = next((x['unix_ms'] for x in reads if last_run and x['unix_ms'] > last_run and x['state'] == 0), None)
    n = min(len(g['cross']) for _, g in pw)
    tiles = [t for t in range(n) if all(not g['clipped'][t] and g['snr_b1'][t] > 4 for _, g in pw)]
    v = np.array([sum(g['cross'][t][1] for t in tiles) for _, g in pw])
    times = np.array([r['began_unix'] * 1000 for r, _ in pw])
    before = times < (release_ms or times[-1] + 1)
    v = v / v[before].mean()
    sd_before = float(v[before].std(ddof=1)) if before.sum() > 1 else None
    back = None
    if stop_ms:
        idx = [i for i in range(len(v)) if times[i] >= stop_ms]
        for j, i in enumerate(idx):
            if all(np.mean(v[k:k + 3]) >= 0.98 for k in idx[j:len(idx) - 2]) and j <= len(idx) - 3:
                back = (times[i] - stop_ms) / 1000.0
                break
    pts = [{'t_s': round((times[i] - t0) / 1000, 1), 'after_stop_s': round((times[i] - stop_ms) / 1000, 1) if stop_ms else None,
            'b2': round(float(v[i]), 4)} for i in range(len(v))]
    res = {'tag': tag, 'frames': len(v), 'tiles': len(tiles), 'release_ms': release_ms, 'hold_ms': hold_ms,
           'furnace_last_running_read_ms': last_run, 'furnace_stop_read_ms': stop_ms, 'sd_before': sd_before,
           'back_within_2pc_after_stop_s': back, 'points': pts}
    (out / ('%s-curve.json' % tag)).write_text(json.dumps(res, indent=1))
    lines = ['%s: %d frames, %d tiles; still sd %.4f; released %s, held %s; furnace stop (first idle read) %s; back within 2 %% %s s after the stop'
             % (tag, len(v), len(tiles), sd_before or 0, release_ms, hold_ms, stop_ms, back)]
    for p in pts:
        lines.append('  t %7.1f s  after stop %7s s  B2 %.3f' % (p['t_s'], p['after_stop_s'], p['b2']))
    (out / ('%s-curve.txt' % tag)).write_text('\n'.join(lines) + '\n')
    print(lines[0])


if __name__ == '__main__':
    main()
