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
    "D5_Straight": "#54B7EF", "D6_TurnRed": "#DC79CB", "D7_TurnAmber": "#EBD26D",
    "D8_Right": "#A48BEC", "GND": "#727D8A", "Battery_Positive": "#E43D3D",
    "Battery_Negative": "#4A4F59",
}

def term(i):
    return (37.60-2.54*i,28.15,20.22)

def trunk(i, top):
    dx=(1.5-i%4)*1.14
    dy=(i//4-.5)*1.12
    y=-13.26+dy
    start=term(i)
    z=19.55 if i<4 else 20.75
    route=[start,(start[0],23,z),(20-1.48*i,11,z),(dx,-7,z),(dx,y,z),(dx,y,25),(dx,y,85.2)]
    if not top:return route
    route.extend([(dx,y,144.4),(dx,y,m.BEND_Z)])
    for a in np.linspace(0,pi/2,17)[1:]:
        route.append((m.BEND_RADIUS-(m.BEND_RADIUS-dx)*cos(a),y,
                      m.BEND_Z+(m.BEND_RADIUS-dx)*sin(a)))
    return route

def side_contact(z,u,d):
    # Local optical axis rotated toward the road; the two LED leads have a 2.54 mm pitch.
    theta=radians(m.SIDE_ANGLE)
    a=d+m.SIDE_FACE_DEPTH-m.FASCIA
    return (a*sin(theta)+u*cos(theta),m.MAST_Y+a*cos(theta)-u*sin(theta),z)

def routes():
    items=[]
    for tag,i,x in (("D2_Red",0,231),("D3_Amber",1,211),("D4_Left",2,191),("D5_Straight",3,171)):
        base=trunk(i,True)
        z=base[-1][2]
        y=base[-1][1]
        items.append((tag,base+[(x-3.2,y,z),(x-1.27,-12.35,z),(x-1.27,-11.55,190),(x-1.27,-6.70,190)]))
    for tag,i,z in (("D6_TurnRed",4,134),("D7_TurnAmber",5,114),("D8_Right",6,94)):
        base=trunk(i,False)
        bx,by,_=base[-1]
        far=[(bx,by,z-2.5),(bx,-11.46,z-1.75),side_contact(z,1.27,-7.1),
             side_contact(z,1.27,-6.1),side_contact(z,1.27,-4.38)]
        items.append((tag,base+far))
    common=trunk(7,True)
    bx,by,_=common[-1]
    items.append(("GND",common+[(148,by,191.71),(155,by,187.39),(232.27,by,187.39)]))
    for i,x in enumerate((171,191,211,231)):
        items.append((f"GND_top_{i}",[(x+1.27,by,187.39),(x+1.27,-11.7,189.1),(x+1.27,-10.5,190),(x+1.27,-6.70,190)]))
    bx,by,_=trunk(7,False)[-1]
    for key,z in enumerate((114,134,94)):
        items.append((f"GND_side_{key}",[(bx,by,z-2.6),(bx,-11.75,z-1.25),side_contact(z,-1.27,-9.8),side_contact(z,-1.27,-4.38)]))
    items.extend([
        ("Battery_Positive",[(-64.65,-20.25,13.7),(-62.3,-20.25,13.7),(-61.55,-19.,14.1),(-61.55,-15.8,15.),(-60.25,-14.1,15.6),(-58.55,-14.1,15.6)]),
        ("Battery_Negative",[(-64.65,-21.65,13.7),(-61.8,-21.65,13.7),(-60.45,-20.15,14.0),(-60.45,-16.65,14.),(-59.7,-15.3,14.3),(-58.55,-15.3,14.3)]),
    ])
    return items

def color(name):
    value=PAINT.get(name,PAINT["GND"])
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
    plug=cq.Solid.makeCylinder(2.75,9.45,(-17.1,-14.70,15.0),(-1,0,0))
    grip=cq.Solid.makeCylinder(6.0,32.0,(-26.55,-14.70,15.0),(-1,0,0))
    return [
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
        attach(name,cad_mesh(shape),rgba)
    geometry=routes()
    for name,points in geometry:
        attach(name,wire_mesh(points,.49 if name.startswith("Battery") else .37),color(name))
    (stage/"traffic-signal-internals.glb").write_bytes(scene.export(file_type="glb",include_normals=True))
    (stage/"internal-meshes.json").write_text(json.dumps(records,separators=(",",":")),encoding="utf-8")

    reference=stage/"catia-input"
    reference.mkdir(exist_ok=True)
    cad=cq.Assembly(name="Power and controller reference")
    for name,shape,rgba in e:
        paint=cq.Color(*(v/255 for v in rgba[:3]))
        cad.add(shape,name=name,color=paint)
        if name in {"Battery_9V","Arduino_Uno","Uno_Components","DC_Plug","Battery_Snap"}:
            cq.exporters.export(shape,str(reference/(name+".step")))
        if name=="Uno_Components":
            cad.part=shape
    cad.save(str(reference/"Power_components.step"))
    (stage/"wire-centerlines.json").write_text(json.dumps(
       [{"name":key,"rgb":color(key)[:3],"points":[[float(v) for v in p] for p in path]} for key,path in geometry]),
       encoding="utf-8")
    print("Electrical meshes",list(records),flush=True)

if __name__=="__main__":
    write(Path(sys.argv[1]))


