"""Check distributable Blender/FBX kits and the GIFs linked from their READMEs.

    python tools/check_kits.py                 # the six original kits
    python tools/check_kits.py WheelHoe        # one or more named folders
    python tools/check_kits.py --injector      # include the injector kit

This reads the exports directly. The Blender exporters separately round-trip
each FBX and compare world matrices against the authored scene at every frame.
"""
import argparse
from pathlib import Path
import re
import struct

import assimp_py as ai
import numpy as np
from PIL import Image, ImageSequence

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "Fieldworks/42/media"
TOOLS = ("WheelHoe", "BagMower", "BedRoller", "RowDibbler", "PowerTiller", "SprayLine")
INJECTOR = "ChemicalInjector"
# First object is the moving handle or fixed base. The remaining objects turn.
OBJECTS = {
    "WheelHoe": ("WheelHoe", "Wheel"),
    "BagMower": ("BagMower", "Blade", "Front", "Rear"),
    "PowerTiller": ("PowerTiller", "Tines", "Transport"),
    "RowDibbler": ("RowDibbler", "DibbleWheel"),
    "BedRoller": ("BedRoller", "Drum"),
    "SprayLine": ("Reel", "Stake"),
    INJECTOR: ("Body","Connector","Selector"),
    "BagMower_EmptyBag": ("Mower", "Catcher"),
}
SERVICE = {"SprayLine": "SetSprinkler", "BagMower_EmptyBag": "EmptyBag",
           INJECTOR: "ConnectInjector"}
PROPS = {"Bip01_Prop1", "Bip01_Prop2"}


def check(test, path, detail):
    if not test:
        raise ValueError(f"{path.relative_to(ROOT)}: {detail}")


def binary_scene(path):
    if path.suffix == ".fbx":
        data = path.read_bytes()
        check(data.startswith(b"Kaydara FBX Binary  \0\x1a\0"), path, "expected binary FBX")
        # FBX string properties begin with 'S' and a little-endian byte count.
        # This also checks authoring paths that Assimp omits from its materials.
        for match in re.finditer(rb"S..\x00\x00(?=[\x20-\x7e])", data, re.S):
            size, = struct.unpack_from("<I", data, match.start() + 1)
            name = data[match.end():match.end()+size].split(b"\0", 1)[0]
            if name.lower().endswith((b".blend", b".png")):
                check(not re.search(rb"[:/\\]", name), path, "non-portable source or texture path")
    try:
        scene = ai.import_file(str(path), ai.Process_Triangulate | ai.Process_ValidateDataStructure)
    except Exception as exc:
        raise ValueError(f"{path.name}: Assimp could not load the export: {exc}") from exc
    check(scene.num_meshes > 0, path, "no geometry")
    for mesh in scene.meshes:
        check(mesh.num_faces > 0 and np.isfinite(np.asarray(mesh.vertices)).all(),
              path, f"empty or invalid geometry on {mesh.name}")
    return scene


def check_blend(path):
    # Blender's compressed output is a seekable Zstandard stream. Check the
    # footer and each chunk boundary, catching truncation without invoking Blender.
    data = path.read_bytes()
    check(len(data) > 256 and b"BLENDER" in data[:256], path, "missing Blender header")
    count, flags, magic = struct.unpack_from("<IBI", data, -9)
    size = count * (12 if flags & 128 else 8) + 9
    table = len(data) - size - 8
    check(magic == 0x8F92EAB1 and count and table > 0 and
          struct.unpack_from("<II", data, table) == (0x184D2A5E, size),
          path, "missing Blender seek table or incomplete file")
    pos = 0
    for index in range(count):
        offset = table + 8 + index * (12 if flags & 128 else 8)
        compressed, raw = struct.unpack_from("<II", data, offset)
        check(data[pos:pos+4] == b"(\xb5/\xfd" and compressed > 4 and raw > 0,
              path, f"invalid compressed block {index}")
        pos += compressed
    check(pos == table, path, "compressed block length mismatch")


def hierarchy(scene):
    parents = {}

    def visit(node):
        for child in node.children:
            parents[child.name] = node.name
            visit(child)

    visit(scene.root_node)
    return parents


def game_clip(path, runtime):
    if runtime:
        check(path.read_bytes() == (MEDIA / "anims_X/Bob" / path.name).read_bytes(),
              path, "differs from the runtime DirectX action")
    scene = binary_scene(path)
    check(scene.num_animations == 1, path, "expected one DirectX action")
    anim = scene.animations[0]
    check(anim.name == path.stem and anim.duration > 0 and anim.ticks_per_second == 4800,
          path, "action name or timebase mismatch")
    joints = {c.node_name for c in anim.channels}
    check(len(joints) == anim.num_channels == 45 and PROPS <= joints, path, "incomplete PZ action rig")
    parents = hierarchy(scene)
    check(joints <= parents.keys(), path, "unbound DirectX joint")
    frames = anim.duration * 60 / anim.ticks_per_second
    check(frames == round(frames), path, "length does not match the FBX frame grid")
    return int(frames), {name: parents[name] for name in joints}


