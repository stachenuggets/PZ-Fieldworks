# Fieldworks · Farm Equipment for Project Zomboid

**Build 42** · **v0.4.0 preview** · **English & Español** · **Mod ID `Fieldworks`**

Turn a patch of Kentucky dirt into a working garden. Mow the grass for mulch, roll a bed for planting, then run a sprinkler from the barrel behind the shed. A full mower bag covers eight plants. Starting that engine might also bring company.

**[Download Fieldworks](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/downloads/Fieldworks-Build42.zip)** · [Install](#install) · [First row](#your-first-row) · [Wheel Hoe files](#wheel-hoe-artist-kit) · [Build and verify](#build-and-verify)

![Fieldworks 1993 equipment catalogue with all six machines](docs/Fieldworks-Equipment.png)

> [!IMPORTANT]
> This is an **offline-tested development build**. The images and motion studies are Blender renders. Live character fit, sound playback, save persistence and multiplayer replication still need a game session. Start with a disposable save.

## Install

1. Download [Fieldworks-Build42.zip](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/downloads/Fieldworks-Build42.zip) and extract it into `%USERPROFILE%\Zomboid\mods\` on Windows.
2. Check for `mods\Fieldworks\42\mod.info` and `mods\Fieldworks\common\`. If you cloned the project, copy just the [Fieldworks](Fieldworks/) directory.
3. Enable **Fieldworks - Farm Equipment** in the Mods menu for your test save. Search the Farming crafting category or check barns, garages, garden stores and supply crates.

The download includes an illustrated handbook at `Fieldworks/common/Handbook.html`. Open it in a browser for all 13 recipes and troubleshooting. [Download the handbook](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/docs/Handbook.html) or [read the pocket guide](Fieldworks/common/FieldGuide.txt).

## Your first row

**Start with a five-tile strip of bare outdoor dirt.** Leave a walking lane alongside it. Keep equipment, loose seeds and supplies in your main inventory.

1. **Till.** Right-click the Power Tiller and choose **Draw a row**. Drag from the first plot to the last, or click each end. For a preset length, use your **Rotate Building** key to turn the row. Five successful plots cost 200 mL of gasoline at default settings.
2. **Roll.** Run the Seedbed Roller over the empty furrows. Each prepared furrow gives the next dibbler planting one extra effective Farming level, capped at ten.
3. **Sow.** Select loose seeds with the Single-Row Dibbler. Try **Row settings → Seed spacing → Every 2 tiles** and choose an alternate crop. A clear five-tile row uses two of the first seed and one of the second.

   | Plot | 1 | 2 | 3 | 4 | 5 |
   | --- | :---: | :---: | :---: | :---: | :---: |
   | Planting | Carrot | — | Cabbage | — | Carrot |

4. **Water.** Choose carried water or a nearby rain barrel. The Sprinkler Line covers up to eight squares per setup. Pick one dose or a target of 50, 70, 90 or 100 percent. Each whole dose adds up to ten points. The crop's safe maximum takes priority.
5. **Maintain.** Weed with the Wheel Hoe or spread two grass tufts around a living crop. Mulch clears loose weeds and suppresses new ones for 72 game hours by default.

### Read the ground

| Marker | Meaning | What to do |
| :---: | --- | --- |
| <img src="Fieldworks/42/media/ui/FW_Ready.png" width="32" alt="Check"> | Ready | Check the cost preview before committing supplies. |
| <img src="Fieldworks/42/media/ui/FW_Skip.png" width="32" alt="Dash"> | Skip | Read the reason. Leave a full plant or deliberate planting gap alone. |
| <img src="Fieldworks/42/media/ui/FW_Stop.png" width="32" alt="Stop"> | Blocked | Shorten the row, clear the lane or try the other walking side. |

After an interruption, right-click the same tool and choose **Resume interrupted row**. Fieldworks remembers one interrupted job per local player in the current session. Completed plots stay complete. Recheck a partially watered line by hand before starting another pass.

## Equipment log

| Equipment | Crafting skill | Field cost and upkeep |
| --- | --- | --- |
| Power Tiller | Mechanics 3 | 1.5 L tank, 40 mL per furrow. Replace dull tines. |
| Bagging Mower | Mechanics 2 | 1 L tank, 25 mL per cut. Collect two tufts per plot. A canvas bag doubles the standard 16-tuft capacity. |
| Sprinkler Line | Maintenance 1 | Use unmixed clean or tainted water. Leave a clear outdoor route from the barrel to the first plot. |
| Seedbed Roller | Maintenance 2 | Prepare an empty bed once. The bonus belongs to the furrow. |
| Single-Row Dibbler | Maintenance 1 | One viable seed per planted furrow. Choose every first, second or third plot. |
| Wheel Hoe | Carpentry 1 | Clear loose weeds around crops and spread clippings as mulch. Woody growth stays in place. |

![The same tiller and mower in clean, scuffed and rusty condition](docs/Fieldworks-Wear.png)

*Left to right · clean, scuffed, rusty.* Held tools change finish with service life. Cutting edges wear separately. Engines use tank fuel first, then carried pure gasoline. Drain fuel before salvage and empty the mower bag. Keep a service kit for tools worth saving.

**No fuel yet?** Start in a farm barn. In the [five-million-container simulation](docs/Loot.md), an eligible barn container gave a player carrying no supplies a 2.02% baseline chance of a usable manual tool. With supplies, garden stores led at 3.81%. These estimates are per matching container, before capacity and world modifiers.

## Motion studies

![Wheel Hoe push cycle with the operator and a close view of the guide wheel](docs/WheelHoe.gif)

| Blender preview | What to watch |
| --- | --- |
| [Powered wheels with audio · 8.5 s](docs/Fieldworks-Wheels.mp4) | The tiller wheel and both mower axles roll on the push and return. The close-up reads the shipped mesh positions and XML event times. |
| [Five pushing cycles · 15.4 s](docs/Fieldworks-Pushing.mp4) | The operator braces at each plot. A second camera shows the tines, under-deck mower blade and manual drives. |
| [Bag and sprinkler actions · 4.6 s](docs/Fieldworks-Service.mp4) | Lift, tip and reseat the catcher. Kneel, unspool the hose and plant the stake. |

The powered tools use **17 chassis positions** apiece. Animation events select the wheel angles while the second prop track keeps the cutter spinning. The mower's differently sized front and rear tires turn at different rates. The local operator receives these events. Remote observers may see wheels at their starting angles. Dropped equipment remains still.

## Wheel Hoe artist kit

**[Download the complete kit](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/downloads/WheelHoe.zip)** · [Alignment notes](kit/WheelHoe/README.md)

| File | Use |
| --- | --- |
| [WheelHoe.fbx](kit/WheelHoe/WheelHoe.fbx) | Static hoe with its origin between the grips and a separate wheel pivot |
| [WheelHoe.png](kit/WheelHoe/WheelHoe.png) · [Inventory icon](kit/WheelHoe/WheelHoe_Icon.png) | UV atlas and transparent 32 × 32 icon |
| [Character FBX](kit/WheelHoe/WheelHoe_Character.fbx) · [Game action](kit/WheelHoe/Bob_FW_PushWheelHoe.x) | Original survivor on a PZ-compatible skeleton and the separate Build 42 clip |
| [Equipment FBX](kit/WheelHoe/WheelHoe_Equipment.fbx) | Matching handle and wheel movement |
| [WheelHoe.blend](kit/WheelHoe/WheelHoe.blend) | Editable scene with operator, tool, rig and packed paint |

## Host settings

<details>
<summary>Seven sandbox options and their defaults</summary>

| Fieldworks setting | Default | Allowed values |
| --- | ---: | ---: |
| Fuel consumption | 1× | 0.25–5× |
| Grass bag capacity | 16 tufts | 4–60 |
| Machine noise radius | 1× | 0–5× |
| Equipment wear | 1× | 0–5× |
| Equipment loot frequency | 1× | 0–10× |
| Mulch duration | 72 hours | 1–336 |
| Hose reach | 8 tiles | 1–12 |

The noise setting controls zombie-attracting sound radius. The canvas bag holds twice the configured base capacity. Lowering capacity preserves existing clippings until the bag is emptied.

</details>

## Build and verify

The [30-change checklist](docs/Next-30.md) maps each improvement to its offline checks. The runtime lives in [Fieldworks/42/media](Fieldworks/42/media/). Keep source scenes in [art](art/) and interchange files in [kit](kit/). New models need a script binding, texture, icon and a repeatable import check.

Use Python 3, Blender 5.3 and the dependencies in [requirements.txt](requirements.txt). Run from the repository root.

```powershell
python -m pip install -r requirements.txt
python tools/check.py
python tools/release.py --blender blender --out dist
```

For read-only checks against a local Build 42 installation, add `--game "C:\Program Files (x86)\Steam\steamapps\common\ProjectZomboid"` to either check or release. The release task rebuilds meshes, wear materials, animations and bindings in a clean directory, then runs seven Lua suites and geometry checks on the extracted mod. It also removes a wheel pose from a temporary copy to confirm that a broken package fails by filename.

[Editable equipment](art/Fieldworks.blend) · [Push rig](art/Fieldworks-Pushing.blend) · [Craft recipes](Fieldworks/42/media/scripts/Fieldworks_Recipes.txt) · [Maintenance recipes](Fieldworks/42/media/scripts/Fieldworks_PartRecipes.txt) · [Offline tests](tests/)
