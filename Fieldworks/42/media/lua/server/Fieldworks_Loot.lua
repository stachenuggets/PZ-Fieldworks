if isClient() then return end
require "Fieldworks_Options"
require "Items/ProceduralDistributions"

-- Relative weights per roll. GardenStoreTools gives a vanilla garden hoe 2.
-- Add in a fixed order so reloads and merges keep existing loot indices stable.
local pools = {
    BarnTools = {
        "Fieldworks.PowerTiller", 0.15,
        "Fieldworks.WheelHoe", 0.30,
        "Fieldworks.BedRoller", 0.20,
        "Fieldworks.RowDibbler", 0.20,
    },
    GarageTools = {
        "Fieldworks.BagMower", 0.10,
        "Fieldworks.ChemicalInjector", 0.10,
    },
    GardenStoreTools = {
        "Fieldworks.PowerTiller", 0.10,
        "Fieldworks.BagMower", 0.15,
        "Fieldworks.WheelHoe", 0.40,
        "Fieldworks.ChemicalInjector", 0.30,
    },
    CrateFarming = {
        "Fieldworks.BedRoller", 0.15,
        "Fieldworks.RowDibbler", 0.20,
    },
    CrateGardening = {
        "Fieldworks.WheelHoe", 0.15,
        "Fieldworks.ChemicalInjector", 0.15,
    },
}

local function addEquipment()
    local multiplier = Fieldworks.option("LootMultiplier")
    if multiplier == 0 then return end
    for name, additions in pairs(pools) do
        local pool = ProceduralDistributions.list[name]
        if pool and pool.items then
            local items = pool.items
            local present = {}
            for i = 1, #items, 2 do present[items[i]] = true end
            for i = 1, #additions, 2 do
                if not present[additions[i]] then
                    table.insert(items, additions[i])
                    table.insert(items, additions[i + 1] * multiplier)
                end
            end
        end
    end
end

Events.OnPreDistributionMerge.Add(addEquipment)
