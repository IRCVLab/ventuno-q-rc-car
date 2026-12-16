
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
BEND_RADIUS = 12
BEND_Z = 178
REAR_COVERS = ((201,190,88,30),(-1.1,114,25.6,65.8))
FRONT = -4.2
FASCIA = 5.4
ARROW_SCALE = .61
LED_BODY = 5.0
LED_BORE = 5.28
LED_FLANGE = 5.9
LED_ENTRY = 6.35
LED_SEAT_Y = -2.35
HORIZONTAL_X = 201
PAPER_LEFT = 159.0
PAPER_LENGTH = 84.0
PAPER_HEIGHT = 18.4
PAPER_BACK = 5.87
PAPER_THICKNESS = .15
BEZEL_BACK = 6.03
BEZEL_STANDOFF = 3.80
BEZEL_FRONT = BEZEL_BACK + BEZEL_STANDOFF + 2.12
BEZEL_HOOD_DEPTH = 10.0
SIDE_BEZEL_BACK = 8.35
SIDE_BEZEL_FRONT = SIDE_BEZEL_BACK + BEZEL_FRONT - BEZEL_BACK
SIDE_REFLECTOR_BACK = -8.97
SIDE_REFLECTOR_FACE = 8.11
SIDE_PAPER_BACK = 8.19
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


def reference(name):
    return cq.importers.importStep(str(ROOT/'cad'/'references'/(name+'.step'))).solids().val()


def power_reference():
    return (reference("Battery_Case"),)


def uno_reference():
    return (reference("Uno_Board"),)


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
    # Identical axis, shoulder and source-to-paper spacing at all seven stations.
    offset=2.32
    return side_turn(led_reference(x,z).translate((0,offset-.04,0)))


def assembly_parts():
    names=['signal_body', 'base_tray', 'base_lid', 'front_bezel', 'side_bezel', 'main_led', 'side_led', 'wire_cap']
    return {name: cq.importers.importStep(str(ROOT/"cad"/"parts"/(name+".step"))).solids().val()
            for name in names}