def track_motion(scene, path, stem, frames, expected):
    check(scene.num_animations == 1, path, "expected one animation")
    anim = scene.animations[0]
    check(anim.name == stem and anim.ticks_per_second == 60 and abs(anim.duration - frames) < 1e-6,
          path, f"expected {stem} at 60 fps over {frames} frame intervals")
    channels = {c.node_name: c for c in anim.channels}
    check(channels.keys() == expected and anim.num_channels == len(expected),
          path, f"incorrect animated objects {channels.keys() ^ expected}")
    moving, rotating = set(), set()
    grid = np.arange(frames + 1)
    for name, channel in channels.items():
        for prop, width in (("position", 3), ("rotation", 4), ("scaling", 3)):
            times = np.asarray(getattr(channel, prop + "_key_times"))
            values = np.asarray(getattr(channel, prop + "_key_values")).reshape(-1, width)
            check(len(times) == len(values) == len(grid) and np.allclose(times, grid) and
                  np.isfinite(values).all(), path, f"bad {prop} samples for {name}")
            if prop == "rotation":
                check(np.allclose(np.linalg.norm(values, axis=1), 1, atol=1e-4), path, name + " quaternion")
                if np.min(np.abs(values @ values[0])) < .99999:
                    rotating.add(name)
            elif prop == "position" and np.ptp(values, axis=0).max() > .0001:
                moving.add(name)
    return moving, rotating


def check_character(path, stem, frames, joints):
    scene = binary_scene(path)
    parents = hierarchy(scene)
    rig = stem + " rig"
    for name, parent in joints.items():
        check(parents.get(name) == (parent if parent in joints else rig),
              path, f"incorrect joint parent for {name}")
    moving, rotating = track_motion(scene, path, stem, frames, set(joints) | {rig})
    check(PROPS <= moving | rotating and any("Arm" in name for name in rotating),
          path, "frozen arms or prop sockets")
    # Assimp returns one mesh per material for the single skinned operator.
    for mesh in scene.meshes:
        check(mesh.name == "Fieldworks operator" and mesh.num_bones == 45 and
              {b.name for b in mesh.bones} == joints.keys(), path, "operator mesh or skin mismatch")
        weights = np.zeros(mesh.num_vertices)
        for bone in mesh.bones:
            if bone.num_weights:
                np.add.at(weights, np.asarray(bone.weight_vertex_ids), np.asarray(bone.weights))
        check(np.allclose(weights, 1, atol=.0001), path, "missing or unnormalized skin weights")
    check(not any(m.get("TEXTURES") for m in scene.materials), path, "unexpected character texture dependency")


def check_equipment(path, kind, stem, frames=None):
    scene = binary_scene(path)
    objects = OBJECTS[stem]
    if frames is None:
        check(not scene.num_animations, path, "static FBX contains motion")
        if kind == "SprayLine":
            objects = ("SprayLine",)  # stowed three-stake model
    else:
        moving, rotating = track_motion(scene, path, stem, frames, set(objects))
        check(set(objects[1:]) <= rotating, path, "frozen component " + str(set(objects[1:]) - rotating))
        if stem not in SERVICE:
            check(objects[0] in moving, path, "stationary push handle")
    check(scene.num_meshes == len(objects) and {m.name for m in scene.meshes} == set(objects)
          and hierarchy(scene).keys() == set(objects), path, "wrong equipment mesh set")
    geometry = {}
    for mesh in scene.meshes:
        check(not mesh.num_bones and mesh.texcoords and len(mesh.texcoords) == 1,
              path, f"{mesh.name} needs one UV layer and no skin")
        uv = np.asarray(mesh.texcoords[0])
        check(uv.size == 2 * mesh.num_vertices and np.all((uv >= 0) & (uv <= 1)),
              path, f"invalid UVs on {mesh.name}")
        mat = scene.materials[mesh.material_index]
        check(mat.get("TEXTURE_BASE") == kind + ".png" and
              {t for paths in mat.get("TEXTURES", {}).values() for t in paths} == {kind + ".png"},
              path, f"expected local {kind}.png on {mesh.name}")
        geometry[mesh.name] = (bytes(mesh.vertices), bytes(mesh.indices), bytes(uv))
    return geometry


