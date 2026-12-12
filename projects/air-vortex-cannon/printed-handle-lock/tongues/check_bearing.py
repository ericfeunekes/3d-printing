"""Check seat gaps and first contact against the actual registered shell triangles."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import numpy as np


def surface_grid(triangles, upper, x, y, low_z=-5., high_z=.5):
    heights = np.full((len(x),len(y)), -np.inf if upper else np.inf)
    for tri in triangles:
        lo, hi = tri.min(axis=0), tri.max(axis=0)
        if lo[2] > high_z or hi[2] < low_z:
            continue
        i0, i1 = np.searchsorted(x, lo[0]), np.searchsorted(x, hi[0], side='right')
        j0, j1 = np.searchsorted(y, lo[1]), np.searchsorted(y, hi[1], side='right')
        if i1<=i0 or j1<=j0:
            continue
        a,b,c=tri
        ab,ac=b-a,c-a
        nx,ny,nz=np.cross(ab,ac)
        if abs(nz)<1e-9:
            continue
        px=x[i0:i1,None]-a[0]
        py=y[j0:j1]-a[1]
        u=(px*ac[1]-py*ac[0])/nz
        v=(ab[0]*py-ab[1]*px)/nz
        z=a[2]+u*ab[2]+v*ac[2]
        keep=(u>=-1e-8)&(v>=-1e-8)&(u+v<=1+1e-8)&(z>=low_z)&(z<=high_z)
        region = heights[i0:i1,j0:j1]
        update = np.maximum if upper else np.minimum
        region[keep]=update(region[keep],z[keep])
    return heights


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project',type=Path)
    parser.add_argument('outputs',type=Path)
    parser.add_argument('relieved_rear',type=Path)
    args=parser.parse_args()
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'integration'))
    from mesh_io import scene_solids, mesh_of, from_stl
    _, shells, frames=scene_solids(args.project)
    shells['c-shell-7']=from_stl(args.relieved_rear)
    spacing=.10
    x=np.arange(-14.95,15.,spacing)
    y=np.arange(-10.95,11.,spacing)
    xx,yy=np.meshgrid(x,y,indexing='ij')
    # Rounded outlines exactly match the design's flange and collar-opening sketches.
    def within_roundbox(a,b,r):
        dx=np.maximum(np.abs(xx)-(a-r),0)
        dy=np.maximum(np.abs(yy)-(b-r),0)
        return dx**2+dy**2<r*r
    mask=within_roundbox(15,11,4)&~within_roundbox(7.8,3.9,3.5)
    results=[]
    for site, number in [('bottom-front',6),('bottom-middle',8),('bottom-rear',7)]:
        frame=frames[site]
        shell=shells[f'c-shell-{number}'].transform(np.linalg.inv(frame)[:3,:])
        file=args.outputs/f'{site}-tongue-local.stl'
        tongue=from_stl(file)
        shell_m, tongue_m=mesh_of(shell), mesh_of(tongue)
        inner=surface_grid(shell_m.triangles,False,x,y)
        upper=surface_grid(tongue_m.triangles,True,x,y)
        gap=inner-upper
        assert np.all(np.isfinite(gap[mask]))
        overlap = tongue ^ shell
        def data_side(selection):
            v=gap[selection]
            return {'projected_area_mm2':selection.sum()*spacing**2,'quantile_gap_mm':np.quantile(v,[0,.05,.5,.95,1]).tolist(),
                    'area_within_point_one_mm_of_first_contact_mm2':(v<=gap[mask].min()+.1).sum()*spacing**2}
        lo, hi = -.6, .8
        for _ in range(22):
            mid=(lo+hi)/2
            if (tongue.translate([0,0,mid]) ^ shell).volume()>1e-7: hi=mid
            else: lo=mid
        r={'station':site, 'file_sha256':hashlib.sha256(file.read_bytes()).hexdigest(),
           'at_rest_overlap_mm3':overlap.volume(), 'at_rest_minimum_gap_mm':tongue.min_gap(shell,2),
           'normal_travel_to_intersection_mm':[lo,hi],
           'overlap_local_bounds':list(overlap.bounding_box()) if not overlap.is_empty() else None,
           'grid_pitch_mm':spacing, 'all':data_side(mask), 'front_half':data_side(mask&(xx<0)),
           'rear_half':data_side(mask&(xx>0))}
        assert r['at_rest_overlap_mm3'] < 1e-7 and r['at_rest_minimum_gap_mm'] > .15
        assert .15 < lo < hi < .17
        assert gap[mask].max() < .27 and gap[mask].min() > .15
        if site == 'bottom-rear':
            assert np.max(np.abs(gap[mask & (xx<0)]-.20)) < .001
            r['relieved_shell_sha256'] = hashlib.sha256(args.relieved_rear.read_bytes()).hexdigest()
        results.append(r)
        print(json.dumps(r,indent=1),flush=True)
    (args.outputs/'bearing-checks.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':
    main()
