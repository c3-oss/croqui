"""Bake skylight, reflected sunlight and lamp visibility into four bytes per vertex."""
import json
import sys
from scipy.sparse import csr_matrix
from pathlib import Path

import numpy as np
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene

room = int(sys.argv[1])
folder = Path(".bake") / str(room)
settings = json.loads((folder / 'lights.json').read_text())
colors = []
positions, normals, triangles, curtains = [], [], [], []
total = 0
with open(folder / "scene", "rb") as f:
    while (header := np.fromfile(f, "u4", 4)).size:
        count, size, shade, linen = map(int, header)
        colors.append(np.tile(np.fromfile(f, "f", 3), (count,1)))
        positions.append(np.fromfile(f, "f", 3 * count).reshape(-1, 3))
        normals.append(np.fromfile(f, "f", 3 * count).reshape(-1, 3))
        indices = np.fromfile(f, "i", size).reshape(-1, 3)
        if not shade:
            triangles.append(indices + total)
        if linen:
            curtains.append(slice(total, total + count))
        total += count

p, n, faces = map(np.concatenate, (positions, normals, triangles))
scene = EmbreeScene()
mesh = TriangleMesh(scene, p, faces)
rng = np.random.default_rng(42)
print(len(p), "vertices", len(faces), "triangles", flush=True)


def dot(a, b):
    return (a * b).sum(axis=-1)


def rays(start, direction):
    shape = direction.shape
    return scene.run(np.broadcast_to(start, shape).reshape(-1, 3).copy(),
                     direction.reshape(-1, 3).astype('f')).reshape(shape[:2])


def blocks():
    for i in range(0, len(p), 2048):
        yield slice(i, i + 2048)


sun = np.array(settings['sunPosition'], dtype='f')
sun /= np.linalg.norm(sun)
lamp = np.array(settings['lampPosition'], dtype='f')
x, bottom, top, left, right = settings['gardenWindow']
a, c, sill, lintel, front = settings['streetWindow']
origin = p + .005 * n
daylight = np.zeros_like(p)
bulb = np.zeros(len(p), dtype='f')
direct = np.zeros_like(daylight)
for b in blocks():
    start, normal = origin[b, None], n[b, None]
    # Stratified samples across the entire aperture.
    uv = (np.indices((12, 12)).reshape(2, -1).T + rng.random((144, 2))) / 12
    window = np.zeros((144, 3), 'f')
    window[:] = [x - .3, bottom, left]
    window[:, 1:] += uv * [top - bottom, right - left]
    delta = window - start
    d2 = dot(delta, delta)
    vis = rays(start, delta) < 0
    weight = np.maximum(0, dot(normal, delta)) * -delta[:, :, 0] / d2**2
    sky = np.mean(weight * vis, axis=1) * (top-bottom) * (right-left) / np.pi
    window[:] = [a, sill, front + .31]
    window[:, :2] += uv * [c-a, lintel-sill]
    delta = window - start
    vis = rays(start, delta) < 0
    weight = np.maximum(0, dot(normal, delta)) * delta[:, :, 2] / dot(delta, delta)**2
    sky += np.mean(weight * vis, axis=1) * (c-a) * (lintel-sill) / np.pi
    daylight[b] = np.clip(sky[:, None],0,1) * [2.2, 2.56, 3.3]
    lit = rays(start, np.broadcast_to(sun, start.shape)) < 0
    direct[b] = np.maximum(0, dot(normal, sun)) * lit * [3.65, 2.2, 1.24]
    delta = lamp + rng.uniform(-.11, .11, (24, 3)) - start
    hits = scene.run(np.broadcast_to(start, delta.shape).reshape(-1, 3).copy(),
                     delta.reshape(-1, 3).astype('f'), output=1)
    visible = hits['tfar'].reshape(-1, 24) > .99
    bulb[b] = (1.22 * np.maximum(0, dot(normal, delta)) * visible /
               (.24 + dot(delta, delta))**1.5).mean(axis=1)

# Gather diffuse return and local occlusion with cosine-weighted rays.
print("Indirect light", flush=True)
albedo = np.concatenate(colors)
outgoing = np.c_[direct + daylight, bulb]
reflectance = np.c_[albedo, albedo.mean(axis=1)]
RAYS = 192
for bounce in range(4):
    incoming = (outgoing * reflectance)[faces].mean(axis=1)
    result = np.zeros_like(outgoing)
    for b in blocks():
        normal = n[b, None]
        v = rng.normal(size=(len(normal), RAYS, 3)).astype('f')
        v /= np.linalg.norm(v, axis=2, keepdims=True)
        v += normal * 1.0001
        hits = scene.run(np.broadcast_to(origin[b, None], v.shape).reshape(-1, 3).copy(),
                         v.reshape(-1, 3), output=1)
        ids = hits['primID'].reshape(-1, RAYS)
        dist = hits['tfar'].reshape(ids.shape) * np.linalg.norm(v, axis=2)
        ao = np.minimum(1, dist * 1.7).mean(axis=1)
        indirect = (incoming[ids] * (ids >= 0)[:, :, None]).mean(axis=1)
        result[b] = indirect
        if bounce == 0:
            result[b, :3] += (ao[:, None] ** 1.75) * [.103, .107, .118]
    outgoing = result
    daylight += outgoing[:, :3]
    bulb += outgoing[:, 3]

for b in curtains:
    daylight[b] = .33
light = np.c_[daylight, bulb]
# Edge-aware smoothing suppresses sampling noise on broad, continuous surfaces.
i, j = faces.reshape(-1), np.roll(faces, 1, axis=1).reshape(-1)
weight = np.exp(-dot(p[i]-p[j], p[i]-p[j]) * 42) * np.maximum(0, dot(n[i], n[j]))**4
matrix = csr_matrix((weight, (i, j)), shape=(total, total))
matrix = matrix + matrix.T
matrix.setdiag(4)
row_sum = np.asarray(matrix.sum(axis=1))
for _ in range(3):
    light = (matrix @ light) / row_sum
# Square-root encoding keeps precision in dim corners.
np.rint(np.sqrt(np.clip(light / 4, 0, 1))*255).astype('u1').tofile('public/light' + (str(room) if room else '') + '.bin')
