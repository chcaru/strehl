# D:\StrehlCaptures\stack-1795713444768-14989

Switches: STREHL_PIXEL_SHIFT_ASSEMBLY=measured-unscaled

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 1.023 | 1.108 | 0.977 | 387.15 | 344.24 |
| 0.08-0.16 | 0.979 | 1.090 | 0.969 | 204.73 | 182.14 |
| 0.16-0.24 | 1.012 | 0.997 | 0.945 | 113.48 | 106.36 |
| 0.24-0.32 | 1.047 | 0.933 | 0.910 | 68.66 | 67.20 |
| 0.32-0.45 | 1.112 | 0.945 | 0.896 | 26.91 | 26.85 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 1.038 | 0.935 | 0.901 | 1572.44 | 1434.07 |
| 0.08-0.16 | 0.999 | 0.834 | 0.838 | 364.69 | 372.26 |
| 0.16-0.24 | 1.026 | 0.837 | 0.827 | 130.04 | 133.84 |
| 0.24-0.32 | 1.068 | 0.871 | 0.842 | 66.71 | 65.77 |
| 0.32-0.45 | 1.135 | 0.930 | 0.872 | 26.97 | 26.44 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 1.025 | 0.784 | 0.947 | 1244.70 | 1606.34 |
| 0.08-0.16 | 0.956 | 0.776 | 0.927 | 270.95 | 331.20 |
| 0.16-0.24 | 1.012 | 0.898 | 0.930 | 113.37 | 118.83 |
| 0.24-0.32 | 1.083 | 0.917 | 0.910 | 66.11 | 65.48 |
| 0.32-0.45 | 1.127 | 0.945 | 0.898 | 26.65 | 26.15 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.373], [1.496, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 431 | 0.032 | 0.068 | [0.033, 0.03, 0.036] |
| default | blue | 431 | 0.027 | 0.058 | [0.023, 0.027, 0.029] |
| switch | red | 431 | 0.031 | 0.068 | [0.034, 0.03, 0.032] |
| switch | blue | 431 | 0.027 | 0.057 | [0.025, 0.028, 0.031] |
