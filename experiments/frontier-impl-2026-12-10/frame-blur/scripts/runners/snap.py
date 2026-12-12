import pathlib, sys
dirs = ['night3/stack-1797077710177-12054', 'night3/stack-1797078314399-12054', 'night3/stack-1797078967033-12054',
        'night3/stack-1797079348439-12054', 'day2/stack-1797021511920-643', 'day2/stack-1797021674712-643']
rows = []
for d in dirs:
    p = pathlib.Path('C:/strehl-scratch/impl/rig/caps') / d
    for f in sorted(p.iterdir()):
        st = f.stat()
        rows.append('%s\t%s\t%d\t%d' % (d, f.name, st.st_size, st.st_mtime_ns))
pathlib.Path(sys.argv[1]).write_text('\n'.join(rows) + '\n')
print(len(rows))
