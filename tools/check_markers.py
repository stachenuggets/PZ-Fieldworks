"""Build the 64px cursor glyphs and audit their appearance and menu strings."""
import argparse
import json
from pathlib import Path
import re

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
MEDIA = ROOT / "Fieldworks" / "42" / "media"
SHARED = MEDIA / "lua" / "shared"
GLYPHS = {"Ready": "#236647", "Skip": "#e6bc53", "Stop": "#9f3626"}
INK, CREAM = "#121d1d", "#fffdec"


def icon(name):
    # Build at four times normal size. Distinct outlines also survive grayscale.
    image = Image.new("RGBA", (256, 256))
    draw = ImageDraw.Draw(image)

    def shape(inset, color):
        a, b = inset * 4, (64 - inset) * 4 - 1
        if name == "Ready":
            draw.ellipse((a, a, b, b), fill=color)
        elif name == "Skip":
            draw.rounded_rectangle((a, a + 26, b, b - 26), radius=29, fill=color)
        else:
            d = int((b - a) * .286)
            draw.polygon([(a, a+d), (a+d, a), (b-d, a), (b, a+d),
                          (b, b-d), (b-d, b), (a+d, b), (a, b-d)], fill=color)

    shape(1, INK)
    shape(4, CREAM)
    shape(6, GLYPHS[name])

    def stroke(points, color=CREAM):
        draw.line(points, fill=color, width=31, joint="curve")
        for x, y in points:
            draw.ellipse((x-15, y-15, x+15, y+15), fill=color)

    if name == "Ready":
        stroke([(68, 129), (109, 168), (185, 85)])
    elif name == "Skip":
        stroke([(73, 128), (183, 128)], INK)
    else:
        stroke([(85, 85), (171, 171)])
        stroke([(85, 171), (171, 85)])
    return image.resize((64, 64), Image.Resampling.LANCZOS)


