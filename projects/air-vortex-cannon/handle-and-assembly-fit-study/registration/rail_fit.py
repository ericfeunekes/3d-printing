"""Fixed-shell rail pose and seat-relief comparison, dimensions in mm."""
import argparse
import json
import math
from pathlib import Path
import numpy as np
from manifold3d import Manifold, Mesh, OpType

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STL = np.dtype([('normal', '<f4', 3), ('pts', '<f4', (3, 3)), ('attribute', '<u2')])
def solid(path):
    triangles = np.fromfile(path, dtype=STL, offset=84)['pts'].reshape(-1, 3)
    vertices, inverse = np.unique(triangles, axis=0, return_inverse=True)
    m = Manifold(Mesh(np.ascontiguousarray(vertices), np.ascontiguousarray(inverse.reshape(-1, 3), dtype=np.uint32)))
    assert m.status().name == 'NoError' and m.volume() > 0, (path, m.status())
    return m

def common(a, b):
    return a ^ b
def volume(a,b):
    m=common(a,b)
    assert m.status().name == 'NoError',m.status()
    return m.volume()
def block(lo, hi):
    return Manifold.cube(tuple(b-a for a,b in zip(lo,hi))).translate(lo)

def main():
    global ROOT
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    args=parser.parse_args()
    ROOT=args.root
    core=ROOT/'assembly-study'
    joints=ROOT/'design-c/joints'
    datums=json.loads((core/'core-assembly.json').read_text())['joints']
    shells={i:solid(joints/f'reinforced-shells/lower-only-shell-{i}-assembled.stl') for i in (6,8,7)}
    rails={i:solid(core/f'parts/assembled-{i:02d}.stl') for i in (3,4)}
    profiles={}
    result={'units':'millimetres and cubic millimetres', 'poses':{}, 'holes':{},'local_pockets':{}}
    for i,sign in [(3,1),(4,-1)]:
        label={3:'upper',4:'lower'}[i]
        rail=rails[i]
        # Windows are spatial acceleration for the search only. Recheck candidates on the entire three shells.
        seams={}
        for k,z in [(8,84.),(7,171.)]:
            region=block((-14,min(sign*85,sign*125),z-1),(14,max(sign*85,sign*125),z+5))
            seams[k]=(common(shells[k],region),common(rail,region))
        def limit(dz):
            def collides(dy):
                return any(volume(s,r.translate((0,sign*dy,dz)))>1e-9 for s,r in seams.values())
            if not collides(0):return 0.
            lo,hi=0.,2.5
            for _ in range(14):
                mid=(lo+hi)/2
                if collides(mid):lo=mid
                else:hi=mid
            return round(hi,5)
        profiles[label]={str(dz):limit(dz) for dz in (-.4,-.3,-.25,-.2,-.18,-.16,-.14,-.12,-.1,-.08,-.06,-.04,-.02,0,.1,.2)}
        print(label,profiles[label],flush=True)
        # Candidate choices for comparison; unmodified nominal, modest frontward shift/outward lift, then pure lift.
        examples=([(0,0),(-.14,0),(-.18,0),(-.20,0),(-.22,0),(-.25,0),(-.2,.2),(-.25,.2),(0,2.2)] if i==3 else
                  [(0,0),(-.04,0),(-.08,0),(-.10,0),(-.12,0),(-.15,0),(-.10,.07),(-.15,.07),(0,2.2)])
        for dz,dy in examples:
            vec=(0,sign*dy,dz);moved=rail.translate(vec)
            pose=f'{label}: dz {dz}, outward dy {dy}'
            result['poses'][pose]={str(k):{'volume':volume(s,moved),'gap':s.min_gap(moved,.5)} for k,s in shells.items()}
            holes={}
            for d in (d for d in datums if d['rail_object']==i):
                n=np.array(d['outward_axis']);u=np.array(d['axial_tangent'])
                delta_u=np.dot(u,vec);delta_n=np.dot(n,vec)
                row={'rail_tangent_shift':delta_u,'rail_normal_shift':delta_n,
                     'rail_minus_shell_slot_tangent_center':d['axial_tangent_mismatch_mm']+delta_u}
                if i==3:
                    pin=solid(core/f'parts/assembled-{d["pin_object"]:02d}.stl')
                    row['existing_pin_overlap_mm3']=volume(moved,pin)
                    # Upper shell pin shank width along barrel = 15.3. Thickness across barrel = 7.3.
                    row['shank_axial_clearance_min_at_fixed_pin']=.35-abs(d['axial_tangent_mismatch_mm']/2+delta_u)
                    row['max_barb_projection_min_at_fixed_pin']=.65-abs(d['axial_tangent_mismatch_mm']/2+delta_u)
                else:
                    for p in (joints/'assembled').glob(f'{d["id"]}--*.stl'):
                        if 'continuous-collar' in p.name:continue
                        other=solid(p)
                        row[p.name.split('--')[1][:-4]]={'volume':volume(moved,other),'gap':moved.min_gap(other,2)}
                holes[d['id']]=row
            result['holes'][pose]=holes
            print(pose,result['poses'][pose],flush=True)
        # For baseline: bounds of the exact intersection, including its location along Z.
        for k,s in shells.items():
            cc=common(s,rail)
            if cc.volume()>1e-9:
                result['local_pockets'][f'{label}_against_shell_{k}']={'volume':cc.volume(),'contact_bounds':cc.bounding_box()}
    result['seam_required_outward_y_vs_axial_z']=profiles
    (HERE/'rail-poses.json').write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
