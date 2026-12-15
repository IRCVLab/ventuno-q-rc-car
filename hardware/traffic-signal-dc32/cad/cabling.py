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
    "D2_Red": "#E04A50", "D3_Amber": "#F1AC45", "D4_Straight": "#44C896",
    "D5_Left": "#54B7EF", "D6_TurnRed": "#DC79CB", "D7_TurnAmber": "#EBD26D",
    "D8_Right": "#A48BEC", "GND": "#727D8A", "Battery_Positive": "#E43D3D",
    "Battery_Negative": "#4A4F59",
}

def term(i):
    return (37.60-2.54*i,28.15,20.22)

def trunk(i, top):
    dx=(i%4-1.5)*.92
    dy=(i//4-.5)*1.12
    y=m.MAST_Y+dy
    start=term(i)
    z = 20.70 if i < 4 else 19.90
    route=[start,(start[0],23,z),(18-.9*i,10,z),
           (6-i*.95,-11.2,z),(dx,-15.15,19.0),
           (dx,-16.84+dy,21.05),(dx,-16.84+dy,25),
           (dx,-16.84+dy,75.9),(dx,-16.43+dy,79.2),(dx,y,85.2)]
    if not top:
        return route
    route.append((dx,y,m.BEND_Z))
    for a in np.linspace(0,pi/2,17)[1:]:
        route.append((m.BEND_RADIUS-(m.BEND_RADIUS-dx)*cos(a),y,
                      m.BEND_Z+(m.BEND_RADIUS-dx)*sin(a)))
    return route

def led_front_tail(z):
    axis=m.FASCIA-m.SIDE_FACE_DEPTH
    theta=radians(m.SIDE_ANGLE)
    return (-9.48*sin(theta)-axis*sin(theta),
            -9.48*cos(theta)+m.MAST_Y-axis*cos(theta),z)

def routes():
    items=[]
    for tag,i,x in (("D2_Red",0,231),("D3_Amber",1,211),("D4_Straight",2,171),("D5_Left",3,191)):
        base=trunk(i,True)
        z=base[-1][2]
        y=base[-1][1]
        items.append((tag,base+[(x-5.0,y,z),(x,-13.65,190),(x,-10.15,190)]))
    for tag,i,z in (("D6_TurnRed",4,134),("D7_TurnAmber",5,114),("D8_Right",6,94)):
        base=trunk(i,False)
        bx,by,_=base[-1]
        if i==6:
            far=[(bx,by,89.2),(3.2,-14.7,87.8),(6.6,-17.55,87.1),(8.55,-18.85,86.65),
                 (11.2,-19.47,86.13),(13.29,-19.23,86.38)]
        else:
            far=[(bx,by,z-2.5),(-1.4,-15.0,z-1.5),led_front_tail(z)]
        items.append((tag,base+far))
    common=trunk(7,True)
    bx,by,_=common[-1]
    items.append(("GND",common+[(169,by,188.6),(171,-14.6,188.8),
                                (189,-14.6,188.8),(209,-14.6,188.8),(231,-14.6,188.8)]))
    shared=trunk(7,False)[-1]
    for key,z in enumerate((114,134)):
        tail=led_front_tail(z)
        items.append((f"GND_side_{key}",[shared,(shared[0],shared[1],z-1.8),
                          (tail[0]+.9,-14.72,z-.85),(tail[0]+.9,tail[1],z-.85)]))
    items.append(("GND_side_right",[shared,(2.65,-15.0,86.6),(8.2,-18.53,86.5),(12.9,-19.9,85.82)]))
    items.extend([
        ("Battery_Positive",[(-77.6,-22.55,15),(-77.2,-24.10,15),(-69.6,-24.10,15.6),
             (-65.15,-21.5,15.6),(-65.15,1.6,15.6),(-63.95,4.6,15.6),(-61.6,4.8,15.6),
             (-60.65,2.5,15.6),(-60.65,-11.9,15.6),(-60.12,-14.1,15.6),(-58.55,-14.1,15.6)]),
        ("Battery_Negative",[(-85,-22.55,14.3),(-84.2,-24.98,14.3),(-68.9,-24.98,14.3),
             (-64.8,-22.1,14.3),(-64.8,1.0,14.3),(-63.5,3.8,14.3),(-61.6,3.85,14.3),
             (-60.2,1.2,14.3),(-60.2,-12.3,14.3),(-59.86,-15.3,14.3),(-58.55,-15.3,14.3)]),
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
    pack,snap,ballast=m.power_reference()
    pcb,*components=m.uno_reference()
    plug=cq.Solid.makeCylinder(2.75,9.45,(-17.1,-14.70,15.0),(-1,0,0))
    grip=cq.Solid.makeCylinder(6.0,32.0,(-26.55,-14.70,15.0),(-1,0,0))
    return [
        ("Battery_9V",pack,[149,99,45,255]),
        ("Battery_Snap",snap,[45,48,57,255]),
        ("Arduino_Uno",pcb,[25,119,124,255]),
        ("Uno_Components",cq.Compound.makeCompound(components),[56,77,83,255]),
        ("DC_Plug",plug.fuse(grip),[52,60,69,255]),
        ("Steel_Ballast",ballast,[96,109,117,255]),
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
        if name in {"Battery_9V","Arduino_Uno","Uno_Components","Steel_Ballast","DC_Plug","Battery_Snap"}:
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

