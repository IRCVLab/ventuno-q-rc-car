
"""Generate the printed parts and their assembled STEP in millimetres.

Installed coordinates: +X toward the road, +Y toward the vehicle, +Z up.
Run with CadQuery: python cad/model.py
"""
from math import cos, radians, sin
from pathlib import Path

import cadquery as cq


ROOT = Path(__file__).resolve().parents[1]
BASE_HEIGHT = 25.2
BASE_SEAM = 21.8
PCB_Z = 8.5
UNO_X, UNO_Y = 43.7, 30.9
UNO_HOLES = ((15.24,50.8),(13.97,2.54),(66.04,35.56),(66.04,7.62))
BASE_OUTLINE = [(-98,-25),(-95,-28),(43.5,-28),(46.5,-25),
                (46.5,31.5),(43.5,34.5),(-95,34.5),(-98,31.5)]


REAR = -14
MAST_Y = -13.5
MAST_RADIUS = 10.25
BASE_COLUMN_RADIUS = MAST_RADIUS
CABLE_DROP_BACK = -19.10
CABLE_DROP_FRONT = -14.57
SIDE_COLUMN_RADIUS = 18.0
SIDE_FACE_DEPTH = 15.7
MAST_BACK = -22.5
CABLE_RADIUS = 6.6
BEND_RADIUS = 23
BEND_Z = 167
REAR_COVERS = ((201,190,88,30),(-1.1,114,25.6,65.8))
FRONT = -4.2
FASCIA = 5.4
ARROW_SCALE = .61
LED_BODY = 5.0
LED_BORE = 5.30
LED_FLANGE = 5.9
LED_ENTRY = 6.35
LED_SEAT_Y = -8.4
HORIZONTAL_X = 201
PAPER_LEFT = 159.0
PAPER_LENGTH = 84.0
PAPER_HEIGHT = 18.4
PAPER_BACK = 5.80
PAPER_THICKNESS = .15
BEZEL_BACK = 6.03
BEZEL_STANDOFF = 3.80
BEZEL_FRONT = BEZEL_BACK + BEZEL_STANDOFF + 2.12
BEZEL_HOOD_DEPTH = 10.0
SIDE_BEZEL_BACK = 8.35
SIDE_BEZEL_FRONT = SIDE_BEZEL_BACK + BEZEL_FRONT - BEZEL_BACK
SIDE_REFLECTOR_BACK = 5.38
SIDE_REFLECTOR_FACE = 8.11
SIDE_PAPER_BACK = 8.13
SIDE_CENTER_Z = 114

REFLECTOR_REAR = -11.30
REFLECTOR_FACE = 5.78
TUBE_RADIUS = 8.45
TUBE_MOUTH = 6.40
SIDE_ANGLE = 35
LED_STATIONS = (("main_red", HORIZONTAL_X+30, 190), ("main_amber", HORIZONTAL_X+10, 190),
                ("left_green", HORIZONTAL_X-10, 190), ("main_green", HORIZONTAL_X-30, 190),
                ("right_red", 0, 134), ("right_amber", 0, 114), ("right_green", 0, 94))


def block(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1-x0, y1-y0, z1-z0, (x0, y0, z0))


def disc(x, y, radius, z0, z1):
    return cq.Solid.makeCylinder(radius, z1-z0, (x, y, z0))


def axis_cylinder(x, z, radius, y0, y1):
    return cq.Solid.makeCylinder(radius, y1-y0, (x, y0, z), (0, 1, 0))


def axis_cone(x, z, r0, r1, y0, y1):
    return cq.Solid.makeCone(r0, r1, y1-y0, (x, y0, z), (0, 1, 0))


def profile(points, z0, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).polyline(points).close().extrude(z1-z0).val()


def front_profile(points, y0, y1):
    wire = cq.Wire.makePolygon([cq.Vector(x, y0, z) for x,z in points], close=True)
    return cq.Solid.extrudeLinear(wire, [], (0, y1-y0, 0))


def y_z_section(x0, x1, points):
    wire = cq.Wire.makePolygon([cq.Vector(x0, y, z) for y,z in points], close=True)
    return cq.Solid.extrudeLinear(wire, [], (x1-x0, 0, 0))


def corners(w, h, r, x=0, z=0):
    a,b=w/2,h/2
    points=((-a+r,-b),(a-r,-b),(a,-b+r),(a,b-r),(a-r,b),(-a+r,b),(-a,b-r),(-a,-b+r))
    return [(x+u,z+v) for u,v in points]


