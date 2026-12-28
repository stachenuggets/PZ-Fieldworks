"""Author five looping joint animations using Blender's vector/rotation math.

The skeleton interface is Z-up before the Dummy01 conversion, +X to the
operator's left, +Y forward. Coordinates are normalized to 1.80 metres.
No character meshes, reference animations or game data are build inputs.
"""
from pathlib import Path
from collections import namedtuple
from math import sin, cos, pi, sqrt
import json, sys
from mathutils import Matrix, Vector as V

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'art'))
from mechanics import AXLES, rotation
OUT = ROOT / "Fieldworks/42/media/anims_X/Bob"
GRIPS = json.loads((ROOT/"art/handles.json").read_text())
Drive = namedtuple("Drive","steps reach travel lean crouch stagger lift load")
# One stroke per cycle. More weight on the roller, less on the sighting pass.
DRIVES = {
    "PowerTiller": Drive(36, .407, .247, .347, .032, .086, .251, .49),
    "BagMower":    Drive(28, .426, .279, .309, .024, .077, .201, .53),
    "BedRoller":   Drive(40, .389, .291, .389, .038, .095, .310, .61),
    "RowDibbler":  Drive(26, .403, .245, .235, .022, .069, .179, .48),
    "WheelHoe":    Drive(24, .359, .323, .374, .033, .083, .148, .38),
}
X,Y,Z = V((1,0,0)),V((0,1,0)),V((0,0,1))
I = Matrix.Identity(3)
TICKS = 4800
FPS = 30
METRES = 1.80


def rx(angle): return Matrix.Rotation(angle,3,'X')
def rz(angle): return Matrix.Rotation(angle,3,'Z')
def cols(*vectors): return Matrix(vectors).transposed()
def frame(x,y):
    """Right handed basis from a bone's longitudinal and transverse axes."""
    x=x.normalized()
    z=x.cross(y).normalized()
    return cols(x,z.cross(x),z)


def solve(a,b,pole,u,v):
    # Analytic two-link chain with a soft anatomical pole direction.
    ab=b-a
    length=ab.length
    if not abs(u-v)<length<u+v:
        raise ValueError(f"Unreachable target {length:.5f}, chain {u+v:.5f}")
    n=ab.normalized()
    d=(length*length+u*u-v*v)/(2*length)
    return a+n*d+(pole-pole.dot(n)*n).normalized()*sqrt(max(0,u*u-d*d))


def profile(t,c):
    # Half-cosine acceleration from the rear stop, easing into the return.
    phase=t/c.load if t<c.load else (1-t)/(1-c.load)
    return .5-.5*cos(pi*phase)


class Pose:
    def __init__(self):
        self.parent={}
        self.world={}
        self.loc={}
        self.points={}
    def bone(self,name,parent,point,orient):
        def full(n):
            if not n or n in ('Dummy01','Translation_Data','Bip01'): return n
            return 'Bip01_'+n
        key,par=full(name),full(parent)
        self.parent[key]=par
        w=orient.to_4x4()
        w.translation=point
        self.world[key]=w
        self.loc[key]=self.world[par].inverted()@w if par else w.copy()
        self.points[name]=tuple(point)
        return point


