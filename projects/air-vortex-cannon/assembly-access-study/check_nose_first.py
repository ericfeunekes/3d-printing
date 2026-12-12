"""Bound complete nose-first axial sweeps of the registered shell meshes. Requires NumPy."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from check_seams import radial_profile, radii


def radial_bounds(mesh, dz, width, count):
    """Enclose all triangle surfaces in each Z slab by conservative radii at all azimuths."""
    facets = np.frombuffer(mesh, offset=84, dtype=[('normal','<3f4'), ('points','<9f4'), ('attr','<u2')])
    triangles = facets['points'].astype(float).reshape(-1, 3, 3)
    triangles[:, :, 2] += dz
    inside = np.full(count, np.inf)
    outside = np.full(count, -np.inf)
    for start in range(0, len(triangles), 256):
        t = triangles[start:start+256]
        # Each point's radius is >= projection onto this unit radial vector.
        direction = t[:, :, :2].mean(axis=1)
        length = np.linalg.norm(direction, axis=1)
        direction /= np.maximum(length[:, None], 1.e-15)
        def record(bins, xy, directions):
            lower = np.einsum('ij,ij->i', xy, directions)
            np.minimum.at(inside, bins, lower)
            np.maximum.at(outside, bins, np.linalg.norm(xy, axis=1))
        for i in range(3):
            a, b = t[:, i], t[:, (i+1) % 3]
            az = np.floor(a[:, 2]/width).astype(int)
            bz = np.floor(b[:, 2]/width).astype(int)
            record(az, a[:, :2], direction)
            # Clipping vertices are the mesh vertices plus edge/slab-boundary crossings.
            # Projection extrema and maximum radius occur at these polygon vertices.
            lo = np.minimum(az, bz)
            n = abs(az-bz)
            idx = np.repeat(np.arange(len(a)), n)
            bins = np.repeat(lo+1, n) + np.arange(len(idx)) - np.repeat(np.cumsum(n)-n, n)
            A, B = a[idx], b[idx]
            f = (width*bins-A[:, 2])/(B[:, 2]-A[:, 2])
            xy = A[:, :2]+f[:, None]*(B[:, :2]-A[:, :2])
            for slab in (bins-1, bins):
                record(slab, xy, direction[idx])
    return inside, outside


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root', type=Path)
    root = parser.parse_args().root
    fit = root/'handle-and-assembly-fit-study/registration'
    files = [root/'design-c/joints/reinforced-shells/lower-only-shell-6-assembled.stl',
             fit/'socket-relief-middle.stl',fit/'socket-relief-rear.stl']
    poses = json.loads((fit/'registered.json').read_text())['world_mm_delta_matrices']
    width = .025
    meshes, bounds = [], []
    for f, key in zip(files, ('c-shell-6','c-shell-8','c-shell-7')):
        mesh = f.read_bytes()
        pose = np.array(poses[key])
        assert np.allclose(pose[:3,:3],np.eye(3)) and np.allclose(pose[:2,3],0)
        dz = pose[2,3]
        print(f.relative_to(root), hashlib.sha256(mesh).hexdigest(), 'dZ', dz)
        meshes.append((mesh,dz))
        bounds.append(radial_bounds(mesh,dz,width,11000))
    print('No loose hardware or rails. Smaller shell starts behind, approaches final pose along -Z.')
    print('Continuous radial bound across all translations and angles, Z slab width',width,'mm.')
    for i,j in [(0,1),(1,2),(0,2)]:
        # Any moving point that could share Z with a larger-shell point starts at its
        # seated Z or farther forward. Include its slab plus every preceding slab.
        clearance = bounds[j][0] - np.maximum.accumulate(bounds[i][1])
        k = np.argmin(clearance)
        print(f'{"front middle rear".split()[i]} inside {"front middle rear".split()[j]}: '
              f'outer-shell min radius minus swept inner-shell max radius >= {clearance[k]:.4f} mm; '
              f'limiting receiver world Z slab {k*width:.3f}..{(k+1)*width:.3f}')
    print('Negative bound alone is inconclusive. Verify intersection on the bottom ray (270 degrees).')
    moving, fixed = [radial_profile(mesh,270,dz) for mesh,dz in meshes[1:]]
    for travel, z in [(2.,175.70001),(5.,178.44001),(10.,183.44001)]:
        a, b = radii(moving,z-travel), radii(fixed,z)
        assert len(a)==len(b)==2
        overlap=min(a[1],b[1])-max(a[0],b[0])
        assert overlap>0
        print(f'middle +{travel:.1f} mm behind seated pose, world Z {z:.5f}: middle radial material '
              f'[{a[0]:.4f}, {a[1]:.4f}], rear [{b[0]:.4f}, {b[1]:.4f}], shared {overlap:.4f} mm')


if __name__ == '__main__':
    main()
