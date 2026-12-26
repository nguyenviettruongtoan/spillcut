"""Produce the Word report from the measured CSV files."""
import csv
from pathlib import Path
from statistics import median

from docx import Document
from docx.shared import Inches, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]


def rows(name):
    with (ROOT / "study" / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def table(document, headings, records):
    result = document.add_table(rows=1, cols=len(headings))
    result.style = "Light Shading Accent 1"
    for cell, heading in zip(result.rows[0].cells, headings):
        cell.text = heading
    for record in records:
        for cell, value in zip(result.add_row().cells, record):
            cell.text = str(value)


def main():
    summary = rows("summary.csv")
    levels = rows("levels.csv")
    trials = rows("timing-trials.csv")
    eden = [row for row in levels if row["case"].startswith("eden-")]
    real_summary = [row for row in summary if row["case"].startswith("eden-")]
    win = sum(int(row["exact"]) < int(row["column"]) for row in eden)
    exact = sum(int(row["exact"]) for row in eden)
    column = sum(int(row["column"]) for row in eden)
    speedups = [float(row["median_speedup"]) for row in real_summary]

    document = Document()
    section = document.sections[0]
    section.left_margin = section.right_margin = Inches(0.82)
    section.header.paragraphs[0].text = "SPILLCUT  /  EXPERIMENT RECORD"
    normal = document.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(11)
    document.styles["Title"].font.color.rgb = RGBColor.from_string("134E50")
    document.add_heading("Minimum barriers on rising terrain thresholds", level=0)
    document.add_paragraph(
        f"Across {len(eden)} held-out Mount Eden crop-level cases, an exact solver "
        f"reduced the sum of independent barrier costs from {column} to {exact} units "
        f"and improved on the straight-column rule in {win} cases. Residual reuse "
        f"preserved every optimal value and had a median paired speedup of "
        f"{min(speedups):.2f}–{max(speedups):.2f}× over rebuilding on the three crops."
    )
    document.add_heading("Research question", level=1)
    document.add_paragraph(
        "A single lowest-cost barrier solves one connectivity problem. A rising "
        "threshold produces a sequence of related problems on nested wet masks. "
        "We tested whether keeping the residual flow reduces end-to-end solve time "
        "while returning the same optimal barrier value as a fresh network at "
        "every level. We also tested how often an unrestricted exact cut costs "
        "less than defending the cheapest complete wet interior column."
    )
    document.add_heading("Graph model and correctness", level=1)
    document.add_paragraph(
        "A wet cell has elevation at or below the threshold. A route uses only "
        "four-neighbor wet cells. Splitting each cell into an input and an output "
        "turns an interior defense cost into an arc capacity. Neighbor and bank "
        "arcs have capacity M = 1 + the sum of grid costs. An interior column is "
        "a feasible cut with cost below M, so a minimum network cut can use only "
        "defendable cell arcs. Conversely, any feasible barrier yields a network "
        "cut costing at most the sum of its defended cells. Max-flow/min-cut "
        "therefore gives the minimum raster barrier cost."
    )
    document.add_paragraph(
        "New arcs start at zero flow. The previous flow still satisfies "
        "conservation and capacity constraints. Dinic can augment it on the "
        "enlarged graph, using reverse arcs to undo earlier choices. As soon as "
        "the sink becomes unreachable, the reachable partition certifies an "
        "optimum. A separate flood fill checks disconnection on the raster. "
        "The tests also compare 120 small random grids at three levels against "
        "exhaustive enumeration, exercise a long corridor and force rerouting."
    )
    document.add_heading("Protocol and ablations", level=1)
    document.add_paragraph(
        "Development used Mount Eden rows 0–27, columns 0–27. Evaluation used "
        "rows 30–57 and columns 0–27, 29–56 or 58–85. Thresholds 110, 120, 130, "
        "140, 150, 160 and 170 were fixed for every sweep. Three seeded 28×28 "
        "ramps use elevation 97 + 2 × column + U[0,9], with seeds 13, 29 and 95. "
        "All methods use cost 1 + (17 × row + 11 × column) mod 9. The east crop "
        "at level 160 provides a single-threshold control."
    )
    document.add_paragraph(
        "Fresh rebuild recreates the graph and computes flow at each threshold. "
        "Topology-only reuse keeps prior arcs but resets forward and reverse "
        "capacities to zero flow before each threshold. Full reuse retains both "
        "topology and current residual capacities. A fourth method defends the "
        "cheapest interior column when an undefended path exists and does nothing "
        "otherwise. We compare its objective value rather than its timing."
    )
    document.add_paragraph(
        f"We timed {len(trials)} sets of three sweeps using perf_counter_ns, "
        "15 trials per scenario with operation order rotated. Timing included "
        "planner construction, activation, flow and result verification. It "
        "excluded data preparation and rendering. Each repetition checked costs "
        "against both exact controls. Reported phase counts count successful "
        "Dinic BFS rounds. Ranges show observed variation across repetitions. "
        "Measurements were taken with Python 3.10.12 on an Ubuntu 22.04 VM with "
        "a virtual Intel Xeon CPU."
    )
    document.add_heading("Sweep timing and phase counts", level=1)
    table(document, ["Scenario", "Reuse ms", "Topology ms", "Fresh ms",
                     "Fresh / reuse", "Paired range"], (
        (row["case"], row["incremental_ms"], row["topology_ms"], row["fresh_ms"],
         row["median_speedup"], f'{row["min_speedup"]}–{row["max_speedup"]}')
        for row in summary
    ))
    table(document, ["Scenario", "Reuse phases", "Topology phases", "Fresh phases",
                     "Exact cost sum", "Column cost sum"], (
        (row["case"], row["incremental_phases"], row["topology_phases"],
         row["fresh_phases"], row["exact_cost"], row["column_cost"])
        for row in summary
    ))
    topology_ratios = [
        median(float(row["topology_ms"]) / float(row["incremental_ms"])
               for row in trials if row["case"] == scenario["case"])
        for scenario in real_summary
    ]
    control = next(row for row in summary if row["case"] == "single-level")
    document.add_paragraph(
        f"On the held-out crops the median paired topology-only/full-reuse "
        f"ratio ranged from {min(topology_ratios):.2f}× to {max(topology_ratios):.2f}×. "
        "The comparison includes the cost of resetting capacities, so it measures "
        "the entire reset strategy. The single-level speedup ranged from "
        f'{control["min_speedup"]}× to {control["max_speedup"]}×, with the same '
        "phase count for all exact strategies."
    )
    document.add_heading("Held-out levels", level=1)
    table(document, ["Crop", "Level", "Wet", "Exact", "Column", "Barrier cells"], (
        (row["case"].removeprefix("eden-"), row["level"], row["wet"],
         row["exact"], row["column"], row["barrier_cells"]) for row in eden
    ))
    document.add_heading("Where the comparisons stop", level=1)
    document.add_paragraph(
        "The exact cut may tie with an empty or straight barrier. A barrier at "
        "one threshold is an independent solution and may shift at the next "
        "threshold. Cost sums in this report are only descriptive aggregates. "
        "The east crop saturates by level 150, which lets reuse skip later "
        "augmentations. The synthetic ramps open a complete route late in the "
        "sweep and chiefly exercise repeated pre-connectivity updates. All "
        "reported geographic crops come from the same raster and cannot support "
        "a terrain-population estimate. Moving water, overtopping, diagonal "
        "leakage and actual construction costs are outside the model."
    )
    document.add_heading("Reproduction and sources", level=1)
    document.add_paragraph(
        "Run python3 -m unittest discover -s tests -v and python3 study/run.py. "
        "The latter downloads and verifies a pinned Vega Datasets source before "
        "writing levels.csv, summary.csv and timing-trials.csv. The functional "
        "results should reproduce exactly. Timing depends on the machine."
    )
    for label, url in (
        ("Mount Eden grid in Vega Datasets v2.9.0",
         "https://github.com/vega/vega-datasets/blob/v2.9.0/data/volcano.json"),
        ("General monotone parametric min-cut",
         "https://github.com/jonas-sauer/MonotoneParametricMinCut"),
        ("Structural flood mitigation", "https://doi.org/10.1029/2018WR024362"),
        ("GISSR coastal protection optimization", "https://github.com/ym2540/GISSR_Optimization"),
    ):
        document.add_paragraph(f"{label}\n{url}", style="List Bullet")
    document.save(ROOT / "docs" / "study.docx")


if __name__ == "__main__":
    main()
