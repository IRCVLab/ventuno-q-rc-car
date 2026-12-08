"""Rebuild the prototype revision from the delivered assembly STEP. Dimensions are mm."""
import argparse
import subprocess
from zipfile import ZipFile
from functools import lru_cache
from pathlib import Path
import hashlib, json, math, os, sys
runtime = os.getenv("RC_CAD_RUNTIME")
if runtime:
    sys.path.insert(0, str(runtime))
import cadquery as cq
from cadquery import Vector as V
import trimesh

REPO = Path(__file__).resolve().parents[2]
SRC = Path(os.getenv("RC_BASE_STEP", REPO / "build" / "vehicle-before-solidcraft-revision.step"))
WORK = Path(os.getenv("RC_FIT_WORK", REPO / "build" / "solidcraft-reference"))
WORK.mkdir(parents=True, exist_ok=True)
LIFT = 2.4
BAY_MOVE = 9.6
FRONT_MOVE = 14.0
AXLE_Z = 33.0 - LIFT
BEARING_SEATS = ((60.66, 63.16), (68.90, 71.40))
BEARING_ENDS = (60.12, 71.82)
STOCK_KINGPIN_X = 57.0
KINGPIN_X = 67.0
KINGPIN_SHIFT = KINGPIN_X - STOCK_KINGPIN_X
FRONT_AXLE_Y = 78.0
UPPER_PIVOT_RISE = 5.0
REAR_AXIS_Z = 32.0 - LIFT
# Nominal STEP track is 171 mm on both axles. Keep the bought rear assemblies
# rigid, including their hub engagement, when locating the bracket pattern.
REAR_MOUNT_SHIFT = 0.
BATTERY_WALL_X = -72.85
BATTERY_WALL_Y0 = -26.8
BATTERY_WALL_Y1 = 34.1
BATTERY_GUIDE_TOP = 61.5
BATTERY_LATCH_Y = (-14.9, 22.1)
BATTERY_LATCH_X = 69.45
BATTERY_LATCH_WIDTH = 10.6
BATTERY_LATCH_TIP = 12.80
MAIN_BOARD_FORWARD = 9.0
MAIN_BOARD_DROP = 7.0
DRIVER_CENTER_Y = -72.5
DRIVER_ANGLE = 90.
DRIVER_HOLE_X = 21.59
DRIVER_FRONT_Y = -54.212
DRIVER_REAR_Y = -90.788
DRIVER_PCB_SEAT = 56.0
DRIVER_PCB_TOP = 57.57
DRIVER_EDGE_GAP = .35
REMOVED_DRIVER_HARDWARE = {
    *(f"MDD3A_M3x5_{i}" for i in range(1, 5)),
    *(f"MDD3A_HeatSet_3mm_{i}" for i in range(1, 5)),
    "MDD3A_Tray_Retainer_M3x6", "MDD3A_Tray_HeatSet_3mm", "MDD3A_Slide_Mount",
}
REMOVED_AXLE_RETAINERS = {"Shaft_Retainer_L", "Shaft_Retainer_R"}
PRINTED = {"Open_Chassis":"Chassis", "Knuckle_MR63ZZ_Capture_L":"Knuckle_L",
           "Knuckle_MR63ZZ_Capture_R":"Knuckle_R", "Motor_Clamp_L":"Clamp_L",
           "Motor_Clamp_R":"Clamp_R",
           "Tie_Rod_Low_Snap_Pin":"Tie_rod", "Servo_Pushrod_Dual_Snap":"Pushrod",
           "Single_Arm_Slide_Adapter":"MG90S_adapter"}

def box(a,b,c,d,e,f):
    return cq.Solid.makeBox(b-a,d-c,f-e,V(a,c,e))
def cyl(pt,r,h,axis=(0,0,1)):
    return cq.Solid.makeCylinder(r,h,V(*pt),V(*axis))
def move(s,x=0,y=0,z=0):
    return s.translate(V(x,y,z))
def yz(points,a,b):
    wire=cq.Wire.makePolygon([V(a,y,z) for y,z in points],close=True)
    return cq.Solid.extrudeLinear(wire,[],V(b-a,0,0))
def xz(points,a,b):
    wire=cq.Wire.makePolygon([V(x,a,z) for x,z in points],close=True)
    return cq.Solid.extrudeLinear(wire,[],V(0,b-a,0))
def xy(points,z,height):
    wire=cq.Wire.makePolygon([V(x,y,z) for x,y in points],close=True)
    return cq.Solid.extrudeLinear(wire,[],V(0,0,height))
def rectxy(a,b,c,d,z,h,r):
    return cq.Workplane("XY",origin=((a+b)/2,(c+d)/2,z)).sketch().rect(b-a,d-c).vertices().fillet(r).finalize().extrude(h).val()
def bounds(s):
    b=s.BoundingBox()
    return [round(getattr(b,k+i),5) for k in "xyz" for i in ("min","max")]
def one(s):
    s=s.clean()
    if not s.isValid() or len(s.Solids())!=1 or len(s.Shells())!=1:
        raise ValueError(("solid",len(s.Solids()),len(s.Shells()),s.isValid(),[(round(q.Volume(),3),bounds(q)) for q in s.Solids()]))
    return s.Solids()[0]
def extract():
    origin=WORK/"source";origin.mkdir(exist_ok=True)
    a=cq.Assembly.load(str(SRC))
    props={}
    for k,node in a.objects.items():
        if node.obj is None:continue
        node.obj.moved(node.loc).exportBrep(str(origin/(k+".brep")))
        props[k]=list(node.color.toTuple()) if node.color is not None else None
    (origin/"parts.json").write_text(json.dumps(props))
    print("source components",len(props),flush=True)
@lru_cache(maxsize=130)
def src(n):
    return cq.Shape.importBrep(str(WORK/"source"/(n+".brep")))
def made(n):
    return cq.Shape.importBrep(str(WORK/(n+".brep")))
def save(n,s):
    s=one(s)
    s.exportBrep(str(WORK/(n+".brep")))
    s.exportStl(str(WORK/(n+".stl")),tolerance=.009,angularTolerance=.085)
    m=trimesh.load_mesh(WORK/(n+".stl"))
    assert m.is_volume and m.body_count==1 and m.nondegenerate_faces().all(),n
    assert abs(m.volume/s.Volume()-1)<.003,n
    print(n,round(s.Volume()),bounds(s),len(m.faces),flush=True)

def coax(lo, hi, radius):
    return cyl((lo, FRONT_AXLE_Y, AXLE_Z), radius, hi - lo, (1, 0, 0))

def turn_bore(stations):
    tools = []
    for (a, radius), (b, end_radius) in zip(stations, stations[1:]):
        if radius == end_radius:
            tool = coax(a, b, radius)
        else:
            tool = cq.Solid.makeCone(radius, end_radius, b - a,
                                     V(a, FRONT_AXLE_Y, AXLE_Z), V(1, 0, 0))
        tools.append(tool)
    return tools[0].fuse(*tools[1:]).clean() if len(tools)>1 else tools[0]

def bearing_end(body, mouth, direction, face, seat):
    # Measured from each open end. Machine both bearing pilots off the same axis.
    def depth(x):
        return (x - mouth) * direction

    def bore(profile):
        return turn_bore(sorted((mouth + direction * x, r) for x, r in profile))

    def window(lo, hi, y0, y1, z0, z1):
        x0, x1 = sorted((mouth + direction * lo, mouth + direction * hi))
        return box(x0, x1, FRONT_AXLE_Y + y0, FRONT_AXLE_Y + y1,
                   AXLE_Z + z0, AXLE_Z + z1)

    outer_face, shoulder = depth(face), depth(seat)
    seat_radius = 3.09
    port = bore([(-.05, 4.15), (0., 4.15), (1.04, seat_radius), (shoulder, seat_radius)])
    # The outside race contacts a narrow shoulder. Everything closer to the
    # shaft ramps into the clearance bore in the wheel-side-down print direction.
    stop = bore([(shoulder - .01, 2.84), (shoulder, 2.84),
                 (shoulder + 1.03, 1.80)])
    latch_profile = bore([(-.04, 3.17), (0., 3.17), (outer_face - .23, 2.84),
                          (outer_face - .115, 2.84), (outer_face - .02, seat_radius),
                          (outer_face + .67, seat_radius)])
    latch_blank = bore([(-.01, 4.35), (outer_face + .65, 4.35)])
    hook = latch_blank.cut(latch_profile).intersect(
        window(0., outer_face + .66, 1.5, 4.19, -1.72, 1.72))
    body = body.cut(port, stop).fuse(hook).clean()
    # Open the tongue to the back of the knuckle. The two slots are the sides
    # of a single axial spring, and a diagonal end fades into its solid root.
    def slot(points):
        contour = [(mouth + direction * x, AXLE_Z + z) for x, z in points]
        return xz(contour, FRONT_AXLE_Y + 1.78, FRONT_AXLE_Y + 9.1)

    root, gap = 4.88, .98
    cuts = [
        slot([(-.05, side*1.72), (root-.85, side*1.72),
              (root, side*(1.72+gap)), (-.05, side*(1.72+gap))])
        for side in (-1, 1)
    ]
    rear_gap = xy([(mouth + direction * x, FRONT_AXLE_Y + y)
                   for x, y in [(-.05, 4.19), (3.57, 4.19), (6.02, 6.58),
                                (6.02, 9.1), (-.05, 9.1)]], AXLE_Z - 2.70, 5.40)
    flex_space = bore([(outer_face - .015, 3.145), (root - .92, 3.145),
                       (root + .12, 1.80)]).intersect(
        window(outer_face - .03, root + .14, 1.55, 4.25, -2.71, 2.71))
    return one(body.cut(*cuts, rear_gap, flex_space))

def pivot_journals():
    center = (KINGPIN_X, FRONT_AXLE_Y)
    upper = cyl((*center, 44.35), 3.60, 4.15).fuse(
        cq.Solid.makeCone(3.60, 3.47, .31, V(*center, 48.50)))
    lower = cyl((*center, 19.77), 3.60, 5.72).fuse(
        cq.Solid.makeCone(3.47, 3.60, .31, V(*center, 19.46)))
    flats = box(64.45, 69.55, 72., 84., 19.4, 49.)
    return upper.intersect(flats), lower.intersect(flats)

