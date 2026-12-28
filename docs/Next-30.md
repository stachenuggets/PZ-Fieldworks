# Fieldworks 0.4.0 · 30 changes and their checks

All thirty changes below are implemented. Checks use simulated farms, Blender, decoded mod exports and read-only references to an installed Build 42. Live game behavior remains unverified.

## Plan and plant

| # | Change | Offline evidence |
| --- | --- | --- |
| 1 | Explain skipped plots and obstructions | Target rejection tests plus translated reasons |
| 2 | Estimate fuel, seed, grass, water and catcher space | Planner totals compared with server deductions |
| 3 | Drag or click two endpoints to draw straight rows | Native Lua cursor harness, four directions and length limits |
| 4 | Pick the near or far walking lane | Blocked routes and planted squares excluded |
| 5 | Resume an interrupted row during the session | Replan after cancellation and preserve completed slots |
| 6 | Space planting every one, two or three tiles | Slot checks on rotated rows with gaps |
| 7 | Alternate two seed types | Unequal supply counts and unusable seeds |
| 8 | Water toward a target in whole native doses | Crop maximums, partial bottles and a final capped dose |
| 9 | Connect a portable line to the nearest compatible barrel | Bounded path, walls, dry barrel, protected plots and competing requests |
| 10 | Spread two tufts per living crop | Hourly weed clearing, replacement crops and expiry at 72 hours by default |

[Planning tests](../tests/plan.lua) · [Resources and plots](../tests/resources.lua) · [Native farming adapter](../tests/world.lua)

## Maintain equipment

| # | Change | Offline evidence |
| --- | --- | --- |
| 11 | Fill, drain and estimate tank range | Fuel conservation across full and partial transfers |
| 12 | Apply wear after successful work | 1,000 simulated plots with varying ground and failures |
| 13 | Replace mower blades and tiller tines | New and worn parts, repair recipes and skill checks |
| 14 | Swap light and canvas catchers | Capacity, mass and rejection of a bag too small for current clippings |
| 15 | Salvage broken equipment | Material recovery bounded by inputs, emptying and protection checks |

[Gear tests](../tests/gear.lua) · [Parts and recipes](../tools/check_parts.py)

## Feedback and access

| # | Change | Offline evidence |
| --- | --- | --- |
| 16 | Summarize completed plots, gaps and stop reasons | Simulated server results and cancellations |
| 17 | Add symbols alongside cursor colors | [36 size and vision combinations](Fieldworks-Markers.png) |
| 18 | Save preferences by player and tool | Missing seeds, old preferences and separate players |
| 19 | Localize actions in English and Spanish | Matching keys and substitution counts |
| 20 | Ship an illustrated handbook with troubleshooting | [Handbook](Handbook.html) generated from all 13 recipes and checked for drift |

[Menu and cursor tests](../tests/client.lua) · [Marker checks](../tools/check_markers.py)

## Movement and sound

| # | Change | Offline evidence |
| --- | --- | --- |
| 21 | Tip and reseat the mower catcher | 52 decoded poses, hand contact and release on cancellation |
| 22 | Kneel, unspool the hose and place the sprinkler | 55 decoded poses, knee clearance and stake contact |
| 23 | Turn powered support wheels in the timed action | 32 event transitions per machine across three support axles. Maximum sampled rolling error under 9 mm |
| 24 | Show three stages of wear on held equipment | [Same-angle comparison](Fieldworks-Wear.png), texture dimensions and all model bindings |
| 25 | Separate machine start, running and stop cues | Six mono files, loop boundaries, peaks, registration and cleanup |

[Wheel motion](Fieldworks-Wheels.mp4) · [Service actions](Fieldworks-Service.mp4) · [Geometry and Lua event checks](../tools/check_wheels.py)

## Balance and reliability

| # | Change | Offline evidence |
| --- | --- | --- |
| 26 | Add seven host settings | Bounds, missing values, defaults, zero loot and doubled loot |
| 27 | Simulate usable loot | [Five distributions and five million seeded samples](Loot.md) |
| 28 | Recheck competing actions and reject repeats | Two players, changed crops, disconnected barrel, duplicate tokens and single debit |
| 29 | Version tool and furrow state | Legacy clippings and rolled flags, repeat migration, unknown schemas and unrelated data |
| 30 | Build and verify a clean release | [Release tool](../tools/release.py) tests the extracted runtime, then requires a named failure for a missing wheel pose |

## First live checks

Watch local wheel swaps at normal speed and fast-forward, then compare a second player's view. The remote action proxy may retain the initial wheel pose. Check sound transitions, survivors of different builds and interrupted timed actions. Confirm save and reload behavior for tank volume, mulch and rolled soil before evaluating balance on a live server.
