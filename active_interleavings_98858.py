"""Invert one list pass on two ordered families, conditional on one ordinary retirement batch."""
from collections import defaultdict, deque

from active_order_98348 import require, reuse_batch, validate


def _witness(chains):
    """Topological sort over the family order and the two subsequences of the output."""
    degree, forward = {}, defaultdict(list)
    for chain in chains:
        for pos, slot in enumerate(chain):
            degree.setdefault(slot, 0)
            if pos:
                degree[slot] += 1
                forward[chain[pos - 1]].append(slot)
    ready = deque(k for k in degree if not degree[k])
    order = []
    while ready:
        slot = ready.popleft()
        order.append(slot)
        for target in forward[slot]:
            degree[target] -= 1
            if not degree[target]:
                ready.append(target)
    return tuple(order) if len(order) == len(degree) else None


def _ways(a, b, observed, split):
    """Count complete interleavings by walking the two family queues, including hidden slots."""
    position = {slot: i for i, slot in enumerate(observed)}
    rank = {slot: (g, k) for g, group in enumerate((a, b)) for k, slot in enumerate(group)}

    def allowed(slot, i, j):
        if slot not in position:
            return True
        k = position[slot]
        if k in (split - 1, split):
            return True
        predecessor = observed[k + 1 if k < split else k - 1]
        family, depth = rank[predecessor]
        return (i, j)[family] > depth

    ways = {(0, 0): 1}
    for i in range(len(a) + 1):
        for j in range(len(b) + 1):
            count = ways.get((i, j), 0)
            if not count:
                continue
            if i < len(a) and allowed(a[i], i, j):
                ways[i + 1, j] = ways.get((i + 1, j), 0) + count
            if j < len(b) and allowed(b[j], i, j):
                ways[i, j + 1] = ways.get((i, j + 1), 0) + count
    return ways.get((len(a), len(b)), 0)


def interleavings(first, second, visible):
    """Keys count moved visible slots. Values count full input orders, excluding hidden flags."""
    a, b, obs = map(tuple, (first, second, visible))
    slots = set(validate(a + b))
    require(set(validate(obs)) <= slots, "Observed reuse is outside the two families")
    ways = {}
    seen = set(obs)
    for cut in range(len(obs) + 1):
        order = _witness((a, b, obs[:cut][::-1], obs[cut:]))
        count = _ways(a, b, obs, cut)
        require(bool(count) == (order is not None), "Independent feasibility check failed")
        if not count:
            continue
        moved = set(obs[:cut])
        # Neither all-zero nor all-one hidden flags may change the observed projection.
        for hidden in (False, True):
            decisions = [s in moved if s in seen else hidden for s in order]
            tags = reuse_batch(order, decisions)
            require(tuple(t for t in tags if t[0] in seen) == tuple((s, 2) for s in obs),
                    "One-pass ordinary-pool witness failed")
        ways[cut] = count
    return ways
