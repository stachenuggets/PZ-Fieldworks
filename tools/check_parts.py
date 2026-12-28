"""Check Fieldworks parts, script recipes and service menu text without launching the game."""
import argparse
import json
import re
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "Fieldworks/42/media"
TOOLS = {"PowerTiller", "BagMower", "WheelHoe", "BedRoller", "RowDibbler", "ChemicalInjector"}
PARTS = {"MowerBlade", "BluntBlade", "TillerTines", "WornTines", "LightCatcher",
         "CanvasCatcher", "ServiceKit"}
WORN = {"BluntBlade", "WornTines"}


def read(path):
    return path.read_text(encoding="utf-8-sig")


def require(value, label):
    if not value:
        raise ValueError(label)


def translations(media, lang, group):
    return json.loads(read(media / "lua/shared/Translate" / lang / (group + ".json")))


def scripts(media, name):
    return read(media / "scripts" / ("Fieldworks_" + name + ".txt"))


def recipes(media):
    """Parse the two small recipe scripts. Reject unknown syntax to avoid silently dropping inputs."""
    found = {}
    for name in ("Recipes", "PartRecipes"):
        data = scripts(media, name)
        for key, body in re.findall(r"\bcraftRecipe\s+(\w+)\s*\{(.*?)\n    }", data, re.S):
            require(key not in found, f"Duplicate recipe {key}")
            skill = re.search(r"SkillRequired\s*=\s*(\w+):(\d+),", body)
            output = re.search(r"outputs\s*{\s*item 1 Fieldworks\.(\w+),\s*}", body)
            inputs = re.search(r"inputs\s*{([^}]+)}", body)
            require(skill and output and inputs, f"Incomplete recipe {key}")
            rows = []
            for line in inputs[1].strip().splitlines():
                match = re.fullmatch(
                    r"item (\d+) (tags)?\[([\w.:]+)\]( mode:keep)?( flags\[NoBrokenItems\])?,",
                    line.strip())
                require(match, f"Unexpected ingredient in {key}: {line.strip()}")
                count, tag, item, kept, intact = match.groups()
                require(int(count) > 0 and bool(tag) == bool(kept), f"Bad input in {key}")
                require(not tag or (intact and item.startswith("base:")), f"Bad tool in {key}")
                rows.append((int(count), item, bool(kept), bool(intact)))
            found[key] = (skill[1], int(skill[2]), output[1], rows)
        require(data.count("craftRecipe") == sum(key in data for key in found), f"Unread recipe in {name}")
    return found


def verify(media=MEDIA, game=None):
    media = Path(media)
    items = {}
    for group, expected in (("Parts", PARTS), ("Items", TOOLS | {"SprayLine"})):
        entries = re.findall(r"\bitem\s+(\w+)\s*{([^}]+)}", scripts(media, group))
        require(len(entries) == len(expected) and set(dict(entries)) == expected, group + " registry")
        items.update(entries)
    gear = read(media / "lua/shared/Fieldworks_Gear.lua")
    weights = {}
    for name, body in items.items():
        weight = re.search(r"Weight\s*=\s*([\d.]+),", body)
        require(weight and float(weight[1]) > 0, f"Bad weight for {name}")
        weights[name] = float(weight[1])
        if name in TOOLS:
            spec = re.search(rf"\b{name}=\{{mass=([\d.]+)", gear)
            require(spec and float(spec[1]) == weights[name], f"Base mass mismatch for {name}")
        require(f"Icon = FW_{name}," in body and f"Tooltip = Tooltip_FW_{name}," in body, name)
        with Image.open(media / "textures" / f"Item_FW_{name}.png") as icon:
            require(icon.mode == "RGBA" and icon.size == (32, 32) and
                    icon.getextrema()[3] == (0, 255), f"Wrong icon for {name}")
    require(abs(weights["CanvasCatcher"] - weights["LightCatcher"] - .30) < 1e-6, "Bag weights")

    catalog = recipes(media)
    built = {entry[2] for entry in catalog.values()}
    require(built == set(items) - WORN - {"SprayLine"} and len(catalog) == 13, "Missing tool or part recipe")
    native, tags = set(), set()
    for name, (_, _, out, ingredients) in catalog.items():
        require(name.endswith("FW" + out), f"Wrong recipe output for {name}")
        for _, item, kept, _ in ingredients:
            if kept:
                tags.add(item)
            elif item.startswith("Base."):
                native.add(item[5:])
            else:
                require(item in {"Fieldworks." + part for part in WORN}, name + " / " + item)
    service = read(media / "lua/shared/Fieldworks_Service.lua")
    for new, old in (("MowerBlade", "BluntBlade"), ("TillerTines", "WornTines")):
        require(f'need="Fieldworks.{new}", give="Fieldworks.{old}"' in service, new + " exchange")
        inputs = catalog["RestoreFW" + new][3]
        require((1, "Fieldworks." + old, False, False) in inputs, old + " restoration")

    ui = translations(media, "EN", "ContextMenu")
    labels = ("Status Future Range Fill Drain NeedFuel NeedCan Amount Blade Tines FitBlade FitTines "
              "NeedFitBlade NeedFitTines Canvas Light FitLight FitCanvas NeedFitLight NeedFitCanvas "
              "EmptyFirst Repair NeedRepair Salvage Confirm Protect DrainFirst LightFirst Estimate NoWear").split()
    for group, needed in (
        ("ItemName", {"Fieldworks." + item for item in items}),
        ("Tooltip", {"Tooltip_FW_" + item for item in items}),
        ("Recipes", set(catalog)),
        ("ContextMenu", {"ContextMenu_FWService_" + label for label in labels}),
    ):
        for lang in ("EN", "ES"):
            strings = translations(media, lang, group)
            for key in needed:
                require(strings.get(key, "").strip(), f"Missing {lang}/{group} key {key}")
                if group == "ContextMenu":
                    args = lambda value: sorted(re.findall(r"%\d+", value))
                    require(args(strings[key]) == args(ui[key]), f"Bad placeholders for {lang}/{key}")

    if game:
        base = Path(game) / "media/scripts"
        text = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in base.rglob("*.txt"))
        names = set(re.findall(r"(?m)^\s*item\s+(\w+)\s*{", text))
        require(native <= names, f"Missing Build 42 ingredients {native - names}")
        for tag in tags:
            require(re.search(r"\b" + re.escape(tag) + r"\b", text), f"Missing Build 42 tag {tag}")
        print(f"Resolved {len(native)} Build 42 ingredients and {len(tags)} retained tool tags.")
    print("Checked seven spare parts, 13 recipes, mass, icon, EN and ES service bindings.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--media", type=Path, default=MEDIA)
    parser.add_argument("--game", type=Path)
    args = parser.parse_args()
    verify(args.media, args.game)
