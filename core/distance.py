import math

def edge_distance(instance, i, j):
    xi, yi = instance.coordinates[i]
    xj, yj = instance.coordinates[j]
    return math.floor(math.sqrt((xi-xj)**2+(yi-yj)**2)+0.5)

def distance_matrix(instance):
    ids = instance.node_ids
    index = {node:k for k,node in enumerate(ids)}
    n = len(ids)
    matrix = [[0]*n for _ in range(n)]
    for a,i in enumerate(ids):
        for b,j in enumerate(ids):
            if b >= a:
                matrix[a][b] = matrix[b][a] = edge_distance(instance,i,j)
    return matrix,index

def route_distance(instance, route, matrix=None, index=None):
    if matrix is None:
        matrix,index = distance_matrix(instance)
    total = 0
    for i,j in zip(route,route[1:]):
        total += matrix[index[i]][index[j]]
    return total
