"""Human-powered field tools. Units are metres. The operator stands toward +Y."""
from math import cos, pi, sin, sqrt, tau

from fwgeom import box, rod, ball, pipe, mesh

TEAL = "#226D60"
DARK = "#17473E"
ORANGE = "#D65E29"
ENAMEL = "#E3D7AF"
TIRE = "#242829"
STEEL = "#AAB1A6"
ZINC = "#CBD0C4"
IRON = "#485454"
OXIDE = "#824126"
BRASS = "#D49A42"
ASH = "#C59254"


def _cheek(name, x, thickness, yz, color):
    """Bent-sheet and cast parts with a constant thickness along the axle."""
    n = len(yz)
    verts = [(x + s * thickness/2, y, z) for s in (-1, 1) for y, z in yz]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2*n))]
    for i in range(n):
        j = (i+1) % n
        faces.append((i, j, j+n, i+n))
    return mesh(name, verts, faces, color)


def _rim(name, x, z, width, outer, inner, color, count=32):
    """Hollow wheel section, including the inside and outside walls."""
    verts, faces = [], []
    for i in range(count):
        a = i*tau/count
        for side, r in ((-1, inner), (-1, outer), (1, outer), (1, inner)):
            verts.append((x + side*width/2, r*sin(a), z-r*cos(a)))
        for j in range(4):
            k = (j+1) % 4
            m = (i+1) % count
            faces.append((4*i+j, 4*i+k, 4*m+k, 4*m+j))
    return mesh(name, verts, faces, color)


def _winding(name, z, r, width, strand, turns, phases, steps, sides, color):
    """Continuous helical runs about X, used for both wire and rubber hose.

    A radial vector and its perpendicular to the helix tangent give the
    section at each sample. One mesh holds the parallel runs on a drum.
    """
    verts, faces = [], []
    arc = tau*turns*r
    run = sqrt(width*width + arc*arc)
    for phase in phases:
        start = len(verts)
        for i in range(steps+1):
            u = i/steps
            x = (u-.5)*width
            a = phase + tau*turns*u
            for j in range(sides):
                b = tau*j/sides
                s = strand*sin(b)/run
                radius = r + strand*cos(b)
                verts.append((x - s*arc, radius*sin(a) + s*width*cos(a),
                              z - radius*cos(a) + s*width*sin(a)))
                if i:
                    v = start+i*sides
                    k = (j+1) % sides
                    faces.append((v+j, v+k, v+k-sides, v+j-sides))
        faces.append(tuple(reversed(range(start, start+sides))))
        faces.append(tuple(range(start+steps*sides, start+(steps+1)*sides)))
    return mesh(name, verts, faces, color)


def _grip_bar(y, z, width):
    w = width/2
    rod("Steel handlebar", (-w,y,z), (w,y,z), .014, TEAL)
    for s in (-1, 1):
        rod("Rubber grip", (s*(w-.135),y,z), (s*w,y,z), .021, TIRE)
        rod("Grip collar", (s*(w-.141),y,z), (s*(w-.131),y,z), .022, ORANGE)
        rod("Grip cap", (s*(w-.007),y,z), (s*(w+.003),y,z), .023, IRON)


