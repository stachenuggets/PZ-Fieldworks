"""Author the two non-looping service actions and their detachable implements.

    blender -b --factory-startup --python-exit-code 1 -P art/service_motion.py

Coordinates are metres in +Y forward (opposite Blender model Y). The Catcher
rides both hands. The stake's hose pivots at a brass swivel on the fixed reel.
Uses only the original Fieldworks geometry and a generic character interface.
"""
import math
from pathlib import Path
import sys
import tempfile
import uuid

import bpy
from mathutils import Vector as V, Matrix as M

ART = Path(__file__).resolve().parent
MEDIA = ART.parent / 'Fieldworks/42/media'
sys.path.insert(0, str(ART))
import fwgeom as geo
import powered
import manual
import push
from push import X, Y, Z, I, cols, frame, solve, rx, rz
from held import sequence, xyz

ACTIONS = {
    'EmptyBag': ('Mower', 'Catcher', 51, 'BagMower'),
    'SetSprinkler': ('Reel', 'Stake', 54, 'SprayLine'),
}
CLIPS = MEDIA / 'anims_X/Bob'
MODELS = MEDIA / 'models_X/Static'
NODES = MEDIA / 'AnimSets/player/actions'
MOWER = V((0,1.001,0))
BAG_CENTER = V((0,.466,.415))
REEL = V((-.498,.302,0))
FEED = V((-.248,.627,.092))
GUIDE = V((.518,0,.171))
VEC = 1.8


def ease(t,a,b):
    u=min(1,max(0,(t-a)/(b-a)))
    return u*u*(3-2*u)


def movements(kind,t):
    """Return the pelvis, torso, feet, hand targets, and rigid part frames."""
    if kind=='EmptyBag':
        # Free the bag, clear the hood, then tilt the rim toward the ground.
        lift=ease(t,.105,.455)-ease(t,.666,.96)
        tip=ease(t,.326,.558)-ease(t,.6,.806)
        tip += .036*math.sin((t-.5)*math.pi*19)*ease(t,.47,.54)*(1-ease(t,.61,.68))
        undock=ease(t,.068,.20)-ease(t,.836,.983)
        load=ease(t,.082,.47)-ease(t,.638,.958)
        hip=V((.018*tip,-.127+.126*load,.521+.260*load))
        lean=1.03-.570*load+.06*tip
        head=.87-.505*load+.084*tip
        angle=rz(-.145*tip)@rx(-1.557*tip)
        grip=MOWER+V((.064*tip,-.466-.052*undock+.122*lift,.415+.447*lift+.021*tip))
        props=[(MOWER,I),(grip,angle)]
        contact=[grip+angle@X*.279,grip-angle@X*.279]
        legs=[(s,V((s*.295,.123,0)),.064*(1-load),None) for s in (1,-1)]
    else:
        drop=ease(t,.018,.416)
        pull=ease(t,.352,.867)
        press=ease(t,.830,.935)
        angle=M.Rotation(-.84*(1-pull)-.088*(1-press),3,'Y')
        props=[(REEL,I),(FEED,angle)]
        brace=REEL+V((.096,-.122,.537))
        stake=FEED+angle@GUIDE
        hip=V((-.038+.078*pull,-.037+.101*drop,.776))
        lean=.419+.247*drop+.412*pull+.088*press
        head=.491+.203*drop+.22*pull
        # Right palm steadies the reel. Left hand sweeps the hose out and
        # presses on the copper grip just below the impact nozzle.
        lstart=V((.142,.376,.844))
        rstart=V((-.202,.315,.808))
        contact=[lstart.lerp(stake,ease(t,.007,.344)),rstart.lerp(brace,ease(t,.019,.359))]
        # Leave the forward knee just outside the deployed stake.
        toe=V((-.121,-.314,0))
        rest_ankle=toe-rz(.092)@rx(-1.436)@V((0,.11952,-.11772))
        contact_z=.076
        delta_y=math.sqrt(.37224**2-.022**2-(rest_ankle.z-contact_z)**2)
        down=V((rest_ankle.x-.022,rest_ankle.y+delta_y,contact_z))
        delta=hip+rx(-.18*lean)@V((-.099,-.0054,0))-down
        bottom=contact_z+math.sqrt(.4275**2-delta.x**2-delta.y**2)
        hip.z=hip.z*(1-drop)+(bottom+.0054*math.sin(-.18*lean))*drop
        legs=[(1,V((.419,.319,0)),0,None),(-1,toe,.40+1.036*drop,down)]
    return hip,lean,head,legs,contact,props


