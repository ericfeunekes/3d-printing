from check_pins import *
def first_contact(m,obs,hi=.5):
    if intersect(m,obs)>1e-7: return 0.
    assert intersect(m.translate((0,0,hi)),obs)>1e-7
    lo=0
    for _ in range(16):
        mid=(lo+hi)/2
        if intersect(m.translate((0,0,mid)),obs)>1e-7:hi=mid
        else:lo=mid
    return hi
def contacts(m,obs,z=.02):
    return [intersect(m.translate((0,0,d)),obs) for d in [0.,z,.05,.1,.2]]
def conform(original,j,relief):
    # Replace flat head seat with a common smooth front-cone profile, preserving
    # underside (z=0) and all shank/barb geometry above z=4. The source is
    # subdivided so the large original planar head faces resolve the curvature.
    raw=original.refine_to_length(0.8).to_mesh64()
    v=np.array(raw.vert_properties[:,:3]).copy()
    x,y,z=v.T.copy()
    M=np.array(j['pin_local_to_assembly'])
    axis=M[:3,2]
    headface=M[:3,3]+np.outer(x,M[:3,0])+np.outer(y,M[:3,1])+2*axis
    center=np.asarray(j['inner_surface_center_mm'])
    slope=1/10.4
    radii=np.linalg.norm(center[:2])+(headface[:,2]-center[2])*slope
    # Solve |p_xy + t*n_xy|^2 = (radius + t*n_z*slope)^2 near t = 0.
    A=np.dot(axis[:2],axis[:2])-(axis[2]*slope)**2
    B=2*(headface[:,:2]@axis[:2]-radii*axis[2]*slope)
    C=(headface[:,:2]**2).sum(1)-radii**2
    t=-2*C/(B+np.sqrt(B**2-4*A*C))
    delta=np.minimum(0,t-relief)
    fade=np.clip(np.minimum(z/2,(4-z)/2),0.,1.)
    v[:,2]+=delta*fade
    solid=mf.Manifold(mf.Mesh64(np.ascontiguousarray(v),np.array(raw.tri_verts,dtype=np.uint64,order="C",copy=True)))
    assert str(solid.status())=='Error.NoError'
    return solid,float((2+delta[(np.abs(z-2)<1e-6)]).min())
def verify_upper():
    js=P['joints'][:3]
    inv=np.linalg.inv(np.array(js[0]['pin_local_to_assembly']))
    original=stock(js[0]['pin_object']).transform(inv[:3])
    candidate,t=conform(original,js[0],.05)
    write_mesh(candidate,out/'upper-pin-shared-conical-head.stl')
    # Check the round-tripped manufactured mesh (local pin coordinates, z=0 on bed).
    candidate=load(out/'upper-pin-shared-conical-head.stl')
    data=[]
    for j in js:
        pose=np.array(j['pin_local_to_assembly'])
        L=np.linalg.inv(pose)
        sid=j['shell_object']
        shell=read_shell(sid).transform(L[:3])
        rail=stock(3).transform(L[:3])
        source=stock(j['pin_object']).transform(L[:3])
        row={'id':j['id'],'minimum_shared_head_local_thickness_starting_face_mm':t}
        models={'stock':source,'stock_shifted_inward_0_3':source.translate((0,0,-.3)),'shared_curved':candidate}
        for name,pin in models.items():
            row[name]=dict(shell_mm3=intersect(pin,shell),rail_mm3=intersect(pin,rail),
                         outward_travel_to_shell_mm=first_contact(pin,shell),
                         shell_volume_at_0_02_05_1_2_travel_mm3=contacts(pin,shell))
        data.append(row)
        print('upper',j['id'], {k:(v['shell_mm3'],v['rail_mm3'],v['outward_travel_to_shell_mm']) for k,v in row.items() if type(v) is dict},t,flush=True)
    write('upper.json',data)
def read_shell(i):
    return load(R/f'design-c/joints/reinforced-shells/lower-only-shell-{i}-assembled.stl')