def arrow_direction(tag):
    return 1 if tag=="left_green" else -1 if tag=="right_green" else 0


def arrow_points(x,z,s,scale=ARROW_SCALE):
    points=[(7.8,0),(.45,5.8),(.45,2.25),(-7.6,2.25),
            (-7.6,-2.25),(.45,-2.25),(.45,-5.8)]
    return [(x+s*scale*u,z+scale*v) for u,v in points]


def emitter_mount(x,z,sign):
    tilt=radians(21)
    direction=cq.Vector(sign*cos(tilt),0,sin(tilt))
    tangent=cq.Vector(-sign*sin(tilt),0,cos(tilt))
    nose=cq.Vector(x-6.8*sign,-7.50,z-4.85)
    return nose,direction,tangent


def along_emitter(nose,axis,tangent,p0,p1,points):
    at=nose+axis*p0
    wire=cq.Wire.makePolygon([at+tangent*u+cq.Vector(0,dy,0) for u,dy in points],close=True)
    return cq.Solid.extrudeLinear(wire,[],axis*(p1-p0))


def direction_cuts(tag,x,z):
    sign=arrow_direction(tag)
    nose,axis,tangent=emitter_mount(x,z,sign)
    # Radial access from behind. The flange pocket ends at a positive shoulder.
    body_cross=[(-2.82,-18.0),(2.82,-18.0),(2.82,-.80),(2.48,-.18),(2.48,.10),
                (2.82,.52),(2.82,.88),(0,5.96),(-2.82,.88),
                (-2.82,.52),(-2.48,.10),(-2.48,-.18),(-2.82,-.80)]
    flange_cross=[(-3.23,-18.0),(3.23,-18.0),(3.23,1.03),(0,6.74),(-3.23,1.03)]
    tube_cross=[(-2.92,-2.94),(2.92,-2.94),(2.92,.28),(0,5.35),(-2.92,.28)]
    flange=along_emitter(nose,axis,tangent,-9.25,-7.45,flange_cross)
    holder=along_emitter(nose,axis,tangent,-7.48,.78,body_cross)
    tunnel=along_emitter(nose,axis,tangent,-.2,12.9,tube_cross)
    # Wide matte mixing well, tapered to an open front arrow in the same part.
    symbol=arrow_points(x,z,sign)
    terminal = 6.86 if tag == "left_green" else 2.68
    exit_y = REFLECTOR_FACE + .25 if tag == "left_green" else FASCIA + .18
    full_size=arrow_points(x,z,sign,1.0)
    wider=[(x+1.25*(u-x),z+1.31*(v-z)) for u,v in full_size]
    toward_exit=[cq.Wire.makePolygon([cq.Vector(u,y,v) for u,v in points],close=True)
                 for y,points in ((-8.08,wider),(terminal,symbol))]
    reflector=front_profile(wider,-10.35,-8.05)
    gradient=cq.Solid.makeLoft(toward_exit,ruled=True)
    mouth=front_profile(symbol,terminal-.03,exit_y)
    cavity=reflector.fuse(gradient,mouth)
    if tag == "right_green":
        cavity=cavity.fuse(axis_cone(x,z,5.25,5.55,3.18,FASCIA+.35))
    return flange.fuse(holder,tunnel,cavity).clean()


def round_cuts(x,z):
    mouth=axis_cylinder(x,z,LED_ENTRY/2,-25,-9.02)
    flange=axis_cone(x,z,LED_ENTRY/2,LED_FLANGE/2,-9.04,LED_SEAT_Y)
    transition=axis_cone(x,z,LED_FLANGE/2,LED_BORE/2,LED_SEAT_Y-.004,-7.9)
    bore=axis_cylinder(x,z,LED_BORE/2,-7.905,-2.4)
    flare=axis_cone(x,z,LED_BORE/2,5.55,-2.405,FASCIA+.35)
    return mouth.fuse(flange,transition,bore,flare).clean()


def tube_cut(x,z):
    entry=axis_cylinder(x,z,3.20,REFLECTOR_REAR-.2,-8.56)
    seat=axis_cone(x,z,3.20,2.67,-8.58,-7.94)
    throat=axis_cylinder(x,z,2.67,-7.96,-5.15)
    bell=axis_cone(x,z,2.67,5.55,-5.17,1.2)
    mouth=axis_cone(x,z,5.55,TUBE_MOUTH,1.18,REFLECTOR_FACE+.02)
    return entry.fuse(seat,throat,bell,mouth).clean()


