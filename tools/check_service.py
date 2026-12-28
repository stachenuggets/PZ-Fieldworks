"""Decode the actual service-action meshes and clips. Uses no Blender scene or game."""
import re
from xml.etree import ElementTree as ET
import numpy as np
import assimp_py as ai
from check_clips import MEDIA, check, matrix, verify_skin, walk

PARTS = {
    'EmptyBag':(('Mower','Catcher'),'BagMower',52),
    'SetSprinkler':(('Reel','Stake'),'SprayLine',55)
}
METRES=1.8


def mesh(name,tex):
    stem='FW_Service_'+name
    path=MEDIA/'models_X/Static'/(stem+'.x')
    script=(MEDIA/'scripts/Fieldworks_ServiceModels.txt').read_text()
    spec=re.search(r'model\s+'+stem+r'\s*\{([^}]*)\}',script)[1]
    check('Static/'+stem+',' in spec and 'texture = WorldItems/FW_'+tex+',' in spec
          and 'scale = 1.0,' in spec,stem+' registration')
    check((MEDIA/f'textures/WorldItems/FW_{tex}.png').exists(),stem+' texture')
    flags=(ai.Process_Triangulate | ai.Process_ValidateDataStructure |
           ai.Process_MakeLeftHanded | ai.Process_JoinIdenticalVertices)
    scene=ai.import_file(str(path),flags)
    item,=scene.meshes
    xyz=np.array(item.vertices).reshape(-1,3)*METRES
    tri=np.asarray(item.indices).reshape(-1,3)
    check(0<len(tri)<12000 and len(xyz)<65536 and np.isfinite(xyz).all(),stem+' geometry')
    check(np.allclose(scene.root_node.transformation,np.eye(4)),stem+' parent transform')
    uvs=np.asarray(item.texcoords[0]).reshape(-1,2)
    check(len(uvs)==len(xyz) and (uvs>0).all() and (uvs<1).all(),stem+' UV range')
    a,b,c=xyz[tri].transpose(1,0,2)
    normals=np.asarray(item.normals).reshape(-1,3)
    dots=(np.cross(b-a,c-a)[:,None,:]*normals[tri]).sum(axis=-1)
    check((dots<0).all(),stem+' winding or degenerate geometry')
    return xyz


def decoded(action,count,left):
    stem='Bob_FW_'+action
    path=MEDIA/'anims_X/Bob'/(stem+'.x')
    flags=ai.Process_Triangulate | ai.Process_ValidateDataStructure
    if left:
        flags |= ai.Process_MakeLeftHanded | ai.Process_JoinIdenticalVertices
    scene=ai.import_file(str(path),flags)
    anim,=scene.animations
    check(anim.name==stem,stem+' animation name')
    check(anim.ticks_per_second==4800 and anim.duration==160*(count-1),stem+' duration')
    nodes={node.name:node for node in walk(scene.root_node)}
    verify_skin(scene,nodes)
    tracks={track.node_name:track for track in anim.channels}
    check(anim.num_channels==len(tracks)==45 and tracks.keys()<=nodes.keys(),stem+' pose')
    result={}
    for name,node in nodes.items():
        if name not in tracks: continue
        track=tracks[name]
        def read(kind,width):
            times=np.asarray(getattr(track,kind+'_key_times'))
            vals=np.asarray(getattr(track,kind+'_key_values')).reshape(-1,width)
            check(len(times) in (2,count) and len(vals)==len(times),name+' key count')
            check(np.allclose(times,np.linspace(0,anim.duration,len(times))),name+' key grid')
            check(np.isfinite(vals).all(),name+' numeric keys')
            return vals
        rot,trans=read('rotation',4),read('position',3)
        check(np.allclose(read('scaling',3),1),name+' scale')
        check(np.allclose(np.linalg.norm(rot,axis=1),1,atol=.00001),name+' quaternion')
        check((np.abs((rot[1:]*rot[:-1]).sum(axis=1))>.975).all(),name+' discontinuity')
        if left:
            rot=rot*[-1,-1,1,1]
            trans=trans*[1,1,-1]
        local=matrix(trans,rot,count)
        result[name]=result.get(node.parent_name,np.eye(4))@local
    check(np.allclose(result['Translation_Data'][:,:3,3],0),'unintended travel')
    # Undo Dummy01 and the importer reflection so all world coordinates
    # below are in metres (lateral, forward, vertical).
    out={}
    basis=np.diag([1,1,-1,1])
    inv=np.linalg.inv(result['Dummy01'])
    for key,value in result.items():
        world=basis@inv@value@basis
        world[:,:3,3]*=METRES
        out[key.removeprefix('Bip01_')]=world
    return out


