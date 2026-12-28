# Power Tiller · artist kit

![Power tiller push and return with a close view of the rotary tines](../../docs/PowerTiller.gif)

Open **[PowerTiller.blend](PowerTiller.blend)** to edit the survivor, grips, transport wheels and rotary tines together. The Blender scene uses metres, +Z up and −Y forward. The FBXs use +Y up and −Z forward. For a Blender import, set the scene to 60 fps and the FBX animation offset to 0.

| File | Purpose |
| --- | --- |
| [PowerTiller.fbx](PowerTiller.fbx) | Tiller with its origin midway between the two grips and separate pivots for the tines and wheels. |
| [PowerTiller.png](PowerTiller.png) | 256 × 512 RGB atlas. Keep this file beside the FBXs. |
| [PowerTiller_Icon.png](PowerTiller_Icon.png) | 32 × 32 RGBA inventory icon with transparency. |
| [PowerTiller_Character.fbx](PowerTiller_Character.fbx) | Original survivor mannequin and 45-bone Project Zomboid action rig. |
| [PowerTiller_Equipment.fbx](PowerTiller_Equipment.fbx) | Handle frame, `Tines` and `Transport` with separate rotation tracks. |
| [Bob_FW_PushPowerTiller.x](Bob_FW_PushPowerTiller.x) | Build 42 push clip with both prop tracks sampled at 30 Hz. |

## Alignment

Import the character and equipment FBXs at the scene origin. Loop **frames 1–72 at 60 fps** for a 1.20 second cycle. The key at frame 73 repeats frame 1 to close the loop. Both files already contain world motion, so parenting the equipment to the animated survivor again doubles the translation.

The grip centres are 0.576 m apart. The `Tines` shaft sits 0.942 m forward and 0.7955 m below the grip midpoint. It makes two full turns per cycle and keeps spinning as the operator pulls back.

The `Transport` wheel pair shares an axle 0.595 m forward and 0.8455 m below the grip midpoint. The wheels roll with the stroke at a contact radius of 0.118 m. Edit this axle separately from the tines.

## Build 42 bindings

The [push action](../../Fieldworks/42/media/AnimSets/player/actions/FW_PushPowerTiller.xml) attaches the [frame](../../Fieldworks/42/media/models_X/Static/FW_Held_PowerTiller.x) to `Bip01_Prop1` and the [tines](../../Fieldworks/42/media/models_X/Static/FW_Drive_PowerTiller.x) to `Bip01_Prop2`. The `FW_Wheel` events select the [rolling frame variants](../../Fieldworks/42/media/models_X/Static/FW_Roll_PowerTiller_1.x) for wheel travel independently of the tines motion. The separate [ground model](../../Fieldworks/42/media/models_X/WorldItems/FW_PowerTiller.fbx) uses a different placement origin.

Rebuild the push files from the repository root with `blender -b --factory-startup --python-exit-code 1 -P art/push_kits.py -- PowerTiller`. Blender reimports the FBXs to check their transforms. Character fit in Project Zomboid still needs a live playtest.
