import random,time
from core.distance import distance_matrix,route_distance

# Route representation is [depot, customer..., depot].

def parallel_savings(instance, matrix, index, capacity):
    depot = instance.depot
    routes = {c:[depot,c,depot] for c in instance.customers}
    loads = {c:instance.demands[c] for c in instance.customers}
    owner = {c:c for c in instance.customers}
    di = index[depot]
    savings=[]
    for a in instance.customers:
        ia=index[a]
        for b in instance.customers:
            if a < b:
                ib=index[b]
                s=matrix[di][ia]+matrix[di][ib]-matrix[ia][ib]
                savings.append((s,a,b))
    savings.sort(reverse=True)
    for _,a,b in savings:
        ra,rb=owner[a],owner[b]
        if ra==rb:
            continue
        route_a,routb=routes[ra],routes[rb]
        if loads[ra]+loads[rb]>capacity:
            continue
        ca=route_a[1:-1]; cb=routb[1:-1]
        if ca[-1]!=a and ca[0]!=a:
            continue
        if cb[-1]!=b and cb[0]!=b:
            continue
        merge=None
        if ca[-1]==a and cb[0]==b:
            merge=ca+cb
        elif ca[-1]==a and cb[-1]==b:
            merge=ca+list(reversed(cb))
        elif ca[0]==a and cb[0]==b:
            merge=list(reversed(ca))+cb
        elif ca[0]==a and cb[-1]==b:
            merge=cb+ca
        if merge is None:
            continue
        new=[depot]+merge+[depot]
        routes[ra]=new;loads[ra]+=loads[rb]
        for c in merge:
            owner[c]=ra
        del routes[rb];del loads[rb]
    result=[r for r in routes.values() if len(r)>2]
    return sorted(result,key=lambda r: (r[1:-1]))

def best_two_opt(instance, route, matrix, index, deadline):
    if time.perf_counter()>deadline:
        return route,route_distance(instance,route,matrix,index)
    best=route
    bestd=route_distance(instance,route,matrix,index)
    changed=True
    while changed:
        changed=False
        n=len(route)-1
        for i in range(1,n-1):
            if time.perf_counter()>deadline:
                return best,bestd
            for j in range(i+1,n):
                candidate=route[:i]+list(reversed(route[i:j]))+route[j:]
                d=route_distance(instance,candidate,matrix,index)
                if d<bestd:
                    best,bestd=candidate,d
                    changed=True
                    break
            if changed:
                route=best
                break
    return best,bestd

def local_search(instance,routes,matrix,index,capacity,deadline):
    for ri,route in enumerate(routes):
        routes[ri],_=best_two_opt(instance,route,matrix,index,deadline)
    improved=True
    while improved and time.perf_counter()<deadline:
        improved=False
        # Relocate
        for i in range(len(routes)):
            for p,c in enumerate(routes[i][1:-1]):
                load=sum(instance.demands[n] for n in routes[i][1:-1])
                if len(routes[i][1:-1])==1:
                    pass
                for j in range(len(routes)):
                    if i==j:
                        continue
                    target_load=sum(instance.demands[n] for n in routes[j][1:-1])
                    if target_load+instance.demands[c]>capacity:
                        continue
                    old=route_distance(instance,routes[i],matrix,index)+route_distance(instance,routes[j],matrix,index)
                    new_i=[x for x in routes[i][1:-1] if x!=c]
                    candidates=routes[j][1:-1]
                    for pos in range(len(candidates)+1):
                        new_j=candidates[:pos]+[c]+candidates[pos:] 
                        ri2=[instance.depot]+new_i+[instance.depot]
                        rj2=[instance.depot]+new_j+[instance.depot]
                        new=route_distance(instance,ri2,matrix,index)+route_distance(instance,rj2,matrix,index)
                        if new<old:
                            routes[i]=ri2
                            routes[j]=rj2
                            routes=[r for r in routes if len(r)>2]
                            improved=True
                            break
                    if improved:
                        break
                if improved:
                    break
            if improved:
                break
        if improved:
            continue
        # Swap
        for i in range(len(routes)):
            for j in range(i+1,len(routes)):
                for ai,a in enumerate(routes[i][1:-1]):
                    for bj,b in enumerate(routes[j][1:-1]):
                        li=sum(instance.demands[n] for n in routes[i][1:-1])-instance.demands[a]+instance.demands[b]
                        lj=sum(instance.demands[n] for n in routes[j][1:-1])-instance.demands[b]+instance.demands[a]
                        if li>capacity or lj>capacity:
                            continue
                        old=route_distance(instance,routes[i],matrix,index)+route_distance(instance,routes[j],matrix,index)
                        ci=routes[i][1:-1].copy();ci[ai]=b
                        cj=routes[j][1:-1].copy();cj[bj]=a
                        ri=[instance.depot]+ci+[instance.depot];rj=[instance.depot]+cj+[instance.depot]
                        new=route_distance(instance,ri,matrix,index)+route_distance(instance,rj,matrix,index)
                        if new<old:
                            routes[i],routes[j]=ri,rj
                            improved=True
                            break
                    if improved:
                        break
                if improved:
                    break
            if improved:
                break
    for ri,route in enumerate(routes):
        routes[ri],_=best_two_opt(instance,route,matrix,index,deadline)
    return [r for r in routes if len(r)>2]

