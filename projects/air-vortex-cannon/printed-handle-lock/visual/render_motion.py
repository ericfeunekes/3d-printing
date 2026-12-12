"""Render middle-mount latch motion from the STL inputs and the CAD beam generator.

Run with FreeCAD's Python, its Resources/lib and the manifold3d/trimesh
installation on PYTHONPATH. Pass --help for alternate input/output locations.
"""
from pathlib import Path
from functools import lru_cache
import argparse
import importlib.util
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont
import manifold3d as mf
import trimesh

HERE = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--parts', type=Path, default=HERE.parent/'parts/exports')
parser.add_argument('--tongue', type=Path, default=HERE.parent/'tongues/bottom-middle-tongue-local.stl')
parser.add_argument('--cad', type=Path, default=HERE.parent/'parts/make_latch.py')
parser.add_argument('--output', type=Path, default=HERE)
parser.add_argument('--still-only', action='store_true')
args = parser.parse_args()
args.output.mkdir(exist_ok=True, parents=True)
spec = importlib.util.spec_from_file_location('make_latch', args.cad)
cad = importlib.util.module_from_spec(spec)
sys.modules['make_latch'] = cad
spec.loader.exec_module(cad)
cam_spec = importlib.util.spec_from_file_location('verify_latch', args.cad.with_name('verify_latch.py'))
cam_path = importlib.util.module_from_spec(cam_spec)
cam_spec.loader.exec_module(cam_path)

BG = (248, 247, 242)
WHITE = (255, 255, 253)
INK = (30, 45, 48)
MUTED = (73, 87, 88)
RULE = (201, 206, 199)
RELEASE = (209, 97, 36)
GUIDE = (87, 126, 155)
TONGUE = (66, 147, 131)
SLIDER = (232, 141, 72)
FONT_DIR = Path('/System/Library/Fonts/Supplemental')

@lru_cache(None)
def font(size, bold=False):
    return ImageFont.truetype(str(FONT_DIR / ('Arial Bold.ttf' if bold else 'Arial.ttf')), size)

def label(d, xy, txt, size, bold=False, fill=INK, **kw):
    d.text(xy, txt, font=font(size, bold), fill=fill, **kw)

def line(d, points, fill=RULE, width=2):
    d.line(points, fill=fill, width=width, joint='curve')

def load(path):
    mesh = trimesh.load(path, force='mesh')
    if mesh.volume <= 0 or not mesh.is_watertight:
        raise ValueError(f'Expected a closed solid at {path}')
    return mesh

fixed = [
    (load(args.tongue), TONGUE),
    (load(args.parts/'guide_negative.stl'), GUIDE),
    (load(args.parts/'guide_positive.stl'), GUIDE),
]

@lru_cache(None)
def slider(fraction):
    if fraction in (0, 1):
        name = 'slider_pressed.stl' if fraction else 'slider_relaxed.stl'
        return load(args.parts/name)
    # Retessellate the lofts at this imposed deflection; rigid regions keep
    # their design geometry. Distinct endpoint triangulations need no morph.
    import MeshPart
    solid = cad.slider(fraction)
    mesh = MeshPart.meshFromShape(Shape=solid, LinearDeflection=0.05,
                                  AngularDeflection=0.2, Relative=False)
    vertices, faces = mesh.Topology
    return trimesh.Trimesh(vertices=[tuple(v) for v in vertices], faces=faces)

def unit(v):
    v = np.array(v, float)
    return v / np.linalg.norm(v)

class Camera:
    def __init__(self, size, center, scale):
        self.w, self.h = size
        self.scale = scale
        # Looking down from the open side of the guide. +Y projects to the right.
        view = unit([-0.54, -0.43, 0.91])
        right = unit([0, 1, 0] - view * view[1])
        self.basis = np.array([right, -np.cross(view, right), view])
        self.center = np.asarray(center)

    def project(self, pts):
        p = (np.asarray(pts) - self.center) @ self.basis.T
        p[..., :2] *= self.scale
        return p + np.array([self.w/2, self.h/2, 0])

    def empty(self):
        shape = self.h, self.w
        rgb = np.full((*shape, 3), WHITE, dtype='uint8')
        return rgb, np.full(shape, -np.inf, dtype='float32'), np.zeros(shape, dtype='uint8')

    def paint(self, surface, mesh, color, idx, dy=0):
        rgb, depth, ids = surface
        projected = self.project(mesh.vertices + [0, dy, 0])
        light = unit([-0.48, -0.55, 0.9])
        for tri, normal in zip(projected[mesh.faces], mesh.face_normals):
            if normal @ self.basis[2] <= 0:
                continue
            x, y, z = tri.T
            l, r = max(0, int(np.floor(x.min()))), min(self.w, int(np.ceil(x.max()))+1)
            t, b = max(0, int(np.floor(y.min()))), min(self.h, int(np.ceil(y.max()))+1)
            if r <= l or b <= t:
                continue
            yy, xx = np.ogrid[t:b,l:r]
            denom = (y[1]-y[2])*(x[0]-x[2]) + (x[2]-x[1])*(y[0]-y[2])
            if abs(denom) < 1e-9:
                continue
            a = ((y[1]-y[2])*(xx-x[2])+(x[2]-x[1])*(yy-y[2]))/denom
            c = ((y[2]-y[0])*(xx-x[2])+(x[0]-x[2])*(yy-y[2]))/denom
            last = 1-a-c
            dz = a*z[0] + c*z[1] + last*z[2]
            ds = depth[t:b,l:r]
            inside = (a >= -1e-7) & (c >= -1e-7) & (last >= -1e-7) & (dz >= ds)
            ds[inside] = dz[inside]
            shade = .68 + .33 * max(0, normal @ light)
            rgb[t:b,l:r][inside] = np.minimum(255, np.array(color)*shade)
            ids[t:b,l:r][inside] = idx

    def still(self, fraction, travel):
        if not hasattr(self, 'static'):
            self.static = self.empty()
            for i,(mesh, color) in enumerate(fixed,1):
                self.paint(self.static, mesh, color, i)
        rgb, depth, ids = surface = tuple(a.copy() for a in self.static)
        self.paint(surface, slider(fraction), SLIDER, 4, travel)
        edges = np.zeros_like(ids, dtype=bool)
        for axis in (0,1):
            neighbor = np.roll(ids, 1, axis)
            edges |= (ids != neighbor) & (ids != 0)
        rgb[edges] = (rgb[edges] * .68).astype('uint8')
        return Image.fromarray(rgb)

