from core.distance import distance_matrix,route_distance

def validate_solution(instance,routes,total_distance,capacity=None,max_vehicles=None):
    capacity=capacity or instance.capacity
    result={"feasible":False,"coverage_ok":False,"capacity_ok":False,"depot_ok":False,"distance_ok":False,"fleet_limit_ok":True,"route_loads":[],"route_distances":[],"errors":[]}
    seen=[]
    for ri,route in enumerate(routes):
        if not route:
            continue
        if route[0]!=instance.depot or route[-1]!=instance.depot:
            result["depot_ok"]=False;result["errors"].append(f"Route {ri+1} must begin and end at depot {instance.depot}")
        customers=route[1:-1]
        seen.extend(customers)
        load=sum(instance.demands.get(c,0) for c in customers)
        result["route_loads"].append(load)
        if any(c not in instance.customers for c in customers):
            result["errors"].append(f"Route {ri+1} contains an invalid or depot node")
        if load>capacity:
            result["errors"].append(f"Route {ri+1} load {load} exceeds capacity {capacity}")
    if len(seen)==len(set(seen)):
        pass
    else:
        result["errors"].append("A customer appears more than once")
    missing=set(instance.customers)-set(seen)
    extra=set(seen)-set(instance.customers)
    if missing or extra:
        result["errors"].append(f"Coverage mismatch: missing={sorted(missing)}, extra={sorted(extra)}")
    result["coverage_ok"]=(not missing and not extra and len(seen)==len(instance.customers))
    result["capacity_ok"]=(not any(load>capacity for load in result["route_loads"]))
    result["depot_ok"]=(all(r[0]==instance.depot and r[-1]==instance.depot for r in routes) if routes else True)
    if max_vehicles is not None:
        result["fleet_limit_ok"]=(len(routes)<=max_vehicles)
        if not result["fleet_limit_ok"]:
            result["errors"].append(f"Fleet limit {max_vehicles} exceeded")
    matrix,index=distance_matrix(instance)
    for ri,r in enumerate(routes):
        result["route_distances"].append(route_distance(instance,r,matrix,index))
    distance_ok=(sum(result["route_distances"])==total_distance)
    result["distance_ok"]=distance_ok
    if not distance_ok:
        result["errors"].append(f"Route distances total {sum(result['route_distances'])}, not reported {total_distance}")
    result["feasible"]=not result["errors"] and result["coverage_ok"] and result["capacity_ok"] and result["depot_ok"] and result["fleet_limit_ok"]
    return result
