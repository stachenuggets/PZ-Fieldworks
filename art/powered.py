"""Two walk-behind machines for Fieldworks. Dimensions in metres, front toward -Y."""

from math import cos, sin, pi, sqrt

from fwgeom import box, mesh, pipe, rod, text

ORANGE = "#D65E29"
RED = "#AF4125"
TEAL = "#226D60"
SHADE = "#184C44"
CREAM = "#E3D7AF"
RUBBER = "#242829"
TREAD = "#323635"
IRON = "#485454"
STEEL = "#AAB1A6"
BRASS = "#D49A42"
BLACK = "#151B1B"
SIDES = (-1, 1)
TAU = 2 * pi


def _loft(name, rows, color):
    """Connect closed profile rings. The first and last profiles get caps."""
    n = len(rows[0])
    verts = [v for row in rows for v in row]
    faces = [tuple(range(n)), tuple(range(len(verts) - n, len(verts)))]
    for r in range(len(rows) - 1):
        for i in range(n):
            a = r*n + i
            b = r*n + (i+1) % n
            faces.append((a, b, b+n, a+n))
    return mesh(name, verts, faces, color)


def _stack(name, xy, levels, color):
    return _loft(name, [[(x*k, y*k, z) for x, y in xy] for z, k in levels], color)


def _tire(x, y, radius, width, side, accent, count=16):
    """Chamfered rubber carcass, individual lugs and pressed two-tone rim."""
    center = radius
    rows = []
    tread = radius * .95
    for shift, rad in ((-.5,.83),(-.34,.95),(.34,.95),(.5,.83)):
        rows.append([(x+side*shift*width, y+radius*rad*sin(i*TAU/count),
                      center+radius*rad*cos(i*TAU/count)) for i in range(count)])
    _loft("Tire | sidewall", rows, RUBBER)
    for i in range(count):
        a = TAU*i/count
        box("Tire | lug", (x,y+tread*sin(a),center+tread*cos(a)),
            (width*.89,TAU*radius/count*.64,radius*.100), TREAD,
            rot=(-a,0,side*.14))

    def layer(name, start, stop, rad, color, steps=count):
        rod(name, (x+side*start*width,y,center), (x+side*stop*width,y,center),
            radius*rad, color, steps)

    layer("Tire | hub back", -.56, -.48, .43, IRON, 10)
    layer("Tire | bead", .476, .53, .666, BLACK)
    layer("Tire | pressed rim", .51, .56, .59, CREAM)
    layer("Tire | dish", .55, .58, .43, "#BCAF89")
    layer("Tire | cap", .575, .64, .276, accent, 12)
    layer("Tire | spindle", .62, .69, .129, STEEL, 6)
    # A radial paint witness on the pressed rim makes wheel travel readable.
    # The inner tip sits on the recessed dish and the outer tip on the bead.
    for start,stop,depth,paint in ((.308,.426,.581,ORANGE),
                                   (.426,.584,.561,ORANGE),
                                   (.584,.670,.531,CREAM)):
        box("Tire | timing stripe", (x+side*width*depth, y, center+radius*(start+stop)/2),
            (.0024,.012,radius*(stop-start)),paint)
    if count>=16:
        for i in range(5):
            a = TAU*i/5
            cy,cz=y+radius*.353*cos(a),center+radius*.353*sin(a)
            rod("Tire | vent",(x+side*width*.575,cy,cz),(x+side*width*.60,cy,cz),
                radius*.047,IRON,6)


