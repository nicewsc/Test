"""Weighted pathing: walls block, monsters cost their damage, doors block."""
import heapq
import os

HERE = os.path.dirname(os.path.abspath(__file__))
DIRS = {37: (-1, 0, "←"), 39: (1, 0, "→"), 38: (0, -1, "↑"), 40: (0, 1, "↓")}


def _passable(mid, d, x, y):
    import plan as P
    return P.passable(mid, d, x, y)


def dijkstra(mid, d, start, doors, monster_cost):
    dist = {start: 0}
    prev = {start: None}
    heap = [(0, start)]
    while heap:
        dv, cur = heapq.heappop(heap)
        if dv > dist.get(cur, 1e18):
            continue
        x, y = cur
        for k, (dx, dy, _) in DIRS.items():
            n = (x + dx, y + dy)
            if not (0 <= n[0] < d["w"] and 0 <= n[1] < d["h"]):
                continue
            if not _passable(mid, d, *n):
                continue
            import plan as _P
            if not _P.passable_step(mid, d, cur, n):
                continue
            if n in doors:
                continue
            nd = dv + 1 + max(0, monster_cost.get(n, 0))
            if nd < dist.get(n, 1e18):
                dist[n] = nd
                prev[n] = cur
                heapq.heappush(heap, (nd, n))
    return dist, prev


def route(mid, d, start, goal, doors, monster_cost, extra_block=()):
    """Returns (arrows, tiles_entered, hp_cost) or None."""
    blocked = set(doors) | set(extra_block)
    dist, prev = dijkstra(mid, d, start, blocked, monster_cost)
    if goal not in prev:
        return None
    seq = []
    node = goal
    while node is not None:
        seq.append(node)
        node = prev[node]
    seq.reverse()
    arrows = ""
    for (ax, ay), (bx, by) in zip(seq[:-1], seq[1:]):
        for k, (dx, dy, arr) in DIRS.items():
            if (ax + dx, ay + dy) == (bx, by):
                arrows += arr
    crossed = [p for p in seq if p in monster_cost]
    return arrows, seq[1:], crossed
