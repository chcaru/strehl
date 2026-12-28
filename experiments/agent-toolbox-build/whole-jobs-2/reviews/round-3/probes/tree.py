"""Looks only: this lane's running set, from the id of the loops that it wrote down, and what its programs do."""
import psutil, time
ids = [int(x) for x in open('G:/strehl-work/tb-review-wholejobs3/out/load-1.txt').read().split()[:4]]
top = psutil.Process(ids[0]).parent().parent()
for p in [top, *top.children(recursive=True)]:
    if p.pid not in ids: print(p.pid, p.ppid(), p.name(), p.status(), round(sum(p.cpu_times()[:2]), 1), time.strftime('%T', time.localtime(p.create_time())), ' '.join(p.cmdline())[-140:].replace('\n', ' '))
