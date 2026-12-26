import argparse
import json
from dataclasses import asdict
from pathlib import Path
from . import Grid, Planner, costs, rebuild
from .render import render


def main():
    p=argparse.ArgumentParser(description="Exact west-to-east static barrier cost by water level.")
    p.add_argument("terrain",type=Path)
    p.add_argument("--levels",type=int,nargs="+",required=True)
    p.add_argument("--costs",type=Path,help="positive integer cost grid")
    p.add_argument("--html",type=Path,help="save a self-contained interactive report")
    p.add_argument("--json",type=Path,help="save exact costs and defended indices")
    p.add_argument("--check",action="store_true",help="cross-check all levels by rebuilding flow")
    args=p.parse_args()
    try:
        terrain=Grid.load(args.terrain)
        cost=Grid.load(args.costs) if args.costs else costs(terrain)
        planner=Planner(terrain,cost)
        results=[]
        for level in args.levels:
            result=planner.advance(level)
            if args.check and rebuild(terrain,cost,level).cost != result.cost:
                raise RuntimeError("flow reuse disagrees with a fresh network")
            results.append(result)
        print(" level    wet    exact   column    saved    barrier   new flow")
        for r in results:
            print(f"{r.level:6} {r.flooded:6} {r.cost:8} {r.column_cost:8} "
                  f"{r.column_cost-r.cost:8} {len(r.defended):10} {r.new_flow:10}")
        if args.json:
            args.json.write_text(json.dumps([asdict(r) for r in results], indent=2) + "\n",
                                 encoding="utf-8")
        if args.html:
            render(terrain,cost,results,args.html)
    except (OSError, ValueError, RuntimeError) as error:
        p.error(str(error))


if __name__=="__main__":
    main()
