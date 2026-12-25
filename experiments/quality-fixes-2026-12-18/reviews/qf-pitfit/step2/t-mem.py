"""Peak by stage, the driver's machine settings, again and again; host load beside."""
import sys; from made import *
M = RECIPE | {'STREHL_PYRAMID_WORKERS': '2', 'STREHL_UI_PROGRESS': '1', 'STREHL_DEPTH_MAP': 'on'}
for made in sys.argv[1].split(','):
    for arm in ('unset', 'form') * int(sys.argv[2]):
        psutil.cpu_percent(None); r = stack('s2', made, 'mem', PITS if arm == 'form' else {}, base=M | dict(x.split('=') for x in sys.argv[3:])); print(made, arm, sys.argv[3:], 'exit', r[0], r[3], '%.0f s at a load of %.0f %%' % (r[2], psutil.cpu_percent(None)), flush=True)
