"""Build and verify local runtime and source archives without modifying game files."""
from pathlib import Path
import argparse
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def package(destination, source):
    top = ROOT if source else ROOT/"Fieldworks"
    paths = {}
    for path in sorted(top.rglob("*")):
        rel = path.relative_to(ROOT)
        if not path.is_file() or {"__pycache__","cache","dist"} & set(rel.parts):
            continue
        if path.name != ".gitignore" and path.suffix.lower() not in {
                ".fbx",".png",".lua",".txt",".info",".py",".md",".json",".blend",".xml",".x",".mp4",".html",".wav",".gif"}:
            continue
        key = "Fieldworks-source/"+rel.as_posix() if source else rel.as_posix()
        paths[key] = path
    if not source:
        for name in ("Fieldworks/common/FieldGuide.txt","Fieldworks/42/mod.info","Fieldworks/42/poster.png"):
            if name not in paths:
                raise ValueError("Missing "+name)
        if sum(k.endswith(".fbx") for k in paths) != 6:
            raise ValueError("Expected all six models")
        base = "Fieldworks/42/media/"
        for kind in ("PowerTiller","BagMower","BedRoller","RowDibbler","WheelHoe"):
            for part in (f"anims_X/Bob/Bob_FW_Push{kind}.x",
                         f"AnimSets/player/actions/FW_Push{kind}.xml",
                         f"models_X/Static/FW_Held_{kind}.x",
                         f"models_X/Static/FW_Drive_{kind}.x"):
                if base+part not in paths:
                    raise ValueError("Missing "+part)
        paths['Fieldworks/common/Handbook.html']=ROOT/'docs/Handbook.html'
        for kind in ("BagMower","PowerTiller"):
            for i in range(1,17):
                part=f"models_X/Static/FW_Roll_{kind}_{i}.x"
                if base+part not in paths:
                    raise ValueError("Missing "+part)
        for action in ("EmptyBag","SetSprinkler"):
            for part in (f"anims_X/Bob/Bob_FW_{action}.x",f"AnimSets/player/actions/FW_{action}.xml"):
                if base+part not in paths:
                    raise ValueError("Missing "+part)
        if base+"scripts/Fieldworks_Held.txt" not in paths:
            raise ValueError("Missing held model registrations")
    elif not all("Fieldworks-source/"+part in paths for part in
                 ["art/Fieldworks-Pushing.blend","docs/Fieldworks-Pushing.mp4","tools/check_clips.py",
                  "art/parts.json","art/mechanics.py","art/detail_pass.py"]):
        raise ValueError("Missing animation source, preview or tests")
    with zipfile.ZipFile(destination,"w",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for key,path in paths.items():
            z.write(path,key)
    with zipfile.ZipFile(destination) as z:
        if z.testzip() or len(z.namelist()) != len(paths):
            raise ValueError("Archive verification failed")
        for key,path in paths.items():
            if z.read(key) != path.read_bytes():
                raise ValueError("Archive mismatch "+key)
    print(f"Verified {len(paths)} files in {destination.name} ({destination.stat().st_size:,} bytes).")


def artist_kit(destination):
    kit=ROOT/'kit/WheelHoe'
    media=ROOT/'Fieldworks/42/media'
    for name,original in {
        'WheelHoe.png':'textures/WorldItems/FW_WheelHoe.png',
        'WheelHoe_Icon.png':'textures/Item_FW_WheelHoe.png',
        'Bob_FW_PushWheelHoe.x':'anims_X/Bob/Bob_FW_PushWheelHoe.x'
    }.items():
        if (kit/name).read_bytes()!=(media/original).read_bytes(): raise ValueError('Out of date '+name)
    with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name in ('WheelHoe.fbx','WheelHoe_Character.fbx','WheelHoe_Equipment.fbx',
                     'WheelHoe.png','WheelHoe_Icon.png','Bob_FW_PushWheelHoe.x','WheelHoe.blend'):
            z.write(kit/name,'WheelHoe/'+name)
        notes=(kit/'README.md').read_text(encoding='utf8')
        notes=notes.replace('../../docs/WheelHoe.gif','WheelHoe.gif').replace(
               '../../Fieldworks/', 'https://github.com/stachenuggets/PZ-Fieldworks/blob/main/Fieldworks/')
        z.writestr('WheelHoe/README.md',notes)
        z.write(ROOT/'docs/WheelHoe.gif','WheelHoe/WheelHoe.gif')
    with zipfile.ZipFile(destination) as z:
        if z.testzip() or len(z.namelist())!=9: raise ValueError('Kit failed its CRC or file count')
    print('Verified standalone WheelHoe kit.')

if __name__=="__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,default=ROOT/"dist")
    out=ap.parse_args().out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    package(out/"Fieldworks-Build42.zip",False)
    package(out/"Fieldworks-Source.zip",True)
    artist_kit(out/"WheelHoe.zip")
