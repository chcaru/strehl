"""Lane step0-analysis: tables from detail.py outputs.

    python -I summary.py <detail out.json> [--spacing=<close px per scale spacing>]

Prints the registration, the tile counts, the flat controls, every reading (with, for the blur-signal plants, the
value predicted from the unplanted close-up curve times the Gaussian's power transfer, and for the post-capture
plants the ratio to the unplanted reading), and the C1-style table of S/N at fixed subject frequencies.
"""
import json
import sys

import numpy as np

sys.path.insert(0, __file__.rsplit('\\', 1)[0].rsplit('/', 1)[0])
import detail as D  # noqa: E402

r = json.loads(open(sys.argv[1]).read())
spacing = None
for a in sys.argv[2:]:
    if a.startswith('--spacing='):
        spacing = float(a.split('=', 1)[1])
reg = r['registration']
print('##', r['label'])
print('registration: m %.4f (fit s.e. %.4f; SIFT alone %.4f, %d inliers), rotation %.3f deg, %d of %d patches, residual '
      'rms %.2f px p90 %.2f px' % (reg['m'], reg['m_se'], 1 / reg['sift_scale'], reg['sift_inliers'],
                                   reg['rotation_deg'], reg['patches'], reg['patches_tried'], reg['residual_rms_px'],
                                   reg['residual_p90_px']))
print('tile pairs: %d (close %d px, wide %d px); rejected %s' % (r['pairs'], r['tile_close'], r['tile_wide'],
                                                                r['rejected']))
for side in ('flat_close', 'flat_wide'):
    for k, v in (r.get(side) or {}).items():
        if v:
            print('%s %s: %d tiles, S/N above 0.3 of its Nyquist median %.3f max %.3f' % (
                side, k, v['tiles'], v['median_snr_above_0p3_nyquist'], v['max_snr_above_0p3_nyquist']))
base = r['readings'].get('none')
print('| Reading | f10 close-up (cycles/close px) | f10 wide | ratio [5 %, 95 %] | expected |')
print('| --- | --- | --- | --- | --- |')
for k, v in r['readings'].items():
    exp = ''
    if base and k.startswith('blur-signal:'):
        sig = float(k.split(':')[1])
        g2 = np.exp(-4 * np.pi ** 2 * sig ** 2 * D.MID ** 2)
        snr = np.array(base['snr_close']) * g2
        fc, _ = D.crossing(snr, 0.5)
        exp = 'predicted f10 %.4f, ratio %.3f' % (fc, fc / base['f10_wide'])
    elif base and k.split(':')[0] in ('post-blur', 'sharpen', 'level'):
        exp = 'unchanged: %.3f of none' % (v['ratio'] / base['ratio'])
    elif k.startswith('lanczos'):
        exp = 'about 1.0 or less, under 1.4'
    elif k.startswith('noise'):
        exp = 'lower than none'
    print('| %s | %.4f (%s) [%.4f, %.4f] | %.4f (%s) | %.3f [%.3f, %.3f] | %s |' % (
        k, v['f10_close'], v['close_status'], *v['f10_close_p05_p95'], v['f10_wide'], v['wide_status'], v['ratio'],
        v['ratio_p05'], v['ratio_p95'], exp))
if base:
    print('halves shift (corrected): close median %.3f px p90 %.3f; wide median %.3f px' % (
        base['shift_close_abs_median'], base['shift_close_abs_p90'], base['shift_wide_abs_median']))
    m = reg['m']
    print('S/N power at fixed subject frequency (unplanted):')
    print('| cycles/close px | cycles/wide px | %s close-up | wide |' % ('cycles per scale spacing |' if spacing else ''))
    print('| --- | --- | %s--- | --- |' % ('--- | ' if spacing else ''))
    for j, f in enumerate(D.MID):
        if j % 2:
            continue
        sc = base['snr_close'][j]
        sw = base['snr_wide'][j] if f < 0.5 / m else None
        print('| %.4f | %.3f | %s%.1f | %s |' % (f, f * m, ('%.1f | ' % (f * spacing)) if spacing else '', sc,
                                                  '%.1f' % sw if sw is not None else 'beyond its pixels'))