@lru_cache(None)
def cross(mesh):
    # Permute XYZ to YZX, then section perpendicular to original X.
    solid = mf.Manifold(mf.Mesh(np.asarray(mesh.vertices[:,[1,2,0]], dtype='float32', order='C'),
                                np.asarray(mesh.faces, dtype='uint32', order='C')))
    if solid.status() != mf.Error.NoError:
        raise ValueError(str(solid.status()))
    return solid.slice(.1).to_polygons()

class Section:
    def __init__(self, size, yz, scale):
        self.w,self.h = size
        self.left,self.top = yz
        self.scale = scale

    def pt(self, y, z):
        return (round((y-self.left)*self.scale), round((self.top-z)*self.scale))

    def still(self, fraction, travel):
        result = Image.new('RGB',(self.w,self.h),WHITE)
        for mesh,color,dy in [(*pair,0) for pair in fixed]+[(slider(fraction),SLIDER,travel)]:
            mask = Image.new('1', result.size)
            outlines = []
            for loop in cross(mesh):
                points = [self.pt(y+dy, z) for y,z in loop]
                polygon = Image.new('1', result.size)
                ImageDraw.Draw(polygon).polygon(points,fill=1)
                mask = ImageChops.logical_xor(mask,polygon)
                outlines.append(points)
            result.paste(color, mask=mask)
            for points in outlines:
                ImageDraw.Draw(result).line(points+[points[0]], fill=tuple(round(c*.70) for c in color), width=1)
        return result

def key(d, x, y, text, color, size=23):
    d.rounded_rectangle((x,y+6,x+19,y+25), radius=3, fill=color)
    label(d,(x+30,y),text,size)

def arrow(d, a, b, color, width=4):
    av,bv = np.array(a,float),np.array(b,float)
    u = unit(bv-av)
    perp = np.array([-u[1],u[0]])
    line(d,[a,b],color,width)
    d.polygon([tuple(bv),tuple(bv-11*u+6*perp),tuple(bv-11*u-6*perp)],fill=color)

def leader(d, textxy, text, xyz, camera, offset, anchor='la'):
    x,y = camera.project(xyz)[:2] + offset
    tx,ty = textxy
    label(d,textxy,text,22,True,anchor=anchor)
    l,t,r,b = d.textbbox(textxy,text,font=font(22,True),anchor=anchor)
    start = (min(max(x,l+4),r-4), b+4 if y>b else t-4)
    line(d,[start,(x,y)],MUTED,2)
    d.ellipse((x-3,y-3,x+3,y+3), fill=INK)

