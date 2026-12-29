# bmerge — Master Execution Plan (Slice 0 -> Slice 2)

> **Purpose:** Self-contained, agent-executable build plan for `bmerge` so any fresh session can pick up the next slice immediately.
>
> **Companion docs:** [DESIGN.md](DESIGN.md) · [STATUS.md](STATUS.md)

---

## Non-Negotiable Rules (Every Slice)
1. **Strictly non-destructive during simulation & bisect:** Never mutate `main`, branch refs, or developer worktrees during `check`/`bisect`; run gates only inside disposable temp checkouts/trees.
2. **Exact conflict & interaction attribution:** Distinguish cleanly between `TEXT_CONFLICT`, `SINGLE_POISON(branch)`, and `PAIRWISE_INTERACTION(branch_a, branch_b)`.
3. **Blazing fast git tree folding:** Pre-fold batches via `git merge-tree --write-tree` in milliseconds before ever launching a gate command.
4. **Public-repo hygiene:** Zero private client names, hostnames, secrets, or personal absolute paths committed to the repo.

---

## Slice 0 — Speculative Batch Tree Folder & Automatic `O(log N)` Poison Bisector (NEXT)
**Goal:** Build `bmerge check` and `bmerge bisect` in Blood `0.0.23` that speculatively folds N candidate branches onto a base commit in milliseconds, ejects text-conflicting branches up front, executes a caller-supplied `--gate-cmd` on the combined tree, and on failure runs automatic `O(log N)` bisect to separate all clean branches from single poison branches OR pairwise interaction conflicts.

### 0.1 Speculative Tree Folder (`fold.blood`)
- Implement iterative read-only `git merge-tree --write-tree <acc> <recorded-commit>` folding for an ordered list of candidate branches `[b1, b2, ..., bN]`.
- For each branch:
  - If merge-tree succeeds -> advance with a two-parent commit. Stop on missing history.
  - If merge-tree reports conflicts -> extract exact conflicting file paths, record `TEXT_CONFLICT(branch, files)`, eject it cleanly, and keep folding the remaining branches!
- Materialize any folded tree SHA into an isolated disposable temp directory (`git archive` or `git worktree add --detach` / `read-tree` in temp dir, cleaned up via `defer`) to run `--gate-cmd`.

### 0.2 Automatic `O(log N)` Bisect & Pairwise Interaction Detector (`bisect.blood`)
- Run `--gate-cmd` once on the full conflict-free batch `[b1..bN]`:
  - **Green:** return `BATCH_GREEN` with all N branches approved in 1 gate run!
  - **Red:** probe the base and first subsets. Return `BASE_RED` without blame if all fail. Otherwise recursively bisect (`left = [b1..mid]`, `right = [mid+1..bN]`):
    - If one half passes and one half fails, keep the passing half as `CLEAN` and bisect only the failing half until every single poison branch is isolated (`SINGLE_POISON(b, failure_snippet)`).
    - If **both** halves pass individually while their union fails -> run focused cross-bisect to pinpoint the minimal conflicting pair `PAIRWISE_INTERACTION(b_left, b_right, failure_snippet)`!
    - Always finish by verifying the final surviving `CLEAN` set together passes `--gate-cmd` (zero unverified survivors!).
- Emit crisp human-readable report + strict `--json` output (including `gate_runs_executed` vs serial `N` runs saved, exact `fold_ms`, `total_ms`, `clean_branches`, `ejected_conflicts`, `poison_branches`, `interactions`).

### 0.3 Verification & Torture Suite (`merge_tests.blood`)
- Build real temporary multi-branch git repo integration tests proving:
  1. **8-branch happy path:** 8 clean branches land in **1 gate run** (8x fewer gates than serial!).
  2. **1 text-conflict branch + 5 clean branches:** conflict branch ejected in milliseconds before running the gate; 5 clean branches pass in 1 gate run.
  3. **1 poison branch hidden among 8 branches:** isolated in `O(log N)` steps (including the base probe), 7 clean branches verified green together!
  4. **Pairwise semantic interaction (`A` passes alone, `B` passes alone, `A + B` fails together):** detected as `PAIRWISE_INTERACTION(A, B)` with zero misblame!
  5. **2 poison branches among 8:** both isolated cleanly, remaining 6 verified green!
  6. **Zero mutation invariant:** `main` HEAD, all branch refs, and working tree are byte-identical before and after `bmerge bisect`.
- Run `blood check`, `blood lint`, `blood test`, and `blood build --release -o ./bmerge`.

---

## Slice 1 — Parallel Speculative Bisect + Producer-Before-Consumer Ordering (`bdiff-live` Integration)
- Run left/right bisect halves concurrently across isolated temp checkouts (`std.tasks.PoolTasks`) to halve bisect wall time.
- Accept optional `bdiff-live` dependency hints to order producer lanes ahead of consumer lanes automatically.

---

## Slice 2 — Safe Train Conductor Integration (`bmerge apply`)
- Atomic fast-forward / merge-commit application with receipt output compatible with existing merge-train conductors behind `BMERGE_OFF=1`.
