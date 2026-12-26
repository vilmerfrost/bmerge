#!/usr/bin/env python3
"""Compare `bmerge bisect` with a one-at-a-time merge train. Results: docs/numbers.md.

    python3 docs/bench.py ./bmerge --rounds 3 --gate-seconds 1 --jobs 6   # about a minute
    python3 docs/bench.py ./bmerge --rounds 5 --gate-seconds 0            # cost without the gate
    python3 docs/bench.py ./bmerge --positions                            # gate runs per bad-lane position

The gate sleeps, so --jobs can run the scenarios side by side. Keep the default of 1 when
--gate-seconds is 0: then the git work is all there is to time.

Every round makes a throwaway git repository. The serial train merges one lane, runs the gate,
keeps the lane if the gate passes and drops it if not. Both sides run the same gate command.
"""
import argparse
import json
import os
import shlex
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

# A lane is bad on its own when its file says BAD. `pair_a` and `pair_b` only fail together.
GATE = """\
import glob, sys, time
time.sleep(float(sys.argv[1]))
bad = [f for f in glob.glob("lane_*.txt") if "BAD" in open(f).read()]
text = "".join(open(f).read() for f in glob.glob("lane_*.txt"))
if bad or ("pair_a" in text and "pair_b" in text):
    sys.exit("gate failed: " + (bad[0] if bad else "pair_a with pair_b"))
"""

# name, lanes, bad lanes, pair that only breaks together
SCENARIOS = [
    ("8 lanes, all clean", 8, (), ()),
    ("8 lanes, 1 bad", 8, (6,), ()),
    ("8 lanes, 2 bad", 8, (3, 6), ()),
    ("8 lanes, 1 bad pair", 8, (), (2, 6)),
    ("16 lanes, all clean", 16, (), ()),
    ("16 lanes, 1 bad", 16, (11,), ()),
]


def git(repo, *args):
    done = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if done.returncode:
        sys.exit(f"git {' '.join(args)}: {done.stderr}")
    return done.stdout.strip()


def make_repo(repo, lanes, bad, pair):
    git(repo, "init", "-q", "-b", "main")
    git(repo, "config", "user.email", "bench@example.invalid")
    git(repo, "config", "user.name", "bench")
    git(repo, "config", "commit.gpgsign", "false")
    with open(os.path.join(repo, "base.txt"), "w") as f:
        f.write("base\n")
    git(repo, "add", ".")
    git(repo, "commit", "-q", "-m", "base")
    names = []
    for i in range(1, lanes + 1):
        name = f"lane-{i}"
        body = "BAD" if i in bad else "pair_" + "ab"[pair.index(i)] if i in pair else "ok"
        git(repo, "checkout", "-q", "-b", name, "main")
        with open(os.path.join(repo, f"lane_{i}.txt"), "w") as f:
            f.write(body + "\n")
        git(repo, "add", ".")
        git(repo, "commit", "-q", "-m", name)
        names.append(name)
    git(repo, "checkout", "-q", "main")
    return names


def run_serial(repo, names, gate):
    tree = os.path.join(repo, "..", "train")
    start = time.perf_counter()
    git(repo, "worktree", "add", "-q", "--detach", tree, "main")
    runs, landed = 0, []
    for name in names:
        git(tree, "merge", "-q", "--no-ff", "--no-edit", name)
        runs += 1
        if subprocess.run(gate, shell=True, cwd=tree, capture_output=True).returncode:
            git(tree, "reset", "-q", "--hard", "HEAD~1")
        else:
            landed.append(name)
    seconds = time.perf_counter() - start
    git(repo, "worktree", "remove", "--force", tree)
    return {"seconds": seconds, "gates": runs, "landed": landed}


def run_bmerge(binary, repo, names, gate):
    start = time.perf_counter()
    done = subprocess.run(
        [binary, "bisect", "--repo", repo, "--base", "main", "--branches", ",".join(names), "--gate-cmd", gate, "--json"],
        capture_output=True, text=True,
    )
    seconds = time.perf_counter() - start
    if done.returncode:
        sys.exit(f"bmerge: {done.stderr}")
    report = json.loads(done.stdout)
    return {
        "seconds": seconds,
        "gates": report["gate_runs_executed"],
        "fold_ms": report["fold_ms"],
        "landed": report["clean_branches"],
        "bad": [p["branch"] for p in report["poison_branches"]],
        "pairs": [[p["branch_a"], p["branch_b"]] for p in report["interactions"]],
    }


def check(result, names, bad, pair):
    """A fast wrong answer is worthless, so every round checks the verdict too."""
    want_bad = [f"lane-{i}" for i in bad]
    want_pairs = [[f"lane-{i}" for i in pair]] if pair else []
    if result["bad"] != want_bad or [sorted(p) for p in result["pairs"]] != want_pairs:
        sys.exit(f"wrong verdict: {result}, wanted bad={want_bad} pairs={want_pairs}")
    left_out = set(want_bad) | {n for p in want_pairs for n in p}
    if result["landed"] != [n for n in names if n not in left_out]:
        sys.exit(f"wrong clean lanes: {result['landed']}")


def one_round(binary, seconds, lanes, bad, pair, serial=True):
    with tempfile.TemporaryDirectory(prefix="bmerge-bench-") as tmp:
        repo, script = os.path.join(tmp, "repo"), os.path.join(tmp, "gate.py")
        os.mkdir(repo)
        with open(script, "w") as f:
            f.write(GATE)
        gate = f"{shlex.quote(sys.executable)} {shlex.quote(script)} {seconds}"
        names = make_repo(repo, lanes, bad, pair)
        ours = run_bmerge(binary, repo, names, gate)
        check(ours, names, bad, pair)
        return ours, run_serial(repo, names, gate) if serial else None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("binary")
    ap.add_argument("--rounds", type=int, default=5)
    ap.add_argument("--gate-seconds", type=float, default=1.0)
    ap.add_argument("--jobs", type=int, default=1)
    ap.add_argument("--positions", action="store_true")
    a = ap.parse_args()
    binary = os.path.abspath(a.binary)

    if a.positions:
        for lanes in (8, 16):
            runs = [one_round(binary, 0, lanes, (i,), (), serial=False)[0]["gates"] for i in range(1, lanes + 1)]
            print(f"{lanes} lanes, 1 bad, by position: {runs}")
        return

    print("| Scenario | bmerge gates | serial gates | bmerge | serial | fold |")
    print("|---|---:|---:|---:|---:|---:|")
    def measure(scenario):
        name, lanes, bad, pair = scenario
        rounds = [one_round(binary, a.gate_seconds, lanes, bad, pair) for _ in range(a.rounds)]
        mid = lambda side, key: statistics.median(r[side][key] for r in rounds)
        return (
            f"| {name} | {mid(0, 'gates')} | {mid(1, 'gates')} | {mid(0, 'seconds'):.2f} s "
            f"| {mid(1, 'seconds'):.2f} s | {mid(0, 'fold_ms')} ms |"
        )

    with ThreadPoolExecutor(a.jobs) as pool:
        for row in pool.map(measure, SCENARIOS):
            print(row, flush=True)


if __name__ == "__main__":
    main()
