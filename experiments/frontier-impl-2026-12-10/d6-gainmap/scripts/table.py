"""Compact table of proto.py's sizes and checks for each tag (results/<tag>-table.txt)."""
import json
import pathlib
import sys

S = pathlib.Path('C:/strehl-scratch/impl/d6-gainmap')


def f(v, n=2):
    return '-' if v is None else (f'{v:.{n}f}' if isinstance(v, float) else str(v))


for tag in sys.argv[1:]:
    o = S / 'dev' / tag / 'out'
    sizes = json.loads((o / 'sizes.json').read_text())
    chk = json.loads((o / 'check.json').read_text())
    lines = [f'{tag}: share of pixels where HDR > SDR by 1 %: {chk["share_hdr_brighter_than_sdr_1pct"]:.3f}',
             'file | KB | wall s | SDR side: mean/max abs codes, light ratio, dE p99 | HDR side: PQ10 rms all, '
             'rms where lum > 1 nit, rms above white, light above white, brightest 0.1 % | headroom']
    for name, s in sizes.items():
        c = chk.get(name, {})
        sd = c.get('libavif_tonemap_h0_vs_sdr_rendition') or c.get('sdr_primary_vs_rendition') or {}
        hd = (c.get('libavif_tonemap_full_vs_hdr_rendition') or c.get('libultrahdr_pq_vs_hdr_rendition')
              or c.get('decode_vs_hdr_rendition') or {})
        lines.append(' | '.join([
            name, f(s['bytes'] / 1024, 0), f(s['wall_s']),
            f"{f(sd.get('mean_abs_codes'))}/{f(sd.get('max_abs_codes'), 0)}, {f(sd.get('light_ratio'), 3)}, "
            f"{f(sd.get('deltaE_ok_x100_p99_lit'))}" if sd else '-',
            f"{f(hd.get('pq10_rms_all'))}, {f(hd.get('pq10_rms_lum_gt_1nit'))}, {f(hd.get('pq10_rms_above_white'))}, {f(hd.get('lum_ratio_above_white'), 3)}, "
            f"{f(hd.get('lum_ratio_brightest_0.1pct'), 3)}" if hd else '-',
            f(c.get('libavif_alternate_headroom'), 3)]))
        b7 = c.get('libultrahdr_pq_read_as_rec2020_vs_hdr_rendition')
        if b7:
            lines.append(f'  (same JPEG decode read as Rec.2020: rms {f(b7["pq10_rms_all"])}, above white '
                         f'{f(b7.get("pq10_rms_above_white"))})')
    txt = '\n'.join(lines)
    print(txt + '\n')
    (S / 'results' / f'{tag}-table.txt').write_text(txt + '\n')
