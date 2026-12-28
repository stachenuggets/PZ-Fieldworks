"""Build the offline player guide from the mod scripts, catalogue and inventory art."""
import argparse
import base64
from html import escape
from pathlib import Path
from PIL import Image

from check_parts import MEDIA, ROOT, TOOLS, recipes, require, translations

DOCS = ROOT / "docs"
MANUAL = DOCS / "Handbook.html"
SHEET = DOCS / "Fieldworks-Equipment.png"
MATERIALS = {
    "EngineParts": "Spare Engine Parts", "GardenFork": "Garden Fork", "MetalPipe": "Iron Pipe", "WaterBottle": "Water Bottle",
    "SheetMetal": "Steel Sheet", "Screws": "Screws", "Wire": "Wire",
    "CircularSawblade": "Circular Sawblade", "Tarp": "Tarp", "GardenHoe": "Garden Hoe",
    "Plank": "Plank", "SmallSheetMetal": "Steel Sheet - Small", "Hinge": "Door Hinge",
    "MetalBar": "Steel Rod", "Nails": "Nails", "RubberHose": "Rubber Hose",
    "ScrapMetal": "Scrap Metal", "DuctTape": "Duct Tape", "Sheet": "Sheet", "Twine": "Twine",
}
# Keep the page order in sync with the two rows in art/catalogue.py.
PAGES = {
    "PowerTiller": (
        "Open a bed", "1.5 L tank · 40 mL per plot",
        "Fill the tank under Service equipment or carry unmixed gasoline. Mark a strip of open dirt.",
        "Leave an aisle alongside the bed. Each successful pass turns one patch of soil into a furrow.",
        "Needs workable soil", "Look for dirt at ground level. Pavement, sand and gravel fail the soil check. "
        "The host decides if you can till above ground.",
        "Tank full but the tiller stops", "Check the tines and frame separately. Fit a fresh tine set "
        "when the edge wears out. Keep the worn set for the workbench."),
    "BagMower": (
        "Save the clippings", "1 L tank · 25 mL per plot",
        "Choose grass you could normally remove by hand. Leave crops, existing furrows and shrubs alone.",
        "Each cut adds two tufts to the bag. Choose Empty grass bag to move them to your inventory, "
        "then use the Wheel Hoe to spread mulch.",
        "The mower stops after eight cuts", "The standard bag holds 16 tufts. Fit a canvas bag for "
        "32 tufts at an extra 0.30 weight. The host can change the base size.",
        "Cannot switch to the light bag", "Empty enough grass for the smaller bag, carry the light bag "
        "in your main inventory and remove its favorite mark. A swap returns the old bag."),
    "ChemicalInjector": (
        "Treat through pipes", "1–8 crops · one setup",
        "Drop one intact Iron Pipe on each tile alongside the crops. Connect tiles edge to edge. "
        "Carry the injector and the treatment in your main inventory. Right-click it and select a tank.",
        "Select the first pipe. Red 1 uses Fertilizer, yellow 2 uses Mildew Spray, blue 3 uses Pest Flies Spray "
        "and green 4 uses Slug Repellent. Aphid Spray can go in any tank. Each treated plant costs one dose.",
        "A pipe does not connect", "Use the item named Iron Pipe. Drop it on the ground outdoors. Walls and "
        "diagonal gaps break the line. The final step from pipe to crop counts toward the reach limit.",
        "The crop was skipped", "Cures need the matching problem. A fertilized or composted crop "
        "cannot receive another fertilizer dose here. Check the carried dose count."),
    "BedRoller": (
        "Prepare the seedbed", "1–5 plots · manual",
        "Run the roller over bare dirt to make furrows slowly, quietly and without fuel. Run it again over empty furrows to prepare the bed.",
        "Follow with the Single-Row Dibbler. A rolled furrow adds one effective Farming level for that "
        "planting, up to level ten. Rolling is optional.",
        "Needs workable soil", "Use bare outdoor dirt or an empty furrow. Move on if a crop "
        "already occupies the square.",
        "Already rolled", "One pass is enough. Plant with the dibbler to use the bonus. Repeating the pass "
        "cannot stack the effect."),
    "RowDibbler": (
        "Set the spacing", "1–5 plots · one seed per planting",
        "Carry loose, suitable seeds. Choose a seed from the tool menu and plant in empty furrows. "
        "Use Row settings to plant every first, second or third square.",
        "For a mixed bed, carry both crops, select Alternate crops and choose the second variety. "
        "Select the first variety in the seed list. Review both seed counts in the preview.",
        "My seed is missing", "Open packets and move the seeds to your main inventory. Use fresh cuttings "
        "and intact, uncooked produce accepted by the crop.",
        "Empty spots between seedlings", "Check Seed spacing before retrying. For a continuous bed, "
        "select Every furrow. Check supplies of both varieties if you chose a mixed row."),
    "WheelHoe": (
        "Control weeds", "1–5 plots · manual",
        "Guide the hoe along living crops with loose weeds. It leaves the crop and supporting ground in place.",
        "To suppress new weeds, bring two loose grass tufts per crop. Choose Spread grass mulch and "
        "mark the row. A layer lasts 72 game hours by default.",
        "No loose weeds", "Only loose growth beside a living crop needs hoeing. Use the mower on open "
        "grass if you need clippings.",
        "Cannot spread mulch", "Empty the mower bag first and keep the tufts in your main inventory. "
        "A crop with an active layer must wait for that layer to expire."),
}


