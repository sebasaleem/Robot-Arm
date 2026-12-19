
"""
Robot Arm 3D - Fully Fixed & Enhanced Version

Features:
1. Dynamic angle-based color gradient (Cyan -> Yellow -> Red).
2. Multiple Objects on Table + Dedicated Drop Zone.
3. Interactive Proximity Ring.
4. Automatic Pick & Place Trajectory Sequence.
5. Live Real-time X, Y, Z Kinematic Coordinates HUD Dashboard.
"""

import math
import time
import serial

from vpython import (
    canvas,
    vector,
    cylinder,
    sphere,
    box,
    ring,
    label,
    color,
    rate,
    button,
    wtext
)


# ============================================================
# 1. SERIAL COMMUNICATION SETUP
# ============================================================

PORT = "COM2"       # Virtual COM port connected to Proteus
BAUD = 9600

try:
    ser = serial.Serial(PORT, BAUD, timeout=0)

    print(f"OK: Connected to {PORT} @ {BAUD}")

    demo = False

except serial.SerialException as e:

    print(f"Could not open {PORT}: {e}")
    print("Running DEMO mode...")

    ser = None
    demo = True

buffer = ""


def read_angles():
    """
    Read servo angles from the serial connection.

    Expected format:
    Base,Shoulder,Elbow,Gripper

    Returns:
        List of four angles or None.
    """

    global buffer

    if ser is None:
        return None

    data = ser.read(
        ser.in_waiting or 1
    ).decode(errors="ignore")

    buffer += data

    if "\n" not in buffer:
        return None

    lines = buffer.split("\n")
    buffer = lines.pop()

    latest = None

    for line in lines:

        parts = line.strip().split(",")

        if len(parts) == 4:

            try:

                values = [
                    max(0, min(180, int(part)))
                    for part in parts
                ]

                latest = values

            except ValueError:
                continue

    return latest


# ============================================================
# 2. 3D SCENE SETUP
# ============================================================

scene = canvas(
    title="Advanced 3D Robot Arm | Proteus -> Serial -> Python",
    width=1100,
    height=650,
    background=vector(0.08, 0.09, 0.13)
)

scene.center = vector(0, 3, 0)
scene.forward = vector(-1, -0.35, -1)
scene.range = 7


# -------------------- Table and Robot Base --------------------

table = box(
    pos=vector(0, -0.1, 0),
    size=vector(16, 0.2, 16),
    color=vector(0.18, 0.22, 0.28)
)

base_ring = cylinder(
    pos=vector(0, 0, 0),
    axis=vector(0, 0.6, 0),
    radius=1.4,
    color=vector(0.45, 0.48, 0.55)
)

turret = cylinder(
    pos=vector(0, 0.6, 0),
    axis=vector(0, 0.6, 0),
    radius=0.9,
    color=color.orange
)


# -------------------- Arm Dimensions and Joints --------------------

P0 = vector(0, 1.3, 0)

L1, L2, L3 = 3.2, 2.8, 1.0

joint0 = sphere(
    pos=P0,
    radius=0.5,
    color=color.red
)

link1 = cylinder(
    pos=P0,
    axis=vector(0, L1, 0),
    radius=0.28,
    color=color.cyan
)

joint1 = sphere(
    radius=0.4,
    color=color.red
)

link2 = cylinder(
    radius=0.22,
    color=color.green
)

joint2 = sphere(
    radius=0.3,
    color=color.red
)

hand = cylinder(
    radius=0.18,
    color=vector(0.9, 0.9, 0.3)
)


# -------------------- Gripper Fingers --------------------

finger_a = box(color=color.white)
finger_b = box(color=color.white)


# -------------------- End Effector Tracking --------------------

tip = sphere(
    radius=0.06,
    color=color.yellow,
    make_trail=True,
    retain=60,
    trail_radius=0.03
)


# -------------------- Information Dashboard --------------------

info = label(
    pos=vector(0, 8.5, 0),
    text="",
    box=False,
    height=14,
    color=color.white
)


# ============================================================
# 3. TABLE OBJECTS AND DROP ZONE
# ============================================================

# -------------------- Main Target Object --------------------

target_init_pos = vector(4.35, 0.25, 4.35)

target_box = box(
    pos=target_init_pos,
    size=vector(0.6, 0.6, 0.6),
    color=color.green
)


# -------------------- Interactive Proximity Ring --------------------

proximity_ring = ring(
    pos=vector(4.35, 0.02, 4.35),
    axis=vector(0, 1, 0),
    radius=1.0,
    thickness=0.08,
    color=color.gray(0.3)
)


# -------------------- Dedicated Drop Zone --------------------