def pose(kind,t):
    p=push.Pose()
    def bone(name,parent,pt,axes):
        p.bone(name,parent,pt/VEC,axes)
        return pt
    hip,lean,look,legs,grips,props=movements(kind,t)
    bone("Dummy01",None,V(),rx(-math.pi/2))
    hip_axes=rx(-.18*lean)
    spine_axes=rx(-.78*lean)
    chest_axes=rx(-lean)
    neck_axes=rx(-look)
    bone("Bip01","Dummy01",hip,hip_axes@cols(Y,Z,X))
    p.loc['Bip01']=p.world['Bip01'].copy()
    bone('Pelvis','Bip01',hip,hip_axes@cols(Z,X,Y))
    spine=bone('Spine','Pelvis',hip+hip_axes@Z*.0936,spine_axes@cols(Z,X,Y))
    chest=bone('Spine1','Spine',spine+spine_axes@Z*.1917,chest_axes@cols(Z,X,Y))
    neck=bone('Neck','Spine1',chest+chest_axes@V((0,.0072,.2358)),neck_axes@cols(Z,X,Y))
    head=bone('Head','Neck',neck+neck_axes@Z*.0612,neck_axes@cols(Z,X,Y))
    bone('HeadNub','Head',head+neck_axes@Z*.306,neck_axes@cols(Z,X,Y))
    for n,(pos,orient) in enumerate(props,1):
        bone('Prop'+str(n),'Bip01',pos,orient)

    for sign,toe,heel,mode in legs:
        side='L_' if sign>0 else 'R_'
        def link(part,parent,pos,axes):
            return bone(side+part,parent if parent in ('Spine','Neck') else side+parent,pos,axes)
        root=hip+hip_axes@V((sign*.099,-.0054,0))
        feet=rz(-sign*.092)@rx(-heel)
        ankle=toe-feet@V((0,.11952,-.11772))
        pole=V((sign*(.51 if kind=='EmptyBag' else .76),1,0))
        if mode is not None:
            # Tuck the descending knee inward past the reel's axle.
            pole.x=-.54
            pole=pole.lerp((mode-root).normalized(),ease(t,.028,.416))
        knee=solve(root,ankle,pole,.4275,.37224)
        link('Thigh','Spine',root,frame(knee-root,-X))
        link('Calf','Thigh',knee,frame(ankle-knee,-X))
        link('Foot','Calf',ankle,feet@cols(-Z,-X,Y))
        link('Toe0','Foot',toe,feet@cols(Y,-X,Z))
        link('Toe0Nub','Toe0',toe+feet@Y*.0144,feet@cols(Y,-X,Z))

        anchor=neck+chest_axes@V((sign*.027,0,-.045))
        clav=(chest_axes@V((sign,.175,-.248))).normalized()
        shoulder=anchor+clav*.1566
        link('Clavicle','Neck',anchor,frame(clav,sign*Z))
        target=grips[0 if sign==1 else 1]
        reach=(target-shoulder).normalized()
        wrist=target-reach*.102
        if (wrist-shoulder).length>.49355:
            raise ValueError(f'{kind} {t:.3f} {side} unreachable {(wrist-shoulder).length:.3f}m wrist')
        elbow=solve(shoulder,wrist,V((sign*.60,-.55,-.91)),.24678,.24678)
        upper,fore=elbow-shoulder,wrist-elbow
        plane=upper.cross(fore).normalized()
        link('UpperArm','Clavicle',shoulder,frame(upper,plane))
        link('Forearm','UpperArm',elbow,frame(fore,plane))
        hand=frame(reach,-sign*X.cross(reach))
        link('Hand','Forearm',wrist,hand)
        for digit,start,direction,length in (
            ('Finger0',wrist+hand@V((.077,-sign*.023,.005)),hand@V((.41,sign*.68,.76)),.043),
            ('Finger1',wrist+hand@V((.122,0,-.007)),hand@V((-.45,0,.91)),.070)):
            basis=frame(direction,hand@Y)
            link(digit,'Hand',start,basis)
            link(digit+'Nub',digit,start+basis@X*length,basis)
    pack_axes=chest_axes@cols(-Y,X,Z)
    base=bone('BackPack','Spine1',chest+chest_axes@V((0,-.171,.088)),pack_axes)
    bone('BackPackNub','BackPack',base+pack_axes@X*.097,pack_axes)
    for label,sign in [('DressFront',1),('DressBack',-1)]:
        axis=rx(.24*sign)@cols(-Z,X,-Y)
        start=bone(label,'Pelvis',hip+V((0,.124*sign,-.077)),axis)
        end=bone(label+'02',label,start+axis@X*.326,axis)
        bone(label+'Nub',label+'02',end+axis@X*.297,axis)
    bone('Translation_Data',None,V(),rx(-math.pi/2))
    return p


