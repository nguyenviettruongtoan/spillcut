"""Reproduce terrain and seeded scenario comparisons."""
import csv
import hashlib
import json
import random
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from spillcut import Grid, Planner, costs

WORK = ROOT / "build"
URL = "https://raw.githubusercontent.com/vega/vega-datasets/v2.9.0/data/volcano.json"
DIGEST = "49578c17a2a595a83a393a6da2cc85e3d3d4c93043e942a5e04dc113ca4a8528"
LEVELS = tuple(range(110, 171, 10))


def terrain():
    stored = WORK / "volcano.json"
    if stored.exists():
        data = stored.read_bytes()
    else:
        with urllib.request.urlopen(URL, timeout=45) as response:
            data = response.read()
    if hashlib.sha256(data).hexdigest() != DIGEST:
        raise ValueError("unexpected Mount Eden digest")
    stored.write_bytes(data)
    raw = json.loads(data)
    return Grid(raw["width"], raw["height"], tuple(raw["values"]))


def generated(seed):
    rng = random.Random(seed)
    values = tuple(97 + (i % 28)*2 + rng.randrange(10) for i in range(784))
    return Grid(28, 28, values)


def scenarios(dem):
    for x, label in zip((0, 29, 58), ("west", "middle", "east")):
        yield f"eden-{label}", dem.crop(x, 30, 28, 28), LEVELS
    for seed in (13, 29, 95):
        yield f"ramp-{seed}", generated(seed), LEVELS
    # Stress the case where graph creation and all augmentations occur in
    # a single level: no temporal overlap is available to amortize.
    yield "single-level", dem.crop(58, 30, 28, 28), (160,)


def incremental(grid, cost, levels):
    planner = Planner(grid, cost)
    results = [planner.advance(level) for level in levels]
    return results, planner.flow.phases


def cold(grid, cost, levels):
    results = []
    phases = 0
    for level in levels:
        planner = Planner(grid, cost)
        results.append(planner.advance(level))
        phases += planner.flow.phases
    return results, phases


def reuse_graph(grid, cost, levels):
    planner = Planner(grid, cost)
    results = []
    for level in levels:
        planner.flow.clear_flow()
        results.append(planner.advance(level))
    return results, planner.flow.phases


def trial(grid, cost, levels, fn):
    start = perf_counter_ns()
    results, phases = fn(grid, cost, levels)
    return results, phases, (perf_counter_ns()-start)/1_000_000


def solve_cases():
    dem = terrain()
    for name, grid, levels in scenarios(dem):
        cost = costs(grid)
        time_pairs = []
        methods = [incremental, cold, reuse_graph]
        for rep in range(15):
            ordered = methods[rep % 3:] + methods[:rep % 3]
            measurements = {fn: trial(grid, cost, levels, fn) for fn in ordered}
            warm_result, warm_phases, warm_ms = measurements[incremental]
            fresh_result, cold_phases, cold_ms = measurements[cold]
            topology_result, topology_phases, topology_ms = measurements[reuse_graph]
            assert [r.cost for r in warm_result] == [r.cost for r in fresh_result]
            assert [r.cost for r in warm_result] == [r.cost for r in topology_result]
            time_pairs.append(dict(case=name, rep=rep, incremental_ms=warm_ms,
                                   fresh_ms=cold_ms, topology_ms=topology_ms,
                                   incremental_phases=warm_phases,
                                   fresh_phases=cold_phases, topology_phases=topology_phases))
        yield name, warm_result, time_pairs


def write_csv(name, rows):
    with (ROOT/"study"/name).open("w", newline="") as stream:
        writer = csv.DictWriter(stream, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    WORK.mkdir(exist_ok=True)
    runs, trials, stats = [], [], []
    for name, results, paired in solve_cases():
        trials.extend(paired)
        for r in results:
            runs.append(dict(case=name, level=r.level, wet=r.flooded, exact=r.cost,
                             column=r.column_cost, barrier_cells=len(r.defended), new_flow=r.new_flow))
        ratios = [row["fresh_ms"]/row["incremental_ms"] for row in paired]
        warm_ms = median(row["incremental_ms"] for row in paired)
        fresh_ms = median(row["fresh_ms"] for row in paired)
        stats.append(dict(case=name, levels=len(results),
                          incremental_ms=round(warm_ms,3), fresh_ms=round(fresh_ms,3),
                          median_speedup=round(median(ratios),3),
                          topology_ms=round(median(row["topology_ms"] for row in paired),3),
                          min_speedup=round(min(ratios),3), max_speedup=round(max(ratios),3),
                          incremental_phases=paired[0]["incremental_phases"],
                          fresh_phases=paired[0]["fresh_phases"],
                          topology_phases=paired[0]["topology_phases"],
                          exact_cost=sum(r.cost for r in results),
                          column_cost=sum(r.column_cost for r in results)))
    write_csv("levels.csv", runs)
    write_csv("timing-trials.csv", trials)
    write_csv("summary.csv", stats)


if __name__ == "__main__":
    main()
