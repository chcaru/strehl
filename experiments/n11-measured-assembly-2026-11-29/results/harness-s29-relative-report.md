# D:\StrehlCaptures\stack-1795947971615-23060

Switches: STREHL_DEMOTED_NOISE=relative

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.248 | 2.994 | 1.030 | 320.74 | 89.86 |
| 0.08-0.16 | 0.286 | 1.872 | 1.108 | 40.71 | 20.22 |
| 0.16-0.24 | 0.263 | 1.372 | 1.038 | 13.65 | 8.67 |
| 0.24-0.32 | 0.230 | 1.206 | 0.994 | 7.09 | 5.00 |
| 0.32-0.45 | 0.247 | 0.900 | 0.967 | 2.16 | 2.09 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.181 | 2.395 | 1.014 | 413.50 | 104.74 |
| 0.08-0.16 | 0.230 | 2.136 | 0.985 | 84.76 | 28.75 |
| 0.16-0.24 | 0.240 | 1.734 | 0.945 | 25.66 | 9.62 |
| 0.24-0.32 | 0.226 | 1.260 | 0.889 | 8.53 | 4.42 |
| 0.32-0.45 | 0.239 | 0.928 | 0.870 | 2.28 | 1.83 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.254 | 2.161 | 1.027 | 401.02 | 136.57 |
| 0.08-0.16 | 0.258 | 1.793 | 1.030 | 71.59 | 31.74 |
| 0.16-0.24 | 0.245 | 1.476 | 1.002 | 22.56 | 11.50 |
| 0.24-0.32 | 0.227 | 1.224 | 0.942 | 9.15 | 5.01 |
| 0.32-0.45 | 0.226 | 0.934 | 0.887 | 2.59 | 2.02 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.373], [1.499, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 443 | 0.098 | 0.211 | [0.102, 0.102, 0.076] |
| default | blue | 443 | 0.071 | 0.186 | [0.042, 0.07, 0.156] |
| switch | red | 442 | 0.076 | 0.166 | [0.067, 0.072, 0.098] |
| switch | blue | 443 | 0.055 | 0.154 | [0.042, 0.053, 0.123] |
