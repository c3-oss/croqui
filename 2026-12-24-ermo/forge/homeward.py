"""The mark of Homeward: a roof that is also an arrow pointing up, and an open door below it.

`mark(0.5, (x, y, z), (90, 0, 0), amber)` puts it on a wall that faces -Y, turned as `walker.text` turns letters.
`shapes()` gives the same drawing as flat outlines for pictures made without Blender.
"""

# One unit is the width of the roof. The middle of the mark is at (0, 0), up is +y.
ROOF = [(-0.50, 0.04), (0.0, 0.50), (0.50, 0.04), (0.50, -0.20), (0.0, 0.26), (-0.50, -0.20)]
DOOR = [(-0.19, -0.46), (0.05, -0.56), (0.05, 0.10), (-0.19, 0.00)]


def shapes(size=1.0):
    """Outlines [(x, y), ...] of the roof and the door, `size` wide."""
    return [[(x * size, y * size) for x, y in ring] for ring in (ROOF, DOOR)]


def mark(size, at, rot=(90, 0, 90), mat=None, deep=0.004):
    """The painted mark, `size` metres wide, with its middle at `at`."""
    import kit
    return kit.join([kit.prism(ring, deep, at, rot, 0, mat) for ring in shapes(size)], "homeward")