def _blade(x, side, theta, rank):
    """One forged C-shaped tine, kicking out alternately in the two directions."""
    rows=[]
    for rad,angle,w,shift in (
        (.033,-.27,.015,0),(.077,-.19,.017,0),(.115,-.05,.020,.003),
        (.143,.17,.021,.009),(.158,.38,.019,.021),(.160,.52,.018,.047),
        (.160,.62,.012,.061)):
        a=angle+theta
        cy=-.083+rad*sin(a)
        cz=.168-rad*cos(a)
        # Blend the long flat bar into an outboard, nearly horizontal cutting edge.
        t=min(1,shift/.032)
        row=[]
        for f,g in ((1,1),(1,-1),(-1,-1),(-1,1)):
            # Mirror the section as well as the bend so neither tine twists
            # inside out where the forged tip turns sideways.
            dx=-side*.004*cos(t*pi/2)*g
            dr=.004*sin(t*pi/2)*g
            row.append((x+side*shift+dx,cy+f*w*cos(a)+dr*sin(a),cz+f*w*sin(a)-dr*cos(a)))
        rows.append(row)
    _loft("Rotor | twisted blade",rows, "#636C64" if rank%2 else IRON)
    # A bright, exposed working edge appears where the blade wears against soil.
    a=rows[-2][0]
    b=rows[-1][0]
    rod("Rotor | honed edge",a,b,.0029,STEEL,5)


def _rotors():
    rod("Rotor | driveshaft",(-.336,-.083,.168),(.336,-.083,.168),.023,IRON,12)
    for side in SIDES:
        for i,offset in enumerate((.126,.261)):
            x=side*offset
            rod("Rotor | carrier",(x-.015,-.083,.168),(x+.015,-.083,.168),.054,RUBBER,12)
            for j in range(4):
                theta=j*pi/2 + (.10 if i else -.44) + .20*side
                _blade(x,side if j%2 else -side,theta,j)
                cy=-.083+.041*sin(theta-.22)
                cz=.168-.041*cos(theta-.22)
                rod("Rotor | blade bolt",(x+side*.013,cy,cz),(x+side*.020,cy,cz),
                    .007,STEEL,6)
        rod("Rotor | end washer",(side*.320,-.083,.168),(side*.335,-.083,.168),.033,STEEL,10)
        rod("Rotor | hex retainer",(side*.332,-.083,.168),(side*.349,-.083,.168),.018,BRASS,6)


def _tiller_controls():
    for side in SIDES:
        def p(x,y,z):
            return (x*side,y,z)
        pipe("Steering | frame", [p(.066,.074,.315),p(.083,.269,.530),
             p(.122,.533,.784),p(.173,.652,.883),p(.288,.723,.941),
             p(.288,.897,.972)], .015,TEAL,10)
        rod("Steering | black grip",p(.288,.790,.950),p(.288,.928,.977),.023,RUBBER,12)
        rod("Steering | flange",p(.288,.785,.949),p(.288,.803,.952),.026,IRON,10)
        rod("Steering | lever hinge",p(.260,.770,.951),p(.315,.770,.951),.014,STEEL,8)
        pipe("Steering | pressure lever", [p(.296,.766,.952),p(.309,.807,.997),
             p(.309,.913,1.020)],.0075,ORANGE if side==1 else IRON,8)
        pipe("Steering | Bowden cable",[p(.287,.770,.949),p(.288,.700,.872),
             p(.194,.568,.786),p(.137,.501,.738),p(.130,.345,.534),
             p(.188,.208,.429),p(.148,.087,.464)],.004,BLACK,6)
        rod("Steering | lower brace",p(.132,.106,.408),p(.090,.330,.582),.011,STEEL)
        rod("Steering | pivot",p(.038,.247,.504),p(.109,.247,.504),.023,IRON)
        rod("Steering | locator",p(.099,.247,.504),p(.122,.247,.504),.012,BRASS,6)
    rod("Steering | spreader",(-.150,.589,.832),(.150,.589,.832),.013,IRON)
    box("Steering | quadrant",(0,.568,.829),(.236,.111,.027),TEAL,.008,rot=(.69,0,0))
    box("Steering | gate",(.066,.569,.850),(.076,.067,.014),IRON,.003,rot=(.69,0,0))
    rod("Steering | shift",(0.072,.566,.855),(.078,.580,.938),.006,STEEL)
    rod("Steering | shift grip",(.078,.580,.922),(.078,.584,.956),.017,ORANGE)


