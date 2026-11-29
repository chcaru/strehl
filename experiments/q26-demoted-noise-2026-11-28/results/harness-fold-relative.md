# D:\StrehlCaptures\stack-1795860804269-14989

Switches: STREHL_DEMOTED_MEMBERS=fold, STREHL_DEMOTED_NOISE=relative

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |
| gpu-default | 92.6 | 0.03 |
| gpu-default-odd | 234.9 | 0.024 |
| gpu-default-even | 232.1 | 0.014 |
| gpu-switch | 92.2 | 0.026 |
| gpu-switch-odd | 242.1 | 0.022 |
| gpu-switch-even | 238.5 | 0.025 |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.119 | 0.566 | 1.056 | 130.21 | 204.57 |
| 0.08-0.16 | 0.278 | 1.135 | 1.070 | 69.91 | 49.82 |
| 0.16-0.24 | 0.395 | 1.529 | 1.110 | 28.14 | 18.89 |
| 0.24-0.32 | 0.531 | 1.582 | 1.133 | 13.57 | 8.94 |
| 0.32-0.45 | 0.476 | 1.292 | 1.072 | 6.47 | 4.79 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.154 | 0.936 | 0.993 | 190.38 | 172.91 |
| 0.08-0.16 | 0.355 | 1.040 | 1.031 | 68.77 | 55.40 |
| 0.16-0.24 | 0.491 | 1.275 | 1.047 | 28.82 | 20.46 |
| 0.24-0.32 | 0.534 | 1.475 | 1.063 | 13.01 | 8.20 |
| 0.32-0.45 | 0.475 | 1.340 | 1.014 | 6.47 | 3.97 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.157 | 1.180 | 1.002 | 121.69 | 97.69 |
| 0.08-0.16 | 0.360 | 1.230 | 1.024 | 41.51 | 32.28 |
| 0.16-0.24 | 0.447 | 1.315 | 1.035 | 21.13 | 15.14 |
| 0.24-0.32 | 0.490 | 1.483 | 1.045 | 12.86 | 7.87 |
| 0.32-0.45 | 0.456 | 1.377 | 1.012 | 6.54 | 4.03 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.372], [1.495, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 443 | 0.07 | 0.159 | [0.073, 0.061, 0.094] |
| default | blue | 443 | 0.072 | 0.207 | [0.048, 0.067, 0.162] |
| switch | red | 443 | 0.08 | 0.23 | [0.093, 0.073, 0.08] |
| switch | blue | 443 | 0.081 | 0.22 | [0.052, 0.074, 0.192] |