def contacts(action,data,parts):
    a,b=data['Prop1'],data['Prop2']
    check(np.allclose(a,a[0],atol=.0001),'machine drift')
    check(abs(parts[0][:,2].min())<.0001,'machine is not grounded')
    def position(part,offset=(0,0,0)):
        return part[:,:3,3]+part[:,:3,:3]@np.asarray(offset)
    for side in ('L','R'):
        toe=position(data[side+'_Toe0'])
        check(np.allclose(toe,toe[0],atol=.0001) and np.abs(toe[:,2]).max()<.0001,'foot slide')
        check((position(data[side+'_Calf'])[:,2]>.070).all(),'knee under soil')
    def grip(side,target,start=0):
        actual=position(data[side+'_Hand'],(.102,0,0))
        errors=np.linalg.norm((actual-target)[start:],axis=1)
        check(errors.max()<.0002,side+' palm contact')
    if action=='EmptyBag':
        for side,x in [('L',.279),('R',-.279)]:
            grip(side,position(b,(x,0,0)))
            lo=parts[1]-[x,0,0]
            check(np.linalg.norm(lo,axis=1).min()<.066,'carry handle geometry')
        check(np.allclose(b[0],b[-1],atol=.0001),'catcher not reattached')
        check(np.allclose(position(b)[0]-position(a)[0],[0,-.466,.415],atol=.0001),'mount offset')
        for key in data:
            check(np.allclose(data[key][0],data[key][-1],atol=.0001),key+' bag return')
        height=position(b)[:,2]
        check(height.max()>.87 and np.all(height>.41),'catcher lift')
        check((b[:,2,1]<-.95).sum()>=5,'opening never faces ground')
        check(height[np.argmin(b[:,2,1])]>.80,'transfer before lift')
        low=(b[:,:3,:3]@parts[1].T)[:,2,:]+height[:,None]
        check(low.min()>.07,'catcher penetrates floor')
    else:
        grip('R',position(a,(.096,-.122,.537)),20)
        grip('L',position(b,(.518,0,.171)),20)
        check(np.allclose(position(b),position(b)[0],atol=.0001),'hose swivel separated')
        check(np.allclose(position(b)-position(a),[.25,.325,.092],atol=.0001),'hose anchor')
        reel=parts[0]+position(a)[0]
        check(np.linalg.norm(parts[0]-[.096,-.122,.537],axis=1).min()<.042,'reel grip missing')
        check(np.linalg.norm(reel-position(b)[0],axis=1).min()<.02,'reel swivel missing')
        check(np.linalg.norm(parts[1],axis=1).min()<.02,'hose leader missing')
        # Leave clearance around a 79 mm knee cap and the left-hand nozzle.
        for center in position(data['R_Calf']):
            check(np.linalg.norm(reel-center,axis=1).min()>.085,'knee touches reel')
        post=parts[1][parts[1][:,0]>.486]
        gap=(b[:,:3,:3]@post.T)[:,0,:]+position(b)[:,0,None]-reel[:,0].max()
        check(gap.min()>.015,'stake catches reel')
        check(np.linalg.norm(parts[1]-[.518,0,.171],axis=1).min()<.033,'stake grip missing')
        check(np.linalg.norm(parts[1]-[.518,0,-.123],axis=1).min()<.010,'stake point missing')
        knee=position(data['R_Calf'])[23:]
        check(np.allclose(knee,knee[0],atol=.001) and abs(knee[0,2]-.076)<.001,'planted knee drifts')
        tip=position(b,(.518,0,-.123))
        check(tip[0,2]>.38 and np.ptp(position(b,(.518,0,.171))[:,0])>.32,'stake not deployed')
        check(-.035<tip[-1,2]<-.025 and np.allclose(b[-1,:3,:3],np.eye(3),atol=.0001),'stake depth')
        check(np.allclose(b[-4:],b[-1],atol=.0001),'stake not held upright')


def verify(action):
    names,texture,count=PARTS[action]
    xml=ET.parse(MEDIA/'AnimSets/player/actions'/('FW_'+action+'.xml'))
    check(xml.findtext('m_Name')=='FW_'+action and xml.findtext('m_AnimName')=='Bob_FW_'+action,
          action+' XML clip')
    check(xml.findtext('m_Looped')=='false' and xml.findtext('m_SpeedScale')=='1.0',action+' playback')
    check(xml.findtext('m_Conditions/m_Name')=='PerformingAction' and
          xml.findtext('m_Conditions/m_Value')=='FW_'+action,action+' binding')
    parts=[mesh(name,texture) for name in names]
    for left in (False,True):
        data=decoded(action,count,left)
        contacts(action,data,parts)
    print(f'PASS {action}  {count} poses, both hand contacts, independent prop motion and end pose')


if __name__=='__main__':
    for action in PARTS: verify(action)
