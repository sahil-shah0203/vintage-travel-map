"""Deterministic DSATUR coloring with spatial adjacency and color-distance scoring."""
import numpy as np
from matplotlib.colors import to_rgb
from shapely.strtree import STRtree
from . import config as C

def colors_for(countries):
    shapes = list(countries.geometry)
    tree = STRtree(shapes)
    graph = [set() for _ in shapes]
    # Include neighbors within 2 km to catch minute coastline/topology gaps.
    # Actual shared-border and near-neighbor checks use projected meters.
    for i, shape in enumerate(shapes):
        for j in tree.query(shape.buffer(2000)):
            j = int(j)
            if i != j and shape.distance(shapes[j]) <= 2000:
                graph[i].add(j)
                graph[j].add(i)
    codes = list(countries.ADM0_A3)
    areas = np.array([g.area for g in shapes])
    weights = np.sqrt(areas / 1e12)
    rgb = np.array([to_rgb(c) for c in C.PALETTE])
    # Weighted opponent differences emphasize lightness and warm/cool separation.
    opponent = np.stack([rgb @ [0.2126, 0.7152, 0.0722], rgb[:,0]-rgb[:,1],
                         rgb[:,1]-rgb[:,2]], axis=1)
    distances = np.linalg.norm((opponent[:,None,:]-opponent[None,:,:])*[1,1.5,1.5],axis=2)
    assigned = {i: C.ANCHORS[c] for i,c in enumerate(codes) if c in C.ANCHORS}
    usage = np.zeros(len(C.PALETTE))
    counts = np.zeros(len(C.PALETTE))
    for i,c in assigned.items():
        usage[c] += weights[i]
        counts[c] += 1
    while len(assigned) < len(shapes):
        remaining = [i for i in range(len(shapes)) if i not in assigned]
        i = max(remaining, key=lambda k: (len({assigned[j] for j in graph[k] if j in assigned}),
                                         len(graph[k]), areas[k], codes[k]))
        neighbors = [assigned[j] for j in graph[i] if j in assigned]
        valid = [c for c in range(len(C.PALETTE)) if c not in neighbors]
        if not valid:
            raise RuntimeError('Palette exhausted: expand palette rather than merge neighbor colors')
        def score(c):
            contrast = min([distances[c,n] for n in neighbors], default=0.07)
            return min(contrast, .085) - .13 * usage[c] / max(usage.sum(), 1) - .045 * counts[c] / max(counts.sum(),1)
        chosen = max(valid, key=lambda c: (score(c), -usage[c], -c))
        assigned[i] = chosen
        usage[chosen] += weights[i]
        counts[chosen] += 1
    conflicts = [(codes[i],codes[j]) for i in range(len(shapes)) for j in graph[i]
                 if j>i and assigned[i] == assigned[j]]
    if conflicts:
        raise AssertionError(conflicts)
    colors = []
    for i,code in enumerate(codes):
        color = rgb[assigned[i]].copy()
        if code == 'ATA':
            color = np.array(to_rgb(C.ANTARCTICA))
        colors.append(color)
    return colors, dict(algorithm='DSATUR; 2 km proximity; contrast and area-balanced palette',
                       edges=sum(map(len,graph))//2, graph=[(codes[i], codes[j]) for i in range(len(shapes)) for j in graph[i] if j > i], identical_neighbor_colors=conflicts,
                       assignments={c: C.PALETTE[assigned[i]] for i,c in enumerate(codes)})
