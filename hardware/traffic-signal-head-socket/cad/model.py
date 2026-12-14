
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
MAST_Y = -13.5
MAST_RADIUS = 10.25
BASE_COLUMN_RADIUS = MAST_RADIUS
TENON_BACK = -12.05
TENON_FRONT = -8.55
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
BEZEL_FRONT = 8.15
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


def footprint(inset, z0, z1):
    face=cq.Workplane("XY", origin=(0,0,z0)).polyline(BASE_OUTLINE).close()
    if inset:
        face=face.offset2D(-inset,kind="intersection")
    return face.extrude(z1-z0).val()


def tray_and_cover():
    tray=footprint(0,0,BASE_SEAM).cut(footprint(2.2,2.2,BASE_SEAM+.1))
    tray=tray.fuse(block(-27.75,-25.55,-24.6,30,2.1,7.8))
    # The slim collar has independent forward key and rear cable passages.
    collar=disc(0,MAST_Y,BASE_COLUMN_RADIUS,23.66,76)
    anchor=y_z_section(-3.30,3.30,[(-28,14.2),(-25.7,14.2),(-25.7,17.0),
          (-22.0,21.1),(-19.6,23.88),(-19.7,24.02),(-28,21.5)])
    socket=block(-5.90,5.87,TENON_BACK-.24,TENON_FRONT+.22,51.75,76.22)
    wiring=y_z_section(-3.52,3.52,[(CABLE_DROP_BACK,20.68),(CABLE_DROP_FRONT,20.68),
          (CABLE_DROP_FRONT,76.30),(CABLE_DROP_BACK,76.30)])
    catch=front_profile([(5.67,51.65),(6.49,51.65),(6.49,53.92),
                         (6.25,54.56),(5.67,54.56)],TENON_BACK-.23,-9.23)
    # A small accessible port presses the leaf inward.
    release=y_z_section(5.72,10.9,[(-12.12,51.27),(-9.32,51.27),(-9.32,52.80),
                                  (-10.72,54.19),(-12.12,52.80)])
    hollow=disc(0,MAST_Y,7.45,21.09,38).fuse(
        cq.Solid.makeCone(7.45,3.4,8.5,(0,MAST_Y,37.99)))
    tray=tray.fuse(collar,anchor).cut(socket,wiring,catch,release,hollow)
    for x in (-23.0,42.3):
        for y in (-20.6,29.1):
            tray=tray.fuse(disc(x,y,1.6,2.1,PCB_Z))
    tray=tray.cut(block(42.8,46.6,-14.1,-.25,9.7,22.0),
                  block(42.8,46.6,17.3,29.5,9.7,22.0))
    # The cap clicks onto the front rim. Its two leaf springs are part of the cap.
    lid=footprint(0,BASE_SEAM,BASE_HEIGHT).cut(block(-57.2,46.7,-28.2,-23.05,21.7,24.1))
    lid=lid.fuse(block(-52,43,-23.0,-20.8,20.65,22.0))
    lid=lid.cut(disc(0,MAST_Y,BASE_COLUMN_RADIUS+.35,20.55,24.15),
                block(-3.3,3.3,-28.1,MAST_Y-12.8,20.55,24.15))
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


def face_optics(stations, back, front):
    holes=[]
    hoods=[]
    for tag,x,z in stations:
        sign=arrow_direction(tag)
        if sign:
            sections=[cq.Wire.makePolygon([cq.Vector(u,y,v) for u,v in arrow_points(x,z,sign,scale)],
                      close=True) for y,scale in ((back-.05,.57),(front+.06,.61))]
            holes.append(cq.Solid.makeLoft(sections,ruled=True))
        else:
            holes.append(axis_cone(x,z,5.82,6.27,back-.05,front+.06))
        angles=list(range(9,172,6))
        outer=[(x+8.75*cos(radians(a)),z+8.75*sin(radians(a))) for a in angles]
        inner=[(x+6.70*cos(radians(a)),z+6.70*sin(radians(a))) for a in reversed(angles)]
        hoods.append(front_profile(outer+inner,front-.14,front+BEZEL_HOOD_DEPTH))
    return holes,hoods


