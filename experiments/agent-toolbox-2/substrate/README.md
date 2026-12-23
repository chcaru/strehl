# Probes for the note on the substrate

The note is `docs/proposals/agent-toolbox-2/substrate.md`. Nothing here is part of the product.

| File | What it does |
| --- | --- |
| `probe/` | A small Rust program on `strehl-core`'s own pyramid operators. It folds the four green sites of a dumped rectangle under several rules, keeps less than all planes in several ways, decides again from what was kept, and compares. |
| `probe/src/main.rs` | The fold, the short lists (best planes; runs of planes), the certificates, the receipts. |
| `probe/src/skyline.rs` | The front with a margin (`skyline`), and the same as a file would hold it (`stored`). |
| `probe/src/fan.rs` | The range of light on the front as a hunting map; the rule from one example (`fan`). |
| `pack.py` | Packed size of the stored front. |
| `window.py` | Named shared memory, an edit made copy-on-write, and finding it again. |
| `tables/` | What they printed. `r0`: 1792 x 1408 merge px with hard glints. `r1`: 1024 x 1024, calmer. `front-stored-byte`: the first try, evidence in one byte, refused. |

Input: the per-plane dump that the review of the haze rule made (131 planes, not in Git). Build and run:

```sh
CARGO_INCREMENTAL=0 cargo build --release --offline --locked --jobs 6
undecided-probe <dump> 1 1024 1024 0 896 <out> 1024,2816 900,2700        # lists, receipts
undecided-probe <dump> 1 1024 1024 0 896 <out> skyline                   # the front
undecided-probe <dump> 1 1024 1024 0 896 <out> stored                    # as a file holds it
undecided-probe <dump> 0 1792 1408 1792 640 <out> fan 4431,3248 6350,3750
python -B pack.py <out>/kept8.bin 1048576
python -B window.py .
```

Checks inside: the default must equal the device's own planes, and must not when those are moved by one;
the front that keeps every plane must give an error of 0; random bytes must not pack; the edit found must be
the pages written. The PC was shared with other work, so every time is for orientation only.