def BedRoller():
    """A 24-inch open drum, weight tray and a two-rail push handle."""
    z = .172
    # Opposing helices meet at each crossover. The grid is open to the axle.
    phases = [i*tau/20 for i in range(20)]
    for s, color in ((-1, STEEL), (1, ZINC)):
        _winding("Diamond mesh", z, .163+s*.0016, .600, .0032, s*.45,
                 phases, 18, 4, color)
    rod("Through axle", (-.349,0,z), (.349,0,z), .015, IRON)
    for x in (-.297,-.1,.1,.297):
        _rim("Rolled drum edge", x, z, .023, .172, .154, STEEL)
        for k in range(4):
            a = .51+k*pi/2
            rod("Internal spider", (x,0,z), (x,.157*sin(a),z-.157*cos(a)), .0085, IRON, 6)
        rod("Spider boss", (x-.018,0,z), (x+.018,0,z), .026, STEEL)
    for s in (-1,1):
        _cheek("A-frame bearing plate", s*.327, .013,
               [(-.134,.474),(-.134,.4),(-.038,.158),(-.021,.136),
                (.025,.136),(.05,.169),(.127,.392),(.127,.474)], TEAL)
        rod("Bearing", (s*.315,0,z), (s*.349,0,z), .035, DARK, 12)
        rod("Locknut", (s*.348,0,z), (s*.36,0,z), .018, ZINC, 6)
        for y in (-.101,.096):
            rod("Tray bolt", (s*.331,y,.43), (s*.34,y,.43), .011, STEEL, 6)
        rod("Pressed rib", (s*.334,.014,.238), (s*.334,.077,.383), .0055, DARK, 6)
        rod("Handle socket", (s*.22,.121,.447), (s*.207,.235,.511), .027, DARK)
        rod("Handle rail", (s*.21,.21,.498), (s*.108,1.119,1.008), .0185, TEAL)
        rod("Rail stop", (s*.21,.203,.496), (s*.208,.22,.505), .028, STEEL)
    rod("Cross tie", (-.173,.569,.699), (.173,.569,.699), .013, TEAL)
    _grip_bar(1.119,1.008,.566)
    box("Ballast tray", (0,0,.378), (.642,.258,.024), DARK, .004)
    for y in (-.124,.121):
        box("Folded lip", (0,y,.419), (.653,.018,.084), TEAL, .004)
    box("Wear stripe", (0,-.135,.442), (.593,.004,.01), ENAMEL)
    box("Safety patch", (.224,-.136,.416), (.116,.005,.023), ORANGE)
    for s in (-1,1):
        box("Cast ballast", (s*.144,0,.452), (.278,.204,.124),
            "#A8A18C" if s==1 else "#B8B29E", .012)
        box("Rubber retaining strap", (s*.208,0,.516), (.031,.216,.008), TIRE)
        for y in (-.108,.108):
            box("Belt return", (s*.208,y,.479), (.031,.008,.078), TIRE)
        box("Strap buckle", (s*.208,-.043,.523), (.045,.035,.008), IRON)
        box("Buckle tab", (s*.208,-.05,.528), (.025,.006,.005), STEEL)


def RowDibbler():
    """A narrow rolling dibbler with twelve spaced blunt soil punches."""
    z = .248
    _rim("Rolled silver band", 0,z,.074,.202,.187,STEEL,36)
    for s in (-1,1):
        _rim("Turned side flange", s*.036,z,.008,.207,.183,ZINC,36)
    for k in range(12):
        a = k*tau/12
        def point(r):
            return (0, r*sin(a), z-r*cos(a))
        if k%2==0:
            rod("Wheel spoke", point(.012), point(.192), .0155, STEEL, 8)
        rod("Dibble socket", point(.20), point(.211), .019, OXIDE, 8)
        rod("Dibble peg", point(.21), point(.242), .012, BRASS, 8)
        rod("Blunt tip", point(.24), point(.248), .008, IRON, 8)
        for s in (-1,1):
            rod("Index stud", (s*.041,.197*sin(a),z-.197*cos(a)),
                (s*.045,.197*sin(a),z-.197*cos(a)),.005,IRON,6)
    rod("Cast center", (-.059,0,z), (.059,0,z), .044, TEAL, 14)
    rod("Solid spindle", (-.101,0,z), (.101,0,z), .016, IRON)
    for s in (-1,1):
        x = s*.075
        _cheek("Fork lug", x, .017, [(-.026,z-.023),(.021,z-.025),(.095,.284),
                                      (.081,.331),(-.023,z+.025)],TEAL)
        rod("Fork arm", (x,.048,z+.026), (x,.289,.415), .018, TEAL)
        rod("Grease seal", (s*.081,0,z), (s*.093,0,z), .029, ORANGE,12)
        rod("Axle nut", (s*.092,0,z), (s*.103,0,z), .016, ZINC,6)
        # Two scraper fingers leave a channel for the dibble pegs to pass.
        rod("Mud scraper brace", (x,.155,.338), (s*.044,.222,.232), .007, IRON)
        box("Mud scraper", (s*.035,.225,.207), (.026,.011,.058), STEEL, .002, (.25,0,0))
    rod("Fork crown", (-.093,.292,.415), (.093,.292,.415), .023, TEAL)
    rod("Main shaft", (0,.29,.415), (0,1.27,1.092), .0235, TEAL,12)
    rod("Shaft sleeve", (0,.275,.406), (0,.467,.537), .033, DARK)
    rod("Sleeve clamp", (0,.436,.515), (0,.464,.535), .034, STEEL)
    rod("Handle lock", (-.041,.423,.508), (.041,.423,.508), .009, IRON,6)
    rod("Enamel band", (0,.74,.726), (0,.845,.799), .0245, ENAMEL)
    rod("ID band", (0,.738,.725), (0,.763,.742), .025, ORANGE)
    rod("Stem collar", (0,1.207,1.048), (0,1.274,1.094), .031, DARK)
    _grip_bar(1.27,1.092,.426)


