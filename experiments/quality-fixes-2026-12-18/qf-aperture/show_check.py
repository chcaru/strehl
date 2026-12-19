"""Print the product's `strehl aperture-check` JSON compactly: python -I show_check.py <json> [...]"""
import json
import sys

for p in sys.argv[1:]:
    c = json.load(open(p, encoding='utf-8'))
    print('==', p, '| tiles', c['tiles'], 'lit', c['lit'], 'clean', c['clean'], '| control', round(c['control']['fine'], 3),
          '+-', round(c['control']['fine_error'], 3), c['control']['tiles'], '| choice', c['choice'])
    print('   reason:', c['reason'])
    print('   arms:', [(a['f_number'], a['frames'], a['first'], a['last']) for a in c['arms']])
    for k in c['compared']:
        print('   f%-5d n %4d fine %.3f +- %.3f mid %.3f focus %+.1f width %.3f rings %s' % (
            k['f_number'], k['tiles'], k['fine'], k['fine_error'], k['mid'], k['focus_shift'], k['width_ratio'],
            [round(v, 3) for v in k['by_ring']]))
