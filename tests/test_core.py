import unittest
from core.parser import parse_vrp
from core.distance import distance_matrix,edge_distance
from core.solver import solve
from core.validator import validate_solution

class CoreTests(unittest.TestCase):
    def make_instance(self, coords, demands, depot=1, capacity=10):
        lines=["NAME : synthetic","TYPE : CVRP","DIMENSION : %d"%len(coords),"EDGE_WEIGHT_TYPE : EUC_2D","CAPACITY : %d"%capacity,"NODE_COORD_SECTION"]
        for n,(x,y) in coords.items(): lines.append(f"{n} {x} {y}")
        lines.append("DEMAND_SECTION")
        for n,d in demands.items(): lines.append(f"{n} {d}")
        lines += ["DEPOT_SECTION",str(depot),"-1","EOF"]
        return parse_vrp("\n".join(lines).encode(),"synthetic.vrp")
    def test_distance(self):
        ins=self.make_instance({1:(0,0),2:(3,4)}, {1:0,2:1})
        self.assertEqual(edge_distance(ins,1,2),5)
    def test_single_customer(self):
        ins=self.make_instance({7:(0,0),42:(3,4)}, {7:0,42:5},7,10)
        r=solve(ins,1,42);self.assertTrue(r["feasible_found"])
        v=validate_solution(ins,r["routes"],r["distance"]);self.assertTrue(v["feasible"])
    def test_capacity(self):
        ins=self.make_instance({1:(0,0),2:(1,0),3:(2,0)}, {1:0,2:5,3:5},1,10)
        r=solve(ins,1,42);v=validate_solution(ins,r["routes"],r["distance"]);self.assertTrue(v["feasible"])
    def test_oversized(self):
        ins=self.make_instance({1:(0,0),2:(1,0)}, {1:0,2:11},1,10)
        with self.assertRaises(ValueError): solve(ins,1,42)
    def test_unusual_depot_and_ids(self):
        ins=self.make_instance({9:(0,0),20:(1,1),44:(5,5)}, {9:0,20:2,44:3},9,10)
        r=solve(ins,1,42);v=validate_solution(ins,r["routes"],r["distance"]);self.assertTrue(v["feasible"])

if __name__=="__main__": unittest.main()
