# D:\StrehlCaptures\stack-1795713444768-14989

Switches: STREHL_PIXEL_SHIFT_ASSEMBLY=measured

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.998 | 0.668 | 1.006 | 387.15 | 607.42 |
| 0.08-0.16 | 1.008 | 0.756 | 1.027 | 204.73 | 280.74 |
| 0.16-0.24 | 1.030 | 0.980 | 1.005 | 113.48 | 113.89 |
| 0.24-0.32 | 1.041 | 1.008 | 0.954 | 68.66 | 64.47 |
| 0.32-0.45 | 1.025 | 0.947 | 0.909 | 26.91 | 26.67 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 1.026 | 1.900 | 0.937 | 1572.44 | 724.38 |
| 0.08-0.16 | 1.029 | 1.461 | 0.897 | 364.69 | 228.56 |
| 0.16-0.24 | 1.054 | 1.125 | 0.888 | 130.04 | 105.68 |
| 0.24-0.32 | 1.058 | 0.993 | 0.887 | 66.71 | 59.78 |
| 0.32-0.45 | 1.051 | 0.932 | 0.886 | 26.97 | 25.82 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.979 | 0.766 | 0.957 | 1244.70 | 1652.22 |
| 0.08-0.16 | 0.947 | 0.843 | 0.950 | 270.95 | 305.00 |
| 0.16-0.24 | 1.013 | 1.006 | 0.965 | 113.37 | 105.87 |
| 0.24-0.32 | 1.055 | 1.002 | 0.941 | 66.11 | 61.42 |
| 0.32-0.45 | 1.040 | 0.943 | 0.907 | 26.65 | 26.03 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.373], [1.496, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 431 | 0.032 | 0.068 | [0.033, 0.03, 0.036] |
| default | blue | 431 | 0.027 | 0.058 | [0.023, 0.027, 0.029] |
| switch | red | 431 | 0.031 | 0.067 | [0.032, 0.03, 0.031] |
| switch | blue | 431 | 0.027 | 0.056 | [0.024, 0.028, 0.031] |
