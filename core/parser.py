from dataclasses import dataclass
import math

@dataclass
class VRPInstance:
    name: str
    dimension: int
    edge_weight_type: str
    capacity: int
    depot: int
    node_ids: list
    coordinates: dict
    demands: dict
    customers: list

def parse_vrp(data: bytes, name: str = "uploaded.vrp") -> VRPInstance:
    text = data.decode("utf-8-sig")
    sections = {}
    current = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.endswith("_SECTION"):
            current = line
            sections[current] = []
        elif line == "EOF":
            break
        elif current:
            sections[current].append(line)
        else:
            if ":" in line:
                key, value = line.split(":", 1)
                sections[key.strip()] = value.strip()
    def header(key, default=None):
        return sections.get(key, default)
    dimension = int(header("DIMENSION"))
    capacity = int(header("CAPACITY"))
    edge_type = str(header("EDGE_WEIGHT_TYPE", "EUC_2D")).upper()
    if edge_type != "EUC_2D":
        raise ValueError("Only EDGE_WEIGHT_TYPE : EUC_2D is supported")
    depot_value = header("DEPOT_SECTION")
    depot_lines = depot_value if isinstance(depot_value, list) else sections.get("DEPOT_SECTION", [])
    depot = next((int(x) for x in depot_lines if int(x) > 0), None)
    if depot is None:
        raise ValueError("No valid depot found")
    coords = {}
    for line in sections.get("NODE_COORD_SECTION", []):
        parts = line.split()
        if len(parts) >= 3:
            coords[int(parts[0])] = (float(parts[1]), float(parts[2]))
    demands = {}
    for line in sections.get("DEMAND_SECTION", []):
        parts = line.split()
        if len(parts) >= 2:
            demands[int(parts[0])] = int(parts[1])
    if set(coords) != set(demands):
        raise ValueError("Coordinate and demand node ID sets do not match")
    if len(coords) != dimension:
        raise ValueError(f"Expected {dimension} nodes, found {len(coords)}")
    customers = [n for n in coords if n != depot]
    if depot not in coords:
        raise ValueError("Depot ID is not present in NODE_COORD_SECTION")
    for n in customers:
        if demands[n] < 0:
            raise ValueError(f"Negative demand at customer {n}")
        if demands[n] > capacity:
            raise ValueError(f"Customer {n} demand exceeds vehicle capacity")
    return VRPInstance(name, dimension, edge_type, capacity, depot, list(coords), coords, demands, customers)
