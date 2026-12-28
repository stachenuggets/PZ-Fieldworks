# Sprinkler Line · artist kit

![The survivor kneels by the hose reel, draws the line out and presses the sprinkler stake into the soil](../../docs/SprayLine.gif)

This kit preserves the original water reel and sprinkler setup as a reference. Open **[SprayLine.blend](SprayLine.blend)** to edit the operator, reel and stake together. The Blender scene uses metres, +Z up and −Y forward. The FBXs use +Y up and −Z forward.

| File | Purpose |
| --- | --- |
| [SprayLine.fbx](SprayLine.fbx) | Static carry model with all three stakes on the storage rack and the origin at the centre of the padded grip. |
| [SprayLine.png](SprayLine.png) | 256 × 512 RGB atlas. Keep this file beside the FBXs. |
| [SprayLine_Icon.png](SprayLine_Icon.png) | 32 × 32 RGBA inventory icon with transparency. |
| [SprayLine_Character.fbx](SprayLine_Character.fbx) | Original survivor mannequin and 45-bone Project Zomboid action rig. |
| [SprayLine_Equipment.fbx](SprayLine_Equipment.fbx) | Separate `Reel` and `Stake` meshes with synchronized setup motion. |
| [Bob_FW_SetSprinkler.x](Bob_FW_SetSprinkler.x) | Build 42 sprinkler setup clip with both prop tracks sampled at 30 Hz. |

## Alignment

Set Blender to 60 fps and the FBX animation offset to 0. Import the character and equipment FBXs at the scene origin. They share world motion, so parenting the equipment to the animated survivor again doubles the translation.

Play **frames 1–109 at 60 fps** once for a 1.80 second setup. The timeline marks Kneel at 1, Pull hose at 40, Press stake at 91 and Seated at 103. The preview holds the opening and closing poses briefly before replaying.

The folded reel has a 0.254 m padded sleeve. Its grip midpoint sits 0.537 m above the feet. Use the static FBX to align a carrying pose. Use the equipment FBX to adjust how the operator braces the reel with one hand and places the loose stake with the other.

## Build 42 bindings

The [setup action](../../Fieldworks/42/media/AnimSets/player/actions/FW_SetSprinkler.xml) attaches the [reel](../../Fieldworks/42/media/models_X/Static/FW_Service_Reel.x) to `Bip01_Prop1` and the [stake](../../Fieldworks/42/media/models_X/Static/FW_Service_Stake.x) to `Bip01_Prop2`. The separate [ground model](../../Fieldworks/42/media/models_X/WorldItems/FW_SprayLine.fbx) uses a different placement origin.

Rebuild from the repository root with `blender -b --factory-startup --python-exit-code 1 -P art/service_kit.py`. Blender reimports the FBXs to check the grip, texture and transforms. Character fit in Project Zomboid still needs a live playtest.
