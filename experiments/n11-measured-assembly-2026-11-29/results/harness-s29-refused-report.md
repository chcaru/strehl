# D:\StrehlCaptures\stack-1795947971615-23060

Switches: STREHL_PIXEL_SHIFT_ASSEMBLY=refused

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.540 | 1.761 | 1.037 | 320.74 | 178.51 |
| 0.08-0.16 | 0.279 | 1.130 | 1.122 | 40.71 | 41.17 |
| 0.16-0.24 | 0.270 | 1.128 | 1.220 | 13.65 | 15.77 |
| 0.24-0.32 | 0.269 | 1.383 | 1.411 | 7.09 | 8.28 |
| 0.32-0.45 | 0.343 | 1.205 | 1.660 | 2.16 | 3.35 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.483 | 2.025 | 1.114 | 413.50 | 197.00 |
| 0.08-0.16 | 0.266 | 1.665 | 1.148 | 84.76 | 52.45 |
| 0.16-0.24 | 0.238 | 1.571 | 1.160 | 25.66 | 18.35 |
| 0.24-0.32 | 0.256 | 1.349 | 1.260 | 8.53 | 8.34 |
| 0.32-0.45 | 0.352 | 1.182 | 1.559 | 2.28 | 3.29 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.441 | 1.306 | 1.051 | 401.02 | 309.09 |
| 0.08-0.16 | 0.191 | 1.133 | 1.121 | 71.59 | 71.60 |
| 0.16-0.24 | 0.178 | 1.238 | 1.214 | 22.56 | 23.31 |
| 0.24-0.32 | 0.213 | 1.298 | 1.319 | 9.15 | 9.79 |
| 0.32-0.45 | 0.321 | 1.162 | 1.526 | 2.59 | 3.61 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.373], [1.499, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 443 | 0.098 | 0.211 | [0.102, 0.102, 0.076] |
| default | blue | 443 | 0.071 | 0.186 | [0.042, 0.07, 0.156] |
| switch | red | 443 | 0.087 | 0.177 | [0.091, 0.082, 0.098] |
| switch | blue | 443 | 0.069 | 0.192 | [0.045, 0.066, 0.158] |
