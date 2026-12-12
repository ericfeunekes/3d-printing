"""Measure rigid, coaxial insertion from behind. Usage: python3 check_seams.py CAD_PROJECT_ROOT"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import struct


def radial_profile(mesh, angle, dz):
    """Intersect binary STL triangles with a radial half-plane. Return (world Z, radius) edges."""
    theta = math.radians(angle)
    ux, uy = math.cos(theta), math.sin(theta)
    segments = []
    for facet in struct.iter_unpack('<12fH', mesh[84:]):
        points = (facet[3:6], facet[6:9], facet[9:12])
        cuts = []
        for p, q in zip(points, points[1:] + points[:1]):
            hp, hq = p[1]*ux-p[0]*uy, q[1]*ux-q[0]*uy
            if (hp > 0) == (hq > 0):
                continue
            f = hp / (hp - hq)
            x, y, z = [p[i] + f*(q[i]-p[i]) for i in range(3)]
            radius = x*ux + y*uy
            if radius > 0:
                cuts.append((z + dz, radius))
        if len(cuts) == 2 and abs(cuts[0][0] - cuts[1][0]) > 1e-9:
            segments.append(sorted(cuts))
    return segments


def radii(profile, z):
    hits = sorted(r + (s-r)*(z-a)/(b-a) for (a, r), (b, s) in profile if a <= z < b)
    if len(hits) % 2:
        raise ValueError(f"Open section at {z}")
    return hits


def measure(fixed, moving, angle):
    start = min(p[0] for e in moving for p in e)
    stop = max(p[0] for e in fixed for p in e)
    step = 0.01
    zs = [start + i*step + .0001 for i in range(math.ceil((stop-start)/step))]
    left, right = [[radii(profile, z) for z in zs] for profile in (fixed, moving)]
    overlaps = []
    nominal_gap = min(b[0]-a[-1] for a, b in zip(left, right) if a and b)
    for travel in range(len(zs)):
        for i in range(travel, len(zs)):
            a, b = left[i], right[i-travel]
            for lo, hi in zip(a[::2], a[1::2]):
                for low, high in zip(b[::2], b[1::2]):
                    shared = min(hi, high) - max(lo, low)
                    if shared > 0:
                        overlaps.append((shared, travel*step, zs[i]))
    height, travel, z = max(overlaps)
    print(f"  {angle:3} deg | seated radial gap {nominal_gap:.3f} | peak shared {height:.3f} at +{travel:.2f}, Z {z:.2f}"
          f" | offsets with overlap +{min(o[1] for o in overlaps):.2f} to +{max(o[1] for o in overlaps):.2f}")
    if angle == 30:
        # Each earlier socket slice can coincide with this lip slice at nonnegative travel.
        # Keeping the smallest preceding socket bore gives the largest radius mismatch.
        least_bore = (math.inf, None)
        worst = (-math.inf,)
        for i in range(math.ceil((stop-start)/.001)):
            z = start + i*.001 + .00001
            a, b = radii(fixed, z), radii(moving, z)
            if b and b[0] < least_bore[0]:
                least_bore = (b[0], z)
            if a and least_bore[1] is not None:
                worst = max(worst, (a[-1]-least_bore[0], z-least_bore[1], z, a[-1], least_bore[0]))
        print("    peak lip outer radius minus socket inner radius %.3f at +%.3f, Z %.3f (%.3f minus %.3f)" % worst)
        print(f"    axial mesh extents cease to overlap at +{stop-start:.3f}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    root = parser.parse_args().root
    fit = root/'handle-and-assembly-fit-study/registration'
    poses = json.loads((fit/'registered.json').read_text())['world_mm_delta_matrices']
    files = [root/'design-c/joints/reinforced-shells/lower-only-shell-6-assembled.stl',
             fit/'socket-relief-middle.stl', fit/'socket-relief-rear.stl']
    meshes = []
    print('November registered poses, world mm. SHA256 and axial placement:')
    for path, name in zip(files, ('c-shell-6', 'c-shell-8', 'c-shell-7')):
        mesh = path.read_bytes()
        dz = poses[name][2][3]
        print(path.relative_to(root), hashlib.sha256(mesh).hexdigest(), f'dZ={dz:+.3f}')
        meshes.append((mesh, dz))
    print('Positive travel moves the entering shell rearward from its seated pose. Angles from +X toward +Y.')
    print('Shared material and overlap interval sampled on 0.01 mm grids in Z and travel. Radius mismatch at 30 deg on 0.001 mm grids.')
    for i, name in enumerate(('front fixed, middle moving', 'middle fixed, rear moving')):
        print(name)
        for angle in (1, 30, 56, 137, 216, 309):
            measure(*(radial_profile(m, angle, dz) for m, dz in meshes[i:i+2]), angle)


if __name__ == '__main__':
    main()
