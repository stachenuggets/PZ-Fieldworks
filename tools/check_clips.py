"""Read the exported DirectX clips with Assimp and check the action bindings.

From the source directory run python tools/check_clips.py. Only the grip
measurements are shared with the Blender authoring scripts.
"""
import json
from pathlib import Path
from xml.etree import ElementTree

import assimp_py as ai
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "Fieldworks" / "42" / "media"
GRIPS = json.loads((ROOT / "art" / "handles.json").read_text(encoding="utf-8-sig"))
TOOLS = ("PowerTiller", "BagMower", "BedRoller", "RowDibbler", "WheelHoe")
ARMS = ("Clavicle", "UpperArm", "Forearm", "Hand")
# Measurements from the original parts, intentionally independent of the
# motion generator. Distances in metres from the grip to the centreline of
# the rotating assembly, centre height, and signed powered turns per cycle.
# On the three ground drives the axle height is also the rolling radius.
DRIVES = {
    "PowerTiller": (.942, .168, -2),
    "BagMower": (1.060, .030, -5),
    "BedRoller": (1.119, .172, 0),
    "RowDibbler": (1.270, .248, 0),
    "WheelHoe": (1.3605, .169, 0),
}


def check(condition, message):
    if not condition:
        raise ValueError(message)


def walk(node):
    yield node
    for child in node.children:
        yield from walk(child)


def keys(channel, kind, duration):
    """Use Assimp's decoded times and values, including handedness conversion."""
    width = 4 if kind == "rotation" else 3
    name = f"{channel.node_name} {kind}"
    values = np.asarray(getattr(channel, kind + "_key_values")).reshape(-1, width)
    times = np.asarray(getattr(channel, kind + "_key_times"))
    check(len(values) == len(times) >= 1, name + " key count")
    check(np.isfinite(values).all() and np.isfinite(times).all(), name + " invalid number")
    check((np.diff(times) > 0).all() and times[0] == 0, name + " key times")
    check(len(times) == 1 or times[-1] == duration, name + " incomplete track")
    if kind == "rotation":
        check(np.allclose(np.linalg.norm(values, axis=1), 1, atol=.0001), name + " invalid quaternion")
        # Quaternion signs may differ at the seam even if the rotation is identical.
        check(abs(float(values[0] @ values[-1])) > .99999, name + " loop does not close")
        adjacent = (values[1:] * values[:-1]).sum(axis=1)
        check((np.abs(adjacent) > .707).all(), name + " discontinuous rotation")
    else:
        check(np.allclose(values[0], values[-1], atol=.0001), name + " loop does not close")
        if kind == "scaling":
            check(np.allclose(values, 1, atol=.0001), name + " changes bone scale")
    return times, values


def verify_skin(scene, nodes):
    check(scene.num_meshes == 1, "expected one skinned animation carrier")
    mesh = scene.meshes[0]
    check(mesh.num_bones > 0, "missing skin")
    weights = np.zeros(mesh.num_vertices)
    for bone in mesh.bones:
        check(bone.name in nodes, "missing frame for " + bone.name)
        indices = np.asarray(bone.weight_vertex_ids)
        check((indices < mesh.num_vertices).all(),
              f"{bone.name} has out-of-range skin indices after vertex merging")
        np.add.at(weights, indices, np.asarray(bone.weights))
    check(np.allclose(weights, 1, atol=.0001), "weight totals are not one")


def sample(values, count):
    """Expand constant tracks to the common baked frame grid."""
    if len(values) == count:
        return values
    check(np.allclose(values, values[0], atol=.00001), "unbaked changing channel")
    return np.broadcast_to(values[0], (count, values.shape[-1]))


def matrix(positions, rotations, count):
    # Assimp returns x,y,z,w quaternions. Include Dummy01 below so that Y is
    # height and Z is forward in the final right-handed world coordinates.
    x, y, z, w = sample(rotations, count).T
    result = np.broadcast_to(np.eye(4), (count, 4, 4)).copy()
    result[:, :3, 0] = np.array([1-2*(y*y+z*z), 2*(x*y+z*w), 2*(x*z-y*w)]).T
    result[:, :3, 1] = np.array([2*(x*y-z*w), 1-2*(x*x+z*z), 2*(y*z+x*w)]).T
    result[:, :3, 2] = np.array([2*(x*z+y*w), 2*(y*z-x*w), 1-2*(x*x+y*y)]).T
    result[:, :3, 3] = sample(positions, count)
    return result


