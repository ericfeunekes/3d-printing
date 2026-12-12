"""A prescribed displacement for split-arm geometry. No elasticity model."""
from check_pins import *
reg=json.loads((out.parent/'registration/registered.json').read_text())['world_mm_delta_matrices']
cand=load(out/'upper-pin-shared-conical-head.stl')
mesh=cand.to_mesh64()
xyz=np.array(mesh.vert_properties[:,:3]);faces=np.array(mesh.tri_verts,dtype=np.uint64,copy=True)
def flex(ds):
    u=np.clip((xyz[:,2]-2.1)/(6.5-2.1),0,1)
    blend=u*u*(3-2*u)
    v=xyz.copy()
    v[:,0]+=np.where(v[:,0]<0,ds[0],-ds[1])*blend
    m=mf.Manifold(mf.Mesh64(v,faces))
    assert str(m.status())=='Error.NoError'
    return m
def threshold(obj,obs,sign,continuous=False):
    def collides(d):
        tip=obj.translate((-sign*d,0,0))
        if continuous:
            # Every orientation-preserving axial insertion of the top of the arm
            # is contained inside this extruded projected footprint. Using the
            # whole obstacle set extends the check to both shell and rail.
            tip=tip.project().extrude(20).translate((0,0,-6))
        return intersect(tip,obs)>1e-7
    hi=1.6;lo=0
    if not collides(lo):return lo
    if collides(hi):return None
    for _ in range(15):
        mid=(lo+hi)/2
        if collides(mid):lo=mid
        else:hi=mid
    return hi
data=[]
for j in P['joints'][:3]:
    pin_id=j['pin_object'];shell_id=j['shell_object']
    inv=np.linalg.inv(np.array(reg[f'stock-{pin_id}'])@np.array(j['pin_local_to_assembly']))
    rail=stock(3).transform((inv@reg['stock-3'])[:3])
    shell=load(R/f'design-c/joints/reinforced-shells/lower-only-shell-{shell_id}-assembled.stl').transform((inv@reg[f'c-shell-{shell_id}'])[:3])
    box=mf.Manifold.cube((34,26,22),center=True).translate((0,0,6))
    obs=(rail^box)+(shell^box)
    arms=[cand.trim_by_plane((sign,0,0),0).trim_by_plane((0,0,1),6.5) for sign in [-1,1]]
    seated=[threshold(a,obs,sign) for a,sign in zip(arms,[-1,1])]
    insertion=[threshold(a,obs,sign,True) for a,sign in zip(arms,[-1,1])]
    if any(v is None for v in seated+insertion):raise RuntimeError((seated,insertion))
    ds=[np.ceil((d+.005)*100)/100 for d in seated]
    ds_in=[np.ceil((d+.005)*100)/100 for d in insertion]
    m=flex(ds);ins=flex(ds_in)
    # A display copy of the elastic pose. The relaxed common pin is the print master.
    export=out/f"{j['id']}-seated-flex-pin-local.stl"
    write_mesh(m,export)
    rt=load(export)
    rt_world=rt.transform(np.linalg.inv(inv)[:3])
    rail_world=stock(3).transform(np.array(reg['stock-3'])[:3])
    shell_world=load(R/f'design-c/joints/reinforced-shells/lower-only-shell-{shell_id}-assembled.stl').transform(np.array(reg[f'c-shell-{shell_id}'])[:3])
    rt_checks=dict(file=export.name,frame='pin-local millimetres. Apply joint pin_local_to_assembly then registered stock-pin matrix.',shell_intersection_world_mm3=intersect(rt_world,shell_world),rail_intersection_world_mm3=intersect(rt_world,rail_world),solid_count=len(rt.decompose()))
    # Check the rounded prescribed displacements against original uncut obstacles.
    whole={'shell_seated':intersect(m,shell),'rail_seated':intersect(m,rail)}
    # At each inward extraction increment, the already-deflected arm catches.
    for k,sign in enumerate([-1,1]):
        sec=m.trim_by_plane((sign,0,0),0).trim_by_plane((0,0,1),6.5)
        whole[f'arm{k}_reverse_travel_vs_rail_volume']={str(z):intersect(sec.translate((0,0,-z)),rail) for z in [0,.05,.10,.25,.5,1.]}
    # Check a conservative projected envelope over both actual obstacles for all
    # the lower part of the split arms as well as the constant-deflection tips.
    for lbl,lo,hi in [('shank',2.01,6.5),('barbs',6.5,12.51)]:
        arm=ins.trim_by_plane((0,0,1),lo).trim_by_plane((0,0,-1),-hi)
        footprint=arm.project().extrude(hi+6).translate((0,0,-6))
        whole[f'insert_{lbl}_swept_projected_rail_mm3']=intersect(footprint,rail^box)
        whole[f'insert_{lbl}_swept_projected_shell_mm3']=intersect(footprint,shell^box)
    whole['reopening_max_shell_or_rail_overlap_mm3']=max(intersect(flex((1-f)*np.array(ds_in)+f*np.array(ds)),obs) for f in np.linspace(0,1,25))
    # Insertion translates toward the chamber at negative local Z when reversed.
    # The unsqueezed-root slice intervals bound the remaining portion below Z2.01.
    root_max=0.
    for z0 in np.linspace(0,2.01,102)[:-1]:
        hi=z0+2.01/101+1e-7
        root=ins.trim_by_plane((0,0,1),z0).trim_by_plane((0,0,-1),-hi)
        env=root.project().extrude(hi+6).translate((0,0,-6))
        root_max=max(root_max,intersect(env,obs))
    whole['insert_root_swept_projected_max_0p02mm_slab_overlap_mm3']=root_max
    row={'seated_export':rt_checks,'seat_halfspace_order':['negative local X','positive local X'],'id':j['id'],'minimum_seated_tip_translation_each_mm':seated,'rounded_seated_exemplar_each_mm':ds,'minimum_through_throat_each_mm_conservative':insertion,'rounded_insertion_exemplar_each_mm':ds_in,'remaining_return_per_arm_mm':(np.array(ds_in)-ds).tolist(),'whole_flex_checks':whole}
    print(row,flush=True);data.append(row)
write('registered-upper-pin-flex.json',data)
