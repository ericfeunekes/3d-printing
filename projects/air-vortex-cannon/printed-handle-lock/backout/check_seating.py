"""Exhibit collisions/clear poses when a bar closes across a raised handle."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from check_backout import load, volume


def run(parts, tongues, output):
    relaxed = load(parts/'slider_relaxed.stl')
    guides = load(parts/'guide_positive.stl') + load(parts/'guide_negative.stl')
    result = {}
    pad = np.array([0.,0.,13.75])
    for pitch, rise in [(0.,0.), (0.,.19), (-.45,.29)]:
        rot = Rotation.from_euler('x', pitch, degrees=True).as_matrix()
        translation = pad + [0.,0.,rise] - rot @ pad
        bar = relaxed.transform(np.column_stack([rot, translation]))
        tests = {}
        for path in sorted(tongues.glob('*-tongue-local.stl')):
            tongue = load(path)
            lower, upper = 5.5, 7.
            for _ in range(32):
                mid = (lower+upper)/2
                if volume(bar.translate([0,0,mid]),tongue)>1.e-8:
                    lower=mid
                else:
                    upper=mid
            tests[path.stem]={'final_contact_normal_offset_mm':upper,'overlap_at_6p13_mm3':volume(bar.translate([0,0,6.13]),tongue)}
        result[f'pitch {pitch} degrees, rise {rise} mm']={'pivot':pad.tolist(),'slide_to_guide_overlap_mm3':volume(bar,guides),'stations':tests}
    output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('parts',type=Path);p.add_argument('tongues',type=Path);p.add_argument('output',type=Path);a=p.parse_args();run(a.parts,a.tongues,a.output)