def verify_drive(tool, chassis, assembly):
    """Measure signed turns and ground travel from decoded world matrices."""
    forward, height, turns = DRIVES[tool]
    bar = chassis[:, :3, 3] * 1.80
    hub = assembly[:, :3, 3] * 1.80
    # Decoded world axes are lateral, height and forward.
    check(np.allclose(hub[:, 0], bar[:, 0], atol=.0002), "axle off centre")
    check(np.allclose(hub[:, 1], height, atol=.0002), "incorrect axle height")
    check(np.allclose(hub[:, 2] - bar[:, 2], forward, atol=.0002),
          "incorrect distance from grips to axle")

    # Cancel the handle basis and undo DirectX's Z reflection. In authoring
    # coordinates wheels and tines rotate about X, the mower blade about Z.
    reflect = np.diag([1, 1, -1])
    basis = chassis[:, :3, :3].transpose(0, 2, 1)
    rel = reflect @ basis @ assembly[:, :3, :3] @ reflect
    axis, u, v = (2, 0, 1) if tool == "BagMower" else (0, 1, 2)
    check(np.allclose(rel[:, :, axis], np.eye(3)[axis], atol=.0001),
          "rotating assembly wobbles off its axis")
    # An end pose alone cannot distinguish a full revolution from a still
    # blade. Unwrap the projected radial direction across all samples.
    angle = np.unwrap(np.arctan2(rel[:, v, u], rel[:, u, u]))
    check(np.all(np.abs(np.diff(angle)) < np.pi / 2), "discontinuous axle rotation")
    if turns:
        expected = np.linspace(0, 2 * np.pi * turns, len(angle))
        check(np.allclose(angle, expected, atol=.0002),
              f"incorrect powered spin, expected {turns:+d} turns, saw {angle[-1]/(2*np.pi):+.3f}")
    else:
        distance = bar[:, 2] - bar[0, 2]
        check(np.allclose(angle * height, -distance, atol=.0002),
              "wheel slips, stops or turns against the direction of travel")
    return np.ptp(angle) / (2 * np.pi)


def verify_contacts(nodes, poses, count, tool):
    """Check both grips, planted toes and the rotating assembly after import."""
    world = {}
    for name, node in nodes.items():
        if name not in poses:
            continue
        local = matrix(*poses[name], count)
        world[name] = world.get(node.parent_name, np.eye(4)) @ local
    # Prop1 tracks the handle centre. Prop2 carries the driven assembly.
    width, _, height = GRIPS[tool]
    width, height = width / 1.80, height / 1.80
    basis = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
    check(np.allclose(world["Bip01_Prop1"][:, :3, :3], basis, atol=.0001),
          "prop rotation tilts the tool")
    bar = world["Bip01_Prop1"][:, :3, 3]
    check(np.allclose(bar[:, 0], 0, atol=.0001), "tool slides sideways")
    check(np.allclose(bar[:, 1], height, atol=.0001), "tool leaves the ground")
    travel = np.ptp(bar[:, 2]) * 1.8
    check(.15 < travel < .45, "unexpected stroke length")
    rail = tool in ("PowerTiller", "WheelHoe")
    for side, sign in (("L", 1), ("R", -1)):
        toe = world[f"Bip01_{side}_Toe0"][:, :3, 3]
        check(np.max(np.abs(toe[:, 1])) < .0001, f"{side} toe off ground")
        check(np.allclose(toe, toe[0], atol=.0001), f"{side} toe sliding")
        hand = world[f"Bip01_{side}_Hand"]
        offset = bar + [sign*width, 0, 0] - hand[:, :3, 3]
        target = [-sign*(.012 if rail else .003), -.018 if rail else -.021, .052]
        check(np.allclose(offset, target, atol=.0001), f"{side} grip loses handle contact")
        distance = np.linalg.norm(offset, axis=1)
        check(np.all((distance > .04) & (distance < .07)), f"{side} grip out of reach")
        check(np.allclose(offset / distance[:, None], hand[:, :3, 0], atol=.0001),
              f"{side} wrist not aimed through grip")
    revolutions = verify_drive(tool, world["Bip01_Prop1"], world["Bip01_Prop2"])
    return travel, revolutions