def tracks(name,steps):
    result=[pose(name,i/steps) for i in range(steps+1)]
    target='Bob_FW_'+name
    # Reuse the project DirectX writer with a private output path. The two
    # service actions have their own names and never replace a push clip.
    out=push.OUT
    try:
        with tempfile.TemporaryDirectory() as tmp:
            push.OUT=Path(tmp)
            push.export(name,result)
            tempname='Bob_FW_Push'+name
            data=(push.OUT/(tempname+'.x')).read_text()
            (CLIPS/(target+'.x')).write_text(data.replace(tempname,target),encoding='ascii',newline='\n')
    finally:
        push.OUT=out
    uid=uuid.uuid5(uuid.NAMESPACE_URL,'fieldworks/action/'+name)
    xml=f'''<?xml version="1.0" encoding="utf-8"?>
<animNode>
    <m_Name>FW_{name}</m_Name>
    <m_AnimName>{target}</m_AnimName>
    <m_Looped>false</m_Looped>
    <m_BlendTime>0.10</m_BlendTime>
    <m_BlendOutTime>0.14</m_BlendOutTime>
    <m_SpeedScale>1.0</m_SpeedScale>
    <m_SyncTrackingEnabled>false</m_SyncTrackingEnabled>
    <m_Conditions x_name="{uid}">
        <m_Name>PerformingAction</m_Name>
        <m_Type>STRING</m_Type>
        <m_Value>FW_{name}</m_Value>
    </m_Conditions>
    <m_SubStateBoneWeights><boneName>Dummy01</boneName></m_SubStateBoneWeights>
    <m_SubStateBoneWeights><boneName>Translation_Data</boneName></m_SubStateBoneWeights>
</animNode>
'''
    (NODES/('FW_'+name+'.xml')).write_text(xml,encoding='ascii',newline='\n')
    return result


def geometry(action):
    """Split the original implements for service without changing dropped models."""
    geo.GROUP=group=bpy.data.collections.new(action+' service')
    bpy.context.scene.collection.children.link(group)
    if action=='EmptyBag':
        powered.BagMower()
    else:
        manual.SprayLine()
    bpy.context.view_layer.update()
    original=list(group.objects)
    colors=[]
    for obj in original:
        if obj.type=='MESH':
            color=obj.active_material['paint']
            if color not in colors: colors.append(color)
    moving=[]
    base=[]
    if action=='EmptyBag':
        pivot=V((0,.197,.179))
        for obj in original:
            title=obj.name.removeprefix('SM_')
            if obj.type!='MESH': continue
            if title.startswith('Collector |') and 'chute' not in title:
                if 'carry handle' not in title: moving.append(obj)
            else:
                if title.startswith('Handle |') and not any(x in title for x in ('cord','pull','hook','hinge','mount','throttle cable')):
                    # Fold the bars over the engine to free the basket.
                    for v in obj.data.vertices:
                        v.co=pivot+rx(1.24)@(v.co-pivot)
                if 'cord' not in title and 'pull neck' not in title and 'T pull' not in title and 'hook' not in title and 'throttle cable' not in title:
                    base.append(obj)
        # A wide lift bar keeps both wrists clear as the bag turns upright.
        geo.rod('Lift bar',(-.335,.466,.415),(.335,.466,.415),.014,powered.STEEL,10)
        for side in (-1,1):
            x=side*.15
            geo.rod('Carry post',(x,.471,.367),(x,.466,.415),.015,powered.IRON,10)
            geo.rod('Grip',(side*.219,.466,.415),(side*.338,.466,.415),.019,powered.BLACK,10)
            geo.rod('End cap',(side*.335,.466,.415),(side*.342,.466,.415),.020,powered.ORANGE,10)
        geo.box('Intake aperture',(0,.308,.249),(.329,.007,.207),powered.BLACK)
        geo.box('Intake lip',(0,.305,.141),(.361,.009,.016),powered.IRON)
        moving.extend(list(group.objects)[len(original):])
        offset=BAG_CENTER
    else:
        # Leave two clipped risers in place. A third is coupled to the hose.
        pickup=False
        for obj in original:
            if obj.type!='MESH': continue
            title=obj.name.removeprefix('SM_').split('.')[0]
            if title=='Spike':
                pickup=sum(v.co.x for v in obj.data.vertices)>0
            elif title=='Manual crank': pickup=False
            if pickup:
                if title=='Cotter clip': continue
                for v in obj.data.vertices:
                    v.co += V((.518-.13,.238,-.148))
                moving.append(obj)
            else:
                if title in ('Manual crank','Crank axle','Crank grip'):
                    for v in obj.data.vertices:
                        v.co=V((v.co.x,-v.co.y,.478-v.co.z))
                base.append(obj)
        green='#367957'
        geo.pipe('Hose feed',[(.126,-.220,.083),(.130,-.296,.083),(.198,-.325,.092),
                  (.25,-.325,.092)],.016,green)
        geo.rod('Brass swivel',(.25,-.301,.092),(.25,-.353,.092),.029,manual.BRASS,12)
        base.extend(list(group.objects)[len(original):])
        fixed_count=len(group.objects)
        start=V((0,0,0))
        # A swaged hose leader and the stake pivot together. This keeps both
        # hose endpoints seated despite the two rigid attachment limit.
        points=[start]
        for k in range(1,14):
            u=k/13
            points.append(V((.470*u,.052*u,-.017*u-.033*math.sin(math.pi*u))))
        points.append(V((.518,.052,-.017)))
        geo.pipe('Hose tail',points,.014,green)
        for point in points[1:-1]:
            geo.ball('Hose bend',point,.014,green)
        geo.rod('Ball valve',(.518,.052,-.017),(.518,.055,-.017),.021,manual.BRASS,10)
        geo.rod('Stake grip',(.518,0,.115),(.518,0,.18),.026,manual.TIRE,10)
        geo.rod('Copper collar',(.518,0,.177),(.518,0,.185),.027,manual.BRASS,12)
        moving.extend(list(group.objects)[fixed_count:])
        offset=V()
    bpy.context.view_layer.update()
    return colors,[(base,V()),(moving,offset)]


