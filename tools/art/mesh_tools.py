"""Small geometry helpers shared by the two character scripts."""
import numpy as np
from scipy import sparse
from scipy.spatial import cKDTree


def subdivide(faces, count, uv):
    """One round of Catmull-Clark on quads.

    Returns a sparse matrix that turns any per-vertex data into data for the new vertices, the new quads and their UVs.
    """
    n = len(faces)
    edges = np.sort(np.stack([faces, np.roll(faces, -1, 1)], -1).reshape(-1, 2), 1)
    unique, index = np.unique(edges, axis=0, return_inverse=True)
    index = index.reshape(n, 4)
    m = len(unique)
    ones = np.ones(n * 4)
    corner = sparse.csr_matrix((ones, (np.repeat(np.arange(n), 4), faces.ravel())), (n, count))
    face_point = corner * .25
    edge_vertex = sparse.csr_matrix((np.ones(m * 2), (np.repeat(np.arange(m), 2), unique.ravel())), (m, count))
    edge_face = sparse.csr_matrix((ones, (index.ravel(), np.repeat(np.arange(n), 4))), (m, n))
    uses = np.asarray(edge_face.sum(1)).ravel()
    border = uses == 1
    middle = edge_vertex * .5
    smooth = edge_vertex * .25 + edge_face @ face_point * .25
    keep = sparse.diags(border.astype(float))
    edge_point = keep @ middle + sparse.diags((~border).astype(float)) @ smooth

    valence = np.maximum(np.asarray(corner.sum(0)).ravel(), 1)
    around = sparse.diags(1 / valence) @ corner.T
    vertex_edge = edge_vertex.T.tocsr()
    degree = np.maximum(np.asarray(vertex_edge.sum(1)).ravel(), 1)
    inner = (sparse.diags(1 / valence) @ around @ face_point + sparse.diags(2 / valence) @ sparse.diags(1 / degree) @ vertex_edge @ middle
             + sparse.diags((valence - 3) / valence))
    rim = np.zeros(count, bool)
    rim[unique[border].ravel()] = True
    border_edges = vertex_edge @ sparse.diags(border.astype(float))
    outer = sparse.diags(np.full(count, .5)) + border_edges @ middle * .25
    vertex_point = sparse.diags((~rim).astype(float)) @ inner + sparse.diags(rim.astype(float)) @ outer
    matrix = sparse.vstack([vertex_point, edge_point, face_point]).tocsr()

    e, c = count + index, np.arange(n)[:, None] + count + m
    quads, coords = [], []
    center = uv.mean(1)
    for i in range(4):
        j = (i - 1) % 4
        quads.append(np.concatenate([faces[:, i:i + 1], e[:, i:i + 1], c, e[:, j:j + 1]], 1))
        coords.append(np.stack([uv[:, i], (uv[:, i] + uv[:, (i + 1) % 4]) / 2, center, (uv[:, i] + uv[:, j]) / 2], 1))
    return matrix, np.concatenate(quads), np.concatenate(coords)


def triangles(quads, *per_corner):
    """Splits quads into triangles. Extra arrays hold one value per corner and are split the same way."""
    pick = np.array(((0, 1, 2), (0, 2, 3)))
    out = [np.concatenate([a[:, p] for p in pick]) for a in (quads, *per_corner)]
    good = (out[0][:, 0] != out[0][:, 1]) & (out[0][:, 1] != out[0][:, 2]) & (out[0][:, 0] != out[0][:, 2])
    return [a[good] for a in out]


def compact(faces, *per_vertex):
    """Drops the vertices no face uses."""
    used, new = np.unique(faces, return_inverse=True)
    return [new.reshape(faces.shape)] + [a[used] for a in per_vertex]


def normals(v, tri):
    n = np.cross(v[tri[:, 1]] - v[tri[:, 0]], v[tri[:, 2]] - v[tri[:, 0]])
    out = np.zeros_like(v, dtype=float)
    for k in range(3):
        np.add.at(out, tri[:, k], n)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


def neighbours(tri, count):
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    e = np.concatenate([e, e[:, ::-1]])
    a = sparse.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), (count, count))
    a.data[:] = 1
    return sparse.diags(1 / np.maximum(np.asarray(a.sum(1)).ravel(), 1)) @ a


def blur(values, tri, rounds, amount=.5):
    """Averages per-vertex data with the neighbours."""
    a = neighbours(tri, len(values))
    for _ in range(rounds):
        values = (1 - amount) * values + amount * (a @ values)
    return values


def borrow(points, source, values, k=8, power=2):
    """Takes per-vertex data from the nearest vertices of another mesh."""
    d, i = cKDTree(source).query(points, k)
    w = 1 / np.maximum(d, 1e-5) ** power
    w /= w.sum(1, keepdims=True)
    return np.einsum("ij,ij...->i...", w, values[i])


def limit(weights, count=4):
    """Unity uses four bones per vertex."""
    top = np.argsort(-weights, 1)[:, :count]
    keep = np.zeros_like(weights)
    np.put_along_axis(keep, top, np.take_along_axis(weights, top, 1), 1)
    return keep / np.maximum(keep.sum(1, keepdims=True), 1e-12)


def scatter(v, tri, density, rng):
    """Random points on a surface. "density" is points per square metre for every vertex. Returns (triangle, barycentric)."""
    a, b, c = (v[tri[:, k]] for k in range(3))
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    want = area * density[tri].mean(1)
    total = rng.poisson(want.sum())
    t = rng.choice(len(tri), total, p=want / want.sum())
    r, s = np.sqrt(rng.random(total)), rng.random(total)
    return t, np.stack([1 - r, r * (1 - s), r * s], 1)


def rotation(axis, degrees):
    axis = np.asarray(axis, float) / np.linalg.norm(axis)
    a = np.radians(degrees)
    k = np.array(((0, -axis[2], axis[1]), (axis[2], 0, -axis[0]), (-axis[1], axis[0], 0)))
    return np.eye(3) + np.sin(a) * k + (1 - np.cos(a)) * k @ k


def ribbons(paths, widths, side):
    """Flat strips along the paths, (count, steps, 3). Where the last width is 0 they end in a point.

    Returns vertices, triangles, UVs per corner (across, along), and which path each vertex belongs to."""
    n, k = paths.shape[:2]
    a = paths[:, :, None] + side[:, :, None] * widths[:, :, None, None] * np.array((-.5, .5))[None, None, :, None]
    v = a.reshape(-1, 3)
    i = (np.arange(n)[:, None] * k + np.arange(k - 1)[None]).ravel() * 2
    tri = np.stack([np.stack([i, i + 1, i + 3], 1), np.stack([i, i + 3, i + 2], 1)], 1).reshape(-1, 3)
    t = np.tile(np.repeat(np.linspace(0, 1, k), 2), n)
    coord = np.stack([np.tile((0., 1.), n * k), t], 1)
    if (widths[:, -1] == 0).all():
        tip = (tri // 2 % k == k - 1).sum(1) == 2   # second triangle of the last step has no area
        tri = tri[~tip]
    tri, v, coord, owner = compact(tri, v, coord, np.repeat(np.arange(n), 2 * k))
    return v, tri, coord[tri], owner


def tidy(d):
    return d / np.maximum(np.linalg.norm(d, axis=-1, keepdims=True), 1e-9)