def WheelHoe():
    """Rubber guide wheel, twin ash handles and an oscillating stirrup blade."""
    z=.169
    _rim("Ribbed garden tire", 0,z,.051,.164,.122,TIRE)
    _rim("Pressed wheel", 0,z,.056,.127,.105,ORANGE)
    for k in range(28):
        a=k*tau/28
        box("Traction cleat", (0,.164*sin(a),z-.164*cos(a)), (.057,.018,.009), IRON,
            rot=(a,0,0))
    for k in range(5):
        a=.23+k*tau/5
        rod("Stamped spoke", (0,0,z), (0,.118*sin(a),z-.118*cos(a)), .012, ORANGE,8)
    rod("Wheel center", (-.032,0,z), (.032,0,z), .038, ORANGE,12)
    rod("Wheel axle", (-.083,0,z), (.083,0,z), .013, IRON)
    for s in (-1,1):
        x = s*.061
        _cheek("Wheel fork",x,.017,[(-.024,.146),(.024,.139),(.298,.196),
                                    (.294,.246),(-.024,.19)],ORANGE)
        rod("Axle lock", (s*.069,0,z), (s*.086,0,z), .018, STEEL,6)
        for y in (.2,.26):
            rod("Fork pin", (x,y,.207), (s*.079,y,.207), .012, ZINC,6)
        rod("Ash handle", (x,.205,.188), (s*.245,1.26,.946), .023, ASH,10)
        rod("Steel socket", (x,.201,.185), (s*.091,.378,.314), .0275, ORANGE,10)
        rod("Ferrule", (s*.089,.364,.304), (s*.092,.38,.316), .028, IRON,10)
        rod("Bent end", (s*.245,1.26,.946), (s*.255,1.429,.979), .024, ASH)
        rod("Rubber sleeve", (s*.246,1.277,.95), (s*.255,1.444,.983), .027,TIRE)
        rod("Grip collar", (s*.246,1.277,.95), (s*.247,1.291,.953), .028,ORANGE)
        rod("Sweep mount", (x,.275,.221), (s*.157,.317,.151), .016, ORANGE,8)
        # Rocker arms hold the sharpened bar slightly behind the wheel.
        _cheek("Rocker cheek",s*.158,.012,
               [(.281,.157),(.312,.174),(.348,.168),(.452,.014),
                (.445,.005),(.401,.005),(.336,.099)], IRON)
        rod("Pivot bushing", (s*.15,.318,.152), (s*.174,.318,.152), .019, BRASS,10)
        rod("Nyloc", (s*.172,.318,.152), (s*.182,.318,.152), .012, STEEL,6)
    _cheek("Stirrup blade",0,.328,[(.378,0),(.459,.009),(.459,.018),(.383,.009)],STEEL)
    _cheek("Honed cutting edge",0,.329,[(.369,0),(.383,0),(.383,.009)],ZINC)
    rod("Rocker axle", (-.159,.318,.152), (.159,.318,.152), .013, TIRE)
    rod("Handle spreader", (-.159,.769,.593), (.159,.769,.593), .015, ORANGE)
    box("Adjustment bridge", (0,.268,.225), (.175,.079,.044), ORANGE,.004)
    box("Lever stop", (0,.255,.256), (.078,.059,.024), IRON,.003)
    rod("Angle lever", (0,.257,.259), (0,.341,.391), .009, STEEL)
    ball("Lever knob", (0,.342,.393), (.025,.025,.025), TIRE)
    for s in (-1,1):
        rod("Lower brace", (s*.155,.761,.588), (0,.345,.221), .007, DARK)


