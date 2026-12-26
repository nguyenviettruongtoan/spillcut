"""Generate an offline report embedding numeric grid data as JSON."""
import json
from dataclasses import asdict
from pathlib import Path


def render(grid, cost, results, target):
    data = {"width": grid.width, "height": grid.height,
            "elevation": grid.values, "cost": cost.values,
            "results": [asdict(r) for r in results]}
    template = Path(__file__).with_name("viewer.html").read_text(encoding="utf-8")
    payload = json.dumps(data, separators=(",", ":"))
    Path(target).write_text(template.replace("/*__PAYLOAD__*/null", payload), encoding="utf-8")
