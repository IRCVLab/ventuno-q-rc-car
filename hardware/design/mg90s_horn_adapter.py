"""MG90S single-arm horn keeper, assembly coordinates in millimetres.

The supplied horn seats on the servo splines. The original centre screw
passes through a closed eye in the printed keeper and clamps both parts.
The unchanged pushrod stud and steering-stop contact are taken from the
existing linkage. The spline itself is supplied hardware.
"""

import math
import cadquery as cq


def cylinder(x, y, z, radius, height):
    return cq.Solid.makeCylinder(radius, height, cq.Vector(x, y, z))


def tapered_arm(root, tip, pitch, z, height):
    cy = 60.0
    sine = (root - tip) / pitch
    cosine = math.sqrt(1 - sine**2)
    corners = [(root * cosine, cy - root * sine),
               (tip * cosine, cy - pitch - tip * sine),
               (-tip * cosine, cy - pitch - tip * sine),
               (-root * cosine, cy - root * sine)]
    wire = cq.Wire.makePolygon([cq.Vector(x, y, z) for x, y in corners], close=True)
    middle = cq.Solid.extrudeLinear(wire, [], cq.Vector(0, 0, height))
    return middle.fuse(cylinder(0, cy, z, root, height),
                       cylinder(0, cy - pitch, z, tip, height)).clean()


HORN_TOP = 38.62
SCREW_CLEARANCE = 2.60
SEAT_HEIGHT = 1.00
PRINT_TILT = 45.0


def closed_adapter(original_stud, shaft_hole=SCREW_CLEARANCE, seat_thickness=SEAT_HEIGHT):
    cy, horn_top, bottom, pivot_deck = 60.0, HORN_TOP, 34.42, 39.85
    crown = horn_top + 2.20
    body = tapered_arm(5.75, 4.65, 14.0, bottom, pivot_deck - bottom)

    # Preserve the two stop flanks, their contact height and the round nose.
    angle = math.radians(34)
    radius = 0.60
    apex = cy - 11.885822203318 / math.sin(angle)
    tangent_x = radius * math.cos(angle)
    tangent_y = apex + radius * (1 / math.sin(angle) - math.sin(angle))
    y = 45.20
    x = (y - apex) * math.tan(angle)
    nose_wire = (cq.Workplane("XY", origin=(0, 0, bottom))
                 .moveTo(-x, y).lineTo(-tangent_x, tangent_y)
                 .threePointArc((0, apex + radius / math.sin(angle) - radius),
                                (tangent_x, tangent_y))
                 .lineTo(x, y).close().val())
    nose = cq.Solid.extrudeLinear(nose_wire, [], cq.Vector(0, 0, pivot_deck - bottom))

    # Keep the local crown inside the swept envelope of the pushrod even
    # at the 34-degree mechanical stops. The stud deck keeps its original height.
    roof = cq.Solid.makeCone(4.13, 3.75, crown - pivot_deck + 0.03,
                             cq.Vector(0, cy, pivot_deck - 0.03))
    body = body.fuse(nose, roof, original_stud).clean()
    # A rounded, flat-ended mouth supports both sides of the bridge. Its
    # underside bevel is also a pair of coplanar feet for a tilted print.
    heel = (cq.Workplane("XY", origin=(0, cy+1.6, bottom))
            .sketch().rect(11.5, 5.8).vertices().fillet(.7).finalize()
            .extrude(pivot_deck-bottom).val())
    rear_cut = cq.Solid.makeBox(20, 8, 16, cq.Vector(-10, cy+4.50, bottom-1))
    body=body.fuse(heel).cut(rear_cut).clean()
    tangent=math.tan(math.radians(PRINT_TILT))
    mouth_bevel=(cq.Workplane("YZ",origin=(-9,0,0)).moveTo(cy+.15,bottom)
                 .lineTo(cy+9.0,bottom+8.85*tangent).lineTo(cy+9.0,bottom-1)
                 .lineTo(cy+.15,bottom-1).close().extrude(18).val())
    body=body.cut(mouth_bevel).clean()

    # Side-feed the horn before mounting it on the servo. Its blade is
    # retained both above and below; the central screw locks the feed direction.
    floor = horn_top - 2.0 - 0.16
    pocket = tapered_arm(3.22 + 0.13, 1.78 + 0.13, 16.0, floor, horn_top - floor)
    mouth = cq.Solid.makeBox(6.70, 10, horn_top - floor, cq.Vector(-3.35, cy, floor))
    hub_feed = cylinder(0, cy, bottom - 0.1, 3.16, floor - bottom + 0.12).fuse(
        cq.Solid.makeBox(6.32, 10, floor - bottom + 0.12, cq.Vector(-3.16, cy, bottom - 0.1)))
    body = body.cut(pocket, mouth, hub_feed).clean()
    bore = cylinder(0, cy, bottom - 0.2, shaft_hole / 2, crown - bottom + 0.5)
    # The central land is compressed directly onto the horn; the surrounding
    # 2.2-mm roof and side walls carry bending. Recess saves screw engagement.
    head_relief = cylinder(0, cy, horn_top + seat_thickness, 2.38, 3)
    result = body.cut(bore, head_relief).clean()
    assert result.isValid() and len(result.Solids()) == 1
    return result.Solids()[0]