def knuckles():
    # Outer envelope, steering journals and linkage pin have separate jobs.
    # The main barrel is closed around the shaft between the two end pockets.
    barrel = turn_bore([(60.12, 5.74), (61.14, 6.28), (71.82, 6.28)])

    def neck(stations):
        return cq.Solid.makeLoft([
            cq.Workplane("XY", origin=(x, FRONT_AXLE_Y, z)).ellipse(rx, ry).val()
            for z, x, rx, ry in stations], True)

    # Keep the barrel-side section through the load path up to the thrust seat.
    # Match the build direction with ramps from the barrel and the thrust seat.
    upper_neck = neck([(34.0,66.2,3.55,4.32),(37.0,65.55,3.28,4.17),
                       (39.15,63.60,3.28,4.17),(43.95,66.02,3.28,4.17),
                       (45.16,65.55,1.92,2.92)])
    thrust = cq.Solid.makeCone(4.61, 3.48, 1.405, V(KINGPIN_X, FRONT_AXLE_Y, 44.))
    thrust = thrust.intersect(box(62.39, 69.4, 73.39, 82.61, 43.99, 45.41))
    lower_neck = neck([(24.36,66.65,3.40,3.92),(26.5,66.7,3.75,4.60),
                       (29.6,66.55,4.40,5.95)])
    upper_pin, lower_pin = pivot_journals()

    link = cq.Solid.makeLoft([
        cq.Wire.makePolygon([V(x, y, z) for x, z in
            [(x0+.65,z0),(x1-.65,z0),(x1,z0+.65),(x1,z1-.60),
             (x1-.60,z1),(x0+.60,z1),(x0,z1-.60),(x0,z0+.65)]], close=True)
        for y,x0,x1,z0,z1 in [(55.05,54.89,61.7,27.95,33.50),
                             (59.2,53.7,62.6,26.0,33.50),
                             (66.2,55.9,65.7,25.4,33.50),
                             (72.15,59.65,70.55,25.9,34.05),
                             (77.0,62.6,70.57,26.35,34.6)]], True)
    pin_x, pin_y = 58.417540407,59.
    pin = move(src("Knuckle_MR63ZZ_Capture_R"), x=KINGPIN_SHIFT).intersect(
        cyl((pin_x,pin_y,33.51),4.401,6.5))
    pin_base = cyl((pin_x,pin_y,28.25),4.4,5.28)
    right = one(barrel.fuse(upper_neck,thrust,lower_neck,upper_pin,lower_pin,link,pin_base,pin))
    right = one(right.cut(coax(59.0,73.0,1.80)))
    inner, outer = BEARING_SEATS
    right = bearing_end(right, BEARING_ENDS[0], 1, inner[0], inner[1])
    right = bearing_end(right, BEARING_ENDS[1], -1, outer[1], outer[0])
    save("Knuckle_R",right)
    save("Knuckle_L",right.mirror("YZ"))

def steering_tie_rod(rod):
    # Keep the central actuator socket at the existing point on the tie rod.
    joint = 36.8
    center = rod.intersect(box(-joint,joint,30.,88.,27.,60.))
    halves = []
    for sign in (-1,1):
        lo, hi = sorted((sign*joint,sign*55.))
        end = rod.intersect(box(lo,hi,30.,88.,27.,60.))
        sections = [face for face in center.Faces()
                    if abs(face.Center().x-sign*joint)<1.e-5
                    and abs(face.normalAt().x)>.999]
        halves.extend(cq.Solid.extrudeLinear(face.outerWire(),face.innerWires(),
                                            V(sign*KINGPIN_SHIFT,0,0)) for face in sections)
        halves.append(move(end,x=sign*KINGPIN_SHIFT))
    # The stock forward skirt crosses the new yoke root at steering lock.
    # Taper both sides into the widened ends outside the snap socket.
    forward_skirt = box(-70.,70.,68.,88.,27.,60.)
    outer = xy([(50.8,68.05),(56.45,64.22),(57.5,66.),(58.4,70.),(50.8,70.)],34.7,3.2)
    inner = xy([(54.4,52.5),(56.34,53.68),(57.25,52.7),(57.25,51.6),(54.4,51.6)],34.7,3.2)
    body = center.fuse(*halves).cut(forward_skirt,outer,outer.mirror("YZ"),inner,inner.mirror("YZ"))
    # Carry the left socket into the actuator side through the full plate
    # thickness. The inner arc clears the moving servo horn at both locks.
    reach = 34.0
    radius = 78.141940636265
    z = 34.8
    inner_points = [
        V(x,66.5-radius+math.sqrt(radius**2-x**2)-1.35*(1-(x/reach)**2)**2,z)
        for x in (reach*i/12 for i in range(-12,13))
    ]
    end_slope = reach/math.sqrt(radius**2-reach**2)
    inset = cq.Edge.makeSpline(inner_points, tangents=(V(1,end_slope,0),V(1,-end_slope,0)))
    fore = [
        cq.Edge.makeBezier([V(-reach,68,z),V(-26,68,z),V(-23,71.75,z),V(-14,71.75,z)]),
        cq.Edge.makeLine(V(-14,71.75,z),V(14,71.75,z)),
        cq.Edge.makeBezier([V(14,71.75,z),V(23,71.75,z),V(26,68,z),V(reach,68,z)]),
    ]
    outline = cq.Wire.assembleEdges([
        inset, *fore, cq.Edge.makeLine(inner_points[0],V(-reach,68,z)),
        cq.Edge.makeLine(inner_points[-1],V(reach,68,z)),
    ])
    web = cq.Solid.extrudeLinear(outline,[],V(0,0,3.0))
    return one(body.fuse(web))

def steering_pushrod(rod):
    # Blend the straight web into each C-shaped socket along its centerline.
    length = math.hypot(30.,1.)
    along = V(30./length,-1./length,0)
    across = V(1./length,30./length,0)
    cutters = []
    for right in (False,True):
        for sign in (-1,1):
            points = [(1.95,5.465),(3.65,6.78),(3.65,8.),(1.95,8.)]
            outline = [V(0,46,39.9) + along*(length-t if right else t) + across*(sign*u)
                       for t,u in points]
            wire = cq.Wire.makePolygon(outline,close=True)
            cutters.append(cq.Solid.extrudeLinear(wire,[],V(0,0,2.60)))
    return one(rod.cut(*cutters))

def servo_open(s):
    # Drop the attached cable and servo 12 mm forward, then slide rearward.
    # Wire passes UNDER the intact M2 landing throughout the final translation.
    # Long sides of the case reference the remaining rear and side faces.
    approach=box(-17.0,6.6,53.52,79.0,2.5,24.10)
    endwall=box(-28.8,20.1,66.75,80,3.0,24.0)
    # Grow the M2 landing out of the rear wall at 50 degrees. The open end
    # is wide enough to lay the cable in before sliding the ear over the landing.
    channel=yz([(53.0,3.0),(64.20,3.0),(64.20,20.20),(53.0,9.0)],6.30,31.8)
    lead_exit=yz([(52.8,3.0),(64.20,3.0),(64.20,24.7),(52.8,11.0)],12.1,33.2)
    topentry=box(6.30,33.2,64.19,80.0,3.0,24.10)
    plug=rectxy(19.3,38.1,52.8,68.0,3.0,22.2,2.0)
    for x in [-18.9,8.5]:
        # The case is only 1.9 mm from the screw. An open 224-degree saddle
        # gives the insert thick, backed shoulders on both sides of the opening.
        sleeve=cyl((x,60,16.05),4.15,7.70).cut(cyl((x,60,15.9),1.15,8.2),
                                                   cyl((x,60,20.71),1.45,3.20))
        s=s.fuse(sleeve)
    s=s.cut(approach,endwall,channel,lead_exit,topentry,plug)
    for x,inward in [(-18.9,1),(8.5,-1)]:
        reach=3.25;half=reach*math.tan(math.radians(68))
        slot=cq.Wire.makePolygon([V(x,60,12),V(x+inward*reach,60-half,12),
                                  V(x+inward*reach,60+half,12)],close=True)
        s=s.cut(cq.Solid.extrudeLinear(slot,[],V(0,0,12.15)))
    return one(s)

def battery_fixtures():
    # Keep the lower guide and the side-entry lead-in from the fitted fixture.
    base=src("Open_Chassis")
    walls=[]
    for y0,y1,dy in [(-35.61,-28.13,BAY_MOVE-.80),(-11.02,.02,BAY_MOVE),(17.12,24.51,BAY_MOVE)]:
        thin=base.intersect(box(-.05,.05,y0,y1,9.84,64.01))
        face=max((f for f in thin.Faces() if abs(bounds(f)[0]+.05)<1.e-4 and abs(bounds(f)[1]+.05)<1.e-4),key=lambda f:f.Area())
        w=cq.Solid.extrudeLinear(face.outerWire(),face.innerWires(),V(131.65,0,0))
        # The printed entrance flares near the floor. Preserve its full 3-D shape,
        # including the lead-in on the already well-fitting front battery slot.
        entrance=base.intersect(box(60.0,69.8,y0,y1,9.84,64.01))
        translated=move(move(w,x=-71.55).fuse(entrance),y=dy)
        walls.append(translated.intersect(box(-80.,80.,BATTERY_WALL_Y0,
                                              BATTERY_WALL_Y1,9.8,55.55)))
    # Grow the two-sided lips at 45 degrees above the battery envelope.
    # Each lip overlaps the pack by 1.1 mm with 0.85 mm vertical entry clearance.
    lip_root_z = 55.45
    lip_tip_z = 59.30
    roofs = [
        [(-26.8,lip_root_z),(-23.75,lip_root_z),(-23.75,56.85),
         (-21.3,lip_tip_z),(-21.3,BATTERY_GUIDE_TOP),(-26.8,BATTERY_GUIDE_TOP)],
        [(3.0,lip_root_z),(5.2,lip_root_z),(5.2,57.8),(6.7,lip_tip_z),
         (6.7,BATTERY_GUIDE_TOP),(1.5,BATTERY_GUIDE_TOP),
         (1.5,lip_tip_z),(3.0,57.8)],
        [(31.15,lip_root_z),(34.1,lip_root_z),(34.1,BATTERY_GUIDE_TOP),
         (29.5,BATTERY_GUIDE_TOP),(29.5,lip_tip_z),(31.15,57.65)],
    ]
    # The old rear lip ended over an unset back corner. Carry the wall
    # down to the bay floor before extending the top through that corner.
    walls[0] = walls[0].fuse(box(65.0,69.8,-26.8,-23.75,9.8,55.55))
    for i, outline in enumerate(roofs):
        walls[i] = walls[i].fuse(yz(outline,-71.6,69.8))
    floor=rectxy(BATTERY_WALL_X,70.8,-37.6+BAY_MOVE,24.9+BAY_MOVE,5.25,4.60,2.5)
    left=box(BATTERY_WALL_X,-69.45,BATTERY_WALL_Y0,BATTERY_WALL_Y1,5.25,BATTERY_GUIDE_TOP)
    # Each opening has a supported, pitched top with no horizontal roof.
    for cy in [-19.50+BAY_MOVE,8.50+BAY_MOVE]:
        window=yz([(cy-8.6,24),(cy-7.4,22.8),(cy+7.4,22.8),(cy+8.6,24),
                   (cy+8.6,39.4),(cy,48.0),(cy-8.6,39.4)],-75,-67)
        left=left.cut(window)
        scoop=cyl((68.6,cy,4.8),8.4,7).fuse(box(68.6,75,cy-8.4,cy+8.4,4.8,12))
        floor=floor.cut(scoop)
    return walls+[left,floor]
