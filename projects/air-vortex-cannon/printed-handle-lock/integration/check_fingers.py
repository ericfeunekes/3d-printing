"""Test an illustrative two-fingertip grip from the outboard side of the thumb pad."""
from pathlib import Path
import argparse
import json
import numpy as np
import manifold3d as mf
from mesh_io import scene_solids,from_stl

def main(project,study):
    _,old,frames=scene_solids(project)
    out=study/'integration/exports'
    shells={'bottom-front':old['c-shell-6'],'bottom-middle':old['c-shell-8'],'bottom-rear':from_stl(out/'rear-collar-relieved-world-mm.stl')}
    handle=from_stl(out/'handle-with-guides-world-mm.stl')
    slider=from_stl(study/'parts/exports/slider_relaxed.stl')
    depressed=from_stl(study/'parts/exports/slider_pressed.stl')
    # Inscribed ellipsoid at 64 angular segments. Contacts within mesh resolution.
    finger=mf.Manifold.sphere(1,64).scale((8.0,10.0,7.0))
    def contact_z(shape,cy,above,cx=0):
        def overlap(z):return (finger.translate((cx,cy,z))^shape).volume()>1e-8
        # Scan to locate first contact with the part from the appropriate side.
        zs=np.linspace(29,7,89) if above else np.linspace(-3,17,81)
        for i in range(1,len(zs)):
            if not overlap(zs[i]): continue
            outside,inside=zs[i-1],zs[i]
            for _ in range(17):
                mid=(outside+inside)/2
                if overlap(mid):inside=mid
                else:outside=mid
            return float(outside)
        return None
    result={}
    for cy in (24.5,30.,32.,33.,34.):
        a=contact_z(slider,cy,True);b=contact_z(depressed,cy,True);c=contact_z(slider,cy,False)
        if any(p is None for p in [a,b,c]):continue
        record={}
        for site,frame in frames.items():
            inv=np.linalg.inv(frame)[:3]
            obstacle=handle.transform(inv)+shells[site].transform(inv)
            # Approach of fingertip from outside along +Y to the pad, then follow
            # the prescribed depression. Convex hull is exact for each translation.
            lo=finger.translate((0,cy,b));hi=finger.translate((0,cy,a))
            lower=finger.translate((0,cy,c))
            sweeps=[mf.Manifold.batch_hull([hi,hi.translate((0,30,0))]),
                    mf.Manifold.batch_hull([hi,lo]),
                    mf.Manifold.batch_hull([lo,lo.translate((0,6,0))]),
                    mf.Manifold.batch_hull([lower,lower.translate((0,30,0))])]
            record[site]=[round((s^obstacle).volume(),5) for s in sweeps]
        result[str(cy)]=dict(top_locked_z=a,top_pressed_z=b,bottom_z=c,collision_volumes_by_site=record)
    # Try opposing fingertips, staggered at the open side of the guards.
    # Check mutual intersection as the pad reaches the depressed state.
    paired = {}
    for top_x,top_y,bottom_x,bottom_y in [(-1.7,34.0,2.3,32.0),(-1.7,34.5,2.3,32.0),(0.,34.,2.7,32.)]:
        z_open = contact_z(slider,top_y,True,top_x)
        z_down = contact_z(depressed,top_y,True,top_x)
        z_low = contact_z(slider,bottom_y,False,bottom_x)
        high = finger.translate((top_x,top_y,z_open)); down = finger.translate((top_x,top_y,z_down))
        low = finger.translate((bottom_x,bottom_y,z_low))
        approach = (0,30,0)
        top_moves = [mf.Manifold.batch_hull([high,high.translate(approach)]),
                     mf.Manifold.batch_hull([high,down]),
                     mf.Manifold.batch_hull([down,down.translate((0,6,0))])]
        bottom_move = mf.Manifold.batch_hull([low,low.translate(approach)])
        measures = {}
        for site,frame in frames.items():
            inv=np.linalg.inv(frame)[:3]
            fixed=handle.transform(inv)+shells[site].transform(inv)
            measures[site] = [round((move^fixed).volume(),6) for move in [*top_moves,bottom_move]]
        paired[str((top_x,top_y,bottom_x,bottom_y))] = {
            'fingertip_to_fingertip_max_overlap_mm3': (mf.Manifold.batch_hull([high,down])^low).volume(),
            'finger_to_fixed_volumes_mm3':measures}
    result['paired'] = paired
    (out/'finger-check.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('project',type=Path);p.add_argument('study',type=Path);a=p.parse_args()
    main(a.project,a.study)
