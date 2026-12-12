"""Render mounted lock locations and a section of the actual middle-mount coupon.

Requires numpy, Pillow, trimesh and manifold3d. Rebuild with
python render_placement.py [--exports path/to/integration/exports] [--output path.png].
"""
import argparse
from functools import lru_cache
from pathlib import Path

import manifold3d as mf
import numpy as np
import trimesh
from PIL import Image, ImageChops, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
PAPER=(248,247,242); WHITE=(255,255,253); INK=(30,45,48); GRAY=(73,87,88)
RULE=(201,206,199); TONGUE=(66,147,131); SLIDER=(232,141,72)
HANDLE=(101,128,144); SHELL=(198,205,201); MISC=(157,172,172)

def unit(v):
    v=np.asarray(v,dtype=float)
    return v/np.linalg.norm(v)

@lru_cache(None)
def font(size, bold=False):
    return ImageFont.truetype(str(Path('/System/Library/Fonts/Supplemental') /
                                  ('Arial Bold.ttf' if bold else 'Arial.ttf')),size)

def text(d,xy,s,size,bold=False,color=INK):
    d.text(xy,s,font=font(size,bold),fill=color)

def load(path):
    scene=trimesh.load_scene(path)
    parts={}
    for name in sorted(scene.graph.nodes_geometry):
        transform,key=scene.graph[name]
        mesh=scene.geometry[key].copy()
        mesh.apply_transform(transform)
        mesh.apply_scale(1000)  # GLB metres to millimetres
        parts[name]=mesh
    return parts

def color(name):
    if 'tongue' in name: return TONGUE
    if 'slider' in name: return SLIDER
    if 'handle' in name or name=='stock-4': return HANDLE
    if 'shell' in name: return SHELL
    return MISC

class View:
    def __init__(self,size,parts,eye,up,padding):
        self.w,self.h=size
        forward=unit(eye)
        right=unit(np.cross(up,forward))
        self.basis=np.array([right,-np.cross(forward,right),forward])
        projected=np.vstack([m.vertices for m in parts.values()])@self.basis.T
        low,high=np.min(projected[:,:2],axis=0),np.max(projected[:,:2],axis=0)
        left,top,right,bottom=padding
        self.scale=min((self.w-left-right)/(high[0]-low[0]),(self.h-top-bottom)/(high[1]-low[1]))
        self.offset=(np.array([self.w+left-right,self.h+top-bottom])-self.scale*(low+high))/2

    def project(self,p):
        out=np.asarray(p)@self.basis.T
        out[...,:2]=out[...,:2]*self.scale+self.offset
        return out

    def draw(self,parts):
        rgb=np.full((self.h,self.w,3),WHITE,dtype='uint8')
        depth=np.full((self.h,self.w),-np.inf)
        which=np.zeros((self.h,self.w),dtype='int16')
        # Light above and slightly left of the viewer.
        light=unit(.65*self.basis[2]-.6*self.basis[1]-.45*self.basis[0])
        self.ids={}
        for index,(name,m) in enumerate(parts.items(),1):
            self.ids[name]=index
            proj=self.project(m.vertices)[m.faces]
            normals=m.face_normals
            fronts=(normals@self.basis[2])>0
            proj,normals=proj[fronts],normals[fronts]
            low=np.floor(proj[:,:,:2].min(1)).astype('int32')
            high=np.ceil(proj[:,:,:2].max(1)).astype('int32')+1
            shades=np.clip(.59+.46*np.maximum(0,normals@light),0,1.05)
            colors=np.minimum(255,np.array(color(name))[None,:]*shades[:,None]).astype('uint8')
            for a,b,c,tri,col in zip(low,high,shades,proj,colors):
                l,t=max(a[0],0),max(a[1],0);r,bottom=min(b[0],self.w),min(b[1],self.h)
                if r<=l or bottom<=t: continue
                x,y,z=tri.T
                denom=(y[1]-y[2])*(x[0]-x[2])+(x[2]-x[1])*(y[0]-y[2])
                if abs(denom)<1e-8: continue
                yy,xx=np.ogrid[t:bottom,l:r]
                p=((y[1]-y[2])*(xx-x[2])+(x[2]-x[1])*(yy-y[2]))/denom
                q=((y[2]-y[0])*(xx-x[2])+(x[0]-x[2])*(yy-y[2]))/denom
                v=1-p-q
                ds=depth[t:bottom,l:r]
                dz=p*z[0]+q*z[1]+v*z[2]
                inside=(p>=-1e-7)&(q>=-1e-7)&(v>=-1e-7)&(dz>=ds)
                ds[inside]=dz[inside]
                rgb[t:bottom,l:r][inside]=col
                which[t:bottom,l:r][inside]=index
        edges=np.zeros_like(which,dtype=bool)
        for axis in (0,1):
            edges|=(np.roll(which,1,axis)!=which)&(which!=0)
        rgb[edges]=(rgb[edges]*.79).astype('uint8')
        self.which=which
        return Image.fromarray(rgb)

    def visible(self,name,xyz=None):
        yy,xx=np.nonzero(self.which==self.ids[name])
        if not len(xx): raise ValueError(f'{name} invisible from this view')
        goal=np.array([np.median(xx),np.median(yy)]) if xyz is None else self.project(xyz)[:2]
        k=np.argmin((xx-goal[0])**2+(yy-goal[1])**2)
        return np.array([xx[k],yy[k]])