def verify_clip(file, left_handed=False):
    flags = ai.Process_Triangulate | ai.Process_ValidateDataStructure
    if left_handed:
        flags |= (ai.Process_MakeLeftHanded | ai.Process_FindInstances |
                  ai.Process_OptimizeMeshes | ai.Process_RemoveRedundantMaterials |
                  ai.Process_JoinIdenticalVertices | ai.Process_LimitBoneWeights)
    try:
        scene = ai.import_file(str(file), flags)
    except RuntimeError as error:
        # X parser errors can repeat every key in the remainder of the file.
        raise ValueError(str(error)[:300]) from None
    check(scene.num_animations == 1, "expected one animation")
    anim = scene.animations[0]
    check(anim.name == file.stem, "file and AnimationSet names differ")
    check(anim.ticks_per_second > 0, "missing tick rate")
    seconds = anim.duration / anim.ticks_per_second
    check(.25 <= seconds <= 5, f"unexpected cycle duration {seconds} s")
    nodes = {node.name: node for node in walk(scene.root_node)}
    verify_skin(scene, nodes)
    tracks = {track.node_name: track for track in anim.channels}
    check(len(tracks) == anim.num_channels, "duplicate animation channels")
    check(tracks.keys() <= nodes.keys(), "unbound channels " + str(tracks.keys() - nodes.keys()))

    def chain(*names):
        for bone in names:
            check(bone in tracks, "missing track " + bone)
        for parent, child in zip(names, names[1:]):
            check(nodes[child].parent_name == parent, "incorrect parent for " + child)

    chain("Dummy01", "Bip01", "Bip01_Pelvis", "Bip01_Spine", "Bip01_Spine1", "Bip01_Neck")
    chain("Translation_Data")
    chain("Bip01", "Bip01_Prop1")
    chain("Bip01", "Bip01_Prop2")
    for side in ("L", "R"):
        chain("Bip01_Neck", *(f"Bip01_{side}_{bone}" for bone in ARMS))
        chain("Bip01_Spine", *(f"Bip01_{side}_{b}" for b in ("Thigh", "Calf", "Foot", "Toe0")))

    moving = set()
    poses = {}
    samples = round(seconds * 30) + 1
    grid = np.linspace(0, anim.duration, samples)
    for name, track in tracks.items():
        times, rotations = keys(track, "rotation", anim.duration)
        dates, positions = keys(track, "position", anim.duration)
        keys(track, "scaling", anim.duration)
        if left_handed:
            # Reflect translation and the axial vector of the quaternion
            # back to the reference coordinates used by the contact checks.
            positions = positions * [1, 1, -1]
            rotations = rotations * [-1, -1, 1, 1]
        for timeline in (times, dates):
            check(len(timeline) <= 2 or (len(timeline) == samples and np.allclose(timeline, grid)),
                  name + " unexpected frame timing")
        poses[name] = positions, rotations
        if np.min(np.abs(rotations @ rotations[0])) < .99999:
            moving.add(name)
        if name == "Translation_Data":
            check(np.allclose(positions, 0, atol=.0001), "unwanted root movement")
        if name.endswith(("_Forearm", "_Hand")):
            lengths = np.linalg.norm(positions, axis=1)
            check(np.allclose(lengths, .1371, atol=.009), "implausible length for " + name)
    for side in ("L", "R"):
        check(f"Bip01_{side}_UpperArm" in moving and f"Bip01_{side}_Forearm" in moving,
              f"no push motion in {side} arm")
    check(samples >= 6, "too few samples for a smooth stroke")
    travel, revs = verify_contacts(nodes, poses, samples, file.stem.removeprefix("Bob_FW_Push"))
    return (anim.name, seconds, samples, len(tracks), len(moving), round(float(travel), 5),
            round(float(revs), 4))


def verify(tool):
    action = "FW_Push" + tool
    clip = "Bob_" + action
    node = ElementTree.parse(MEDIA / "AnimSets" / "player" / "actions" / (action + ".xml"))
    check(node.findtext("m_Name") == action, "wrong action name")
    check(node.findtext("m_AnimName") == clip, "wrong clip binding")
    check(node.findtext("m_Looped") == "true", "action must loop")
    check(any(c.findtext("m_Name") == "PerformingAction" and c.findtext("m_Value") == action
              for c in node.findall("m_Conditions")), "missing timed action condition")
    path = MEDIA / "anims_X" / "Bob" / (clip + ".x")
    summary = verify_clip(path)
    check(summary == verify_clip(path, left_handed=True), "left-handed import differs")
    name, seconds, samples, channels, moving, travel, revs = summary
    print(f"PASS {name}  {seconds:.3f} s  {samples} samples  "
          f"{channels} channels  {moving} rotating  {travel:.3f} m stroke  "
          f"{revs:.3f} revolutions of travel")


if __name__ == "__main__":
    errors = []
    for tool in TOOLS:
        try:
            verify(tool)
        except Exception as exc:
            errors.append(f"{tool}: {str(exc)[:300]}")
    if errors:
        raise SystemExit("\n".join(errors))
    print(f"Verified {len(TOOLS)} push loops directly from the mod folder.")
