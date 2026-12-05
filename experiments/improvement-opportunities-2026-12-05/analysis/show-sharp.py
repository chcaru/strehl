"""Print aperture-sharpness-stack.py's JSON compactly.  python show-sharp.py <json>"""
import json
import sys

o = json.load(open(sys.argv[1]))
print('r2 >', o['r2_min'], 'share >', o['share_min'], '| wide open', o['wide_open'], 'selected', o['selected_tiles'], 'body', o['body_tiles'])
for k, v in o['arms'].items():
    print(k, 'f/%g' % v['f_number'], 'tiles', v['tiles'], 'level', v['level_ratio'].get('median'))
    print('   sums  ', v['amplitude_ratio_by_ring_sums'], '+-', v['amplitude_ratio_error'])
    print('   median', v['amplitude_ratio_by_ring_median_of_tiles'])
    print('   diffr ', v['diffraction_only_ratio_by_ring'])
    print('   shift', v['best_focus_shift_units'], 'width ratio', v['width_ratio'], 'fwhm', v['fwhm_units'])
