# bmerge Status

- **Version:** `1.6.0`
- **Toolchain:** Blood `0.0.28`
- **Dependency:** `btelemetry` 0.2.0
- **Status:** **Slice 2 + Adversarial Torture & Concurrency Stress Pass complete** — Safe Atomic Batch Landing (`bmerge apply`), Transactional CAS Base/Rollback Ref Updates, Rollback (`bmerge rollback`), `BMERGE_OFF=1` Opt-Out, and `bmerge torture-check [--all] [--json]` (`13/13 PASS`) verified and built (`./bmerge`)

## Milestones

| Milestone | Status | Notes |
|---|---|---|
| Repo bootstrap & architecture | Done | Standalone Blood package + `DESIGN.md` / `PLAN.md` |
| **Slice 0:** `bmerge check` & `bmerge bisect` (read-only `git merge-tree` batch fold + `O(log N)` poison & pairwise interaction isolator) | Done | `fold.blood`, `bisect.blood`, `main.blood`, `merge_tests.blood` (`blood check`, `blood lint`, `blood test`, release build all green) |
| **Slice 1:** Parallel speculative bisect (`--jobs N` via `PoolTasks`) + `bdiff-live` producer-before-consumer ordering (`order.blood`) + atomic train receipt (`bmerge plan`) | Done | `order.blood`, `plan.blood`, thread-safe `Mutex` cache + concurrent bisect halves, `17/17` tests passing, `0` lint findings |
| **Slice 2:** Safe merge-train conductor integration (`bmerge apply` & `bmerge rollback`) behind `BMERGE_OFF=1` | Done | `apply.blood`, `apply_tests.blood`, receipt integrity & `branch_shas` check, kernel-atomic CAS `git update-ref`, rollback ref, `25/25` tests passing, `0` lint findings |
| **Adversarial Torture & Concurrency Pass:** `bmerge torture-check [--all] [--json]` | Done | `torture.blood`, `torture_audit.blood`, `torture_tests.blood`, `57/57` tests passing, `0` lint findings, `13/13 PASS` release CLI torture suite, 4 real concurrency/cleanup/tamper bugs fixed |

## Adversarial Torture & Concurrency Stress Pass (`./bmerge torture-check --all`)

Version 1.6.0 reports the recorded commit for every lane in check, bisect and plan JSON. The CLI test covers a conflict, its deferred consumer and a failed gate in one train. Torture #13 checks both interruption signals in all three modes.

- `blood check`: **pass** (`ok: check`)
- `blood lint`: **pass** (`0` lint findings)
- `blood test`: **pass** (`57/57` tests passing)
- `blood build --release -o ./bmerge`: **pass**
- `./bmerge torture-check --all`: **13/13 PASS**

The train verifies stacked edits and deletions against the landed tree, rejects missing history and nonlocal destinations, and pins parallel probes to recorded commits. Red batches test the base. Explicit dependency failures defer consumers. Split mode batches 200 pairs per call. Gates stream logs to disk and stop their process groups on interruption. The CLI checks dry runs, quotes recovery commands and emits compact JSON errors.

