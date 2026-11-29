# D:\StrehlCaptures\stack-1795860804269-14989

Switches: STREHL_DEMOTED_NOISE=relative

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.190 | 1.001 | 1.000 | 626.64 | 604.76 |
| 0.08-0.16 | 0.199 | 0.990 | 1.000 | 88.09 | 87.32 |
| 0.16-0.24 | 0.211 | 0.992 | 1.000 | 28.41 | 28.54 |
| 0.24-0.32 | 0.251 | 0.996 | 1.000 | 14.66 | 14.73 |
| 0.32-0.45 | 0.285 | 0.988 | 1.000 | 3.86 | 4.04 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.218 | 1.023 | 1.000 | 814.82 | 658.85 |
| 0.08-0.16 | 0.273 | 1.008 | 1.000 | 158.21 | 134.56 |
| 0.16-0.24 | 0.257 | 1.003 | 1.000 | 44.24 | 38.65 |
| 0.24-0.32 | 0.241 | 0.999 | 1.000 | 15.63 | 14.99 |
| 0.32-0.45 | 0.269 | 0.997 | 1.000 | 4.46 | 4.43 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.195 | 1.030 | 1.000 | 669.30 | 600.63 |
| 0.08-0.16 | 0.203 | 1.009 | 1.000 | 118.46 | 112.15 |
| 0.16-0.24 | 0.186 | 1.003 | 1.000 | 34.91 | 33.53 |
| 0.24-0.32 | 0.199 | 1.000 | 1.000 | 15.77 | 15.40 |
| 0.32-0.45 | 0.264 | 0.995 | 1.000 | 4.50 | 4.58 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.372], [1.495, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 443 | 0.07 | 0.159 | [0.074, 0.058, 0.085] |
| default | blue | 443 | 0.078 | 0.216 | [0.049, 0.072, 0.18] |
| switch | red | 443 | 0.064 | 0.152 | [0.064, 0.056, 0.081] |
| switch | blue | 443 | 0.076 | 0.212 | [0.048, 0.07, 0.177] |