def driver_rotation(shape):
    return shape.rotate((0.,DRIVER_CENTER_Y,0.), (0.,DRIVER_CENTER_Y,1.), DRIVER_ANGLE)

def driver_snap(tower, y):
    x = DRIVER_HOLE_X
    seat = DRIVER_PCB_SEAT
    root_z = 50.65
    shaft_radius = 1.26
    well = cq.Solid.makeCone(1.24, 1.89, 1.25, V(x,y,root_z)).fuse(
        cyl((x,y,root_z + 1.25),1.89,seat - root_z - 1.23))
    well = well.intersect(box(x-1.44,x+1.44,y-2.,y+2.,root_z-.05,seat+.03))
    stem = cyl((x,y,root_z-.12),shaft_radius,57.65-root_z+.12)
    shoulder = cq.Solid.makeCone(shaft_radius,1.64,.45,V(x,y,57.65))
    lead = cq.Solid.makeCone(1.64,.94,.96,V(x,y,58.10))
    peg = stem.fuse(shoulder,lead).intersect(
        box(x-1.29,x+1.29,y-1.67,y+1.67,root_z-.13,59.07))
    # The root of the split is round. Its two faces leave room to squeeze
    # both tips toward the center of the PCB's 3 mm hole.
    split_floor = 52.45
    slot = box(x-2.,x+2.,y-.43,y+.43,split_floor,59.12).fuse(
        cyl((x-2.,y,split_floor),.43,4.,(1,0,0)))
    return one(tower.cut(well).fuse(peg).cut(slot))

def driver_towers(rear_ramp, rear_toe):
    pcb = max(driver_rotation(src("MDD3A_Cytron")).Solids(), key=lambda solid: solid.Volume())
    bottom = max((face for face in pcb.Faces() if face.normalAt().z < -.999),
                 key=lambda face: face.Area())
    outline, = bottom.outerWire().offset2D(DRIVER_EDGE_GAP)
    pocket = cq.Solid.extrudeLinear(outline, [], V(0,0,DRIVER_PCB_TOP-DRIVER_PCB_SEAT+.1))

    # Start with the continuous column profile and cut the actual PCB outline.
    # Shorten the rear returns before their circular ends become too thin to print.
    front = yz([(-51.43,9.55),(-47.40,9.55),(-47.40,DRIVER_PCB_TOP),
                (-57.65,DRIVER_PCB_TOP),(-57.65,53.25),(-51.43,47.03)],18.60,23.60)
    rear = cyl((DRIVER_HOLE_X,DRIVER_REAR_Y,9.35),5.0,DRIVER_PCB_TOP-9.35)
    rear = rear.cut(rear_ramp,rear_toe,
                   box(15.,DRIVER_HOLE_X-1.,-97.,-85.,DRIVER_PCB_SEAT,DRIVER_PCB_TOP+.1),
                   box(15.,28.,DRIVER_REAR_Y+1.,-85.,DRIVER_PCB_SEAT,DRIVER_PCB_TOP+.1))

    towers = []
    for column, y in ((front,DRIVER_FRONT_Y),(rear,DRIVER_REAR_Y)):
        towers.append(driver_snap(column.cut(pocket),y))
        left = column.mirror("YZ").cut(pocket).mirror("YZ")
        towers.append(driver_snap(left,y).mirror("YZ"))
    return towers


CAP_SEAT_Z = 32.0
CAP_EAR_TOP = 36.4
CAP_LAND_R = 5.65
PCB_SEAT_Z = 74.2-MAIN_BOARD_DROP
PCB_PILOT_BOTTOM = PCB_SEAT_Z-5.3
FRONT_PCB_HOLES = [(35.883, 87.9), (-42., 90.5)]
REAR_PCB_HOLES = {"L": -40., "R": 46.5}
REAR_PCB_Y = -61.5+MAIN_BOARD_FORWARD

def clamp_landing(y, z, top):
    # Both mating parts use this outline at the screw.
    root = -76.9 if y < -65. else -52.5
    a, b = sorted((y, root))
    return cyl((44., y, z), CAP_LAND_R, top-z).fuse(
        box(44.-CAP_LAND_R, 44.+CAP_LAND_R, a, b, z, top))

def clamp_end_cut(y, z, top):
    limits = (-90.6, -78.65) if y < -65. else (-51.35, -36.)
    return box(32., 54., *limits, z, top)

def rear_motor_clearance(side):
    a, b = sorted((side*17.5, side*68.3))
    return cyl((a, -65., REAR_AXIS_Z), 12.98, b-a, (1, 0, 0))

def motor_clamps():
    for side,tag in [(-1,"L"),(1,"R")]:
        a,b=sorted([side*24.,side*61.55])
        # Concentric inner and outer arcs retain constant thickness over the motor.
        s = cyl((a,-65.,REAR_AXIS_Z),16.40,b-a,(1,0,0)).intersect(
            box(a,b,-82.,-48.,CAP_SEAT_Z,47.))
        round_hole = cyl((a-.1,-65.,REAR_AXIS_Z),12.98,b-a+.2,(1,0,0))
        for y in [-84.5, -44.5]:
            ear = clamp_landing(y, CAP_SEAT_Z, CAP_EAR_TOP)
            if side < 0:
                ear = ear.mirror("YZ")
            s = s.fuse(ear)
        # Root the PCB post in the forward ear shoulder. The screw axis
        # remains clear down to its landing once the PCB is lifted off.
        x = REAR_PCB_HOLES[tag]
        post = cyl((x,REAR_PCB_Y,CAP_SEAT_Z),5.2,PCB_SEAT_Z-CAP_SEAT_Z)
        pilot = cyl((x,REAR_PCB_Y,PCB_PILOT_BOTTOM), 2.14, PCB_SEAT_Z-PCB_PILOT_BOTTOM+.1)
        fasteners = [cyl((side*44.,y,31.8), 1.72, 5.0) for y in [-84.5,-44.5]]
        save("Clamp_"+tag, s.fuse(post).cut(round_hole,pilot,*fasteners))

def extend_front(s):
    # Separate the steering station from the battery exit.
    seam=36.15
    # Clear the old posts above their junction with the kingpin yoke.
    upper_cuts=[box(x-12.,x+12.,y-8.6,y+8.6,43.5,80.) for x,y in FRONT_PCB_HOLES]
    # The right crosspiece has a residual ledge above its 44 mm top face.
    upper_cuts.append(box(45.,51.2,79.3,96.5,44.,80.))
    forward=s.intersect(box(-88,88,seam,146,3,80)).cut(*upper_cuts)
    back=s.cut(box(-88,88,seam,146,3,80))
    section=s.intersect(box(-88,88,seam,seam+.02,3,80))
    webs=[]
    for face in section.Faces():
        b=bounds(face)
        if abs(b[2]-seam)<.0001 and abs(b[3]-seam)<.0001:
            webs.append(cq.Solid.extrudeLinear(face.outerWire(),face.innerWires(),V(0,FRONT_MOVE,0)))
    parts=[move(forward,y=FRONT_MOVE),*webs]
    return one(back.fuse(*parts))

def front_pcb_supports(body):
    for x, y in FRONT_PCB_HOLES:
        top_y = y+MAIN_BOARD_FORWARD
        # Keep the column coaxial with its PCB insert all the way to the floor.
        brace = cyl((x,top_y,9.45),5.4,PCB_SEAT_Z-9.45)
        pilot = cyl((x, top_y, PCB_PILOT_BOTTOM), 2.08, PCB_SEAT_Z-PCB_PILOT_BOTTOM+.1)
        brace = brace.cut(pilot)
        if x < 0:
            # The connector crosses the seat rim. The insert still sits on
            # its blind floor and has a full circular seat below the relief.
            brace = brace.cut(box(x-6., x+6., top_y-6., top_y-1.75, PCB_SEAT_Z-1.6, PCB_SEAT_Z+.8))
        body = one(body.fuse(brace, tol=1.e-5))
    return body

def trim_battery_perimeter(body):
    # The bay wall and its floor previously ended on independent outlines.
    # Cut the two transitions through both of them to give each corner one face.
    def trim(points):
        wire = cq.Wire.makePolygon([V(x,y,4.9) for x,y in points],close=True)
        return cq.Solid.extrudeLinear(wire,[],V(0,0,58.))
    for side, half_width in [(-1,72.85),(1,70.8)]:
        front = trim([(side*half_width,30.65),(side*57.335,36.18),
                      (side*57.335,36.24),(side*79.,36.24),(side*79.,30.65)])
        rear = trim([(side*65.5,-29.6),(side*half_width,-24.2),
                     (side*79.,-24.2),(side*79.,-29.6)])
        body = body.cut(front,rear)
    # Preserve the finger openings while removing the remaining outer floor tabs.
    return one(body.cut(box(70.8,80.,-24.2,30.66,5.,10.)))

def battery_latches(body):
    # The existing roof rails and opposite wall keep the packs seated. A
    # separate floor spring for each pack blocks its sideways exit on a square
    # shoulder. Each blade is printed flat along its length.
    for y in BATTERY_LATCH_Y:
        half = BATTERY_LATCH_WIDTH / 2
        clearance = half + 1.25
        slot = rectxy(28.4, 78.2, y-clearance, y+clearance, 5.11, 4.84, 2.25)
        profile = [(25.6,5.25),(77.0,5.25),(77.0,8.75),(75.35,8.75),
                   (71.0,BATTERY_LATCH_TIP),(BATTERY_LATCH_X,BATTERY_LATCH_TIP),
                   (BATTERY_LATCH_X,8.75),(33.0,8.75),(29.0,9.85),(25.6,9.85)]
        blade = xz(profile, y-half, y+half)
        # Round the exposed press pad in plan without reducing the hook or root.
        outline = rectxy(25.2, 77.0, y-half, y+half, 5.20, 7.68, 1.65)
        body = one(body.cut(slot).fuse(blade.intersect(outline)))
    return body

