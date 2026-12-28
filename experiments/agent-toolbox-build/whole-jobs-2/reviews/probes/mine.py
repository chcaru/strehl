import psutil, sys
for p in psutil.process_iter(['name', 'cmdline', 'cwd']):
    if p.pid != psutil.Process().pid and (p.info['name'] or '').lower() in ('python.exe', 'cmd.exe', 'my-build.exe') and 'tb-review-wholejobs2' in ' '.join([*(p.info['cmdline'] or []), p.info['cwd'] or '']):
        print(p.pid, p.info['name'], ' '.join(p.info['cmdline'] or [])[:100]); 'kill' in sys.argv and p.kill()
