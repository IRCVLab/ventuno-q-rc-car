
"""Generate the printed parts and their assembled STEP in millimetres.

Installed coordinates: +X toward the road, +Y toward the vehicle, +Z up.
Run with CadQuery: python cad/model.py
"""
from math import cos, radians, sin
from pathlib import Path

import cadquery as cq


ROOT = Path(__file__).resolve().parents[1]
BASE_HEIGHT = 24
BASE_SEAM = 21.8
PCB_Z = 8.5
UNO_X, UNO_Y = 43.7, 30.9
UNO_HOLES = ((15.24,50.8),(13.97,2.54),(66.04,35.56),(66.04,7.62))
BASE_OUTLINE = [(-57,-25),(-54,-28),(43.5,-28),(46.5,-25),
                (46.5,31.5),(43.5,34.5),(-54,34.5),(-57,31.5)]


REAR = -14
FRONT = -4.2
FASCIA = 5.4
VISOR_TIP = 11.7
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
BEZEL_FRONT = 8.15
BEZEL_HOOD_DEPTH = 7.0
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


def footprint(inset, z0, z1):
    face=cq.Workplane("XY", origin=(0,0,z0)).polyline(BASE_OUTLINE).close()
    if inset:
        face=face.offset2D(-inset,kind="intersection")
    return face.extrude(z1-z0).val()


def tray_and_cover():
    tray=footprint(0,0,BASE_SEAM).cut(footprint(2.2,2.2,BASE_SEAM+.1))
    tray=tray.fuse(block(-27.75,-25.55,-24.6,30,2.1,7.8))
    # The rear brace rises clear of the horizontal PCB and battery.
    tower=y_z_section(-14,14,[(-28,2),(-24.4,2),(-24.4,25.5),
          (3.6,57.5),(3.6,76),(-17.8,76),(-17.8,56),(-28,37)])
    # Open-front socket avoids a poorly supported thin wall beside the catch.
    socket=block(-10.28,10.28,-14.32,4.1,50.5,76.2)
    wiring=block(-5.6,5.6,-29,-13.75,51,76.3)
    catch=front_profile([(7.30,49.1),(11.90,49.1),(11.90,52.0),
                         (10.86,54.49),(7.30,54.49)],-14.34,4.1)
    tray=tray.fuse(tower).cut(socket,wiring,catch)
    lip=front_profile([(10.52,61),(12.25,61),(12.25,76),(8.12,76),
                       (8.12,65.8)],.31,3.6)
    tray=tray.fuse(lip,lip.mirror("YZ"))
    for x in (-23.0,42.3):
        for y in (-20.6,29.1):
            tray=tray.fuse(disc(x,y,1.6,2.1,PCB_Z))
    tray=tray.cut(block(42.8,46.6,-14.1,-.25,9.7,22.0),
                  block(42.8,46.6,17.3,29.5,9.7,22.0))
    # The cap clicks onto the front rim. Its two leaf springs are part of the cap.
    lid=footprint(0,BASE_SEAM,BASE_HEIGHT).cut(block(-57.2,46.7,-28.2,-23.05,21.7,24.1))
    lid=lid.fuse(block(-52,43,-23.0,-20.8,20.65,22.0))
    lid=lid.cut(block(-14.6,14.6,-28.1,-18.55,20.55,24.15))
    for start in (-49,8):
        end=start+17.0
        lid=lid.cut(block(start+.6,end+.9,30.25,31.25,21.65,24.1),
                    block(end,end+1.1,30.25,34.6,21.65,24.1),
                    disc(start+.6,30.75,.5,21.65,24.1))
        toe=[(31.25,21.95),(32.05,21.95),(32.05,19.48),
             (32.50,19.0),(32.50,18.55),(31.25,17.92)]
        lid=lid.fuse(y_z_section(end-3.5,end-.15,toe))
        tray=tray.cut(block(end-3.9,end+.15,32.28,33.10,18.45,19.58))
    return tray.clean(),lid.clean()


def shade(x,z):
    angles=list(range(-5,186,5))
    outside=[(x+8.95*cos(radians(a)),z+8.95*sin(radians(a))) for a in angles]
    inside=[(x+6.55*cos(radians(a)),z+6.55*sin(radians(a))) for a in reversed(angles)]
    return front_profile(outside+inside,FASCIA-.28,VISOR_TIP)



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


def bezel_seats():
    # The dark stops locate the sheet and the cover without covering the apertures.
    rails=[
        block(158.0,244.0,5.12,BEZEL_BACK,178.6,180.65),
        block(158.0,244.0,5.12,BEZEL_BACK,199.35,201.05),
        block(157.80,158.85,5.12,BEZEL_BACK,180.55,199.45),
        block(243.15,244.20,5.12,BEZEL_BACK,180.55,199.45),
    ]
    return rails


