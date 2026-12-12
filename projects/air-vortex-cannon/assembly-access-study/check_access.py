"""Reproduce tool and crossbar envelope checks for the registered handle study.

Run with FreeCAD's Python, NumPy and SciPy. Pass the air-vortex-cannon project
directory (defaults to the current directory). Dimensions and coordinates are mm.
"""

import argparse
import json
import struct
from itertools import product
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.spatial import ConvexHull


def load_scene(path):
    """Read the flat, single-primitive, indexed triangle meshes of the study GLB."""
    blob = path.read_bytes()
    json_length, = struct.unpack_from("<I", blob, 12)
    scene = json.loads(blob[20:20 + json_length])
    data = memoryview(blob)[28 + json_length:]

    def accessor(index):
        spec = scene["accessors"][index]
        view = scene["bufferViews"][spec["bufferView"]]
        dtype = np.dtype({5126: "<f4", 5125: "<u4", 5123: "<u2"}[spec["componentType"]])
        columns = {"VEC3": 3, "SCALAR": 1}[spec["type"]]
        return np.ndarray(
            (spec["count"], columns), dtype, buffer=data,
            offset=view.get("byteOffset", 0) + spec.get("byteOffset", 0),
            strides=(view.get("byteStride", columns * dtype.itemsize), dtype.itemsize),
        )

    obstacles = {}
    omitted = {"stock-5", "stock-9", "stock-10", "stock-17"}
    for node in scene["nodes"]:
        name = node["name"]
        if name.startswith(("film", "band")) or name in omitted:
            continue
        primitive, = scene["meshes"][node["mesh"]]["primitives"]
        transform = np.reshape(node["matrix"], (4, 4), order="F")
        vertices = accessor(primitive["attributes"]["POSITION"]) @ transform[:3, :3].T
        vertices = (vertices + transform[:3, 3]) * 1000
        triangles = vertices[accessor(primitive["indices"]).reshape(-1, 3)]
        obstacles[name] = triangles, triangles.min(axis=1), triangles.max(axis=1)
    return obstacles


def intersects_planes(polygon, planes):
    """Clip one triangle against the closed convex proxy. Boundary contact counts."""
    for plane in planes:
        distances = polygon @ plane[:3] + plane[3]
        inside = distances <= 1e-7
        if inside.all():
            continue
        if not inside.any():
            return False
        clipped = []
        for i in range(len(polygon)):
            j = (i + 1) % len(polygon)
            if inside[i]:
                clipped.append(polygon[i])
            if inside[i] != inside[j]:
                fraction = distances[i] / (distances[i] - distances[j])
                clipped.append(polygon[i] + fraction * (polygon[j] - polygon[i]))
        polygon = np.array(clipped)
    return True


def contacts(obstacles, points, ignore=()):
    planes = np.unique(np.round(ConvexHull(points).equations, 10), axis=0)
    low = points.min(axis=0) - 1e-7
    high = points.max(axis=0) + 1e-7
    result = []
    for name, (triangles, minima, maxima) in obstacles.items():
        if name in ignore:
            continue
        nearby = triangles[((maxima >= low) & (minima <= high)).all(axis=1)]
        if not len(nearby):
            continue
        distances = nearby @ planes[:, :3].T + planes[:, 3]
        possible = nearby[(distances.min(axis=1) <= 1e-7).all(axis=1)]
        if any(intersects_planes(triangle, planes) for triangle in possible):
            result.append(name)
    return result


def box(low, high):
    return np.array(list(product(*zip(low, high))))


def cylinder(z0, z1, radius):
    # Circumscribed 16-gon conservatively bounds the round envelope.
    angles = np.arange(16) * np.pi / 8
    radius /= np.cos(np.pi / 16)
    ring = np.column_stack([radius * np.cos(angles), radius * np.sin(angles)])
    return np.vstack([np.column_stack([ring, np.full(16, z)]) for z in (z0, z1)])


def sweep(points, start, end):
    # Hull of endpoint vertices is the entire rigid translation of a convex proxy.
    return np.vstack([points + start, points + end])


def registered_frame(joint, registration, part):
    frame = np.array(joint["adapter_local_to_assembly"])
    delta = np.array(registration[part])
    if not np.allclose(delta[:3, :3], np.eye(3)):
        raise ValueError(f"Expected translation-only registration for {part}")
    return frame[:3, :3], frame[:3, 3] + delta[:3, 3]


def names(parts):
    return ", ".join(sorted(parts)) or "clear"


