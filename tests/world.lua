-- Run from the project root with a standalone Lua runtime.
package.path = "Fieldworks/42/media/lua/shared/?.lua;Fieldworks/42/media/lua/server/?.lua;" .. package.path
local client, multiplayer, aboveGround = true, false, false
function isClient() return client end
function isServer() return multiplayer end
function instanceof(obj, class) return obj.class == class end
function getSandboxOptions()
    return { getOptionByName = function(_, name)
        assert(name == "PlaceDirtAboveground")
        return { getValue = function() return aboveGround end }
    end }
end
IsoFlagType = {canBeRemoved = "grass", vegitation = "weed", canBeCut = "bush"}
IsoPropertyType = {GRASS_FLOOR = "lawn"}
IsoObjectType = {tree = "tree"}
ItemTag = {IS_CUTTING = "cutting"}
Perks = {Farming = "farming"}
ISShovelGroundCursor = { GetDirtGravelSand = function(sq) return sq.soil end }
local player = { skill = 4 }
function player:getPerkLevel(perk) assert(perk == "farming") return self.skill end
function player:getOnlineID() return 82 end
function player:getPlayerNum() return 0 end

local function tile(name, props)
    local obj = { props = props or {}, data = { otherMod = "preserve" } }
    function obj:getSprite() return self end
    function obj:getName() return name end
    function obj:getType() return name end
    function obj:getProperties() return self end
    function obj:has(flag) return self.props[flag] end
    function obj:hasProperty(flag) return self:has(flag) end
    function obj:getModData() return self.data end
    return obj
end

local function square()
    local floor = tile("floor", {lawn = true, grass = true})
    local sq = { objects = {floor}, z = 0, soil = "dirt", lawn = true }
    function sq:getFloor() return floor end
    function sq:hasGrave() return self.grave end
    function sq:HasTree() return self.tree end
    function sq:HasStairs() return self.stairs end
    function sq:isVehicleIntersecting() return self.vehicle end
    function sq:getZ() return self.z end
    function sq:isFree(checkMoving) assert(checkMoving == false) return not self.busy end
    function sq:getObjects() return self.objects end
    function sq.objects:size() return #self end
    function sq.objects:get(idx) return self[idx + 1] end
    function sq:transmitRemoveItemFromSquare(obj)
        assert(obj ~= floor and not (self.plant and self.plant.obj == obj))
        for i, v in ipairs(self.objects) do
            if v == obj then table.remove(self.objects, i) return end
        end
        error("tried to remove an absent tile")
    end
    function sq:checkHaveGrass() return self.lawn end
    function sq:removeGrass() self.lawn = false end
    return sq
end

local system = {}
SFarmingSystem = { instance = system }
function system:getLuaObjectOnSquare(sq)
    assert(not isClient(), "client used the server farming system")
    return sq.plant
end
function system:changePlayer(who) assert(who == player) self.tilled = (self.tilled or 0) + 1 end
function system:hasWeeds(sq)
    for _, obj in ipairs(sq.objects) do
        if obj:hasProperty("bush") then return true end
    end
    return false
end
function system:plow(sq)
    assert(not sq.plant)
    local p = { state = "plow", obj = tile("crop", {weed = true}), saves = 0, waterLvl = 0 }
    function p:getIsoObject() return self.obj end
    function p:saveData() self.saves = self.saves + 1 end
    function p:isAlive() return not self.dead end
    function p:seed(crop, skill)
        assert(self.state == "plow")
        self.state, self.crop, self.skill = "seeded", crop, skill
        self:saveData()
    end
    function p:water(source, uses)
        assert(source == nil and uses == 1)
        self.waterLvl = math.min(100, self.waterLvl + 10)
        self:saveData()
    end
    sq.plant = p
    table.insert(sq.objects, p.obj)
end

local function item(name, class)
    local it = { class = class, fresh = true, hunger = -0.20 }
    function it:getFullType() return name end
    function it:isCooked() return self.cooked end
    function it:isRotten() return self.rotten end
    function it:isBurnt() return self.burnt end
    function it:isFresh() return self.fresh end
    function it:hasTag(tag) return tag == "cutting" and self.cutting end
    function it:getBaseHunger() return -0.2 end
    function it:getHungerChange() return self.hunger end
    return it
end