def steer_yoke_edges(body):
    # On the lower fork, retain the complete journal and screw-access region.
    # The two outer corners taper back toward that region at the base.
    lower_ends = [
        yz([(83.65,17.6),(88.6,17.6),(88.6,18.86),(83.65,23.81)],54.,64.6),
        yz([(95.45,17.6),(100.25,17.6),(100.25,23.66),(95.45,18.86)],54.,64.6),
    ]
    lower_tip = xz([(61.0,18.87),(65.3,23.17),(65.3,17.6),(61.0,17.6)],83.65,100.25)
    # Protect the lower journal's load-bearing arc and diagonal shoulders.
    keep_journal = cyl((57.,92.,17.5),6.25,27.2)
    cutters = [c.cut(keep_journal) for c in [*lower_ends,lower_tip]]
    # End the open slot outside the contact footprint with broad visible faces.
    # This clips the thin corners that would survive a full circular keeper.
    outline = [(61.55,83.65),(61.55,87.6),(60.68,89.07),(60.68,94.93),
               (61.55,96.4),(61.55,100.25),(65.1,100.25),(65.1,83.65)]
    end = cq.Wire.makePolygon([V(x,y,17.6) for x,y in outline],close=True)
    cutters.append(cq.Solid.extrudeLinear(end,[],V(0,0,6.82)))
    return one(body.cut(*cutters,*(c.mirror("YZ") for c in cutters)))

def relocate_steering_yokes(body):
    # Carry the bearing surfaces to the new vertical pivot line.
    clearing = box(42.95,73.,83.5,105.1,17.75,44.46)
    floor = body.cut(clearing,clearing.mirror("YZ"))
    lower = move(body.intersect(box(48.,63.3,84.3,99.8,17.7,24.30)),x=KINGPIN_SHIFT)
    axle_y = FRONT_AXLE_Y + FRONT_MOVE
    landing = xz([(40.,5.25),(57.3,5.25),(72.45,19.24),(40.,19.24)],
                 84.35,100.1)
    # Meet the adjacent camera-side floor with one slope instead of a riser.
    landing = landing.cut(yz([(98.58,19.24),(100.12,17.73),(100.12,19.50),
                              (98.58,19.50)],39.8,72.55))
    entry = cyl((KINGPIN_X,axle_y,5.15),5.35,6.46)
    roof = cq.Solid.makeCone(5.35,.30,5.14,V(KINGPIN_X,axle_y,11.6))
    landing = landing.cut(entry,roof)
    # The walls meet at the upper journal above the steering sweep.
    def arch(stations):
        return cq.Solid.makeLoft([
            cq.Workplane("XY",origin=(0,0,z)).polyline([
                (x0,y0),(x1,y0),(x1,y1),(x0,y1)]).close().val()
            for z,x0,x1,y0,y1 in stations],True)
    z = 39.48 + UPPER_PIVOT_RISE
    top = 44.10 + UPPER_PIVOT_RISE
    front = arch([(8.2,41.2,48.2,102.1,106.45),(27.,42.,60.,102.1,106.45),
                  (33.5,42.,65.5,101.9,106.40),(37.,43.,68.,101.4,106.2),
                  (41.5,44.1,70.1,97.7,105.6),(z,45.,71.6,94.55,104.1),
                  (top,45.,70.2,94.55,104.1)])
    rear = arch([(15.9,42.6,48.,87.8,92.),(29.,43.8,51.5,91.76,96.5),
                 (36.7,44.5,56.25,90.60,95.65),(39.,45.70,60.66,86.87,93.90),
                 (40.5,46.48,63.53,85.39,92.76),(41.5,47.,65.45,84.90,92.),
                 (z,50.,71.6,84.15,92.),(top,51.,70.2,84.15,92.)])
    root = arch([(8.2,34.,38.2,87.4,103.8),(24.,33.7,44.2,88.9,103.8),
                 (29.,33.5,47.7,90.3,104.),(36.7,33.5,55.6,90.3,103.9),
                 (41.5,33.5,60.9,84.90,105.6),(z,39.,64.,84.15,104.1),
                 (top,40.,64.,84.15,104.1)])
    def relief(points):
        outline = cq.Wire.makePolygon([V(x,y,39.) for x,y in points],close=True)
        return cq.Solid.extrudeLinear(outline,[],V(0,0,16.))
    reliefs = [
        relief([(71.95,94.9),(70.45,97.3),(63.8,105.2),(77.,107.),(80.,94.9)]),
        relief([(65.7,81.),(67.7,84.9),(70.5,87.25),(72.05,89.07),(80.,89.07),(80.,81.)]),
    ]
    # Keep the thrust face and fork tips while opening the sweep between them.
    journal_z = 40.30 + UPPER_PIVOT_RISE
    taper_z = 38.15 + UPPER_PIVOT_RISE
    entry_z = z-8.8
    bore = cyl((KINGPIN_X,axle_y,journal_z-.01),3.72,5.15)
    seat = cq.Solid.makeCone(5.45,3.72,journal_z-taper_z,V(KINGPIN_X,axle_y,taper_z))
    lead_in = cq.Solid.makeCone(8.1,5.45,taper_z-entry_z,V(KINGPIN_X,axle_y,entry_z))
    thrust_z = 44.18
    thrust_r = 3.72 + (5.45-3.72)*(journal_z-thrust_z)/(journal_z-taper_z)
    sweep_radius = 6.15
    transition = cq.Solid.makeCone(sweep_radius,thrust_r,thrust_z-taper_z,V(KINGPIN_X,axle_y,taper_z))
    sweep = cq.Solid.makeCone(9.65,sweep_radius,taper_z-entry_z,V(KINGPIN_X,axle_y,entry_z))
    # Follow the outside face at the lower entry so a printable wall remains
    # before the full-width sweep opens higher in the arch.
    sweep_limit = yz([(90.75,entry_z-.01),(97.30,entry_z-.01),
                      (97.30,thrust_z+.01),(86.70,thrust_z+.01),
                      (86.70,39.86),(90.45,36.70)],56.,74.50)
    sweep = sweep.fuse(transition).intersect(sweep_limit)
    opening = yz([(87.55,taper_z-1.25),(96.45,taper_z-1.25),
                  (97.5,taper_z),(95.94,journal_z),(94.93,journal_z+1.18),
                  (94.93,journal_z+5.),(89.07,journal_z+5.),
                  (89.07,journal_z+1.18),(88.06,journal_z),(86.5,taper_z)],
                 KINGPIN_X-.015,74.5)
    arch_walls = front.fuse(rear,root).cut(bore,seat,lead_in,sweep,opening,*reliefs)
    yoke = lower.fuse(landing,arch_walls)
    fused, = floor.fuse(yoke,yoke.mirror("YZ")).Solids()
    # The continuous arch closes a vestigial void in the imported left root.
    return one(cq.Solid.makeSolid(fused.outerShell()))

def chassis():
    base=src("Open_Chassis")
    # Retain the screw pedestals while removing the previous battery rails and the
    # asymmetric driver tongue support. Rebuild uninterrupted floors under the bays.
    work=box(-80,80,-43,34.12,9.85,67)
    protect=[]
    for side in [-1,1]:
        protect.append(cyl((side*44,-44.5,5),8.00,30))
    base=base.cut(work.cut(*protect),box(-28.4,-12.8,-49,-32,15.8,62.0))
    base=base.cut(box(-88,88,119.5,145,4,82))
    # Cut the corners behind the lenses back from the turning tire at full lock.
    outline=[(63.,98.),(55.,108.),(50.,114.),(46.8,120.),(88.,120.),(88.,98.)]
    wing=cq.Solid.extrudeLinear(cq.Wire.makePolygon([V(x,y,3) for x,y in outline],close=True),[],V(0,0,80))
    base=base.cut(wing,wing.mirror("YZ"))
    rear_ramp = yz([(-109, 0), (-84.9, 0), (-84.9, 5.25), (-96.9, 21.09),
                   (-109, 21.09)], -88, 88)
    rear_toe = yz([(-109, 0), (-94.4, 0), (-94.4, 21.0), (-101., 32.),
                  (-109, 32.)], -88, 88)
    # Lift the previous tray supports away from the original bumper surface.
    old_driver_mount = yz([(-106.,20.6),(-95.,20.6),(-86.,11.6),
                           (-86.,64.),(-106.,64.)], -32.,32.)
    # End the side flange before the ramp tapers it to a thin lip.
    rear_edge = [(62., -105.), (62., -86.2), (74., -82.3), (88., -82.3), (88., -105.)]
    rear_corner = cq.Solid.extrudeLinear(
        cq.Wire.makePolygon([V(x,y,0.) for x,y in rear_edge],close=True), [], V(0,0,22.)
    )
    # The end of the upper ramp meets the 9.85 mm floor without the old 0.05 mm step.
    ramp_top_blend = yz([(-84.32, 9.80), (-84.32, 9.92), (-84.25, 9.85),
                         (-84.25, 9.80)], -62., 62.)
    base=base.cut(rear_ramp, rear_toe, old_driver_mount, rear_corner,
                  rear_corner.mirror("YZ")).fuse(ramp_top_blend)
    # Real ride-height increase with unchanged tires: axle centres drop in the
    # chassis coordinate system, then the assembled chassis rises in world Z.
    for side in [-1,1]:
        lo,hi=sorted((side*31.95,side*69.8))
        base=base.cut(box(lo,hi,-78.65,-51.35,9.85,15.8))
        motor_clearance = rear_motor_clearance(side)
        base=base.cut(motor_clearance)
        # Keep the round seats for the countersunk heads and locate the metal
        # foot at the equal-track position.
        for leftx in [42.5,56.5]:
            for y in [-73.,-57.]:
                x=side*(leftx+REAR_MOUNT_SHIFT)
                base=base.fuse(cyl((side*leftx,y,5.25),5.5,4.60),cyl((x,y,5.25),5.2,4.6))
                base=base.cut(cyl((x,y,5.1),2.25,5.1),cyl((x,y,5.1),4.16,.25))
        relative=lambda x: side*(x+REAR_MOUNT_SHIFT)
        xmin,xmax=sorted((relative(29.4),relative(70.0)))
        # Clear the old ledges through the ends of the motor bay before
        # adding the locating rails. Leave the screw pillars rooted.
        pillar_y = (-84.5,-44.5)
        rail_clear = cq.Compound.makeCompound([cyl((side*44.,y,9.8),CAP_LAND_R,6.4)
                                               for y in pillar_y])
        bay = box(xmin,xmax,-84.15,-45.85,9.85,16.05).cut(rail_clear)
        bay_limit = box(xmin,xmax,-84.15,-45.85,16.05,17.50)
        transitions = []
        for y in pillar_y:
            origin = (side*44.,y,16.05)
            ramp = cq.Solid.makeCone(CAP_LAND_R,5.95,1.45,V(*origin))
            transitions.append(cyl(origin,5.95,1.45).cut(ramp).intersect(bay_limit))
        base=base.cut(bay,*transitions)
        for y0,y1 in [(-81.45,-78.65),(-51.35,-48.55)]:
            x0,x1=sorted((relative(35.9),relative(59.7)))
            base=base.fuse(rectxy(x0,x1,y0,y1,9.55,2.70,.85))
        x0,x1=sorted((relative(31.5),relative(34.10)))
        for y0,y1 in [(-76.8,-71.1),(-58.9,-53.2)]:
            base=base.fuse(rectxy(x0,x1,y0,y1,9.55,2.70,.65))
        for y in [-84.5, -44.5]:
            # Start above the rear ramp's upper skin so the screw-land trim
            # cannot cut through the chassis floor.
            cut = clamp_end_cut(y, 18.0, CAP_SEAT_Z+.05)
            pedestal = clamp_landing(y, 17.5, CAP_SEAT_Z)
            if side < 0:
                cut, pedestal = cut.mirror("YZ"), pedestal.mirror("YZ")
            insert_pilot = cyl((side*44., y, 26.5), 2.08, 5.6)
            base = base.cut(cut).fuse(pedestal).cut(motor_clearance, insert_pilot)
    old_floor_lip = box(-80.,BATTERY_WALL_X,-38.+BAY_MOVE,25.3+BAY_MOVE,5.,10.)
    base=base.cut(old_floor_lip).fuse(*battery_fixtures(),*driver_towers(rear_ramp,rear_toe)).clean()
    # Continue both lower battery lead-ins up to the straight wall faces.
    bay_rear_step = yz([(-23.45, 16.70), (-23.75, 17.12),
                        (-23.35, 17.12), (-23.35, 16.70)], -69.45, 69.80)
    bay_front_step = yz([(30.85, 16.70), (31.15, 17.12),
                         (30.75, 17.12), (30.75, 16.70)], -69.45, 69.80)
    base=base.cut(bay_rear_step, bay_front_step)
    # Cut the entrance scallops through the original floor too.
    for cy in [-19.5+BAY_MOVE,8.5+BAY_MOVE]:
        base=base.cut(cyl((68.6,cy,4.5),8.4,7.0),box(68.6,76,cy-8.4,cy+8.4,4.5,11.5))
    # Roll the outer edge of the lower yoke away from the dropped axle housing,
    # preserving the kingpin thrust seat and its load-carrying root.
    for side in [-1,1]:
        x=57*side
        lo,hi=sorted((side*58.62,side*66.5))
        avoid=cq.Solid.makeCone(5.40,3.84,1.75,V(x,78,22.52))
        nib=box(lo,hi,66.8,89.3,22.52,24.27).cut(avoid)
        base=base.cut(nib)
    body = extend_front(servo_open(base))
    # Blend the projecting bumper strip into the camera plate's front face.
    front_lip = yz([(111., 0.), (129.2, 31.), (129.2, 56.),
                    (152., 56.), (152., 0.)], -88, 88)
    side_limit = xz([(43.5, 0.), (43.5, 29.5), (46.5, 38.2),
                     (75., 38.2), (75., 0.)], 104., 152.)
    outline = [(58.2,104.), (43.5,110.), (43.5,152.), (75.,152.), (75.,104.)]
    side_clip = cq.Solid.extrudeLinear(
        cq.Wire.makePolygon([V(x,y,0.) for x,y in outline],close=True), [], V(0,0,39.)
    ).intersect(side_limit)
    body = one(body.cut(front_lip, side_clip, side_clip.mirror("YZ")))
    body = steer_yoke_edges(battery_latches(trim_battery_perimeter(body)))
    save("Chassis", front_pcb_supports(relocate_steering_yokes(body)))

