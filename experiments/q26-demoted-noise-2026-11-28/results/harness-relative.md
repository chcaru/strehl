# D:\StrehlCaptures\stack-1795860804269-14989

Switches: STREHL_DEMOTED_NOISE=relative

## gpu fold

| Render | Wall s | Machine busy before it |
| --- | --- | --- |
| gpu-default | 238.8 | 0.285 |
| gpu-default-odd | 317.0 | 0.24 |
| gpu-default-even | 279.7 | 0.174 |
| gpu-switch | 115.8 | 0.164 |
| gpu-switch-odd | 271.9 | 0.16 |
| gpu-switch-even | 266.2 | 0.138 |

### red

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.189 | 0.928 | 1.000 | 130.21 | 141.69 |
| 0.08-0.16 | 0.196 | 0.964 | 1.009 | 69.91 | 72.95 |
| 0.16-0.24 | 0.215 | 1.009 | 1.001 | 28.14 | 27.35 |
| 0.24-0.32 | 0.251 | 1.034 | 0.983 | 13.57 | 13.06 |
| 0.32-0.45 | 0.233 | 0.950 | 0.953 | 6.47 | 6.59 |


### green

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.215 | 1.046 | 0.992 | 190.38 | 170.55 |
| 0.08-0.16 | 0.271 | 1.052 | 0.988 | 68.77 | 61.87 |
| 0.16-0.24 | 0.248 | 1.063 | 0.973 | 28.82 | 25.55 |
| 0.24-0.32 | 0.227 | 1.046 | 0.956 | 13.01 | 12.01 |
| 0.32-0.45 | 0.220 | 0.963 | 0.936 | 6.47 | 6.11 |


### blue

Flat-ground control (89 tiles): passed

| Band, cycles/px | Ground noise S/D | Subject noise S/D | Subject signal S/D | Subject S/N default | Subject S/N switch |
| --- | --- | --- | --- | --- | --- |
| 0.03-0.08 | 0.198 | 0.894 | 1.012 | 121.69 | 136.46 |
| 0.08-0.16 | 0.209 | 0.987 | 1.012 | 41.51 | 41.77 |
| 0.16-0.24 | 0.187 | 1.022 | 0.989 | 21.13 | 20.15 |
| 0.24-0.32 | 0.203 | 1.040 | 0.965 | 12.86 | 11.69 |
| 0.32-0.45 | 0.211 | 0.970 | 0.939 | 6.54 | 6.32 |


### Red and blue against green (full render)

Self-check: green against green [0.0, 0.0] px; planted [(0.25, -0.4), (1.5, 0.75)], recovered [[0.216, -0.372], [1.495, 0.783]].

| Arm | Channel | Tiles | Median px | p90 px | Median by radius third (centre to corner) |
| --- | --- | --- | --- | --- | --- |
| default | red | 443 | 0.07 | 0.159 | [0.073, 0.061, 0.094] |
| default | blue | 443 | 0.072 | 0.207 | [0.048, 0.067, 0.162] |
| switch | red | 443 | 0.068 | 0.158 | [0.066, 0.058, 0.095] |
| switch | blue | 443 | 0.07 | 0.196 | [0.047, 0.063, 0.159] |
