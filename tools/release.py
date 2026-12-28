"""Rebuild authored assets in isolation and test the actual extracted runtime."""
import argparse, subprocess, sys, shutil, tempfile, zipfile, os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def run(folder,*cmd):
    print('Checking',*(str(x) for x in cmd[1:]),flush=True)
    p=subprocess.run(cmd,cwd=folder,text=True,stdout=subprocess.PIPE,
                     stderr=subprocess.STDOUT,encoding='utf-8',errors='replace')
    if p.returncode:
        raise RuntimeError(p.stdout[-2300:])
    if 'blender' not in str(cmd[0]).lower(): print(p.stdout,flush=True)

def matches(source,rebuilt):
    if not rebuilt.is_file(): return False
    if source.read_bytes()==rebuilt.read_bytes(): return True
    if source.suffix=='.x' and source.parent.name=='Static':
        # Blender's bmesh UV sphere primitive can emit the very same faces
        # in a different order. Check each position, UV and normal as a
        # triangle corner while retaining winding and triangle membership.
        import numpy as np
        import assimp_py as ai
        def faces(path):
            scene=ai.import_file(str(path),ai.Process_Triangulate)
            mesh,=scene.meshes
            indices=np.asarray(mesh.indices).reshape(-1,3)
            data=np.hstack([np.asarray(field).reshape(-1,width) for field,width in (
                (mesh.vertices,3),(mesh.normals,3),(mesh.texcoords[0],2))])
            triangles=data[indices]
            return sorted(tuple(face.ravel()) for face in triangles)
        return faces(source)==faces(rebuilt)
    if source.suffix in {'.txt','.lua','.xml','.json','.info'}:
        return source.read_text(encoding='utf8')==rebuilt.read_text(encoding='utf8')
    return False

def verify(blender,out,game):
    extra=['--game',str(game.resolve())] if game else []
    with tempfile.TemporaryDirectory(prefix='fieldworks-release-') as work:
        build=Path(work)/'build'
        # Authoring inputs include the six short mastered WAVs, authored XML
        # bindings, inventory icons, posters, scripts, docs and translations.
        def ignore(folder,names):
            return [x for x in names if x in {'__pycache__','cache','dist','.git','downloads','models_X','anims_X',
                    'Fieldworks_Held.txt','Fieldworks_Finishes.txt','Fieldworks_ServiceModels.txt',
                    'parts.json','counts.json','timing.json','Fieldworks.blend','Fieldworks-Pushing.blend',
                    'FW_SetSprinkler.xml','FW_EmptyBag.xml','FW_ConnectInjector.xml','Fieldworks_InjectorModels.txt'} or x.endswith('.blend1')
                    or Path(folder).name=='WorldItems' and x.endswith('.png')]
        shutil.copytree(ROOT,build,ignore=ignore)
        def blend(script,*opts,project=None,directory=build):
            run(directory,blender,'-b',project or '--factory-startup','--python-exit-code','1','-P',script,*opts)
        def py(*args,directory=build):
            run(directory,sys.executable,*args)
        blend('art/build.py','--','--fast')
        for job in ('push','held','service_motion','motion_stage'):
            blend('art/'+job+'.py')
        py('art/injector_paint.py')
        blend('art/injector_model.py','--','--fast')
        blend('art/push_kits.py')
        blend('art/service_kit.py')
        blend('art/injector_action.py')
        py('art/parts.py')
        py('art/finishes.py')
        py('tools/check_markers.py','--write')
        blend('tools/check_motion.py',project='art/Fieldworks-Pushing.blend')
        if game: py('tools/loot.py',*extra,'--check')
        archives=Path(work)/'archives'
        py('tools/package.py','--out',archives)
        extracted=Path(work)/'verify'
        # Use checks and metadata from the packaged source, and game files
        # exclusively from the runtime archive, so no loose file can mask a gap.
        with zipfile.ZipFile(archives/'Fieldworks-Source.zip') as z:
            z.extractall(extracted,[n for n in z.namelist() if not n.startswith('Fieldworks-source/Fieldworks/')])
        project=extracted/'Fieldworks-source'
        with zipfile.ZipFile(archives/'Fieldworks-Build42.zip') as z:
            z.extractall(project)
        runtime=project/'Fieldworks'
        assert (runtime/'common/Handbook.html').read_bytes()==(project/'docs/Handbook.html').read_bytes()
        # Compare generated assets with the working copy. FBXs have export stamps
        # and are assessed geometrically by the round-trip checks below.
        for authored in (ROOT/'Fieldworks').rglob('*'):
            if not authored.is_file() or authored.suffix in ('.fbx','.bak','.blend1'): continue
            rel=authored.relative_to(ROOT/'Fieldworks')
            result=runtime/rel
            if not matches(authored,result):
                raise ValueError(f'Rebuild mismatch {rel}')
        py('art/held.py','--verify',directory=project)
        py('tools/check.py',*extra,directory=project)
        blend('tools/check_meshes.py',directory=project)
        blend('tools/check_injector_motion.py',directory=project)
        # Fault injection touches only this temporary extraction.
        part=runtime/'42/media/models_X/Static/FW_Roll_BagMower_7.x'
        part.rename(part.with_suffix('.omitted'))
        bad=subprocess.run([sys.executable,'tools/check_wheels.py'],cwd=project,
                           stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        if not bad.returncode or 'Missing FW_Roll_BagMower_7.x' not in bad.stdout:
            raise ValueError('Missing pose did not trigger a precise failure')
        print('PASS deliberately omitted mower pose was rejected by name')
        out.mkdir(parents=True,exist_ok=True)
        for archive in archives.glob('*.zip'):
            shutil.copyfile(archive,out/archive.name)
            print('Verified',out/archive.name)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--blender',default='blender')
    p.add_argument('--game',type=Path)
    p.add_argument('--out',type=Path,default=ROOT/'dist')
    args=p.parse_args()
    verify(args.blender,args.out.resolve(),args.game)
