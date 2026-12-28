# Fieldworks loot odds

Each row models **1,000,000 containers** already assigned to that list. The percentage is the chance of at least one usable Fieldworks tool in one container. A visit to a building may include several eligible containers or none.

The **supplied** player has the appropriate fuel, seed or treatment supplies. The **empty inventory** player can start work without any supplies. Both have a valid target and enough carrying capacity.

| Container | Rolls | Supplied, exact | Supplied, simulated | Empty inventory, exact | Empty inventory, simulated |
| --- | ---: | ---: | ---: | ---: | ---: |
| Garage | 4 | 0.797% | 0.793% | 0.000% | 0.000% |
| Farm barn | 4 | 3.424% | 3.413% | 2.022% | 2.011% |
| Garden store | 4 | 3.811% | 3.833% | 1.590% | 1.594% |
| Farming crate | 4 | 1.431% | 1.417% | 0.638% | 0.620% |
| Gardening crate | 4 | 1.273% | 1.278% | 0.638% | 0.649% |

The best supplied odds come from **garden store** containers. With an empty inventory, **farm barn** containers have the best odds.

## Where the rates come from

The ready label marks tools that work with an empty inventory. The simulator calls the mod's loot merge, condition and supply checks using fresh items. A newly found powered machine has an empty tank.

| Distribution | Native entries | Expected native hits | Fieldworks weights per roll |
| --- | ---: | ---: | --- |
| GarageTools | 70 | 11.69 | BagMower 0.1, ChemicalInjector 0.1 |
| BarnTools | 44 | 12.58 | PowerTiller 0.15, WheelHoe 0.3 (ready), BedRoller 0.2 (ready), RowDibbler 0.2 |
| GardenStoreTools | 20 | 5.00 | PowerTiller 0.1, BagMower 0.15, WheelHoe 0.4 (ready), ChemicalInjector 0.3 |
| CrateFarming | 120 | 14.60 | BedRoller 0.15 (ready), RowDibbler 0.2 |
| CrateGardening | 94 | 12.49 | WheelHoe 0.15 (ready), ChemicalInjector 0.15 |

## Assumptions and limits

- Fieldworks LootMultiplier is **1**. Roll count, category and location multipliers are 1. The zombie density bonus is zero.
- Each normal entry gets an independent check on every roll. For weight *w*, a hit requires a random integer from 0 through 9,999 to fall below 100 times *w*. Single precision matters. A weight of 0.15 yields a threshold of 15.000001, so 16 integers qualify.
- For each tool the miss probability is (1 - hit probability) raised to the roll count. Multiplying all miss probabilities and subtracting from one gives the exact rate in this model.
- Native hits use the installed weights and show expected item successes before capacity checks. They do not dilute the mod entries. The simulation draws only the Fieldworks checks. It excludes junk, other mods, space limits, room selection, looting history and respawns. Crowded containers can have lower odds.

Reproduce with Python, NumPy and Lupa using seed 42027 (PCG64). The tool reads the installed ProceduralDistributions.lua and runs the mod's Fieldworks_Loot.lua offline.

    python tools/loot.py --game "PATH_TO_PROJECTZOMBOID" --check