def PowerTiller():
    """Front-tine garden cultivator with horizontal-shaft motor and split controls."""
    _rotors()
    # Central chain case, handle brackets, depth stake and rear transport wheels.
    rod("Chain case | hub",(-.048,-.083,.168),(.048,-.083,.168),.067,SHADE,14)
    box("Chain case | casting",(0,-.044,.266),(.089,.126,.233),TEAL,.014,rot=(-.355,0,0))
    box("Chain case | spine",(0,.183,.311),(.117,.370,.069),SHADE,.009)
    box("Depth shoe | peg",(0,.329,.195),(.033,.037,.347),IRON,.004,rot=(.15,0,0))
    box("Depth shoe | foot",(0,.363,.025),(.041,.091,.018),STEEL,.004)
    rod("Transport | axle",(-.194,.264,.118),(.194,.264,.118),.018,IRON,10)
    for side in SIDES:
        x=side*.117
        rod("Transport | fork",(x,.265,.118),(side*.058,.226,.315),.016,TEAL,8)
        _tire(side*.166,.264,.118,.059,side,TEAL,14)
    # The forward lip is cut high, to expose the working faces of the tines.
    guard=[(-.306,.112),(-.355,.075),(-.355,-.194),(-.311,-.243),
           (.311,-.243),(.355,-.194),(.355,.075),(.306,.112)]
    _stack("Guard | formed top",guard,[(.344,1),(.365,1),(.377,.956)],TEAL)
    box("Guard | nose",(0,-.238,.334),(.630,.013,.045),TEAL,.004)
    box("Guard | ivory band",(0,-.245,.336),(.584,.002,.018),CREAM)
    for side in SIDES:
        box("Guard | brass slash",(side*.238,-.247,.336),(.053,.002,.018),BRASS)
        box("Guard | cheek",(side*.347,-.055,.331),(.016,.258,.047),TEAL,.004)
        box("Guard | trailing rubber",(side*.193,.111,.291),(.237,.013,.143),RUBBER,.005,rot=(.19,0,0))
        for y in (-.195,.07):
            rod("Guard | tie down",(side*.302,y,.370),(side*.302,y,.385),.011,STEEL,6)
        box("Guard | pressed rib",(side*.264,-.060,.376),(.016,.232,.014),SHADE,.006)
    box("Guard | maker plate",(0,-.249,.338),(.149,.006,.051),SHADE,.003)
    text("Guard | monogram","FW",(0,-.253,.338),.039,CREAM)
    # Crankcase with an exposed air-cooled cylinder and a spark plug wire.
    box("Engine | mounting pan",(0,-.012,.384),(.393,.275,.031),IRON,.006)
    box("Engine | block",(0,-.018,.462),(.289,.227,.141),RUBBER,.014)
    for i in range(6):
        box("Engine | cooling fin",(-.063,-.105,.446+.018*i),(.168,.122,.009),STEEL)
    box("Engine | head",(-.063,-.104,.551),(.169,.133,.027),IRON,.006)
    rod("Engine | plug",(-.058,-.156,.517),(-.058,-.199,.517),.010,CREAM)
    pipe("Engine | ignition",[(-.058,-.195,.517),(-.058,-.212,.54),
         (.005,-.217,.558),(.073,-.168,.542),(.087,-.141,.500)],.006,BLACK)
    # Side-mounted flywheel and recoil starter, strongly legible at thumbnail size.
    for x1,x2,r,c in ((.106,.184,.120,TEAL),(.179,.192,.106,CREAM),
                       (.188,.196,.093,IRON),(.195,.201,.079,BLACK),
                       (.197,.207,.034,CREAM),(.204,.215,.023,BRASS)):
        rod("Starter | radial casing",(x1,-.028,.512),(x2,-.028,.512),r,c,22)
    for i in range(12):
        a=i*TAU/12
        box("Starter | recoil grille",(.203,-.028+.057*sin(a),.512+.057*cos(a)),
            (.009,.008,.042),IRON,rot=(-a,0,0))
    box("Engine | air cleaner",(.060,-.157,.468),(.106,.059,.084),SHADE,.010)
    for k in range(3):
        box("Engine | intake",(.060,-.188,.451+k*.015),(.078,.005,.007),BLACK)
    box("Engine | fuel tank",(-.018,.020,.622),(.230,.202,.094),CREAM,.018)
    box("Engine | tank rim",(-.018,.020,.606),(.236,.209,.010),"#BFB598",.005)
    rod("Engine | fuel neck",(-.061,.015,.660),(-.061,.015,.679),.035,STEEL,14)
    rod("Engine | cap",(-.061,.015,.673),(-.061,.015,.693),.043,RUBBER,12)
    box("Engine | caution label",(.044,.021,.670),(.065,.110,.003),BRASS)
    box("Engine | label stripe",(.044,.046,.672),(.053,.009,.002),BLACK)
    box("Exhaust | shield",(-.194,.003,.509),(.075,.174,.135),IRON,.011)
    for k in range(4):
        box("Exhaust | vent",(-.194,-.085,.470+k*.023),(.050,.004,.009),BLACK)
    rod("Exhaust | tailpipe",(-.215,.050,.565),(-.250,.050,.595),.017,IRON)
    _tiller_controls()


