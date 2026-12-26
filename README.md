# bmerge

**Speculative batch merge-train & automatic `O(log N)` poison-branch bisector, written in Blood.**

`bmerge` folds N ready branches in `<50 ms` via read-only `git merge-tree`, verifies all N together in one gate run, and on failure automatically isolates single poison branches or pairwise interactions in `O(log N)` steps so clean lanes land immediately.

See [DESIGN.md](DESIGN.md), [PLAN.md](PLAN.md), and [STATUS.md](STATUS.md).
