# Seedbed Roller · artist kit

![Seedbed roller moving forward and back with a close view of the mesh drum](../../docs/BedRoller.gif)

Open **[BedRoller.blend](BedRoller.blend)** to edit the survivor, grips and wire drum together. The Blender scene uses metres, +Z up and −Y forward. The FBXs use +Y up and −Z forward. For a Blender import, set the scene to 60 fps and the FBX animation offset to 0.

| File | Purpose |
| --- | --- |
| [BedRoller.fbx](BedRoller.fbx) | Roller with its origin midway between the hand grips and the drum pivot on its axle. |
| [BedRoller.png](BedRoller.png) | 256 × 512 RGB atlas. Keep this file beside the FBXs. |
| [BedRoller_Icon.png](BedRoller_Icon.png) | 32 × 32 RGBA inventory icon with transparency. |
| [BedRoller_Character.fbx](BedRoller_Character.fbx) | Original survivor mannequin and 45-bone Project Zomboid action rig. |
| [BedRoller_Equipment.fbx](BedRoller_Equipment.fbx) | Handle frame and `Drum` with synchronized push and roll motion. |
| [Bob_FW_PushBedRoller.x](Bob_FW_PushBedRoller.x) | Build 42 push clip with both prop tracks sampled at 30 Hz. |

## Alignment

Import the character and equipment FBXs at the scene origin. Loop **frames 1–80 at 60 fps** for a 1.33 second cycle. The key at frame 81 repeats frame 1 to close the loop. Both files already contain world motion, so parenting the equipment to the animated survivor again doubles the translation.

The grip centres are 0.431 m apart. The `Drum` axle sits 1.119 m forward and 0.836 m below the grip midpoint. The contact radius is 0.172 m. The mesh, rim and internal supports turn together about the local X axis. When adjusting the stroke, reverse the drum at the **Return** marker to keep the rim in contact with the ground.

## Build 42 bindings

The [push action](../../Fieldworks/42/media/AnimSets/player/actions/FW_PushBedRoller.xml) attaches the [frame](../../Fieldworks/42/media/models_X/Static/FW_Held_BedRoller.x) to `Bip01_Prop1` and the [drum](../../Fieldworks/42/media/models_X/Static/FW_Drive_BedRoller.x) to `Bip01_Prop2`. The separate [ground model](../../Fieldworks/42/media/models_X/WorldItems/FW_BedRoller.fbx) uses a different placement origin.

Rebuild the push files from the repository root with `blender -b --factory-startup --python-exit-code 1 -P art/push_kits.py -- BedRoller`. Blender reimports the FBXs to check their transforms. Character fit in Project Zomboid still needs a live playtest.