Current coverage includes rejection of dirty and unsynchronized checkouts, clean checkout updates, author and committer overrides, and one-shot gate recovery. See [the CLI guide](README.md#landing-a-train) for the new defaults.

### Historical measurements before retries and checkout synchronization

| Torture Case | Result | Elapsed | Verified Invariants |
|---|---|---:|---|
| `torture_1_concurrent_cas_apply_race` | **PASS** | 2,067 ms | 3/3 simultaneous dual-process `./bmerge apply` CAS races (distinct & shared `--rollback-ref`): strictly 1 `APPLIED` + 1 `REFUSED_BASE_MOVED`, 0 leaked refs, 0 lost commits, `git fsck --full --strict` clean |
| `torture_2_binary_rename_symlink_mode_batch` | **PASS** | 1,559 ms | 6-branch batch: 268-byte binary w/ NULs, `git mv` rename, POSIX symlink (`120000`), executable script (`100755`), deletion, code edit -> byte-for-byte verified -> `rollback` restored exact tree |
| `torture_3_16_branch_mixed_chaos` | **PASS** | 4,932 ms | 16 branches (`--jobs 4`): 11 clean landed atomically (`plan=2,122 ms`, `apply=546 ms`, `30` gates), 1 text conflict ejected pre-gate, 2 independent poisons + 1 pairwise interaction isolated with 0 misblame, `git fsck --full --strict` clean |
| `torture_4_hostile_gate_crash_and_cleanup` | **PASS** | 634 ms | `SIGKILL` + `chmod 000/555` locked dirs & 5.4 MB non-UTF-8 stderr + `SIGABRT` + `$TMPDIR` debris: zero crashes, bounded snippet, 0 leaked temp dirs/worktrees, source repo byte-identical |
| `torture_5_tampered_receipt_and_rollback_cas` | **PASS** | 1,130 ms | Truncated/corrupt JSON, wrong & empty `final_tree_sha` (both normal & `--dry-run`), and post-apply moved-`main` rollback all refused cleanly with 0 ref mutations |
| `torture_6_dirty_worktree_and_bmerge_off` | **PASS** | 1,162 ms | Uncommitted tracked edit + staged index blob (`git ls-files -s` / `cat-file`) + untracked file 100% untouched across `plan`, `BMERGE_OFF=1`, `apply`, and `rollback` |

### Real Bugs Uncovered & Fixed During Torture Pass

1. **Non-atomic `--rollback-ref` leak under concurrent CAS races (`apply.blood`):** Losing concurrent `bmerge apply` processes previously wrote `--rollback-ref` before the CAS `git update-ref` on `--base` failed. Fixed by executing both `--base` (CAS) and `--rollback-ref` inside a single atomic `git update-ref --stdin -z` transaction.
2. **Transient `.lock` contention failure in concurrent CAS updates (`apply.blood`):** Added bounded retry/backoff on transient git ref `.lock` contention inside `cas_update_ref` so simultaneous racers cleanly observe the winning commit and return `REFUSED_BASE_MOVED` instead of hard-failing.
3. **Temp directory leak on hostile gates creating `chmod 000`/`555` dirs or `$TMPDIR` debris (`fold.blood`, `bisect.blood`):** Sandboxed each gate's `TMPDIR` inside `job_dir/tmp` and added `remove_dir_force` (`chmod -R u+rwx` fallback before `remove_tree`) via `defer`, eliminating all leaked temp directories; also bounded `make_failure_snippet` input slicing to O(1) memory on multi-megabyte noisy stderr.
4. **Empty `final_tree_sha` & `--dry-run` tree-tamper bypass (`apply.blood`):** `read_and_validate_receipt` now rejects empty `final_tree_sha`, and `run_apply` speculatively folds and verifies `final_tree_sha` before `--dry-run` returns or any landing refs move.

## Historical Slice 2 Verification Summary

- `blood check`: **pass** (`ok: check`)
- `blood lint`: **pass** (`0` lint findings)
- `blood test`: **pass** (`25/25` tests passing across real temporary multi-branch git repositories — all 17 Slice 0/1 tests + 8 new Slice 2 integration & adversarial tests)
  - Full `bmerge plan` -> `bmerge apply` lands 6 clean branches onto `main` atomically via a clean merge-commit sequence preserving every branch's full commit history, verifies `final_tree_sha`, writes `--rollback-ref`, leaves dirty tracked & untracked worktree files untouched, and passes `git fsck --full --strict`
  - `LAND_PARTIAL` receipt (1 poison branch ejected, 5 clean) lands strictly the 5 clean branches and excludes the poison branch completely
  - CAS protection (`REFUSED_BASE_MOVED`): advancing `main` after `bmerge plan` refuses cleanly with zero ref changes and emits a `refold_hint` (honoring custom `--refold-cmd`)
  - Stale branch protection (`REFUSED_STALE_BRANCH`): pushing a late unverified commit to any land branch after `bmerge plan` refuses cleanly with exact `stale_branches` attribution and zero ref changes
  - `bmerge rollback --sync-worktree` atomically restores `main` to `old_base_sha` via CAS `git update-ref` (and refuses cleanly with `REFUSED_BASE_MOVED` if `--expected-current` does not match)
  - Successful `--dry-run` and `BMERGE_OFF=1` exit cleanly (`0`) with zero ref changes and valid `bmerge.apply_receipt.v1` JSON (`status`, `old_base_sha`, `new_base_sha`, `rollback_sha`, `landed_branches`, `elapsed_ms`)
  - Invalid receipts (`HOLD_ALL` decision, wrong `schema_version`, empty `land_branches`, missing `branch_shas`) are rejected before touching any refs
- `blood build --release -o ./bmerge`: **pass**

### Slice 2 Live Release CLI Latencies (`./bmerge`, 6-branch repo)

| Operation | Status | Exit Code | `elapsed_ms` | Ref / Integrity Check |
|---|---|---:|---:|---|
| `BMERGE_OFF=1 ./bmerge apply --json` | `REFUSED_OFF` | `0` | **9 ms** | 0 ref changes |
| `./bmerge apply --json` (after `main` moved) | `REFUSED_BASE_MOVED` | `1` | **12 ms** | 0 ref changes |
| `./bmerge apply --dry-run --json` | `DRY_RUN` | `0` | **66 ms** | 0 ref changes |
| `./bmerge apply --rollback-ref ... --json` (6 branches) | `APPLIED` | `0` | **315 ms** | 6 merge commits landed, `git fsck --full --strict` clean |
| `./bmerge rollback --sync-worktree --to <old> --expected-current <new> --json` | `ROLLED_BACK` | `0` | **40 ms** | `main` atomically restored to `old_base_sha` |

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