def front_paper():
    return block(PAPER_LEFT,PAPER_LEFT+PAPER_LENGTH,PAPER_BACK,
                 PAPER_BACK+PAPER_THICKNESS,190-PAPER_HEIGHT/2,190+PAPER_HEIGHT/2)


def side_paper():
    return side_turn(block(-9.2,9.2,SIDE_PAPER_BACK,
                          SIDE_PAPER_BACK+PAPER_THICKNESS,83.6,144.4))


def side_turn(shape):
    angle=radians(SIDE_ANGLE)
    local_axis=FASCIA-SIDE_FACE_DEPTH
    return shape.rotate((0,0,0),(0,0,1),-SIDE_ANGLE).translate(
        (-local_axis*sin(angle),MAST_Y-local_axis*cos(angle),0))


def in_battery_bay(shape):
    return shape.rotate((0,0,0),(0,0,1),180).translate((-123.0,7.0,0))


def in_uno_bay(shape):
    return shape.rotate((0,0,0),(0,0,1),180).translate((19.0,8.4,0))


def power_reference():
    pack=profile(corners(26.5,48.5,1.5,-41.4,-.2),2.2,19.7)
    snap=block(-54.0,-28.8,24.1,29.6,2.25,19.4)
    steel=block(-22,40,-17,26,2.2,7.2)
    return (in_battery_bay(pack),in_battery_bay(snap),steel.translate((-25,0,0)))


def uno_reference():
    outline=[(1,0),(65.04,0),(66.04,1),(66.04,2.54),(68.58,5.08),(68.58,37.846),
             (66.04,40.386),(66.04,51.816),(64.516,53.34),(1,53.34),(0,52.34),(0,1)]
    pcb=profile([(-x,-y) for x,y in outline],PCB_Z,PCB_Z+1.6)
    for x,y in UNO_HOLES:
        pcb=pcb.cut(disc(-x,-y,1.6,PCB_Z-.1,PCB_Z+1.7))
    usb=block(-9.41,6.34,-44,-32.2,PCB_Z+1.6,PCB_Z+13.1)
    dc=block(-11.684,1.8034,-12.2936,-3.302,PCB_Z+1.6,PCB_Z+12.5)
    headers=[block(-x1,-x0,-y-1.25,-y+1.25,PCB_Z+1.6,PCB_Z+10.1)
             for x0,x1,y in ((17.5,43,50.8),(44.45,64.75,50.8),(26.6,47,2.54),(49.53,64.77,2.54))]
    icsp=[block(-x-2.54,-x+2.54,-y-3.81,-y+3.81,PCB_Z+1.6,PCB_Z+10.1)
          for x,y in ((18.288,46.228),(65.024,27.94))]
    return tuple(in_uno_bay(shape.translate((UNO_X,UNO_Y,0))) for shape in (pcb,usb,dc,*headers,*icsp))


def led_reference(x,z):
    bend=LED_SEAT_Y-1
    shoulder=axis_cylinder(x,z,LED_FLANGE/2,bend,LED_SEAT_Y+.012)
    dome_center=LED_SEAT_Y+5.08
    barrel=axis_cylinder(x,z,LED_BODY/2,LED_SEAT_Y-.02,dome_center+.04)
    dome=cq.Solid.makeSphere(LED_BODY/2,(x,dome_center,z),(0,1,0),0,90,360)
    return shoulder.fuse(barrel,dome).clean()


def installed_led(tag,x,z):
    if tag.startswith("main_") or tag=="left_green":
        return led_reference(x,z).translate((0,-.04,0))
    sign=arrow_direction(tag)
    if not sign:
        return side_turn(led_reference(x,z))
    nose,axis,_=emitter_mount(x,z,sign)
    tip=led_reference(0,0).BoundingBox().ymax
    axis_of_rotation=cq.Vector(0,1,0).cross(axis)
    return side_turn(led_reference(0,0).translate((0,-tip,0)).rotate(
        (0,0,0),axis_of_rotation,90).translate(nose))


def assembly_parts():
    # The ten released CATIA exports are the source for the installed geometry.
    names = ("signal_body", "base_tray", "base_lid", "lower_mast",
             "white_reflector", "front_bezel", "rear_horizontal", "rear_vertical",
             "side_bezel", "side_reflector")
    return {name: cq.importers.importStep(str(ROOT/"cad"/"parts"/(name+".step"))).solids().val()
            for name in names}


