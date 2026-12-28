# Wheel Hoe · artist kit

![Wheel Hoe push and return, with a close view of the guide wheel](../../docs/WheelHoe.gif)

Open **[WheelHoe.blend](WheelHoe.blend)** to edit the survivor, handles and wheel together. The Blender scene uses metres, +Z up and −Y forward. The FBXs export with +Y up and −Z forward. Use the same import settings for both animation files. In Blender set the scene to 60 fps and the FBX animation offset to 0.

| File | Purpose |
| --- | --- |
| [WheelHoe.fbx](WheelHoe.fbx) | Static hoe with the origin midway between the hand grips. The guide wheel has its own axle pivot. |
| [WheelHoe.png](WheelHoe.png) | 256 × 512 RGB atlas for the supplied UVs. Keep it next to the FBX. |
| [WheelHoe_Icon.png](WheelHoe_Icon.png) | 32 × 32 RGBA inventory icon with transparency. |
| [WheelHoe_Character.fbx](WheelHoe_Character.fbx) | Original survivor mannequin with the 45-bone Project Zomboid compatible action rig. No equipment mesh. |
| [WheelHoe_Equipment.fbx](WheelHoe_Equipment.fbx) | Animated handles and wheel, synchronized to the character. No character mesh. |
| [Bob_FW_PushWheelHoe.x](Bob_FW_PushWheelHoe.x) | The actual Build 42 action clip. Includes both prop tracks, sampled at 30 Hz. |

## Alignment

Import both animated FBXs at the scene origin and play frames **1–48 at 60 fps**. The last exported key at frame 49 repeats frame 1 to close the 0.8 second cycle. The two files share world motion. Parenting the already animated FBX to the character a second time doubles the translation.

In Blender the grips are 0.501 m apart. In the static model the wheel centre is 1.3605 m forward and 0.7975 m below the grip midpoint. The contact radius is 0.169 m. The orange spoke and guide wheel follow the signed travel of the handles on both strokes.

## Build 42 bindings

The in-game action attaches [the frame](../../Fieldworks/42/media/models_X/Static/FW_Held_WheelHoe.x) to `Bip01_Prop1` and [the wheel](../../Fieldworks/42/media/models_X/Static/FW_Drive_WheelHoe.x) to `Bip01_Prop2`. The game uses the [action XML](../../Fieldworks/42/media/AnimSets/player/actions/FW_PushWheelHoe.xml) and the DirectX clip. The FBXs are for editing and interchange. The separate [ground model](../../Fieldworks/42/media/models_X/WorldItems/FW_WheelHoe.fbx) has a different placement origin.

Rebuild from the repository root with `blender -b --factory-startup --python-exit-code 1 -P art/wheelhoe_kit.py`. The exporter reimports each FBX to check the transforms. Project Zomboid character fit still needs a live playtest.
