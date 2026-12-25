"""The one window fill the brief allows: the dragonfly's stack, by the lane's program, the rule at `relative-contrast`, the new switch unset.    under lane.py
The stack and its map are read at run time from the record of an earlier night (integration/c22/night22.py, label 'dfly') and are never printed. The place, in pixels of the master
as it lies, gives the same rectangle as the earlier review's 'cost window'."""
import pathlib
import re
import shutil
import subprocess
import sys
import os
G = pathlib.Path('G:/strehl-work/qf-review-hazefine')
text = open(pathlib.Path(__file__).resolve().parents[3] / 'integration/c22/night22.py', encoding='utf-8').read()
stack, chart = re.search(r"'dfly': \(r'([^']+)',\s*r'([^']+)'\)", text).groups()
work = G / 'fill'
shutil.rmtree(work, ignore_errors=True)
work.mkdir()
shutil.copyfile(chart, work / 'warpmap.txt')
env = dict(os.environ) | {'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off', 'STREHL_DEPTH_MAP': 'on', 'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback',
                          'STREHL_TONE_GROUND': 'key', 'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
                          'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_WARPMAP': str(work / 'warpmap.txt'), 'STREHL_CACHE_DIR': str(work / 'cache'),
                          'STREHL_HIGHLIGHT_REPORT': str(work / 'hl.jsonl'), 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
r = subprocess.run(['C:/strehl-scratch/impl/qf-hazefine/bin/strehl.exe', 'stack', stack, '--merge', 'pyramid', '--srgb', '--out', str(work / 'photo.tiff'), '--linear-master', str(work / 'master.tiff'),
                    '--keep-window', '6272,1408,1024,1024', '--window-store', str(G / 'store')], env=env, stdout=open(work / 'render.txt', 'w'), stderr=subprocess.STDOUT)
print('exit', r.returncode)
sys.exit(r.returncode)
