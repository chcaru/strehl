# D:\StrehlCaptures\stack-1795860804269-14989

Switches: STREHL_DEMOTED_MEMBERS=fold

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |
| gpu-default | 116.8 | 0.424 |
| gpu-default-odd | 550.4 | 0.542 |
| gpu-default-even | 244.3 | 0.069 |
| gpu-switch | 95.6 | 0.038 |
| gpu-switch-odd | 236.7 | 0.009 |
| gpu-switch-even | 232.4 | 0.015 |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.064 | 1.266 | 1.026 | 130.21 | 107.45 |
| 0.08-0.16 | 0.119 | 1.061 | 1.010 | 69.91 | 67.13 |
| 0.16-0.24 | 0.188 | 0.979 | 1.019 | 28.14 | 28.82 |
| 0.24-0.32 | 0.272 | 1.044 | 1.049 | 13.57 | 13.70 |
| 0.32-0.45 | 0.313 | 1.189 | 1.118 | 6.47 | 6.20 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.109 | 0.889 | 1.030 | 190.38 | 221.98 |
| 0.08-0.16 | 0.227 | 0.946 | 1.057 | 68.77 | 77.35 |
| 0.16-0.24 | 0.276 | 1.060 | 1.070 | 28.82 | 28.99 |
| 0.24-0.32 | 0.280 | 1.124 | 1.082 | 13.01 | 12.73 |
| 0.32-0.45 | 0.309 | 1.193 | 1.125 | 6.47 | 6.09 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.075 | 0.936 | 1.000 | 121.69 | 131.52 |
| 0.08-0.16 | 0.153 | 1.014 | 1.011 | 41.51 | 41.31 |
| 0.16-0.24 | 0.189 | 1.076 | 1.029 | 21.13 | 20.29 |
| 0.24-0.32 | 0.234 | 1.118 | 1.058 | 12.86 | 12.19 |
| 0.32-0.45 | 0.294 | 1.186 | 1.114 | 6.54 | 6.28 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.372], [1.495, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 443 | 0.07 | 0.159 | [0.073, 0.061, 0.094] |
| default | blue | 443 | 0.072 | 0.207 | [0.048, 0.067, 0.162] |
| switch | red | 443 | 0.069 | 0.158 | [0.07, 0.058, 0.091] |
| switch | blue | 443 | 0.072 | 0.209 | [0.049, 0.067, 0.167] |