def _collector():
    """Hinged discharge hood and ribbed fabric catcher, wide at the flap."""
    chute=[]
    for y,half,z0,z1 in ((.131,.142,.091,.174),(.254,.161,.115,.305),(.327,.174,.135,.385)):
        chute.append([(-half,y,z0),(half,y,z0),(half,y,z1),(-half,y,z1)])
    _loft("Collector | discharge chute",chute,RUBBER)
    # An eight-edge sack with bulging side walls and an upturned back.
    canvas="#79765A"
    seam="#4A4B3D"
    cloth=[]
    for y,w,lo,hi,b in ((.310,.191,.119,.380,.000),(.345,.196,.112,.385,.009),
                        (.570,.190,.107,.363,.018),(.738,.173,.128,.357,.010),
                        (.777,.166,.149,.351,.000)):
        cloth.append([(-w+.017,y,lo),(w-.017,y,lo),(w,y,lo+.017),
                      (w+b,y,(lo+hi)*.5),(w,y,hi-.011),(w-.011,y,hi),
                      (-w+.011,y,hi),(-w,y,hi-.011),(-w-b,y,(lo+hi)*.5),
                      (-w,y,lo+.017)])
    _loft("Collector | canvas sack",cloth,canvas)
    for side in SIDES:
        def p(x,y,z):
            return (side*x,y,z)
        pipe("Collector | bottom piping",[p(.191,.311,.136),p(.196,.345,.129),
              p(.190,.570,.124),p(.173,.738,.145),p(.166,.777,.166)],.007,seam,6)
        pipe("Collector | top piping",[p(.191,.311,.369),p(.196,.345,.374),
              p(.190,.570,.352),p(.173,.738,.346),p(.166,.777,.340)],.006,BLACK,6)
        for k in (1,2,3):
            pipe("Collector | side rib",[cloth[k][i if side==1 else 11-i] for i in (2,3,4)],.006,seam,6)
        # Contrasting two-track webbing over the top, continuing down the rear.
        for x,w,c in ((.117,.039,seam),(.128,.008,CREAM)):
            for i in range(4):
                a,b=cloth[i][5],cloth[i+1][5]
                rise=b[2]-a[2]
                run=b[1]-a[1]
                box("Collector | webbing",p(x,(a[1]+b[1])/2,(a[2]+b[2])/2+(.003 if c==seam else .005)),
                    (w,sqrt(rise**2+run**2)+.001,.003),c,rot=(rise/run,0,0))
            box("Collector | rear strap",p(x,.778 if c==seam else .780,.251),(w,.004,.203),c)
    box("Collector | rear latch",(0,.780,.326),(.335,.014,.034),IRON,.005)
    box("Collector | molded lid",(0,.322,.386),(.410,.118,.040),RUBBER,.013,rot=(.17,0,0))
    for x in (-.135,.135):
        rod("Collector | hinge",(x-.036,.285,.365),(x+.036,.285,.365),.019,STEEL)
    pipe("Collector | carry handle",[(-.079,.471,.367),(-.071,.466,.415),
        (.071,.466,.415),(.079,.471,.367)],.011,BLACK,8)
    box("Collector | patch",(0,.628,.362),(.119,.089,.005),"#A79B74",rot=(-.039,0,0))
    box("Collector | patch mark",(0,.613,.366),(.091,.013,.002),TEAL,rot=(-.039,0,0))
    box("Collector | patch tick",(0,.640,.365),(.091,.005,.002),RED,rot=(-.039,0,0))


