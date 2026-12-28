# Bagging Mower · artist kit

![Bagging mower push and return with the blade visible from under the deck](../../docs/BagMower.gif)

Open **[BagMower.blend](BagMower.blend)** to edit the survivor, handlebar, deck and running gear together. The Blender scene uses metres, +Z up and −Y forward. The FBXs use +Y up and −Z forward. For a Blender import, set the scene to 60 fps and the FBX animation offset to 0.

| File | Purpose |
| --- | --- |
| [BagMower.fbx](BagMower.fbx) | Mower with the origin at the centre of the padded handlebar. Each axle and the blade have separate pivots. |
| [BagMower.png](BagMower.png) | 256 × 512 RGB atlas. Keep this file beside the FBXs. |
| [BagMower_Icon.png](BagMower_Icon.png) | 32 × 32 RGBA inventory icon with transparency. |
| [BagMower_Character.fbx](BagMower_Character.fbx) | Original survivor mannequin and 45-bone Project Zomboid action rig. |
| [BagMower_Equipment.fbx](BagMower_Equipment.fbx) | Handle frame, `Blade`, `Front` and `Rear` on independent tracks. |
| [Bob_FW_PushBagMower.x](Bob_FW_PushBagMower.x) | Build 42 push clip with both prop tracks sampled at 30 Hz. |

## Alignment

Import the character and equipment FBXs at the scene origin. Loop **frames 1–56 at 60 fps** for a 0.93 second cycle. The key at frame 57 repeats frame 1 to close the loop. Both files already contain world motion, so parenting the equipment to the animated survivor again doubles the translation.

The 0.370 m padded bar places the hand targets 0.290 m apart. The `Blade` pivot sits 1.060 m forward and 0.899 m below the grip midpoint. The blade makes five full turns per cycle, including the pullback. The wheels reverse on the return stroke. Keep the two axles independent because their contact radii differ.

| Axle | Forward from grip | Below grip | Contact radius |
| --- | ---: | ---: | ---: |
| `Front` | 1.269 m | 0.830 m | 0.099 m |
| `Rear` | 0.815 m | 0.809 m | 0.120 m |

## Empty the catcher

![The operator removes the grass catcher, tips it and clips it back on](../../docs/BagMower_EmptyBag.gif)

Open **[BagMower_EmptyBag.blend](BagMower_EmptyBag.blend)** for the separate emptying action. Play **frames 1–103 at 60 fps** once for a 1.70 second lift, tip and return. The scene marks Release at 1, Lift at 13, Tip at 36, Shake at 56 and Reattach at 86. The preview briefly holds the first and last poses.

| File | Purpose |
| --- | --- |
| [BagMower_EmptyBag_Character.fbx](BagMower_EmptyBag_Character.fbx) | Survivor motion for removing and reattaching the catcher. |
| [BagMower_EmptyBag_Equipment.fbx](BagMower_EmptyBag_Equipment.fbx) | Stationary `Mower` and removable `Catcher`. Both use the same mower atlas. |
| [Bob_FW_EmptyBag.x](Bob_FW_EmptyBag.x) | Build 42 emptying clip, sampled at 30 Hz. |

Import the two emptying FBXs together in a fresh scene. They use the same units and frame offset as the push files.

## Build 42 bindings

The [push action](../../Fieldworks/42/media/AnimSets/player/actions/FW_PushBagMower.xml) attaches the [frame](../../Fieldworks/42/media/models_X/Static/FW_Held_BagMower.x) to `Bip01_Prop1` and the [blade](../../Fieldworks/42/media/models_X/Static/FW_Drive_BagMower.x) to `Bip01_Prop2`. The `FW_Wheel` events select the [rolling frame variants](../../Fieldworks/42/media/models_X/Static/FW_Roll_BagMower_1.x) for wheel travel independently of the blade motion. The separate [ground model](../../Fieldworks/42/media/models_X/WorldItems/FW_BagMower.fbx) uses a different placement origin.

For the [emptying action](../../Fieldworks/42/media/AnimSets/player/actions/FW_EmptyBag.xml), `Bip01_Prop1` holds the [stationary mower](../../Fieldworks/42/media/models_X/Static/FW_Service_Mower.x) and `Bip01_Prop2` carries the [catcher](../../Fieldworks/42/media/models_X/Static/FW_Service_Catcher.x).

Rebuild the push files from the repository root with `blender -b --factory-startup --python-exit-code 1 -P art/push_kits.py -- BagMower`. Rebuild the emptying action with `blender -b --factory-startup --python-exit-code 1 -P art/service_kit.py`. Blender reimports the FBXs to check their transforms. Character fit in Project Zomboid still needs a live playtest.
