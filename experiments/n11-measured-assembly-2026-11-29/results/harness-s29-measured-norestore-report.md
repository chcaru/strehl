# D:\StrehlCaptures\stack-1795947971615-23060

Switches: STREHL_PIXEL_SHIFT_ASSEMBLY=measured (both arms STREHL_OPTICAL_RESTORE=off)

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.484 | 0.885 | 0.988 | 356.06 | 408.51 |
| 0.08-0.16 | 0.238 | 0.684 | 1.012 | 43.56 | 70.28 |
| 0.16-0.24 | 0.219 | 0.631 | 1.059 | 13.66 | 24.80 |
| 0.24-0.32 | 0.192 | 0.684 | 1.121 | 7.00 | 12.10 |
| 0.32-0.45 | 0.187 | 0.516 | 1.094 | 1.84 | 4.09 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.430 | 1.054 | 0.986 | 454.64 | 342.80 |
| 0.08-0.16 | 0.231 | 0.978 | 0.964 | 89.76 | 74.94 |
| 0.16-0.24 | 0.203 | 0.930 | 0.975 | 25.78 | 24.77 |
| 0.24-0.32 | 0.191 | 0.782 | 1.028 | 8.20 | 10.99 |
| 0.32-0.45 | 0.190 | 0.549 | 1.036 | 1.94 | 4.00 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.393 | 0.955 | 1.005 | 418.37 | 414.14 |
| 0.08-0.16 | 0.170 | 0.888 | 1.050 | 72.56 | 92.41 |
| 0.16-0.24 | 0.152 | 0.843 | 1.113 | 22.10 | 28.13 |
| 0.24-0.32 | 0.155 | 0.771 | 1.131 | 8.60 | 12.77 |
| 0.32-0.45 | 0.181 | 0.554 | 1.063 | 2.24 | 4.46 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.372], [1.499, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 443 | 0.098 | 0.211 | [0.1, 0.108, 0.072] |
| default | blue | 443 | 0.079 | 0.213 | [0.045, 0.079, 0.181] |
| switch | red | 443 | 0.089 | 0.17 | [0.09, 0.09, 0.085] |
| switch | blue | 443 | 0.079 | 0.23 | [0.05, 0.079, 0.188] |
