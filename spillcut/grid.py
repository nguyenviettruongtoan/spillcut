"""Strict integer terrain/cost grids and reproducible synthetic costs."""
from dataclasses import dataclass
import json
from pathlib import Path


@dataclass(frozen=True)
class Grid:
    width: int
    height: int
    values: tuple[int, ...]

    def __post_init__(self):
        if (type(self.width) is not int or type(self.height) is not int
                or self.width < 3 or self.height < 2
                or not isinstance(self.values, tuple)
                or len(self.values) != self.width * self.height
                or any(type(value) is not int or not 0 <= value <= 1_000_000
                       for value in self.values)):
            raise ValueError("expected a rectangular integer grid of at least 3×2 cells")

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.keys() != {"width", "height", "values"}:
            raise ValueError("expected width, height and values")
        width, height, values = data["width"], data["height"], data["values"]
        if not isinstance(values, list) or len(values) > 1600:
            raise ValueError("expected a values array of up to 1,600 cells")
        return cls(width, height, tuple(values))

    def crop(self, x, y, width, height):
        if min(x, y) < 0 or width < 3 or height < 2 or x+width > self.width or y+height > self.height:
            raise ValueError("crop outside grid or too narrow")
        return Grid(width, height, tuple(
            self.values[(y+row)*self.width+x+col]
            for row in range(height) for col in range(width)))

    def to_json(self):
        return json.dumps({"width": self.width, "height": self.height, "values": self.values})


def costs(grid: Grid):
    return Grid(grid.width, grid.height, tuple(
        1 + (17*row+11*col) % 9
        for row in range(grid.height) for col in range(grid.width)))


def neighbors(grid, cell):
    row, col = divmod(cell, grid.width)
    if col: yield cell-1
    if col+1 < grid.width: yield cell+1
    if row: yield cell-grid.width
    if row+1 < grid.height: yield cell+grid.width


def validate_costs(grid, cost):
    if grid.width != cost.width or grid.height != cost.height:
        raise ValueError("cost grid must match the elevation grid")
    if any(value == 0 for value in cost.values):
        raise ValueError("costs must be positive integers")
