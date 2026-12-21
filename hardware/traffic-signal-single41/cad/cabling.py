"""Reference geometry for the installed Uno, PP3 battery and wire routes."""
import json
from math import cos, pi, radians, sin
from pathlib import Path
import sys

import cadquery as cq
import numpy as np
import trimesh
from trimesh.visual import TextureVisuals
from trimesh.visual.material import PBRMaterial

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"cad"))
import model as m

PAINT={
    "D2_Red": "#E04A50", "D3_Amber": "#F1AC45", "D4_Left": "#44C896",
    "D5_Straight": "#54B7EF",
    "GND": "#727D8A", "Battery_Positive": "#E43D3D",
    "Battery_Negative": "#4A4F59",
}


def inline_joint(i,v):
    return (77.,107.,-17.82+2.88*i,190+1.44*v)

def extension_boxes():
    for i in range(4):
        for v in [-1,1]:
            a,b,y,z=inline_joint(i,v)
            tag='Arm'+'Join_'+str(i)+('_P' if v>0 else '_N')
            yield tag,(a,b,y-1.35,y+1.35,z-1.35,z+1.35)

def routes():
    items=[]
    for i,(tag,x,z) in enumerate(m.LED_STATIONS):
        for v in [-1,1]:
            dx=-v*(2.55 if i%2==0 else .85)
            y=-13.22+1.62*(i//2)
            path=[(dx,y,20.76)]
            path.append((dx,y,178))
            for t in np.linspace(0,pi/2,11)[1:]:
                path.append((12-(12-dx)*cos(t),y,178+(12-dx)*sin(t)))
            _,_,ty,tz=inline_joint(i,v)
            def change(u):
                t=max(0,min(1,u))
                return t*t*(3-2*t)
            # All eight housings seat together between X=77 and X=107.
            # First separate the rows, then converge on the socket columns.
            dx=-v*(2.38 if i%2==0 else .79)
            path.append((48,y,190-dx))
            for a in [50,52,54,56,58,60,62,64,66,68,70,72,74,77,107,110,112,114,116,118,120,122,124,126,128,130,132,134,136]:
                t=min(a-48,136-a)
                spread=change(t/7)
                fan=change((t-7)/13)
                pull=change((t-13)/13)
                near=[-13.68,-12.40,-10.85,-10.72][i]
                lane=-dx-v*.48*change((t-2)/5) if i==0 else -dx
                y1=y+(near-y)*spread
                path.append((a,y1+(ty-y1)*fan,190+lane*(1-pull)+(tz-190)*pull))
            dx=-v*(2.41 if i%2==0 else .795)
            path.extend([(x-4,y,190-dx),(x-1.6,y+.30,190-dx),(x-.28,y+1.4,190+v*(.81 if i%2 else 1.27)),(x,y+2.40,190+v*1.27),(x,-7.02,190+v*1.27)])
            # Model wire insulation to each plug face. Negative returns feed a common crimp.
            dx,y,_=path[0]
            if v<0:
                bx=[5.526, .446, 2.986, -2.094][i]
                h=13.6 if i<2 else 17.0
                path=[(bx,-5.2,15.9),(bx,-6.3,h),(dx,-9.95 if i<2 else -9.2,h),(dx,y,h+1.1)]+path
            else:
                xx=[33.72,31.18,28.64,26.10][i]
                by=[-18,-15.4,-10,-7.4][i]
                h=[9.1,11.3,9.1,11.3][i]
                path=[(xx,8,20.1),(xx,5,19),(xx,by+4,h+1),(xx-3,by,h),(dx+3,by,h),(dx,by,h+1),(dx,y,h+4)]+path
            items.append((list(PAINT)[i] if v==1 else 'GND_'+str(i),path))
    for i,x in enumerate([33.72,31.18,28.64,26.10,1.716]):
        items.append(('GND_header' if i==4 else list(PAINT)[i]+'_header',[(x,28.3,15.1)]+[(x,24.3+4*cos(a),16.1+4*sin(a)) for a in np.linspace(0,pi/2,7)]+([(x,8,20.1)] if i<4 else [(x,21,17.8),(x,18,15.9)])))
    items.extend([
        ("GND_common",[(1.716,6.8,15.9),(1.716,11,15.9)]),
        ("Battery_Positive",[(-64.65,-20.25,13.7),(-63.4,-20.25,13.7),(-62.1,-20.25,13.25),(-61.35,-20.25,12.0),(-61.35,-20.25,2.1),(-61.35,-19.4,.1),(-61.35,-16.0,-1.1),(-61.1,-14.5,-1.9),(-59.8,-14.1,-2.1),(-58.55,-14.1,-2.1)]),
        ("Battery_Negative",[(-64.65,-21.65,13.7),(-63.4,-21.65,13.7),(-62.0,-21.65,13.2),(-61.25,-21.65,12.0),(-61.25,-21.65,.5),(-61.25,-20.4,-1.45),(-61.25,-17.5,-2.65),(-61.0,-15.9,-3.35),(-59.8,-15.3,-3.35),(-58.55,-15.3,-3.35)]),
    ])
    return items

def color(name):
    value=PAINT.get(name.removesuffix("_header"),PAINT["GND"])
    return [int(value[i:i+2],16) for i in (1,3,5)]+[255]

def cad_mesh(shape):
    verts,faces=shape.tessellate(.075,.14)
    return trimesh.Trimesh(vertices=[v.toTuple() for v in verts],faces=faces,process=True)

def wire_mesh(points,radius):
    points=np.asarray(points,dtype=float)
    pieces=[trimesh.creation.cylinder(radius=radius,segment=np.asarray([u,v]),sections=10)
            for u,v in zip(points,points[1:]) if np.linalg.norm(v-u)>.0001]
    for point in points[1:-1]:
        ball=trimesh.creation.icosphere(subdivisions=1,radius=radius)
        ball.apply_translation(point)
        pieces.append(ball)
    return trimesh.util.concatenate(pieces)

def electronics():
    pack,=m.power_reference()
    pcb,*components=m.uno_reference()
    plug=cq.Solid.makeCylinder(2.75,9.45,(-17.1,-14.70,-2.70),(-1,0,0))
    grip=cq.Solid.makeCylinder(6.0,32.0,(-26.55,-14.70,-2.70),(-1,0,0))
    pieces=[]
    for t,x,z in m.LED_STATIONS:
        plugpair=m.block(x-1.27,x+1.27,-7.02,4.98,z-2.54,z+2.54)
        pieces.append(('Pair_'+t,plugpair,[44,45,47,255]))
    for i,x in enumerate([33.72,31.18,28.64,26.10,1.716]):
        pieces.append(('Header_'+str(i),m.block(x-1.25,x+1.25,27.05,29.55,0.90,15.10),[47,52,54,255]))
    for name,coords in extension_boxes():
        pieces.append((name,m.block(*coords),[213,135,61,255]))
    return pieces+[
        ("Common_4to1",m.block(-4.634,8.066,-5.2,6.8,13.9,17.9),[58,73,88,255]),
        ("R1_330ohm",m.axis_cylinder(1.716,15.9,1.45,11,18),[202,157,93,255]),
        ("Battery_9V",pack,[149,99,45,255]),
        ("Arduino_Uno",pcb,[25,119,124,255]),
        ("DC_Plug",plug.fuse(grip),[52,60,69,255]),
    ]

def write(stage):
    records={}
    scene=trimesh.Scene()
    def attach(name,part,rgba):
        records[name]={"v":(np.asarray(part.vertices)/1000).tolist(),
                       "t":part.faces.tolist(),"color":[v/255 for v in rgba]}
        part.unmerge_vertices()
        part.visual=TextureVisuals(material=PBRMaterial(name=name,baseColorFactor=rgba,metallicFactor=0,
                                                       roughnessFactor=.57))
        scene.add_geometry(part,geom_name=name,node_name=name)

    e=electronics()
    for name,shape,rgba in e:
        if name.startswith('Pair_'):
            tag=name[5:]; _,x,z=next(row for row in m.LED_STATIONS if row[0]==tag)
            for i,sgn in enumerate((-1,1)):
                h=z+sgn*1.27
                part=m.block(x-1.27,x+1.27,-7.02,4.98,h-1.27,h+1.27)
                attach(('Pair_' if i==0 else 'Upper_')+tag,cad_mesh(part),rgba if not i else [72,79,91,255])
        else:
            attach(name,cad_mesh(shape),rgba)
    geometry=routes()
    for name,points in geometry:
        attach(name,wire_mesh(points,.49 if name.startswith("Battery") else .70),color(name))
    (stage/"traffic-signal-internals.glb").write_bytes(scene.export(file_type="glb",include_normals=True))
    (stage/"internal-meshes.json").write_text(json.dumps(records,separators=(",",":")),encoding="utf-8")

    (stage/"wire-centerlines.json").write_text(json.dumps(
       [{"name":key,"rgb":color(key)[:3],"points":[[float(v) for v in p] for p in path]} for key,path in geometry]),
       encoding="utf-8")
    print("Electrical meshes",list(records),flush=True)

if __name__=="__main__":
    write(Path(sys.argv[1]))