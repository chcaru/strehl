"""What a whole render of a made stack holds, stage by stage: the greatest private memory between its own lines. One job of hold.py's; no timing.
    python -B stages.py <program> <folder of a made stack> <unset|form>"""
import os
import pathlib
import subprocess
import sys
import tempfile
import threading
import time

import psutil

program, stack, arm = sys.argv[1:]
stack = pathlib.Path(stack)
STAGES = [('first read', None), ('halves, hand-over', 'folded          :'), ('second read', 'planes once more'), ('finish of the form', 'came out as in the first read'), ('all after the merge', 'the fine sizes are the second')]
with tempfile.TemporaryDirectory() as d:
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | {
        'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_SITE_HITS': 'reject', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_GPU_FOLD': 'off',
        'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2', 'LOCALAPPDATA': d, 'STREHL_CACHE_DIR': d + '/cache', 'STREHL_WARPMAP': str(stack / 'map.txt')}
    if arm == 'form':
        env['STREHL_PYRAMID_PITS'] = 'two-reads'
    run = subprocess.Popen([program, 'stack', str(stack / 'made'), '--merge', 'pyramid', '--srgb', '--out', d + '/photo.tiff', '--linear-master', d + '/master.tiff'], env=env,
                           stderr=subprocess.PIPE, stdout=subprocess.DEVNULL)
    begun, stage, peak, said = time.time(), 0, [0.0] * len(STAGES), []
    starts = [0.0] * len(STAGES)

    def listen():
        global stage
        for line in run.stderr:
            line = line.decode('utf-8', 'replace')
            said.append(line)
            for i in range(stage + 1, len(STAGES)):
                if STAGES[i][1] in line:
                    stage = i
                    starts[i] = time.time() - begun

    ear = threading.Thread(target=listen)
    ear.start()
    me = psutil.Process(run.pid)
    while run.poll() is None:
        try:
            peak[stage] = max(peak[stage], me.memory_info().private / 2 ** 30)
        except psutil.Error:
            break
        time.sleep(.02)
    ear.join()
    print(stack.name, arm, 'exit', run.returncode, '; '.join('%s %.2f GB (from %.0f s)' % (n, p, t) for (n, _), p, t in zip(STAGES, peak, starts) if p), '; whole %.0f s' % (time.time() - begun))
    print(''.join(x for x in said if 'second read' in x))
sys.exit(run.returncode)
