# bmerge Architecture & Design

## Core Thesis

Eliminate the serial merge-train bottleneck for 10–20 parallel AI agent lanes using **one native Blood `0.0.23+` engine** that speculatively combines N ready branches in `<50 ms` via read-only `git merge-tree --write-tree`, runs the test gate **once** on the combined batch, lands all N branches together when green, and automatically isolates any single poison branch in **`O(log N)` parallel bisect steps** when red — landing all clean lanes immediately without blocking the train.

---

## Why Serial Merge Trains Collapse at 10–20 Lanes

- **Serial train:** 8 ready lanes = 8 rebases + 8 full gate runs; if Lane 4 breaks Lane 2, everything behind Lane 4 stalls while humans or coordinators manually diagnose which branch caused the failure.
- **`bmerge` speculative batch train:**
  1. **Zero-mutation speculative fold (`<50 ms`):** Folds `base + L1 + L2 + ... + LN` in memory/git object DB via `git merge-tree --write-tree` (never touches the main checkout or any lane worktree!).
  2. **Conflict pre-ejection** uses recorded commits and two-parent folds. Git must find shared history. Conflicts remove the lane and defer its declared consumers.
  3. **Single-gate happy path:** Materializes one disposable checkout/worktree for the combined tree and runs the configured gate command (`--gate-cmd`, e.g. `btest` or project tests) **once**. If green -> **all N lanes pass in 1 gate cycle!**
  4. **Automatic `O(log N)` bisect on failure:** For `plan` and `bisect`, each failing gate gets one retry in a fresh checkout by default (`--retry-failed N`). If the combined batch still fails, `bmerge` automatically bisects `[L1..Lk]` vs `[Lk+1..LN]`:
     - Stop with `BASE_RED` if the base and all first-wave subsets fail.
     - Isolate failing lanes or interactions and defer transitive consumers.
     - Verify the remaining set together. Only `apply` can land that set on a local branch after checking the final commit tree.

---

## Hard Safety Invariants

1. **Zero mutation during `plan` / `check` / `bisect`:** Uses only read-only `git merge-tree` + disposable temp worktrees/clones; never modifies `main` or any branch unless an explicit apply verb is invoked.
2. **Handles pairwise interaction bugs too:** If `La` passes alone and `Lb` passes alone, but `La + Lb` fails together, `bmerge` explicitly detects and reports `PAIRWISE_INTERACTION(La, Lb)` instead of misblaming one branch!
3. **Deterministic & resumable JSON plans:** Emits exact machine-readable batch/bisect decisions (`--json`) ready to plug straight into any existing merge-train conductor.
