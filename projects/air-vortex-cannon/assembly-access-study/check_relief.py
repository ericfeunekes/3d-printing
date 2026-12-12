"""Bound a candidate cylindrical relief at the leading edge of the rear lower collar.

The cut begins behind the stepped socket. All dimensions are mm. The cut uses a
regular 256-sided prism inscribed in a cylinder of radius 115.1. The clearance
bound includes the prism's minimum radius between vertices.
"""
import argparse
from pathlib import Path
import numpy as np
from check_nose_first import radial_bounds
from check_seams import radial_profile, radii


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    root = parser.parse_args().project
    registration = root / 'handle-and-assembly-fit-study/registration'
    width, count = 0.025, 11000
    middle = (registration / 'socket-relief-middle.stl').read_bytes()
    rear = (registration / 'socket-relief-rear.stl').read_bytes()
    stock = (root / 'assembly-study/parts/assembled-07.stl').read_bytes()
    _, outer = radial_bounds(middle, 0., width, count)
    inner, _ = radial_bounds(rear, -.12, width, count)
    original, _ = radial_bounds(stock, -.12, width, count)
    # Slab lower edges are in world coordinates. Snap the cut to a slab boundary.
    cut_z = 175.0
    active = np.arange(count) >= round(cut_z / width)
    cut_radius = 115.1
    min_radius = cut_radius*np.cos(np.pi/256)
    # Include the material face at the cut start in the previous, uncut slab.
    assert np.min(original[active]) > cut_radius
    after = inner.copy()
    after[active] = np.maximum(inner[active], min_radius)
    gap = after - np.maximum.accumulate(outer)
    print(f'Proposed bore from registered Z {cut_z:.1f} rearward, vertex radius {cut_radius:.1f}, apothem {min_radius:.4f}.')
    print(f'Original shell surfaces in active region all have radius >= {np.min(original[active]):.4f}.')
    print(f'Straight nose-first sweep radial lower bound after cut {np.min(gap):.4f} mm; limiting world Z {np.argmin(gap)*width:.3f}.')
    print(f'In the relieved axial region the bound is {np.min(gap[active]):.4f} mm.')
    assert np.min(gap)>0
    for name, mesh in [('original rear shell', stock), ('rear shell with lower collar',rear)]:
        profile = radial_profile(mesh,270,-.12)
        print(f'{name}, bottom radii at Z 175.70001: {radii(profile,175.70001)}')
    print('Scope: ideal Boolean subtraction. The key and upper hardware are fitted later. Washer seat, collar bearing and strength need reevaluation.')
if __name__=='__main__':
    main()