def cross_section(parts,size):
    # Section 0.1 mm from the axial mid-plane. The cropped shell and handle
    # retain the interfaces from the assembly. Only their far ends are removed.
    scale=12.3
    def pix(y,z): return (round(214+y*scale),round(20+(20-z)*scale))
    out=Image.new('RGB',size,WHITE)
    for n,m in parts.items():
        m=m.copy()
        m.merge_vertices()
        s=mf.Manifold(mf.Mesh(np.array(m.vertices[:,[1,2,0]],dtype='float32',order='C'),
                                np.array(m.faces,dtype='uint32',order='C')))
        if s.status()!=mf.Error.NoError: raise ValueError((n,s.status()))
        contours=s.slice(.1).to_polygons()
        mask=Image.new('1',size)
        outlines=[]
        for ring in contours:
            pts=[pix(y,z) for y,z in ring]
            layer=Image.new('1',size)
            ImageDraw.Draw(layer).polygon(pts,1)
            mask=ImageChops.logical_xor(mask,layer)
            outlines.append(pts)
        out.paste(color(n),mask=mask)
        for pts in outlines:
            ImageDraw.Draw(out).line(pts+[pts[0]],fill=tuple(round(k*.78) for k in color(n)),width=1)
    return out,pix

def callout(d,at,s,point,side):
    text(d,at,s,23,True)
    l,t,r,b=d.textbbox(at,s,font=font(23,True))
    start={'left':(l-5,(t+b)//2),'right':(r+5,(t+b)//2),
           'above':((r+l)//2,t-5),'below':((r+l)//2,b+5)}[side]
    pt=tuple(np.asarray(point,dtype=int))
    d.line([start,pt],fill=GRAY,width=2)
    x,y=pt
    d.ellipse((x-3,y-3,x+3,y+3),fill=INK)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--exports',type=Path,default=HERE.parent/'integration/exports')
    ap.add_argument('--output',type=Path,default=HERE/'placement.png')
    args=ap.parse_args()
    all_parts=load(args.exports/'all-three-locks.glb')
    middle=load(args.exports/'middle-joint.glb')
    sheet=Image.new('RGB',(1710,1120),PAPER)
    d=ImageDraw.Draw(sheet)
    text(d,(60,35),'Where to check the three handle locks',52,True)
    text(d,(62,106),'Each bar slides across the handle and through a tongue on the underside of the shell.',27,color=GRAY)
    d.line((62,170,1647,170),fill=RULE,width=2)
    text(d,(62,195),'Assembled handle',31,True)
    text(d,(887,195),'Middle mount, fully seated',31,True)
    # Point the camera toward the underside from the button side; front on the left.
    view=View((787,652),all_parts,[-.92,-.60,-.26],[0,1,0],(38,24,35,78))
    loc=np.array([62,258]); sheet.paste(view.draw(all_parts),tuple(loc))
    for txt,at in [('Front',(95,822)),('Middle',(375,859)),('Rear',(698,824))]:
        part='bottom-'+txt.lower()+' slider'
        callout(d,at,txt,loc+view.visible(part),'above')
    inset=View((758,325),middle,[.47,-.74,.92],[0,0,1],(30,46,88,25))
    dest=np.array([888,257]);sheet.paste(inset.draw(middle),tuple(dest))
    callout(d,(893,271),'Exposed bar tip',dest+inset.visible('slider',[0,-9.7,15.5]),'below')
    callout(d,(1418,269),'Tongue crown',dest+inset.visible('tongue',[0,-2.5,18.4]),'below')
    text(d,(888,602),'Section through the middle mount',28,True)
    sec,pix=cross_section(middle,(758,335)); ofs=np.array([888,652])
    sheet.paste(sec,tuple(ofs))
    callout(d,(1481,714),'Bar',ofs+pix(1.0,13.9),'left')
    callout(d,(1450,865),'Tongue',ofs+pix(0,6.8),'left')
    d.line((62,1008,1647,1008),fill=RULE,width=2)
    text(d,(63,1030),'Look for the tongue crown above the bar and the bar tip beyond the opposite guide.',26,True)
    text(d,(64,1074),'The tip can also protrude when the tongue is too low for the bar to pass through its window.',23,color=GRAY)
    sheet.save(args.output)

if __name__=='__main__':
    main()