def generate(kind,t,carry=None):
    """One pose. A carry stance keeps the hips upright for the game's own legs."""
    c=DRIVES[kind]
    lateral,_,height=GRIPS[kind]
    side_rail=kind in ("PowerTiller","WheelHoe")
    if t>=1: t=0
    p=Pose()
    bone=p.bone
    beat=2*pi*t
    if carry: c=c._replace(reach=carry.reach,travel=0,stagger=0,lift=0)
    push=profile(t,c)
    load=profile((t+.065)%1,c)
    lag=profile((t-.055)%1,c)
    bounce=sin(beat)**2
    chatter=.004*sin(beat*5) if kind=="PowerTiller" else 0
    tick=.006*sin(beat*3)**2 if kind=="RowDibbler" else 0
    press=.012*sin(beat)**2 if kind=="BedRoller" else 0
    rake=.009*sin(beat) if kind=="WheelHoe" else 0
    if carry: chatter=tick=press=rake=0
    bone("Dummy01",None,V(),rx(-pi/2))
    # The root axis convention is different from the child pelvis.
    incline=c.lean-.07+.172*load+chatter
    yaw=.066*sin(beat-.33)+.016
    z=.496-c.crouch-.012*bounce-press-tick
    centre=V((.010-.021*load,-.043+.084*load+rake,z))
    hip_axes=rz(yaw)@rx(-.06-.061*load)
    if carry:
        yaw=carry.sway*sin(beat)
        centre,hip_axes=V((0,-.012,carry.hip)),I.copy()
    hip=bone('Bip01','Dummy01', centre, hip_axes@cols(Y,Z,X))
    # Dummy01's frame transform acts *after* solving in authoring coordinates.
    p.loc['Bip01']=p.world['Bip01'].copy()
    bone("Pelvis","Bip01",hip,hip_axes@cols(Z,X,Y))
    spine_axes=rz(.43*yaw)@rx(-incline*.78)
    torso_axes=rz(-.48*yaw)@rx(-incline)
    if carry:
        spine_axes=rx(-carry.spine)
        torso_axes=rz(yaw)@rx(-carry.chest-carry.breath*sin(beat))
    spine=bone("Spine","Pelvis",hip+hip_axes@Z*.052,spine_axes@cols(Z,X,Y))
    chest=bone("Spine1","Spine",spine+spine_axes@Z*.1065,torso_axes@cols(Z,X,Y))
    neck_axes=rz(-.68*yaw)@rx(-.31-.18*lag)
    neck=bone("Neck","Spine1",chest+torso_axes@V((0,.004,.131)),neck_axes@cols(Z,X,Y))
    gaze=.31+.114*lag+(.12 if kind=="RowDibbler" else 0)
    head_axes=rz(-.024*sin(beat))@rx(-gaze)
    head=bone("Head","Neck",neck+neck_axes@Z*.034,head_axes@cols(Z,X,Y))
    bone("HeadNub","Head",head+head_axes@Z*.17,head_axes@cols(Z,X,Y))

    # The primary prop has its own transform. A forward push keeps wheels
    # on the floor instead of inheriting twist or bob from the right wrist.
    handle=V((0,(c.reach+c.travel*push+chatter)/METRES,height/METRES))
    bone("Prop1","Bip01",handle,I)
    # Drive the separate implement directly, leaving the wrists free to flex.
    forward,axle_z,_ = AXLES[kind]
    theta=rotation(kind, c.travel*push+chatter,t)
    drive=rz(theta) if kind=="BagMower" else rx(theta)
    if carry: drive=rx(2*pi*carry.turns*t)
    bone("Prop2","Bip01",handle+V((0,forward,axle_z-height))/METRES,drive)
    for side,sign in (("L",1),("R",-1)):
        def link(part,par,point,axes):
            parent=par if par in ("Spine","Neck") else side+'_'+par
            return bone(side+'_'+part,parent,point,axes)
        # Plant the lead foot. Pivot the rear heel about the ball of the
        # foot as the operator drives forward, without sliding the contact.
        rear=sign==1
        heel=(c.lift*lag if rear else .025*(1-push))
        foot_axes=rz(-sign*.105)@rx(-heel)
        toe=V((sign*.083,.064-sign*c.stagger,0))
        ankle=toe-foot_axes@V((0,.0664,-.0654))
        joint=hip+hip_axes@V((sign*.055,-.003,0))
        knee=solve(joint,ankle,V((sign*.186,1,0)),.2375,.2068)
        thigh_axes=frame(knee-joint,-X)
        calf_axes=frame(ankle-knee,-X)
        link('Thigh','Spine',joint,thigh_axes)
        link('Calf','Thigh',knee,calf_axes)
        link('Foot','Calf',ankle,foot_axes@cols(-Z,-X,Y))
        link('Toe0','Foot',toe,foot_axes@cols(Y,-X,Z))
        link('Toe0Nub','Toe0',toe+foot_axes@Y*.008,foot_axes@cols(Y,-X,Z))

        anchor=neck+torso_axes@V((sign*.015,0,-.025))
        clavdir=(torso_axes@V((sign,.13+.16*push,-.245-.046*sin(beat)))).normalized()
        shoulder=anchor+clavdir*.087
        link('Clavicle','Neck',anchor,frame(clavdir,sign*Z))
        grip=handle+X*(sign*lateral/METRES)
        # Rails are grasped from the outside. Crossbars have both palms down.
        delta=V((sign*.012 if side_rail else sign*.003,-.052,.018 if side_rail else .021))
        wrist=grip+delta
        elbow=solve(shoulder,wrist,V((sign*.38,-.38,-1)),.1371,.1371)
        upper,fore=elbow-shoulder,wrist-elbow
        plane=upper.cross(fore).normalized()
        link('UpperArm','Clavicle',shoulder,frame(upper,plane))
        link('Forearm','UpperArm',elbow,frame(fore,plane))
        hand_axis=(grip-wrist).normalized()
        palm=(-sign*X if side_rail else -Z)
        hand=frame(hand_axis,palm.cross(hand_axis))
        link('Hand','Forearm',wrist,hand)
        # Rounded fist with opposing thumb. Small travel accounts for handle width.
        for digit,base,axis,length in (
            ('Finger0',wrist+hand@V((.043,-sign*.013,.003)),hand@V((.41,sign*.68,.76)),.024),
            ('Finger1',wrist+hand@V((.068,0,-.004)),hand@V((-.45,0,.91)),.039)):
            orient=frame(axis,hand@Y)
            link(digit,'Hand',base,orient)
            link(digit+'Nub',digit,base+orient@X*length,orient)
        p.points[side+'_Grip']=tuple(grip)
    pack_axes=torso_axes@cols(-Y,X,Z)
    pack=bone('BackPack','Spine1',chest+torso_axes@V((0,-.095,.049)),pack_axes)
    bone('BackPackNub','BackPack',pack+pack_axes@X*.054,pack_axes)
    for label,sign in (('DressFront',1),('DressBack',-1)):
        axis=rx(sign*.096-.025*sin(beat))@cols(-Z,X,-Y)
        start=bone(label,'Pelvis',hip+V((0,.069*sign,-.043)),axis)
        end=bone(label+'02',label,start+axis@X*.181,axis)
        bone(label+'Nub',label+'02',end+axis@X*.165,axis)
    bone('Translation_Data',None,V(),rx(-pi/2))
    return p