def _mower_handle():
    for side in SIDES:
        def p(x,y,z):
            return (x*side,y,z)
        # Bolted rear support flares beyond the bag. The bail follows the handgrip.
        pipe("Handle | lower rail",[p(.202,.195,.164),p(.228,.306,.298),
            p(.232,.564,.523),p(.236,.651,.601)],.014,STEEL,10)
        pipe("Handle | upper rail",[p(.235,.618,.571),p(.220,.940,.853),
            p(.216,1.008,.911),p(.180,1.036,.929)],.015,IRON,10)
        rod("Handle | rail clamp",p(.207,.634,.586),p(.262,.634,.586),.024,RUBBER)
        rod("Handle | clamp pin",p(.255,.634,.586),p(.271,.634,.586),.011,STEEL,6)
        rod("Handle | release",p(.216,.954,.872),p(.238,1.026,.967),.0065,ORANGE)
        rod("Handle | bail bend",p(.238,1.026,.967),p(.221,1.040,.972),.0065,ORANGE)
    rod("Handle | crossbar",(-.197,1.036,.929),(.197,1.036,.929),.017,STEEL,12)
    rod("Handle | foam",(-.185,1.036,.929),(.185,1.036,.929),.022,RUBBER,12)
    rod("Handle | safety bail",(-.221,1.040,.972),(.221,1.040,.972),.0065,ORANGE)
    pipe("Handle | throttle cable",[(.223,.855,.801),(.266,.800,.706),
         (.258,.610,.547),(.262,.430,.424),(.256,.272,.290),
         (.225,.100,.222),(.130,.000,.222)],.0045,BLACK,6)
    box("Handle | throttle housing",(.217,.867,.799),(.054,.083,.047),RUBBER,.006,rot=(.692,0,0))
    rod("Handle | throttle knob",(.209,.865,.809),(.209,.856,.858),.013,ORANGE,8)
    # Start cord with a T pull and hook, offset from the collector opening.
    rod("Handle | hook",(-.229,.639,.590),(-.188,.637,.611),.005,STEEL)
    rod("Handle | cord guide",(-.037,.051,.367),(-.054,.106,.390),.010,RUBBER,8)
    rod("Handle | cord",(-.054,.106,.390),(-.188,.637,.611),.0027,CREAM,6)
    rod("Handle | pull neck",(-.188,.632,.607),(-.182,.680,.649),.010,BLACK)
    rod("Handle | T pull",(-.236,.680,.649),(-.128,.680,.649),.013,RUBBER)


