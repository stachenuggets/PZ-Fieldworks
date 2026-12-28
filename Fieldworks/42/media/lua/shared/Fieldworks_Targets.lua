require "Fieldworks_Seeds"
local F = Fieldworks

function F.plotRevision(md)
    local n=md.FWPlotRevision
    if type(n)=="number" and n>=0 and n<2147483647 then return math.floor(n) end
    return 0
end

function F.migratePlot(obj,changed)
    local md=obj:getModData()
    if type(md.FWPlotVersion)=="number" and md.FWPlotVersion>1 then return false end
    md.FWPlotVersion=1
    md.FWPlotRevision=(F.plotRevision(md)+(changed and 1 or 0))%2147483647
    if md.FieldworksRolled~=true then md.FieldworksRolled=nil end
    if type(md.FWMulchUntil)~="number" or md.FWMulchUntil-md.FWMulchUntil~=0 then md.FWMulchUntil=nil end
    return true
end

function F.mulched(obj)
    local expiry=obj:getModData().FWMulchUntil
    return type(expiry)=="number" and expiry-expiry==0 and expiry>getGameTime():getWorldAgeHours()
end

-- Only ISRemoveGrass targets produce clippings. The hoe and tiller can
-- additionally lift loose ground cover, but never cut trees, vines, shrubs,
-- the crop itself or the supporting floor.
local function groundCover(square, floor, cropObject, mowing)
    local objects, result = square:getObjects(), {}
    for index = objects:size() - 1, 0, -1 do
        local obj = objects:get(index)
        if obj and obj ~= floor and obj ~= cropObject and obj:getType() ~= IsoObjectType.tree
                and obj:getSprite() and not obj:hasProperty(IsoFlagType.canBeCut) then
            local name = obj:getSprite():getName() or ""
            if obj:hasProperty(IsoFlagType.canBeRemoved) or
                    (not mowing and (obj:hasProperty(IsoFlagType.vegitation)
                    or name:find("^blends_grassoverlays"))) then
                result[#result + 1] = obj
            end
        end
    end
    return result
end

-- Resolve the live square and its actual native objects again on completion.
-- A previous inspection does not reserve a furrow or authorize a change.
function F.target(kind, square)
    local farming
    if isClient() then
        farming = CFarmingSystem
    else
        farming = SFarmingSystem
    end
    local system = farming and farming.instance
    if not system or not square then return nil, "Unavailable" end
    local floor = square:getFloor()
    if not floor or square:hasGrave() or square:HasTree() or square:HasStairs()
            or square:isVehicleIntersecting() then return nil, "Blocked" end

    -- CGlobalObjectSystem:getLuaObjectAt refreshes the client plant from
    -- its iso object during this lookup, even for subsequent inspections.
    local plant = system:getLuaObjectOnSquare(square)
    local object = plant and plant:getIsoObject()
    if plant and not object then return nil, "Unavailable" end
    if object then
        local version=object:getModData().FWPlotVersion
        if type(version)=="number" and version>1 then return nil,"Unavailable" end
    end
    local work = { system = system, floor = floor, plant = plant, object = object }

    -- On bare ground the roller is the quiet, fuel-free tiller. On a furrow it
    -- prepares the bed instead.
    local tilling = kind == "PowerTiller" or (kind == "BedRoller" and not plant)
    if tilling or kind == "BagMower" then
        if plant then return nil, "Occupied" end
        if not square:isFree(false) then return nil, "Blocked" end
        if tilling then
            if square:getZ() ~= 0 and not getSandboxOptions():getOptionByName("PlaceDirtAboveground"):getValue() then
                return nil, "Soil"
            end
            if not ISShovelGroundCursor or ISShovelGroundCursor.GetDirtGravelSand(square) ~= "dirt" then
                return nil, "Soil"
            end
        end
        work.cover = groundCover(square, floor, nil, kind == "BagMower")
        if kind == "BagMower" and #work.cover == 0 then return nil, "Grass" end
    elseif kind == "BedRoller" or kind == "RowDibbler" then
        if not plant or plant.state ~= "plow" then return nil, "Furrow" end
        work.rolled = object:getModData().FieldworksRolled == true
        if kind == "BedRoller" and work.rolled then return nil, "Rolled" end
    elseif kind == "WheelHoe" or kind == "SprayLine" or kind == "Mulch" or kind=="ChemicalInjector" then
        if not plant or plant.state ~= "seeded" or not plant:isAlive() then return nil, "Crop" end
        -- Treatment eligibility depends on the selected remedy, not hydration.
        if kind=="ChemicalInjector" then return work end
        if kind == "Mulch" then
            if F.mulched(object) then return nil,"Mulched" end
            work.cover = groundCover(square, floor, object, false)
        elseif kind == "WheelHoe" then
            work.cover = groundCover(square, floor, object, false)
            if #work.cover == 0 then return nil, "Weeds" end
        else
            local level, limit = plant.waterLvl, plant.waterNeededMax or 100
            if type(level) ~= "number" or type(limit) ~= "number" then return nil, "Unavailable" end
            if level >= 100 or math.min(100, level + 10) > limit then return nil, "Wet" end
        end
    else
        return nil, "Unknown"
    end
    return work
end

function F.inspect(kind, square, player)
    local work, reason = F.target(kind, square)
    return work ~= nil, reason
end