def sheet():
    img = Image.new('RGB',(1700,1140),BG)
    d = ImageDraw.Draw(img)
    label(d,(58,36),'How the handle latch opens',55,True)
    label(d,(61,110),'Middle mount  /  exterior release and captive sliding bar',29,fill=MUTED)
    key(d,64,179,'Tongue',TONGUE)
    key(d,230,179,'Fixed guides and catch',GUIDE)
    key(d,555,179,'Slider, tooth and thumb pad',SLIDER)
    line(d,[(62,232),(1638,232)])
    label(d,(61,259),'Exterior view',32,True)
    label(d,(784,259),'Section through the bar and catch',32,True)
    # Full camera framing is shared between locked and open views.
    cam = Camera((680,320), [-4.8,13.3,5.53], 8.5)
    for i,(fraction,travel) in enumerate([(0,0),(0,cad.TRAVEL)]):
        ox, oy = 60, 335 + 337*i
        img.paste(cam.still(fraction,travel),(ox,oy))
        if i == 0:
            leader(d,(ox+14,oy+249),'Bar tip', [0,-9.4,15.5],cam,[ox,oy])
            leader(d,(ox+419,oy+45),'Raised pad guard', [-5.5,24.0,18.35],cam,[ox,oy])
            leader(d,(ox+514,oy+272),'Thumb pad', [0,24.7,17.15],cam,[ox,oy])
            leader(d,(ox+10,oy+12),'Tongue flange',[-9,-6,-4],cam,[ox,oy])
        else:
            leader(d,(ox+489,oy+280),'Slider', [0,22.3+travel,15.52],cam,[ox,oy])
            leader(d,(ox+465,oy+63),'Captive stop',[-4.8,25.0,15.12],cam,[ox,oy])
    label(d,(64,1018),'Handle and shell omitted to expose the latch.',22,fill=MUTED)
    sec = Section((855,153),(-12.0,20.1),13.15)
    stages = [
        ('1   Locked','The bar crosses the tongue. The tooth sits behind the fixed catch.',0,0),
        ('2   Press','Hold the thumb pad down until the tooth clears the catch.',1,0),
        ('3   Slide open','Release past the catch. Slide to the captive stop to clear the tongue.',0,cad.TRAVEL),
    ]
    for i,(heading,caption,frac,travel) in enumerate(stages):
        y = 325+236*i
        label(d,(784,y),heading,29,True)
        label(d,(784,y+39),caption,22,fill=MUTED)
        oy = y+79
        img.paste(sec.still(frac,travel),(784,oy))
        if i == 0:
            for text, tx, point in [('Tooth',336,(20.25,17.03)),('Fixed catch',498,(22.05,17.75))]:
                label(d,(784+tx,oy+1),text,18,True,fill=MUTED)
                dx,dz=sec.pt(*point)
                line(d,[(784+tx+23,oy+22),(784+dx,oy+dz-2)],MUTED)
        if i == 1:
            px, pz = sec.pt(24.68,17.15-cad.TIP_DROP)
            arrow(d,(784+px,oy+3),(784+px,oy+pz-5),RELEASE)
        if i==2:
            px,pz = sec.pt(31,18.5)
            arrow(d,(784+px,oy+pz),(784+px+100,oy+pz),RELEASE)
    line(d,[(62,1064),(1638,1064)])
    label(d,(62,1081),f'CAD poses in millimetres. The model imposes {cad.TIP_DROP:g} mm of thumb-pad deflection and {cad.TRAVEL:g} mm of sideways travel.',23,fill=MUTED)
    img.save(args.output/'latch-operation.png')

def motion():
    imgsize=(1000,706)
    cam=Camera((956,294), [-4.8,13.3,5.53],8.9)
    sec=Section((956,157),(-13.,20.4),13.3)
    # Use the verified 6 mm withdrawal point to relax the beam. The
    # closing ramp drives its return deflection according to the CAD model.
    poses=[]
    def pose(f,t,phase,ms=85):
        poses.append((round(f,4),round(t,4),phase,ms))
    pose(0,0,'Locked',1000)
    for f in np.linspace(0,1,11)[1:]: pose(f,0,'Press the thumb pad')
    pose(1,0,'Hold the tooth below the catch',550)
    for t in np.linspace(0,6,11)[1:]: pose(1,t,'Pull the tooth past the catch')
    for f in np.linspace(1,0,11)[1:]: pose(f,6,'Release the thumb pad')
    for t in np.linspace(6,cad.TRAVEL,17)[1:]: pose(0,t,'Slide to the captive stop')
    pose(0,cad.TRAVEL,'Open  ·  the tongue window is clear',1050)
    returns = [*np.linspace(cad.TRAVEL,5.5,16)[1:], *np.linspace(5.5,.25,22)[1:], .21, .19, 0]
    for t in returns:
        f = cam_path.roof_fraction(t)
        phase = 'Push the bar closed' if not f else 'The catch presses the tooth down'
        if t < 0.2:
            phase = 'The tooth springs back behind the catch'
        pose(f,t,phase)
    images, durations=[],[]
    for frac,travel,phase,ms in poses:
        frame=Image.new('RGB',imgsize,BG)
        d=ImageDraw.Draw(frame)
        label(d,(25,17),phase,37,True)
        key(d,27,73,'Tongue',TONGUE,22)
        key(d,178,73,'Guides and catch',GUIDE,22)
        key(d,423,73,'Slider',SLIDER,22)
        frame.paste(cam.still(frac,travel),(22,114))
        label(d,(25,427),'Section through the tongue, bar and catch',24,True)
        frame.paste(sec.still(frac,travel),(22,470))
        label(d,(25,649),f'Slide travel   {travel:4.1f} / {cad.TRAVEL:.1f} mm',22,True)
        label(d,(420,649),f'Imposed thumb-pad deflection   {frac*cad.TIP_DROP:.1f} mm',22,fill=MUTED)
        images.append(frame.quantize(colors=128,method=Image.Quantize.MEDIANCUT,dither=Image.Dither.NONE))
        durations.append(ms)
    images[0].save(args.output/'latch-motion.gif', save_all=True, append_images=images[1:],
                   duration=durations, loop=0, optimize=True, disposal=1)

if __name__ == '__main__':
    sheet()
    if not args.still_only:
        motion()
