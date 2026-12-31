[![BloodPkg](https://bloodpkg.org/badge/vilmerfrost/bmerge.svg)](https://bloodpkg.org/pkg/vilmerfrost/bmerge/)

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="logo/wordmark-dark.svg">
  <img src="logo/wordmark-light.svg" alt="bmerge" height="56">
</picture>

## Version 1.7.0

`btelemetry` 0.4.0 records refused apply and rollback receipts as `refused`, including a `BMERGE_OFF=1` no-op that exits 0.

Run `bmerge --help` for a complete `plan -> verify-remote -> apply -> rollback` example. The example previews rollback with `--dry-run`. All commands use the current directory unless you pass `--repo PATH`.

Use `bmerge COMMAND --help` for usage. Value options accept `--flag value` and `--flag=value`. Inapplicable flags, repeated single-value options and missing inputs exit 2 with a hint for that command. `--json` emits one compact object on stdout. Errors on exit 2 include `status` (`ERROR`), `kind`, `detail` and `hint`.

bmerge tests a queue of ready branches together instead of one at a time, in [Blood](https://blood-lang.org). It folds them into one tree and runs your gate once. If the gate fails, it finds the branch that broke it, or the two branches that only break together.

`plan` records the tested tree and branch heads in a receipt. `apply` verifies that receipt and updates the base and optional rollback ref in one compare-and-swap transaction.

## What the receipt proves

With `--json`, `check`, `bisect` and `plan` report the full base SHA in `base_commit` and one `{branch, commit_sha}` entry per lane in `branch_shas`, in `reordered_branches` order. Match the names in `ejected_conflicts`, `poison_branches`, `interactions` and `deferred_branches` to those entries to recover the exact heads from the run. Only `plan` produces a receipt for `apply`.

Git selects the merge base from both parents of each speculative merge. Every probe uses the recorded commits, even if a branch moves while a gate runs. Missing history in a shallow clone or unrelated branch stops the fold with exit 2. Fetch the shared history before retrying. Apply checks the tree of the actual landing commit against `final_tree_sha` before updating any ref.

Use `--depends consumer:producer` to require both lanes. Each name must occur in `--branches`, with or without `refs/heads/`. If a producer conflicts or fails, its direct and transitive consumers are deferred. Only the remaining set can pass the gate and land.

After a red batch, `plan` and `bisect` test the base alongside the first subsets. If the base also fails and no subset passes, expect `BASE_RED`, no poison verdicts and a plan decision of `HOLD_ALL`. Check the gate and base first. A passing subset can repair the base, so the search continues in that case.

### Disposable verification

Each gate gets a fresh checkout without `.git`, a private `TMPDIR`, stdin from `/dev/null` and `GIT_TERMINAL_PROMPT=0`. Install the gate tools in the guest before you run the train. For example, in a Boat guest with the repository and its local branches, run

```sh
bmerge bisect --base main --branches lane-1,lane-2 --gate-cmd 'blood test' --jobs 2 --json
```

Both gate streams go to a disposable `gate.log`. Failure reports retain up to 480 bytes from the end. SIGINT and SIGTERM cancel active gate process groups, remove temporary checkouts and exit 130 and 143 respectively.

## Landing a train

```sh
receipt=$(mktemp)
./bmerge plan --repo . --base main --branches lane-1,lane-2 --gate-cmd "make test" --receipt "$receipt"
./bmerge apply --repo . --receipt "$receipt" --sync-worktree
```

Keep the receipt outside the checkout. If the target branch is checked out, `apply` and `rollback` exit 1 with `REFUSED_WORKTREE` unless the index and worktree are clean and you pass `--sync-worktree`. This includes untracked files. After the atomic ref update, Git updates the checkout with `read-tree -m -u` and verifies clean status. If concurrent changes prevent synchronization, `SYNC_FAILED` reports the advanced ref and exits 1. Inspect `git status` before proceeding. Both commands check all Git worktrees. If another checkout holds the target branch, they refuse even with `--sync-worktree`. Run from the checkout that holds the branch. A branch checked out nowhere needs no sync. `--dry-run` makes the same checkout checks and lists up to five dirty entries without moving refs or updating files. Only local branches under `refs/heads/` can be applied or rolled back.

Receipts store the gate command and plan inputs so `REFOLD_HINT` can replay them from the same directory. Keep credentials in the environment. Older receipts without a gate need `--refold-cmd` for a hint. Use `ROLLBACK_CMD` to undo a landing. The raw `GIT_ROLLBACK` command only appears for a base with no checkout.

`--rollback-ref` saves the old base commit. It must be under `refs/bmerge/rollback/`, so `apply` can never write over your branches, tags, remote refs or another tool's refs.

Set `BMERGE_OFF=1` to stop `apply` and `rollback`. They change nothing, report `REFUSED_OFF` and exit 0. `plan` and `bisect` still run.

Set `--author-name NAME` and `--author-email EMAIL` to override both author and committer on landed commits. Each missing field uses Git's configured value, then `bmerge` or `bmerge@localhost`.

`bisect` and `plan` retry a failing gate once in a fresh checkout before marking a candidate bad. Set `--retry-failed N` to change the number of extra attempts or use `0` to disable retries. Reports count all attempts in `gate_runs_executed`, extra attempts in `retries_used` and candidates saved by retries in `flaky_recovered`.

## Splitting a train and checking the remote

```sh
bmerge plan --repo . --base main --branches one,two,three --gate-cmd 'blood test' \
  --overlap-strategy split --branch-meta ../meta.json --receipt ../plan.json --json
bmerge verify-remote --repo . --expected-sha "$(git rev-parse main)" --json
```

With `split`, Git checks up to 200 branch pairs per `merge-tree --stdin` call. The planner finds the largest conflict-free set, breaking ties in candidate order after dependency ordering. It then defers any consumer whose `--depends` producer was deferred, including transitive consumers. If all selected branches depend on deferred branches, the first eligible producer goes first. A conflict cycle with no eligible producer stops the plan. The planner repeats on the remainder. The v1 receipt lists `cohorts` by name and branch, and `deferred_branches` with the conflicting members of `cohort_a` and reason `TEXT_CONFLICT` or `depends on deferred branch <producer>`. Only the first cohort goes through the normal fold and gate. Apply uses the resulting `land_branches`. Replan deferred branches against the new base. The exact search can be expensive on large trains.

Pass a JSON object such as `{"one":{"pr":962,"title":"Fix parser","trailers":["Closes #962","Gate-Proof: sha256:abc"]}}`. Plan stores metadata in `branch_meta`. An explicit `apply --branch-meta PATH` replaces that list. Each single-line trailer goes on its branch's merge commit.

Before applying, compare the receipt's base SHA to the remote. `verify-remote` defaults to `--remote origin --base main`. It exits 0 for `MATCH`, 1 for `REMOTE_MOVED` or `MISSING`, and 2 for invalid input or Git failure. This read-only check neither locks the remote nor pushes. Apply still checks local refs and the tree.

Run `./bmerge torture-check --all` for all 13 checks, including stacked lanes, shallow histories, remote drift, dependency ejection and signal cleanup.

## Gate benchmarks

These measurements predate retries and the base probe. Red batches now run additional gates.

Median of 3 rounds on an Apple M5, against a train that merges and tests one branch at a time. The gate is a stand-in that takes 1 second. Shorter bars are better. All panels share one scale.

<!-- picture -->
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/numbers-dark.svg">
  <img src="docs/numbers-light.svg" alt="8 lanes, all clean: bmerge 1.25 s and 1 gate run, serial 8.49 s and 8. 16 lanes, all clean: bmerge 1.38 s and 1, serial 16.96 s and 16. 16 lanes, 1 bad: bmerge 7.88 s and 7, serial 17.07 s and 16. 8 lanes, 2 bad: bmerge 12.07 s and 11, serial 8.53 s and 8." width="760">
</picture>

Faster in 4 of 6 cases, slower in 2. [All measurements and limitations](docs/numbers.md)
<!-- end picture -->

One at a time was faster for 8 lanes with two bad ones, and for 8 lanes where two only break together. bmerge pays off when most branches are good.

## Build

```sh
blood build --release -o bmerge    # needs Blood 0.0.28, and git 2.40 or newer to run
```

## Use

```sh
./bmerge bisect --repo . --base main --branches lane-1,lane-2,lane-3 --gate-cmd "make test"
```

`check` runs the gate once and exits 1 if the batch is not green. `bisect` goes on to find the cause. It exits 0 even when it finds bad branches, so read its report, or add `--json`.

Branches that conflict as text are dropped before the gate runs. Each gate runs in a temporary copy without `.git`. Only `apply` and `rollback` update refs.

## Local usage log

Each finished call appends one JSON line to `~/.cache/bloodtools/telemetry.jsonl` through [btelemetry](https://github.com/vilmerfrost/btelemetry): the subcommand, the repository folder name, duration, peak memory, stdout bytes and exit code. It never records arguments, paths or output, and nothing leaves the machine. Set `BLOODTOOLS_TELEMETRY=0` to turn it off, or `BLOODTOOLS_TELEMETRY_FILE=PATH` to move it.

[Design](DESIGN.md) · [Plan](PLAN.md) · [Status](STATUS.md)

## License

[MIT](LICENSE)
