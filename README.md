# Spillcut

**Find a minimum-cost barrier as a terrain threshold rises.** Spillcut treats low cells on an elevation raster as traversable and finds the cheapest set of interior wet cells to defend so that no west-to-east route survives. The planner reuses its residual network between increasing thresholds, checks the resulting barrier and exports an interactive map.

![Spillcut map from Chrome with level 120 selected and a defended cell inspected](docs/viewer.png)

## Run

Requires Python 3.10+. Planning, reports and tests use the standard library.

```sh
python3 -m unittest discover -s tests -v
python3 -m spillcut examples/valley.json \
  --levels 105 110 115 120 125 130 135 140 \
  --check --html report.html --json results.json
```

Open `report.html` directly in a browser. Select a water level or table row to see the cut and its cost. Clicking a cell shows its elevation and construction cost. `--check` compares every optimum with a new network built from scratch. `--json` saves one record per level with row-major, zero-indexed defended cells. An excerpt from the example:

```text
 level    wet    exact   column    saved    barrier   new flow
   115     69        0        0        0          0          0
   120     86        3       29       26          3          3
   125     96       12       36       24          8          9
   135    120       15       46       31         10          3
```

Terrain is a JSON object with `width`, `height`, and a flat row-major integer `values` array. Width ≥3, height ≥2, up to 1,600 cells and elevations in [0, 1,000,000]. A cell is wet when its elevation is at most the supplied level. Levels must be strictly increasing integers in [0, 1,000,000]. Pass `--costs costs.json` for a same-size cost grid with integer values from 1 to 1,000,000, or use the default synthetic pattern in [1, 9]. West and east edges are the terminals and cannot be defended.

## Design

```text
Elevation + costs ──► incremental wet subgraph ──► vertex-split flow network
                                  ▲                            │
                             next level                residual Dinic
                                                               │
                                 route verification ◄── minimum barrier
                                            │
                                        CLI / JSON / map
```

Cells added at a higher threshold introduce only unused arcs. Their addition preserves flow and residual capacities on prior arcs, including reverse arcs required to reroute old flow. The residual reachable partition identifies the barrier when an augmenting path no longer exists. An independent wet-grid flood fill checks that removing the barrier blocks all west-to-east routes. [Proof and complexity](docs/algorithm.md).

## Measured results

```sh
python3 study/run.py
```

The script downloads the pinned [Vega v2.9.0 Mount Eden raster](https://github.com/vega/vega-datasets/blob/v2.9.0/data/volcano.json) and verifies its checksum. It uses three held-out 28×28 crops, three seeded raster scenarios and a one-threshold control, each timed in 15 repetitions with rotated execution order. All objective values matched fresh rebuilds. On the three held-out Mount Eden crops the median paired speedup over full rebuild was **1.47–1.92×**. Across 21 crop-level scenarios, exact cuts cost **316** abstract units versus **944** for the cheapest straight-column barriers. These totals sum independent plans. For the single-threshold control the median paired speedup was 1.00×. Keeping topology while resetting flow was slower in the median than retaining both on all three Mount Eden crops.

See [raw repeated timings](study/timing-trials.csv), [level measurements](study/levels.csv), [summary](study/summary.csv) and the [Word report](docs/study.docx). The [selection record](docs/selection.md) describes the development/holdout split. The 120 small-grid oracle tests enumerate all barriers and check results at three levels per grid.

To regenerate the Word report from the CSVs:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install python-docx==1.1.2
.venv/bin/python study/report.py
```

## Scope and related work

- [MonotoneParametricMinCut](https://github.com/jonas-sauer/MonotoneParametricMinCut) offers general exact monotone parametric graph algorithms. Spillcut specializes to a stepped wet mask, vertex protection budgets and an auditable terrain UI.
- [Structural Flood Mitigation Strategies](https://doi.org/10.1029/2018WR024362) and [GISSR Optimization](https://github.com/ym2540/GISSR_Optimization) use physical and economic assumptions for flood mitigation. Spillcut uses static four-neighbour reachability and abstract construction costs.
- [OptimizedPitRemoval](https://github.com/cwe-ut/OptimizedPitRemoval) preprocesses elevation grids for hydrology. Spillcut leaves elevations unchanged and selects cells to block routes.

It does not model actual runoff, flood motion, pressure, diagonal leakage, pipes, physical wall height, or protection costs. Mount Eden is an illustrative historic elevation grid. No emergency or engineering decisions should be based on this tool. Each barrier is a separate optimum; reusing a solver does not mean the structures at one level can all remain at the next. Benchmarks demonstrate these specific rasters and workloads, not a guaranteed speedup. CLI and visualization code are MIT.