def bezel_notch():
    return block(196.68,201.29,6.98,BEZEL_FRONT+.18,203.59,205.08)


def front_bezel():
    plate=front_profile(corners(86.8,28.44,2.5,201,190),BEZEL_BACK,BEZEL_FRONT)
    notch=bezel_notch()
    holes,hoods=face_optics(LED_STATIONS[:4],BEZEL_BACK,BEZEL_FRONT)
    return plate.fuse(*hoods).cut(notch,notch.mirror("XY",(0,0,190)),*holes).clean()


def onto_side_face(shape):
    return shape.translate((-201,SIDE_BEZEL_BACK-BEZEL_BACK,-190)).rotate(
        (0,0,0),(0,1,0),90).translate((0,0,SIDE_CENTER_Z))


def side_bezel():
    plate=front_profile(corners(28.44,66.8,2.5,0,SIDE_CENTER_Z),SIDE_BEZEL_BACK,SIDE_BEZEL_FRONT)
    notch=bezel_notch()
    notches=[onto_side_face(shape) for shape in (notch,notch.mirror("XY",(0,0,190)))]
    holes,hoods=face_optics(LED_STATIONS[4:],SIDE_BEZEL_BACK,SIDE_BEZEL_FRONT)
    return side_turn(plate.fuse(*hoods).cut(*notches,*holes).clean())


def side_paper():
    return side_turn(block(-9.2,9.2,SIDE_PAPER_BACK,
                          SIDE_PAPER_BACK+PAPER_THICKNESS,83.6,144.4))


def side_reflector():
    lenses=[(x,z) for _,x,z in LED_STATIONS[4:]]
    wells=[axis_cylinder(x,z,TUBE_RADIUS,SIDE_REFLECTOR_BACK,SIDE_REFLECTOR_FACE) for x,z in lenses]
    bridges=[block(-2.15,2.15,SIDE_REFLECTOR_BACK,SIDE_REFLECTOR_FACE,z-2.3,z+2.3)
             for z in (104,124)]
    interiors=[axis_cone(x,z,5.57,TUBE_MOUTH,SIDE_REFLECTOR_BACK-.07,SIDE_REFLECTOR_FACE+.04)
               for x,z in lenses]
    return side_turn(wells[0].fuse(*wells[1:],*bridges).cut(*interiors).clean())


def side_bezel_socket():
    # A tapered flange grows from the round side body to the rectangular optical face.
    sections=[cq.Wire.makePolygon([cq.Vector(x,y,z) for x,z in corners(width,height,2.5,0,SIDE_CENTER_Z)],
               close=True) for y,width,height in ((-.35,27.0,66.9),(5.40,29.7,68.0),(SIDE_BEZEL_BACK,29.4,67.5))]
    seat=cq.Solid.makeLoft(sections,ruled=True)
    slots,hooks=bezel_snap_geometry()
    trim=block(-18,18,-.45,8.58,89,140)
    slots=[slot.fuse(slot.translate((0,.76,0))).intersect(trim)
           for slot in (onto_side_face(source) for source in slots)]
    # Clear the backs of the two leaves where the round housing crosses their span.
    flex=y_z_section(11.23,17.2,[(5.11,112.30),(5.89,112.30),(5.89,132.90),
                                (5.66,133.25),(5.34,133.25),(5.11,132.90)])
    # The first cavity seats the white insert; the shallow rebate locates one diffuser strip.
    insert=block(-8.65,8.65,SIDE_REFLECTOR_BACK-.08,SIDE_BEZEL_BACK+.04,85.32,142.68)
    paper=block(-9.34,9.34,SIDE_REFLECTOR_FACE-.02,SIDE_BEZEL_BACK+.08,83.46,144.54)
    return side_turn(seat.fuse(*(onto_side_face(hook) for hook in hooks))), [
        side_turn(tool) for tool in (*slots,flex,flex.mirror("YZ"),insert,paper)]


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
    angle=radians(SIDE_ANGLE)
    local_axis=FASCIA-SIDE_FACE_DEPTH
    return shape.rotate((0,0,0),(0,0,1),-SIDE_ANGLE).translate(
        (-local_axis*sin(angle),MAST_Y-local_axis*cos(angle),0))


