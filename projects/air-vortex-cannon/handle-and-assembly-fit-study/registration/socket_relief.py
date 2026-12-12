"""Sweep nominal radial clearance by subtracting the expanded male lip from the female socket only."""
import argparse
import hashlib
import json
import math
import struct
from pathlib import Path
import numpy as np
from rail_fit import solid, volume, STL, HERE, ROOT as DEFAULT_ROOT

def export_stl(s,path):
    mesh=s.to_mesh();vs=np.array(mesh.vert_properties[:,:3],dtype=np.float32);tri=vs[mesh.tri_verts];flat=np.zeros(len(tri),dtype=STL)
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);length=np.linalg.norm(normal,axis=1); normal=normal/np.maximum(length,1e-20)[:,None]
    flat['normal']=normal;flat['pts']=tri
    with path.open('wb') as f:
        f.write(b'Nominal female lip relief candidate'.ljust(80,b'\0'));f.write(struct.pack('<I',len(tri)));f.write(flat.tobytes())

def expand(points,radial):
    p=np.array(points,copy=True);p[:,:2]*=(1+radial/np.linalg.norm(p[:,:2],axis=1))[:,None];return p

def sample_walls(old,new,z0,z1,samples=180,depth_steps=110):
    observed=[];outer_change=0;changes=0;all_min=[1e9,None]
    for iz in range(depth_steps):
        z=z0+.0001+(z1-z0-.0002)*iz/(depth_steps-1)
        for ia in range(samples):
            a=(ia+.171)/samples*2*math.pi;u,v=math.cos(a),math.sin(a);start=(80*u,80*v,z);end=(130*u,130*v,z)
            def radii(s):return [80+50*h.distance for h in s.ray_cast(start,end)]
            ro,rn=radii(old),radii(new)
            if len(ro)!=2 or len(rn)!=2:raise ValueError((iz,ia,ro,rn))
            diff=rn[0]-ro[0];outer_change=max(outer_change,abs(rn[1]-ro[1]));all_min=min(all_min,[rn[1]-rn[0],z])
            if diff>.00005:
                changes+=1;observed.append((rn[1]-rn[0],ro[1]-ro[0],diff,z,ia))
    return {'radial_min_at_cut_sample':min(observed),'radial_min_all_samples':all_min,'max_radial_cut':max(r[2] for r in observed),
            'max_external_surface_radial_change':outer_change,'total_rays':depth_steps*samples,'changed_rays':changes}

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=DEFAULT_ROOT);root=p.parse_args().root
    parts={i:solid(root/f'design-c/joints/reinforced-shells/lower-only-shell-{i}-assembled.stl').translate((0,0,-.12 if i==7 else 0)) for i in (6,8,7)}
    rows={};selected=.25; delivered={}
    for i,j,z,zmax,name in [(6,8,84.,87.66668,'middle'),(8,7,170.88,174.22074,'rear')]:
        male=parts[i];female=parts[j];key=f'{i}-{j}'
        # Clip cutter before radial expansion; its leading artificial cut plane is outside the female.
        cutter=male.trim_by_plane((0,0,1),z-2.)
        rows[key]=[]
        for radial in (.10,.15,.20,.25,.30):
            expanded=cutter.warp_batch(lambda p:expand(p,radial))
            changed=female-expanded
            assert changed.status().name=='NoError' and changed.genus()==female.genus() and len(changed.decompose())==1
            removed=female-changed
            entry={'target_radial_mm':radial,'removed_mm3':removed.volume(),'removed_bounds':removed.bounding_box(),
                   'intersection_mm3':volume(male,changed),'minimum_3d_gap_mm':male.min_gap(changed,.6),'bounds_changed_mm':(np.array(changed.bounding_box())-female.bounding_box()).tolist()}
            rows[key].append(entry)
            if radial==selected:
                path=HERE/f'socket-relief-{name}.stl'
                export_stl(changed.translate((0,0,.12 if j==7 else 0)),path)
                try:
                    check=solid(path).translate((0,0,-.12 if j==7 else 0));entry['export_simplification_tolerance']=0
                except AssertionError:
                    # Localized numerical cleanup inside the cut bands; none of the uncut original faces is re-simplified.
                    removal=removed.simplify(.001)
                    changed=female-removal
                    export_stl(changed.translate((0,0,.12 if j==7 else 0)),path)
                    check=solid(path).translate((0,0,-.12 if j==7 else 0));entry['export_simplification_tolerance']=.001
                assert len(check.decompose())==1 and check.genus()==female.genus()
                entry.update({'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'verified_export_min_3d_gap':male.min_gap(check,.6),'export_triangles':check.num_tri(),'verified_export_overlap':volume(male,check),'rail_gaps':{}})
                for rid in (3,4):
                    rail=solid(root/f'assembly-study/parts/assembled-{rid:02d}.stl').translate((0,0,-.3))
                    entry['rail_gaps'][rid]={'distance':rail.min_gap(check,.5),'intersection':volume(rail,check)}
                entry.update(sample_walls(female,check,z,zmax))
                delivered[j]=check
        print(key,rows[key],flush=True)
    # Validate both mating pairs with the final middle mesh now that its forward socket was cut.
    rows['final_export_pairs']={}
    for i,j in [(6,8),(8,7)]:
        a=delivered.get(i,parts[i]);b=delivered[j];rows['final_export_pairs'][f'{i}-{j}']={'gap_mm':a.min_gap(b,.5),'intersection_mm3':volume(a,b)}
    (HERE/'socket-relief.json').write_text(json.dumps(rows,indent=2)+'\n')
if __name__=='__main__':main()