def SprayLine():
    """Garden hose carrier with brass quick-connects and three clipped risers."""
    z=.239
    green="#367957"
    for s in (-1,1):
        x=s*.23
        pipe("Bent steel skid",[(x,-.214,.012),(x,.181,.012),(x,.214,.045),
             (x,.213,.07),(x,.043,.244),(x,.027,.252),(x,-.017,.252),
             (x,-.056,.221),(x,-.203,.044),(x,-.214,.012)],.012,IRON)
        pipe("Carrier upright",[(x,.01,z),(x,.042,.378),(x,.115,.482),
             (s*.176,.122,.533),(s*.132,.122,.537)],.014,ORANGE)
        for joint in ((x,.042,.378),(x,.115,.482),(s*.176,.122,.533)):
            ball("Tubular elbow",joint,.014,ORANGE)
        ball("Skid bend",(x,.213,.07),.012,IRON)
        rod("Front rubber foot", (x,-.22,.017), (x,-.122,.017), .017,TIRE)
        rod("Rear rubber foot", (x,.124,.017), (x,.194,.017), .017,TIRE)
        _rim("Reel side hoop",s*.165,z,.027,.195,.169,ORANGE,28)
        _rim("Pressed lip",s*.179,z,.007,.195,.188,ENAMEL,28)
        for k in range(5):
            a=k*tau/5+.14
            box("Pressed spoke",(s*.166,.106*sin(a),z-.106*cos(a)),
                (.022,.046,.15),ORANGE,rot=(a,0,0))
        rod("Hub", (s*.144,0,z), (s*.202,0,z), .059, ORANGE,14)
        rod("Bearing cover", (s*.2,0,z), (s*.244,0,z), .042, IRON,12)
    rod("Reel axle",(-.267,0,z),(.262,0,z),.021,BRASS)
    rod("Hose pack",(-.15,0,z),(.15,0,z),.131,DARK,26)
    _winding("Continuous garden hose",z,.137,.265,.01165,12,[0],12*26,8,green)
    rod("Carry rail",(-.16,.122,.537),(.16,.122,.537),.014,ORANGE)
    rod("Padded handle",(-.127,.122,.537),(.127,.122,.537),.024,TIRE)
    rod("Rack",(-.25,-.211,.082),(.25,-.211,.082),.014,IRON)
    rod("Upper rack",(-.23,-.219,.274),(.23,-.219,.274),.013,IRON)
    for s in (-1,1):
        rod("Rack support",(s*.23,-.211,.027),(s*.23,-.219,.283),.012,IRON)
    for x in (-.13,0,.13):
        rod("Spike",(x,-.238,.025),(x,-.238,.108),.006,IRON,6)
        rod("Standpipe",(x,-.238,.104),(x,-.238,.341),.012,STEEL,8)
        for h in (.089,.273):
            box("Cotter clip",(x,-.235,h),(.044,.053,.021),TIRE,.002)
        rod("Inlet",(x,-.238,.131),(x,-.284,.131),.014,BRASS,8)
        rod("Pipe coupling",(x,-.266,.131),(x,-.291,.131),.021,BRASS,6)
        rod("Inlet bore",(x,-.289,.131),(x,-.293,.131),.012,DARK,8)
        rod("Rotary joint",(x,-.238,.313),(x,-.238,.355),.024,BRASS,8)
        rod("Cap",(x,-.238,.345),(x,-.238,.362),.022,OXIDE,8)
        rod("Impact nozzle",(x-.039,-.238,.345),(x+.045,-.238,.382),.011,BRASS,8)
        rod("Spray tip",(x+.035,-.238,.378),(x+.053,-.238,.386),.014,ENAMEL,8)
    rod("Manual crank",(.263,0,z),(.263,.086,z-.06),.013,STEEL)
    rod("Crank axle",(.258,.086,z-.06),(.35,.086,z-.06),.008,IRON)
    rod("Crank grip",(.276,.086,z-.06),(.355,.086,z-.06),.019,TIRE)
    rod("Supply socket",(-.268,0,z),(-.31,0,z),.023,BRASS,8)
    pipe("Supply leader",[(-.31,0,z),(-.355,0,z),(-.39,-.022,.204),
         (-.392,-.056,.103),(-.372,-.083,.045),(-.314,-.136,.026),
         (-.309,-.221,.026)],.013,green)
    rod("Supply ferrule",(-.309,-.21,.026),(-.309,-.252,.026),.018,IRON)
    rod("Supply coupler",(-.309,-.247,.026),(-.309,-.286,.026),.025,BRASS,8)
    rod("Washer",(-.309,-.284,.026),(-.309,-.289,.026),.017,TIRE)
