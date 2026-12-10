"""Focus repeatability: single RAWs with 56500 revisited from below, from above, from far, and 6 units
either side of it (kind survey, ISO 800, 0.4 s, f/8). Tag focus-repeat."""
import fr

code = fr.code_for(0.4)
pos = [56500, 56500, 56000, 56500, 57000, 56500, 54600, 56500, 58500, 56500, 56494, 56500, 56506, 56500]
fr.run_positions('focus-repeat', pos, 800, 800, [code] * len(pos), 1,
                 'single RAWs: 56500 revisited from below, above and far; and +-6 units')