def part_file(model,tex,colors,objects,origin):
    """Triangulate just this part and map each face onto its existing atlas."""
    name='FW_Service_'+model
    vertices,indices,normals,uv=[],[],[],[]
    axis=V((-.28,-.45,1)).normalized()
    for obj in objects:
        me=obj.data
        me.update()
        me.calc_loop_triangles()
        swatch=colors.index(obj.active_material['paint'])
        def point(v):return obj.matrix_world@me.vertices[v].co
        shared={}
        for tri in me.loop_triangles:
            poly=me.polygons[tri.polygon_index]
            level=.51+.32*axis.dot(poly.normal)-.065*max(0,1-poly.center.z/.16)
            basis=poly.normal.to_track_quat('Z','Y').inverted()
            coords={i:basis@(point(i)-poly.center) for i in poly.vertices}
            span=max(max(abs(a.x),abs(a.y)) for a in coords.values())
            face=[]
            for i in reversed(list(tri.vertices)):
                token=(i,poly.index)
                if token not in shared:
                    shared[token]=len(vertices)
                    x,y,z=(point(i)-origin)/VEC
                    vertices.append(xyz(x,-y,z))
                    q=coords[i]
                    u=level+.072*q.x/span
                    v=(swatch+.5+.22*q.y/span)/len(colors)
                    uv.append(f'{u:.8f};{1-v:.8f};')
                face.append(str(shared[token]))
            indices.append('3;'+','.join(face)+';')
            x,y,z=tri.normal
            normals.append(xyz(x,-y,z))
    assert 0<len(vertices)<65536
    fulltex='FW_'+tex
    data=('xof 0303txt 0032\n'
          f'Frame {name} {{\n'
          'FrameTransformMatrix { 1.0,0.0,0.0,0.0,0.0,1.0,0.0,0.0,'
          '0.0,0.0,1.0,0.0,0.0,0.0,0.0,1.0;; }\n'
          f'Mesh {name} {{\n'
          +sequence(vertices)+sequence(indices)
          +'MeshNormals {\n'+sequence(normals)
          +sequence([f'3;{i},{i},{i};' for i in range(len(indices))])+'}\n'
          +'MeshMaterialList {\n1;\n'+sequence(['0']*len(indices))
          +'Material Paint {\n1.0;1.0;1.0;1.0;;\n8.0;\n0.0;0.0;0.0;;\n0.0;0.0;0.0;;\n'
          +f'TextureFilename {{ "{fulltex}.png"; }}\n'
          +'}\n}\nMeshTextureCoords {\n'+sequence(uv)+'}\n}\n}\n')
    (MODELS/(name+'.x')).write_text(data,encoding='ascii',newline='\n')
    print(name,len(indices),'triangles')
    return f"""    model {name}
    {{
        mesh = Static/{name},
        texture = WorldItems/{fulltex},
        scale = 1.0,
    }}
"""


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for folder in (CLIPS,MODELS,NODES):folder.mkdir(exist_ok=True,parents=True)
    entries=[]
    for action,(first,second,n,tex) in ACTIONS.items():
        tracks(action,n)
        colors,groups=geometry(action)
        for name,(objects,origin) in zip((first,second),groups):
            entries.append(part_file(name,tex,colors,objects,origin))
    script=MEDIA/'scripts/Fieldworks_ServiceModels.txt'
    script.write_text('module Base\n{\n'+'\n'.join(entries)+'}\n',encoding='ascii',newline='\n')


if __name__=='__main__':build()
