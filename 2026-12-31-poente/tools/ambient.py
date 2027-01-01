"""Trace the light of the sky and the sun through the town to a grid of points."""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene

RAYS, BOUNCES = 448, 3
SUN = np.array([11.5 * v for v in (1, .521, .216)], 'f')
LEAF, FLOWER = [.1, .135, .045], [.36, .28, .45]
folder = Path('.bake/town')
town = json.loads((folder / 'town.json').read_text())
grid = town['grid']
nx, nz, ny = grid['size']
CEILING = 4  # The same value as in src/ambient.js.


def dot(a, b):
    return (a * b).sum(axis=-1)


def linear(v):
    return np.where(v < .04045, v / 12.92, ((v + .055) / 1.055)**2.4)


def albedo(material):
    color = np.array(material['color'])
    if material['leafy']:
        return FLOWER if material['bloom'] else LEAF
    if material['coat']:
        return color * material['coat']
    if material['map']:
        image = Image.open('public/' + material['map']).convert('RGB').resize((64, 64), Image.BOX)
        color = color * linear(np.asarray(image) / 255).mean((0, 1))
    return np.full(3, .2) if material['scan'] else np.minimum(color, .85)


triangles = np.fromfile(folder / 'triangles', 'f').reshape(-1, 3, 3)
kinds = np.fromfile(folder / 'kinds', 'u2')
colors = np.array([albedo(m) for m in town['materials']], 'f')[kinds]
leafy = np.array([m['leafy'] for m in town['materials']])[kinds]
normals = np.cross(triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0])
normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
sun = np.array(town['sun'], 'f')
sun /= np.linalg.norm(sun)
# Radiance of the sky as a small panorama: rows from the zenith to the nadir.
sky = np.fromfile('tools/sky.bin', 'f').reshape(32, 64, 3)

x = grid['x'] + np.arange(nx) * grid['step']
z = grid['z'] + np.arange(nz) * grid['step']
y = grid['low'] + grid['rise'] * (2**(np.arange(ny) / 2) - 1)
Y, Z, X = np.meshgrid(y, z, x, indexing='ij')
points = np.stack([X, Y, Z], -1).reshape(-1, 3).astype('f')
buried = np.zeros(len(points), bool)
for a, b, c, d, top in town['solids']:
    buried |= ((points[:, 0] > a) & (points[:, 0] < c) & (points[:, 2] > b)
               & (points[:, 2] < d) & (points[:, 1] < top))

# The same even spread of directions for every point, turned at random.
i = np.arange(RAYS) + .5
h, a = 1 - 2 * i / RAYS, i * np.pi * (1 + 5**.5)
sphere = np.stack([np.cos(a) * np.sqrt(1 - h * h), h, np.sin(a) * np.sqrt(1 - h * h)], 1)


def sky_radiance(d):
    rows, cols = sky.shape[:2]
    v = np.arccos(np.clip(d[:, 1], -1, 1)) / np.pi
    u = np.arctan2(d[:, 2], d[:, 0]) / (2 * np.pi) + .5
    return sky[np.minimum((v * rows).astype(int), rows - 1), (u * cols).astype(int) % cols]


def sample(field, p, n):
    """Irradiance at points p with normals n, from the last pass of the grid."""
    q = p + n * .5
    u = (q[:, 0] - grid['x']) / grid['step']
    w = (q[:, 2] - grid['z']) / grid['step']
    v = 2 * np.log2(np.maximum(0, (q[:, 1] - grid['low']) / grid['rise']) + 1)
    at = (np.clip(np.rint(v), 0, ny - 1).astype(int) * nz + np.clip(np.rint(w), 0, nz - 1).astype(int)) * nx \
        + np.clip(np.rint(u), 0, nx - 1).astype(int)
    c = field[at]
    return np.maximum(c[:, 0] + (c[:, 1:] * n[:, :, None]).sum(1), 0)


scene = None


def begin():
    global scene
    scene = EmbreeScene()
    TriangleMesh(scene, triangles)


def lamp_field():
    """Project the warm lamps into the same four coefficients as daylight."""
    scene = EmbreeScene()
    TriangleMesh(scene, triangles)
    field = np.zeros((len(points), 4, 3), 'f')
    for x, y, z, power in town['lights']:
        delta = np.array([x, y, z], 'f') - points
        d2 = dot(delta, delta)
        ids = np.flatnonzero((d2 < 36) & ~buried)
        distance = np.sqrt(d2[ids])
        direction = delta[ids] / np.maximum(distance[:, None], .001)
        # Stop short of the glass and its fitting.
        hit = scene.run(points[ids].copy(), direction.copy(), output=1)
        visible = hit['tfar'] > distance - .22
        strength = power * visible * (1 - d2[ids] / 36)**2 / (.36 + d2[ids])
        warm = strength[:, None] * np.array([1, .47, .16], 'f')
        field[ids, 0] += warm * .25
        field[ids, 1:] += warm[:, None, :] * direction[:, :, None] * .5
    return field