def check_tools(joint, registration, obstacles):
    site = joint["id"]
    screw = site + "--shoulder-bolt-reference"
    nut = site + "--M4-nyloc-envelope-reference"
    basis, origin = registered_frame(joint, registration, screw)
    outward = basis[:, 2]
    head = origin + outward * joint["head_inner_face_local_z_mm"]
    nut_face = origin + outward * joint["nut_outer_face_local_z_mm"]
    standoff = -5 * outward
    rear_entry = np.array([0, 0, 300 - head[2]])
    for name, low, high in [
        ("key short leg", [-1.45, -1.45, -16], [1.45, 1.45, 2]),
        ("key long leg", [-1.45, -1.45, -16], [110.55, 1.45, -13.10]),
        ("key hand", [78, -41, -48], [170, 41, -6]),
        ("key forearm", [168, -35, -58], [355, 35, -8]),
    ]:
        points = box(low, high) @ basis.T + head
        entry = contacts(obstacles, sweep(points, rear_entry + standoff, standoff))
        target = {screw} if name == "key short leg" else set()
        engage = contacts(obstacles, sweep(points, standoff, 0), target)
        print(f"  {name}: entry {names(entry)} | engage {names(engage)}")

    # The fingertips reach the head before the nut is hand-started outside.
    # This trial checks the path for a hand, not the loose parts in its grasp.
    placement_offset = -35 * outward
    placement_entry = np.array([0, 0, 310 - head[2]])
    for name, low, high in [
        ("left fingertips", [-6, -14, -17], [45, -2, 0]),
        ("right fingertips", [-6, 2, -17], [45, 14, 0]),
        ("placement palm", [40, -41, -43], [132, 41, -1.5]),
        ("placement forearm", [129, -35, -56], [355, 35, -6]),
    ]:
        points = box(low, high) @ basis.T + head
        entry = contacts(obstacles, sweep(points, placement_entry + placement_offset, placement_offset))
        target = {screw} if name.endswith("tips") else set()
        engage = contacts(obstacles, sweep(points, placement_offset, 0), target)
        print(f"  {name}: entry {names(entry)} | placement {names(engage)}")

    for name, z0, z1, radius in [
        ("socket", -4, 30, 6), ("driver grip", 30, 120, 15), ("driver hand", 43, 120, 32),
    ]:
        points = cylinder(z0, z1, radius) @ basis.T + nut_face
        target = {screw, nut} if name == "socket" else set()
        route = contacts(obstacles, sweep(points, 100 * outward, 0), target)
        print(f"  {name}: axial approach {names(route)}")

    for name, local in [
        ("wrench ring", cylinder(-4.5, -0.5, 7)),
        ("wrench stem", box([-4.5, 6, -4.5], [4.5, 85, -0.5])),
        ("wrench hand", box([-20, 53, -16], [20, 118, 21])),
    ]:
        target = {screw, nut} if name == "wrench ring" else set()
        entry, turns = set(), set()
        for angle in range(-15, 16, 5):
            radians = np.deg2rad(angle)
            cs, sn = np.cos(radians), np.sin(radians)
            rotate = np.array([[cs, -sn, 0], [sn, cs, 0], [0, 0, 1]])
            points = local @ rotate.T @ basis.T + nut_face
            turns.update(contacts(obstacles, points, target))
            if abs(angle) == 15:
                lifted = 9 * outward
                entry.update(contacts(obstacles, sweep(points, lifted + 130 * basis[:, 1], lifted)))
                entry.update(contacts(obstacles, sweep(points, lifted, 0), target))
        print(f"  {name}: entry/reindex {names(entry)} | seven turn poses {names(turns)}")


def check_slider(joint, registration, obstacles):
    site = joint["id"]
    key = site + "--conforming-keyed-adapter"
    basis, origin = registered_frame(joint, registration, key)
    removed = {name for name in obstacles if name.startswith(site + "--") and name != key}
    for name, low, high in [
        ("tongue extension", [-6.6, -3.4, 10.899], [6.6, 3.4, 18.4]),
        ("crossbar travel", [-3.5, -11, 12], [3.5, 27, 15.5]),
        ("thumb tab travel", [-4, 9.5, 12], [4, 30, 16.5]),
        ("outside finger", [-8, 13, 11.5], [8, 47, 28.5]),
    ]:
        points = box(low, high) @ basis.T + origin
        ignored = removed | {key} if name == "tongue extension" else removed
        hits = contacts(obstacles, points, ignored)
        grip_center = np.array([0, -155, 110.4])
        grip_radii = np.array([32.5, 45, 32.5])

        def squared_radius(local):
            offset = (local @ basis.T + origin - grip_center) / grip_radii
            return offset @ offset

        result = minimize(squared_radius, (np.array(low) + high) / 2,
                          bounds=list(zip(low, high)), tol=1e-10)
        if not result.success:
            raise RuntimeError(result.message)
        print(f"  {name}: {names(hits)} | normalized grip radius {np.sqrt(result.fun):.3f}")
        if name == "tongue extension":
            # Moving the tongue toward the fixed handle is the relative handle approach.
            handle = {"stock-4": obstacles["stock-4"]}
            approach = contacts(handle, sweep(points, -100 * basis[:, 2], 0))
            print(f"  handle approach relative to 13.2 mm tongue: {names(approach)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", nargs="?", type=Path, default=Path.cwd())
    root = parser.parse_args().project
    study = root / "handle-and-assembly-fit-study"
    obstacles = load_scene(study / "combined-fit-study.glb")
    joints = json.loads((root / "design-c/joints/lower-assembly.json").read_text())["joints"]
    registration = json.loads((study / "registration/registered.json").read_text())["world_mm_delta_matrices"]
    print("CAD envelope checks, dimensions in mm; clear = no mesh surface hit.")
    print("Rear closure/film/bands omitted. Wera-sized L-key uses 2.9 mm square stock")
    print("envelopes with 112 mm long span and 18 mm short span, held in one orientation.")
    print("Screw/nut exempt within the socket and ring. Wrench turn sampled every 5 degrees.")
    print("Slider replaces station hardware. Grip radius < 1 enters assumed holding-hand ellipsoid.")
    for joint in joints:
        print(joint["id"])
        check_tools(joint, registration, obstacles)
        check_slider(joint, registration, obstacles)


if __name__ == "__main__":
    main()
