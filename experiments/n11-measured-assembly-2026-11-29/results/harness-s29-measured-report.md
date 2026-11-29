# D:\StrehlCaptures\stack-1795947971615-23060

Switches: STREHL_PIXEL_SHIFT_ASSEMBLY=measured

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.502 | 1.214 | 1.030 | 320.74 | 255.83 |
| 0.08-0.16 | 0.292 | 1.054 | 1.214 | 40.71 | 48.55 |
| 0.16-0.24 | 0.293 | 1.113 | 1.395 | 13.65 | 18.59 |
| 0.24-0.32 | 0.272 | 1.256 | 1.535 | 7.09 | 9.52 |
| 0.32-0.45 | 0.281 | 0.950 | 1.624 | 2.16 | 3.99 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.494 | 1.942 | 1.168 | 413.50 | 220.63 |
| 0.08-0.16 | 0.290 | 1.589 | 1.267 | 84.76 | 60.00 |
| 0.16-0.24 | 0.258 | 1.515 | 1.264 | 25.66 | 19.71 |
| 0.24-0.32 | 0.261 | 1.262 | 1.336 | 8.53 | 9.31 |
| 0.32-0.45 | 0.296 | 1.004 | 1.499 | 2.28 | 3.81 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.430 | 1.177 | 1.104 | 401.02 | 335.43 |
| 0.08-0.16 | 0.199 | 1.093 | 1.247 | 71.59 | 81.25 |
| 0.16-0.24 | 0.187 | 1.229 | 1.383 | 22.56 | 24.99 |
| 0.24-0.32 | 0.219 | 1.226 | 1.474 | 9.15 | 11.22 |
| 0.32-0.45 | 0.269 | 0.986 | 1.505 | 2.59 | 4.29 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.373], [1.499, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 443 | 0.098 | 0.211 | [0.102, 0.102, 0.076] |
| default | blue | 443 | 0.071 | 0.186 | [0.042, 0.07, 0.156] |
| switch | red | 443 | 0.093 | 0.171 | [0.095, 0.092, 0.094] |
| switch | blue | 443 | 0.073 | 0.198 | [0.046, 0.07, 0.162] |
