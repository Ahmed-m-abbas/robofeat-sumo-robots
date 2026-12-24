"""Sumo robots: the same body, different brains. Metres, seconds, radians."""
import random
from math import atan2, cos, hypot, pi, sin
from types import SimpleNamespace

from controller import Supervisor

# ---------- 1. numbers to change ----------
FIGHTERS = ("my_brain", "hunter")       # who fights: any two brains
MATCHES = 10
SEED = 1                # another number gives other start places
MY_RANGE = 130          # cm: how far my_brain believes its eyes
MY_SEARCH = 0.5         # how fast my_brain spins to look around

RANGE, NOTHING = 130, 999               # cm for the other brains; 999 means "I see nothing"
BACK, TURN = 0.35, 0.60                 # seconds: what to do at the white line
RING, HIGH, LINE = 1.10, 0.08, 0.07     # radius, height, width of the white line
TOP_SPEED, WHEEL = 0.8, 0.048           # metres a second, radius of a wheel
STEP = 10                               # ms: 100 decisions a second
PAINT = {"my_brain": "0.42 0.04 0.80", "hunter": "0.02 0.20 0.90", "bulldozer": "0.85 0.04 0.03",
         "matador": "0.95 0.62 0.02", "thinker": "0.03 0.55 0.14"}

robot = Supervisor()


# ---------- 2. the brains: what I see goes in, two wheel speeds come out ----------
def bulldozer(see, me):
    return 1, 1                         # never looks, just drives


def hunter(see, me):
    if see.front < RANGE:
        return 1, 1                     # there you are: full speed
    if see.left < RANGE:
        return 0.1, 0.8
    if see.right < RANGE:
        return 0.8, 0.1
    return 0.5, -0.5                    # nobody: spin and look


def matador(see, me):
    if see.front < 50 and see.time > me.get("dodge", 0) + 1.8:
        me["dodge"] = see.time          # it is coming: step aside
    if see.time < me.get("dodge", -99) + 0.60:
        return 1, 0.25
    if see.time < me.get("dodge", -99) + 1.8:
        return hunter(see, me)          # now hit it from the side
    if see.left < see.right:
        return -0.3, 0.3
    if see.right < see.left:
        return 0.3, -0.3
    return (0, 0) if see.front < RANGE else (0.4, -0.4)


def thinker(see, me):
    if see.left < see.right:
        me["side"] = -1                 # memory: it was on my left
    elif see.right < see.left:
        me["side"] = 1
    if min(see.left, see.front, see.right) < RANGE:
        me["seen"] = see.time
        return hunter(see, me)
    lost = see.time - me.get("seen", 0)
    if lost % 2.5 > 1.7:
        return 0.6, 0.6                 # still nobody: look from another place
    turn = 0.5 * me.get("side", 1)
    return turn, -turn                  # turn to where it was last


def my_brain(see, me):                  # YOUR fighter: it starts as a copy of hunter
    if see.front < MY_RANGE:
        return 1, 1
    if see.left < MY_RANGE:
        return 0.1, 0.8
    if see.right < MY_RANGE:
        return 0.8, 0.1
    return MY_SEARCH, -MY_SEARCH


def white_line(left, right, now, me):
    """The same for everybody: go back, then turn away from the line."""
    if left or right:
        me["escape"] = now
        me["turn"] = 0.6 if left else -0.6
    gone = now - me.get("escape", -99)
    if gone < BACK:
        return -1, -1
    if gone < BACK + TURN:
        return me["turn"], -me["turn"]
    return None                         # no line: the brain decides


# ---------- 3. build the ring ----------
def look(colour, rough=0.5):
    return f"appearance PBRAppearance {{ baseColor {colour} roughness {rough} metalness 0 }}"


def add_disc(name, radius, top, colour):
    shape = f"Cylinder {{ height {HIGH} radius {radius} subdivision 128 }}"
    robot.getRoot().getField("children").importMFNodeFromString(-1, f"""Solid {{
      translation 0 0 {top - HIGH / 2}  name "{name}"  contactMaterial "ring"
      children [ Shape {{ {look(colour, 0.7)} geometry {shape} }} ]
      boundingObject {shape} }}""")