def placed(n):
    if n in PRINTED:
        s=made(PRINTED[n])
    else:s=src(n)
    if n.startswith("Front_Bearing_"):
        inner, outer = BEARING_SEATS
        start = (inner if n.endswith("1") else outer)[0]
        size = s.BoundingBox()
        old_start = size.xmin if s.Center().x > 0 else -size.xmax
        sign = 1 if s.Center().x > 0 else -1
        return move(s,x=sign*(start-old_start),y=FRONT_MOVE)
    if n.startswith(("Front_Wheel_","Front_Hub_","Front_Shaft_")):
        return move(s,y=FRONT_MOVE)
    if n.startswith(("Rear_Motor_","Rear_Hub_","Rear_Wheel_","Motor_Face_Screw_","Motor_L_Bracket_",
                     "Motor_Bracket_M4_")):
        # Keep the purchased kit rigid, including the complete 5 mm hex engagement.
        # The default assembly uses equal nominal front/rear track.
        sign=1 if s.Center().x>0 else -1
        return move(s,x=sign*REAR_MOUNT_SHIFT)
    if n in ("Battery_A_Board","Battery_B_Motors"):
        return move(s,y=BAY_MOVE,z=LIFT)
    if n == "VENTUNO_Q" or n.startswith(("PCB_HeatSet_Insert_", "PCB_Insert_Bolt_")):
        return move(s,y=MAIN_BOARD_FORWARD,z=LIFT-MAIN_BOARD_DROP)
    if n.startswith("MDD3A_"):
        return move(driver_rotation(s),z=LIFT)
    front=n.startswith(("Knuckle_","Camera_","Steering_Servo","Servo_","Tie_Rod_","Single_Arm_","Delivered_Single_Arm"))
    return move(s,y=FRONT_MOVE if front else 0,z=LIFT)
def assembly():
    inventory=json.loads((WORK/"source"/"parts.json").read_text())
    for n,out in PRINTED.items():
        if out == "Tie_rod":
            save(out,steering_tie_rod(src(n)))
        elif out == "Pushrod":
            save(out,steering_pushrod(src(n)))
        elif out == "MG90S_adapter":
            save(out,src(n))
    a=cq.Assembly(name="RC_physical_fit")
    for n,col in inventory.items():
        if n in REMOVED_DRIVER_HARDWARE or n in REMOVED_AXLE_RETAINERS: continue
        s=placed(n)
        a.add(s,name=n,color=cq.Color(*(col or [.5,.55,.56,1])))
    a.export(str(WORK/"Assembly.step"))
    print("STEP",len(a.objects)-1,flush=True)
CHASSIS = "Open_Chassis"

def native_command(command_name, **params):
    return {"command": command_name, "params": params}

def native_feature(command_name, name, operation, *, body=CHASSIS, **params):
    return native_command(command_name, name=name, operation=operation, targets=[body], **params)

def native_parameter(name, value, comment):
    return native_command("parameters.add", name=name, expression=str(value), unit="mm", favorite=True, comment=comment)

def native_prism(name, origin, axes, points, distance, operation, direction="positive"):
    return [
        native_command("sketch.create", name=name, plane={"origin": origin, "x_dir": axes[0], "y_dir": axes[1]}),
        native_command("sketch.line", points=points, closed=True, infer=False),
        native_command("sketch.finish"),
        native_feature("solid.extrude", name, operation, sketch=name, distance=distance, direction=direction),
    ]

def native_mount_features():
    yz_axes = ([0, 1, 0], [0, 0, 1])
    xz_axes = ([1, 0, 0], [0, 0, 1])
    xy_axes = ([1, 0, 0], [0, 1, 0])
    rows = [
        native_parameter("ServoMountWidth", 10.8, "서보 하중을 차체로 전달하는 각 받침의 X 폭"),
        native_parameter("ServoCableRampStart", 10.6, "우측 열린 배선 통로의 자립 경사 시작 Z"),
        native_parameter("CameraRootFillet", 10.0, "카메라판과 바닥 경사의 안쪽 접합부 필렛 반지름"),
        native_parameter("CameraWindowHalfWidth", 6.4, "카메라 경량화 창의 반 폭"),
        native_command("sketch.edit", sketch="Chassis 일체형 앞범퍼"),
        native_command("sketch.fillet", point="l5.end", radius="CameraRootFillet"),
        native_command("sketch.finish"),
    ]
    for side, screw_x, inner_x, sign in (("L", -18.9, -17.0, -1), ("R", 8.5, 6.6, 1)):
        rear_top_y = 63.0
        rows += native_prism(
            f"서보 {side} 넓은 일체형 받침", [inner_x, 0, 0], yz_axes,
            [[58.5, 7.65], [79.25, 7.65], [79.25, 26.15],
             [rear_top_y, 26.15], [58.5, 19.0]],
            "ServoMountWidth", "join", "negative" if sign < 0 else "positive",
        )
        for label, radius, z, height in (
            ("나사 파일럿", 1.15, 21.55, 4.7),
            ("인서트 자리", 1.478, 23.1, 3.2),
        ):
            rows.append(native_feature("solid.cylinder", f"서보 {side} {label}", "cut",
                                base=[screw_x, 74.0, z], radius=radius, height=height, axis="Z"))
        # The screw axis is 1.9 mm from the servo case. Open the side of
        # the seat so that the cylindrical wall does not taper to a thin lip.
        rows += native_prism(
            f"서보 {side} 인서트 개방 안착면", [0, 0, 21.55], xy_axes,
            [[screw_x-sign*.55, 72.95], [inner_x-sign*.15, 70.9],
             [inner_x-sign*.15, 77.1], [screw_x-sign*.55, 75.05]],
            4.75, "cut",
        )
    rows += native_prism(
        "서보 R 열린 배선 통로 자립 경사", [6.6, 0, 0], yz_axes,
        [[67.0, 7.5], [79.6, 7.5], [79.6, "ServoCableRampStart + 14.1"],
         [78.8, "ServoCableRampStart + 13.2"], [67.0, "ServoCableRampStart"]],
        "ServoMountWidth + 0.05", "cut",
    )
    rows += native_prism(
        "카메라 중앙 경량화 개구부", [0, 124.4, 0], xz_axes,
        [[-8.0, 50.0], [8.0, 50.0], [13.5, 60.2], [13.5, 61.0],
         [-13.5, 61.0], [-13.5, 60.2]],
        5.0, "cut", "negative",
    )
    for side, center in (("L", -30), ("R", 30)):
        left = f"{center} - CameraWindowHalfWidth"
        right = f"{center} + CameraWindowHalfWidth"
        rows += native_prism(
            f"카메라 {side} 경량화 창", [0, 124.4, 0], xz_axes,
            [[left + " + 2", 50.0], [right + " - 2", 50.0], [right, 52.0],
             [right, 66.6], [center, "66.6 + 1.15 * CameraWindowHalfWidth"],
             [left, 66.6], [left, 52.0]],
            5.0, "cut", "negative",
        )
    return rows

