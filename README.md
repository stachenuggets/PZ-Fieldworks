# Fieldworks · Farm Equipment for Project Zomboid

**Build 42** · **v0.5.0 preview** · **English & Español** · **Mod ID `Fieldworks`**

Turn a patch of Kentucky dirt into a working garden. Mow the grass for mulch, roll a bed for planting, then route a treatment line through the crops. A full mower bag covers eight plants. Starting that engine might also bring company.

**[Download Fieldworks](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/downloads/Fieldworks-Build42.zip)** · [Design plan and handoff](#design-plan-and-handoff) · [Install](#install) · [First row](#your-first-row) · [Chemical Injector](#chemical-injector) · [Artist kits](#artist-kits) · [Build and verify](#build-and-verify)

![Fieldworks 1993 equipment catalogue with all six machines](docs/Fieldworks-Equipment.png)

> [!IMPORTANT]
> This is an **offline-tested development build**. The images and motion studies are Blender renders. Live character fit, sound playback, save persistence and multiplayer replication still need a game session. Start with a disposable save.

## Design plan and handoff

**Read this first if you are a contributor or an AI assistant working on this repo.** It records the agreed design and what was added on top of v0.5.0. Please build on it and keep these decisions unless the project owner changes them.

### Agreed design

1. **Till:** Power Tiller (fast, burns gas, attracts zombies) or Seedbed Roller (slow, quiet, no fuel).
2. **Sow:** Single-Row Dibbler.
3. **Water:** vanilla watering, or Live Water sprinklers. Fieldworks does not water crops itself.
4. **Treat:** Chemical Injector, by hand or automatically through Live Water sprinklers.
5. **Weed:** Wheel Hoe. The Bagging Mower collects grass and sits outside this loop.

- **The water mods stay optional.** Never add LiveWater (`batman_LiveWater`) or Live Water Management (`LiveWaterManagement`) to `require` in `mod.info`. Everything except the automation must work without them.
- **Four tanks, five supplies.** There is no fifth tank. The player chooses which supplies to load.
- **Treat only what is wrong.** Never dose a healthy plant, and never fertilize a plant twice, because a second dose harms it.

### Added on top of v0.5.0

- **Walking push (Power Tiller first).** The tiller is a two-handed item you take hold of, walk around and put down on the ground. Upper body, frame and tines come from our own clips; the legs are the game's own walk. The owner has tried taking hold, pushing and parking in game. The other four pushed tools still use the older push-on-the-spot action until this one is approved.
  - `art/walk.py` (Blender) builds the clips, the one-piece held model `FW_Carry_PowerTiller`, the pose rules in `AnimSets/player/maskingright` and the slower `movement/FW_TillWalk`. Do not edit those outputs by hand.
  - `Fieldworks_Push.lua` holds taking and parking, `Fieldworks_Till.lua` the walk, `Fieldworks_TillServer.lua` the multiplayer request.
  - **No row drawing for the tiller.** The player marks a rectangle of any size with **Plow an area** and the character works it in back-and-forth lanes (`Fieldworks_Area.lua`), going around obstacles and growing crops. **Continue plowing** finishes an interrupted area.
  - The transport wheels roll by swapping six wheel-position meshes (`FW_Carry_PowerTiller_1..5`, `FW_Frame_PowerTiller_1..5`), because B42 cannot turn part of a held model.

| Change | Where |
| --- | --- |
| Aphid treatment (`@aphids`, `Base.GardeningSprayAphids`, `cureAphids`). Vanilla tracks aphids separately from flies, so v0.5.0 could not treat them. | `Fieldworks_Injector.lua`, `Fieldworks_World.lua`, `Fieldworks_Menu.lua` |
| The roller makes furrows on bare dirt. A second pass gives the existing +1 planting bonus. | `Fieldworks_Targets.lua`, `Fieldworks_World.lua`, `Fieldworks_Action.lua` |
| Loadable tanks and Live Water automation | `Fieldworks_AutoInject.lua` (shared), `Fieldworks_AutoInjectServer.lua`, `Fieldworks_AutoInjectMenu.lua` |
| An injector with loaded tanks cannot be salvaged | `Fieldworks_Service.lua`, `Fieldworks_ServiceMenu.lua` |
| Tests | `tests/autoinject.lua`, `tests/world.lua` |

The manual pipe pass, models, animations and mulch are unchanged.

### How the automation works

1. The player drops the Chemical Injector on or beside a Live Water pipe. These are LiveWater's own pipes, not the dropped Iron Pipes used by the manual pass.
2. They right-click it, pour in supplies (40 doses per tank) and choose **Connect to sprinkler pipe**. It must be connected again after being moved.
3. The network needs a Live Water Management sensor. That is what identifies the problems.
4. When LiveWater sends `waterDelivered` for a sprinkler, the server checks each crop in its spray radius:
   - Mildew, flies, aphids or slugs at level 5 or more get one dose of the matching remedy.
   - A crop with no fertilizer or compost gets one dose of fertilizer.
5. Each plant gets at most one dose of each supply per game hour. The right-click menu shows doses applied and any remedy that ran out.
6. The Live Water Management computer gets an **Injectors** tab with each tank's contents, doses applied and shortages, plus warnings on Home and a marker on the map. It reads `Fieldworks.auto.status(networkId)` on the server, so keep that function's name and fields stable. The tab needs the updated Live Water Management ([Workshop 3864883720](https://steamcommunity.com/sharedfiles/filedetails/?id=3864883720)).

Drip lines do not carry treatments. Areas that are not loaded are not treated. A broken injector does nothing.

### Still to do

- [ ] Play-test in game: tools, animations, loading tanks, treatment through sprinklers.
- [ ] Test multiplayer. Other players may see out-of-date tank contents until they use the injector.
- [ ] **Art:** the supply names are gone from the injector's jug labels, since any tank can hold any supply. The preview GIF and catalogue images still show the old labels and need a new render.
- [ ] **Art (optional):** the roller uses its normal push animation when making furrows.

## Install

1. Download [Fieldworks-Build42.zip](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/downloads/Fieldworks-Build42.zip) and extract it into `%USERPROFILE%\Zomboid\mods\` on Windows.
2. Check for `mods\Fieldworks\42\mod.info` and `mods\Fieldworks\common\`. If you cloned the project, copy just the [Fieldworks](Fieldworks/) directory.
3. Enable **Fieldworks - Farm Equipment** in the Mods menu for your test save. Search the Farming crafting category or check barns, garages, garden stores and supply crates.

The download includes an illustrated handbook at `Fieldworks/common/Handbook.html`. Open it in a browser for all 13 recipes and troubleshooting. [Download the handbook](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/docs/Handbook.html) or [read the pocket guide](Fieldworks/common/FieldGuide.txt).

## Your first row

**Start with a five-tile strip of bare outdoor dirt.** Leave a walking lane alongside it. Keep equipment, loose seeds and supplies in your main inventory.

1. **Till.** Right-click the Power Tiller, on the ground or in your inventory, and **take hold** of it. Then right-click and choose **Plow an area**. Click two opposite corners or drag across the ground, as large as you like. You walk behind the tiller, lane after lane, until it is done. Moving stops it and **Continue plowing** picks up what is left. Fuel cans in your inventory are used once the tank is empty; **Put down** parks it in front of you. Five successful plots cost 200 mL of gasoline at default settings. Without fuel, run the Seedbed Roller over bare dirt instead. It is slower and quiet.
2. **Roll.** Run the Seedbed Roller over the empty furrows. With this and the other row tools, choose **Draw a row** and drag from the first plot to the last, or pick a preset length and turn it with your **Rotate Building** key. Each prepared furrow gives the next dibbler planting one extra effective Farming level, capped at ten.
3. **Sow.** Select loose seeds with the Single-Row Dibbler. Try **Row settings → Seed spacing → Every 2 tiles** and choose an alternate crop. A clear five-tile row uses two of the first seed and one of the second.

   | Plot | 1 | 2 | 3 | 4 | 5 |
   | --- | :---: | :---: | :---: | :---: | :---: |
   | Planting | Carrot | — | Cabbage | — | Carrot |

4. **Feed.** Drop Iron Pipes alongside the planted row and use the [Chemical Injector](#chemical-injector) to apply fertilizer to eligible crops. Water your seedlings with your usual watering tools.
5. **Maintain.** Weed with the Wheel Hoe or spread two grass tufts around a living crop. Mulch clears loose weeds and suppresses new ones for 72 game hours by default.

### Read the ground

| Marker | Meaning | What to do |
| :---: | --- | --- |
| <img src="Fieldworks/42/media/ui/FW_Ready.png" width="32" alt="Check"> | Ready | Check the cost preview before committing supplies. |
| <img src="Fieldworks/42/media/ui/FW_Skip.png" width="32" alt="Dash"> | Skip | Read the reason. Leave a full plant or deliberate planting gap alone. |
| <img src="Fieldworks/42/media/ui/FW_Stop.png" width="32" alt="Stop"> | Blocked | Shorten the row, clear the lane or try the other walking side. |

After an interruption, right-click the same tool and choose **Resume interrupted row**. Fieldworks remembers one interrupted job per local player in the current session. Completed plots stay complete.

## Chemical Injector

![The operator attaches the brass fitting and sets the CI-4 selector](docs/ChemicalInjector.gif)

**One skid, four tanks, five supplies, up to eight crops per connection.** The CI-4 fits on one tile. The colors and numbers on the 1993-style jugs match the menu. In a manual pass, supplies come from your main inventory. For automatic treatment through sprinklers, see [how the automation works](#how-the-automation-works).

| Tank | Carry | What gets treated |
| --- | --- | --- |
| 1 · Red | Fertilizer | A living crop without fertilizer or compost |
| 2 · Yellow | Mildew Spray | Mildew |
| 3 · Blue | Pest Flies Spray | Flies |
| 4 · Green | Slug Repellent | Slugs |
| Any | Aphid Spray | Aphids |

**Lay the line.** Drop an intact **Iron Pipe** on each outdoor tile beside the plants. Pipes connect edge to edge and can branch. Leave a free space beside the first pipe to operate the injector. A three-pipe layout can serve six plants.

```text
      crop   crop   crop
        │      │      │
inlet → ● ──── ● ──── ●
        │      │      │
      crop   crop   crop
```

**Choose a tank.** Right-click the injector and point to the first pipe to preview connected plots and supply costs. You can also right-click the pipe directly. Confirm the pass. A healthy plot takes no cure and a crop reached from two pipes is only charged once. A removed pipe or changed target can stop the job before it consumes supplies.

The default reach is eight tile steps, including the last step from a pipe to a plant. Stacking several pipes on one square still creates a single section. Each connection runs once. The kit animation turns the selector lever. In-game you choose the remedy in the menu while the two prop slots hold the fixed skid and the moving brass coupling.

**Existing saves** keep working sprinkler reels. New recipes and loot use the injector. [Sprinkler reference kit](kit/SprayLine/) · [Legacy files](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/downloads/SprayLine.zip)

## Equipment log

| Equipment | Crafting skill | Field cost and upkeep |
| --- | --- | --- |
| Power Tiller | Mechanics 3 | 1.5 L tank, 40 mL per furrow. Replace dull tines. |
| Bagging Mower | Mechanics 2 | 1 L tank, 25 mL per cut. Collect two tufts per plot. A canvas bag doubles the standard 16-tuft capacity. |
| Chemical Injector | Maintenance 1 | Select one of five supplies. Each successful treatment uses one carried dose. |
| Seedbed Roller | Maintenance 2 | Make furrows in bare dirt without fuel, or prepare an empty bed once. The bonus belongs to the furrow. |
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
| [Mower catcher · 1.7 s](docs/BagMower_EmptyBag.gif) | Lift, tip and reseat the grass bag. The kit includes this action separately from mowing. |

The powered tools use **17 chassis positions** apiece. Animation events select the wheel angles while the second prop track keeps the cutter spinning. The mower's differently sized front and rear tires turn at different rates. The local operator receives these events. Remote observers may see wheels at their starting angles. Dropped equipment remains still.

## Artist kits**[Download all kits](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/downloads/Fieldworks-Artist-Kits.zip)** or choose an individual machine. Each folder includes a grip-centred FBX, its PNG texture, a transparent 32 × 32 inventory icon, separate character and equipment animation FBXs, the native game action clip and an editable Blender scene. The original survivor uses a 45-joint PZ-compatible rig.

| Tool and alignment notes | Download | Model and source | Motion |
| --- | --- | --- | --- |
| [Power Tiller](kit/PowerTiller/README.md) | [PowerTiller.zip](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/downloads/PowerTiller.zip) | [FBX](kit/PowerTiller/PowerTiller.fbx) · [Blender](kit/PowerTiller/PowerTiller.blend) | [Survivor](kit/PowerTiller/PowerTiller_Character.fbx) · [Equipment](kit/PowerTiller/PowerTiller_Equipment.fbx) · [Preview](docs/PowerTiller.gif) |
| [Bagging Mower](kit/BagMower/README.md) | [BagMower.zip](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/downloads/BagMower.zip) | [FBX](kit/BagMower/BagMower.fbx) · [Blender](kit/BagMower/BagMower.blend) | [Survivor](kit/BagMower/BagMower_Character.fbx) · [Equipment](kit/BagMower/BagMower_Equipment.fbx) · [Preview](docs/BagMower.gif) |
| [Chemical Injector](kit/ChemicalInjector/README.md) | [ChemicalInjector.zip](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/downloads/ChemicalInjector.zip) | [FBX](kit/ChemicalInjector/ChemicalInjector.fbx) · [Blender](kit/ChemicalInjector/ChemicalInjector.blend) | [Survivor](kit/ChemicalInjector/ChemicalInjector_Character.fbx) · [Equipment](kit/ChemicalInjector/ChemicalInjector_Equipment.fbx) · [Preview](docs/ChemicalInjector.gif) |
| [Seedbed Roller](kit/BedRoller/README.md) | [BedRoller.zip](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/downloads/BedRoller.zip) | [FBX](kit/BedRoller/BedRoller.fbx) · [Blender](kit/BedRoller/BedRoller.blend) | [Survivor](kit/BedRoller/BedRoller_Character.fbx) · [Equipment](kit/BedRoller/BedRoller_Equipment.fbx) · [Preview](docs/BedRoller.gif) |
| [Single-Row Dibbler](kit/RowDibbler/README.md) | [RowDibbler.zip](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/downloads/RowDibbler.zip) | [FBX](kit/RowDibbler/RowDibbler.fbx) · [Blender](kit/RowDibbler/RowDibbler.blend) | [Survivor](kit/RowDibbler/RowDibbler_Character.fbx) · [Equipment](kit/RowDibbler/RowDibbler_Equipment.fbx) · [Preview](docs/RowDibbler.gif) |
| [Wheel Hoe](kit/WheelHoe/README.md) | [WheelHoe.zip](https://github.com/stachenuggets/PZ-Fieldworks/raw/refs/heads/main/downloads/WheelHoe.zip) | [FBX](kit/WheelHoe/WheelHoe.fbx) · [Blender](kit/WheelHoe/WheelHoe.blend) | [Survivor](kit/WheelHoe/WheelHoe_Character.fbx) · [Equipment](kit/WheelHoe/WheelHoe_Equipment.fbx) · [Preview](docs/WheelHoe.gif) |

**Bagging Mower** also includes the [catcher scene](kit/BagMower/BagMower_EmptyBag.blend), [survivor take](kit/BagMower/BagMower_EmptyBag_Character.fbx) and [catcher animation](kit/BagMower/BagMower_EmptyBag_Equipment.fbx). The bulk download includes the legacy reel for older projects.

Set Blender to **60 fps** before importing. Load both animated FBXs at the scene origin using animation offset 0. The equipment already follows the hands. Open the supplied `.blend` to edit the rig and attachments together. Each tool's notes list its exact frame range.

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
| Pipe and hose reach | 8 tiles | 1–12 |

The noise setting controls zombie-attracting sound radius. The canvas bag holds twice the configured base capacity. Lowering capacity preserves existing clippings until the bag is emptied.

</details>

## Build and verify

The [original 0.4 checklist](docs/Next-30.md) maps each improvement to its offline checks. The runtime lives in [Fieldworks/42/media](Fieldworks/42/media/). Keep source scenes in [art](art/) and interchange files in [kit](kit/). New models need a script binding, texture, icon and a repeatable import check.

Use Python 3, Blender 5.3 and the dependencies in [requirements.txt](requirements.txt). Run from the repository root.

```powershell
python -m pip install -r requirements.txt
python tools/check.py
python tools/release.py --blender blender --out dist
```

For read-only checks against a local Build 42 installation, add `--game "C:\Program Files (x86)\Steam\steamapps\common\ProjectZomboid"` to either check or release. The release task rebuilds the artist kits, meshes, wear materials, animations and bindings in a clean directory, then runs eight Lua suites and geometry checks on the extracted mod. It also removes a wheel pose from a temporary copy to confirm that a broken package fails by filename.

[Editable equipment](art/Fieldworks.blend) · [Push rig](art/Fieldworks-Pushing.blend) · [Craft recipes](Fieldworks/42/media/scripts/Fieldworks_Recipes.txt) · [Maintenance recipes](Fieldworks/42/media/scripts/Fieldworks_PartRecipes.txt) · [Offline tests](tests/)
