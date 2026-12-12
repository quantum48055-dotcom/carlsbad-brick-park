"""Voxelize → shell → greedy pack → stagger → colour jitter → structure check (P2). Stub until P2."""


def build_brickify(data):
    return {"objects": [], "tris": 0, "bricks": 0, "floating_bricks": 0}


def count_floating_bricks(bricks):
    """bricks: list of dicts with 'cells' (set of (x, y, layer)). A brick is grounded if it sits on
    layer 0 or overlaps (shares an x,y cell on the layer below/above) a grounded brick. Returns the
    number of bricks with no stud-overlap chain to the ground."""
    by_cell = {}
    for idx, b in enumerate(bricks):
        for cell in b["cells"]:
            by_cell[cell] = idx
    grounded = set(i for i, b in enumerate(bricks) if any(c[2] == 0 for c in b["cells"]))
    frontier = list(grounded)
    while frontier:
        i = frontier.pop()
        for (x, y, z) in bricks[i]["cells"]:
            for dz in (-1, 1):
                j = by_cell.get((x, y, z + dz))
                if j is not None and j not in grounded:
                    grounded.add(j)
                    frontier.append(j)
    return len(bricks) - len(grounded)
