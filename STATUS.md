# bmerge Status

- **Toolchain:** Blood `0.0.23`
- **Status:** **Slice 1 complete** — Parallel Speculative Bisect (`--jobs N`), Producer-Before-Consumer Ordering (`--bdiff-json` / `--depends`), and Safe Train Dry-Run Receipt (`bmerge plan --receipt`) verified and built (`./bmerge`); ready for **Slice 2**

## Milestones

| Milestone | Status | Notes |
|---|---|---|
| Repo bootstrap & architecture | Done | Standalone Blood package + `DESIGN.md` / `PLAN.md` |
| **Slice 0:** `bmerge check` & `bmerge bisect` (read-only `git merge-tree` batch fold + `O(log N)` poison & pairwise interaction isolator) | Done | `fold.blood`, `bisect.blood`, `main.blood`, `merge_tests.blood` (`blood check`, `blood lint`, `blood test`, release build all green) |
| **Slice 1:** Parallel speculative bisect (`--jobs N` via `PoolTasks`) + `bdiff-live` producer-before-consumer ordering (`order.blood`) + atomic train receipt (`bmerge plan`) | Done | `order.blood`, `plan.blood`, thread-safe `Mutex` cache + concurrent bisect halves, `17/17` tests passing, `0` lint findings |
| **Slice 2:** Safe merge-train conductor integration (`bmerge apply`) behind `BMERGE_OFF=1` | Next | Atomic fast-forward / merge-commit application consuming Slice 1 receipts |

## Slice 1 Verification Summary

- `blood check`: **pass** (`ok: check`)
- `blood lint`: **pass** (`0` lint findings)
- `blood test`: **pass** (`17/17` tests passing across real temporary multi-branch git repositories)
  - All 11 Slice 0 invariants preserved (8-branch happy path in 1 gate run, text conflict pre-ejection, 1-poison `O(log N)` isolation, pairwise semantic interaction without misblame, 2-poison isolation, zero-mutation invariant, diverged merge-base preservation, deduplication, CLI & JSON contracts)
  - Parallel `--jobs 4` matches serial `--jobs 1` 100% (`clean_branches`, `poison_branches`, `interactions`, `final_tree_sha`) on 1-poison, 2-poison, and pairwise-interaction 8-branch suites
  - Parallel `--jobs 4` measurably cuts wall time vs `--jobs 1` on slow gates (100 ms sleep gate test + 150 ms live benchmark)
  - Producer-before-consumer topological ordering from `--bdiff-json` (`bdiff-live scan --json` worktree + directed `signature`/`schema`/`flag_export` alerts, ignoring symmetric `merge3`/`manifest` alerts) and `--depends "consumer:producer,..."`
  - Cycle-safe topological sort detects 2-node cycles, multi-node cycles with downstream consumers, and self-loops gracefully without hanging or dropping branches
  - `bmerge plan --receipt PATH` writes a deterministic, atomic `bmerge.train_receipt.v1` JSON receipt (`dry_run: true`, `conductor_opt_out_env: "BMERGE_OFF=1"`, `branch_shas`, `reordered_branches`, `ordering_reasons`, `land_branches`) with zero leftover temp files and zero repo mutation (`HEAD`, all refs, `git status`, tracked edits, and untracked files byte-identical)
- `blood build --release -o ./bmerge`: **pass**

## Live 8-Branch Release Benchmarks (`./bmerge`)

### Slice 1 Parallel Speedup (`--jobs 1` vs `--jobs 4`, 150 ms Python gate)

Measured against temporary 8-branch git repositories with a realistic 150 ms verification gate (`python3 gate.py`) using the release binary (`./bmerge bisect --json`):

| Scenario (8 candidate branches, 150 ms gate) | `--jobs 1` (`total_ms` / gates) | `--jobs 4` (`total_ms` / gates) | Wall-Time Speedup | Exact Match (`clean`, `poison`, `interactions`, `tree`) |
|---|---:|---:|---:|---|
| 1 poison (`lane-6`) among 8 | 1,867 ms (6 gates) | 1,141 ms (9 gates) | **1.64x** | 100% identical (`7` clean, `SINGLE_POISON(lane-6)`) |
| 2 poisons (`lane-3`, `lane-7`) among 8 | 3,128 ms (11 gates) | 1,299 ms (10 gates) | **2.41x** | 100% identical (`6` clean, `lane-3` + `lane-7` isolated) |
| 1 pairwise (`lane-2` + `lane-6`) among 8 | 2,660 ms (10 gates) | 1,970 ms (19 gates) | **1.35x** | 100% identical (`6` clean, `PAIRWISE_INTERACTION(lane-2, lane-6)`) |

- `bmerge plan --jobs 4 --bdiff-json ... --receipt ... --json` on the 8-branch 1-poison suite completed in **1,006 ms**, reordered producer ahead of consumer, emitted `LAND_PARTIAL` with `BMERGE_OFF=1` opt-out metadata, wrote the receipt atomically, and left `HEAD` and all refs byte-identical.

### Slice 0 Fast-Gate Baseline (`--jobs 1`, minimal Python gate)

| Scenario (8 candidate branches) | Status | `fold_ms` | `total_ms` | `gate_runs_executed` | `serial_runs_saved` | Outcome |
|---|---|---:|---:|---:|---:|---|
| 8 clean branches (happy path) | `BATCH_GREEN` | 47 ms | 180 ms | 1 | 7 | 8 clean verified in 1 gate cycle |
| 1 text conflict + 7 clean | `BATCH_GREEN` | 41 ms | 161 ms | 1 | 6 | `TEXT_CONFLICT(lane-4): shared.cfg` ejected pre-gate; 7 clean in 1 run |
| 1 poison (`lane-6`) among 8 | `BISECT_COMPLETE` | 155 ms | 445 ms | 6 | 2 | `SINGLE_POISON(lane-6)` isolated; 7 clean verified green |
| 1 pairwise (`lane-2` + `lane-6`) among 8 | `BISECT_COMPLETE` | 180 ms | 567 ms | 10 | 0 | `PAIRWISE_INTERACTION(lane-2, lane-6)` isolated with zero misblame; 6 clean verified green |
