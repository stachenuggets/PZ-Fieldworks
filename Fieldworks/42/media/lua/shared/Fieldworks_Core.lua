require "Fieldworks_Targets"
require "Fieldworks_Options"
require "Fieldworks_Gear"
require "Fieldworks_Text"
local F = Fieldworks

F.capacity = 16
F.types = {
    PowerTiller = { time=62, fuel=.040, noise=32 },
    BagMower    = { time=48, fuel=.025, noise=26 },
    WheelHoe    = { time=28, sound="RemovePlant" },
    BedRoller   = { time=24, till=96, sound="DropSoilFromSandBag" },
    RowDibbler  = { time=26, sound="SowSeeds" },
    SprayLine   = { time=96, sound="WaterCrops" }, -- existing water reels
    ChemicalInjector = { time=145, sound="WaterCrops" }
}
F.directions = { {-1,0}, {0,-1}, {1,0}, {0,1} }

function F.kind(item)
    if not item then return nil end
    local id = item:getType()
    if F.types[id] and item:getFullType() == "Fieldworks." .. id then return id end
end

function F.owned(player, item)
    if not player or player:isDead() or player:getVehicle() or not F.kind(item) then return nil end
    local inv = player:getInventory()
    local carried = inv:getItemById(item:getID())
    if carried and carried:getContainer() == inv and carried:getFullType() == item:getFullType() then
        return carried
    end
end

function F.bag(tool)
    return F.gear(tool).clippings
end

function F.cost(kind)
    if kind == "SprayLine" then return ZomboidGlobals.farmingFluidContainerMillilitresPerUse / 1000 end
    local fuel=F.types[kind] and F.types[kind].fuel
    return fuel and fuel*F.option("FuelMultiplier")
end

-- Never mix partial doses from different containers. Avoid blended fuel or water.
function F.supply(player, kind, seedType, countOnly)
    if kind == "ChemicalInjector" then return F.injectSupply(player,seedType,countOnly) end
    if kind == "Mulch" then
        local grass,items={},player:getInventory():getItems()
        for i=0,items:size()-1 do
            local it=items:get(i)
            if it:getFullType()=="Base.GrassTuft" then
                grass[#grass+1]=it
                if #grass==2 and not countOnly then return grass end
            end
        end
        if countOnly then return math.floor(#grass/2) end
        return nil
    end
    local need = F.cost(kind)
    if not need and kind ~= "RowDibbler" then return countOnly and 8 or true end
    local total = 0
    local list = kind == "RowDibbler" and F.seedList()
    local items = player:getInventory():getItems()
    for i=0,items:size()-1 do
        local it = items:get(i)
        local doses = 0
        if need then
            local fc = it:getFluidContainer()
            if fc and not fc:isMixture() and fc:getAmount() + .000001 >= need then
                if (kind == "SprayLine" and (fc:contains(Fluid.Water) or fc:contains(Fluid.TaintedWater)))
                        or (kind ~= "SprayLine" and fc:contains(Fluid.Petrol)) then
                    doses = math.floor((fc:getAmount()+.000001)/need)
                end
            end
        elseif it:getFullType() == seedType and F.seedType(it, list) then
            doses = 1
        end
        if doses > 0 and not countOnly then return it end
        total = total+doses
    end
    if countOnly then return total end
    return nil
end

function F.reachable(player, first)
    local here = player:getCurrentSquare()
    if not here or not first or here:getZ() ~= first:getZ() then return false end
    local dx, dy = math.abs(first:getX()-here:getX()), math.abs(first:getY()-here:getY())
    return dx <= 1 and dy <= 1 and ((dx == 0 and dy == 0) or not here:isSomethingTo(first))
end

function F.obstruction(player,sq,prev)
    if not sq or not sq:getFloor() then return "Unavailable" end
    if not sq:isOutside() then return "Inside" end
    if sq:HasTree() or sq:HasStairs() or sq:hasGrave() or sq:isVehicleIntersecting() then return "Blocked" end
    if prev and prev:isSomethingTo(sq) then return "Wall" end
    if (isServer() or isClient()) and SafeHouse.isSafeHouse(sq,player:getUsername(),true) then return "Safehouse" end
end

-- A row stops at the first physical obstruction. Unsuitable plots are gaps
-- inside the row. Both the cursor and authority run these checks independently.
function F.row(player, first, direction, length)
    local result, prev = {}, nil
    local v = F.directions[direction]
    if not first or not v or not player:getCurrentSquare()
            or first:getZ() ~= player:getCurrentSquare():getZ() then return result end
    for i=1,length do
        local sq = getCell():getGridSquare(first:getX()+(i-1)*v[1], first:getY()+(i-1)*v[2], first:getZ())
        local reason=F.obstruction(player,sq,prev)
        if reason then return result,reason end
        result[i], prev = sq, sq
    end
    return result
end

function F.validRequest(kind, direction, length)
    if kind=="ChemicalInjector" then return direction==1 and length==1 end
    return F.types[kind] ~= nil and F.directions[direction] ~= nil and
        (length == 1 or (kind == "SprayLine" and type(length)=="number" and length>=1 and length<=8 and length==math.floor(length))
        or (kind == "BagMower" and length == 0))
end

require "Fieldworks_Water"
require "Fieldworks_Injector"
require "Fieldworks_AutoInject"
