"""Build and verify local runtime and source archives without modifying game files."""
from pathlib import Path
import argparse
import zipfile
import re

ROOT = Path(__file__).resolve().parents[1]


def package(destination, source):
    top = ROOT if source else ROOT/"Fieldworks"
    paths = {}
    for path in sorted(top.rglob("*")):
        rel = path.relative_to(ROOT)
        if not path.is_file() or {"__pycache__","cache","dist",".git","downloads"} & set(rel.parts):
            continue
        if path.name not in (".gitignore",".gitattributes") and path.suffix.lower() not in {
                ".fbx",".png",".lua",".txt",".info",".py",".md",".json",".blend",".xml",".x",".mp4",".html",".wav",".gif"}:
            continue
        key = "Fieldworks-source/"+rel.as_posix() if source else rel.as_posix()
        paths[key] = path
    if not source:
        for name in ("Fieldworks/common/FieldGuide.txt","Fieldworks/42/mod.info","Fieldworks/42/poster.png"):
            if name not in paths:
                raise ValueError("Missing "+name)
        if sum(k.endswith(".fbx") for k in paths) != 7:
            raise ValueError("Expected six new-game models and one legacy reel")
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
        for action in ("EmptyBag","SetSprinkler","ConnectInjector"):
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


KITS=("WheelHoe","PowerTiller","BagMower","BedRoller","RowDibbler","ChemicalInjector","SprayLine")


def artist_kit(destination,tools):
    base="https://github.com/stachenuggets/PZ-Fieldworks/blob/main/"
    entries={}
    for kind in tools:
        folder=ROOT/'kit'/kind
        parts=[kind]+(['BagMower_EmptyBag'] if kind=='BagMower' else [])
        needed={kind+s for s in ('.fbx','.png','_Icon.png')}
        notes=(folder/'README.md').read_text(encoding='utf8')
        for stem in parts:
            clip={"SprayLine":"SetSprinkler","ChemicalInjector":"ConnectInjector",
                  "BagMower_EmptyBag":"EmptyBag"}.get(stem,"Push"+stem)
            needed.add("Bob_FW_"+clip+".x")
            needed.update(stem+s for s in ('.blend','_Character.fbx','_Equipment.fbx'))
            gif=stem+'.gif'
            entries[kind+'/'+gif]=(ROOT/'docs'/gif).read_bytes()
            notes=notes.replace('../../docs/'+gif,gif)
        for name in sorted(needed):
            content=(folder/name).read_bytes()
            media=ROOT/'Fieldworks/42/media'
            if name.endswith('.x'):
                original=media/'anims_X/Bob'/name
            elif name.endswith('_Icon.png'):
                original=media/'textures'/('Item_FW_'+kind+'.png')
            elif name.endswith('.png'):
                original=media/'textures/WorldItems'/('FW_'+kind+'.png')
            else:
                original=None
            if original and original.read_bytes()!=content:
                raise ValueError('Out of date '+name)
            entries[kind+'/'+name]=content
        notes=notes.replace('](../../',']('+base)
        for link in re.findall(r"\]\(([^)]+)\)",notes):
            if not link.startswith(('https://','#')) and kind+'/'+link not in entries:
                raise ValueError('Broken standalone kit link '+link)
        entries[kind+'/README.md']=notes.encode('utf8')
    with zipfile.ZipFile(destination,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=7) as z:
        for key,content in sorted(entries.items()):
            z.writestr(key,content)
    with zipfile.ZipFile(destination) as z:
        if set(z.namelist())!=entries.keys() or any(z.read(k)!=v for k,v in entries.items()):
            raise ValueError('Archive failed content checks '+str(destination))
    print(f'Verified {destination.name} with {len(entries)} files.')


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--out",type=Path,default=ROOT/"dist")
    out=ap.parse_args().out.resolve()
    out.mkdir(exist_ok=True,parents=True)
    package(out/"Fieldworks-Build42.zip",False)
    package(out/"Fieldworks-Source.zip",True)
    for kind in KITS:
        artist_kit(out/(kind+'.zip'),[kind])
    artist_kit(out/'Fieldworks-Artist-Kits.zip',KITS)