def side_housing():
    # Turn a round body around the mast axis; only the lens bank and service cover are flat.
    sleeve=disc(0,MAST_Y,SIDE_COLUMN_RADIUS,79.8,148.2)
    sleeve=sleeve.intersect(block(-30,30,MAST_BACK,24,79.78,148.24))
    fascia=side_turn(block(-28,28,-40,FASCIA,79.7,148.3))
    sleeve=sleeve.intersect(fascia)
    return sleeve


def reflector_latch_cut():
    left=block(158.85,160.12,REAR-.2,5.52,181.9,196.75)
    left=left.fuse(axis_cylinder(159.485,196.75,.635,REAR-.2,5.52),
                   block(158.85,162.7,REAR-.2,5.52,181.32,182.69))
    return left,left.mirror("YZ",(201,0,0))


def mast_sweep(radius, square=False):
    # The diamond-shaped wireway has sloping roofs in the print orientation.
    if square:
        section = cq.Wire.makePolygon([
            cq.Vector(x,y,BEND_Z) for x,y in
            ((-radius,MAST_Y),(0,MAST_Y-radius),(radius,MAST_Y),(0,MAST_Y+radius))
        ],close=True)
    else:
        section = cq.Wire.makeCircle(radius,(0,MAST_Y,BEND_Z),(0,0,1))
    start = 75.96 if square else 76.0
    straight = cq.Solid.extrudeLinear(section.translate((0,0,start-BEND_Z)),[],
                                      (0,0,BEND_Z-start))
    bend = cq.Solid.revolve(section,[],90,(BEND_RADIUS,MAST_Y,BEND_Z),
                            (BEND_RADIUS,MAST_Y+1,BEND_Z))
    end = section.rotate((BEND_RADIUS,MAST_Y,BEND_Z),
                         (BEND_RADIUS,MAST_Y+1,BEND_Z),90)
    arm = cq.Solid.extrudeLinear(end,[],(168-BEND_RADIUS,0,0))
    return straight.fuse(bend,arm).clean()


def service_tool_slot(cx,cz,w):
    # The notch opens onto the solid rebate beside the cable compartment.
    edge=cx-w/2
    back=MAST_BACK-1.50 if w < 30 else MAST_BACK-.13
    return block(edge-.1,edge+2.10,back,MAST_BACK+2.70,cz-3.3,cz+3.3)


def service_latch_span(cx,w):
    if w < 30:
        return cx-7.9,cx-3.9
    return cx-4,cx+4


def service_lid(cx,cz,w,h):
    back=MAST_BACK-1.37 if w < 30 else MAST_BACK
    face=front_profile(corners(w-1.92,h-1.92,2.0,cx,cz),back,MAST_BACK+1.98)
    face=face.cut(service_tool_slot(cx,cz,w))
    if w < 30:
        # Clear the rear edge of the green LED while keeping an opaque skin.
        relief=front_profile(corners(1.62,2.9,.25,10.70,86.90),-21.10,-20.28)
        face=face.cut(relief)
        shield=front_profile(corners(3.75,6.7,.52,12.0,87.1),back,-22.44)
        face=face.fuse(shield)
    # The paired cantilevers deflect into the service compartment on entry.
    top=cz+h/2-3.2
    x0,x1=service_latch_span(cx,w)
    finger=y_z_section(x0,x1,[
        (-20.86,top-2.65),(-20.86,top-.25),(-17.88,top-.25),
        (-17.24,top+.24),(-16.7,top+.24),(-15.47,top-.32),(-15.47,top-2.37),
        (-19.35,top-2.60)])
    return face.fuse(finger,finger.mirror("XY",(0,0,cz))).clean()


