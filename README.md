# 0/1 Knapsack Blitz: Fastest Solver Wins

[![make.fun · u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![rank](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/qswzx101296/knapsack-blitz-solver/rank.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)
[![reward](https://make.fun/badge/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313/qswzx101296/knapsack-blitz-solver/reward.svg)](https://make.fun/bounty/u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313?utm_source=github&utm_medium=readme&utm_campaign=u-hamsyh-0-1-knapsack-blitz-fastest-solver-wins-ccf0b313)

An exact 0/1 knapsack solver in pure Python 3.13 (standard library only), built for the make.fun bounty above. Every case meets at least one of four bounds (small `n * W`, small `n * total value`, `n <= 30`, or everything fits), so the solver picks the cheapest exact method per case: if every usable item fits, the answer is the total value; otherwise it compares a DP over capacities (cost `n * W`), a DP over values (cost `n * total value`), and meet-in-the-middle with Pareto-pruned halves (for `n <= 30`), and runs the cheapest. The DPs keep their inner loops in C-level `map`/slice operations rather than Python-level loops, shrink their slices to the capacities or values reachable so far, and compress items that share a weight down to the most valuable ones that could ever be taken. Items heavier than the capacity, items of value 0, and zero-weight items are handled before any DP runs, so huge capacities (`W` up to 10^18) and huge weights or values never reach a DP table.

## Run

The program reads the only file in `/input` (`<id>.in`) and writes one answer per case to `/output/<id>.out`. For local testing, point it at scratch directories with environment variables:

```sh
mkdir -p /tmp/in /tmp/out
cp your-test.in /tmp/in/
MAKEFUN_INPUT_DIR=/tmp/in MAKEFUN_OUTPUT_DIR=/tmp/out python3 main.py
cat /tmp/out/your-test.out
```

## License

MIT, see [LICENSE](LICENSE).
