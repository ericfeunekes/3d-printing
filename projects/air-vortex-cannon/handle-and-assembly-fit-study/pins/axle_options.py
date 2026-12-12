"""World-coordinate axle geometry before any parent-assembly rail displacement."""
from check_pins import *
def axis_section(g,x):
    # Rotation maps world/hinge X to slice Z. Cut XY are (-old Z, old Y).
    return g.rotate((0,-90,0)).slice(x)
def bore_limits(cut):
    eligible=[loop for loop in cut.to_polygons() if np.linalg.norm(loop,axis=1).max()<3.0 and len(loop)>=10]
    assert len(eligible)==1
    a=eligible[0];b=np.roll(a,-1,axis=0);d=b-a
    u=np.clip(-(a*d).sum(1)/np.maximum((d*d).sum(1),1e-18),0,1)
    return [float(np.linalg.norm(a+u[:,None]*d,axis=1).min()),float(np.linalg.norm(a,axis=1).max())]
def main():
    h=np.asarray(P['hinge_world_mm'])
    rail=stock(3).translate(-h)
    ear=stock(2).translate(-h)
    p=stock(1).translate(-h).rotate((90,0,0))
    bounds=p.bounding_box()
    # Clip fork only during orientation sweep, not for the chosen part checks.
    bores={}
    for k,g,xx in [('fork_near',rail,[-4.45,-4.25,-4.,-3.75,-3.5,-3.25,-3.,-2.75,-2.55]),
                   ('leaf',ear,[-2.1,-1.5,-1.,-.5,0,.5,1.,1.5,2.1]),
                   ('fork_far',rail,[2.55,2.75,3.,3.25,3.5,3.75,4.,4.25,4.45])]:
        bores[k]=[dict(x_mm=x,bore_radial_min_max_mm=bore_limits(axis_section(g,x))) for x in xx]
    min_bore=min(v['bore_radial_min_max_mm'][0] for vals in bores.values() for v in vals)
    rows=[]
    for label,r in [('stock',None),('R2p49',2.49),('R2p40',2.4)]:
        if r is None:
            s=p
        else:
            cyl=mf.Manifold.cylinder(10,r,r,720).rotate((0,90,0)).translate((-5,0,0))
            s=p.trim_by_plane((-1,0,0),4.5)+(p^cyl)+p.trim_by_plane((1,0,0),5)
        f=out/f'axle-{label}-quarter-turn-world-mm.stl'
        write_mesh(s.translate(h),f)
        s=load(f).translate(-h)
        terminal=s.trim_by_plane((1,0,0),5.001)
        terminals=[]
        for dx in [0,-.5,-.6,-.75,-1]:
            terminals.append((dx,intersect(terminal.translate((dx,0,0)),rail)))
        # Compute transverse section of split shank, excluding head and tip.
        sint=s.rotate((0,-90,0))
        sections=[(float(x),sint.slice(x).area()) for x in np.linspace(-4.49,4.99,240)]
        areas=[v[1] for v in sections]
        rad_max=max(float(np.linalg.norm(loop,axis=1).max()) for x in [-4.25,-3.5,-2,-1,0,1,2,3.5,4.5] for loop in sint.slice(x).to_polygons())
        tipbase=p.trim_by_plane((1,0,0),5.001)
        diff=(terminal-tipbase).volume()+(tipbase-terminal).volume()
        row=dict(label=label,file=f.name,full_fork_overlap_mm3=intersect(s,rail),full_leaf_overlap_mm3=intersect(s,ear),head_fork_overlap_mm3=intersect(s.trim_by_plane((-1,0,0),4.50001),rail),barb_withdrawal_dx_and_overlap_mm3=terminals,barb_end_roundtrip_sym_difference_mm3=diff,section_min_area_mm2=min(areas),section_max_area_mm2=max(areas),sample_count=240,maximum_transverse_shank_radius_sampled_mm=rad_max,radial_clearance_lower_bound_in_sampled_bore_sections_mm=min_bore-rad_max,solid_count=len(s.decompose()))
        rows.append(row)
    write('axle-world-options.json',dict(hinge_world_mm=h.tolist(),stock_pin_rotated_local_bounds_mm=bounds,bore_sections=bores,smallest_sampled_bore_inradius_mm=min_bore,options=rows))
    for r in rows:print(r,flush=True)
if __name__=='__main__':main()
