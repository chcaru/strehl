exec(open('crops27.py').read().split("if sys.argv[1] == 'beetle':")[0])
for name, x, y in (('patch beside the pits', 2517, 2925), ('patch, lower left', 2174, 3062), ('patch, lower right', 2367, 3080), ('second patch', 3776, 3165),
                   ('red crescent', 2262, 2872), ('red crescent, right', 2285, 2828), ('CONTROL plain skin right of the second patch', 3900, 3160)):
    print(name, x, y, *['| %s %s' % (n.split(' with')[0], (np.median(upright(tifffile.memmap(p, mode='r'), x, y, 15)[0].reshape(-1, 3), 0) * 1e4).round(1)) for n, p in BEETLE])
