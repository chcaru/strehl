import cure as c, replay as r
w=r.window(); c.fix_levels(w, r.weights(True), 3, 1e-2, 'fix3'); print('kept')
