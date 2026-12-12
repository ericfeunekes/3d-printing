"""Measure the closest latch surface to the earlier ellipsoidal gripping-hand proxy."""
import argparse
import json
from pathlib import Path
import numpy as np
import trimesh as tm
from mesh_io import scene_solids

def main(project, study):
    _,_,frames=scene_solids(project)
    center=np.array([0.,-155.,110.4]); radii=np.array([32.5,45.,32.5])
    results={}
    for site,frame in frames.items():
        parts=study/'parts/exports'
        items={'short guide':(parts/'guide_negative.stl',0),
               'long guide':(parts/'guide_positive.stl',0),
               'closed slider':(parts/'slider_relaxed.stl',0),
               'open slider':(parts/'slider_relaxed.stl',16),
               'tongue':(study/'tongues'/f'{site}-tongue-local.stl',0)}
        rows={}
        for name,(path,shift) in items.items():
            mesh=tm.load_mesh(path)
            mesh.apply_translation((0,shift,0));mesh.apply_transform(frame)
            tri=(mesh.triangles-center)/radii
            points=tm.triangles.closest_point(tri,np.zeros((len(tri),3)))
            i=np.argmin(np.linalg.norm(points,axis=1))
            value=float(np.linalg.norm(points[i]))
            rows[name]={'normalized_radius':value,'clearance_lower_bound_mm':max(0.,(value-1)*min(radii)),
                        'closest_world_point_mm':list(center+points[i]*radii)}
        results[site]=rows
    print({site:{key:round(v['normalized_radius'],3) for key,v in rows.items()} for site,rows in results.items()})
    (study/'integration/exports/grip-check.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('project',type=Path);p.add_argument('study',type=Path);a=p.parse_args();main(a.project,a.study)