def service_box(cx,cz,w,h):
    outer=front_profile(corners(w,h,2.6,cx,cz),MAST_BACK,REAR+.12)
    seat=front_profile(corners(w-1.58,h-1.58,2.0,cx,cz),MAST_BACK-.2,MAST_BACK+2.04)
    # Taper the open wiring compartment into the LED seats. Its roof builds as a short bridge.
    back=corners(w-3.3,h-3.3,1.3,cx,cz)
    front=(corners(10.4,h-6.4,1.1,-5.4,cz) if w < 30
           else corners(w-8.6,6.0,1.1,cx,cz))
    throat_y=-9.0 if w < 30 else -10.0
    sections=[cq.Wire.makePolygon([cq.Vector(x,y,z) for x,z in section],close=True)
              for section,y in ((back,MAST_BACK+2.0),(front,throat_y))]
    chamber=cq.Solid.makeLoft(sections,ruled=True)
    edge=cx-w/2
    backing=profile([(edge-.2,MAST_BACK+1.9),(edge+3.25,MAST_BACK+1.9),
                     (edge+3.25,MAST_BACK+2.8),(edge+2.10,MAST_BACK+3.95),
                     (edge-.2,MAST_BACK+3.95)],cz-4.3,cz+4.3)
    chamber=chamber.cut(backing)
    top=cz+h/2-3.2
    x0,x1=service_latch_span(cx,w)
    if w < 30:
        catch_rail=y_z_section(x0-.65,x1+.65,[
            (MAST_BACK+2,top+2.38),(-17.95,top-.03),(-15.1,top-.03),
            (-14.75,top+.42),(-14.75,top+2.64),(MAST_BACK+2,top+2.64)])
        chamber=chamber.cut(catch_rail,catch_rail.mirror("XY",(0,0,cz)))
    clearance=.66 if w < 30 else .27
    socket=block(x0-clearance,x1+clearance,MAST_BACK+1.96,-15.1,top-3.0,top+.012)
    detent=block(x0-clearance,x1+clearance,-17.57,-16.05,top-.04,top+.43)
    return outer, (seat,chamber,socket,socket.mirror("XY",(0,0,cz)),
                   detent,detent.mirror("XY",(0,0,cz)),service_tool_slot(cx,cz,w))


def signal_body():
    # One front key carries the pole; cables run behind the key.
    tenon=block(-5.62,5.56,TENON_BACK,TENON_FRONT,52.05,80.1)
    toe=front_profile([(5.47,51.85),(5.56,51.85),(6.22,53.33),
                       (6.22,54.26),(5.48,54.63)],TENON_BACK,-9.48)
    flex=block(2.24,3.42,TENON_BACK-.15,TENON_FRONT+.15,51.5,71.45)
    flex=flex.fuse(axis_cylinder(2.83,71.45,.59,TENON_BACK-.15,TENON_FRONT+.15))
    base_foot=tenon.fuse(toe).cut(flex)
    tube=mast_sweep(MAST_RADIUS).intersect(block(-40,180,MAST_BACK,14,75,210))
    shoulder=disc(0,MAST_Y,BASE_COLUMN_RADIUS,76.22,80.3).intersect(
        block(-17,17,MAST_BACK,6,76.1,80.4))
    body=base_foot.fuse(tube,shoulder,front_profile(corners(88,30,2.6,HORIZONTAL_X,190),REAR,FASCIA))
    lower=y_z_section(-3.20,3.20,[(-19.12,75.83),(-14.53,75.83),(-12.7,82.1),
                      (-12.7,84.5),(-17.15,85.2),(-19.12,80.0)])
    side_cuts=[direction_cuts(tag,x,z) if arrow_direction(tag) else round_cuts(x,z)
               for tag,x,z in LED_STATIONS[4:]]
    services=[service_box(*spec) for spec in REAR_COVERS]
    side_seat, side_seat_cuts = side_bezel_socket()
    body=body.fuse(side_housing(),side_seat,services[0][0])
    # Hollow junctions open only into the two covered LED compartments and the base.
    cable=mast_sweep(CABLE_RADIUS,True)
    arrow_leads=front_profile(corners(6.7,6.0,.8,12.0,86.1),-20.88,-17.22)
    arrow_leads=arrow_leads.intersect(disc(0,MAST_Y,SIDE_COLUMN_RADIUS-2.0,82.9,89.3))
    body=body.cut(cable,lower,arrow_leads,*(cut for _,cuts in services for cut in cuts))
    pocket=block(162.25,239.75,REFLECTOR_REAR-.22,5.55,181.05,198.95)
    ports=[axis_cone(x,z,3.36,3.28,REAR-.15,REFLECTOR_REAR) for _,x,z in LED_STATIONS[:4]]
    spring=profile([(162.12,-6.10),(163.07,-4.91),(163.07,-4.24),
                    (162.12,-3.14)],183.0,186.2)
    bezel_slots,bezel_hooks=bezel_snap_geometry()
    body=body.fuse(*bezel_seats()).cut(pocket,*ports,*reflector_latch_cut(),*bezel_slots)
    body=body.fuse(spring,spring.mirror("YZ",(201,0,0)),*bezel_hooks)
    # A shallow seat lets the edge of the rear cover screen the green LED.
    rear_shield_seat=front_profile(corners(4.09,7.04,.52,12.0,87.1),MAST_BACK-.07,-22.36)
    return body.cut(rear_shield_seat,*side_seat_cuts,*(side_turn(c) for c in side_cuts)).clean()


