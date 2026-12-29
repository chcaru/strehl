"""load4.py <seconds> <cores> [disk]: a load of my own: so many processes that count, and one that writes and flushes. Ends by itself."""
import multiprocessing as mp, os, sys, time
STOP = 'G:/strehl-work/tb-review-history-on/round5/stop-load'
def spin(end):
    x = 0
    while time.time() < end and not (x % 1000000 == 0 and os.path.exists(STOP)): x += 1
def disk(end):
    p = f'G:/strehl-work/tb-review-history-on/tmp/load-{os.getpid()}.bin'; b = os.urandom(1 << 20)
    with open(p, 'wb') as f:
        while time.time() < end and not os.path.exists(STOP):
            f.seek(0)
            for _ in range(64): f.write(b)
            f.flush(); os.fsync(f.fileno())
    os.remove(p)
if __name__ == '__main__':
    end = time.time() + float(sys.argv[1]); P = [mp.Process(target=spin, args=(end,)) for _ in range(int(sys.argv[2]))] + [mp.Process(target=disk, args=(end,)) for _ in range(sys.argv.count('disk'))]
    [p.start() for p in P]; [p.join() for p in P]