def font(size, bold=False):
    for path in (Path("C:/Windows/Fonts") / ("segoeuib.ttf" if bold else "segoeui.ttf"),
                 Path("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")):
        try:
            return ImageFont.truetype(str(path), size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def proof(icons):
    page = Image.new("RGB", (1056, 608), "#14231e")
    draw = ImageDraw.Draw(page)
    def text(x, y, label, size=18, color="#e2ece1", bold=False):
        draw.text((x, y), label, font=font(size, bold), fill=color, anchor="lm")

    text(42, 44, "FIELDWORKS    /    ROW PREVIEW", 15, "#aad7a8", True)
    text(40, 90, "Reading the field", 38, CREAM, True)
    entries = [("Ready", "Work here"), ("Skip", "Leave a gap"), ("Stop", "Blocked")]
    for i, (name, explanation) in enumerate(entries):
        x = 42 + i * 332
        page.paste(icons[name], (x, 146), icons[name])
        text(x + 82, 165, name, 23, CREAM, True)
        text(x + 82, 195, explanation, 17, "#add1bf")
    for col, size in enumerate((16, 24, 30)):
        text(322 + 239 * col, 268, f"{size} px", 16, "#aad7a8", True)
    # Approximate red/green loss for legibility checks, not a clinical simulation.
    filters = [("Standard", None), ("Grayscale", "gray"),
               ("Red reduced", (.15,.85,0,0, .12,.88,0,0, 0,.12,.88,0)),
               ("Green reduced", (.63,.37,0,0, .7,.3,0,0, 0,.3,.7,0))]
    for row, (label, matrix) in enumerate(filters):
        y = 319 + row * 66
        draw.rounded_rectangle((38,y-28,1018,y+28), 8, fill="#283a30" if row % 2 else "#203229")
        text(60,y,label)
        for col, size in enumerate((16, 24, 30)):
            for i, src in enumerate(icons.values()):
                sample = src.resize((size,size), Image.Resampling.LANCZOS)
                rgb = sample.convert("RGB")
                if matrix == "gray":
                    rgb = ImageOps.grayscale(rgb).convert("RGB")
                elif matrix:
                    rgb = rgb.convert("RGB", matrix)
                page.paste(rgb, (342 + col * 239 + (i-1) * 54 - size//2, y-size//2), sample)
                # Check the glyph against its fill away from the white outline.
                area = ImageOps.grayscale(rgb).crop((size//4,size//4,3*size//4,3*size//4))
                low,high = area.getextrema()
                assert high-low > 85, (label, size, i, low, high)
    text(42, 570, "Screen sizes shown at 1:1  /  Reduced channels approximate limited color vision.", 15, "#add1bf")
    return page


def check_labels():
    def load(lang):
        return json.loads((SHARED / "Translate" / lang / "IG_UI.json").read_text(encoding="utf-8"))
    en, es = load("EN"), load("ES")
    assert en.keys() == es.keys()
    assert any(not text.isascii() for text in es.values())
    for k, v in en.items():
        tokens = sorted(re.findall("%[123]",v))
        assert v and es[k] and sorted(re.findall("%[123]",es[k])) == tokens, k
        for lang in (en,es):
            expanded = lang[k].replace("%1", "Calabaza de invierno").replace("%2","8").replace("%3","3")
            assert not re.search("%[0-9]",expanded) and len(expanded)<130, k
    for name in ("Fieldworks_Targets.lua", "Fieldworks_Core.lua"):
        lua = (SHARED / name).read_text(encoding="utf-8")
        for reason in re.findall(r'return (?:nil, ?|false, ?)?"([A-Z]\w+)"',lua):
            assert "IGUI_Fieldworks_Reason_" + reason in en, (name,reason)
    for path in (MEDIA / "lua" / "client").glob("Fieldworks_*.lua"):
        for key in re.findall(r'F\.text\("(\w+)"',path.read_text(encoding="utf-8")):
            assert "IGUI_Fieldworks_" + key in en, (path,key)
    return len(en)


def native_client(game):
    """Read three native classes into a standalone mock VM. No game or engine."""
    from lupa.lua51 import LuaRuntime
    lua = LuaRuntime()
    lua.globals().native = (Path(game).resolve() / "media" / "lua").as_posix()
    lua.globals().project = ROOT.as_posix()
    lua.execute("""
        package.path=project..'/Fieldworks/42/media/lua/shared/?.lua;'..
            project..'/Fieldworks/42/media/lua/client/?.lua;'..
            native..'/shared/?.lua;'..native..'/server/?.lua;'..package.path
        package.loaded["TimedActions/ISInventoryTransferUtil"]=true
        Events=setmetatable({}, {__index=function() return {Add=function() end} end})
        require "ISBaseObject"
        require "TimedActions/ISBaseTimedAction"
        require "BuildingObjects/ISBuildingObject"
        assert(DoTileBuilding and ISBaseTimedAction and ISBuildingObject)
        dofile(project.."/tests/client.lua")
    """)
    print("Passed native Lua cursor press, drag, release and two-click paths in the mock VM.")


def main(write=False):
    icons = {}
    for name in GLYPHS:
        expected = icon(name)
        path = MEDIA / "ui" / f"FW_{name}.png"
        if write:
            path.parent.mkdir(exist_ok=True)
            expected.save(path)
        actual = Image.open(path)
        assert actual.mode == "RGBA" and actual.size == expected.size and actual.tobytes()==expected.tobytes(), name
        icons[name] = actual
    preview = proof(icons)
    if write:
        preview.save(ROOT / "docs" / "Fieldworks-Markers.png")
    print(f"Three cursor symbols passed 36 visual checks and {check_labels()} EN/ES label pairs.")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--write",action="store_true",help="Regenerate runtime icons and the visual reference")
    ap.add_argument("--game", type=Path, help="Optional local ProjectZomboid folder for the stock Lua cursor check")
    args=ap.parse_args()
    main(args.write)
    if args.game:
        native_client(args.game)
