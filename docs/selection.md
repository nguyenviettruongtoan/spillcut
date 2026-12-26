# Topic selection

Scores 1–5 reflect a pre-implementation judgment, equal weights.

|Candidate|Specific gap|Practical use|Difficulty|Verification|Total|
|---|---:|---:|---:|---:|---:|
|Incremental exact cut across monotonically rising raster threshold|4|4|5|5|18|
|Single-level cheapest vertical barrier|1|3|2|5|11|
|General hydrodynamic flood mitigation optimizer|2|5|5|1|13|

[Structural flood mitigation research](https://doi.org/10.1029/2018WR024362) optimizes interventions for dynamic flooding with physical constraints; this project cannot make those claims. [GISSR Optimization](https://github.com/ym2540/GISSR_Optimization) chooses coastal protection cost under sea level rise. [MonotoneParametricMinCut](https://github.com/jonas-sauer/MonotoneParametricMinCut) addresses monotone source–sink capacities at a general graph level. [Two-stage electrical substation planning](https://github.com/INFORMSJoC/2023.0125) studies flood defenses with Gurobi/IPOPT. The narrower tool here provides an exact, independently auditable *static connectivity* barrier on an elevation raster at several thresholds with residual reuse, the terrain shown in the deliverable, and explicit cost comparisons. It does not assert new max-flow theory.

Hypothesis: When wet cells only grow, retaining feasible residual flow and activating only newly wet cells yields identical optimal barrier values and at least some timing benefit compared with rebuilding on the same sequence. A simple vertical-column barrier should sometimes lose to the min cut. Reject or revise if both directions fail to appear. Data source: [Mt Eden altitude grid via Vega v2.9.0](https://github.com/vega/vega-datasets/blob/v2.9.0/SOURCES.md); adapted from Ross Ihaka's elevation data in R `volcano`. Original elevations are coordinates in an illustrative raster and not presented as a real-world flood forecast.

Splits: preliminary feasibility used the 28×28 crop at x=0, y=0. All three 28×28 reporting crops use rows 30–57 and columns 0–27, 29–56 or 58–85, disjoint from development and from each other. Benchmark scenario costs are synthetic and fixed as `1+(17*row+11*column)%9` relative to each crop; both methods see identical fixed costs. Thresholds 110–170 in increments of 10 are fixed before reporting. No tuning on held-out data.
