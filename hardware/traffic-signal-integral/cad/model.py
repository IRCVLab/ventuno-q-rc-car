
"""Generate the printed parts and their assembled STEP in millimetres.

Installed coordinates: +X toward the road, +Y toward the vehicle, +Z up.
Run with CadQuery: python cad/model.py
"""
from math import cos, radians, sin
from pathlib import Path

import cadquery as cq


ROOT = Path(__file__).resolve().parents[1]
BASE_HEIGHT = 76
BASE_SEAM = 21
TRAY_TOP = 29
PCB_Z = 35.4
UNO_X, UNO_Y = -29.1, -21.0
DC_Y = -13.2
UNO_HOLES = ((15.24, 50.8), (13.97, 2.54), (66.04, 35.56), (66.04, 7.62))
BASE_OUTLINE = [(-34, -22), (-31, -25), (39, -25), (48, -9),
                (48, 33), (45, 36), (-31, 36), (-34, 33)]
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
PAPER_STOP_X = 160.6
PAPER_LENGTH = 88
PAPER_HEIGHT = 18.4
REFLECTOR_REAR = -2.5
REFLECTOR_FACE = 7.12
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
    tray=footprint(0,0,BASE_SEAM).fuse(footprint(2.7,BASE_SEAM-.2,TRAY_TOP))
    tray=tray.cut(footprint(5.4,2.8,TRAY_TOP+1))
    tray=tray.fuse(block(-28.75,38,7.5,9.5,2.6,12.8))
    # Fixed seats touch the PCB edges and leave a clear path over both compartments.
    seats=(
        (-23,-15,-22.1,-19.75),
        (23,31,-22.1,-19.75),
        (-23,-15,30.8,33.0),
        (23,31,30.8,33.0),
    )
    for x0,x1,y0,y1 in seats:
        tray=tray.fuse(block(x0,x1,y0,y1,28.75,PCB_Z))
    # Side stops and a short front fence locate the board without covering the tray.
    tray=tray.fuse(block(-31.25,-29.36,-4.5,4.5,28.65,PCB_Z+2.15))
    east=[(42.8,27.2),(45.1,27.2),(45.1,36.4),(39.78,36.4),(39.78,35.35),(42.8,32.30)]
    wire=cq.Wire.makePolygon([cq.Vector(x,-3,z) for x,z in east],close=True)
    tray=tray.fuse(cq.Solid.extrudeLinear(wire,[],(0,6,0)))
    tray=tray.fuse(block(-23,-15,-22.10,-21.25,PCB_Z-.2,PCB_Z+1.65))

    lid=footprint(0,BASE_SEAM,BASE_HEIGHT).cut(footprint(2.4,BASE_SEAM-.2,72.6))
    lid=lid.fuse(block(-14,14,-17.6,3.5,54,BASE_HEIGHT))
    lid=lid.cut(block(-10.28,10.28,-14.32,.28,53.5,BASE_HEIGHT+1))
    lid=lid.cut(block(-5.5,5.5,-20.4,-13.75,53.5,BASE_HEIGHT+1))
    # Open-bottom side cutouts give both plugs straight access.
    lid=lid.cut(block(-35,-31,UNO_Y+38.1-10.2,UNO_Y+38.1+10.2,BASE_SEAM-.2,53.0))
    lid=lid.cut(block(-35,-31,DC_Y-8.0,DC_Y+8.0,BASE_SEAM-.2,52.0))
    tray=tray.cut(block(-35,-28.3,DC_Y-2.6,DC_Y+2.6,24.6,TRAY_TOP+.2))
    for x in (-9,-3,3,9):
        lid=lid.cut(block(x-1.13,x+1.13,32,37,BASE_SEAM-.2,40.6))
    # The lid holds the board against the edge seats and gives tool-free service.
    for x,y in ((-19,-20.8),(27,-20.8),(-19,32.04),(27,32.04)):
        lid=lid.fuse(block(x-2.05,x+2.05,y-.88,y+.88,37.18,72.85))
    # Integral lid catches, open from the seam and accessible from both sides.
    for outer,sign in ((-25,-1),(36,1)):
        def inside(d):
            return outer-sign*d
        catch=sorted((inside(3.66),inside(2.45)))
        backing=[(inside(d),z) for d,z in ((5.20,21.4),(5.40,21.4),(5.76,21.8),
                                                   (5.76,29),(5.20,29))]
        tray=tray.fuse(y_z_section(18.5,27.5,backing))
        tray=tray.cut(block(19.0,27.0,*catch,24.35,27.55))
        pry=sorted((inside(1.05),inside(-.4)))
        tray=tray.cut(block(17.1,29.0,*pry,18.4,BASE_SEAM+.1))
        relief=sorted((inside(2.75),inside(-.3)))
        for x in (13.8,32.2):
            lid=lid.cut(block(x-.95,x+.95,*relief,BASE_SEAM-.5,52.75))
            lid=lid.cut(cq.Solid.makeCylinder(.95,relief[1]-relief[0],(x,relief[0],52.75),(0,1,0)))
        teeth=[(inside(d),z) for d,z in ((2.2,27.95),(3.0,27.05),(3.5,27.05),
                                            (3.5,26.05),(2.2,24.55))]
        lid=lid.fuse(y_z_section(19.45,26.55,teeth))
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
    body_cross=[(-2.82,-7.0),(2.82,-7.0),(2.82,-.80),(2.48,-.18),(2.48,.10),
                (2.82,.52),(2.82,.88),(0,5.96),(-2.82,.88),
                (-2.82,.52),(-2.48,.10),(-2.48,-.18),(-2.82,-.80)]
    flange_cross=[(-3.23,-7.0),(3.23,-7.0),(3.23,1.03),(0,6.74),(-3.23,1.03)]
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
    mouth=axis_cylinder(x,z,LED_ENTRY/2,REAR-1,-9.02)
    flange=axis_cone(x,z,LED_ENTRY/2,LED_FLANGE/2,-9.04,LED_SEAT_Y)
    transition=axis_cone(x,z,LED_FLANGE/2,LED_BORE/2,LED_SEAT_Y-.004,-7.9)
    bore=axis_cylinder(x,z,LED_BORE/2,-7.905,-2.4)
    flare=axis_cone(x,z,LED_BORE/2,5.55,-2.405,FASCIA+.35)
    return mouth.fuse(flange,transition,bore,flare).clean()