drop_zone = ring(
    pos=vector(4.35, 0.02, -4.35),
    axis=vector(0, 1, 0),
    radius=1.2,
    thickness=0.1,
    color=color.cyan
)

drop_label = label(
    pos=vector(4.35, 1.2, -4.35),
    text="Drop Zone",
    box=False,
    height=11,
    color=color.cyan
)


# -------------------- Additional Decorative Object --------------------

extra_box = box(
    pos=vector(0, 0.25, 4.5),
    size=vector(0.5, 0.5, 0.5),
    color=color.blue
)


# -------------------- Robot State Variables --------------------

is_attached = False
is_auto_mode = False


# ============================================================
# 4. HELPER FUNCTIONS
# ============================================================

def angle_to_color(deg):
    """
    Convert an angle (0-180) into a smooth color gradient.

    Gradient:
        Cyan -> Yellow -> Red
    """

    value = max(
        0.0,
        min(180.0, float(deg))
    ) / 180.0

    r = value
    g = 1.0 - abs(value - 0.5) * 2.0
    b = 1.0 - value

    return vector(r, g, b)


def direction(pitch, yaw):
    """
    Calculate the spatial direction vector.
    """

    return vector(
        math.cos(pitch) * math.cos(yaw),
        math.sin(pitch),
        math.cos(pitch) * math.sin(yaw)
    )


# ============================================================
# 5. ARM UPDATE AND INTERACTION FUNCTION
# ============================================================

def update_arm(angles):

    global is_attached

    base, shoulder, elbow, grip = angles

    # -------------------- Angle Conversion --------------------

    yaw = math.radians(base - 90)

    p1 = math.radians(shoulder)
    p2 = p1 - math.radians(elbow - 90)
    p3 = p2

    # -------------------- Direction Vectors --------------------

    d1 = direction(p1, yaw)
    d2 = direction(p2, yaw)
    d3 = direction(p3, yaw)

    # -------------------- Joint Positions --------------------

    P1 = P0 + d1 * L1
    P2 = P1 + d2 * L2
    P3 = P2 + d3 * L3

    # -------------------- Dynamic Arm Colors --------------------

    link1.color = angle_to_color(shoulder)
    joint1.color = angle_to_color(shoulder)

    link2.color = angle_to_color(elbow)
    joint2.color = angle_to_color(elbow)

    # -------------------- Update Arm Links --------------------

    link1.pos = P0
    link1.axis = d1 * L1

    joint1.pos = P1

    link2.pos = P1
    link2.axis = d2 * L2

    joint2.pos = P2

    hand.pos = P2
    hand.axis = d3 * L3

    turret.axis = vector(0, 0.6, 0)

    # -------------------- Gripper Movement --------------------

    side = vector(
        -math.sin(yaw),
        0,
        math.cos(yaw)
    )

    gap = 0.1 + (grip / 180.0) * 0.9

    finger_length = 0.8

    for finger, sign in (
        (finger_a, 1),
        (finger_b, -1)
    ):

        finger.pos = (
            P3
            + d3 * (finger_length / 2)
            + side * (gap / 2) * sign
        )

        finger.axis = d3 * finger_length

        finger.length = finger_length
        finger.height = 0.12
        finger.width = 0.12

    # -------------------- End Effector Position --------------------

    tip_pos = P3 + d3 * finger_length

    tip.pos = tip_pos

    # ========================================================
    # PROXIMITY DETECTION AND PICK & PLACE LOGIC
    # ========================================================

    dist_to_target = (
        tip_pos - target_box.pos
    ).mag

    # -------------------- Proximity Ring Update --------------------

    if dist_to_target < 2.0 and not is_attached:

        proximity_ring.color = color.yellow
        proximity_ring.thickness = 0.15

    elif is_attached:

        proximity_ring.color = color.red
        proximity_ring.thickness = 0.08

    else:

        proximity_ring.color = color.gray(0.3)
        proximity_ring.thickness = 0.08

    # -------------------- Pick and Release Conditions --------------------

    if dist_to_target < 1.8 and grip < 60:

        is_attached = True

    elif grip >= 90:

        is_attached = False

    # -------------------- Attach or Release Object --------------------

    if is_attached:

        target_box.pos = (
            tip_pos - vector(0, 0.25, 0)
        )

        target_box.color = color.red

    else:

        target_box.pos.y = max(0.25, target_box.pos.y - 0.2)

        target_box.color = color.green

    # ========================================================
    # LIVE KINEMATIC COORDINATES HUD
    # ========================================================

    info.text = (
        f"Base: {base:3d}° | "
        f"Shoulder: {shoulder:3d}° | "
        f"Elbow: {elbow:3d}° | "
        f"Gripper: {grip:3d}°\n"
        f"End-Effector Position: "
        f"X={tip_pos.x:.2f}, "
        f"Y={tip_pos.y:.2f}, "
        f"Z={tip_pos.z:.2f}"
    )


