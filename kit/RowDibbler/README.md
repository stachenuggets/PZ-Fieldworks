# Single-Row Dibbler · artist kit

![Single-row dibbler push and return with a close view of the rotating pegs](../../docs/RowDibbler.gif)

Open **[RowDibbler.blend](RowDibbler.blend)** to edit the survivor, handles and pegged wheel together. The Blender scene uses metres, +Z up and −Y forward. The FBXs use +Y up and −Z forward. For a Blender import, set the scene to 60 fps and the FBX animation offset to 0.

| File | Purpose |
| --- | --- |
| [RowDibbler.fbx](RowDibbler.fbx) | Dibbler with its origin midway between the hand grips and a separate pivot at the centre of the wheel. |
| [RowDibbler.png](RowDibbler.png) | 256 × 512 RGB atlas. Keep this file beside the FBXs. |
| [RowDibbler_Icon.png](RowDibbler_Icon.png) | 32 × 32 RGBA inventory icon with transparency. |
| [RowDibbler_Character.fbx](RowDibbler_Character.fbx) | Original survivor mannequin and 45-bone Project Zomboid action rig. |
| [RowDibbler_Equipment.fbx](RowDibbler_Equipment.fbx) | Handle frame and `DibbleWheel`, including the rim, sockets and pegs. |
| [Bob_FW_PushRowDibbler.x](Bob_FW_PushRowDibbler.x) | Build 42 push clip with both prop tracks sampled at 30 Hz. |

## Alignment

Import the character and equipment FBXs at the scene origin. Loop **frames 1–52 at 60 fps** for a 0.87 second cycle. The key at frame 53 repeats frame 1 to close the loop. Both files already contain world motion, so parenting the equipment to the animated survivor again doubles the translation.

The grip centres are 0.291 m apart. The `DibbleWheel` axle sits 1.270 m forward and 0.844 m below the grip midpoint. The rolling radius is 0.248 m. The spokes and pegs turn together around the local X axis and change direction at the **Return** marker. Keep the pegs attached to the wheel when adjusting their spacing.

## Build 42 bindings

The [push action](../../Fieldworks/42/media/AnimSets/player/actions/FW_PushRowDibbler.xml) attaches the [frame](../../Fieldworks/42/media/models_X/Static/FW_Held_RowDibbler.x) to `Bip01_Prop1` and the [dibble wheel](../../Fieldworks/42/media/models_X/Static/FW_Drive_RowDibbler.x) to `Bip01_Prop2`. The separate [ground model](../../Fieldworks/42/media/models_X/WorldItems/FW_RowDibbler.fbx) uses a different placement origin.

Rebuild the push files from the repository root with `blender -b --factory-startup --python-exit-code 1 -P art/push_kits.py -- RowDibbler`. Blender reimports the FBXs to check their transforms. Character fit in Project Zomboid still needs a live playtest.