def _mower_motor():
    """Cast vertical-shaft engine with finned block and round louvered starter."""
    rod("Engine | base",(0,-.039,.161),(0,-.039,.217),.154,IRON,20)
    box("Engine | sump",(0,-.045,.235),(.254,.248,.098),BLACK,.014)
    for i in range(5):
        box("Engine | heat fins",(0,-.073,.219+i*.013),(.275,.222,.006),IRON)
    box("Engine | front cylinder",(-.012,-.194,.232),(.139,.069,.071),IRON,.007)
    for i in range(4):
        box("Engine | head fins",(-.012,-.203,.209+i*.014),(.145,.072,.006),STEEL)
    rod("Engine | plug",(.015,-.233,.244),(.015,-.272,.244),.011,CREAM)
    pipe("Engine | spark wire",[(.015,-.265,.244),(.05,-.281,.232),
        (.099,-.248,.248),(.102,-.178,.273)],.006,BLACK)
    # Gas tank, knurled black cap, air filter, vented heat shield and muffler.
    box("Engine | tank",(-.108,.004,.301),(.110,.260,.099),CREAM,.014)
    rod("Engine | cap boss",(-.126,.071,.345),(-.126,.071,.358),.029,IRON,12)
    rod("Engine | filler cap",(-.126,.071,.354),(-.126,.071,.379),.037,RUBBER,12)
    box("Engine | air box",(.142,.045,.272),(.080,.143,.105),IRON,.011)
    box("Engine | filter face",(.183,.045,.280),(.012,.130,.081),RUBBER,.005)
    for k in range(4):
        box("Engine | filter louver",(.190,.045,.259+.013*k),(.006,.102,.006),IRON)
    box("Engine | exhaust",(.143,-.137,.237),(.090,.135,.094),BLACK,.010)
    box("Engine | heat shield",(.193,-.137,.243),(.014,.145,.108),STEEL,.005)
    for k in range(6):
        box("Engine | exhaust vent",(.201,-.191+.021*k,.247),(.003,.010,.062),RUBBER,rot=(.30,0,0))
    # The enamel cowling has a broad ivory flash and a dark radial fan grille.
    box("Engine | cowling",(.013,-.046,.312),(.256,.279,.090),RED,.019)
    box("Engine | front flash",(.013,-.186,.311),(.213,.004,.038),CREAM)
    box("Engine | flash inset",(.072,-.189,.311),(.073,.003,.024),RED)
    text("Engine | brand","FW",(-.031,-.189,.311),.032,SHADE)
    for base,top,r,c,n in ((.347,.369,.114,RED,24),(.365,.376,.103,IRON,24),
                           (.374,.381,.091,BLACK,24),(.379,.391,.060,RUBBER,20),
                           (.389,.395,.048,CREAM,20),(.393,.396,.040,TEAL,20)):
        rod("Engine | pull starter",(.006,-.037,base),(.006,-.037,top),r,c,n)
    for i in range(18):
        a=TAU*i/18
        box("Engine | fan rib",(.006+.076*cos(a),-.037+.076*sin(a),.382),
            (.038,.007,.007),IRON,rot=(0,0,a+.17))
    badge=text("Engine | horsepower","4.5",(.006,-.037,.397),.036,CREAM,(0,0,1))
    badge.rotation_mode="XYZ"
    badge.rotation_euler=(0,0,0)


