"""Vertex-split grid cuts for rising, static, four-neighbour connectivity."""
from collections import deque
from dataclasses import dataclass

from .flow import Flow
from .grid import Grid, neighbors, validate_costs

MAX_LEVEL = 1_000_000


@dataclass
class Result:
    level: int
    cost: int
    column_cost: int
    flooded: int
    defended: tuple[int, ...]
    new_flow: int


class Planner:
    def __init__(self, grid: Grid, cost: Grid):
        if len(grid.values) > 1600:
            raise ValueError("planning requires at most 1,600 cells")
        validate_costs(grid, cost)
        self.grid, self.cost = grid, cost
        self.infinity = sum(cost.values) + 1
        self.source = 2 * len(grid.values)
        self.sink = self.source + 1
        self.flow = Flow(self.sink + 1)
        self.wet = set()
        self.last_level = -1

    def _activate(self, cell):
        self.wet.add(cell)
        col = cell % self.grid.width
        left, right = 0, self.grid.width - 1
        cell_cost = self.infinity if col in (left, right) else self.cost.values[cell]
        self.flow.add(2 * cell, 2 * cell + 1, cell_cost)
        if col == left:
            self.flow.add(self.source, 2 * cell, self.infinity)
        if col == right:
            self.flow.add(2 * cell + 1, self.sink, self.infinity)
        for other in neighbors(self.grid, cell):
            if other in self.wet:
                self.flow.add(2 * cell + 1, 2 * other, self.infinity)
                self.flow.add(2 * other + 1, 2 * cell, self.infinity)

    def advance(self, level: int) -> Result:
        if type(level) is not int or not self.last_level < level <= MAX_LEVEL:
            raise ValueError("levels must be strictly increasing integers in [0, 1,000,000]")
        self.last_level = level
        for cell, height in enumerate(self.grid.values):
            if height <= level and cell not in self.wet:
                self._activate(cell)
        previous = self.flow.value
        value = self.flow.run(self.source, self.sink)
        if value >= self.infinity:
            raise RuntimeError("minimum cut crossed an unbuildable arc")
        reach = self.flow.reachable(self.source)
        barrier = tuple(sorted(i for i in self.wet
                               if 2*i in reach and 2*i+1 not in reach))
        # Any left-to-right route must pass through an interior column.
        column = 0
        if reachable(self.grid, self.wet, set()):
            width = self.grid.width
            column_totals = [0] * width
            for cell in self.wet:
                column_totals[cell % width] += self.cost.values[cell]
            column = min(column_totals[1:-1])
        if sum(self.cost.values[i] for i in barrier) != value:
            raise RuntimeError("barrier cost disagrees with flow")
        if reachable(self.grid, self.wet, set(barrier)):
            raise RuntimeError("barrier failed to disconnect the raster")
        return Result(level, value, column, len(self.wet), barrier, value - previous)


def reachable(grid, wet, barrier):
    queue = deque(row * grid.width for row in range(grid.height)
                  if row * grid.width in wet and row * grid.width not in barrier)
    seen = set(queue)
    while queue:
        u = queue.popleft()
        if u % grid.width == grid.width - 1:
            return True
        for v in neighbors(grid, u):
            if v in wet and v not in seen and v not in barrier:
                seen.add(v)
                queue.append(v)
    return False


def rebuild(grid, cost, level):
    return Planner(grid, cost).advance(level)
