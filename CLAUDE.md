# CLAUDE.md — `bmerge`

1. **Rule #1 (`blood guide` first):** Run `blood guide`, `blood guide std`, `blood guide packages`, `blood guide ffi`, and `blood guide list` BEFORE writing Blood code. Never guess Rust or Zig syntax.
2. **Read repo conventions:** Follow [AGENTS.md](AGENTS.md) and `../bloodtools/skills/blood-engineering/SKILL.md`.
3. **Dogfood local `bloodtools` on `PATH`:** Actively use `bbrain`, `bcomp run -- ...` (compresses by default even in non-TTY shells; `--raw`/`--verbatim` for raw), `bsynth scan --repo . --json`, `bdiff-live`, and `bloodtools doctor` during development.
4. **Blood `0.0.28` laws:** Keep new or edited functions `<= 450` lines with minimal `needs` (convention; only `btest`'s torture suite checks it mechanically, at `<= 500` lines for `fn`/`pub fn` in its own top-level files); keep `provide { std.sys.Host }` in `main.blood` and tests only.
5. **Shipping gate:** Pass `blood check && blood lint && blood test` (`0` lint findings) and `./bmerge torture-check --all --json` (`13/13`). Run from the checkout holding the base and use `--sync-worktree` when clean. Other worktrees must refuse. Use `--retry-failed N` for flaky gates, and expect `BMERGE_OFF=1 bmerge apply` to exit `0` with `REFUSED_OFF`. Zero PII/private paths; never touch `logo/` or `LICENSE`.

In 1.7.0, `check`, `bisect` and `plan` share `branch_shas` in `reordered_branches` order. Include ejected and deferred lanes. Use the full commit IDs from the fold snapshot. Never resolve a lane again to report its SHA. Keep SHA queries free of path formatting options.

Run gates with stdin from `/dev/null`, `GIT_TERMINAL_PROMPT=0` and private scratch space. Test SIGINT and SIGTERM on all three commands with torture #13. Verify on macOS arm64 and the `blood-linux-028` Boat snapshot (Linux x86_64). Delete the guest after verification.

Fold recorded commits with both parents and let Git choose the merge base. Reject unrelated history. Verify the final commit tree before the atomic update. Apply and roll back only local branches. Keep checkout checks on dry runs, compact JSON errors on exit 2 and shell quoting in recovery hints.

For split plans, gate only `cohort_a` and apply only `land_branches`. Keep deferred branches and their transitive `--depends` consumers out of the landing transaction. Test `--branch-meta`, second parents and read-only `verify-remote` with torture #9. Tests #10–13 cover stacked edits and deletions, shallow history and nonlocal refs, `BASE_RED` and transitive ejection, and SIGINT/SIGTERM cleanup. Keep the base probe off the green path.