def image_url(path):
    return "data:image/png;base64," + base64.b64encode(path.read_bytes()).decode("ascii")


def build(media=MEDIA):
    media = Path(media)
    names = translations(media, "EN", "ItemName")
    names.update({"Base." + k: v for k, v in MATERIALS.items()})
    actions = translations(media, "EN", "IG_UI")
    labels = translations(media, "EN", "Recipes")
    catalog = recipes(media)
    require(set(PAGES) == TOOLS and len(catalog) == 13, "Handbook coverage")
    with Image.open(SHEET) as sheet:
        require(sheet.size == (1800, 1620), "Update handbook catalogue coordinates")

    def recipe(key):
        skill, level, out, ingredients = catalog[key]
        used, kept = [], []
        for count, item, keep, intact in ingredients:
            if keep:
                desc = item.split(":")[-1].capitalize()
            else:
                desc = names[item]
            target = kept if keep else used
            target.append(f'{count} × {escape(desc)}' + ("*" if intact and not keep else ""))
        icon = image_url(media / "textures" / ("Item_FW_" + out + ".png"))
        return (f'<div class="recipe" id="{key}">'
                f'<h3><img src="{icon}" width="32" height="32" alt=""> {escape(labels[key])}</h3>'
                f'<b>{skill.replace("Woodwork", "Carpentry")} {level}</b>'
                f'<p>{" · ".join(used)}</p><p><strong>Keep</strong> {" · ".join(kept)}</p></div>')

    nav, pages = [], []
    for i, (tool, info) in enumerate(PAGES.items()):
        title = escape(names["Fieldworks." + tool])
        command = escape(actions["IGUI_Fieldworks_" + tool])
        line, stat, first, second, p1, a1, p2, a2 = info
        x, y = 50 + i % 3 * 478, 221 + i // 3 * 534
        nav.append(f'<a href="#{tool}">{title}</a>')
        pages.append(f'''<article id="{tool}">
<div class="bar"><span>Fieldworks &nbsp; / &nbsp; {i+1:02}</span><a href="#guide">↑ Index</a></div>
<div class="pair">
<div><svg viewBox="{x} {y} 440 387" role="img" aria-label="{title} equipment illustration"><use href="#catalogue"/></svg>
{recipe("CraftFW" + tool)}</div>
<div><small>{escape(line)}</small><h2>{title}</h2><em>{escape(stat)}</em>
<h3>{command}</h3><ol><li>{escape(first)}</li><li>{escape(second)}</li></ol>
<h3 class="trouble">Troubleshooting</h3>
<dl><dt>{escape(p1)}</dt><dd>{escape(a1)}</dd><dt>{escape(p2)}</dt><dd>{escape(a2)}</dd></dl>
</div></div>
<footer>Use intact tools. Ingredients marked * must also be intact. &nbsp; <a href="#service">Service &amp; parts →</a></footer>
</article>''')
    parts = "".join(recipe(key) for key, row in catalog.items() if row[2] not in TOOLS)
    return (HEAD + '<svg width="0" height="0" class="asset" aria-hidden="true"><defs>'
            + '<image id="catalogue" width="1500" height="1350" href="' + image_url(SHEET)
            + '"/></defs></svg><nav aria-label="Equipment">' + "".join(nav)
            + '<a href="#service">Service &amp; parts</a></nav>'
            + INTRO + "\n".join(pages) + SERVICE + parts + END)


