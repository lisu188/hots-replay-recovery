"""Isolated ordinary-unit list operations. Draws must be supplied in visit order."""
from unit_slot_pool import SLOT_LIMIT, UnitSlotPool


def require(value, message):
    if not value:
        raise ValueError(message)


def validate(slots):
    order = tuple(slots)
    require(all(type(s) is int and 0 <= s < SLOT_LIMIT for s in order) and
            len(set(order)) == len(order), "Bad or repeated ordinary slot")
    return order


def pass_order(slots, decisions):
    """The saved successor, not the current node's new link, selects the next visit."""
    order = validate(slots)
    bits = tuple(decisions)
    require(len(bits) == len(order) and all(type(b) is bool for b in bits), "One decision per visit")
    if not order:
        return ()
    prev = dict(zip(order, (None,) + order[:-1]))
    following = dict(zip(order, order[1:] + (None,)))
    node = head = order[0]
    for expected, move in zip(order, bits):
        require(node == expected, "Unexpected visit")
        successor = following[node]
        if move:
            earlier = prev[node]
            if successor is not None:
                prev[successor] = earlier
            if earlier is not None:
                following[earlier] = successor
            else:
                head = successor
            if head is not None:
                prev[head] = node
            following[node], prev[node], head = head, None, node
        node = successor
    result = []
    node = head
    while node is not None:
        require(len(result) < len(order) and prev[node] == (result[-1] if result else None), "Broken list")
        result.append(node)
        node = following[node]
    require(len(result) == len(order), "Lost slot")
    return tuple(result)


def reuse_batch(slots, decisions):
    """A conditional example with generation one, one pass, immediate retirement and one drain."""
    order = pass_order(slots, decisions)
    pool = UnitSlotPool()
    for i in range(max(order, default=-1) + 1):
        require(pool.allocate() == (i, 1), "Unexpected clean allocation")
    for slot in order:
        pool.retire((slot, 1))
    pool.drain()
    return tuple(pool.allocate() for _ in order)


MASK = 0xffffffff
PERIODS = (47, 53, 59, 61)


def initialize(value):
    """State handed to one 98348 gameplay stream, after any caller-side draws."""
    require(type(value) is int and 0 <= value <= MASK, "Unsigned initialization word required")
    offsets = int.from_bytes(bytes(4 * (value % n) for n in PERIODS), "big")
    return value, offsets


def advance(state, table):
    """A forward game decision. Input table comprises the first 61 unsigned words."""
    accumulator, offsets = state
    require(all(type(v) is int and 0 <= v <= MASK for v in state), "Two unsigned state words required")
    require(len(table) == 61, "Unexpected decision table length")
    positions = offsets.to_bytes(4, "big")
    out = bytearray()
    change = 0
    for pos, n, stride, turn in zip(positions, PERIODS, (1, 3, 6, 7), (1, 2, 3, 0)):
        require(pos % 4 == 0 and pos < n * 4, "Noncanonical table offset")
        index = (pos // 4 - stride) % n
        out.append(4 * index)
        word = table[index]
        require(type(word) is int and 0 <= word <= MASK, "Bad decision table word")
        change ^= ((word << turn) | (word >> (32 - turn))) & MASK
    return (accumulator + change) & MASK, int.from_bytes(out, "big")


def run_pass(slots, state, table):
    """Only for an isolated pass with no intervening calls on the selected game stream."""
    order = validate(slots)
    flags = []
    for _ in order:
        state = advance(state, table)
        flags.append(bool(state[0] & 1))
    return pass_order(order, flags), state
