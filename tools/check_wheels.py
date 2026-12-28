"""Exercise the real timed action against every exported wheel event and mesh."""
import re, json, sys
from xml.etree import ElementTree as ET
import assimp_py as ai
import numpy as np
from lupa.lua51 import LuaRuntime
from check_clips import ROOT, MEDIA, GRIPS, keys, matrix, walk

sys.path.insert(0,str(ROOT/'art'))
from finishes import definitions, bindings

AXLES={'PowerTiller':[('Transport',.595,.118)],'BagMower':[('Front',1.269,.099),('Rear',.815,.120)]}

def travel(kind):
    path=MEDIA/'anims_X/Bob'/f'Bob_FW_Push{kind}.x'
    scene=ai.import_file(str(path),ai.Process_Triangulate)
    anim,=scene.animations
    n=round(30*anim.duration/anim.ticks_per_second)+1
    tracks={t.node_name:t for t in anim.channels}
    world={}
    for node in walk(scene.root_node):
        track=tracks.get(node.name)
        if track:
            local=matrix(keys(track,'position',anim.duration)[1],keys(track,'rotation',anim.duration)[1],n)
            world[node.name]=world.get(node.parent_name,np.eye(4))@local
    z=world['Bip01_Prop1'][:,2,3]
    return (z-z[0])*1.8

def mesh(stem):
    path=MEDIA/'models_X/Static'/(stem+'.x')
    assert path.is_file(),f'Missing {path.name}'
    scene=ai.import_file(str(path),ai.Process_Triangulate|ai.Process_MakeLeftHanded|ai.Process_JoinIdenticalVertices)
    prop,=scene.meshes
    ids=np.asarray(prop.indices).reshape(-1,3)
    assert prop.num_vertices<65536 and np.allclose(scene.root_node.transformation,np.eye(4))
    return tuple(np.asarray(a).reshape(-1,n)[ids].copy()*factor for a,n,factor in (
        (prop.vertices,3,1.8),(prop.normals,3,1),(prop.texcoords[0],2,1)))

def exercise(kind,events):
    lua=LuaRuntime()
    lua.globals().shared=(MEDIA/'lua/shared/?.lua').as_posix()
    lua.globals().kind=kind
    lua.execute("""
    package.path=shared..';'..package.path
    function isClient() return true end
    package.loaded['TimedActions/ISBaseTimedAction']=true
    ISBaseTimedAction={derive=function() return {} end}
    function ISBaseTimedAction.new(self,who) return setmetatable({character=who},{__index=self}) end
    function ISBaseTimedAction.stop(self) end
    function ISBaseTimedAction.perform(self) end
    require 'Fieldworks_Action'
    player={active={}}
    function player:isTimedActionInstant() return false end
    function player:playSound(name)
        if name:find('Stop$') then self.last=name return 9 end
        self.active[name]=true
        return name
    end
    function player:getEmitter() return self end
    function player:stopOrTriggerSound(name) assert(self.active[name]) self.active[name]=nil end
    function player:setMetabolicTarget(v) end
    Metabolics={}
    tool={data={}}
    function tool:getType() return kind end
    function tool:getFullType() return 'Fieldworks.'..kind end
    function tool:getModData() return self.data end
    function tool:setJobType(v) end
    function tool:setJobDelta(v) end
    function start(life)
        tool.data.FWLife=life
        job=ISFieldworksAction:new(player,tool,nil,1,1,'')
        assert(rawget(job,'animEvent'))
        function job:setOverrideHandModelsString(a,b) self.a,self.b=a,b end
        function job:setActionAnim(name) assert(name=='FW_Push'..kind) end
        function job:getJobDelta() return .5 end
        job:start()
        assert(player.active['FW_'..kind..'Start'])
        job:update()
        assert(player.active['FW_'..kind..'Run'])
        local original=job.a
        job:animEvent('unrelated','1')
        for _,v in ipairs({'-1','NaN','1.5','99'}) do job:animEvent('FW_Wheel',v) end
        assert(job.a==original)
    end
    function event(n)
        job:animEvent('FW_Wheel',n)
        return job.a,job.b
    end
    function stop(method)
        job[method](job)
        job:animEvent('FW_Wheel','7')
        assert(not job.a and not job.b and not next(player.active) and player.last=='FW_'..kind..'Stop')
    end
    """)
    for life,suffix,finish in [(1000,'','perform'),(520,'_Scuffed','stop'),(170,'_Rusty','forceCancel')]:
        lua.globals().start(life)
        for _,n in events:
            a,b=lua.globals().event(str(n))
            assert a==(f'FW_Roll_{kind}_{n}' if n else 'FW_Held_'+kind)+suffix,(a,n)
            assert b==f'FW_Drive_{kind}{suffix}'
        lua.globals().stop(finish)

def verify(kind):
    data=ET.parse(MEDIA/'AnimSets/player/actions'/f'FW_Push{kind}.xml')
    events=[(float(e.findtext('m_TimePc')),int(e.findtext('m_ParameterValue')))
            for e in data.findall('m_Events') if e.findtext('m_EventName')=='FW_Wheel']
    exercise(kind,events)
    ts,ids=map(np.array,zip(*events))
    assert np.all(np.diff(ts)>0) and ts[0]>0 and ts[-1]<1
    assert list(ids)==list(range(1,17))+list(range(15,-1,-1)),ids
    travel_m=travel(kind)
    maximum=max(travel_m)
    timeline=np.linspace(0,1,4001)
    actual=np.interp(timeline,np.linspace(0,1,len(travel_m)),travel_m)
    assigned=np.r_[0,ids][np.searchsorted(ts,timeline,side='right')]*maximum/16
    worst=max(abs(actual-assigned))
    assert worst<=maximum/32+.00001,(kind,worst)
    p,n,uv=mesh('FW_Held_'+kind)
    h=GRIPS[kind][2]
    counts=json.loads((ROOT/'art/parts.json').read_text())[kind]['counts']
    for i in range(1,17):
        pose,normal,atlas=mesh(f'FW_Roll_{kind}_{i}')
        np.testing.assert_allclose(atlas,uv,atol=1e-6)
        start=counts['Frame']
        np.testing.assert_allclose(pose[:start],p[:start],atol=1e-6)
        for tag,forward,r in AXLES[kind]:
            end=start+counts[tag]
            a=-maximum*i/16/r
            c,s=np.cos(a),np.sin(a)
            rot=np.array([[1,0,0],[0,c,-s],[0,s,c]])
            pivot=np.array([0,forward,r-h])
            np.testing.assert_allclose(pose[start:end],(p[start:end]-pivot)@rot.T+pivot,atol=2e-6)
            np.testing.assert_allclose(normal[start:end],n[start:end]@rot.T,atol=.0012)
            start=end
        assert start==len(p)
    print(f'PASS {kind} / 32 wheel events, 3 finishes, {len(AXLES[kind])} axles, worst sampling error {1000*worst:.2f} mm')

def check_all():
    from PIL import Image
    assert (MEDIA/'scripts/Fieldworks_Finishes.txt').read_text()==definitions()
    for model,kind,roll in bindings():
        assert (MEDIA/'models_X/Static'/f'{model}.x').is_file(),f'Missing {model}.x'
        for finish in ('Scuffed','Rusty'):
            with Image.open(MEDIA/'textures/WorldItems'/f'FW_{kind}_{finish}.png') as tex:
                assert tex.size==(256,512)
                tex.verify()
    for kind in AXLES: verify(kind)

if __name__=='__main__': check_all()
