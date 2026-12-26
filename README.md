<picture>
  <source media="(prefers-color-scheme: dark)" srcset="logo/wordmark-dark.svg">
  <img src="logo/wordmark-light.svg" alt="bmerge" height="56">
</picture>

bmerge tests a queue of ready branches together instead of one at a time, in [Blood](https://blood-lang.org). It folds them into one tree and runs your gate once. If the gate fails, it finds the branch that broke it, or the two branches that only break together.

Early work: bmerge reports which branches are safe, but it does not merge them for you yet.

## Gate benchmarks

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
blood build --release -o bmerge    # needs Blood 0.0.23, and git 2.40 or newer to run
```

## Use

```sh
./bmerge bisect --repo . --base main --branches lane-1,lane-2,lane-3 --gate-cmd "make test"
```

`check` runs the gate once and exits 1 if the batch is not green. `bisect` goes on to find the cause. It exits 0 even when it finds bad branches, so read its report, or add `--json`.

Branches that conflict as text are dropped before the gate runs. Your branches and checkout are left alone: the gate runs in a temporary copy of the files, which has no `.git`.

[Design](DESIGN.md) · [Plan](PLAN.md) · [Status](STATUS.md)

## License

[MIT](LICENSE)
