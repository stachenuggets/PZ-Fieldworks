if isClient() then return end
require "Fieldworks_Targets"
require "Fieldworks_Injector"
local F = Fieldworks

require "Fieldworks_Options"
local function mulchTable()
    return ModData.getOrCreate("FieldworksMulchedPlots")
end

local function layer(square,obj)
    local x,y,z=square:getX(),square:getY(),square:getZ()
    local expiry=getGameTime():getWorldAgeHours()+F.option("MulchHours")
    obj:getModData().FWMulchUntil=expiry
    mulchTable()[x..","..y..","..z]={x,y,z,expiry}
end

-- Revisit only treated plots. A replacement plant has a new iso object and
-- cannot inherit an old mulch layer. Unloaded plots cost no object scans.
function F.tendMulch()
    local now=getGameTime():getWorldAgeHours()
    local active=mulchTable()
    for id,loc in pairs(active) do
        if type(loc)~="table" or type(loc[4])~="number" or loc[4]<=now then
            active[id]=nil
        else
            local square=getCell():getGridSquare(loc[1],loc[2],loc[3])
            if square then
                local system=SFarmingSystem.instance
                local p=system:getLuaObjectOnSquare(square)
                local obj=p and p:getIsoObject()
                if not obj or p.state~="seeded" or not p:isAlive() or not F.mulched(obj) then
                    active[id]=nil
                else
                    local work=F.target("WheelHoe",square)
                    if work then
                        for _,o in ipairs(work.cover) do square:transmitRemoveItemFromSquare(o) end
                        p.hasWeeds=system:hasWeeds(square)
                        p:saveData()
                    end
                end
            end
        end
    end
end
if Events and Events.EveryHours then Events.EveryHours.Add(F.tendMulch) end

-- Caller handles range, inventory and resource costs.
function F.apply(kind, square, player, tool, seedItem, doses)
    local work, reason = F.target(kind, square)
    if not work then return false, reason end
    local plant = work.plant
    local crop
    if kind=="RowDibbler" then
        crop=F.seedType(seedItem)
        if not crop then return false,"Seed" end
    elseif kind=="ChemicalInjector" then
        -- The service action passes its selected remedy in the treatment slot.
        local issue=F.injectIssue(plant,seedItem)
        if issue then return false,issue end
    end
    if work.object then F.migratePlot(work.object,true) end
    if work.cover then
        for _, obj in ipairs(work.cover) do
            square:transmitRemoveItemFromSquare(obj)
        end
    end
    if kind == "PowerTiller" or (kind == "BedRoller" and not plant) then
        if work.floor:getProperties():has(IsoPropertyType.GRASS_FLOOR) and square:checkHaveGrass() then
            square:removeGrass()
        end
        work.system:plow(square)
        work.system:changePlayer(player)
    elseif kind == "WheelHoe" or kind=="Mulch" then
        if kind=="Mulch" then layer(square,work.object) end
        -- Leave the penalty intact if harder-to-clear weeds remain.
        plant.hasWeeds = work.system:hasWeeds(square)
        plant:saveData()
    elseif kind == "BedRoller" then
        -- The flag lives on the furrow, so clearing the plot discards it.
        work.object:getModData().FieldworksRolled = true
        plant:saveData()
    elseif kind == "RowDibbler" then
        local skill = player:getPerkLevel(Perks.Farming)
        if work.rolled then skill = math.min(10, skill + 1) end
        work.object:getModData().FieldworksRolled = nil
        plant.owner = isServer() and player:getOnlineID() or player:getPlayerNum()
        -- Native sowing handles health, season, sprite, growth and replication.
        plant:seed(crop, skill)
    elseif kind == "SprayLine" then
        plant:water(nil, doses or 1)
    elseif kind == "ChemicalInjector" then
        -- Native methods own the growth bonus, disease levels, fly effects
        -- and crop replication. The caller consumes one synced use on success.
        local skill=player:getPerkLevel(Perks.Farming)
        if seedItem=="@fertilizer" then
            plant:fertilize({compost=false,skill=skill})
        elseif seedItem=="@mildew" then
            plant:cureMildew(nil,1,skill)
        elseif seedItem=="@insecticide" then
            plant:cureFlies(nil,1,skill)
        elseif seedItem=="@slugs" then
            plant:cureSlugs(nil,1,skill)
        elseif seedItem=="@aphids" then
            plant:cureAphids(nil,1,skill)
        end
    end
    if work.object and work.object.transmitModData then work.object:transmitModData() end
    return true, nil
end