def in_battery_bay(shape):
    return shape.rotate((0,0,0),(0,0,1),180).translate((-109.0,7.0,0))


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
    def case_solid(name):
        return cq.importers.importStep(str(ROOT/"cad"/"parts"/(name+".step"))).solids().val()
    tray,lid,mast=case_solid("base_tray"),case_solid("base_lid"),case_solid("lower_mast")
    return {"signal_body":case_solid("signal_body"),"base_tray":tray,"base_lid":lid,"lower_mast":mast,
            "white_reflector":white_reflector(),"front_bezel":front_bezel(),
             "rear_horizontal":service_lid(*REAR_COVERS[0]),"rear_vertical":service_lid(*REAR_COVERS[1]),
            "side_bezel":side_bezel(),"side_reflector":side_reflector()}


def print_orientation(parts):
    body=parts["signal_body"]
    lid=parts["base_lid"]
    mast=parts["lower_mast"]
    reflector=parts["white_reflector"].rotate((0,0,0),(1,0,0),90)
    return {"signal_body":body,"base_tray":parts["base_tray"],"base_lid":lid,"lower_mast":mast,
            "white_reflector":reflector,
            "front_bezel":parts["front_bezel"].rotate((0,0,0),(1,0,0),90),
            "rear_horizontal":parts["rear_horizontal"].rotate((0,0,0),(1,0,0),90),
             "rear_vertical":parts["rear_vertical"].rotate((0,0,0),(1,0,0),90),
            "side_bezel":parts["side_bezel"].rotate((0,0,0),(0,0,1),SIDE_ANGLE).rotate((0,0,0),(1,0,0),90),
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
        step_path=step/(name+".step")
        if name not in {"base_tray","base_lid","lower_mast","signal_body"}:
            cq.exporters.export(parts[name],str(step_path))
        stl_path=stl/(name+".stl")
        if name=="signal_body":
            import trimesh
            shape.exportStl(str(stl_path),.035,.13)
            mesh=trimesh.load_mesh(stl_path)
            mesh.update_faces(mesh.area_faces>0)
            assert mesh.is_volume and mesh.body_count==1,(name,len(mesh.faces))
            rotate=trimesh.transformations.rotation_matrix
            mesh.apply_transform(rotate(-23.4*3.141592653589793/180,(0,0,1)) @ rotate(3.141592653589793/2,(1,0,0)))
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
            if name in {"base_tray","base_lid"}:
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

