"""Who else uses the processor: all processes' times from one NtQuerySystemInformation call every 5 s (no administrator rights, no other program opened
except one over a core, whose path is asked for). Shares are in cores.   with Busy(own parent pid) as b: ...; b.report()"""
import collections, ctypes, os, re, struct, threading, time      # noqa: E401
import psutil

ntdll = ctypes.WinDLL('ntdll')
N = os.cpu_count()


def snap():
    size = ctypes.c_ulong(4 << 20)
    while True:
        buf = ctypes.create_string_buffer(size.value)
        st = ntdll.NtQuerySystemInformation(5, buf, len(buf), ctypes.byref(size)) & 0xffffffff
        if st == 0:
            break
        if st != 0xC0000004:
            raise OSError(hex(st))
        size = ctypes.c_ulong(size.value + (1 << 20))
    now, out, at = time.perf_counter(), {}, 0
    while True:
        step, = struct.unpack_from('<I', buf, at)
        made, user, kernel = struct.unpack_from('<qqq', buf, at + 32)
        n, = struct.unpack_from('<H', buf, at + 56)
        ptr, = struct.unpack_from('<Q', buf, at + 64)
        pid, parent = struct.unpack_from('<QQ', buf, at + 80)
        name = ctypes.wstring_at(ptr, n // 2) if ptr else 'idle'
        out[pid, made] = (name, parent, (user + kernel) / 1e7)
        if not step:
            return now, out
        at += step


def where(pid):      # the program's path, and the lane's folder if its command line names one
    try:
        p = psutil.Process(pid)
        path = p.exe()
        lane = re.search(r'strehl-(?:scratch[\\/]+impl[\\/]+(?:wt[\\/]+)?|work[\\/]+)([\w-]+)', ' '.join([path] + p.cmdline()))
        return path, lane.group(1) if lane else ''
    except psutil.Error:
        return '', ''


class Busy(threading.Thread):
    def __init__(self, every=5):
        super().__init__(daemon=True)
        self.every, self.end = every, threading.Event()
        self.sum, self.top, self.over, self.path = collections.Counter(), collections.Counter(), collections.Counter(), {}
        self.dt = self.own = self.other = self.unseen = 0
        self.worst = 0

    def __enter__(self):
        self.last = snap()
        self.start()
        return self

    def __exit__(self, *a):
        self.end.set()
        self.join()

    def run(self):
        stop = False
        while not stop:
            stop = self.end.wait(self.every)
            now = snap()
            self.take(self.last, now)
            self.last = now

    def take(self, a, b):
        dt = b[0] - a[0]
        if dt < .5:
            return
        idle = own = seen = 0
        part, most = collections.Counter(), {}
        for k, (name, parent, t) in b[1].items():
            d = t - a[1].get(k, (0, 0, 0))[2]
            if k[0] == 0:
                idle = d
            elif parent == os.getpid() or k[0] == os.getpid():
                own += d
            else:
                part[name] += d
                seen += d
                most[name] = max(most.get(name, (0, 0)), (d, k[0]))
        self.dt += dt
        self.own += own
        self.other += seen
        rest = N * dt - idle - own - seen      # interrupts, and programs that ended between two looks
        self.unseen += rest
        self.worst = max(self.worst, (seen + rest) / dt)
        for name, d in part.items():
            self.sum[name] += d
            self.top[name] = max(self.top[name], d / dt)
            if d > dt:      # all processes of one name together; the path and lane are those of the busiest
                self.over[name] += dt
                if name not in self.path:
                    self.path[name] = where(most[name][1])

    def report(self):
        r = lambda x: round(x / self.dt, 2)      # noqa: E731
        return dict(seconds=round(self.dt, 1), own_cores=r(self.own), others_cores=r(self.other), unseen_cores=r(self.unseen), others_worst_5s=round(self.worst, 2),
                    over_one_core={n: dict(mean_cores=r(self.sum[n]), top_5s=round(self.top[n], 2), seconds_over=round(s), path=self.path.get(n, ('', ''))[0], lane=self.path.get(n, ('', ''))[1])
                                   for n, s in self.over.most_common()},
                    next_three={n: r(s) for n, s in self.sum.most_common(3)})


if __name__ == '__main__':
    import json
    with Busy(2) as b:
        t0, c0 = time.perf_counter(), time.process_time()
        for _ in range(20):
            snap()
        print('one look costs %.1f ms' % (1000 * (time.process_time() - c0) / 20), 'processes', len(snap()[1]))
        time.sleep(6)
    print(json.dumps(b.report(), indent=1))