def update_native_mounts(source, destination, chassis_step):
    if source.resolve() == destination.resolve():
        raise ValueError("Choose a separate destination for validation before replacing the original")
    with ZipFile(source) as design:
        document = json.loads(design.read("document.json"))
    names = {entry["name"] for entry in document["params"]}
    if "ServoMountWidth" in names or "CameraWindowHalfWidth" in names:
        raise ValueError("The mounting features already exist. Edit the named parameters in SolidCraft.")
    rows = [native_command("component.activate", component="Chassis")]
    rows += native_mount_features()
    rows += [native_command("file.export", path=str(chassis_step.resolve()), bodies=[CHASSIS])]
    rows += [native_command("component.activate", component="root")]
    script = destination.with_suffix(".mounts.json")
    script.write_text(json.dumps({"commands": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    subprocess.run(
        ["solidcraft-cli", "run", str(script), "--in", str(source), "--save", str(destination),
         "--results", "--json-out", str(destination.with_suffix(".mounts-result.json"))],
        check=True,
    )


SERVO_INSERTS = ("Servo_Ear_M2_Insert_A", "Servo_Ear_M2_Insert_B")


def camera_cut_profiles(name, profiles, front_y, depth):
    return [
        native_command("sketch.create", name=name,
                       plane={"origin": [0, front_y, 0], "x_dir": [1, 0, 0], "y_dir": [0, 0, 1]}),
        *(native_command("sketch.line", points=outline, closed=True, infer=False) for outline in profiles),
        native_command("sketch.finish"),
        native_feature("solid.extrude", name, "cut", sketch=name, distance=depth),
    ]


def front_wheel_clearance_features():
    # The relief widens outward as it rises. The beveled plan boundaries
    # retain the steering socket and keep the exposed slopes self-supporting.
    boundaries = (
        ("차체 쪽", [(65.0, 54.0), (69.2, 49.3), (85.75, 58.7), (86.15, 58.9),
                    (90.5, 62.52), (90.85, 64.0), (91.7, 78.0)]),
        ("범퍼 쪽", [(92.2, 77.0), (93.3, 70.0), (94.0, 62.75), (94.42, 62.35),
                    (98.28, 59.6), (101.5, 57.4), (104.0, 70.0)]),
    )
    rows = []
    for side, sign in (("L", -1), ("R", 1)):
        for area, boundary in boundaries:
            name = f"앞바퀴 {side} {area} 조향 여유"
            sketches = []
            for label, z in (("하단", 7.55), ("상단", 21.70)):
                shift = 1.10 * (z - 7.55)
                outline = [[sign * (x + shift), y] for y, x in boundary]
                outline += [[sign * 104.0, boundary[-1][0]], [sign * 104.0, boundary[0][0]]]
                sketch = f"{name} {label} 단면"
                sketches.append({"sketch": sketch})
                rows += [
                    native_command("sketch.create", name=sketch, plane="XY", offset=z),
                    native_command("sketch.line", points=outline, closed=True, infer=False),
                    native_command("sketch.finish"),
                ]
            rows.append(native_feature("solid.loft", name, "cut", sections=sketches))
    return rows


def native_fit_features(document):
    obsolete = {
        "Chassis 서보 통과홀 L", "Chassis 서보 통과홀 R",
        "Chassis 서보 인서트홀 L", "Chassis 서보 인서트홀 R",
        "서보 L 나사 파일럿", "서보 R 나사 파일럿",
        "서보 L 인서트 자리", "서보 R 인서트 자리",
        "서보 L 인서트 개방 안착면", "서보 R 인서트 개방 안착면",
        "Chassis 카메라 판 연속 보강", "Chassis 카메라 구멍 지붕",
    }
    found = [feature for feature in document["features"] if feature.get("name") in obsolete]
    if {feature["name"] for feature in found} != obsolete:
        raise ValueError("Use the previous RC assembly with the open servo wiring ramp and camera fillet")
    rows = [
        native_command("component.activate", component="Chassis"),
        native_command("timeline.delete", features=[feature["id"] for feature in found]),
        native_parameter("ServoM2PilotDiameter", 1.65, "서보 M2 스크류 직접 체결용 파일럿 홀 지름"),
        native_parameter("ServoM2PilotDepth", 4.10, "서보 착좌면부터 M2 막힌 파일럿 홀 바닥까지 깊이"),
        native_parameter("CameraRampWindowHalfWidth", 8.0, "앞쪽 경사 지지대 경량화 창의 반 폭"),
    ]
    for side, x in (("L", -18.9), ("R", 8.5)):
        rows.append(native_feature(
            "solid.cylinder", f"서보 {side} M2 직접 체결 구멍", "cut",
            base=[x, 74.0, "26.15 - ServoM2PilotDepth"], radius="ServoM2PilotDiameter / 2",
            height="ServoM2PilotDepth + 0.10", axis="Z",
        ))
    # The original Ø2.36 bores are the screw clearance. Make one sketch
    # with eight tangent-sided roofs so every bore is cut exactly once.
    hole_radius = 1.18
    roof_angle = math.radians(57)
    half_chord = hole_radius * math.sin(roof_angle)
    tangent_height = hole_radius * math.cos(roof_angle)
    peak_height = hole_radius / math.cos(roof_angle)
    roofs = []
    for x in (-40.0, -20.0, 20.0, 40.0):
        for z in (61.4, 74.4):
            roofs.append([
                [x - half_chord, z + tangent_height],
                [x + half_chord, z + tangent_height],
                [x, z + peak_height],
            ])
    rows += camera_cut_profiles("카메라 체결홀 8개 자립 지붕", roofs, 129.35, "CameraPlateThickness + 0.30")
    # The lower strap stays solid to Z15.9, and every roof closes below
    # the camera plate fillet. Vertical rails carry the plate to the floor.
    reliefs = []
    for center in (-30, -10, 10, 30):
        left = f"{center} - CameraRampWindowHalfWidth"
        right = f"{center} + CameraRampWindowHalfWidth"
        reliefs.append([
            [left + " + 1.5", 15.9], [right + " - 1.5", 15.9],
            [right, 17.4], [right, 22.0], [center, "22.0 + 1.15 * CameraRampWindowHalfWidth"],
            [left, 22.0], [left, 17.4],
        ])
    rows += camera_cut_profiles("카메라 경사 지지대 경량화 창 4개", reliefs, 129.35, 17.7)
    rows += front_wheel_clearance_features()
    for name in SERVO_INSERTS:
        rows += [
            native_command("component.activate", component=name),
            native_command("solid.remove", bodies=[name]),
        ]
    rows.append(native_command("component.activate", component="Chassis"))
    return rows


def native_camera_frame_features(document):
    old_windows = [
        f["id"] for f in document["features"]
        if f.get("name") == "카메라 경사 지지대 경량화 창 4개"
    ]
    parameter_names = {entry["name"] for entry in document["params"]}
    if "CameraRootFillet" not in parameter_names or len(old_windows) not in (0, 2):
        raise ValueError("Use the editable camera support with the existing root fillet")
    rows = [native_command("component.activate", component="Chassis")]
    if old_windows:
        rows.append(native_command("timeline.delete", features=old_windows))
    rows += [
        native_parameter("CameraFrameHalfWidth", 30.0, "카메라 받침 중앙 관통부의 반 폭"),
        native_parameter("CameraPostTieWidth", 4.8, "보드 기둥에서 카메라판으로 이어지는 링크의 폭"),
    ]
    left, right = "-CameraFrameHalfWidth", "CameraFrameHalfWidth"
    outline = [
        [left + " + 3", 16.5], [right + " - 3", 16.5],
        [right, 19.5], [0.0, 47.5], [left, 19.5],
    ]
    rows += camera_cut_profiles("카메라 받침 중앙 관통부", [outline], 129.35, 17.95)
    for side, x, post_y in (("L", -41.0, 99.5), ("R", 35.883, 96.9)):
        # Grow from both the post and the foot of the inclined camera plate.
        # The two undersides meet under the short upper link.
        post_face = post_y + 2.4
        knee_y, knee_z = 113.45, 40.4
        post_base = knee_z - (knee_y - post_face) / .93
        rows += native_prism(
            f"카메라판 {side} 보드 기둥 연결 보강", [x, 0, 0], ([0, 1, 0], [0, 0, 1]),
            [[post_face, post_base], [knee_y, knee_z], [123.85, 28.3],
             [125.9, 31.0], [125.9, 44.7], [post_face, 44.7]],
            "CameraPostTieWidth", "join", "symmetric",
        )
    return rows


def update_native_fit(source, destination, chassis_step, features=native_fit_features):
    if source.resolve() == destination.resolve():
        raise ValueError("Choose a separate destination for validation before replacing the original")
    with ZipFile(source) as design:
        document = json.loads(design.read("document.json"))
    rows = features(document)
    rows += [
        native_command("file.export", path=str(chassis_step.resolve()), bodies=[CHASSIS]),
        native_command("component.activate", component="root"),
        native_command("document.inspect"),
    ]
    script = destination.with_suffix(".fit.json")
    script.write_text(json.dumps({"commands": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    subprocess.run(
        ["solidcraft-cli", "run", str(script), "--in", str(source), "--save", str(destination),
         "--results", "--json-out", str(destination.with_suffix(".fit-result.json"))],
        check=True,
    )


def update_native_camera_frame(source, destination, chassis_step):
    update_native_fit(source, destination, chassis_step, native_camera_frame_features)


def native_camera_rectangle_features(document):
    original_names = {
        "카메라 받침 중앙 관통부", "카메라판 L 보드 기둥 연결 보강", "카메라판 R 보드 기둥 연결 보강",
    }
    original = [feature["id"] for feature in document["features"] if feature.get("name") in original_names]
    if len(original) != 6 or not any(p["name"] == "CameraFrameHalfWidth" for p in document["params"]):
        raise ValueError("Expected the existing pointed camera opening and its editable width")
    bottom, top = "CameraOpeningBottom", "CameraOpeningTop"
    left, right = "-CameraFrameHalfWidth", "CameraFrameHalfWidth"
    rows = [native_command("component.activate", component="Chassis"),
            native_command("timeline.delete", features=original),
            native_parameter(bottom, 16.5, "카메라 받침 직사각 관통부 하단 Z"),
            native_parameter(top, 41.5, "트리 서포트로 받치는 관통부 평평한 천장 Z"),
            native_parameter("CameraPostTieBottom", 35.0, "카메라판에서 보드 기둥으로 이어지는 평평한 연결대 하면 Z")]
    rows += camera_cut_profiles("카메라 받침 중앙 직사각 관통부",
                                [[[left, bottom], [right, bottom], [right, top], [left, top]]],
                                129.35, 17.95)
    for side, x, post_face in (("L", -41.0, 101.9), ("R", 35.883, 99.3)):
        bottom_z = "CameraPostTieBottom"
        outline = [[post_face, bottom_z], [125.9, bottom_z], [125.9, 44.7], [post_face, 44.7]]
        rows += native_prism(f"카메라판 {side} 직사각 보드 기둥 연결대", [x, 0, 0],
                             ([0, 1, 0], [0, 0, 1]), outline, "CameraPostTieWidth", "join", "symmetric")
    return rows


def update_native_camera_rectangle(source, destination, chassis_step):
    update_native_fit(source, destination, chassis_step, native_camera_rectangle_features)


def board_post_blend(side, x, y):
    post_radius = 5.4
    sign = -1 if side == "L" else 1
    x = abs(x)

    def arc(center, start, end):
        a, b = (math.atan2(p[1] - center[1], p[0] - center[0]) for p in (start, end))
        angle = a + ((b - a + math.pi) % (2 * math.pi) - math.pi) / 2
        radius = math.dist(center, start)
        mid = (center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle))
        return native_command("sketch.arc.three_point", start=point(start), through=point(mid), end=point(end))

    def point(p):
        return [sign * p[0], p[1]]

    def tangent(center, radius):
        return tuple(p + (q - p) * post_radius / (post_radius + radius) for p, q in zip((x, y), center))

    # The lower arc is tangent to the inner face of the steering fork and
    # the upper arc meets its front face at the original Y98.25 datum.
    lower_r, upper_r = 1.8, 3.2
    lower_dx = 42.5 - lower_r - x
    lower_center = (x + lower_dx, y - math.sqrt((post_radius + lower_r)**2 - lower_dx**2))
    upper_dy = 98.25 + upper_r - y
    upper_center = (x + math.sqrt((post_radius + upper_r)**2 - upper_dy**2), y + upper_dy)
    lower_post, upper_post = tangent(lower_center, lower_r), tangent(upper_center, upper_r)
    lower_yoke, upper_yoke = (42.5, lower_center[1]), (upper_center[0], 98.25)
    end_x = max(43.2, upper_yoke[0] + .5)
    name = f"조향 포크 {side} 메인보드 기둥 곡면 연결"
    return [
        native_command("sketch.create", name=name, plane="XY", offset=11.95),
        arc(lower_center, lower_post, lower_yoke),
        native_command("sketch.line", points=[point(p) for p in (
            lower_yoke, (43.1, lower_yoke[1]), (43.1, 97.9),
            (end_x, 97.9), (end_x, 98.25), upper_yoke,
        )], infer=False),
        arc(upper_center, upper_yoke, upper_post),
        native_command("sketch.line", points=[point(p) for p in (upper_post, (x, y), lower_post)], infer=False),
        native_command("sketch.finish"),
        native_feature("solid.extrude", name, "join", sketch=name, distance="ForkPostBlendTop - 11.95"),
    ]


def pcb_bolt_relief(x, y, body, label):
    return native_feature("solid.cylinder", f"{label} M3×8 볼트 끝 여유", "cut", body=body,
                          base=[x, y, "69.6 - MainBoardBoltDepth"],
                          radius="MainBoardBoltClearance / 2", height="MainBoardBoltDepth + 0.12", axis="Z")


def adapter_horn_fit(document):
    body = "Single_Arm_Slide_Adapter"
    old_pocket = [f["id"] for f in document["features"] if f["name"] == "MG90S_adapter 일자 혼 미끄럼 자리"]
    if len(old_pocket) != 2:
        raise ValueError("Expected the original editable horn slot")
    slot_bottom = "HornArmSlotRoof - HornArmSlotHeight"
    rows = [native_command("component.activate", component="MG90S_adapter"),
            native_command("timeline.delete", features=old_pocket),
            native_command("parameters.change", name="HornSlotClearance", expression="6.72"),
            native_parameter("HornArmRadialClearance", .24, "순정 일자 혼 옆면의 조립 공차"),
            native_parameter("HornArmSlotHeight", 2.42, "일자 혼 전체 삽입 경로의 슬롯 높이"),
            native_parameter("HornArmSlotRoof", 41.16, "일자 혼 슬롯의 상면 Z"),
    ]
    for feature in ("MG90S_adapter 혼 외경 입구", "MG90S_adapter 혼 입구 평행 벽"):
        rows.append(native_command("timeline.edit", feature=feature, set={"height": slot_bottom + " - 36.75"}))

    # Draw the parallel offset of both taper sides and the rounded leading tip.
    nx = math.sqrt(1 - .09**2)
    tip_r, hub_r = "(1.78 + HornArmRadialClearance)", "(3.22 + HornArmRadialClearance)"
    tip_x, tip_y = f"{nx} * {tip_r}", f"58 - 0.09 * {tip_r}"
    hub_x, hub_y = f"{nx} * {hub_r}", f"74 - 0.09 * {hub_r}"
    name = "서보 어댑터 순정 혼 전체 삽입 슬롯"
    rows += [
        native_command("sketch.create", name=name, plane="XY", offset=slot_bottom),
        native_command("sketch.line", points=[[hub_r, 79.0], [hub_r, 74.0]], infer=False),
        native_command("sketch.arc.center_point", center=[0, 74], start=[hub_r, 74.0], end=[hub_x, hub_y], clockwise=True),
        native_command("sketch.line", points=[[hub_x, hub_y], [tip_x, tip_y]], infer=False),
        native_command("sketch.arc.three_point", start=[tip_x, tip_y], through=[0, f"58 - {tip_r}"],
                       end=[f"-({tip_x})", tip_y]),
        native_command("sketch.line", points=[[f"-({tip_x})", tip_y], [f"-({hub_x})", hub_y]], infer=False),
        native_command("sketch.arc.center_point", center=[0, 74], start=[f"-({hub_x})", hub_y],
                       end=[f"-{hub_r}", 74], clockwise=True),
        native_command("sketch.line", points=[[f"-{hub_r}", 74], [f"-{hub_r}", 79], [hub_r, 79]], infer=False),
        native_command("sketch.finish"),
        native_feature("solid.extrude", name, "cut", body=body, sketch=name, distance="HornArmSlotHeight"),
    ]
    return rows


def motor_cover_identification(side, body):
    x = -42.5 if side == "L" else 42.5
    y = -65.0
    if side == "L":
        glyph = [[(-2.2, 2.3), (-2.2, -2.3), (2.2, -2.3), (2.2, -1.1), (-1.0, -1.1), (-1.0, 2.3)]]
    else:
        glyph = [
            [(-2.35, -2.55), (-1.15, -2.55), (-1.15, -.53), (-.33, -.53),
             (1.28, -2.55), (2.65, -2.55), (1.10, -.47), (2.0, .44),
             (2.0, 1.70), (1.15, 2.55), (-2.35, 2.55)],
            [(-1.15, .52), (.67, .52), (.91, .76), (.91, 1.24), (.67, 1.48), (-1.15, 1.48)],
        ]
    name = f"모터 덮개 {side} {side}와 정면 화살표 음각"
    arrow = [(-1.0, -3.2), (1.0, -3.2), (1.0, .1), (2.6, .1), (0, 3.5), (-2.6, .1), (-1.0, .1)]
    return [
        native_command("sketch.create", name=name, plane="XY", offset="48.4 - MotorMarkDepth"),
        *(native_command("sketch.line", points=[[x - 6.0 + dx, y + dy] for dx, dy in loop], closed=True, infer=False)
          for loop in glyph),
        native_command("sketch.line", points=[[x + 5.0 + dx, y + dy] for dx, dy in arrow], closed=True, infer=False),
        native_command("sketch.finish"),
        native_feature("solid.extrude", name, "cut", body=body, sketch=name, distance="MotorMarkDepth + 0.2"),
    ]


def native_print_fit_features(document):
    rows = [native_command("component.activate", component="Chassis"),
            native_parameter("ForkPostBlendTop", 48.31, "조향 포크와 보드 기둥 연결 상면"),
            native_parameter("MainBoardBoltDepth", 9.0, "보드 받침 윗면부터 M3×8 볼트 끝 여유 깊이"),
            native_parameter("MainBoardBoltClearance", 3.45, "인서트 아래 볼트 끝 통과 지름"),
            native_parameter("TieRodEndSocketDiameter", 6.50, "좌우 너클 스냅축용 회전 홀 지름"),
            native_parameter("MotorMarkDepth", .9, "모터 덮개 외면 정면 화살표와 좌우 글자 최대 음각 깊이"),
    ]
    for side, x, y in (("L", -42.0, 99.5), ("R", 35.883, 96.9)):
        rows += board_post_blend(side, x, y)
        rows.append(pcb_bolt_relief(x, y, CHASSIS, f"앞 보드 {side}"))

    body = "Tie_Rod_Low_Snap_Pin"
    rows.append(native_command("component.activate", component="Tie_rod"))
    for side, x in (("L", -58.417540407), ("R", 58.417540407)):
        rows += [
            native_feature("solid.cylinder", f"타이로드 {side} 너클 회전 홀", "cut", body=body,
                           base=[x, 73.0, 37.10], radius="TieRodEndSocketDiameter / 2", height=3.20, axis="Z"),
            native_feature("solid.cone", f"타이로드 {side} 스냅 진입 모따기", "cut", body=body,
                           base=[x, 73.0, 37.15], radius="TieRodEndSocketDiameter / 2 + 0.23",
                           top_radius="TieRodEndSocketDiameter / 2", height=.30, axis="Z"),
        ]

    rows += adapter_horn_fit(document)
    for side, x in (("L", -40.0), ("R", 46.5)):
        body = f"Motor_Clamp_{side}"
        rows.append(native_command("component.activate", component=f"Clamp_{side}"))
        rows.append(pcb_bolt_relief(x, -52.5, body, f"뒤 보드 {side}"))
        rows += motor_cover_identification(side, body)
    for i, (x, y) in enumerate(((35.883, 96.9), (-42.0, 99.5), (46.5, -52.5), (-40.0, -52.5))):
        body = f"PCB_Insert_Bolt_{i}"
        rows.append(native_command("component.activate", component=body))
        rows.append(native_feature("solid.cylinder", f"{body} 기보유 M3×8 길이", "join", body=body,
                                   base=[x, y, 63.5971004], radius=1.5, height=3.10, axis="Z"))
    return rows


def update_native_parts(source, destination, parts_directory, make_features, bodies):
    if source.resolve() == destination.resolve():
        raise ValueError("Choose a separate destination for validation before replacing the original")
    with ZipFile(source) as design:
        document = json.loads(design.read("document.json"))
    rows = make_features(document)
    for body in bodies:
        rows.append(native_command("file.export", path=str((parts_directory / f"{body}.step").resolve()), bodies=[body]))
    rows.append(native_command("component.activate", component="root"))
    script = destination.with_suffix(".fit.json")
    script.write_text(json.dumps({"commands": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    subprocess.run(
        ["solidcraft-cli", "run", str(script), "--in", str(source), "--save", str(destination),
         "--results", "--json-out", str(destination.with_suffix(".fit-result.json"))],
        check=True,
    )


def update_native_print_fit(source, destination, parts_directory):
    bodies = (CHASSIS, "Tie_Rod_Low_Snap_Pin", "Single_Arm_Slide_Adapter", "Motor_Clamp_L", "Motor_Clamp_R",
              *(f"PCB_Insert_Bolt_{i}" for i in range(4)))
    update_native_parts(source, destination, parts_directory, native_print_fit_features, bodies)


def battery_guide_fit(label, wall_y, sign, clearance, knee_z, tip_y, ledge_width):
    axes = ([0, 1, 0], [0, 0, 1])
    name = f"배터리 {label} 맞춤 가이드와 바닥 받침"

    def shape(shift, drop, deck):
        y = f"{wall_y} + {sign} * ({shift})"
        outer_y = wall_y - .32 * sign
        step_y = y + f" + {sign * ledge_width}"
        return [[outer_y, 11.92], [step_y, 11.92], [step_y, deck], [y, deck],
                [y, f"{knee_z} + ({shift}) - ({drop})"], [tip_y, f"61.7 - ({drop})"],
                [tip_y, 62.2], [outer_y, 62.2]]

    fitted = shape(f"{clearance} - BatteryWallPlay", "BatteryRoofDrop", "12.25 + BatteryFloorRise")
    mouth = shape("0", "0", "12.22")
    rows = native_prism(name, [-69.65, 0, 0], axes, fitted, 136.65, "join")
    sections = []
    for end, x, outline in (("안쪽", 66.95, fitted), ("입구", 69.76, mouth)):
        sketch = f"{name} {end}"
        sections.append({"sketch": sketch})
        rows += [
            native_command("sketch.create", name=sketch, plane={"origin": [x, 0, 0], "x_dir": axes[0], "y_dir": axes[1]}),
            native_command("sketch.line", points=outline, closed=True, infer=False),
            native_command("sketch.finish"),
        ]
    rows.append(native_feature("solid.loft", f"배터리 {label} 입구 경사", "join", sections=sections))
    return rows


def native_battery_lock_features(document):
    def old_features(name):
        found = [f["id"] for f in document["features"] if f.get("name") == name]
        if len(found) != 2:
            raise ValueError(f"Expected one sketch and one extrusion for {name}")
        return found

    rows = [native_command("component.activate", component="Chassis"),
            native_parameter("BatteryWallPlay", .35, "배터리 케이스와 가이드 양쪽의 각각 조립 여유"),
            native_parameter("BatteryRoofDrop", .42, "가이드 천장 내리는 양"),
            native_parameter("BatteryFloorRise", .30, "가이드 아래 바닥 받침 높이는 양"),
            native_parameter("BatteryLatchTop", 16.65, "배터리 걸쇠 높이 Z"),
            native_parameter("BatteryLatchWidth", 11.6, "배터리 걸쇠 판스프링 폭"),
            native_parameter("BatteryLatchThickness", 3.9, "배터리 걸쇠 판스프링 두께"),
            native_parameter("BatteryEndPlay", .20, "왼쪽 정지면 및 오른쪽 걸쇠와 배터리 끝의 각각 여유"),
            native_command("timeline.delete", features=old_features("Chassis 배터리 걸쇠 뒤")
                           + old_features("Chassis 배터리 걸쇠 앞")),
    ]
    # The outer ledges stop before the two latch slots at Y−21.45 and Y28.65.
    for args in (("뒤벽", -23.75, 1, 1.35, 59.25, -21.3, 1.15), ("가운데 뒤", 3.0, -1, .4, 60.2, 1.5, 2.8),
                 ("가운데 앞", 5.2, 1, .4, 60.2, 6.7, 2.8), ("앞벽", 31.15, -1, .55, 60.05, 29.5, 2.0)):
        rows += battery_guide_fit(*args)
    for side, y, y0, y1 in (("뒤", -14.9, -21.8, 2.0), ("앞", 22.1, 6.25, 30.0)):
        rows.append(native_feature("solid.box", f"배터리 {side} 안쪽 정지면", "join",
                                   corner=[-69.65, y0, 12.0], length="0.65 - BatteryEndPlay", width=y1 - y0, height=4.2))
        face = "69 + BatteryEndPlay"
        arm = "7.65 + BatteryLatchThickness"
        name = f"배터리 {side} 높은 일체형 걸쇠"
        outline = [[25.6, 7.65], [77.0, 7.65], [77.0, arm], [74.9, arm],
                   [face + " + 2.15", "BatteryLatchTop"], [face, "BatteryLatchTop"],
                   [face, arm], [35.5, arm], [29.2, 12.25], [25.6, 12.25]]
        rows += native_prism(name, [0, y, 0], ([1, 0, 0], [0, 0, 1]), outline,
                             "BatteryLatchWidth", "join", "symmetric")
        for edge, sign in (("왼쪽", -1), ("오른쪽", 1)):
            rows.append(native_feature("solid.cylinder", f"배터리 {side} 걸쇠 뿌리 {edge} 슬롯 곡면", "cut",
                                       base=[28.4, f"{y} + {sign} * (6.55 + BatteryLatchWidth / 2) / 2", 7.56],
                                       radius="(13.1 - BatteryLatchWidth) / 4", height=4.82, axis="Z"))
    rows += [native_command("component.activate", component="Clamp_R"),
             native_command("timeline.delete", features=old_features("모터 덮개 R T와 정면 화살표 음각"))]
    rows += motor_cover_identification("R", "Motor_Clamp_R")
    return rows


def update_native_battery_lock(source, destination, parts_directory):
    update_native_parts(source, destination, parts_directory, native_battery_lock_features, (CHASSIS, "Motor_Clamp_R"))


def native_bearing_fit_features(document):
    stations = (("내측", 61.91, 60.07, 2.505, 58.54), ("휠측", 68.05, 65.305, 1.70, 64.68))
    names = {f"Knuckle_{side} {location} {operation}" for side in "LR" for location, *_ in stations
             for operation in ("베어링 동축 안착면", "Y 방향 스냅 홈", "출력 경사 및 축방향 어깨", "Y 홈 모서리 출력 경사")}
    old = [feature["id"] for feature in document["features"] if feature.get("name") in names]
    if len(old) != 32:
        raise ValueError("Expected both editable Y-entry bearing seats in each knuckle")

    width = "BearingSeatAxialWidth"
    rows = [native_command("timeline.delete", features=old),
            native_command("parameters.change", name="BearingSeatRadius", expression="3.0",
                           comment="MR63ZZ 외륜의 동축 안착 반지름"),
            native_parameter(width, 2.60, "MR63ZZ 외륜 두께 2.50 mm에 대한 축방향 안착 폭"),
            native_parameter("BearingSideThroat", 5.78, "Y방향 스냅 홈의 걸림부 높이")]
    axes = ([1, 0, 0], [0, 0, 1])
    side_axes = ([0, 1, 0], [0, 0, 1])
    upper, lower = "33 + BearingSideThroat / 2", "33 - BearingSideThroat / 2"
    slot = [[92, lower], [93.45, lower], [94.25, 29.78], [101., 29.78],
            [101., 36.22], [94.25, 36.22], [93.45, upper], [92, upper]]

    def turn(name, points, body):
        return [native_command("sketch.create", name=name,
                               plane={"origin": [0, 92, 33], "x_dir": axes[0], "y_dir": axes[1]}),
                native_command("sketch.line", points=points, closed=True, infer=False),
                native_command("sketch.finish"),
                native_feature("solid.revolve", name, "cut", body=body, sketch=name,
                               axis={"origin": [0, 92, 33], "dir": [1, 0, 0]}, angle="360 deg")]

    for side, sign in (("L", -1), ("R", 1)):
        component = f"Knuckle_{side}"
        body = f"Knuckle_MR63ZZ_Capture_{side}"
        rows.append(native_command("component.activate", component=component))
        for location, center, ramp_start, ramp_r, lead_start in stations:
            name = f"{component} {location}"
            lo = f"{center} - {width} / 2"
            hi = f"{center} + {width} / 2"
            x0, x1 = (f"{sign} * ({point})" for point in (lo, hi))
            radius = "BearingSeatRadius"
            rows += turn(f"{name} 베어링 동축 안착면", [[x0, 0], [x0, radius], [x1, radius], [x1, 0]], body)
            slot_name = f"{name} Y 방향 스냅 홈"
            rows += [native_command("sketch.create", name=slot_name,
                                    plane={"origin": [0, 0, 0], "x_dir": side_axes[0], "y_dir": side_axes[1]},
                                    offset=x0),
                     native_command("sketch.line", points=slot, closed=True, infer=False),
                     native_command("sketch.finish"),
                     native_feature("solid.extrude", slot_name, "cut", body=body, sketch=slot_name, distance=width,
                                    direction="positive" if sign > 0 else "negative")]
            shoulder = f"{sign} * ({lo} + 0.003)"
            transition = f"{sign} * ({lo} - 0.245)"
            rows += turn(f"{name} 출력 경사 및 축방향 어깨",
                         [[sign * ramp_start, 0], [sign * ramp_start, ramp_r], [transition, 2.75],
                          [shoulder, 2.75], [shoulder, 0]], body)
            relief_name = f"{name} Y 홈 모서리 출력 경사"
            lead_end = f"{sign} * ({lo} + 0.012)"
            rows += [native_command("sketch.create", name=relief_name,
                                    plane={"origin": [0, 93.4, 0], "x_dir": axes[0], "y_dir": axes[1]}),
                     native_command("sketch.line", points=[[sign * lead_start, 33.],
                                    [lead_end, 29.775], [lead_end, 36.225]], closed=True, infer=False),
                     native_command("sketch.finish"),
                     native_feature("solid.extrude", relief_name, "cut", body=body, sketch=relief_name,
                                    distance=7.6, direction="negative")]
    return rows


def update_native_bearing_fit(source, destination, parts_directory):
    bodies = ("Knuckle_MR63ZZ_Capture_L", "Knuckle_MR63ZZ_Capture_R")
    update_native_parts(source, destination, parts_directory, native_bearing_fit_features, bodies)


def native_mounts_cli(update, mode):
    parser = argparse.ArgumentParser(prog=f"실물조립_개정.py {mode}")
    parser.add_argument("source", type=Path, help="Existing editable SolidCraft assembly")
    parser.add_argument("destination", type=Path, help="Separate SolidCraft file for validation")
    parser.add_argument("step_output", type=Path, help="STEP destination or directory for multiple STEP exports")
    args = parser.parse_args(sys.argv[2:])
    update(args.source, args.destination, args.step_output)


if __name__=="__main__":
    modes = {
        "native-mounts": update_native_mounts,
        "native-fit": update_native_fit,
        "native-camera-frame": update_native_camera_frame,
        "native-camera-rectangle": update_native_camera_rectangle,
        "native-print-fit": update_native_print_fit,
        "native-battery-lock": update_native_battery_lock,
        "native-bearing-fit": update_native_bearing_fit,
    }
    if len(sys.argv) > 1 and sys.argv[1] in modes:
        native_mounts_cli(modes[sys.argv[1]], sys.argv[1])
        sys.exit(0)
    for task in sys.argv[1:]:
        {"extract":extract,"base":chassis,"knuckles":knuckles,"clamps":motor_clamps,
         "assembly":assembly}[task]()
