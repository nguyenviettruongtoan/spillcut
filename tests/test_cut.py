import itertools
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from spillcut import Grid,Planner,costs,rebuild
from spillcut.defense import reachable
from spillcut.flow import Flow


def enumerate_cut(grid,cost,level):
    wet={i for i,h in enumerate(grid.values) if h<=level}
    candidates=[i for i in wet if i%grid.width not in (0,grid.width-1)]
    best=sum(cost.values)
    for flags in itertools.product([False,True],repeat=len(candidates)):
        blocked={i for i,active in zip(candidates,flags) if active}
        total=sum(cost.values[i] for i in blocked)
        if total>=best: continue
        # Independent left-to-right flood fill with direct coordinate arithmetic.
        active=wet-blocked
        front={i for i in active if i%grid.width==0}
        seen=set(front)
        while front:
            nxt=set()
            for i in front:
                y,x=divmod(i,grid.width)
                for yy,xx in ((y,x-1),(y,x+1),(y-1,x),(y+1,x)):
                    if 0<=yy<grid.height and 0<=xx<grid.width:
                        k=yy*grid.width+xx
                        if k in active and k not in seen: nxt.add(k)
            seen.update(nxt);front=nxt
        if not any(i%grid.width==grid.width-1 for i in seen):
            best=total
    return best


class CutTests(unittest.TestCase):
    def test_random_oracle(self):
        rng=random.Random(831)
        for _ in range(120):
            width=rng.randint(3,5);height=rng.randint(2,3)
            grid=Grid(width,height,tuple(rng.randrange(5) for _ in range(width*height)))
            cost=Grid(width,height,tuple(rng.randint(1,8) for _ in range(width*height)))
            plan=Planner(grid,cost)
            previous=0
            for level in (0,2,4):
                result=plan.advance(level)
                self.assertEqual(result.cost,enumerate_cut(grid,cost,level))
                self.assertEqual(result.cost,rebuild(grid,cost,level).cost)
                self.assertEqual(result.cost,sum(cost.values[i] for i in result.defended))
                self.assertLessEqual(result.cost,result.column_cost)
                self.assertGreaterEqual(result.cost,previous)
                self.assertFalse(reachable(grid,plan.wet,set(result.defended)))
                previous=result.cost

    def test_boundary_and_long_corridor(self):
        grid=Grid(800,2,(0,)*1600)
        plan=Planner(grid,costs(grid))
        result=plan.advance(0)
        self.assertGreater(result.cost,0)
        self.assertEqual(len(result.defended),2)
        with self.assertRaises(ValueError):plan.advance(0)
        with self.assertRaises(ValueError):plan.advance(-1)

    def test_new_edges_can_reroute(self):
        # A later augmenting path has to cancel part of a previous flow.
        graph=Flow(6)
        for u,v in ((0,1),(1,3),(3,5),(0,2)):
            graph.add(u,v,1)
        self.assertEqual(graph.run(0,5),1)
        graph.add(2,3,1);graph.add(1,4,1);graph.add(4,5,1)
        self.assertEqual(graph.run(0,5),2)
        graph.clear_flow()
        self.assertEqual(graph.value,0)
        self.assertEqual(graph.run(0,5),2)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp)/"report.html"
            stats=Path(tmp)/"stats.json"
            p=subprocess.run([sys.executable,"-m","spillcut","examples/valley.json",
                "--levels","110","120","135","--check","--html",out,"--json",stats],
                capture_output=True,text=True)
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertIn("Rising-level barrier explorer",out.read_text())
            self.assertEqual([r["cost"] for r in json.loads(stats.read_text())],[0,3,15])
            self.assertNotIn("/*__PAYLOAD__*/",out.read_text())

    def test_input_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.json"
            for bad in (None, {}, {"width":3,"height":2,"values":[1,2]},
                        {"width":3,"height":2,"values":[False]*6},
                        {"width":3,"height":2,"values":[-1]*6}):
                path.write_text(json.dumps(bad))
                with self.assertRaises(ValueError): Grid.load(path)
            grid=Grid(3,2,(1,)*6)
            with self.assertRaises(ValueError):Planner(grid,Grid(3,2,(0,)*6))
            with self.assertRaises(ValueError):Planner(grid,Grid(4,2,(1,)*8))
            with self.assertRaises(ValueError):Grid(3,2,(1,)*5)
            with self.assertRaises(ValueError):Planner(grid,costs(grid)).advance(1_000_001)


if __name__=="__main__":unittest.main()
