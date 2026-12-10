"""Generate the signal's B-reps, print meshes, and assembled STEP in mm.

Run with CadQuery 2.5 or later: python cad/model.py
Assembly +X reaches into the road, +Y faces the arriving vehicle, +Z is up.
"""

from math import cos, radians, sin
from pathlib import Path

import cadquery as cq


ROOT = Path(__file__).resolve().parents[1]
BASE_HEIGHT = 76
BASE_SEAM = 21
TRAY_TOP = 29
DECK_TOP = TRAY_TOP + 2.4
UNO_X, UNO_Y = -29.1, -21.0
DC_JACK_Y = UNO_Y + 7.8
DC_ACCESS_WIDTH = 13.2
UNO_HOLES = ((15.24, 50.8), (13.97, 2.54), (66.04, 35.56), (66.04, 7.62))
BASE_OUTLINE = [(-34,-22), (-31,-25), (39,-25), (48,-9), (48,33),
                (45,36), (-31,36), (-34,33)]
MAST_TOP = 200
MAST_FOOT = 54
MAST_WIDTH = 20
MAST_DEPTH = 14
ARM_END = 234
ARM_DEPTH = 20
HORIZONTAL_X = 218
HORIZONTAL_Z = MAST_TOP - ARM_DEPTH / 2
HORIZONTAL_SCREW_OFFSET = 8.5
RIGHT_Z = 114
SHELL_DEPTH = 19
FACE_DEPTH = 3.2
LED_PITCH = 20


def block(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, (x0, y0, z0))


def disc(x, y, radius, z0, z1):
    return cq.Solid.makeCylinder(radius, z1 - z0, (x, y, z0))


def profile(points, z0, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).polyline(points).close().extrude(z1 - z0).val()


def clipped_box(width, height, corner, z0, z1, x=0, y=0):
    a, b = width / 2, height / 2
    points = [(-a+corner, -b), (a-corner, -b), (a, -b+corner), (a, b-corner),
              (a-corner, b), (-a+corner, b), (-a, b-corner), (-a, -b+corner)]
    return profile([(x+u, y+v) for u, v in points], z0, z1)


def footprint(inset, z0, z1):
    outline = cq.Workplane("XY", origin=(0, 0, z0)).polyline(BASE_OUTLINE).close()
    if inset:
        outline = outline.offset2D(-inset, kind="intersection")
    return outline.extrude(z1 - z0).val()


def side_hole(x, z, y0, y1, radius, roof):
    # Two 45 degree faces cover the circular part of the bore in print orientation.
    roof_half = radius * .7071068
    profile_points = [
        cq.Vector(x - roof_half, y0, z + roof * roof_half),
        cq.Vector(x, y0, z + roof * (2 * roof_half)),
        cq.Vector(x + roof_half, y0, z + roof * roof_half),
    ]
    apex = cq.Wire.makePolygon(profile_points, close=True)
    wedge = cq.Solid.extrudeLinear(apex, [], (0, y1-y0, 0))
    bore = cq.Solid.makeCylinder(radius, y1-y0, (x, y0, z), (0, 1, 0))
    return wedge.fuse(bore)