-- An MP client has previews but cannot import the mutating adapter.
require "Fieldworks_Targets"
dofile("Fieldworks/42/media/lua/server/Fieldworks_World.lua")
local F = Fieldworks
assert(not F.apply)
local preview = square()
local valid, cause = F.inspect("PowerTiller", preview, player)
assert(not valid and cause == "Unavailable")
local clientSystem = {}
CFarmingSystem = {instance = clientSystem}
function clientSystem:getLuaObjectOnSquare(sq)
    assert(isClient(), "server used the client farming system")
    -- Mirrors CGlobalObjectSystem:getLuaObjectAt in the installed build.
    if sq.plant then sq.plant:updateFromIsoObject() end
    return sq.plant
end
assert(F.inspect("PowerTiller", preview, player))
table.insert(preview.objects, tile("tall grass", {grass = true}))
assert(F.inspect("BagMower", preview, player) and #preview.objects == 2)
system:plow(preview)
local clientPlant = preview.plant
local data = clientPlant.obj:getModData()
function clientPlant:updateFromIsoObject()
    self.state, self.waterLvl = data.state, data.waterLvl
end
data.state = "plow"
assert(F.inspect("BedRoller", preview, player))
data.FieldworksRolled = true
valid, cause = F.inspect("BedRoller", preview, player)
assert(not valid and cause == "Rolled")
assert(F.inspect("RowDibbler", preview, player))
data.state, data.waterLvl = "seeded", 50
assert(F.inspect("SprayLine", preview, player))
assert(F.inspect("WheelHoe", preview, player))
data.waterLvl = 100
valid, cause = F.inspect("SprayLine", preview, player)
assert(not valid and cause == "Wet")
assert(F.inspect("ChemicalInjector",preview,player))
assert(clientPlant.saves == 0 and #preview.objects == 3)

client = false
require "Fieldworks_World"
assert(#F.seedList() == 0)
farming_vegetableconf = {props = {
    Carrots = {seedName = "Base.CarrotSeed"},
    Corn = {seedTypes = {"Base.CornSeed", "Base.Corn"}},
    Barley = {seedTypes = {"Base.BarleySeed"}, seedName = "Base.BarleySheaf"},
}}
local seeds = F.seedList()
assert(#seeds == 4 and seeds[1].crop == "Barley")
local seed = item("Base.CarrotSeed")
assert(F.seedType(seed, seeds) == "Carrots")
assert(not F.seedType(nil) and not F.seedType(item("Base.BarleySheaf")))
farming_vegetableconf.props.Rocket = {seedTypes = {"Extra.RocketSeed"}}
assert(F.seedType(item("Extra.RocketSeed")) == "Rocket")
local corn = item("Base.Corn", "Food")
assert(F.seedType(corn) == "Corn")
for _, condition in ipairs({"cooked", "rotten", "burnt"}) do
    corn[condition] = true
    assert(not F.seedType(corn))
    corn[condition] = false
end
corn.hunger = -0.17
assert(not F.seedType(corn))
corn.fresh = false
assert(F.seedType(corn) == "Corn")
corn.cutting = true
assert(not F.seedType(corn))
corn.cutting, corn.hunger = false, -0.1
assert(not F.seedType(corn))

local function reject(kind, sq, reason)
    local ok, err = F.inspect(kind, sq, player)
    assert(not ok and err == reason, kind .. " inspect " .. tostring(err))
    ok, err = F.apply(kind, sq, player, {}, seed)
    assert(not ok and err == reason, kind .. " apply " .. tostring(err))
end
local sq = square()
reject("PowerTiller", nil, "Unavailable")
reject("Invalid", sq, "Unknown")
local bare = square()
assert(F.apply("BedRoller", bare, player) and bare.plant and system.tilled == 1)
assert(not bare.plant.obj.data.FieldworksRolled)
assert(F.apply("BedRoller", bare, player) and bare.plant.obj.data.FieldworksRolled)
system.tilled = 0
reject("WheelHoe", sq, "Crop")
reject("BagMower", sq, "Grass")
for _, flag in ipairs({"grave", "stairs", "vehicle", "tree", "busy"}) do
    sq[flag] = true
    reject("PowerTiller", sq, "Blocked")
    sq[flag] = false
end
sq.soil = "gravel"
reject("PowerTiller", sq, "Soil")
reject("BedRoller", sq, "Soil")
sq.soil, sq.z = "dirt", 1
reject("PowerTiller", sq, "Soil")
aboveGround = true
assert(F.inspect("PowerTiller", sq, player))
aboveGround, sq.z = false, 0

local weed = tile("weed", {weed = true})
table.insert(sq.objects, weed)
table.insert(sq.objects, tile("grass1", {grass = true}))
table.insert(sq.objects, tile("grass2", {grass = true}))
assert(F.inspect("BagMower", sq, player) and #sq.objects == 4)
assert(F.apply("BagMower", sq, player))
assert(#sq.objects == 2 and sq.objects[2] == weed and sq.lawn)
reject("BagMower", sq, "Grass")
assert(F.apply("PowerTiller", sq, player))
assert(not sq.lawn and system.tilled == 1 and #sq.objects == 2)
reject("PowerTiller", sq, "Occupied")
reject("BagMower", sq, "Occupied")
reject("SprayLine", sq, "Crop")
assert(F.inspect("RowDibbler", sq, player))
local plant = sq.plant
assert(F.apply("BedRoller", sq, player))
assert(plant.obj.data.FieldworksRolled and plant.saves == 1)
reject("BedRoller", sq, "Rolled")
local ok, err = F.apply("RowDibbler", sq, player, {}, corn)
assert(not ok and err == "Seed" and plant.obj.data.FieldworksRolled)
assert(F.apply("RowDibbler", sq, player, {}, seed))
assert(plant.crop == "Carrots" and plant.skill == 5 and plant.owner == 0)
assert(not plant.obj.data.FieldworksRolled and plant.obj.data.otherMod == "preserve")
reject("RowDibbler", sq, "Furrow")
reject("BedRoller", sq, "Furrow")

plant.hasWeeds = true
table.insert(sq.objects, tile("blends_grassoverlays_01_17"))
assert(F.apply("WheelHoe", sq, player))
assert(#sq.objects == 2 and not plant.hasWeeds and plant.crop == "Carrots")
reject("WheelHoe", sq, "Weeds")
local bush = tile("brush", {weed = true, bush = true})
table.insert(sq.objects, bush)
table.insert(sq.objects, weed)
assert(F.apply("WheelHoe", sq, player))
assert(plant.hasWeeds and #sq.objects == 3 and sq.objects[3] == bush)

plant.waterLvl, plant.waterNeededMax = 67, 80
assert(F.apply("SprayLine", sq, player))
assert(plant.waterLvl == 77)
reject("SprayLine", sq, "Wet")
plant.waterLvl, plant.waterNeededMax = 95, nil
assert(F.apply("SprayLine", sq, player) and plant.waterLvl == 100)
reject("SprayLine", sq, "Wet")
-- Wet plants can still need treatment. Never treat an unknown, healthy,
-- already fertilized or incompatible plant, or change its saved revision.
local function untreated(mode,cause)
    local md,saves=plant.obj.data,plant.saves
    local revision=md.FWPlotRevision
    local changed,reason=F.apply("ChemicalInjector",sq,player,{},mode)
    assert(not changed and reason==cause and md.FWPlotRevision==revision and plant.saves==saves)
end
untreated("@other","NoTreatment")
untreated("@slugs","Unavailable")
plant.mildewLvl=0
untreated("@mildew","Healthy")
plant.fliesLvl=0/0
untreated("@insecticide","Unavailable")
plant.fertilizer=2
untreated("@fertilizer","Fertilized")
plant.obj.data.FWPlotVersion=2
untreated("@fertilizer","Unavailable")
plant.obj.data.FWPlotVersion=1
plant.dead = true
reject("SprayLine", sq, "Crop")
reject("ChemicalInjector",sq,"Crop")
plant.obj = nil
reject("SprayLine", sq, "Unavailable")
reject("ChemicalInjector",sq,"Unavailable")

local plain = square()
system:plow(plain)
assert(F.apply("RowDibbler", plain, player, {}, seed))
assert(plain.plant.skill == 4)
local other = square()
system:plow(other)
multiplayer, player.skill = true, 10
assert(F.apply("BedRoller", other, player))
assert(F.apply("RowDibbler", other, player, {}, seed))
assert(other.plant.owner == 82 and other.plant.skill == 10)
print("World adapter and seed checks passed")

-- Aphids are a separate native disease with their own spray.
do
    local bed=square()
    assert(F.apply("PowerTiller",bed,player) and F.apply("RowDibbler",bed,player,{},seed))
    local crop,used=bed.plant,0
    crop.aphidLvl=20
    crop.cureAphids=function(self,source,uses,skill)
        assert(source==nil and uses==1 and skill==player.skill)
        used=used+1
        self.aphidLvl=0
    end
    assert(F.apply("ChemicalInjector",bed,player,{},"@aphids") and used==1)
    local ok,why=F.apply("ChemicalInjector",bed,player,{},"@aphids")
    assert(not ok and why=="Healthy" and used==1)
end
