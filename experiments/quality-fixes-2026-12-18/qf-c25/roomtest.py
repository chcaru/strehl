"""The room check made to fail: another process holds the card so that both half-stacks with the rule's slots do not fit, while
one accumulator with them (what the check asked for before candidate 25) would. STREHL_GPU_FOLD=on, so no CPU fold follows.
Two renders over one cache. The first, on a free card, keeps the colour refinement, so that the second has no preview pass: a
preview on a filled card takes more than its own check asks for, and Windows then moves the other process's memory out."""
import glob, os, subprocess, sys, time      # noqa: E401
S = 'C:/strehl-scratch/impl/qf-c25'
sys.path.insert(0, S)
import lane25 as L      # noqa: E402
P1 = 'C:/strehl-scratch/impl/rig/caps/javanica/stack-1797937805213-651'
kv = ('cache=room', 'STREHL_WARPMAP=' + S + '/maps/p1.warpmap.txt', 'STREHL_PYRAMID_COARSE_EVIDENCE=relative', 'STREHL_GPU_FOLD=on', 'STREHL_GPU_ROOM_WAIT=3')
def free(): return int(subprocess.run(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'], capture_output=True, text=True).stdout.split()[0])      # noqa: E302,E704
print('on a free card:', L.stack('may-room-free', 'pkg', P1, *kv), flush=True)
test = max(glob.glob('G:/strehl-work/qf-c25/target/debug/deps/room-*.exe'), key=os.path.getmtime)
time.sleep(5)
f0 = free()
gib = round((f0 - 8600) / 1024)
p = subprocess.Popen([test, '--ignored', '--exact', 'fill_the_card_for_a_room_check', '--nocapture'], env=os.environ | dict(STREHL_TEST_FILL_GB=str(gib), STREHL_TEST_FILL_SECS='200'))
try:
    time.sleep(12)
    print('free', f0, 'MB; the other process holds', gib, 'GiB; now free', free(), 'MB', flush=True)
    print('on a filled card, finished:', L.stack('may-room-full', 'pkg', P1, *kv))
finally:
    p.kill()
    p.wait()
