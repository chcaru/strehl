# D:\StrehlCaptures\stack-1795860804269-14989

Switches: STREHL_DEMOTED_NOISE=placebo:3,28,33,101,108,109,126,173,197,209

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |
| gpu-default | 87.4 | 0.034 |
| gpu-default-odd | 239.4 | 0.014 |
| gpu-default-even | 246.6 | 0.023 |
| gpu-switch | 93.8 | 0.06 |
| gpu-switch-odd | 242.3 | 0.052 |
| gpu-switch-even | 240.2 | 0.012 |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.997 | 0.825 | 1.004 | 130.21 | 157.35 |
| 0.08-0.16 | 0.988 | 0.969 | 0.997 | 69.91 | 65.04 |
| 0.16-0.24 | 0.997 | 1.090 | 1.001 | 28.14 | 25.51 |
| 0.24-0.32 | 1.001 | 1.093 | 1.004 | 13.57 | 12.24 |
| 0.32-0.45 | 0.992 | 1.040 | 1.009 | 6.47 | 6.17 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.991 | 1.094 | 0.987 | 190.38 | 171.57 |
| 0.08-0.16 | 0.986 | 1.134 | 0.988 | 68.77 | 58.64 |
| 0.16-0.24 | 0.992 | 1.119 | 0.994 | 28.82 | 24.87 |
| 0.24-0.32 | 0.997 | 1.098 | 0.999 | 13.01 | 11.45 |
| 0.32-0.45 | 0.991 | 1.046 | 1.007 | 6.47 | 5.99 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.996 | 1.218 | 1.001 | 121.69 | 100.76 |
| 0.08-0.16 | 0.989 | 1.138 | 0.994 | 41.51 | 35.74 |
| 0.16-0.24 | 0.994 | 1.108 | 0.997 | 21.13 | 18.50 |
| 0.24-0.32 | 0.997 | 1.094 | 0.999 | 12.86 | 11.17 |
| 0.32-0.45 | 0.992 | 1.051 | 1.007 | 6.54 | 6.19 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.372], [1.495, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 443 | 0.07 | 0.159 | [0.073, 0.061, 0.094] |
| default | blue | 443 | 0.072 | 0.207 | [0.048, 0.067, 0.162] |
| switch | red | 443 | 0.07 | 0.16 | [0.073, 0.061, 0.094] |
| switch | blue | 443 | 0.072 | 0.206 | [0.048, 0.068, 0.165] |
