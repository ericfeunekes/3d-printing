"""World millimetres for the registered study, station-local millimetres for latch parts."""
import json
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh as tm


def solid(mesh):
    vertices, indices = np.unique(mesh.vertices, axis=0, return_inverse=True)
    shape = mf.Manifold(mf.Mesh64(np.ascontiguousarray(vertices), np.ascontiguousarray(indices[mesh.faces], dtype=np.uint64)))
    if shape.status() != mf.Error.NoError or shape.is_empty():
        raise ValueError(f"Invalid manifold: {shape.status()}")
    return shape


def from_stl(path):
    return solid(tm.load_mesh(path))


def mesh_of(shape):
    data = shape.to_mesh64()
    return tm.Trimesh(np.asarray(data.vert_properties)[:, :3], np.asarray(data.tri_verts), process=False)


def save_closed(shape, path):
    if shape.status() != mf.Error.NoError or len(shape.decompose()) != 1:
        raise ValueError(f"Expected one solid for {path.name}")
    mesh_of(shape).export(path)
    # Round-trip STL single-precision coordinates, including any coincident vertices.
    saved = from_stl(path)
    if len(saved.decompose()) != 1 or abs(saved.volume() - shape.volume()) > shape.volume() * 0.0001:
        raise ValueError(f"Disconnected or changed after exporting {path.name}")
    return saved


def scene_solids(project):
    root = project / 'handle-and-assembly-fit-study'
    scene = tm.load_scene(root / 'combined-fit-study.glb')
    solids = {}
    for name in scene.graph.nodes_geometry:
        if name.startswith(('film-', 'band-')):
            continue
        transform, item = scene.graph[name]
        mesh = scene.geometry[item].copy()
        mesh.apply_transform(transform)
        mesh.apply_scale(1000)
        solids[name] = solid(mesh)
    joints = json.loads((project / 'design-c/joints/lower-assembly.json').read_text())['joints']
    registration = json.loads((root / 'registration/registered.json').read_text())['world_mm_delta_matrices']
    frames = {j['id']: np.array(registration[j['id']+'--conforming-keyed-adapter']) @ np.array(j['adapter_local_to_assembly']) for j in joints}
    return scene, solids, frames


def box_between(low, high):
    return mf.Manifold.cube(np.subtract(high, low)).translate(low)