def bezel_snap_geometry():
    # Long slotted leaves flex outwards in the bed plane. The lower leaf is mirrored.
    slot=block(182,201.65,REAR-.2,5.50,201.25,202.57)
    slot=slot.fuse(axis_cylinder(182,201.91,.66,REAR-.2,5.50),
                   block(201.25,202.67,REAR-.2,5.50,201.25,205.2))
    hook=y_z_section(197.00,200.97,[(3.15,202.58),(3.15,204.99),
        (5.50,206.74),(9.36,206.74),(9.58,205.97),(8.54,203.83),
        (7.86,203.83),(6.60,204.60),(5.50,204.60)])
    return (slot,slot.mirror("XY",(0,0,190))), (hook,hook.mirror("XY",(0,0,190)))


def front_bezel():
    plate=front_profile(corners(86.8,28.44,2.5,201,190),BEZEL_BACK,BEZEL_FRONT)
    notch=block(196.68,201.29,6.98,BEZEL_FRONT+.18,203.59,205.08)
    holes=[]
    hoods=[]
    for tag,x,z in LED_STATIONS[:4]:
        if tag=="left_green":
            sections=[cq.Wire.makePolygon([cq.Vector(u,y,v) for u,v in arrow_points(x,z,1,s)],
                      close=True) for y,s in ((BEZEL_BACK-.05,.57),(BEZEL_FRONT+.06,.61))]
            holes.append(cq.Solid.makeLoft(sections,ruled=True))
        else:
            holes.append(axis_cone(x,z,5.82,6.27,BEZEL_BACK-.05,BEZEL_FRONT+.06))
        angles=list(range(9,172,6))
        outer=[(x+8.75*cos(radians(a)),z+8.75*sin(radians(a))) for a in angles]
        inner=[(x+6.70*cos(radians(a)),z+6.70*sin(radians(a))) for a in reversed(angles)]
        hoods.append(front_profile(outer+inner,BEZEL_FRONT-.14,BEZEL_FRONT+BEZEL_HOOD_DEPTH))
    return plate.fuse(*hoods).cut(notch,notch.mirror("XY",(0,0,190)),*holes).clean()


def white_reflector():
    wells=[axis_cylinder(x,z,TUBE_RADIUS,REFLECTOR_REAR,REFLECTOR_FACE)
           for _,x,z in LED_STATIONS[:4]]
    webs=[block(x-2.2,x+2.2,REFLECTOR_REAR,REFLECTOR_FACE,188.1,191.9)
          for x in (181,201,221)]
    ear=profile([(167.15,REFLECTOR_REAR),(169.15,REFLECTOR_REAR),(169.15,-5.86),
                 (162.46,-5.86),(162.46,-6.35)],182.7,187.0)
    ears=(ear,ear.mirror("YZ",(201,0,0)))
    return wells[0].fuse(*wells[1:],*webs,*ears).cut(
        *(tube_cut(x,z) for _,x,z in LED_STATIONS[:4])).clean()


def side_turn(shape):
    return shape.rotate((0,0,0),(0,0,1),-SIDE_ANGLE).translate((2,1.2,0))


def reflector_latch_cut():
    left=block(158.85,160.12,REAR-.2,5.52,181.9,196.75)
    left=left.fuse(axis_cylinder(159.485,196.75,.635,REAR-.2,5.52),
                   block(158.85,162.7,REAR-.2,5.52,181.32,182.69))
    return left,left.mirror("YZ",(201,0,0))