def values(row):
    return ','.join(f"{v:.8f}" for v in row)


def matrix(m):
    return values([x for line in m.transposed() for x in line])+';;'


def export(kind, poses, clip=None):
    clip=clip or "Bob_FW_Push"+kind
    first=poses[0]
    lines=['xof 0303txt 0032','']
    put=lines.append
    def node(key,depth):
        indent=' '*depth
        put(indent+'Frame '+key+' {')
        put(indent+' FrameTransformMatrix { '+matrix(first.loc[key])+' }')
        for child,par in first.parent.items():
            if par==key: node(child,depth+1)
        put(indent+'}')
    node('Dummy01',0)
    node('Translation_Data',0)
    # Minimal self-authored loader skin. One small triangle per joint supplies
    # the Assimp skin binding without shipping any character geometry.
    bones=list(first.parent)
    put("Frame Body {")
    put(" FrameTransformMatrix { "+matrix(Matrix.Identity(4))+" }")
    put(" Mesh FW_Rig {")
    count=len(bones)
    put(f"  {3*count};")
    bind={}
    for n,key in enumerate(bones):
        m=first.loc[key]
        par=first.parent[key]
        bind[key]=bind[par]@m if par else m
        # Keep all vertices distinct even where the root joints coincide.
        # The importer's vertex weld must not merge the separate weights.
        origin=V((n*.002,0,0))
        for j,delta in enumerate((V(),X*.001,Y*.001)):
            put('  '+values(origin+delta).replace(',',';')+(';;' if n==count-1 and j==2 else ';,'))
    put(f"  {count};")
    for n in range(count):
        put(f"  3;{3*n},{3*n+1},{3*n+2};"+(';' if n==count-1 else ','))
    put(f"  XSkinMeshHeader {{ 1;1;{count}; }}")
    for n,key in enumerate(bones):
        put('  SkinWeights {')
        put(f'   "{key}";')
        put(f"   3;{3*n},{3*n+1},{3*n+2};1.0,1.0,1.0;")
        put("   "+matrix(bind[key].inverted()))
        put("  }")
    put(" }\n}")
    put("AnimTicksPerSecond { 4800; }")
    put("AnimationSet "+clip+" {")
    for key in bones:
        put(' Animation {')
        put('  { '+key+' }')
        rotations, translations=[],[]
        prev=None
        for pose in poses:
            tr=pose.loc[key]
            q=tr.to_quaternion().normalized()
            if prev and q.dot(prev)<0: q.negate()
            prev=q
            rotations.append((q.w,-q.x,-q.y,-q.z))
            translations.append(tuple(tr.translation))
        for tag,code,keys in [('S',1,[(1,1,1)]*len(poses)),('R',0,rotations),('T',2,translations)]:
            fixed=all(max(abs(x-y) for x,y in zip(row,keys[0]))<.000001 for row in keys)
            ids=[0,len(poses)-1] if fixed else range(len(poses))
            put(f'  AnimationKey {tag} {{')
            put(f'   {code};')
            put(f'   {len(ids)};')
            for k in ids:
                put(f'   {k*TICKS//FPS};{len(keys[k])};{values(keys[k])};;'+(';' if k==len(poses)-1 else ','))
            put('  }')
        put(' }')
    put('}')
    (OUT/(clip+'.x')).write_text('\n'.join(lines)+'\n',encoding="ascii")


def build():
    OUT.mkdir(exist_ok=True,parents=True)
    for kind,c in DRIVES.items():
        frames=[generate(kind,n/c.steps) for n in range(c.steps+1)]
        for pose in frames:
            assert all(abs(m.to_3x3().determinant()-1)<.00001 for m in pose.loc.values())
        export(kind,frames)
        print(kind, c.steps, "frames",len(frames[0].loc),"channels",flush=True)


if __name__=='__main__':
    build()
