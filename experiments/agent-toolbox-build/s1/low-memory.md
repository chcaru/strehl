# Can a fill or a whole render run in 20 GB of commit?

**No, not with today's switches on a stack with highlight groups.** The least that the code allows is about 25 to 28 GB
(DERIVED), against 31.9 to 33.5 GB today (MEASURED). The bar for a trial was 20 GB, so **none was run**.
GB is 2^30 bytes. The case is a four-shot stack of 61 MP, 131 planes, with highlight groups, folded on the card.

| What holds it at the peak of the fold | GB today | Switch that lowers it | GB at its least |
| --- | --- | --- | --- |
| Card: the fold's work space, with the window's 0.08 | 1.5 | none | 1.5 |
| Card: the sums, one set for each half-stack | 7.1 | none without another picture | 7.1 |
| Card: raw shots 1.0, colour planes 1.2, highlight shots 0.9, glint layer 0.7 | 3.9 | none without another picture | 3.9 |
| Upload buffers in the PC's memory, base and highlight | 1.8 | none | 1.8 |
| The four-shot check, two places on the card | 2.2 | none that helps (below) | 2.2 |
| Files read ahead, and their spare buffers | 2.3 | `STREHL_READ_AHEAD_MB=64` | 0.3 |
| Planes decoded ahead (8 at most), and two at the fold | up to 4.5 | `STREHL_DECODE_THREADS=1` | about 1.4 |
| Spare buffers of the groups' shots | 1.0 | none | 1.0 |
| Highlight groups kept decoded, five or so | 2.3 | none | 2.3 |
| Shorter highlight groups while they are fused in | up to 2.7 | `STREHL_HIGHLIGHT_LOADERS=1` | up to 0.9 |
| Program and driver | about 1 (ARGUED) | none | about 1 |
| Sum | 28 to 30 | | about 23 |
| Not explained: measured less summed | 2 to 5 | unknown | 2 to 5 |

The first four rows follow from the buffers' sizes in `strehl-gpu`; rows 1 and 2 give the 8.7 GB that the program prints.

- **The decode window has a floor of 8 planes in the code.** One thread does not lower it. It only keeps it from filling, because
  one thread is slower than the card. So 1.4 is what to expect, not a bound.
- `STREHL_PYRAMID_WORKERS=1` lowers only what comes after the fold. `STREHL_PYRAMID_LOOKAHEAD` does nothing on the card's
  route. The memory budget is a constant, and another value would change the bytes: it sets how the sums are grouped.
- `STREHL_GROUP_CHECK_DEVICE=off` moves the check's tables into the PC's memory. A group journal that an earlier render filled saves it all.
- A fill is a whole render plus the window: 0.08 GB on the card and little more in memory. **The whole render needs no less.**

## The other routes do not get there either (MEASURED by other lanes, one run each)

| Route | Peak GB |
| --- | --- |
| Card, 512 MB ahead, 3 decoders, 1 worker, close-up stack (33.0 to 34.4 without) | 31.4 |
| Card, 512 MB, 2 decoders, 1 worker, restoration off: **another picture** | 25.8 |
| Fold on the processor, the same small settings (8 to 20 minutes) | 24.3 to 27.6 |
| Card folds, processor prepares (`STREHL_GPU_PREP=off`), usual settings (13 minutes) | 32.5 |

Stacks without highlight groups peak at 23.9 to 24.8 today; at the least settings about 19 to 22 (DERIVED).

## Can these switches change a pixel?

No (from the code). A decode gives the same samples whenever it runs, planes are folded in their order, and the groups of the sums follow
from the picture's size, not from threads. MEASURED elsewhere, whole masters equal: 4 decoders, 1,024 MB, 2 workers against the
defaults; 3 decoders, 512 MB, 1 worker; and 2 decoders with 1 loader. One decoder, 64 MB and a fill's planes: not tried.
`STREHL_HIGHLIGHT_LOADERS` is not on the window's list of quiet switches: with it, the same samples get another folder name.

## What the 31 GB are

About half is commit that is never in memory. On the card a render peaks at 14 to 16 GB in memory and 31 to 34 committed; the
same stack folded on the processor has 26.7 and 27.6 (MEASURED). The rest is the card's own memory, which Windows
counts against commit (ARGUED from that gap). The page file here is managed by Windows and under a tenth of it is used.
