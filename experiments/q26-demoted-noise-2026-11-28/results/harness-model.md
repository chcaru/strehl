# D:\StrehlCaptures\stack-1795860804269-14989

Switches: STREHL_DEMOTED_NOISE=model

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |
| gpu-default | 101.0 | 0.132 |
| gpu-default-odd | 246.6 | 0.129 |
| gpu-default-even | 233.4 | 0.041 |
| gpu-switch | 86.7 | 0.014 |
| gpu-switch-odd | 231.4 | 0.018 |
| gpu-switch-even | 228.4 | 0.02 |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.231 | 0.955 | 0.993 | 130.21 | 135.77 |
| 0.08-0.16 | 0.295 | 0.995 | 1.000 | 69.91 | 67.00 |
| 0.16-0.24 | 0.355 | 1.045 | 0.997 | 28.14 | 26.13 |
| 0.24-0.32 | 0.423 | 1.067 | 0.981 | 13.57 | 12.48 |
| 0.32-0.45 | 0.388 | 0.980 | 0.950 | 6.47 | 6.39 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.293 | 1.151 | 0.996 | 190.38 | 158.09 |
| 0.08-0.16 | 0.426 | 1.129 | 0.992 | 68.77 | 59.17 |
| 0.16-0.24 | 0.435 | 1.113 | 0.976 | 28.82 | 24.42 |
| 0.24-0.32 | 0.410 | 1.079 | 0.958 | 13.01 | 11.39 |
| 0.32-0.45 | 0.387 | 0.981 | 0.934 | 6.47 | 6.09 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.261 | 0.945 | 1.018 | 121.69 | 128.39 |
| 0.08-0.16 | 0.324 | 1.038 | 1.017 | 41.51 | 39.99 |
| 0.16-0.24 | 0.317 | 1.065 | 0.994 | 21.13 | 19.52 |
| 0.24-0.32 | 0.358 | 1.072 | 0.968 | 12.86 | 11.46 |
| 0.32-0.45 | 0.370 | 0.990 | 0.938 | 6.54 | 6.25 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.372], [1.495, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 443 | 0.07 | 0.159 | [0.073, 0.061, 0.094] |
| default | blue | 443 | 0.072 | 0.207 | [0.048, 0.067, 0.162] |
| switch | red | 443 | 0.068 | 0.157 | [0.064, 0.058, 0.093] |
| switch | blue | 443 | 0.069 | 0.195 | [0.046, 0.064, 0.163] |