# ============================================================
# 6. AUTOMATIC PICK & PLACE TRAJECTORY
# ============================================================

def run_auto_pick_place(b):

    global is_auto_mode, current, target

    if is_auto_mode:
        return

    is_auto_mode = True

    status_wtext.text = (
        " Status: Executing Auto Pick & Place Trajectory..."
    )

    # --------------------------------------------------------
    # Automatic Movement Keyframes
    #
    # Format:
    # [Base, Shoulder, Elbow, Gripper]
    # --------------------------------------------------------

    keyframes = [

        # [10, 12, 90, 180],    # 1. Move above the target

        # [10, 13, 90, 180],    # 2. Lower toward the object

        # [10, 13, 90, 20],     # 3. Close gripper and pick

        # [8, 10, 90, 20],      # 4. Lift the object

        # [8, 14, 90, 20],      # 5. Rotate base toward drop zone

        # [13, 14, 90, 20],     # 6. Lower toward drop zone

        # [13, 14, 90, 180],    # 7. Open gripper and release

        # [90, 90, 90, 180]     # 8. Return to home position

         [135, 55, 150, 180],   # 1. above the target
    [135, 36, 165, 180],   # 2. lower to the object
    [135, 36, 165, 20],    # 3. close gripper -> pick
    [135, 60, 140, 20],    # 4. lift
    [45,  60, 140, 20],    # 5. rotate to the drop zone
    [45,  36, 165, 20],    # 6. lower
    [45,  36, 165, 180],   # 7. open gripper -> release
    [45,  60, 140, 180],   # 8. lift away
    [90,  90, 90,  180],   # 9. home

    ]

    cur = list(current)

    try:

        for keyframe in keyframes:

            steps = 35

            for step in range(1, steps + 1):

                rate(50)

                interpolation = [

                    cur[i] + (
                        keyframe[i] - cur[i]
                    ) * (step / steps)

                    for i in range(4)

                ]

                interpolated_angles = [
                    int(round(value))
                    for value in interpolation
                ]

                update_arm(interpolated_angles)

                current = list(interpolated_angles)

            cur = list(keyframe)

            current = list(keyframe)

            time.sleep(0.15)

    finally:

        current = [
            90.0,
            90.0,
            90.0,
            180.0
        ]

        target = list(current)

        status_wtext.text = (
            " Status: Manual Control Active (Proteus / Demo)"
        )

        is_auto_mode = False


# ============================================================
# 7. OBJECT RESET AND CAMERA FUNCTIONS
# ============================================================

def reset_target_box(b):

    global is_attached

    is_attached = False

    target_box.pos = target_init_pos

    target_box.color = color.green


def set_camera_view(b):

    scene.forward = vector(-1, -0.35, -1)

    scene.center = vector(0, 3, 0)


# ============================================================
# 8. GUI CONTROLS
# ============================================================

scene.append_to_caption("\n\n")

button(
    bind=run_auto_pick_place,
    text="Run Auto Pick & Place",
    background=color.orange
)

scene.append_to_caption("    ")

button(
    bind=reset_target_box,
    text="Reset Objects Position"
)

scene.append_to_caption("    ")

button(
    bind=set_camera_view,
    text="Reset Camera View"
)

scene.append_to_caption("\n\n")

status_wtext = wtext(
    text=" Status: Manual Control Active (Proteus / Demo)"
)


# ============================================================
# 9. MAIN CONTROL LOOP
# ============================================================

current = [
    90.0,
    90.0,
    90.0,
    180.0
]

target = list(current)

t0 = time.time()


while True:

    rate(60)

    if not is_auto_mode:

        # -------------------- DEMO MODE --------------------

        if demo:

            t = time.time() - t0

            target = [

                90 + 70 * math.sin(t * 0.7),

                90 + 50 * math.sin(t * 0.5 + 1),

                90 + 60 * math.sin(t * 0.9 + 2),

                90 + 80 * math.sin(t * 1.3)

            ]

        # -------------------- SERIAL MODE --------------------

        else:

            new_angles = read_angles()

            if new_angles is not None:

                target = new_angles

        # -------------------- Smooth Motion --------------------

        current = [

            c + (tg - c) * 0.25

            for c, tg in zip(current, target)

        ]

        update_arm([
            int(round(angle))
            for angle in current
        ])
