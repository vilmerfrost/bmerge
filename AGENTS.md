# AGENTS.md — `bmerge`

## Rule #1 — ALWAYS Run `blood guide` First
Before writing or editing Blood code, run:
- `blood guide` (core syntax, 5 laws, workflow)
- `blood guide std` (typed stdlib signatures)
- `blood guide packages`, `blood guide ffi`, `blood guide list` (all 16 compiler topics)

Never guess Rust, Zig, or Go syntax.

## Engineering Skill
Read `../bloodtools/skills/blood-engineering/SKILL.md` (or [bloodtools.bloodpkgs.org/docs/](https://bloodtools.bloodpkgs.org/docs/)) for the full Blood `0.0.30` engineering laws and shipping gate.

## Blood `0.0.30` Hard Laws
- Keep new or edited functions `<= 450` lines with minimal `needs` (convention; only `btest`'s torture suite checks it mechanically, at `<= 500` lines for `fn`/`pub fn` in its own top-level files; prevents cold `--release` OOM).
- Keep `provide { std.sys.Host }` strictly in `main.blood` and `test` blocks — never inside exported library functions.
- Run `blood check && blood lint && blood test` (`0` lint findings) after edits (auto-syncs disk).

## Dogfood Local `bloodtools` (Already on `PATH`)
- `bbrain index --db /tmp/bmerge.bbrain.db --repo . --json` then `bbrain query --db /tmp/bmerge.bbrain.db "<symbol or concept>" --json` for `< 5 ms` navigation (`bbrain` expands `~/` via `$HOME` and auto-creates parent dirs)
- `bcomp run -- blood test` to compress verbose test/build output before reading it (compresses by default even in non-TTY agent shells; `--raw`/`--verbatim` for raw; `--boundary tool-result` still supported)
- `bsynth scan --repo . --json` for `< 100 ms` race/lock/crash hazard checks before commit
- `bdiff-live claim-check --files <paths> --repo . --json` when checking parallel worktrees
- `bloodtools doctor` to verify toolchain and installed suite health

## Repo-Specific Notes (`bmerge`)
- Run `./bmerge torture-check --all --json` (`13/13` CAS-race & binary/symlink torture checks) after fold, bisect, plan, apply, or rollback edits.
- Preserve atomic compare-and-swap (`CAS`) `apply` and `rollback` guarantees (`--expected-current`), deterministic batch ordering, exit codes (`apply` exits `1` when refused on moved base and `2` on invalid/non-landable receipt), and `BMERGE_OFF=1` scoping (`apply`/`rollback` change nothing, report `REFUSED_OFF` and exit `0`; does NOT stop `plan`/`bisect`).
- A base held by another worktree always refuses, even with `--sync-worktree`. Locally checked-out base: `apply` and `rollback` exit `1` with `REFUSED_WORKTREE` unless the checkout is clean and `--sync-worktree` is passed. Flaky gates: `plan`/`bisect` retry a failing gate once; `--retry-failed N` sets the extra attempts (`0` disables).
- `--rollback-ref` is an allowlist: only `refs/bmerge/rollback/<id>`. Keep it that way instead of naming refs to deny.
- Telemetry: `main` records one `btelemetry` event per finished call and counts stdout in `CountedStdio`, so write stdout only through `std.sys.Stdio`. Add a new subcommand to `telemetry_cmd` as a constant and never pass arguments as labels. `cli_telemetry_bmerge` checks the release binary.
- Never touch `logo/` or `LICENSE`. Stay 100% public-repo safe: zero personal local paths, private IPs, client names, or secrets.

In 1.7.0, `check`, `bisect` and `plan` share `branch_shas` in `reordered_branches` order. Include ejected and deferred lanes. Use the full commit IDs from the fold snapshot. Never resolve a lane again to report its SHA. Keep SHA queries free of path formatting options.

Run gates with stdin from `/dev/null`, `GIT_TERMINAL_PROMPT=0` and private scratch space. Test SIGINT and SIGTERM on all three commands with torture #13. Verify on macOS arm64 and the `blood-linux-028` Boat snapshot (Linux x86_64). Delete the guest after verification.

Fold recorded commits with both parents and let Git choose the merge base. Reject unrelated history. Verify the final commit tree before the atomic update. Apply and roll back only local branches. Keep checkout checks on dry runs, compact JSON errors on exit 2 and shell quoting in recovery hints.

For split plans, gate only `cohort_a` and apply only `land_branches`. Keep deferred branches and their transitive `--depends` consumers out of the landing transaction. Test `--branch-meta`, second parents and read-only `verify-remote` with torture #9. Tests #10–13 cover stacked edits and deletions, shallow history and nonlocal refs, `BASE_RED` and transitive ejection, and SIGINT/SIGTERM cleanup. Keep the base probe off the green path.

Build with `blood build --release -o bmerge` before the release test run. The `cli_contract_bmerge` test exercises that binary when present. It checks `--help` and an unknown flag on every subcommand.