def _mower_blade():
    """Double-ended lift blade. The two wings turn under the deck about +Z."""
    y,z = -.024,.030
    # The upper sleeve is fixed. Everything below it turns with the blade.
    rod("Deck | spindle sleeve",(0,y,.039),(0,y,.046),.025,BLACK,16)
    rod("Mower rotor | shaft",(0,y,.021),(0,y,.039),.012,STEEL,12)
    rod("Mower rotor | upper seat",(0,y,.033),(0,y,.038),.029,IRON,16)
    # Each station gives radius, trailing edge, leading edge and lift.
    stations = ((0,-.025,.025,.000),(.042,-.025,.025,.000),
                (.081,-.017,.018,.000),(.127,-.020,.019,.001),
                (.163,-.026,.021,.004),(.208,-.029,.023,.006),
                (.218,-.023,.020,.005))
    for s in SIDES:
        rows = []
        for radius,back,front,lift in stations:
            profile = ((back,-.001+lift), (back+.004,.003+lift),
                       (back+.015,.003), (front-.007,.003),
                       (front-.007,-.003), (back+.014,-.003))
            rows.append([(s*radius, y+s*across, z+height) for across,height in profile])
        _loft("Mower rotor | lift wing",rows,IRON)
        # The exposed, ground bevel runs just proud of the dark steel body.
        bevel = []
        for radius,_,front,_ in stations:
            bevel.append([(s*radius,y+s*across,z+height) for across,height in (
                (front-.007,.003),(front,-.0015),
                (front,-.0025),(front-.007,-.003))])
        _loft("Mower rotor | ground bevel",bevel,"#D1DBD3")
        # Both faces carry matching tip paint for upper and underside views.
        for h in (-.0031,.0031):
            for r,w,c in ((.183,.018,ORANGE),(.197,.005,CREAM)):
                box("Mower rotor | tip paint", (s*r,y+s*.0008,z+h), (w,.027,.0004),c)
        rod("Mower rotor | pin",(s*.043,y,.026),(s*.043,y,.034),.006,STEEL,8)
    rod("Mower rotor | pressure plate",(0,y,.021),(0,y,.027),.031,STEEL,18)
    rod("Mower rotor | lock washer",(0,y,.019),(0,y,.021),.018,RUBBER,12)
    rod("Mower rotor | drive bolt",(0,y,.012),(0,y,.019),.015,BRASS,6)


def BagMower():
    """Four-wheel rotary mower with removable canvas collector and tubular bail."""
    # Leave recesses for the complete sweep of all four tires and lugs.
    deck=[(-.203,.286),(-.235,.244),(-.232,.083),(-.282,.022),
          (-.286,-.046),(-.234,-.116),(-.236,-.269),(-.203,-.317),
          (-.161,-.343),(.161,-.343),(.203,-.317),(.236,-.269),
          (.234,-.116),(.286,-.046),(.282,.022),(.232,.083),(.235,.244),(.203,.286)]
    _stack("Deck | rolled lip",deck,[(.043,1),(.062,1.012),(.072,1)],RUBBER)
    _stack("Deck | formed shell",deck,[(.066,1),(.123,1),(.149,.951)],ORANGE)
    rod("Deck | crown",(0,-.024,.146),(0,-.024,.163),.218,ORANGE,24)
    rod("Deck | shoulder",(0,-.024,.162),(0,-.024,.172),.192,RED,24)
    box("Deck | fascia",(0,-.344,.095),(.316,.006,.038),SHADE,.002)
    for side in SIDES:
        box("Deck | bumper stripe",(side*.100,-.348,.095),(.110,.003,.012),CREAM)
        box("Deck | side rib",(side*.197,-.209,.147),(.022,.150,.021),RED,.007)
        box("Deck | safety label",(side*.227,-.009,.150),(.045,.104,.004),BRASS)
        for k in range(3):
            box("Deck | label bar",(side*.227,-.040+.020*k,.153),(.033,.009,.002),RUBBER)
        box("Handle | mount",(side*.204,.197,.179),(.044,.094,.117),RED,.008,rot=(-.305,0,0))
        rod("Handle | hinge stud",(side*.218,.208,.191),(side*.236,.208,.191),.016,STEEL,6)
    text("Deck | width","21",(0,-.348,.095),.030,CREAM)
    for y,r,w in ((-.233,.099,.056),(.221,.120,.063)):
        rod("Wheels | axle",(-.293,y,r),(.293,y,r),.016,IRON)
        for side in SIDES:
            _tire(side*.274,y,r,w,side,ORANGE)
    _mower_blade()
    _collector()
    _mower_motor()
    _mower_handle()
