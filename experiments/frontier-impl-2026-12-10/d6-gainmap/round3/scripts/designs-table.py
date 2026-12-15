"""Lane d6-gainmap, round 3: one table of the four map designs on the three pictures (from roundtrip-<d>-<tag>.json
and each run's report.json): size, the ground, and the HDR side per band against today's HDR Web file.

  python designs-table.py
"""
import json
import pathlib

S = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')
NAMES = {'d0': 'offset 0, ground -24, gamma 4 (as reviewed)', 'd1': 'offset 1/64, ground -6, gamma 1',
         'd2': 'offset 1/256, ground -6, gamma 1', 'd3': 'offset 1/1024, ground -6, gamma 1'}
lines = []
for tag in ('harl', 'moth', 'scarab'):
    today = None
    for d in ('d0', 'd1', 'd2', 'd3'):
        f = S / 'results' / f'roundtrip-{d}-{tag}.json'
        if not f.exists():
            continue
        r = json.loads(f.read_text())
        rep = json.loads((S / 'web' / f'{d}-{tag}' / 'report.json').read_text())
        gm = rep['web-gm.avif']['report']
        size = gm['bytes'] / 1e6
        hdr_size = (S / 'web' / f'd1-{tag}' / 'web-hdr.avif').stat().st_size / 1e6
        b = r['gain_map_hdr_side']
        g = r['gain_map_ground']
        u = b.get('under 1 nit', {})
        m = b.get('1 to 203 nits', {})
        a = b.get('above 203 nits', {})
        today = r['today_hdr_file']
        lines.append(
            f"| {tag} | {d}: {NAMES[d]} | {size:.2f} MB ({100 * (size / hdr_size - 1):+.0f} %), map "
            f"{gm['gain_map']['map_bytes'] / 1e6:.2f} | "
            f"{u.get('dE_ITP_p50_p99', [0])[0]:.2f} / {u.get('dE_ITP_p90', 0):.2f}; "
            f"{u.get('pq12_lum_err_median_abs', 0):.1f} steps, bias {u.get('pq12_lum_err_signed_mean', 0):+.1f}, "
            f"structure {u.get('structure_lowpass_rms_over_rms', 0):.2f} | "
            f"{m.get('dE_ITP_p50_p99', [0])[0]:.2f} | {a.get('dE_ITP_p50_p99', [0])[0]:.2f} | "
            f"max code {g.get('max_pq10_code')}, {g.get('pixels_over_0.01_nits')} px over 0.01 nit |")
    if today:
        u, m, a = today.get('under 1 nit', {}), today.get('1 to 203 nits', {}), today.get('above 203 nits', {})
        tg = json.loads((S / 'results' / f'roundtrip-d1-{tag}.json').read_text())['today_ground']
        lines.append(
            f"| {tag} | today's HDR Web file | {hdr_size:.2f} MB | "
            f"{u.get('dE_ITP_p50_p99', [0])[0]:.2f} / {u.get('dE_ITP_p90', 0):.2f}; "
            f"{u.get('pq12_lum_err_median_abs', 0):.1f} steps, bias {u.get('pq12_lum_err_signed_mean', 0):+.1f}, "
            f"structure {u.get('structure_lowpass_rms_over_rms', 0):.2f} | "
            f"{m.get('dE_ITP_p50_p99', [0])[0]:.2f} | {a.get('dE_ITP_p50_p99', [0])[0]:.2f} | "
            f"max code {tg.get('max_pq10_code')} |")
head = ('| Picture | Design | Size (against today) | Under 1 nit: deltaE ITP median / p90; 12-bit PQ error median, '
        'signed mean, structure | 1 to 203 nits median | above 203 nits median | Ground |\n| --- | --- | --- | --- | '
        '--- | --- | --- |')
txt = head + '\n' + '\n'.join(lines) + '\n'
print(txt)
(S / 'results' / 'designs-table.md').write_text(txt)
