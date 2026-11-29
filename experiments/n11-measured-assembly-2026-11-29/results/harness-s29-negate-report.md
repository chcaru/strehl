# D:\StrehlCaptures\stack-1795947971615-23060

Switches: STREHL_PIXEL_SHIFT_ASSEMBLY=negate

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.407 | 1.312 | 1.011 | 320.74 | 225.42 |
| 0.08-0.16 | 0.185 | 1.043 | 0.984 | 40.71 | 41.87 |
| 0.16-0.24 | 0.172 | 0.920 | 0.969 | 13.65 | 14.72 |
| 0.24-0.32 | 0.151 | 0.987 | 0.953 | 7.09 | 7.27 |
| 0.32-0.45 | 0.169 | 0.920 | 0.970 | 2.16 | 2.33 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.351 | 1.208 | 1.012 | 413.50 | 321.45 |
| 0.08-0.16 | 0.180 | 1.263 | 0.989 | 84.76 | 62.71 |
| 0.16-0.24 | 0.149 | 1.214 | 0.920 | 25.66 | 19.02 |
| 0.24-0.32 | 0.141 | 1.032 | 0.890 | 8.53 | 7.87 |
| 0.32-0.45 | 0.166 | 0.950 | 0.942 | 2.28 | 2.43 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.320 | 1.228 | 1.023 | 401.02 | 296.14 |
| 0.08-0.16 | 0.123 | 1.188 | 1.026 | 71.59 | 58.00 |
| 0.16-0.24 | 0.106 | 1.146 | 0.995 | 22.56 | 19.71 |
| 0.24-0.32 | 0.113 | 1.003 | 0.926 | 9.15 | 8.81 |
| 0.32-0.45 | 0.154 | 0.954 | 0.939 | 2.59 | 2.61 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.373], [1.499, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 443 | 0.098 | 0.211 | [0.102, 0.102, 0.076] |
| default | blue | 443 | 0.071 | 0.186 | [0.042, 0.07, 0.156] |
| switch | red | 443 | 0.095 | 0.205 | [0.113, 0.105, 0.072] |
| switch | blue | 443 | 0.073 | 0.192 | [0.046, 0.07, 0.159] |
