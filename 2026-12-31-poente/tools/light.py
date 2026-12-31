"""Bake skylight, reflected sunlight and lamp visibility into four bytes per vertex."""
import json
from pathlib import Path

import numpy as np
from embreex.mesh_construction import TriangleMesh
from embreex.rtcore_scene import EmbreeScene

settings = json.loads(Path(".bake/lights.json").read_text())
positions, normals, triangles, curtains = [], [], [], []
total = 0
with open(".bake/scene", "rb") as f:
    while (header := np.fromfile(f, "u4", 4)).size:
        count, size, shade, linen = map(int, header)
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
    for i in range(0, len(p), 4096):
        yield slice(i, i + 4096)


sun = np.array(settings['sunPosition'], dtype='f')
sun /= np.linalg.norm(sun)
lamp = np.array(settings['lampPosition'], dtype='f')
x, bottom, top, left, right = settings['windowBounds']
origin = p + .005 * n
daylight = np.zeros_like(p)
bulb = np.zeros(len(p), dtype='f')
direct = np.zeros_like(daylight)
for b in blocks():
    start, normal = origin[b, None], n[b, None]
    # Stratified samples across the entire aperture.
    uv = (np.indices((8, 8)).reshape(2, -1).T + rng.random((64, 2))) / 8
    window = np.zeros((64, 3), 'f')
    window[:] = [x - .3, bottom, left]
    window[:, 1:] += uv * [top - bottom, right - left]
    delta = window - start
    d2 = dot(delta, delta)
    vis = rays(start, delta) < 0
    weight = np.maximum(0, dot(normal, delta)) * -delta[:, :, 0] / d2**2
    sky = np.mean(weight * vis, axis=1) * (top-bottom) * (right-left) / np.pi
    daylight[b] = np.minimum(1, sky[:, None]) * [2.05, 2.42, 3.15]
    lit = rays(start, np.broadcast_to(sun, start.shape)) < 0
    direct[b] = np.maximum(0, dot(normal, sun)) * lit * [3.65, 2.2, 1.24]
    delta = lamp + rng.uniform(-.11, .11, (12, 3)) - start
    hits = scene.run(np.broadcast_to(start, delta.shape).reshape(-1, 3).copy(),
                     delta.reshape(-1, 3).astype('f'), output=1)
    visible = hits['tfar'].reshape(-1, 12) > .99
    bulb[b] = (1.22 * np.maximum(0, dot(normal, delta)) * visible /
               (.24 + dot(delta, delta))**1.5).mean(axis=1)

# Gather diffuse return and local occlusion with cosine-weighted rays.
print("Indirect light", flush=True)
outgoing = ((direct + daylight) * [.46, .365, .27])[faces].mean(axis=1)
ambient = np.zeros_like(daylight)
for b in blocks():
    normal = n[b, None]
    v = rng.normal(size=(len(normal), 72, 3)).astype('f')
    v /= np.linalg.norm(v, axis=2, keepdims=True)
    v += normal
    hits = scene.run(np.broadcast_to(origin[b, None], v.shape).reshape(-1, 3).copy(),
                     v.reshape(-1, 3), output=1)
    ids = hits['primID'].reshape(-1, 72)
    dist = hits['tfar'].reshape(ids.shape) * np.linalg.norm(v, axis=2)
    ao = np.minimum(1, dist * 1.7).mean(axis=1)
    indirect = (outgoing[ids] * (ids >= 0)[:, :, None]).mean(axis=1)
    ambient[b] = indirect + (ao[:, None] ** 1.55) * [.225, .206, .187]

for b in curtains:
    daylight[b] = .33
light = np.c_[daylight + ambient, bulb]
# Edge-aware smoothing suppresses sampling noise on broad, continuous surfaces.
from scipy.sparse import csr_matrix

i, j = faces.reshape(-1), np.roll(faces, 1, axis=1).reshape(-1)
weight = np.exp(-dot(p[i]-p[j], p[i]-p[j]) * 42) * np.maximum(0, dot(n[i], n[j]))**4
matrix = csr_matrix((weight, (i, j)), shape=(total, total))
matrix = matrix + matrix.T
matrix.setdiag(4)
row_sum = np.asarray(matrix.sum(axis=1))
for _ in range(5):
    light = (matrix @ light) / row_sum
# Square-root encoding keeps precision in dim corners.
np.rint(np.sqrt(np.clip(light / 4, 0, 1))*255).astype('u1').tofile('public/light.bin')
