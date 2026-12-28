"""Draw the seven 32px maintenance icons from simple original silhouette art."""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
TEXTURES = ROOT / "Fieldworks/42/media/textures"
SIZE = 5
INK, STEEL, WHITE, DARK = "#18232A", "#A8BBB9", "#ECF1DF", "#526570"
RUST, WEAR, BRASS, ORANGE = "#92543B", "#D78B58", "#EDB744", "#E35C2B"
TEAL, SHADE, CANVAS = "#296C61", "#13463F", "#C9AB76"


def draw(kind):
    img = Image.new("RGBA", (32*SIZE,32*SIZE))
    pen = ImageDraw.Draw(img)

    def points(coords):
        return tuple(round(n*SIZE) for n in coords)

    def line(coords, fill, width=1):
        pen.line(points(coords),fill=fill,width=round(width*SIZE),joint="curve")

    def poly(coords, fill, stroke=INK):
        pen.polygon(points(coords),fill=fill,outline=stroke,width=SIZE)

    def ring(x,y,r,c,stroke=INK):
        pen.ellipse(points((x-r,y-r,x+r,y+r)),fill=c,outline=stroke,width=SIZE)

    if "Blade" in kind:
        worn = kind == "BluntBlade"
        body, edge = (RUST,WEAR) if worn else (STEEL,WHITE)
        poly([1,24,8,16,13,13,20,6,24,2,30,7,24,15,17,19,13,24,7,30],body)
        line([7,28,12,22,16,18,22,14,28,7],DARK,1.5)
        line([3,24,9,17,14,14],edge,1.7)
        line([29,6,23,13,18,16],edge,1.4)
        for x,y in [(7,21),(21,7)]:
            line([x,y,x+3.8,y+3.4],WEAR if worn else ORANGE,2)
        ring(16,16,4,DARK)
        ring(16,16,2.4,INK,edge)
        if worn:
            for x,y in [(7,22),(22,11),(18,12),(10,23),(26,8)]:
                ring(x,y,1.1,INK,RUST)
    elif "Tines" in kind:
        worn = kind == "WornTines"
        body, edge = (RUST,WEAR) if worn else (STEEL,WHITE)
        poly([1,13,27,8,30,13,4,19],DARK)
        for x,y in [(6,17),(14,15),(22,13)]:
            line([x,y,x+2,y-8,x+6,y-10],INK,5)
            line([x,y,x+2,y-8,x+6,y-10],body,2.4)
            line([x,y,x+4,y+7,x+3,y+11,x-1,y+12],INK,6)
            line([x,y,x+4,y+7,x+3,y+11,x-1,y+12],body,3.2)
            line([x+4,y+10,x-1,y+12],edge,1.35)
            ring(x,y,3.5,TEAL if not worn else RUST)
            ring(x,y,1.45,BRASS,BRASS)
    elif "Catcher" in kind:
        heavy = kind == "CanvasCatcher"
        body = CANVAS if heavy else "#D0DDD5"
        shade = "#8E724E" if heavy else "#778A88"
        poly([2,9,10,4,28,7,30,23,21,29,4,26],body)
        poly([2,9,10,4,28,7,20,12],WHITE)
        poly([20,12,28,7,30,23,21,29],shade)
        line([2,10,20,13,21,29],INK,2.2)
        line([3,11,4,25,20,28],shade,1)
        line([14,6,14,3,20,4,20,7],INK,2)
        line([7,17,15,18],TEAL,3.6)
        line([8,17,12,17.5],BRASS,1)
        if heavy:
            line([6,25,6,10,13,6],INK,2)
            line([16,27,15,12,23,7],INK,2)
            line([23,18,27,15],BRASS,2.6)
    else:
        poly([2,12,8,7,29,10,30,24,24,29,2,26],TEAL)
        poly([2,12,8,6,29,9,23,15],ORANGE)
        poly([23,15,29,9,30,24,24,29],SHADE)
        line([2,16,23,19,30,14],INK,1.7)
        line([12,9,12,4,20,5,20,10],INK,2.7)
        line([11,19,14,19],BRASS,3)
        line([6,23,18,25],WHITE,1.75)
        ring(18,25,2.75,STEEL)
        line([18,25,21,23],TEAL,1.7)
    return img.resize((32,32),Image.Resampling.LANCZOS)


if __name__ == "__main__":
    TEXTURES.mkdir(exist_ok=True,parents=True)
    for kind in ("MowerBlade","BluntBlade","TillerTines","WornTines","LightCatcher","CanvasCatcher","ServiceKit"):
        icon=draw(kind)
        assert icon.getextrema()[3]==(0,255)
        icon.save(TEXTURES/f"Item_FW_{kind}.png")