def base():
    tray = footprint(0, 0, BASE_SEAM).fuse(footprint(2.65, BASE_SEAM - .2, TRAY_TOP))
    tray = tray.cut(footprint(5.4, 2.8, TRAY_TOP + 1))
    # A low divider separates the snap battery and wires from the steel ballast.
    tray = tray.fuse(block(-29, 39, 7.5, 9.5, 2.6, 12.8))
    # Slip the two wires through the rim before putting the deck on the tray.
    tray = tray.cut(block(-35, -27.9, DC_JACK_Y-2.5, DC_JACK_Y+2.5, 25.5, TRAY_TOP+1))

    deck = footprint(3.15, TRAY_TOP, DECK_TOP)
    for index, (u, v) in enumerate(UNO_HOLES):
        x, y = UNO_X + u, UNO_Y + v
        deck = deck.fuse(disc(x, y, 3.0, DECK_TOP-.2, DECK_TOP+4))
        if index == 0:
            # The USB controller's ICSP header leaves little room for a screw head.
            deck = deck.fuse(disc(x, y, 1.425, DECK_TOP+3.8, DECK_TOP+5.4))
        else:
            deck = deck.cut(disc(x, y, 1.08, DECK_TOP-1.4, DECK_TOP+4.2))
    deck = deck.cut(disc(40, 24, 3.2, TRAY_TOP-.2, DECK_TOP+.2))

    cover = footprint(0, BASE_SEAM, BASE_HEIGHT)
    cover = cover.cut(footprint(2.4, BASE_SEAM - .2, BASE_HEIGHT - 3.4))
    cover = cover.fuse(block(-14, 14, -17.3, 3.3, MAST_FOOT, BASE_HEIGHT))
    half = MAST_WIDTH / 2 + .25
    cover = cover.cut(block(-half, half, -MAST_DEPTH-.25, .25, MAST_FOOT-1, BASE_HEIGHT+1))
    cover = cover.cut(disc(-22.5, -16.8, 4.2, BASE_HEIGHT-4, BASE_HEIGHT+1))
    # The USB-B plug can be inserted from outside, even with the cover installed.
    usb_y = UNO_Y + 38.1
    cover = cover.cut(block(-35, -31, usb_y-9.7, usb_y+9.7, BASE_SEAM-.1, 53))
    half_dc = DC_ACCESS_WIDTH / 2
    cover = cover.cut(block(-35, -31, DC_JACK_Y-half_dc, DC_JACK_Y+half_dc, BASE_SEAM-.1, 52))
    for x in (-9,-3,3,9):
        cover = cover.cut(block(x-1.15, x+1.15, 32, 37, BASE_SEAM-.1, 40.6))
    for x in (-19, 22):
        for y0, y1 in ((-26, -18.5), (29.5, 37)):
            tray = tray.cut(side_hole(x, 25.3, y0, y1, 1.08, 1))
            cover = cover.cut(side_hole(x, 25.3, y0, y1, 1.45, -1))
    return tray.clean(), deck.clean(), cover.clean()


def power_reference():
    """Nominal PP3, snap, and steel envelopes for checking the packed tray."""
    battery = clipped_box(48.5, 26.5, 1.5, 3.0, 20.5, x=4.25, y=-5.95)
    snap = block(-27.5, -19.9, -19.1, 7.1, 3.0, 20.5)
    ballast = block(-26.5, 36.5, 9.5, 29.5, 3.0, 28.0)
    return battery, snap, ballast


def uno_reference():
    board = [(1,0),(65.04,0),(66.04,1),(66.04,2.54),(68.58,5.08),
             (68.58,37.846),(66.04,40.386),(66.04,51.816),(64.516,53.34),
             (1,53.34),(0,52.34),(0,1)]
    z = DECK_TOP + 4
    board_solid = profile([(UNO_X+u, UNO_Y+v) for u,v in board], z, z+1.6)
    for u,v in UNO_HOLES:
        board_solid = board_solid.cut(disc(UNO_X+u, UNO_Y+v, 1.6, z-.1, z+1.7))
    usb = block(UNO_X-6.34, UNO_X+9.41, UNO_Y+32.2, UNO_Y+44, z+1.6, z+13.1)
    dc = block(UNO_X-1.8034, UNO_X+11.684, UNO_Y+3.302, UNO_Y+12.2936, z+1.6, z+12.5)
    headers = [block(UNO_X+u0, UNO_X+u1, UNO_Y+v-1.25, UNO_Y+v+1.25, z+1.6, z+10.1)
               for u0, u1, v in ((17.5,43,50.8),(44.45,64.75,50.8),
                                 (26.6,47,2.54),(49.53,64.77,2.54))]
    icsp = [block(UNO_X+u-2.54, UNO_X+u+2.54, UNO_Y+v-3.81, UNO_Y+v+2.54, z+1.6, z+10.1)
            for u,v in ((18.288,46.228),(65.024,27.94))]
    return board_solid, usb, dc, *headers, *icsp