def verify(media=MEDIA):
    require(MANUAL.read_text(encoding="utf-8") == build(media),
            "Handbook out of date. Run python tools/handbook.py --write")
    print("Matched all six illustrated equipment pages and 13 recipes to current game scripts.")


HEAD = '''<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fieldworks · Field handbook for Project Zomboid</title>
<style>
*{box-sizing:border-box}
html{background:#d9d5c1;color:#1b352c;font:17px/1.5 "Segoe UI",Arial,sans-serif}
body{max-width:1050px;margin:auto;background:#f7efdc;box-shadow:0 0 5rem #19372924}
header,.bar{display:flex;align-items:center;gap:1rem;background:#123e34;color:#fff6de}
header{padding:1.5rem 5%;border-bottom:8px solid #ba4622;box-shadow:0 4px #f6b23a}
header svg{width:16%;max-width:125px;flex:none}
h1,h2{font:bold clamp(1.8rem,5vw,3.4rem)/1.02 Rockwell,Georgia,serif;margin:.3rem 0}
h1{font-size:clamp(1.7rem,7vw,4.5rem);letter-spacing:-.025em}
h2{color:#123e34;margin:.5rem 0}
h3{margin:1rem 0 .35rem;font-size:1.14rem;line-height:1.2}
small,.bar,em{font:bold .85rem/1.4 "Courier New",monospace;text-transform:uppercase;letter-spacing:.06em}
small,.trouble{color:#9c3616}header small,.bar a{color:#ffd377}em{letter-spacing:0;text-transform:none}
p{margin:.4rem 0 .8rem}
a{color:#155947;text-underline-offset:.2em;font-weight:bold}
a:hover,a:focus{background:#ffd377;color:#123e34}
nav{display:flex;flex-wrap:wrap;justify-content:space-between;padding:1rem 5%;gap:.55rem 1rem;border-bottom:1px solid #bcb697}
nav a{font-size:.92rem}
.asset{position:absolute}
.bar{padding:.6rem 5%;justify-content:space-between}
.pair,section,.grid{display:grid;grid-template-columns:1fr 1.15fr;gap:4%;padding:2rem 5% 1rem}
section{padding:1rem 5% 1.2rem;grid-template-columns:1fr 1fr}
.pair svg{display:block;width:100%;margin:0 0 1rem;mix-blend-mode:multiply}
ol{padding-inline-start:1.45rem;margin:.5rem 0 1.5rem}
li{padding-left:.3rem;margin-bottom:.5rem}
li::marker{font-weight:700;color:#9c3616}
.trouble,footer{border-top:1px solid #bcb697;padding-top:.7rem}
dt{font-weight:700}dd{margin:.2rem 0 .8rem}dl{margin:.7rem 0}
footer{margin:0 5%;padding-bottom:1.3rem;font-size:.9rem}
.recipe{border-top:3px solid #123e34;font-size:.97rem}
.recipe h3{display:flex;align-items:center;gap:.5rem;margin:.5rem 0}
.recipe b{color:#9c3616}.recipe p{margin:.35rem 0}
.recipe strong{margin-right:.4rem}
.grid{grid-template-columns:1fr 1fr;padding-top:0;gap:1rem 4%}
.service{padding:1.5rem 5% .4rem}
@media screen and (max-width:740px){
nav{display:grid;grid-template-columns:1fr 1fr}
.pair,section,.grid{grid-template-columns:1fr;gap:1.4rem}
section{gap:0}.pair svg{max-width:360px;margin:auto}
h2{font-size:2.1rem}html{font-size:16px}
}
@media print{
@page{margin:12mm}
html{font-size:10.5pt;background:white;color:#142b23}
body{background:white;box-shadow:none}
article{break-before:page}
a{display:none}
header,.bar{background:white;color:#123e34;border-bottom:2pt solid #123e34}
header small{color:#123e34}
header svg{display:none}
nav a{display:block;color:#123e34}
.pair,section,.grid,.bar,header,nav,.service{padding-left:0;padding-right:0}
.recipe,.pair,dd{break-inside:avoid}
footer{margin:0}.grid,.recipe{font-size:9pt}
}
</style></head><body id="guide">
<header><svg viewBox="0 0 100 88" aria-hidden="true">
<path d="M12 40A38 38 0 0 1 88 40" fill="#f6b23a"/>
<path d="M0 47H21L4 84H0ZM25 47H39L26 84H10ZM61 47H75L90 84H74ZM79 47H100V84H96Z" fill="#fff6de"/>
<path d="M43 47H57L64 84H36Z" fill="#ed6636"/></svg>
<div><small>Knox County, KY &nbsp; / &nbsp; 1993</small><h1>FIELDWORKS</h1>Field handbook &nbsp;·&nbsp; Project Zomboid &nbsp;·&nbsp; Build 42</div></header>
'''

