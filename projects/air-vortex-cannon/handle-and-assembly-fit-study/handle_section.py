"""Draw one lower handle mount from the Revision C assembly triangles."""
from pathlib import Path
import argparse
import json
import numpy as np
from matplotlib import pyplot as plt
from matplotlib.colors import ListedColormap

def section(path, axes, origin, xx, yy, plane=0.031):
    stl_dtype = [('normal', '<f4', 3), ('verts', '<f4', (3,3)), ('attribute','<u2')]
    verts = np.fromfile(path, dtype=stl_dtype, offset=84)['verts'].astype(float)
    verts = (verts-origin) @ axes
    verts = verts[(verts[:,:,0].min(axis=1)<plane)&(verts[:,:,0].max(axis=1)>plane)]
    inside = np.zeros((len(yy),len(xx)),dtype=bool)
    for tri in verts:
        crossing = [a+(plane-a[0])*(b-a)/(b[0]-a[0])
                    for a,b in zip(tri,np.roll(tri,1,axis=0)) if (a[0]<plane)!=(b[0]<plane)]
        if len(crossing)!=2:
            continue
        a,b=crossing
        cols=(xx>=min(a[2],b[2]))&(xx<max(a[2],b[2]))
        if np.any(cols):
            inside[:,cols] ^= yy[:,None] < a[1]+(xx[cols]-a[2])*(b[1]-a[1])/(b[2]-a[2])
    return inside

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project_root',type=Path)
    parser.add_argument('png',type=Path)
    args=parser.parse_args()
    root=args.project_root
    record=json.loads((root/'design-c/joints/lower-assembly.json').read_text())
    joint=next(j for j in record['joints'] if j['id']=='bottom-middle')
    frame=np.array(joint['adapter_local_to_assembly'])
    shell=next(s['path'] for s in record['replacement_shells'] if s['source_id']==joint['shell_object'])
    meshes={'Shell':shell,'Handle':'assembly-study/parts/assembled-04.stl'}
    keys=['conforming-keyed-adapter','shoulder-bolt-reference','inner-M5-wide-washer-reference','outer-M4-wide-washer-reference','M4-nyloc-envelope-reference']
    for key in keys:
        meshes[key]=next(c['path'] for c in record['components'] if c['joint']==joint['id'] and c['name']==key)
    x=np.linspace(-14,21.8,1500); y=np.linspace(-11,11,850)
    colors=['#ffffff','#83ac95','#93bac9','#dcab63','#494d60','#9a789c','#9a789c','#455b87']
    arr=np.zeros((len(y),len(x)),dtype='int8')
    fig,axes=plt.subplots(1,2,figsize=(11.2,4.6))
    cmap=ListedColormap(colors)
    for n,file in enumerate(meshes.values(),1):
        mask=section(root/file,frame[:3,:3],frame[:3,3],x,y)
        assert mask.any(),file
        arr[mask]=n
        if n in (3,7):
            ax=axes[0 if n==3 else 1]
            ax.imshow(arr,origin='lower',extent=(x[0],x[-1],y[0],y[-1]),cmap=cmap,vmin=0,vmax=7,interpolation='nearest',aspect='equal')
    labels=[('Curved adapter',(-4.8,-7.5),(-7,-15.3)),('Reinforced shell',(0.65,10),(0,16.0)),('Handle',(6.9,-8.7),(10,-15.3))]
    for text,anchor,xy in labels:
        axes[0].annotate(text,xy=anchor,xytext=xy,ha='center',va='center',fontsize=9,arrowprops=dict(arrowstyle='-',color='#555',lw=.8))
    labels=[('Shoulder screw',(-10.2,2.1),(-9,16)),('M5 inner washer',(-7.75,-6.0),(-7,-15.3)),('M4 outer washer',(12.5,5),(13,16)),('M4 locknut',(15.5,-2.8),(16,-15.3))]
    for text,anchor,xy in labels:
        axes[1].annotate(text,xy=anchor,xytext=xy,ha='center',va='center',fontsize=9,arrowprops=dict(arrowstyle='-',color='#555',lw=.8))
    for ax,title in zip(axes,['Printed parts on the five plates','With the four required metal parts']):
        ax.set_title(title,loc='center',fontsize=12,weight='bold',pad=4)
        ax.set_xlim(-17,24);ax.set_ylim(-18,18);ax.axis('off')
    fig.suptitle('Middle handle mount · section along the bolt',weight='bold',fontsize=16,y=.97)
    fig.text(.5,.042,'Inside is on the left in both views. Metal threads and the nylon insert are simplified in CAD.',ha='center',fontsize=9,color='#3c4754')
    fig.subplots_adjust(left=.025,right=.975,top=.85,bottom=.12,wspace=.12)
    fig.savefig(args.png,dpi=160,bbox_inches='tight',facecolor='white')
if __name__=='__main__':
    main()
