"""Build the two handle guides and the captive push-button slider in station-local mm."""
from pathlib import Path
import sys
import json
import FreeCAD as App
import Part
import MeshPart

V = App.Vector
TRAVEL = 16.0
ROOT_Y, PRESS_Y = 9.0, 24.5
TIP_DROP = 2.4
FIXED_EDGE = 16.07
TOOTH_TOP = 17.03
KEEPER_Y = 25.0
FLEX_ROOT_Y = 9.6
OUT = Path(__file__).resolve().parent / "exports"


def box(x0, x1, y0, y1, z0, z1):
    return Part.makeBox(x1-x0, y1-y0, z1-z0, V(x0,y0,z0))


def unite(shapes):
    s = shapes[0].multiFuse(shapes[1:]).removeSplitter()
    if len(s.Solids) != 1 or not s.isValid():
        raise ValueError(f"Invalid union, {len(s.Solids)} solids")
    return s.Solids[0]


def bent(y, root, end, amount):
    """Cantilever centerline under end load, linear slope after load point."""
    s = max(0.0, (y-root)/(end-root))
    return amount * (0.5*s*s*(3.0-s) if s < 1 else 1+1.5*(s-1))


def section_solid(sections):
    # Ruled faces through the sampled sections keep ramp ends and stop shoulders sharp.
    wires = [Part.makePolygon([*p,p[0]]) for p in sections]
    return Part.makeLoft(wires, True, True)


def beam_rect(x0,x1,start,end,lower,upper,amount):
    samples = sorted({start,end,*[y/2 for y in range(int(start*2)+1,int(end*2)+1) if y/2<end]})
    return section_solid([
        [V(x,y,z-bent(y,ROOT_Y,PRESS_Y,amount)) for x,z in
         [(x0,lower(y)), (x1,lower(y)), (x1,upper(y)), (x0,upper(y))]]
        for y in samples])


def slider(press_fraction=0.0):
    amount = TIP_DROP * press_fraction
    beam = beam_rect(-2.35,2.35,8.9,25.8,lambda y:14.35,lambda y:15.55,amount)
    # A toe below the beam provides a travel limiter under the press pad.
    body = [
        box(-3.5,3.5,-10.5,9.0,12,15.5),
        beam_rect(-2.45,2.45,8.05,12.5,
                  lambda y:11.05-(y-8.05)*0.60/4.45,lambda y:11.6,0.0),
        box(-2.45,2.45,12.5,25.8,10.45,11.6),
        # Integral foot flanges run under both rails at the closed position.
        box(-3.60,3.60,12.50,25.80,10.03,10.75),
        box(-2.45,2.45,8.05,8.95,11.5,13.0),
        box(-5.15,-3.3,8,9,12.65,15.15),
        beam,
    ]
    # The sloped closing cam faces -y. Its vertical retaining face faces +y.
    body += [
        beam_rect(-2.30,2.30,17.6,20.25,lambda y:15.50,
                  lambda y:15.56+(TOOTH_TOP-15.56)*(y-17.6)/(20.25-17.6),amount),
        beam_rect(-2.30,2.30,20.25,20.85,lambda y:15.50,lambda y:TOOTH_TOP,amount),
        beam_rect(-2.70,2.70,23.65,25.8,lambda y:15.45,lambda y:17.15,amount),
    ]
    return unite(body)


def hoop(y0,y1):
    return [
        box(-5.65,5.65,y0,y1,10.3,11.65),
        box(-5.65,-3.85,y0,y1,11.60,17.65),
        box(3.85,5.65,y0,y1,11.60,17.65),
        box(-5.65,5.65,y0,y1,15.85,17.65),
    ]


def negative_guide():
    return unite(hoop(-6.6,-4.2))


def positive_guide(installation_fraction=0.0):
    pieces = hoop(4.2,6.6)
    pieces += [
        # Cantilevered right-hand C guide supports the open bar over a second bearing length.
        box(2.9,5.65,6.55,23.1,10.95,11.65),
        box(3.85,5.65,6.55,23.1,11.55,17.75),
        box(2.9,5.65,6.55,23.1,15.85,17.75),
        # Fixed face that the tooth bears against when locked.
        box(-6.40,5.65,21.05,23.05,FIXED_EDGE,17.75),
        # Raised side cheeks protect the pad against a broad, flat bump.
        box(-6.40,-4.85,21.05,25.45,16.65,18.35),
        box(4.85,6.40,21.05,25.45,16.65,18.35),
        # The wide toe runs between a lower shelf and the bearing lips, to
        # limit rotation of the engaged tooth in both directions.
        box(-5.65,5.65,17.75,23.1,8.65,9.78),
        box(-5.65,-3.95,17.75,23.1,9.60,11.65),
        box(3.95,5.65,17.75,23.1,9.60,11.65),
        # Opposing bearing rail and foot of the flexible installation keeper.
        box(-5.65,-2.9,6.55,23.1,10.95,11.65),
        box(-7.45,-4.5,6.55,9.60,10.95,11.65),
        box(-7.45,-5.85,6.55,9.60,11.50,15.3),
        box(-5.65,-3.85,6.55,7.95,12.50,15.3),
    ]
    samples = sorted({9.5,25.0,25.25,27.7, *[i/2 for i in range(20,56)]})
    def left_at(y):
        return -7.45 - bent(y,FLEX_ROOT_Y,KEEPER_Y,1.65*installation_fraction)
    def sec(y,inner):
        d = left_at(y)+7.45
        return [V(x+d,y,z) for x,z in [(-7.45,12.65),(inner,12.65),(inner,15.2),(-7.45,15.2)]]
    pieces.append(section_solid([sec(y,-6.0) for y in samples]))
    # Square face at y25 stops the slider lug. The +y-facing ramp admits it initially.
    ramp_samples = [25.0,25.25,25.5,26,26.5,27,27.5,27.7]
    pieces.append(section_solid([sec(y,-4.07 if y<=25.25 else -4.07-1.9*(y-25.25)/2.45)
                                 for y in ramp_samples]))
    return unite(pieces)


def shifted(shape,dy):
    s=shape.copy()
    s.translate(V(0,dy,0))
    return s


def export(name, shape):
    shape.exportStep(str(OUT / (name+".step")))
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=0.05, AngularDeflection=0.2, Relative=False)
    mesh.write(str(OUT / (name+".stl")))
    print(name, round(shape.Volume,3), len(shape.Solids), mesh.CountFacets, flush=True)


def main():
    OUT.mkdir(exist_ok=True)
    gn, gp, gi = negative_guide(), positive_guide(), positive_guide(1)
    sr, sp = slider(), slider(1)
    for name,shape in [('guide_negative',gn),('guide_positive',gp),('guide_positive_install',gi),
                       ('slider_relaxed',sr),('slider_pressed',sp)]:
        export(name, shape)
    for name,s,dy,p in [('locked',sr,0,gp),('pressed',sp,0,gp),
                        ('released',sp,6,gp),('open',sr,TRAVEL,gp),
                        ('first_install',sr,17.5,gi)]:
        export('pose_'+name, Part.makeCompound([gn,p,shifted(s,dy)]))


if __name__ == '__main__':
    main()