INTRO = '''<section>
<div><h3>Your first bed</h3>
<p>Start with five patches of dirt and leave a clear path beside them. Till the soil, roll the furrows if you like, then sow with the dibbler. Lay Iron Pipes alongside the seedlings for the injector. Use the mower to gather grass for mulch.</p>
<p>Look under Farming in the crafting menu for the recipes below. Keep the listed tools in working order. Each recipe makes one item.</p></div>
<div><h3>Working a row</h3>
<p>Stay on foot. Right-click a tool in your main inventory. Pick a preset or choose Draw a row and mark the ends. Set your walking side under Row settings.</p>
<p>Check supplies before confirming. A check means ready, a dash means skip and a stop sign marks a block. After restocking, choose Resume interrupted row if available.</p></div>
</section>
'''

SERVICE = '''<article id="service"><div class="bar"><span>Fieldworks &nbsp; / &nbsp; 07</span><a href="#guide">↑ Index</a></div>
<div class="service"><small>Workshop reference</small><h2>Service &amp; parts</h2>
<p>Right-click the machine in your main inventory and choose <strong>Service equipment</strong>. Keep spare parts unequipped and remove their favorite marks. Use intact tools for every recipe.</p></div>
<section>
<div><strong>Fuel and range</strong><p>The tank feeds the engine first. A container of pure gasoline can supply full doses after that. Drain spare fuel into a gas can with space.</p>
<strong>Worn cutters</strong><p>Fit the replacement first. Use the returned blade or tines in the restoration recipe. A service kit repairs only the frame.</p></div>
<div><strong>Broken frame</strong><p>One kit restores up to 40 percentage points. Rough ground can shorten the service interval. The tool menu estimates remaining range.</p>
<strong>Permanent salvage</strong><p>At zero condition, unequip the tool, unmark it as a favorite and drain the tank. For a mower, fit an empty light bag. Confirm dismantling to recover a few materials.</p></div>
</section><div class="grid">'''

END = '''</div><footer>Figures use the default sandbox settings. Your host can adjust costs, limits and wear. All equipment illustrations are Blender renders.</footer>
</article></body></html>
'''


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Regenerate docs/Handbook.html")
    parser.add_argument("--media", type=Path, default=MEDIA)
    args = parser.parse_args()
    if args.write:
        MANUAL.write_bytes(build(args.media).encode("utf-8"))
    verify(args.media)