def check_images(folder, kind):
    for suffix, expected, mode, src in [
        (".png", (1024,1024) if kind == INJECTOR else (256, 512), "RGB", f"WorldItems/FW_{kind}.png"),
        ("_Icon.png", (32, 32), "RGBA", f"Item_FW_{kind}.png"),
    ]:
        path = folder / (kind + suffix)
        check(path.read_bytes() == (MEDIA / "textures" / src).read_bytes(),
              path, "differs from the runtime image")
        with Image.open(path) as image:
            check(image.format == "PNG" and image.size == expected and image.mode == mode,
                  path, f"expected {expected} {mode} PNG")
            image.verify()
        with Image.open(path) as image:
            image.load()
            if mode == "RGBA":
                check(image.getextrema()[3] == (0, 255), path, "missing icon transparency")


def check_gif(stem, frames):
    path = ROOT / "docs" / (stem + ".gif")
    check(path.is_file(), path, "missing documentation GIF")
    # The service stage holds its opening and closing poses. Push previews
    # play one continuous cycle. GIF frame delays have 10 ms resolution.
    seconds = frames / 60 + (16 / 30 if stem in SERVICE else 0)
    with Image.open(path) as image:
        check(image.format == "GIF" and image.size == (848, 530) and image.info.get("loop") == 0,
              path, "expected looping 848 x 530 GIF")
        check(image.n_frames == round(seconds * 25), path, "incorrect GIF frame count")
        elapsed = 0
        samples = set()
        for frame in ImageSequence.Iterator(image):
            delay = frame.info.get("duration", 0)
            check(delay > 0, path, "missing GIF frame duration")
            elapsed += delay
            samples.add(frame.convert("RGB").resize((48, 30)).tobytes())
        check(abs(elapsed - seconds * 1000) <= 10 and len(samples) >= image.n_frames // 3,
              path, "incorrect preview duration or frozen frames")


def check_readme(folder, files, stems):
    path = folder / "README.md"
    links = re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8-sig"))
    targets = set()
    for link in links:
        if link.startswith(("#", "https://", "http://")):
            continue
        dest = (folder / link.split("#", 1)[0]).resolve()
        check(dest.is_relative_to(ROOT) and dest.is_file(), path, f"broken local link {link}")
        targets.add(dest)
    needed = {folder / name for name in files} | {ROOT / "docs" / (s + ".gif") for s in stems}
    check(needed <= targets, path, "missing links to " + ", ".join(sorted(p.name for p in needed - targets)))


def verify_kit(kind):
    folder = ROOT / "kit" / kind
    check(folder.is_dir(), folder, "missing kit")
    stems = [kind, "BagMower_EmptyBag"] if kind == "BagMower" else [kind]
    files = {kind + suffix for suffix in (".fbx", ".png", "_Icon.png")}
    clips = {}
    for stem in stems:
        clips[stem] = "Bob_FW_" + SERVICE.get(stem, "Push" + stem) + ".x"
        files.add(clips[stem])
        files.update(stem + s for s in (".blend", "_Character.fbx", "_Equipment.fbx"))
    expected = files | {"README.md"}
    actual = {p.name for p in folder.iterdir() if p.is_file()}
    check(actual == expected, folder,
          f"missing {sorted(expected - actual)}, unexpected {sorted(actual - expected)}")
    check_readme(folder, files, stems)
    check_images(folder, kind)
    static = check_equipment(folder / (kind + ".fbx"), kind, kind)
    for stem in stems:
        check_blend(folder / (stem + ".blend"))
        frames, joints = game_clip(folder / clips[stem], True)
        check_character(folder / (stem + "_Character.fbx"), stem, frames, joints)
        path = folder / (stem + "_Equipment.fbx")
        animated = check_equipment(path, kind, stem, frames)
        if stem not in SERVICE:
            check(animated == static, path, "static and animated geometry or UVs differ")
        check_gif(stem, frames)
        print(f"{stem}: {len(animated)} equipment parts, {len(joints)} joints, "
              f"{frames} intervals at 60 Hz, matched action and preview.")


def verify(injector=False):
    for kind in TOOLS:
        verify_kit(kind)
    if injector:
        verify_kit(INJECTOR)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tools", nargs="*", help="Named kit directories to check instead of the full set")
    parser.add_argument("--injector", action="store_true", help="Include the ChemicalInjector artist kit")
    args = parser.parse_args()
    if args.tools:
        for selected in args.tools:
            if selected not in (*TOOLS, INJECTOR):
                parser.error("unknown kit " + selected)
            verify_kit(selected)
    else:
        verify(args.injector)
