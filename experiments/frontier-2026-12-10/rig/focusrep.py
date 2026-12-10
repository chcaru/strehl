"""Focus repeatability: single RAWs with 56500 revisited after travelling below, above and far, and 6 units
either side of it (kind survey, ISO 800, 0.4 s, f/8). The host takes positions in one direction per run
("each plane is approached from the same side"), so every frame is its own run; all are registered under the
tag focus-repeat in visiting order and moved to C: as they finish."""
import fr

code = fr.code_for(0.4)
pos = [56500, 56500, 56000, 56500, 57000, 56500, 54600, 56500, 58500, 56500, 56494, 56500, 56506, 56500]
for i, p in enumerate(pos):
    fr.run_positions('focus-repeat', [p], 800, 800, [code], 1,
                     'single RAW %d of %d: 56500 revisited after travel; and +-6 units' % (i + 1, len(pos)), visit=i)
    fr.move('focus-repeat')
