# bmerge Status

- **Toolchain:** Blood `0.0.23`
- **Status:** Bootstrapped — ready for **Slice 0 (Speculative Batch Tree Folder & Automatic `O(log N)` Bisector)**

## Milestones

| Milestone | Status | Notes |
|---|---|---|
| Repo bootstrap & architecture | Done | Standalone Blood package + `DESIGN.md` / `PLAN.md` |
| **Slice 0:** `bmerge check` & `bmerge bisect` (read-only `git merge-tree` batch fold + `O(log N)` poison & pairwise interaction isolator) | Next | Target: 8 clean lanes in 1 gate cycle; exact poison & pairwise isolation |
| **Slice 1:** Parallel speculative bisect + `bdiff-live` ordering hints | Planned | Concurrent bisect halves via `PoolTasks` |
| **Slice 2:** Safe merge-train conductor integration behind `BMERGE_OFF=1` | Planned | Atomic batch landing + receipts |