def mast():
    half = MAST_WIDTH / 2
    underside = MAST_TOP - ARM_DEPTH
    silhouette = [(-half, MAST_FOOT), (half, MAST_FOOT), (half, BASE_HEIGHT),
                  (13, BASE_HEIGHT), (13, BASE_HEIGHT+3), (half, BASE_HEIGHT+6), (half, underside - 22),
                  (half + 22, underside), (ARM_END - 3, underside),
                  (ARM_END, underside + 3), (ARM_END, MAST_TOP - 3),
                  (ARM_END - 3, MAST_TOP), (-half + 3, MAST_TOP), (-half, MAST_TOP - 3),
                  (-half, BASE_HEIGHT+6), (-13, BASE_HEIGHT+3), (-13, BASE_HEIGHT), (-half, BASE_HEIGHT)]
    pole = profile(silhouette, 0, MAST_DEPTH)
    # Lay the front face on the bed. Both wire grooves open on the back.
    pole = pole.cut(block(-4.5, 4.5, BASE_HEIGHT + 7, HORIZONTAL_Z + 4.5, 6, MAST_DEPTH + 1))
    pole = pole.cut(block(0, 231.5, HORIZONTAL_Z - 4.5, HORIZONTAL_Z + 4.5, 6, MAST_DEPTH + 1))
    for x, z in ((HORIZONTAL_X, HORIZONTAL_Z), (0, RIGHT_Z)):
        pole = pole.cut(disc(x, z, 3.8, -1, MAST_DEPTH + 1))
    for x, z in ((HORIZONTAL_X-HORIZONTAL_SCREW_OFFSET, HORIZONTAL_Z),
                 (HORIZONTAL_X+HORIZONTAL_SCREW_OFFSET, HORIZONTAL_Z),
                 (0, RIGHT_Z-11), (0, RIGHT_Z+11)):
        pole = pole.cut(disc(x, z, 1.72, -1, MAST_DEPTH + 1))
    return pole.clean()


def hood(x, y):
    """Approximate a circular visor with a 2 mm extrusion wall."""
    angles = list(range(-5, 186, 5))
    outer = [(x + 8.9*cos(radians(a)), y + 8.9*sin(radians(a))) for a in angles]
    inner = [(x + 6.9*cos(radians(a)), y + 6.9*sin(radians(a))) for a in reversed(angles)]
    return profile(outer + inner, FACE_DEPTH - .2, FACE_DEPTH + 8.3)


def arrow(x, y, right):
    direction = -1 if right else 1
    left = [(-6.0, 0), (0, -5.0), (0, -2.1), (5.5, -2.1),
            (5.5, 2.1), (0, 2.1), (0, 5.0)]
    return profile([(x + direction*u, y + v) for u, v in left], -1, FACE_DEPTH + 1)


def head(vertical):
    width, height = (30, 68) if vertical else (88, 30)
    lamps = ([(0, 20), (0, 0), (0, -20)] if vertical else
             [(u, 0) for u in (-1.5*LED_PITCH, -.5*LED_PITCH, .5*LED_PITCH, 1.5*LED_PITCH)])
    arrow_index = 2
    screw_x, screw_y = width / 2 - 5, height / 2 - 5
    body = clipped_box(width, height, 3.5, 0, SHELL_DEPTH)
    body = body.cut(clipped_box(width-4.8, height-4.8, 2.2, 3.4, SHELL_DEPTH+1))
    face = clipped_box(width, height, 3.5, 0, FACE_DEPTH)
    # Narrow carrier floats above the rear screw heads and away from the rim bolts.
    carrier_w, carrier_h = (13, 59) if vertical else (79, 13)
    carrier = clipped_box(carrier_w, carrier_h, 1.8, 0, 2.4)
    for u in (-1, 1):
        for v in (-1, 1):
            x, y = u*screw_x, v*screw_y
            body = body.fuse(block(x-3.1, x+3.1, y-3.1, y+3.1, 0, SHELL_DEPTH))
            body = body.cut(disc(x, y, 1.08, 11.5, SHELL_DEPTH+1))
            face = face.cut(disc(x, y, 1.4, -1, FACE_DEPTH+1))
    # Paired shelves give the carrier a positive seat with an open wiring gap.
    if vertical:
        for v in (-1, 1):
            body = body.fuse(block(-6, 6, min(v*27,v*32.5), max(v*27,v*32.5), 0, 6))
    else:
        for u in (-1, 1):
            body = body.fuse(block(min(u*37,u*42.5), max(u*37,u*42.5), -6, 6, 0, 6))
    mounts = [(0, -11), (0, 11)] if vertical else [(-HORIZONTAL_SCREW_OFFSET, 0), (HORIZONTAL_SCREW_OFFSET, 0)]
    for x, y in mounts:
        body = body.cut(disc(x, y, 1.72, -1, 4))
    body = body.cut(disc(0, 0, 3.8, -1, 4))

    for i, (x, y) in enumerate(lamps):
        shade = hood(x, y)
        face = face.fuse(shade)
        if i == arrow_index:
            face = face.cut(arrow(x, y, right=vertical))
        else:
            face = face.cut(disc(x, y, 4.4, -1, FACE_DEPTH+1))
            carrier = carrier.fuse(disc(x, y, 3.6, 2.2, 5.6))
        # Place the LED on the pedestal and feed its two leads through separately.
        for offset in (-1.27, 1.27):
            carrier = carrier.cut(disc(x+offset, y, .66, -1, 6))
    if vertical:
        for y in (-10, 10):
            carrier = carrier.fuse(block(-6.4, 6.4, y-1, y+1, 2.2, 12.5))
    else:
        for x in (-20, 0, 20):
            carrier = carrier.fuse(block(x-1, x+1, -6.4, 6.4, 2.2, 12.5))
    return body.clean(), face.clean(), carrier.clean()