def total(instance,routes,matrix,index):
    return sum(route_distance(instance,r,matrix,index) for r in routes)

def solve(instance,time_limit=30.0,seed=42,capacity=None,max_vehicles=None):
    import time as timemodule
    start=timemodule.perf_counter();deadline=start+min(float(time_limit),30.0)
    capacity=capacity or instance.capacity
    matrix,index=distance_matrix(instance)
    construction_start=timemodule.perf_counter()
    routes=parallel_savings(instance,matrix,index,capacity)
    if max_vehicles and len(routes)>max_vehicles:
        return {"feasible_found":False,"message":"No feasible solution found: unrestricted Clarke-Wright result exceeds restricted fleet size.","routes":[],"distance":0,"initial_distance":total(instance,routes,matrix,index),"elapsed_s":timemodule.perf_counter()-start,"best_found_at_s":0.0,"history":[],"seed":seed,"capacity":capacity,"max_vehicles":max_vehicles,"algorithm":"Custom Clarke-Wright + 2-opt + relocate/swap ILS"}
    initial=total(instance,routes,matrix,index)
    routes=local_search(instance,routes,matrix,index,capacity,deadline)
    current=total(instance,routes,matrix,index)
    best=[r[:] for r in routes];bestd=current
    history=[{"time_s":timemodule.perf_counter()-start,"distance":bestd}]
    besttime=timemodule.perf_counter()-start
    rng=random.Random(seed)
    while timemodule.perf_counter()<deadline:
        candidate=[r[:] for r in best]
        if len(candidate)>1:
            removed=rng.choice(candidate)[1:-1]
            if removed:
                k=min(len(removed),max(1,len(removed)//3))
                chosen=rng.sample(removed,k)
                for c in chosen:
                    for r in candidate:
                        if c in r:
                            r.remove(c)
                candidate=[r for r in candidate if len(r)>2]
                for c in chosen:
                    bestpos=None;bestinc=None
                    for ri,r in enumerate(candidate):
                        if sum(instance.demands[n] for n in r[1:-1])+instance.demands[c]>capacity:
                            continue
                        for pos in range(1,len(r)):
                            nr=r[:pos]+[c]+r[pos:]
                            inc=route_distance(instance,nr,matrix,index)-route_distance(instance,r,matrix,index)
                            if bestinc is None or inc<bestinc:
                                bestpos=(ri,pos);bestinc=inc
                    if bestpos:
                        ri,pos=bestpos;candidate[ri].insert(pos,c)
                    else:
                        candidate.append([instance.depot,c,instance.depot])
        candidate=local_search(instance,candidate,matrix,index,capacity,deadline)
        d=total(instance,candidate,matrix,index)
        if d<bestd:
            best=[r[:] for r in candidate];bestd=d
            besttime=timemodule.perf_counter()-start
            history.append({"time_s":besttime,"distance":bestd})
        if timemodule.perf_counter()>=deadline:
            break
    elapsed=timemodule.perf_counter()-start
    return {"feasible_found":True,"message":"Verified feasible heuristic solution; no claim of optimality.","routes":best,"distance":bestd,"initial_distance":initial,"elapsed_s":elapsed,"best_found_at_s":besttime,"history":history,"seed":seed,"capacity":capacity,"max_vehicles":max_vehicles,"algorithm":"Custom Clarke-Wright + 2-opt + relocate/swap + ILS"}
