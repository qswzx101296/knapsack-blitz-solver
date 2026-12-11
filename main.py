"""Exact 0/1 knapsack solver (Python 3.13, standard library only).

Reads the single batch file /input/<id>.in and writes one answer per
case to /output/<id>.out.  The input/output directories can be
overridden with the MAKEFUN_INPUT_DIR / MAKEFUN_OUTPUT_DIR environment
variables for local testing.

Method, chosen per case by estimated cost:
  * every usable item fits  -> answer is the total value;
  * DP over capacities      -> cost n * W, run as a Pareto-frontier DP
    that converts to a dense slice DP if the frontier fills up;
  * DP over values          -> cost n * total value;
  * meet in the middle      -> for n <= 30 with both tables wide,
    Pareto-pruned halves.

The DPs run their inner loops as C-level map/slice/sort operations
instead of Python-level loops.
"""

import os
from bisect import bisect_right
from itertools import accumulate, chain, repeat
from operator import add, itemgetter


def _compress(items, cap):
    """Sort by weight; keep only items that could ever be taken.

    At most cap // w items of weight w fit in any solution, so for each
    weight only the most valuable cap // w items matter.
    """
    items = sorted(items, key=lambda p: (p[0], -p[1]))
    if len(items) <= cap:
        return items
    kept = []
    run_w = -1
    run_left = 0
    for w, v in items:
        if w != run_w:
            run_w = w
            run_left = cap // w
        if run_left > 0:
            kept.append((w, v))
            run_left -= 1
    return kept


def solve_capacity(ws, vs, cap, total_v):
    """Exact DP over capacities, sparse first, dense if it fills up.

    Starts as a Pareto-frontier DP: the frontier holds (weight, -value)
    pairs that no other achievable pair beats, merged and pruned with
    C-level sort/accumulate passes.  The frontier never holds more
    than cap + 1 pairs; if it grows past 70% of the capacity, a dense
    slice DP over a capacity array is cheaper, so the frontier is
    converted into that array and the remaining items run densely.
    """
    items = _compress(list(zip(ws, vs)), cap)
    frontier = [(0, 0)]
    second = itemgetter(1)
    convert_at = cap * 7 // 10
    if convert_at < 128:
        convert_at = 128
    dp = None
    reach = 0
    processed_w = 0
    _map = map
    _max = max
    for idx, (w, v) in enumerate(items):
        if dp is None:
            frontier += [(pw + w, nv - v) for pw, nv in frontier if pw + w <= cap]
            frontier.sort()
            runmin = list(accumulate(_map(second, frontier), min))
            frontier = [
                p for p, m, pm in zip(frontier, runmin, chain((1,), runmin))
                if p[1] == m and m < pm
            ]
            processed_w += w
            if len(frontier) > convert_at and cap <= 8_000_000 and idx + 1 < len(items):
                dp = [0] * (cap + 1)
                for pw, nv in frontier:
                    dp[pw] = -nv
                dp = list(accumulate(dp, _max))
                reach = processed_w if processed_w < cap else cap
        else:
            hi = reach + w
            if hi > cap:
                hi = cap
            # The right-hand side is fully built from copies of the old
            # dp before the slice assignment runs, so each item is used
            # once.  Capacities above hi cannot change yet.
            dp[w:hi + 1] = list(_map(_max, dp[w:hi + 1], _map(add, dp[:hi + 1 - w], repeat(v))))
            reach = hi
            if dp[cap] == total_v:
                break
    if dp is not None:
        return _max(dp)
    return -frontier[-1][1]


def solve_value(ws, vs, cap, total_v):
    """DP over values: dp[x] = least weight achieving value x."""
    items = sorted(zip(ws, vs), key=lambda p: p[1])
    inf = cap + 1 + sum(ws)
    dp = [inf] * (total_v + 1)
    dp[0] = 0
    reach = 0  # largest value any subset of processed items can reach
    _map = map
    _min = min
    for w, v in items:
        hi = reach + v
        dp[v:hi + 1] = list(_map(_min, dp[v:hi + 1], _map(add, dp[:hi + 1 - v], repeat(w))))
        reach = hi
        if dp[total_v] <= cap:
            break
    for x in range(total_v, -1, -1):
        if dp[x] <= cap:
            return x
    return 0


def _subsets(ws, vs, cap):
    """All (weight, value) subset sums with weight <= cap."""
    pairs = [(0, 0)]
    for w, v in zip(ws, vs):
        pairs += [(pw + w, pv + v) for pw, pv in pairs if pw + w <= cap]
    return pairs


def _frontier(pairs):
    """Pareto frontier: weight ascending, value strictly increasing."""
    pairs.sort(key=lambda p: (p[0], -p[1]))
    fw = []
    fv = []
    best_v = -1
    for w, v in pairs:
        if v > best_v:
            fw.append(w)
            fv.append(v)
            best_v = v
    return fw, fv


def solve_mitm(ws, vs, cap):
    """Meet in the middle with Pareto frontiers on both halves."""
    mid = len(ws) // 2
    fw1, fv1 = _frontier(_subsets(ws[:mid], vs[:mid], cap))
    fw2, fv2 = _frontier(_subsets(ws[mid:], vs[mid:], cap))
    if len(fw1) > len(fw2):
        fw1, fv1, fw2, fv2 = fw2, fv2, fw1, fv1
    ans = 0
    for w, v in zip(fw1, fv1):
        i = bisect_right(fw2, cap - w) - 1
        total = v + fv2[i]
        if total > ans:
            ans = total
    return ans


def solve_case(ws_in, vs_in, cap):
    free = 0
    ws = []
    vs = []
    for w, v in zip(ws_in, vs_in):
        if v <= 0:
            continue
        if w == 0:
            free += v
        elif w <= cap:
            ws.append(w)
            vs.append(v)
    n = len(ws)
    if n == 0:
        return free
    total_w = sum(ws)
    total_v = sum(vs)
    if total_w <= cap:
        return free + total_v

    cost_cap = n * cap
    cost_val = n * total_v
    if n <= 30 and min(cap, total_v) > 4096:
        # Both DP tables would be wide; enumerating 2^(n/2) subsets,
        # sorting and bisecting costs roughly an order of magnitude
        # more per element than a DP cell, so compare on that basis.
        mitm_cost = (1 << ((n + 1) // 2)) * 10
        if mitm_cost < min(cost_cap, cost_val):
            return free + solve_mitm(ws, vs, cap)
    if cost_val < cost_cap and total_v <= 4_000_000:
        return free + solve_value(ws, vs, cap, total_v)
    return free + solve_capacity(ws, vs, cap, total_v)


def main():
    in_dir = os.environ.get("MAKEFUN_INPUT_DIR", "/input")
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    names = [name for name in os.listdir(in_dir) if name.endswith(".in")]
    if not names:
        names = os.listdir(in_dir)
    name = names[0]
    stem = os.path.splitext(name)[0]
    with open(os.path.join(in_dir, name), "rb") as fh:
        nums = list(map(int, fh.read().split()))

    answers = []
    pos = 1
    t = nums[0] if nums else 0
    for _ in range(t):
        n = nums[pos]
        cap = nums[pos + 1]
        pos += 2
        end = pos + 2 * n
        ws_in = nums[pos:end:2]
        vs_in = nums[pos + 1:end:2]
        pos = end
        answers.append(solve_case(ws_in, vs_in, cap))

    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, stem + ".out"), "w") as fh:
        fh.write("\n".join(map(str, answers)))
        if answers:
            fh.write("\n")


if __name__ == "__main__":
    main()
