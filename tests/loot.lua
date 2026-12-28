-- Run from the project root with a standalone Lua runtime.
package.path="Fieldworks/42/media/lua/shared/?.lua;"..package.path
local script = "Fieldworks/42/media/lua/server/Fieldworks_Loot.lua"
local client, merge = true, nil
function isClient() return client end
Events = { OnPreDistributionMerge = { Add = function(callback) merge = callback end } }

dofile(script)
assert(not merge, "clients must not register loot")

client = false
package.preload["Items/ProceduralDistributions"] = function()
    ProceduralDistributions = { list = {
        BarnTools = { items = { "Shovel", 2 } },
        GarageTools = { items = { "Fieldworks.BagMower", 1.5 } },
        GardenStoreTools = { items = {} },
        CrateFarming = { items = {} },
        CrateGardening = { items = {} },
        Unrelated = { items = {} },
    } }
end
dofile(script)
merge()
merge()
local pools = ProceduralDistributions.list
assert(#pools.Unrelated.items == 0)
assert(pools.BarnTools.items[1] == "Shovel" and pools.BarnTools.items[2] == 2)
assert(pools.GarageTools.items[2] == 1.5, "must preserve existing weights")

local seen = {}
for _, pool in pairs(pools) do
    local withinPool = {}
    assert(#pool.items % 2 == 0)
    for i = 1, #pool.items, 2 do
        local id, weight = pool.items[i], pool.items[i + 1]
        assert(not withinPool[id], "duplicate " .. id)
        assert(type(weight) == "number" and weight > 0)
        withinPool[id] = true
        seen[id] = true
    end
end
for _, id in ipairs({"PowerTiller", "BagMower", "WheelHoe", "BedRoller", "RowDibbler", "ChemicalInjector"}) do
    assert(seen["Fieldworks." .. id], "no loot for " .. id)
end
assert(not seen["Fieldworks.SprayLine"],"legacy sprinkler should not spawn")
-- Overhauls can remove a vanilla pool or replace it with a junk-only list.
pools.CrateFarming = nil
pools.CrateGardening = { junk = {} }
merge()
pools.BarnTools.items={}
SandboxVars={Fieldworks={LootMultiplier=0}}
merge()
assert(#pools.BarnTools.items==0)
SandboxVars.Fieldworks.LootMultiplier=2
merge()
assert(pools.BarnTools.items[2]==.30)
print("Fieldworks loot checks passed")
