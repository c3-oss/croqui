"""Draw the paving and floor tiles: colour, height and roughness of every stone."""
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
from scipy.spatial import cKDTree

rng = np.random.default_rng(1986)
OUT = 'public/surfaces/'


def noise(size, scale, octaves=4):
    """Tiling value noise around zero, with a standard deviation of one."""
    total = np.zeros((size, size))
    for o in range(octaves):
        field = gaussian_filter(rng.normal(size=(size, size)), scale / 2**o, mode='wrap')
        total += field / field.std() / 1.8**o
    return total / total.std()


def stones(size, points, metric=(1, 1)):
    """Index of the nearest stone and the distance to the joint, in pixels."""
    metric = np.array(metric, dtype=float)
    tiles = np.concatenate([points + [i, j] for i in (-1, 0, 1) for j in (-1, 0, 1)])
    ids = np.tile(np.arange(len(points)), 9)
    near = ((tiles > -.1) & (tiles < 1.1)).all(axis=1)
    tiles, ids = tiles[near], ids[near]
    grid = (np.indices((size, size)).reshape(2, -1).T[:, ::-1] + .5) / size
    # Bend the joints, so that no stone has a perfectly straight edge.
    bend = np.c_[noise(size, 9).ravel(), noise(size, 9).ravel()] * .0011
    d, k = cKDTree(tiles * metric).query((grid + bend) * metric, k=2, workers=-1)
    gap = np.linalg.norm((tiles[k[:, 0]] - tiles[k[:, 1]]) * metric, axis=1)
    edge = (d[:, 1]**2 - d[:, 0]**2) / (2 * gap) * size
    return ids[k[:, 0]].reshape(size, size), edge.reshape(size, size)