def print_orientation(parts):
    body=parts["signal_body"]
    lid=parts["base_lid"]
    mast=parts["lower_mast"]
    reflector=parts["white_reflector"]
    return {"signal_body":body,"base_tray":parts["base_tray"],"base_lid":lid,"lower_mast":mast,
            "white_reflector":reflector,
            "front_bezel":parts["front_bezel"].rotate((0,0,0),(1,0,0),90),
            "rear_horizontal":parts["rear_horizontal"].rotate((0,0,0),(1,0,0),90),
             "rear_vertical":parts["rear_vertical"].rotate((0,0,0),(1,0,0),90),
            "side_bezel":parts["side_bezel"],
            "side_reflector":parts["side_reflector"].rotate((0,0,0),(0,0,1),SIDE_ANGLE).rotate((0,0,0),(1,0,0),90)}


def generate():
    parts=assembly_parts()
    step=ROOT/"cad"/"parts"
    stl=ROOT/"print"/"stl"
    step.mkdir(parents=True,exist_ok=True)
    stl.mkdir(parents=True,exist_ok=True)
    for name,shape in print_orientation(parts).items():
        assert shape.isValid() and len(shape.Solids())==1,(name,len(shape.Solids()))
        bounds=shape.BoundingBox()
        on_bed=shape.translate((-bounds.xmin,-bounds.ymin,-bounds.zmin))
        stl_path=stl/(name+".stl")
        if name in {"signal_body","side_bezel","white_reflector"}:
            import trimesh
            shape.exportStl(str(stl_path),.035,.13)
            mesh=trimesh.load_mesh(stl_path)
            mesh.update_faces(mesh.area_faces>0)
            assert mesh.is_volume and mesh.body_count==1,(name,len(mesh.faces))
            rotate=trimesh.transformations.rotation_matrix
            if name=="white_reflector":
                mesh.apply_transform(rotate(radians(90),(1,0,0)))
            elif name=="side_bezel":
                mesh.apply_transform(rotate(radians(90),(1,0,0)) @ rotate(radians(SIDE_ANGLE),(0,0,1)))
            else:
                mesh.apply_transform(rotate(radians(-23.4),(0,0,1)) @ rotate(radians(90),(1,0,0)))
            mesh.apply_translation(-mesh.bounds[0])
            mesh.export(stl_path)
            assert trimesh.load_mesh(stl_path).is_volume
            bounds=mesh.bounds
            print(name,'print extent',(bounds[1]-bounds[0]).round(3),flush=True)
            continue
        if name=="lower_mast":
            import trimesh
            flipped=parts[name].rotate((0,0,0),(1,0,0),180)
            bb=flipped.BoundingBox()
            flipped.translate((-bb.xmin,-bb.ymin,-bb.zmin)).exportStl(str(stl_path),.035,.13)
            print_mesh=trimesh.load_mesh(stl_path)
            print_mesh.update_faces(print_mesh.area_faces>0)
            assert print_mesh.is_volume and print_mesh.body_count==1
            print_mesh.apply_transform(trimesh.transformations.rotation_matrix(3.141592653589793,(1,0,0)))
            print_mesh.apply_translation(-print_mesh.bounds[0])
            print_mesh.export(stl_path)
            exported=trimesh.load_mesh(stl_path)
            assert exported.is_volume and exported.body_count==1
        else:
            on_bed.exportStl(str(stl_path),.035,.13)
            if name in {"base_tray","base_lid","rear_horizontal","rear_vertical","front_bezel","side_bezel"}:
                import trimesh
                print_mesh=trimesh.load_mesh(stl_path)
                # Remove zero-area triangles created by STEP tessellation at cone apices.
                print_mesh.update_faces(print_mesh.area_faces>0)
                assert print_mesh.is_volume and print_mesh.body_count==1
                print_mesh.export(stl_path)
        print(name,*(round(n,3) for n in (bounds.xlen,bounds.ylen,bounds.zlen)),
              round(shape.Volume(),3),flush=True)
    assembly=cq.Assembly(name="Integral Arduino traffic signal")
    for name,shape in parts.items():
        color = (.94, .94, .92) if name in {"white_reflector","side_reflector"} else (.19, .24, .29)
        assembly.add(shape,name=name,color=cq.Color(*color))
    assembly.save(str(ROOT/"cad"/"traffic_signal.step"))
    return parts


if __name__=="__main__":
    generate()
