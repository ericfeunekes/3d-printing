"""Make the previously evaluated rear-collar relief and verify the exported shell."""
import argparse
import json
import sys
from pathlib import Path

import manifold3d as mf
import numpy as np
from mesh_io import scene_solids, save_closed


def build(project, output):
    sys.path.insert(0, str(project / 'assembly-access-study'))
    from check_nose_first import radial_bounds
    _, bodies, _ = scene_solids(project)
    rear = bodies['c-shell-7']
    cut = mf.Manifold.cylinder(100, 115.1, 115.1, 256).translate((0, 0, 175.0))
    updated = rear - cut
    exported = output / 'rear-collar-relieved-world-mm.stl'
    save_closed(updated, exported)
    middle = project / 'handle-and-assembly-fit-study/registration/socket-relief-middle.stl'
    width = .025
    _, outer = radial_bounds(middle.read_bytes(), 0., width, 11000)
    inner, _ = radial_bounds(exported.read_bytes(), 0., width, 11000)
    gap = inner - np.maximum.accumulate(outer)
    summary = dict(removed_mm3=rear.volume()-updated.volume(), complete_nose_first_clearance_bound_mm=float(np.min(gap)),
                   limiting_z_mm=width*int(np.argmin(gap)), units='registered world millimetres')
    assert summary['complete_nose_first_clearance_bound_mm'] > .18
    (output / 'rear-check.json').write_text(json.dumps(summary, indent=2)+'\n')
    print(summary, flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)
    build(args.project, args.output)
