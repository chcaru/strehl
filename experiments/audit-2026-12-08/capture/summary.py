"""One loss table per subject from the analyse.py outputs: fraction of signal power the capture keeps,
by factor and band (medians over in-focus subject tiles unless stated).

  python summary.py results/<label>.json [...]
"""
import json
import sys

for path in sys.argv[1:]:
    r = json.load(open(path))
    print('##', r['label'], '| f/%g | stack step %g units | measured every %g | subject tiles %d' % (
        r['fnumber'], r.get('stack_step_units', r['step_units']), r['step_units'], r['subject_tiles']))
    rows = []
    rows.append(('through-focus FWHM, units', [r['through_focus_fwhm_units'][b]['p50'] for b in ('B1', 'B2', 'B3')]))
    rows.append(('focus sampling, worst case (DERIVED)', [r['focus_sampling'][b]['kept_worst_case_DERIVED']['p50'] for b in ('B1', 'B2', 'B3')]))
    pm = r['placement_measured_signal_over_fit_by_worst_offset']
    counts = {}
    kept = []
    for b in ('B1', 'B2', 'B3'):
        bins = {k: v for k, v in pm[b].items() if v}
        ref = bins.get('0.00-0.10 px')
        num = den = 0
        for k, (ratio, n) in bins.items():
            if k.startswith('0.35'):
                continue       # few groups, noisy; listed separately
            num += ratio * n
            den += n
        kept.append(round(num / den / ref[0], 3) if ref and den else None)
    rows.append(('member placement, stack average vs groups under 0.1 px (MEASURED)', kept))
    rows.append(('member placement, 0.20-0.35 px groups vs under 0.1 px (MEASURED)',
                 [round(pm[b]['0.20-0.35 px'][0] / pm[b]['0.00-0.10 px'][0], 3) if pm[b].get('0.20-0.35 px') and pm[b].get('0.00-0.10 px') else None for b in ('B1', 'B2', 'B3')]))
    rows.append(('noise, one group: S/(S+N) (MEASURED)', [r['noise'][b]['wiener_kept_one_group']['p50'] for b in ('B1', 'B2', 'B3')]))
    rows.append(('noise, groups within W/2 averaged (DERIVED)', [r['noise'][b]['wiener_kept_n_groups_DERIVED']['p50'] for b in ('B1', 'B2', 'B3')]))
    rows.append(('SNR one group (S/N power)', [r['noise'][b]['snr_one_group']['p50'] for b in ('B1', 'B2', 'B3')]))
    for t, v in r.get('tiers', {}).items():
        rows.append(('short tier %s over base, same plane (MEASURED)' % t, ['%s+-%s' % tuple(v['short_over_base_signal'][b]) for b in ('B1', 'B2', 'B3')]))
    rows.append(('vertical/horizontal detail, ratio of sums', [round(r['direction_v_over_h_ratio_of_sums'][b], 3) for b in ('B1', 'B2', 'B3')]))
    for name, vals in rows:
        print('| %s | %s |' % (name, ' | '.join(str(v) for v in vals)))
    p = r['placement']
    for k, v in p.items():
        print('placement %s: groups %d, member rms y %.3f x %.3f px, worst member p50/p90/max %s, field rms y/x %.3f/%.3f, >0.5 px groups %d' % (
            k, v['groups'], v['member_about_group_mean_rms_px_y'], v['member_about_group_mean_rms_px_x'], v['worst_member_offset_px_p50_p90_max'],
            v['regional_field_rms_px_y_x'][0], v['regional_field_rms_px_y_x'][1], v['groups_with_a_member_residual_over_half_px']))
    e = r['exposure']
    print('exposure: tile mean %s DN (%.2f stops under clip), tile peak %s DN (%.2f stops); clipped: %.2f of lit tiles at some plane, %.4f%% of lit samples per plane' % (
        e['tile_mean_DN']['p50'], e['stops_below_clip_of_tile_mean']['p50'], e['tile_peak_DN']['p50'], e['stops_below_clip_of_tile_peak']['p50'],
        r['clipping']['tiles_with_a_clipped_sample_any_plane_fraction_of_lit_half'], 100 * r['clipping']['clipped_sample_fraction_lit_half_median_over_planes']))
    pr = r['profile']
    print('signal/auto by ring:', ' '.join('%.2f:%.2f' % (lo, v) for lo, v in zip(pr['ring_lo'], pr['signal_over_auto_of_sums'])))
    print()
