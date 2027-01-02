import runpy, sys      # noqa: E401
sys.argv = ['crops27.py', 'none']
src = open('crops27.py').read().split("if sys.argv[1] == 'beetle':")[0]
exec(src)
R = [('ring only', G / 'qf-glintring/out/ring-gs/master.tiff'), ('ring + rule with floor', NEW / 'green-scarab/ring-floor/master.tiff')]
P = [(5072, 5871, 'most different 1'), (4464, 6799, '2'), (4368, 3791, '3'), (3568, 4271, '4'), (3216, 3599, '5'), (2864, 8751, '6')]
sheet([('%s at %d, %d' % (n, x, y), x, y, 400, 1, 2) for x, y, n in P], R, 'crops/scarab-full-size-a.jpg')
sheet([('%s, x4' % n, x, y, 100, 4, 2) for x, y, n in P[:4]], R, 'crops/scarab-x4.jpg')
# the agent's own places: crops.py names them by row and column of the upper left corner
A = [('flash', 3050, 3700), ('pits', 2300, 4300), ('dark flank', 4300, 5200), ('seam', 3150, 5400), ('scutellum', 3100, 2560), ('shield, mesh', 2950, 1230)]
sheet([(n, x + 200, y + 200, 400, 1, .6 if n != 'dark flank' else 2) for n, x, y in A], R, 'crops/scarab-agent-places.jpg')
sheet([('flash, x4', 3250, 3900, 100, 4, .4), ('pits, x4', 2500, 4500, 100, 4, .6), ('shield, mesh, x4', 3080, 1350, 100, 4, .6), ('head, blue crumb, x4', 2862, 1285, 100, 4, 1)], R, 'crops/scarab-agent-places-x4.jpg')