def build_ring():
    world = robot.getRoot().getField("children")
    grip = world.getMFNode(0).getField("contactProperties")
    for a, b, friction in (("tyre", "ring", 0.8), ("steel", "ring", 0.15),
                           ("steel", "steel", 0.2), ("tyre", "steel", 0.5)):
        grip.importMFNodeFromString(-1, f"""ContactProperties {{
          material1 "{a}"  material2 "{b}"  coulombFriction [ {friction} ]
          bounce 0  softCFM 0.00005  softERP 0.3 }}""")
    camera = world.getMFNode(1)
    camera.getField("position").setSFVec3f([0, -2.75, 1.9])
    camera.getField("orientation").setSFRotation([-0.2904, 0.2904, 0.9117, 1.6631])
    world.importMFNodeFromString(-1, """DirectionalLight {
      direction 0.35 0.5 -1  intensity 2.4  ambientIntensity 0.7  castShadows TRUE }""")
    world.importMFNodeFromString(-1, f"""Solid {{
      translation 0 0 {-HIGH - 0.05}  name "floor"
      children [ Shape {{ {look("0.30 0.22 0.15", 0.8)} geometry Box {{ size 8 8 0.1 }} }} ]
      boundingObject Box {{ size 8 8 0.1 }} }}""")
    add_disc("white line", RING, 0, "0.95 0.95 0.95")
    add_disc("black ring", RING - LINE, 0.0008, "0.03 0.03 0.035")


# ---------- 4. build a robot ----------
MODEL = ("https://raw.githubusercontent.com/cyberbotics/webots/R2027a/"
         "projects/robots/husarion/rosbot_xl/protos/meshes/")
EYES = {"left": (0.160, 0.085, 0.6), "front": (0.168, 0, 0), "right": (0.160, -0.085, -0.6)}


def eye(name, x, y, angle):
    """Distance sensor. Each line of the table: metres, volts, noise (Sharp GP2Y0A02YK0F)."""
    return f"""DistanceSensor {{ name "{name} eye"
      translation {x} {y} 0.098  rotation 0 0 1 {angle}
      lookupTable [ 0.15 2.75 0.015, 0.20 2.51 0.015, 0.30 1.99 0.015, 0.40 1.52 0.015,
        0.50 1.25 0.015, 0.60 1.04 0.015, 0.70 0.87 0.015, 0.80 0.79 0.015, 0.90 0.74 0.015,
        1.00 0.69 0.015, 1.10 0.60 0.015, 1.20 0.55 0.015, 1.30 0.50 0.015, 1.40 0.47 0.015,
        1.50 0.45 0.015 ]
      children [ Pose {{ translation -0.008 0 0 children [ Shape {{
        {look("0.02 0.02 0.02")} geometry Box {{ size 0.014 0.04 0.013 }} }} ] }} ] }}"""


def line_eye(name, y):
    """Looks down behind the plough: white gives a high number, black a low one."""
    return f"""DistanceSensor {{ name "{name} line"  type "infra-red"  aperture 0.05
      translation 0.155 {y} 0.020  rotation 0 1 0 1.5708
      lookupTable [ 0 1000 0.02, 0.10 0 0 ] }}"""


def wheel(name, x, y, mesh):
    half_turn = pi if y < 0 else 0
    return f"""HingeJoint {{
      jointParameters HingeJointParameters {{ axis 0 1 0  anchor {x} {y} {WHEEL} }}
      device RotationalMotor {{ name "{name}"
        maxVelocity 18  maxTorque 1.5  acceleration 80 }}
      endPoint Solid {{ translation {x} {y} {WHEEL}  name "{name}"  contactMaterial "tyre"
        children [ Pose {{ rotation 0 0 1 {half_turn}
          children [ CadShape {{ url "{MODEL}{mesh}.dae" }} ] }} ]
        boundingObject Sphere {{ radius {WHEEL} }}
        physics Physics {{ density -1 mass 0.10 }} }} }}"""


def box(place, size, turn="0 0 1 0", colour=None):
    """A box to bump into, or with a colour: a box to look at."""
    shape = f"Box {{ size {size} }}"
    if colour:
        shape = f"Shape {{ {look(colour, 0.3)} geometry {shape} }}"
    return f"Pose {{ translation {place} rotation {turn} children [ {shape} ] }}"


def build_robot(name, brain):
    colour, tilt = PAINT[brain], f"0 1 0 {atan2(0.072, 0.062)}"
    plough = ("0.197 0 0.040", "0.095 0.284 0.004", tilt)
    robot.getRoot().getField("children").importMFNodeFromString(-1, f"""DEF {name} Robot {{
      name "{name}"  controller "sumo_brains"  contactMaterial "steel"
      children [
        Pose {{ translation 0 0 0.048 children [ CadShape {{ url "{MODEL}body.dae" }} ] }}
        {box(*plough, colour)} {box("-0.02 0 0.1345", "0.20 0.16 0.004", colour=colour)}
        {" ".join(eye(side, *place) for side, place in EYES.items())}
        {line_eye("left", 0.11)} {line_eye("right", -0.11)}
        {wheel("front left", 0.085, 0.135, "wheel_b")}
        {wheel("front right", 0.085, -0.135, "wheel_a")}
        {wheel("rear left", -0.085, 0.135, "wheel_a")}
        {wheel("rear right", -0.085, -0.135, "wheel_b")} ]
      boundingObject Group {{ children [ {box(*plough)}
        {box("-0.005 0 0.082", "0.27 0.21 0.099")} {box("-0.005 0 0.117", "0.27 0.25 0.03")}
        {box("0.146 0 0.074", "0.032 0.21 0.069")} {box("-0.1536 0 0.082", "0.027 0.27 0.099")} ] }}
      physics Physics {{ density -1  mass 5  centerOfMass [ 0 0 0.055 ]
        inertiaMatrix [ 0.036 0.041 0.066, 0 0 0 ] }} }}""")


