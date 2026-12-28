# Chemical Injector · CI-4

![Operator connects the brass fitting and selects a treatment](../../docs/ChemicalInjector.gif)

The CI-4 occupies 0.798 × 0.637 m, stands 0.493 m high and has 7,048 triangles. Four jugs feed a common manifold and one hose. The chipped enamel, timber runners, pressure gauge and threaded connector are part of the model. Numbers and colors identify the tanks even when the labels are small.

The jugs carry numbers only, because any tank can hold any supply:

| Supply | Target |
| --- | --- |
| Fertilizer | Living crop without fertilizer or compost |
| Mildew Spray | Mildew |
| Pest Flies Spray | Flies |
| Aphid Spray | Aphids |
| Slug Repellent | Slugs |

## Files

| File | Use |
| --- | --- |
| [ChemicalInjector.fbx](ChemicalInjector.fbx) | Grip-centred static model with independent connector and selector pivots |
| [ChemicalInjector.png](ChemicalInjector.png) | 1024 × 1024 painted atlas including decals, label numbers and dial |
| [ChemicalInjector_Icon.png](ChemicalInjector_Icon.png) | Transparent inventory icon, 32 × 32 |
| [ChemicalInjector_Character.fbx](ChemicalInjector_Character.fbx) | The original survivor on the 45-joint PZ-compatible rig |
| [ChemicalInjector_Equipment.fbx](ChemicalInjector_Equipment.fbx) | Fixed skid, sliding and twisting collar, and articulated lever |
| [Bob_FW_ConnectInjector.x](Bob_FW_ConnectInjector.x) | Actual 30 Hz Build 42 clip, including the two rigid prop channels |
| [ChemicalInjector.blend](ChemicalInjector.blend) | Editable assembly with survivor, camera and packed texture |

## Alignment

Set Blender to 60 fps and import both animated FBXs at the same scene origin with the animation offset at 0. Play frames 1–169 once for 2.8 seconds. The static FBX uses a pivot at the centre of the rubber hand guard. A dropped item has its origin centred at ground level. Blender works in metres with −Y forward and +Z up. FBX uses −Z forward and +Y up.

The connector slides 24 mm and turns 25 degrees. In the artist scene and equipment FBX the selector also turns 70 degrees. Build 42 has two hand props. The game clip keeps the controls on the fixed skid and animates the collar independently while the hand reaches for the selector. Remedy selection is functional through the menu.

## In the mod

Drop intact Iron Pipes on adjoining outdoor tiles alongside crops. Carry the injector and supplies. Right-click the inlet pipe and pick a treatment, or start from the injector to preview the run. The network can branch. Reach includes the final step from pipe to crop. Each successful treatment consumes one dose, up to eight plants per connection. Disconnecting a pipe interrupts stale work. With LiveWater and Live Water Management enabled, it can also be loaded, set by a sprinkler pipe and left to treat crops automatically.

## Rebuild

From the repository root, run `python art/injector_paint.py`, then run the Blender scripts `art/injector_model.py` and `art/injector_action.py` in that order. Use `python tools/check_injector_motion.py` for the game clip checks. Opening that checker through Blender also verifies the supplied animation pair against the editable scene.
