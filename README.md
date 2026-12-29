<picture>
  <source media="(prefers-color-scheme: dark)" srcset="logo/wordmark-dark.svg">
  <img src="logo/wordmark-light.svg" alt="bmerge" height="56">
</picture>

## Version 1.5.0

Run `bmerge --help` for a complete `plan -> verify-remote -> apply -> rollback` example. The example previews rollback with `--dry-run`. All commands use the current directory unless you pass `--repo PATH`.

Use `bmerge COMMAND --help` for usage. Invalid flags, repeated single-value options and missing inputs exit 2 with an example.

bmerge tests a queue of ready branches together instead of one at a time, in [Blood](https://blood-lang.org). It folds them into one tree and runs your gate once. If the gate fails, it finds the branch that broke it, or the two branches that only break together.

`plan` records the tested tree and branch heads in a receipt. `apply` verifies that receipt and updates the base and optional rollback ref in one compare-and-swap transaction.

## Landing a train

```sh
receipt=$(mktemp)
./bmerge plan --repo . --base main --branches lane-1,lane-2 --gate-cmd "make test" --receipt "$receipt"
./bmerge apply --repo . --receipt "$receipt" --sync-worktree
```

Keep the receipt outside the checkout. If the target branch is checked out, `apply` and `rollback` exit 1 with `REFUSED_WORKTREE` unless the index and worktree are clean and you pass `--sync-worktree`. This includes untracked files. After the atomic ref update, Git updates the checkout with `read-tree -m -u` and verifies clean status. If concurrent changes prevent synchronization, `SYNC_FAILED` reports the advanced ref and exits 1. Inspect `git status` before proceeding. Both commands check all Git worktrees. If another checkout holds the target branch, they refuse even with `--sync-worktree`. Run from the checkout that holds the branch. A branch checked out nowhere needs no sync. Dry runs leave refs and files alone.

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

With `split`, Git checks every branch pair. The planner finds the largest conflict-free set, breaking ties in candidate order after dependency ordering. It then defers any consumer whose `--depends` producer was deferred, including transitive consumers. If all selected branches depend on deferred branches, the first eligible producer goes first. A conflict cycle with no eligible producer stops the plan. The planner repeats on the remainder. The v1 receipt lists `cohorts` by name and branch, and `deferred_branches` with the conflicting members of `cohort_a` and reason `TEXT_CONFLICT` or `depends on deferred branch <producer>`. Only the first cohort goes through the normal fold and gate. Apply uses the resulting `land_branches`. Replan deferred branches against the new base. The exact search can be expensive on large trains.

Pass a JSON object such as `{"one":{"pr":962,"title":"Fix parser","trailers":["Closes #962","Gate-Proof: sha256:abc"]}}`. Plan stores metadata in `branch_meta`. An explicit `apply --branch-meta PATH` replaces that list. Each single-line trailer goes on its branch's merge commit.

Before applying, compare the receipt's base SHA to the remote. `verify-remote` defaults to `--remote origin --base main`. It exits 0 for `MATCH`, 1 for `REMOTE_MOVED` or `MISSING`, and 2 for invalid input or Git failure. This read-only check neither locks the remote nor pushes. Apply still checks local refs and the tree.

Run `./bmerge torture-check --all` for all nine checks (9/9), including the six-branch split, trailers and remote drift.

## Gate benchmarks

These measurements predate retries. Use `--retry-failed 0` to reproduce the original gate counts.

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
blood build --release -o bmerge    # needs Blood 0.0.26, and git 2.40 or newer to run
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