def horizontal_optics():
    cuts = []
    for tag, x, z in LED_STATIONS[:4]:
        if arrow_direction(tag):
            cuts.append(direction_cuts(tag, x, z))
            continue
        aperture = round_cuts(x, z)
        # Start inside the existing front flare to avoid a ridge in the light well.
        lip = axis_cone(x, z, 5.48, 5.80, 5.6, REFLECTOR_FACE + .45)
        cuts.append(aperture.fuse(lip).clean())
    return cuts


def paper_guides():
    lower = [(5.15, 177.2), (8.95, 177.2), (8.95, 182.15),
             (6.95, 180.6), (5.15, 180.6)]
    upper = [(y, 380 - z) for y, z in lower]
    end_stop = block(159.3, PAPER_STOP_X, 5.18, 7.9, 183.4, 196.6)
    visor = y_z_section(159.8, 243.6, [(5.15, 200), (8.9, 199.95),
                         (VISOR_TIP, 201.05), (VISOR_TIP, 203.2), (5.15, 203.2)])
    return y_z_section(158.8, 245, lower).fuse(
        y_z_section(158.8, 245, upper), end_stop, visor)


def white_reflector():
    insert = block(161.45, 241.3, REFLECTOR_REAR, REFLECTOR_FACE, 182.35, 197.65)
    # Side ramps grip the recess after passing the narrower paper guide opening.
    left = [(161.50, -.6), (161.13, 1.2), (161.13, 2.8), (161.50, 3.45)]
    right = [(402.75 - x, y) for x, y in left]
    ribs = [profile(side, z, z + 1.9) for z in (186.2, 191.9) for side in (left, right)]
    # These dividers bow the sheet slightly against both guide lips.
    divider = [(7.04, 182.35), (7.40, 184.0), (7.60, 188.0), (7.60, 192.0),
               (7.40, 196.0), (7.04, 197.65)]
    walls = [y_z_section(x - 1.05, x + 1.05, divider) for x in (181, 201, 221)]
    return insert.fuse(*ribs, *walls).cut(*horizontal_optics()).clean()