def signal_body():
    pole=[(-10,54),(7.45,54),(7.45,51.1),(9.18,51.1),(10.82,53.6),
          (10,54.2),(10,76),(13,76),(13,79),(10,82),(10,158),
          (32,180),(HORIZONTAL_X-35,180),(HORIZONTAL_X-35,200),(-7,200),(-10,197),
          (-10,82),(-13,79),(-13,76),(-10,76)]
    body=front_profile(pole,REAR,FRONT)
    foot=front_profile([p for p in pole[:10]]+[(-10,82),(-13,79),(-13,76),(-10,76)],REAR,0)
    body=body.fuse(foot)
    body=body.fuse(front_profile(corners(88,30,2.6,HORIZONTAL_X,190),REAR,FASCIA))
    # Open rear U-shaped routes have sloping roofs in the saved bed direction.
    spine=[(-5.45,-14.3), (5.45,-14.3), (5.45,-13.60),
           (.20,-8.82),(-.20,-8.82),(-5.45,-13.60)]
    wire=cq.Wire.makePolygon([cq.Vector(x,y,84.8) for x,y in spine],close=True)
    vertical=cq.Solid.extrudeLinear(wire,[],(0,0,110.7))
    lower_spine=[(-5.45,-14.3),(3.18,-14.3),(3.18,-13.60),
                 (-.82,-8.82),(-1.22,-8.82),(-5.45,-13.60)]
    low_wire=cq.Wire.makePolygon([cq.Vector(x,y,50.7) for x,y in lower_spine],close=True)
    lower=cq.Solid.extrudeLinear(low_wire,[],(0,0,34.40))
    route=[(-14.3,184.55),(-13.6,184.55),(-8.82,189.80),
           (-8.82,190.20),(-13.6,195.45),(-14.3,195.45)]
    horizontal=y_z_section(-.30,HORIZONTAL_X+40,route)
    # Route breaks leave opaque stock between the lit arrow chambers and the rear groove.
    horizontal=horizontal.cut(block(HORIZONTAL_X-20,HORIZONTAL_X+.3,-15,1,181.0,199.0))
    vertical=vertical.cut(block(-8,8,-15,1,86.9,100.4))
    body=body.cut(vertical,lower,horizontal)
    # Rounded root of the removable mast-foot snap.
    body=body.cut(block(5.35,7.45,REAR-.2,.2,50.7,80.2),
                  axis_cylinder(6.4,80.2,1.05,REAR-.3,.3))
    vertical=front_profile(corners(30,68,2.6,0,114),-22,FASCIA)
    vertical=vertical.fuse(*(shade(x,z) for _,x,z in LED_STATIONS[4:]))
    side_cuts=[direction_cuts(tag,x,z) if arrow_direction(tag) else round_cuts(x,z)
               for tag,x,z in LED_STATIONS[4:]]
    head=side_turn(vertical).intersect(block(-40,40,REAR,23,79.8,148.2))
    body=body.fuse(head)
    pocket=block(162.25,239.75,REFLECTOR_REAR-.22,5.55,181.05,198.95)
    ports=[axis_cone(x,z,3.36,3.28,REAR-.15,REFLECTOR_REAR) for _,x,z in LED_STATIONS[:4]]
    spring=profile([(162.12,-6.10),(163.07,-4.91),(163.07,-4.24),
                    (162.12,-3.14)],183.0,186.2)
    bezel_slots,bezel_hooks=bezel_snap_geometry()
    body=body.fuse(*bezel_seats()).cut(pocket,*ports,*reflector_latch_cut(),*bezel_slots)
    body=body.fuse(spring,spring.mirror("YZ",(201,0,0)),*bezel_hooks)
    return body.cut(*(side_turn(c) for c in side_cuts)).clean()


def power_reference():
    pack=profile(corners(26.5,48.5,1.5,-41.4,-.2),2.2,19.7)
    snap=block(-54.0,-28.8,24.1,29.6,2.25,19.4)
    steel=block(-22,40,-17,26,2.2,7.2)
    return pack,snap,steel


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
    return tuple(shape.translate((UNO_X,UNO_Y,0)) for shape in (pcb,usb,dc,*headers,*icsp))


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
    tray,lid=tray_and_cover()
    return {"signal_body":signal_body(),"base_tray":tray,"base_lid":lid,
            "white_reflector":white_reflector(),"front_bezel":front_bezel()}


def print_orientation(parts):
    body=parts["signal_body"].rotate((0,0,0),(1,0,0),90).rotate((0,0,0),(0,0,1),-23.4)
    lid=parts["base_lid"].rotate((0,0,0),(1,0,0),180)
    reflector=parts["white_reflector"].rotate((0,0,0),(1,0,0),90)
    return {"signal_body":body,"base_tray":parts["base_tray"],"base_lid":lid,
            "white_reflector":reflector,
            "front_bezel":parts["front_bezel"].rotate((0,0,0),(1,0,0),90)}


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
        cq.exporters.export(parts[name],str(step/(name+".step")))
        on_bed.exportStl(str(stl/(name+".stl")),.035,.13)
        print(name,*(round(n,3) for n in (bounds.xlen,bounds.ylen,bounds.zlen)),
              round(shape.Volume(),3),flush=True)
    assembly=cq.Assembly(name="Integral Arduino traffic signal")
    for name,shape in parts.items():
        color = (.94, .94, .92) if name == "white_reflector" else (.19, .24, .29)
        assembly.add(shape,name=name,color=cq.Color(*color))
    assembly.save(str(ROOT/"cad"/"traffic_signal.step"))
    return parts


if __name__=="__main__":
    generate()
