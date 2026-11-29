# D:\StrehlCaptures\stack-1795713444768-14989

Switches: STREHL_CA_COMPONENTS=on

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |
| gpu-default | 76.7 | 0.18 |
| gpu-default-odd | 190.2 | 0.013 |
| gpu-default-even | 187.0 | 0.014 |
| gpu-switch | 196.8 | 0.036 |
| gpu-switch-odd | 202.4 | 0.022 |
| gpu-switch-even | 199.1 | 0.014 |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.982 | 0.620 | 1.016 | 387.15 | 649.76 |
| 0.08-0.16 | 1.029 | 0.755 | 1.065 | 204.73 | 297.21 |
| 0.16-0.24 | 1.267 | 1.000 | 1.111 | 113.48 | 124.07 |
| 0.24-0.32 | 1.234 | 1.104 | 1.076 | 68.66 | 68.51 |
| 0.32-0.45 | 1.075 | 1.064 | 1.028 | 26.91 | 26.37 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.951 | 1.046 | 0.984 | 1572.44 | 1362.02 |
| 0.08-0.16 | 0.919 | 1.024 | 0.970 | 364.69 | 345.31 |
| 0.16-0.24 | 0.914 | 1.009 | 0.961 | 130.04 | 125.32 |
| 0.24-0.32 | 0.939 | 1.010 | 0.964 | 66.71 | 63.40 |
| 0.32-0.45 | 0.990 | 1.012 | 0.981 | 26.97 | 25.82 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.987 | 0.864 | 0.998 | 1244.70 | 1469.26 |
| 0.08-0.16 | 0.981 | 0.961 | 0.999 | 270.95 | 283.61 |
| 0.16-0.24 | 1.042 | 1.038 | 1.000 | 113.37 | 111.33 |
| 0.24-0.32 | 1.073 | 1.044 | 0.998 | 66.11 | 63.71 |
| 0.32-0.45 | 1.045 | 1.029 | 0.998 | 26.65 | 25.61 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.373], [1.496, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 431 | 0.032 | 0.068 | [0.033, 0.03, 0.036] |
| default | blue | 431 | 0.027 | 0.058 | [0.023, 0.027, 0.029] |
| switch | red | 431 | 0.032 | 0.081 | [0.03, 0.029, 0.051] |
| switch | blue | 431 | 0.028 | 0.061 | [0.022, 0.028, 0.042] |
