import psutil,sys
for p in psutil.process_iter(['cmdline','cwd','create_time']):
    try: cwd=p.cwd(); cl=' '.join(p.info['cmdline'] or [])
    except psutil.Error: continue
    if 'python' in p.name().lower() and cwd.replace('\\','/').rstrip('/').lower().startswith('g:/strehl-work/tb-review-whole') and p.pid!=psutil.Process().pid:
        print(p.pid, cl[-110:]); 
        if 'kill' in sys.argv: p.kill()