def gather(job):
    ids, field, seed = job
    rng = np.random.default_rng(seed)
    q, _ = np.linalg.qr(rng.normal(size=(len(ids), 3, 3)))
    d = np.einsum('nij,rj->nri', q, sphere).astype('f').reshape(-1, 3)
    start = np.repeat(points[ids], RAYS, 0)
    hits = scene.run(start.copy(), d.copy(), output=1)
    face, far = hits['primID'], hits['tfar']
    hit = face >= 0
    light = np.zeros_like(d)
    light[~hit] = sky_radiance(d[~hit])
    f = face[hit]
    n = normals[f]
    back = dot(n, d[hit]) > 0
    n = np.where(back[:, None], -n, n)
    p = start[hit] + d[hit] * far[hit][:, None] + n * .004
    direct = np.maximum(0, dot(n, sun))
    lit = np.zeros(len(p), bool)
    todo = direct > 0
    if todo.any():
        lit[todo] = scene.run(p[todo].astype('f'), np.broadcast_to(sun, (todo.sum(), 3)).copy()) < 0
    arriving = SUN * (direct * lit)[:, None]
    if field is not None:
        arriving = arriving + sample(field, p, n)
    light[hit] = arriving * colors[f] / np.pi
    wrong = np.zeros(len(d), bool)
    wrong[hit] = back & ~leafy[f]
    light = light.reshape(len(ids), RAYS, 3)
    d = d.reshape(len(ids), RAYS, 3)
    # Irradiance for a normal n is out[0] + n . out[1:].
    solid = 4 * np.pi / RAYS
    out = np.empty((len(ids), 4, 3), 'f')
    out[:, 0] = light.sum(1) * solid / 4
    for k in range(3):
        out[:, k + 1] = (light * d[:, :, k, None]).sum(1) * solid / 2
    up = d[:, :, 1] > 0
    free = (~hit).reshape(len(ids), RAYS)
    return out, (free & up).sum(1) / up.sum(1), wrong.reshape(len(ids), RAYS).mean(1)


def spread(values, bad):
    """Fill the points inside walls with the mean of their open neighbours."""
    shape = (ny, nz, nx)
    values, good = values.reshape(*shape, -1).copy(), ~bad.reshape(shape)
    for _ in range(6):
        total, weight = np.zeros_like(values), np.zeros(shape)
        for axis, step in ((2, 1), (2, -1), (1, 1), (1, -1)):
            total += np.roll(values * good[..., None], step, axis)
            weight += np.roll(good, step, axis)
        new = ~good & (weight > 0)
        values[new] = total[new] / weight[new][:, None]
        good |= new
    return values.reshape(len(bad), -1)


if __name__ == '__main__':
    lamps = lamp_field()
    field = None
    jobs = np.array_split(np.arange(len(points)), len(points) // 1500)
    print(len(points), 'points', len(triangles), 'triangles', flush=True)
    with Pool(int(sys.argv[1]) if len(sys.argv) > 1 else None, begin) as pool:
        for bounce in range(BOUNCES):
            parts = pool.map(gather, [(j, field, n + 1000 * bounce) for n, j in enumerate(jobs)], 1)
            out, share, wrong = (np.concatenate(v) for v in zip(*parts))
            out += lamps
            bad = buried | (wrong > .25)
            packed = spread(np.concatenate([out.reshape(-1, 12), share[:, None]], 1), bad)
            field = packed[:, :12].reshape(-1, 4, 3)
            print('bounce', bounce, 'mean', field[:, 0].mean(0).round(3), 'bad', bad.mean().round(3), flush=True)
    share = packed[:, 12]
    mean = np.maximum(field[:, 0], 1e-4)
    print('largest', mean.max(0).round(2), 'lean', np.abs(field[:, 1:] / mean[:, None]).max().round(2))
    first = np.c_[np.sqrt(mean / CEILING), share]
    lean = (np.clip(field[:, 1:] / mean[:, None], -2, 2) + 2) / 4
    blocks = [first] + [np.c_[lean[:, k], np.ones(len(mean))] for k in range(3)]
    noise = np.random.default_rng(3).random((4, len(mean), 4)) - .5
    data = np.clip(np.rint(np.stack(blocks) * 255 + noise * .8), 0, 255).astype('u1')
    data.tofile('public/ambient.bin')
    # The light of an open field, for everything outside the grid.
    d = sphere
    light = np.where(d[:, 1:2] > 0, sky_radiance(d), .035)
    open_sky = [light.mean(0) * np.pi] + [(light * d[:, k, None]).mean(0) * 2 * np.pi for k in range(3)]
    Path('src/open.json').write_text(json.dumps([[round(float(c), 3) for c in row] for row in open_sky]) + '\n')
    print(json.dumps(np.round(open_sky, 2).tolist()))