def verify_axle():
    h=np.asarray(P['hinge_world_mm'])
    rail=stock(3).translate(-h)
    ear=stock(2).translate(-h)
    p=stock(1).translate(-h).rotate((90,0,0))
    far_ear=rail.trim_by_plane((1,0,0),2.49)
    model=p.to_mesh64()
    tri=np.asarray(model.vert_properties)[model.tri_verts,:3]
    rad=np.linalg.norm(tri[:,:,1:],axis=2)
    normal=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
    nlen=np.linalg.norm(normal,axis=1)
    chosen=(tri[:,:,0].min(1)>4.75)&(normal[:,0]/np.maximum(nlen,1e-18)<-.1)&(rad.max(1)>2.54)
    # Compare actual overlapping backslope projection with the outer far-fork face
    # at every facet centroid and at interior barycentric probes. Rays go along
    # +X through the far fork (2.5..~5), then the catch sits at the reported X.
    faces=tri[chosen];gaps=[]
    for wa,wb in [(1/3,1/3),(.8,.1),(.1,.8),(.1,.1)]:
        for x,y,z in wa*faces[:,0]+wb*faces[:,1]+(1-wa-wb)*faces[:,2]:
            rh=far_ear.ray_cast((0,y,z),(9,y,z))
            if len(rh)>=2:gaps.append(x-rh[-1].distance*9)
    shift={}
    for dx in [0,-.1,-.25,-.4,-.5,-.6,-.75,-1.0]:
        tip=p.trim_by_plane((1,0,0),5)
        shift[str(dx)]=intersect(tip.translate((dx,0,0)),far_ear)
    per_radius=[]
    # Narrowest radius that removes all transverse shaft/fork and shaft/sight
    # overlap if locally clipped outside a round coaxial cut; only a diagnostic.
    for radius in [2.50,2.49,2.48,2.47,2.45]:
        cyl=mf.Manifold.cylinder(10.,radius,radius,720).rotate((0,90,0)).translate((-5,0,0))
        # Clip only shank inside ears, preserving head x<=-4.5 and tip x>=5.
        pin=p.trim_by_plane((-1,0,0),4.5)+(p^cyl)+p.trim_by_plane((1,0,0),5.0)
        per_radius.append((radius,intersect(pin,rail),intersect(pin,ear)))
        if radius==2.49:
            # Store candidate in original source print coordinates and its intended
            # mechanical seating transform, then check that exact STL round trip.
            center=np.eye(4)
            center[:3,3]=h
            rot=np.array([[1.,0,0,0],[0,0,-1,0],[0,1,0,0],[0,0,0,1]])
            T=center@rot@np.linalg.inv(center)@np.array(P['source_to_assembly']['1'])
            back=np.linalg.inv(T)@center
            file=out/'axle-shank-R2p49-source-coordinates.stl'
            write_mesh(pin.transform(back[:3]),file)
            rt=load(file).transform((np.linalg.inv(center)@T)[:3])
            row_rt=dict(source_coordinates_to_assembly_mm=T.tolist(),stock_print_source_file=next((R/'source/egordv').glob('obj_1_*.stl')).name,fork_intersection_mm3=intersect(rt,rail),ear_intersection_mm3=intersect(rt,ear),retaining_end_delta_mm3=(rt.trim_by_plane((1,0,0),5)-(p.trim_by_plane((1,0,0),5))).volume(),solid_count=len(rt.decompose()))
            write('axle-candidate.json',row_rt)
    row=dict(head_fork_mm3=intersect(p.trim_by_plane((-1,0,0),4.5),rail),fork_mm3=intersect(p,rail),sight_mm3=intersect(p,ear),barb_fork_mm3=intersect(p.trim_by_plane((1,0,0),5),rail),barb_backslope_sample_gap_to_far_ear_face_mm=[min(gaps),max(gaps)],overlying_face_probes=len(gaps),barb_fork_intersection_at_withdrawal_shift_mm=shift,shaft_clip_radius_fork_sight_mm3=per_radius)
    print('axle chosen',row,flush=True);write('axle-retention.json',row)
if __name__=='__main__':
    verify_axle()
    verify_upper()
