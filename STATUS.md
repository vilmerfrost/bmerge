# bmerge Status

- **Toolchain:** Blood `0.0.23`
- **Status:** **Slice 0 complete** — `bmerge check` & `bmerge bisect` verified and built (`./bmerge`); ready for **Slice 1**

## Milestones

| Milestone | Status | Notes |
|---|---|---|
| Repo bootstrap & architecture | Done | Standalone Blood package + `DESIGN.md` / `PLAN.md` |
| **Slice 0:** `bmerge check` & `bmerge bisect` (read-only `git merge-tree` batch fold + `O(log N)` poison & pairwise interaction isolator) | Done | `fold.blood`, `bisect.blood`, `main.blood`, `merge_tests.blood` (`blood check`, `blood lint`, `blood test`, release build all green) |
| **Slice 1:** Parallel speculative bisect + `bdiff-live` ordering hints | Next | Concurrent bisect halves via `PoolTasks` |
| **Slice 2:** Safe merge-train conductor integration behind `BMERGE_OFF=1` | Planned | Atomic batch landing + receipts |

## Slice 0 Verification Summary

- `blood check`: **pass** (`ok: check`)
- `blood lint`: **pass** (`0` lint findings)
- `blood test`: **pass** (`11/11` tests passing across real temporary multi-branch git repositories)
  - 8 clean branches verified in 1 gate run (`8x` fewer gate cycles, `7` serial runs saved)
  - 1 text-conflicting branch + 5 clean branches (`TEXT_CONFLICT` with exact conflicting paths ejected before gate; 5 clean pass in 1 gate run)
  - 1 hidden poison branch among 8 isolated in `O(log N)` gate runs (`6` runs vs `8` serial); 7 clean verified green together
  - Pairwise semantic interaction (`A` passes alone, `B` passes alone, `A + B` fails together) reported as `PAIRWISE_INTERACTION(A, B)` with zero misblame
  - 2 poison branches among 8 both isolated cleanly; 6 clean verified green together
  - Zero mutation invariant verified (`HEAD`, all refs, `git status`, tracked edits, and untracked files byte-identical before and after `bisect`)
  - `bmerge check` fast-fail, diverged merge-base preservation, duplicate branch deduplication, CLI parsing, and strict `--json` schema contract
- `blood build --release -o ./bmerge`: **pass**

## Live 8-Branch Release Benchmark (`./bmerge bisect --json`)

Measured against temporary 8-branch git repositories with a Python verification gate (`python3 test_gate.py`):

| Scenario (8 candidate branches) | Status | `fold_ms` | `total_ms` | `gate_runs_executed` | `serial_runs_saved` | Outcome |
|---|---|---:|---:|---:|---:|---|
| 8 clean branches (happy path) | `BATCH_GREEN` | 47 ms | 180 ms | 1 | 7 | 8 clean verified in 1 gate cycle |
| 1 text conflict + 7 clean | `BATCH_GREEN` | 41 ms | 161 ms | 1 | 6 | `TEXT_CONFLICT(lane-4): shared.cfg` ejected pre-gate; 7 clean in 1 run |
| 1 poison (`lane-6`) among 8 | `BISECT_COMPLETE` | 155 ms | 445 ms | 6 | 2 | `SINGLE_POISON(lane-6)` isolated; 7 clean verified green |
| 1 pairwise (`lane-2` + `lane-6`) among 8 | `BISECT_COMPLETE` | 180 ms | 567 ms | 10 | 0 | `PAIRWISE_INTERACTION(lane-2, lane-6)` isolated with zero misblame; 6 clean verified green |
