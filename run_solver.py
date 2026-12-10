"""Command-line solver entry point."""
import argparse,json
from pathlib import Path
from core.parser import parse_vrp
from core.solver import solve
from core.validator import validate_solution

def main():
    p=argparse.ArgumentParser();p.add_argument("instance",type=Path);p.add_argument("--time-limit",type=float,default=30);p.add_argument("--seed",type=int,default=42)
    args=p.parse_args();instance=parse_vrp(args.instance.read_bytes(),args.instance.name)
    result=solve(instance,min(args.time_limit,30),args.seed)
    if result["feasible_found"]:
        result["validation"]=validate_solution(instance,result["routes"],result["distance"])
    print(json.dumps({"instance":instance.name,**result},indent=2))
    return 0 if result["feasible_found"] and result["validation"]["feasible"] else 2

if __name__=="__main__": raise SystemExit(main())