# ---------- 5. one robot: look, decide, drive, 100 times a second ----------
def centimetres(volts):
    """The curve from the data sheet, backwards. Too far away is only noise: call it nothing."""
    cm = max(15, 100 * (0.7611 * volts ** -0.9313 - 0.1252))
    return cm if cm < RANGE else NOTHING


def run_fighter():
    eyes = [robot.getDevice(f"{side} eye") for side in EYES]
    lines = [robot.getDevice(f"{side} line") for side in ("left", "right")]
    wheels = [[robot.getDevice(f"{end} {side}") for end in ("front", "rear")]
              for side in ("left", "right")]
    for sensor in eyes + lines:
        sensor.enable(STEP)
    for motor in wheels[0] + wheels[1]:
        motor.setPosition(float("inf"))
        motor.setVelocity(0)
    order = ""
    while robot.step(STEP) != -1:
        news = robot.getCustomData()            # the referee says: "hunter 0.98" or "stop"
        if news != order:
            order, me, start = news, {}, robot.getTime()
        speeds = 0, 0
        if order not in ("", "stop"):
            name, strength = order.split()
            now = robot.getTime() - start
            left, front, right = (centimetres(e.getValue()) for e in eyes)
            see = SimpleNamespace(left=left, front=front, right=right, time=now)
            white = [sensor.getValue() > 620 for sensor in lines]
            speeds = white_line(*white, now, me) or globals()[name](see, me)
            speeds = [max(-1, min(1, v)) * TOP_SPEED / WHEEL * float(strength) for v in speeds]
        for side, speed in zip(wheels, speeds):
            for motor in side:
                motor.setVelocity(speed)


# ---------- 6. the referee ----------
def wait(ms):
    if robot.step(ms) == -1:
        raise SystemExit


def order(bots, words):
    for bot, word in zip(bots, words):
        bot.getField("customData").setSFString(word)


def place(bots, dice):
    """Both 45 cm from the middle, looking in a random direction."""
    angle = dice.uniform(0, 2 * pi)
    for k, bot in enumerate(bots):
        x, y = 0.45 * cos(angle + pi * k), 0.45 * sin(angle + pi * k)
        bot.getField("translation").setSFVec3f([x, y, 0.0005])
        bot.getField("rotation").setSFRotation([0, 0, 1, dice.uniform(0, 2 * pi)])
        bot.resetPhysics()


def is_out(bot):
    x, y, z = bot.getPosition()
    return hypot(x, y) > RING or z < -0.03


def match(number, names, bots):
    dice = random.Random(f"{SEED} {number} {sorted(names)}")
    order(bots, ["stop", "stop"])
    place(bots, dice)
    wait(400)
    order(bots, [f"{name} {dice.uniform(0.97, 1):.3f}" for name in names])     # motors differ a little
    start = robot.getTime()
    while (seconds := robot.getTime() - start) < 45:
        wait(STEP)
        out = [is_out(bot) for bot in bots]
        if any(out):
            winner = "nobody" if all(out) else names[out.index(False)]
            break
    else:
        winner = "nobody"
    print(f"Match {number + 1}: {winner} won, {seconds:.1f} s", flush=True)
    wait(1000)
    return winner


def run_referee():
    build_ring()
    for name, brain in zip("AB", FIGHTERS):
        build_robot(name, brain)
    bots, wins = [robot.getFromDef(name) for name in "AB"], []
    for number in range(MATCHES):
        side = -1 if number % 2 else 1          # change sides after every match
        wins.append(match(number, FIGHTERS[::side], bots[::side]))
    order(bots, ["stop", "stop"])
    print("Finished:", ", ".join(f"{name} {wins.count(name)}" for name in FIGHTERS), flush=True)


# ---------- 7. start ----------
if robot.getName() in ("A", "B"):
    run_fighter()
else:
    run_referee()
