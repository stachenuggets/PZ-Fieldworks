Fieldworks = Fieldworks or {}
local F = Fieldworks

-- Resolve at action/menu time so that crop mods can finish registering first.
-- When seedTypes exists the seedName can be the harvested vegetable, which
-- is not necessarily plantable (e.g. bell peppers).
function F.seedList()
    local list, crops = {}, farming_vegetableconf and farming_vegetableconf.props
    if not crops then return list end
    for crop, props in pairs(crops) do
        if type(crop) == "string" and type(props) == "table" then
            local types = props.seedTypes or { props.seedName }
            if type(types) == "table" then
                for _, fullType in ipairs(types) do
                    if type(fullType) == "string" and fullType ~= "" then
                        list[#list + 1] = { crop = crop, fullType = fullType }
                    end
                end
            end
        end
    end
    table.sort(list, function(a, b)
        if a.crop == b.crop then return a.fullType < b.fullType end
        return a.crop < b.crop
    end)
    return list
end

-- ISFarmingMenu allows intact produce and fresh cuttings as well as seeds.
-- Use the same food checks on the server, even if the client already did so.
function F.seedType(item, list)
    if not item then return nil end
    local fullType = item:getFullType()
    for _, entry in ipairs(list or F.seedList()) do
        if entry.fullType == fullType then
            if instanceof(item, "Food") then
                if item:isRotten() or item:isCooked() or item:isBurnt() then return nil end
                local fresh = item:isFresh()
                if not fresh and item:hasTag(ItemTag.IS_CUTTING) then return nil end
                local minimum = math.abs(item:getBaseHunger()) * (fresh and 1 or 0.75)
                if math.abs(item:getHungerChange()) < minimum then return nil end
            end
            return entry.crop
        end
    end
    return nil
end
