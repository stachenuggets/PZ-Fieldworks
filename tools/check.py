"""Validate the runtime folder and execute each Lua suite in a clean VM.
Optionally compare crafting and loot references to a local Build 42 install.
"""
import argparse
from pathlib import Path
import os
import re
import json
from PIL import Image
from lupa.lua51 import LuaRuntime

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "Fieldworks"
MEDIA = MOD / "42/media"
LUA = MEDIA / "lua"
KINDS = {"PowerTiller","BagMower","WheelHoe","BedRoller","RowDibbler","SprayLine","ChemicalInjector"}


def read(path):
    return path.read_text(encoding="utf-8-sig")


def check(value, message):
    if not value:
        raise ValueError(message)


def data_files():
    check(read(MOD/"mod.info") == read(MOD/"42/mod.info"), "metadata drift")
    check("id=Fieldworks" in read(MOD/"42/mod.info").splitlines(), "wrong mod ID")
    check((MOD/"poster.png").read_bytes() == (MOD/"42/poster.png").read_bytes(), "poster drift")
    text = {p.stem: read(p) for p in (MEDIA/"scripts").glob("*.txt")}
    for name,content in text.items():
        check(content.count("{") == content.count("}"), name+" has mismatched braces")
    names, recipes, tips = (json.loads(read(LUA/"shared/Translate/EN"/(n+".json")))
                            for n in ("ItemName","Recipes","Tooltip"))
    items = dict(re.findall(r"item\s+(\w+)\s*{([^}]+)}",text["Fieldworks_Items"]))
    models = dict(re.findall(r"model\s+FW_(\w+)\s*{([^}]+)}",text["Fieldworks_Models"]))
    for part in ("Held","Drive"):
        bindings = dict(re.findall(r"model\s+FW_"+part+r"_(\w+)\s*{([^}]+)}",text["Fieldworks_Held"]))
        check(set(bindings)==KINDS-{"SprayLine","ChemicalInjector"},"wrong set of pushing models")
        for kind,model in bindings.items():
            stem=f"FW_{part}_{kind}"
            check(f"mesh = Static/{stem}," in model and
                  f"texture = WorldItems/FW_{kind}," in model and
                  "scale = 1.0," in model, stem+" binding")
            check((MEDIA/"models_X/Static"/(stem+".x")).is_file(),stem+" assembly")
    crafts = dict(re.findall(r"craftRecipe\s+CraftFW(\w+)\s*\{(.*?)\n    }", text["Fieldworks_Recipes"], re.S))
    check(set(items)==set(models)==KINDS and set(crafts)==KINDS-{"SprayLine"},"item, model or recipe list drift")
    for kind in KINDS:
        stem = "FW_"+kind
        check("Fieldworks."+kind in names and "Tooltip_"+stem in tips and (kind=="SprayLine" or "CraftFW"+kind in recipes),kind+" text")
        check("Tooltip = Tooltip_"+stem+"," in items[kind],kind+" tooltip")
        check("WorldStaticModel = "+stem+"," in items[kind] and "Icon = "+stem+"," in items[kind],kind+" binding")
        check(kind=="SprayLine" or "item 1 Fieldworks."+kind+"," in crafts[kind],kind+" crafting output")
        for key in ("mesh","texture"):
            check(key+" = WorldItems/"+stem+"," in models[kind],kind+" "+key)
        mesh = (MEDIA/"models_X/WorldItems"/(stem+".fbx")).read_bytes()
        check(mesh.startswith(b"Kaydara FBX Binary") and b":\\Users\\" not in mesh, kind+" FBX")
        with Image.open(MEDIA/"textures"/("Item_"+stem+".png")) as icon:
            check(icon.mode == "RGBA" and icon.size == (32,32) and icon.getextrema()[3] == (0,255), kind+" icon")
        with Image.open(MEDIA/"textures/WorldItems"/(stem+".png")) as tex:
            check(tex.size == ((1024,1024) if kind=="ChemicalInjector" else (256,512)),kind+" atlas")
            tex.verify()
    print("Matched six current tools and one legacy item, recipes, models, atlases, icons and English text entries.")
    return text["Fieldworks_Recipes"]