def signal_body():
    pole=[(-10,54),(7.45,54),(7.45,51.1),(9.18,51.1),(10.82,53.6),
          (10,54.2),(10,76),(13,76),(13,79),(10,82),(10,158),
          (32,180),(HORIZONTAL_X-35,180),(HORIZONTAL_X-35,200),(-7,200),(-10,197),
          (-10,82),(-13,79),(-13,76),(-10,76)]
    body=front_profile(pole,REAR,FRONT)
    foot=front_profile([p for p in pole[:10]]+[(-10,82),(-13,79),(-13,76),(-10,76)],REAR,0)
    body=body.fuse(foot)
    for dims in ((88,30,2.6,HORIZONTAL_X,190),(30,68,2.6,0,114)):
        body=body.fuse(front_profile(corners(*dims),REAR,FASCIA))
    body=body.fuse(*(shade(x,z) for _,x,z in LED_STATIONS[4:]))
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
    cuts=[direction_cuts(tag,x,z) if arrow_direction(tag) else round_cuts(x,z)
          for tag,x,z in LED_STATIONS[4:]]
    pocket = block(161.20, 241.55, REFLECTOR_REAR - .06, 5.48, 182.10, 197.90)
    return body.fuse(paper_guides()).cut(pocket, *horizontal_optics(), *cuts).clean()


def power_reference():
    pack=profile(corners(48.5,26.5,1.5,4.25,-5.80),3,20.5)
    snap=block(-27.5,-19.9,-18.95,7.25,3,20.5)
    steel=block(-26.5,36.5,9.5,29.5,3,28)
    return pack,snap,steel


def uno_reference():
    outline=[(1,0),(65.04,0),(66.04,1),(66.04,2.54),(68.58,5.08),(68.58,37.846),
             (66.04,40.386),(66.04,51.816),(64.516,53.34),(1,53.34),(0,52.34),(0,1)]
    pcb=profile([(UNO_X+x,UNO_Y+y) for x,y in outline],PCB_Z,PCB_Z+1.6)
    for x,y in UNO_HOLES:
        pcb=pcb.cut(disc(UNO_X+x,UNO_Y+y,1.6,PCB_Z-.1,PCB_Z+1.7))
    usb=block(UNO_X-6.34,UNO_X+9.41,UNO_Y+32.2,UNO_Y+44,PCB_Z+1.6,PCB_Z+13.1)
    dc=block(UNO_X-1.8034,UNO_X+11.684,UNO_Y+3.302,UNO_Y+12.2936,PCB_Z+1.6,PCB_Z+12.5)
    headers=[block(UNO_X+x0,UNO_X+x1,UNO_Y+y-1.25,UNO_Y+y+1.25,37,45.5)
             for x0,x1,y in ((17.5,43,50.8),(44.45,64.75,50.8),(26.6,47,2.54),(49.53,64.77,2.54))]
    icsp=[block(UNO_X+x-2.54,UNO_X+x+2.54,UNO_Y+y-3.81,UNO_Y+y+2.54,37,45.5)
          for x,y in ((18.288,46.228),(65.024,27.94))]
    return pcb,usb,dc,*headers,*icsp


def led_reference(x,z):
    bend=LED_SEAT_Y-1
    shoulder=axis_cylinder(x,z,LED_FLANGE/2,bend,LED_SEAT_Y+.012)
    dome_center=LED_SEAT_Y+5.08
    barrel=axis_cylinder(x,z,LED_BODY/2,LED_SEAT_Y-.02,dome_center+.04)
    dome=cq.Solid.makeSphere(LED_BODY/2,(x,dome_center,z),(0,1,0),0,90,360)
    return shoulder.fuse(barrel,dome).clean()


def installed_led(tag,x,z):
    sign=arrow_direction(tag)
    if not sign:
        return led_reference(x,z)
    nose,axis,_=emitter_mount(x,z,sign)
    tip=led_reference(0,0).BoundingBox().ymax
    axis_of_rotation=cq.Vector(0,1,0).cross(axis)
    return led_reference(0,0).translate((0,-tip,0)).rotate((0,0,0),axis_of_rotation,90).translate(nose)


def assembly_parts():
    tray,lid=tray_and_cover()
    return {"signal_body":signal_body(),"base_tray":tray,"base_lid":lid,
            "white_reflector":white_reflector()}


def print_orientation(parts):
    body=parts["signal_body"].rotate((0,0,0),(1,0,0),90).rotate((0,0,0),(0,0,1),-23.4)
    lid=parts["base_lid"].rotate((0,0,0),(1,0,0),180)
    reflector=parts["white_reflector"].rotate((0,0,0),(1,0,0),90)
    return {"signal_body":body,"base_tray":parts["base_tray"],"base_lid":lid,
            "white_reflector":reflector}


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
