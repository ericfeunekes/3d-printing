"""Register unchanged Revision C components together and validate the complete fixed interfaces."""
import hashlib
import json
import struct
import argparse
from pathlib import Path
import numpy as np
from rail_fit import solid, volume, common, HERE, ROOT as DEFAULT_ROOT

def translation(v):
    mat=np.eye(4); mat[:3,3]=v
    return mat

def band_transform(a,b,c,d):
    """Map source cylinder endpoints a,b to c,d, preserving cross-section radius."""
    a,b,c,d=(np.array(v,dtype=float) for v in (a,b,c,d))
    u=b-a; v=d-c
    s=np.linalg.norm(v)/np.linalg.norm(u)
    u=u/np.linalg.norm(u); v=v/np.linalg.norm(v)
    q=np.cross(u,v)
    K=np.array([[0,-q[2],q[1]],[q[2],0,-q[0]],[-q[1],q[0],0]])
    rot=np.eye(3)+K+K@K/(1+np.dot(u,v)); lin=rot@(np.eye(3)+(s-1)*np.outer(u,u))
    out=np.eye(4);out[:3,:3]=lin;out[:3,3]=c-lin@a
    assert np.linalg.norm(lin@b+out[:3,3]-d)<1e-9
    return out

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,default=DEFAULT_ROOT)
    root=p.parse_args().root
    shells={6:0.,8:0.,7:-.12}
    rails={3:-.30,4:-.30}
    core=root/'assembly-study'; joints=root/'design-c/joints'
    datums=json.loads((core/'core-assembly.json').read_text())['joints']
    regs={}; fits={}; all_rail={}; shifts={k:np.array([0.,0.,v]) for k,v in {**shells,**rails}.items()}
    z=lambda v: np.array([0.,0.,v])
    shell_parts={i:solid(joints/f'reinforced-shells/lower-only-shell-{i}-assembled.stl').translate(shifts[i]) for i in shells}
    for i in shells:regs[f'c-shell-{i}']=translation(shifts[i])
    for i in rails:
        regs[f'stock-{i}']=translation(shifts[i])
        r=solid(core/f'parts/assembled-{i:02d}.stl').translate(shifts[i])
        all_rail[f'rail-{i}']={str(k):{'intersection_mm3':volume(r,s), 'distance_mm':r.min_gap(s,.5)} for k,s in shell_parts.items()}
        for d in (d for d in datums if d['rail_object']==i):
            k=d['shell_object']; t=np.array(d['axial_tangent']); n=np.array(d['outward_axis'])
            relative_rail=shifts[i]-shifts[k]; delta_u=float(relative_rail@t)
            mismatch=d['axial_tangent_mismatch_mm']+delta_u
            row={'rail_minus_shell_tangent_centers_mm':mismatch}
            if i==3:
                # Place pin on original shell normal datum, midway between updated axial slot centres.
                pin_id=d['pin_object']; offset=shifts[k]+t*(delta_u/2)
                regs[f'stock-{pin_id}']=translation(offset)
                pin=solid(core/f'parts/assembled-{pin_id:02d}.stl').translate(offset)
                center=np.array(d['pin_base_origin_mm'])+offset
                def cut_between(part,a,b):
                    return part.trim_by_plane(n,float(n@center)+a).trim_by_plane(-n,-float(n@center)-b)
                shank=cut_between(pin,2.05,6.35)
                row.update({'pin_world_delta_mm':list(offset),
                            'minimum_one_sided_axial_shank_datum_allowance_mm':.35-abs(mismatch)/2,
                            'minimum_one_sided_barb_over_throat_datum_projection_mm':.65-abs(mismatch)/2,
                            'shank_rail_intersection_mm3':volume(shank,r),
                            'shank_shell_intersection_mm3':volume(shank,shell_parts[k]),
                            'shank_rail_min_distance_mm':shank.min_gap(r,1.),
                            'full_undeformed_pin_rail_intersection_mm3':volume(pin,r),
                            'full_pin_shell_intersection_mm3':volume(pin,shell_parts[k])})
            else:
                row['components']={}
                for f in sorted((joints/'assembled').glob(d['id']+'--*.stl')):
                    if 'continuous-collar' in f.name:continue
                    part=solid(f).translate(shifts[k]);regs[f.stem]=translation(shifts[k])
                    row['components'][f.stem.split('--')[1]]={'intersection_mm3':volume(r,part),'distance_at_most_2_mm':r.min_gap(part,2.)}
            fits[d['id']]=row
    # All ancillary members move with their actual parent. Band display follows the stock midpoint rule.
    for i in (1,2):regs[f'stock-{i}']=translation(shifts[3])
    for name in ['stock-10','stock-5','stock-17','film-study']:regs[name]=translation(shifts[7])
    regs['stock-9']=translation(shifts[7]/2)
    front_z=4.050995;centre_z=259.8896484375+2.; mid_z=(front_z+centre_z)/2;dr=shifts[7]
    mid=z(mid_z);ctr=z(centre_z)
    for ix,x in enumerate((-72.730,72.730)):
        anchor=np.array([x,0.,front_z]);regs[f'band-study-{ix}']=band_transform(anchor,mid,anchor,mid+dr/2)
    for ix in (2,3):regs[f'band-study-{ix}']=band_transform(mid,ctr,mid+dr/2,ctr+dr)
    source=root/'design-c/presentation/selected-rest.glb';blob=source.read_bytes()
    length=struct.unpack_from('<I',blob,12)[0];g=json.loads(blob[20:20+length]);binary=blob[20+length:]
    assert {n['name'] for n in g['nodes']}==set(regs)
    for node in g['nodes']:
        orig=np.array(node['matrix']).reshape((4,4),order='F')
        assert np.allclose(orig,np.diag([.001,.001,.001,1]))
        node['matrix']=(orig@regs[node['name']]).flatten(order='F').tolist()
    g['asset']['extras']={'description':'Unchanged Revision C geometry in a registered nominal rest pose, mm-scale inferred fit.'}
    j=json.dumps(g,separators=(',',':')).encode();j+=b' '*((-len(j))%4)
    final=struct.pack('<4sIIII',b'glTF',2,20+len(j)+len(binary),len(j),0x4E4F534A)+j+binary
    dest=HERE/'registered-rest.glb';dest.write_bytes(final)
    reread=dest.read_bytes();jn=struct.unpack_from('<I',reread,12)[0]
    assert reread[20+jn:]==binary and len(json.loads(reread[20:20+jn])['nodes'])==34
    info={'source':str(source.relative_to(root)),'source_sha256':hashlib.sha256(blob).hexdigest(),
          'description':'Demonstrated nominal pose. Upper and lower rails -0.30 Z, rear shell -0.12 Z, both relative to the original scene. Positive Z is rearward; all mm. Matrices are relative transforms expressed in original world millimetres; postmultiply the existing diagonal GLB scale by the new transform.',
          'shell_pair_clearances':{},'rails_to_shells':all_rail,'attachment_interfaces':fits,
          'world_mm_delta_matrices':{k:v.tolist() for k,v in regs.items()},'glb_sha256':hashlib.sha256(final).hexdigest()}
    for i,j in [(6,8),(8,7)]:
        info['shell_pair_clearances'][f'{i}_{j}']={'intersection_mm3':volume(shell_parts[i],shell_parts[j]),'distance_mm':shell_parts[i].min_gap(shell_parts[j],.5)}
    for group in [info['shell_pair_clearances'],*all_rail.values()]:assert all(v['intersection_mm3']==0 for v in group.values())
    assert all(v['shank_shell_intersection_mm3']==v['shank_rail_intersection_mm3']==0 for k,v in fits.items() if k.startswith('top'))
    assert all(w['intersection_mm3']==0 for k,v in fits.items() if k.startswith('bottom') for w in v['components'].values())
    (HERE/'registered.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info['shell_pair_clearances'],all_rail,[(k,row.get('shank_rail_min_distance_mm'),row.get('full_pin_shell_intersection_mm3')) for k,row in fits.items()],flush=True)
if __name__=='__main__':main()