def local_refs(game,crafts):
    data = game/"media"
    native = "\n".join(p.read_text(encoding="utf8",errors="replace") for p in (data/"scripts").rglob("*.txt"))
    ids = set(re.findall(r"(?m)^\s*item\s+(\w+)\s*\{",native))
    materials = set(re.findall(r"\[Base\.(\w+)\]",crafts))
    check(not materials-ids, f"Missing native items {materials-ids}")
    tags = set(re.findall(r"tags\[(base:\w+)\]",crafts))
    names=json.loads(read(data/"lua/shared/Translate/EN/ItemName.json"))
    for part in ("MetalPipe","Fertilizer","GardeningSprayMilk","GardeningSprayCigarettes","SlugRepellent"):
        check(part in ids and names.get("Base."+part),"missing injector input "+part)
    for tag in tags:
        check(tag in native, "Missing tag "+tag)
    pools = set(re.findall(r"^    (\w+) = \{", read(LUA/"server/Fieldworks_Loot.lua"), re.M))
    dist = read(data/"lua/server/Items/ProceduralDistributions.lua")
    check(len(pools)==5, "Five loot pools expected")
    for pool in pools:
        check(re.search(r"\b"+pool+r"\s*=\s*\{",dist), "Missing loot pool "+pool)
    sounds = set(re.findall(r'sound="([^"]+)"', read(LUA/"shared/Fieldworks_Core.lua")))
    for sound in sounds:
        check(re.search(r"\bsound\s+"+sound+r"\b",native), "Missing sound "+sound)
    print(f"Resolved {len(materials)} native ingredients, {len(tags)} tool tags, "
          f"{len(pools)} loot lists and {len(sounds)} game sounds.")


def tests():
    os.chdir(ROOT)
    compile_lua = LuaRuntime().eval('function(f) assert(loadfile(f)) end')
    for path in sorted(LUA.rglob("*.lua")):
        compile_lua(str(path))
    suites = ["world","work","loot","client","plan","gear","resources","autoinject","push"]
    for suite in suites:
        lua = LuaRuntime()
        lua.execute(f'dofile("tests/{suite}.lua")')
    print(f"All {len(suites)} Lua 5.1 suites passed in separate runtimes.")


if __name__=="__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--game",type=Path,help="Optional path to ProjectZomboid for read-only reference checks")
    args = ap.parse_args()
    crafts = data_files()
    if args.game:
        local_refs(args.game,crafts)
    import check_parts, check_markers, sounds, handbook, check_service, check_wheels
    import check_kits, check_injector_motion, check_walk
    check_kits.verify(injector=True)
    check_injector_motion.verify()
    check_parts.verify(MEDIA, args.game)
    handbook.verify()
    check_markers.main()
    if args.game: check_markers.native_client(args.game)
    sounds.verify()
    check_wheels.check_all()
    check_walk.verify()
    for action in check_service.PARTS:
        check_service.verify(action)
    options=read(MEDIA/"sandbox-options.txt")
    ids=set(re.findall(r"option Fieldworks\.(\w+)",options))
    check(len(ids)==7 and options.count("translation = Fieldworks_")==7,"Sandbox options missing")
    for lang in ("EN","ES"):
        keys=json.loads(read(LUA/f"shared/Translate/{lang}/Sandbox.json"))
        check(all("Sandbox_Fieldworks_"+k in keys for k in ids),lang+" sandbox labels")
    if args.game:
        native_lua=(args.game.resolve()/"media/lua").as_posix()
    tests()
    if args.game:
        LuaRuntime().eval('assert(loadfile("tests/resources.lua"))')(native_lua)
    from check_clips import TOOLS, verify
    for tool in TOOLS:
        verify(tool)
