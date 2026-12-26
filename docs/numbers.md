# Numbers

Measured on 2026-12-26 with bmerge 0.1.0 (release build, Blood 0.0.23), git 2.98.0 and macOS 27.2.1 on an Apple M5 with 10 cores. [`bench.py`](bench.py) makes the repositories, runs both sides and stops if bmerge names the wrong branch.

"Serial" is a plain merge train: merge one lane, run the gate, keep the lane if it passes, drop it if not. It always runs the gate once per lane.

## With a 1 second gate

Median of 3 rounds. `python3 docs/bench.py ./bmerge --rounds 3 --gate-seconds 1 --jobs 6`

| Scenario | bmerge gates | serial gates | bmerge | serial | Winner |
|---|---:|---:|---:|---:|---|
| 8 lanes, all clean | 1 | 8 | 1.25 s | 8.49 s | bmerge, 6.8x |
| 8 lanes, 1 bad | 6 | 8 | 6.70 s | 8.53 s | bmerge, 1.3x |
| 8 lanes, 2 bad | 11 | 8 | 12.07 s | 8.53 s | serial, 1.4x |
| 8 lanes, 1 bad pair | 10 | 8 | 10.93 s | 8.55 s | serial, 1.3x |
| 16 lanes, all clean | 1 | 16 | 1.38 s | 16.96 s | bmerge, 12.3x |
| 16 lanes, 1 bad | 7 | 16 | 7.88 s | 17.07 s | bmerge, 2.2x |

A "bad pair" is two lanes that each pass alone and fail together. The serial train drops the later one and does not say which lane it clashed with. bmerge names both.

## Without the gate

Median of 3 rounds, one scenario at a time, with a gate that returns at once. This is what bmerge itself costs. `python3 docs/bench.py ./bmerge --rounds 3 --gate-seconds 0`

| Scenario | bmerge | serial | Time spent folding |
|---|---:|---:|---:|
| 8 lanes, all clean | 0.23 s | 0.39 s | 63 ms |
| 8 lanes, 1 bad | 0.41 s | 0.33 s | 141 ms |
| 8 lanes, 2 bad | 0.75 s | 0.38 s | 246 ms |
| 8 lanes, 1 bad pair | 1.06 s | 0.53 s | 343 ms |
| 16 lanes, all clean | 0.40 s | 1.03 s | 123 ms |
| 16 lanes, 1 bad | 0.86 s | 0.88 s | 421 ms |

## Where the bad lane sits

Gate runs to find one bad lane, for every position it can have. `python3 docs/bench.py ./bmerge --positions`

| Lanes | First or last | Anywhere else |
|---:|---:|---:|
| 8 | 5 | 6 |
| 16 | 6 | 7 |

## Limitations

- The gate is a sleep. Gate counts carry over to a real gate, seconds do not.
- The repositories are tiny: one small file per lane. A large repository costs more to fold and to copy out for each gate run.
- The machine was busy with other work (load average 17), so the times without a gate are noisy.
- In the 1 second run, the six scenarios ran side by side.
- Two bad lanes were tried in one position only, lanes 3 and 6. The bad pair was lanes 2 and 6.