def save(name, color, height, rough, strength):
    def write(kind, data, quality):
        image = Image.fromarray((np.clip(data, 0, 1) * 255).round().astype('u1'))
        image.save(f'{OUT}{name}-{kind}.webp', quality=quality, method=6)

    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * strength
    n = np.stack([-dx, dy, np.ones_like(dx)], axis=-1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    write('Diffuse', np.where(color < .0031308, color * 12.92, 1.055 * np.abs(color)**(1 / 2.4) - .055), 82)
    write('nor_gl', n * .5 + .5, 84)
    half = (rough[::2, ::2] + rough[1::2, ::2] + rough[::2, 1::2] + rough[1::2, 1::2]) / 4
    write('Rough', np.repeat(half[..., None], 3, axis=-1), 64)


def mosaic():
    """Calçada portuguesa: limestone and basalt cubes set in waves."""
    size, across = 2048, 54
    cells = np.indices((across, across)).reshape(2, -1).T[:, ::-1]
    points = (cells + .5 + rng.uniform(-.27, .27, cells.shape)) / across
    ids, edge = stones(size, points)
    x, y = points.T
    wave = (y * 4 + .30 * np.sin(x * 2 * np.pi * 2)) % 1
    dark = wave < .44
    tone = rng.normal(1, .1, len(points))[:, None]
    base = np.where(dark[:, None], [.052, .053, .057], [.56, .525, .45]) * tone
    base *= 1 + rng.normal(0, .035, (len(points), 3))
    grain = noise(size, 2.2, 3)[..., None]
    stain = noise(size, 120, 4)[..., None]
    color = base[ids] * (1 + .09 * grain) * (1 + .11 * stain)
    joint = np.clip((edge - 1.1) / 2.4, 0, 1)[..., None]
    sand = np.array([.17, .14, .1]) * (1 + .18 * grain)
    color = color * joint + sand * (1 - joint)
    tilt = rng.normal(0, 1, (len(points), 3))
    yy, xx = np.indices((size, size)) / size
    local = (xx - x[ids]) * tilt[ids, 0] + (yy - y[ids]) * tilt[ids, 1]
    dome = 1 - np.exp(-np.maximum(edge, 0) / 4.6)
    height = dome * 1.5 + local * 9 + tilt[ids, 2] * .12 * joint[..., 0] + .05 * grain[..., 0]
    worn = np.where(dark, .42, .5)[ids]
    save('calcada', color, height, np.where(joint[..., 0] > .5, worn + .06 * grain[..., 0], .95), 1.5)


def cobbles():
    """Paralelepípedo: rows of granite setts with earth in the joints."""
    size, rows = 2048, 17
    points, shape = [], []
    for r in range(rows):
        count = 10
        offset = rng.uniform()
        for c in range(count):
            points.append([(c + offset + rng.uniform(-.13, .13)) / count % 1,
                           (r + .5 + rng.uniform(-.07, .07)) / rows])
    points = np.array(points)
    ids, edge = stones(size, points, (1, rows / 10))
    kind = rng.uniform(size=len(points))
    base = np.array([.145, .14, .137])[None] * rng.normal(1, .17, len(points))[:, None]
    base = np.where((kind < .2)[:, None], base * [1.22, 1.05, .9], base)
    base = np.where((kind > .86)[:, None], base * .62, base)
    speck = noise(size, 1.5, 2)[..., None]
    rough_face = noise(size, 16, 5)
    stain = noise(size, 150, 3)[..., None]
    color = base[ids] * (1 + .24 * speck) * (1 + .1 * rough_face[..., None]) * (1 + .1 * stain)
    joint = np.clip((edge - 5) / 8, 0, 1)[..., None]
    moss = np.clip(noise(size, 60, 3) - .5, 0, 1)[..., None]
    earth = (np.array([.085, .065, .043]) * (1 - moss) + np.array([.05, .068, .022]) * moss)
    earth = earth * (1 + .25 * speck)
    color = color * joint + earth * (1 - joint)
    lift = rng.normal(0, 1, len(points))
    dome = 1 - np.exp(-np.maximum(edge - 3, 0) / 17)
    height = dome * 7 + lift[ids] * .5 * joint[..., 0] + rough_face * .55 * joint[..., 0] + speck[..., 0] * .05
    save('paralelepipedo', color, height, np.where(joint[..., 0] > .5, .52 + .07 * rough_face, .97), .62)


def tiles():
    """Ladrilho hidráulico: a pressed cement tile with a flower, four across."""
    size, across = 1024, 4
    cell = size // across
    yy, xx = (np.indices((cell, cell)) + .5) / cell * 2 - 1
    r, a = np.hypot(xx, yy), np.arctan2(yy, xx)
    cream, green, red, ink = map(np.array, ([.52, .45, .32], [.13, .2, .165], [.3, .088, .05], [.06, .055, .05]))
    tile = np.ones((cell, cell, 3)) * cream

    def lay(mask, color):
        soft = np.clip(mask * cell * .5 + .5, 0, 1)[..., None]
        tile[:] = tile * (1 - soft) + color * soft

    lay(.07 - np.abs(r - .93), green)
    corner = np.hypot(np.abs(xx) - 1, np.abs(yy) - 1)
    lay(.44 - corner, red)
    lay(.05 - np.abs(corner - .44), ink)
    lay(.17 - corner, cream)
    lay(.62 * np.abs(np.cos(2 * a))**.7 - r, green)
    lay(.5 * np.abs(np.cos(2 * a))**1.4 - r, cream)
    lay(.44 * np.abs(np.sin(2 * a))**2 - r, red)
    lay(.13 - r, ink)
    color = np.tile(tile, (across, across, 1))
    tone = np.kron(rng.normal(1, .05, (across, across)), np.ones((cell, cell)))[..., None]
    worn = noise(size, 50, 4)[..., None]
    color = color * tone * (1 + .07 * worn) * (1 + .035 * noise(size, 1.5, 2)[..., None])
    side = np.minimum(1 - np.abs(xx), 1 - np.abs(yy)) * cell / 2
    joint = np.tile(np.clip((side - 1) / 1.4, 0, 1), (across, across))
    color = color * joint[..., None] + np.array([.12, .1, .08]) * (1 - joint[..., None])
    rough = .36 + .1 * np.clip(worn[..., 0], -1, 2) + (1 - joint) * .5
    save('ladrilho', color, joint * 1.2 + .03 * worn[..., 0], rough, 1)


for make in (mosaic, cobbles, tiles):
    if len(sys.argv) < 2 or make.__name__ in sys.argv[1:]:
        make()