def face_to_assembly(solid, x, y, z):
    # Keep the front plate upright, with its U axis reading left to right from the road.
    return solid.rotate((0, 0, 0), (1, 0, 0), 90).rotate((0, 0, 0), (0, 0, 1), 180).translate((x, y, z))


def generate():
    tray, deck, cover = base()
    pole = mast()
    h_body, h_face, h_carrier = head(False)
    r_body, r_face, r_carrier = head(True)
    parts = {
        "ballast_tray": tray, "uno_deck": deck, "base_cover": cover, "mast": pole,
        "horizontal_body": h_body, "horizontal_face": h_face, "horizontal_led_carrier": h_carrier,
        "right_body": r_body, "right_face": r_face, "right_led_carrier": r_carrier,
    }
    assembled = {
        "ballast_tray": tray, "uno_deck": deck, "base_cover": cover,
        "mast": pole.rotate((0, 0, 0), (1, 0, 0), 90),
    }
    for stem, x, z in (("horizontal", HORIZONTAL_X, HORIZONTAL_Z), ("right", 0, RIGHT_Z)):
        for suffix, y in (("body", 0), ("face", SHELL_DEPTH), ("led_carrier", 6)):
            key = f"{stem}_{suffix}"
            assembled[key] = face_to_assembly(parts[key], x, y, z)

    step_dir = ROOT / "cad" / "parts"
    stl_dir = ROOT / "print" / "stl"
    step_dir.mkdir(parents=True, exist_ok=True)
    stl_dir.mkdir(parents=True, exist_ok=True)
    colors = {"mast": (.45, .52, .56), "ballast_tray": (.33, .39, .42),
              "uno_deck": (.31, .38, .40), "base_cover": (.56, .61, .63)}
    assembly = cq.Assembly(name="RC traffic signal")
    for name, part in parts.items():
        if len(part.Solids()) != 1 or not part.isValid():
            raise ValueError(f"{name} is not one valid solid")
        if name == "base_cover":
            part = part.rotate((0, 0, 0), (1, 0, 0), 180)
        bb = part.BoundingBox()
        print(f"{name:24} {bb.xlen:7.2f} × {bb.ylen:7.2f} × {bb.zlen:6.2f} mm  {part.Volume():9.1f} mm³")
        cq.exporters.export(part, str(step_dir / f"{name}.step"))
        on_bed = part.translate((-bb.xmin, -bb.ymin, -bb.zmin))
        on_bed.exportStl(str(stl_dir / f"{name}.stl"), .035, .12)
        assembly.add(assembled[name], name=name, color=cq.Color(*colors.get(name, (.14, .17, .19))))
    assembly.save(str(ROOT / "cad" / "traffic_signal.step"))
    return parts, assembled


if __name__ == "__main__":
    generate()
