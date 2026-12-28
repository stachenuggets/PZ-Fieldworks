-- Run from the project root in a fresh Lua 5.1 interpreter.
-- Test the request and completion code against a small, mutable world.
-- Native farming interactions and seed classification live in tests/world.lua.
package.path = "Fieldworks/42/media/lua/shared/?.lua;Fieldworks/42/media/lua/server/?.lua;" .. package.path
package.loaded.Fieldworks_Targets, package.loaded.Fieldworks_World = true, true
Fieldworks = {}
local F = Fieldworks
local server, client = true, false
function isServer() return server end
function isClient() return client end
Fluid = { Water = "clean", TaintedWater = "tainted", Petrol = "gas" }
ZomboidGlobals = { farmingFluidContainerMillilitresPerUse = 125 }

local function list()
    local t = {}
    function t:size() return #self end
    function t:get(i) assert(i >= 0 and i < #self) return self[i + 1] end
    return t
end

local function square(x, y, z)
    local s = { x = x, y = y, z = z or 0 }
    function s:getX() return self.x end
    function s:getY() return self.y end
    function s:getZ() return self.z end
    function s:getFloor() return not self.noFloor end
    function s:isOutside() return not self.indoors end
    function s:HasTree() return self.tree end
    function s:HasStairs() return self.stairs end
    function s:hasGrave() return self.grave end
    function s:isVehicleIntersecting() return self.car end
    function s:isSomethingTo(other) return self.wallTo == other end
    return s
end

local grid, player, inv, tool, first, log
function getCell() return grid end
SafeHouse = { isSafeHouse = function(sq, username, checkAccess)
    assert(username == "Pat" and checkAccess == true)
    return sq.protected
end }

local nextID = 0
local function carry(fullType)
    nextID = nextID + 1
    local item = { id = nextID, container = inv, data = {} }
    function item:getType() return fullType:match("%.(.+)$") end
    function item:getFullType() return fullType end
    function item:getID() return self.id end
    function item:getContainer() return self.container end
    function item:getModData() return self.data end
    function item:getFluidContainer() return self.fluid end
    table.insert(inv.items, item)
    return item
end

local function fluid(kind, litres, mixture)
    local item = carry("Base.Bottle")
    local fc = { amount = litres }
    function fc:isMixture() return mixture end
    function fc:contains(value) return value == kind end
    function fc:getAmount() return self.amount end
    function fc:adjustAmount(value)
        assert(value >= 0 and value < self.amount and item.container == inv)
        self.amount = value
        log.doses = log.doses + 1
    end
    item.fluid = fc
    return item
end

local function reset(kind)
    server, client = true, false
    log = { changed = {}, doses = 0, synced = {}, bags = 0, noises = {}, grass = 0, removed = {} }
    grid = {}
    for x = -8, 8 do
        grid[x] = {}
        for y = -8, 8 do grid[x][y] = square(x, y) end
    end
    function grid:getGridSquare(x, y, z)
        if z == 0 and self[x] then return self[x][y] end
    end
    first = grid[0][0]
    player = { here = grid[-1][0] }
    function player:getCurrentSquare() return self.here end
    function player:getInventory() return inv end
    function player:getUsername() return "Pat" end
    function player:isDead() return self.dead end
    function player:getVehicle() return self.vehicle end
    inv = { items = list() }
    function inv:getItems() return self.items end
    function inv:getItemById(id)
        for _, it in ipairs(self.items) do if it.id == id then return it end end
    end
    function inv:Remove(it)
        for i, held in ipairs(self.items) do
            if held == it then
                table.remove(self.items, i)
                it.container = nil
                return
            end
        end
        error("removed an item twice")
    end
    function inv:AddItems(name, count)
        assert(name == "Base.GrassTuft" and count > 0 and count <= F.capacity)
        if self.failAdd then return nil end
        local added = list()
        for i = 1, math.min(count, self.limit or count) do added[i] = carry(name) end
        return added
    end
    tool = carry("Fieldworks." .. kind)
end

function syncItemFields(who, it)
    assert(who == player and it.container == inv and it.fluid)
    table.insert(log.synced, it)
end
function syncItemModData(who, it)
    assert(who == player and it == tool and it.container == inv)
    log.bags = log.bags + 1
end
function sendAddItemsToContainer(container, items)
    assert(container == inv and items:size() > 0)
    log.grass = log.grass + items:size()
end
function sendRemoveItemFromContainer(container, it)
    assert(container == inv and not inv:getItemById(it.id))
    table.insert(log.removed, it)
end
function addSound(who, x, y, z, radius, volume)
    assert(who == player and grid:getGridSquare(x, y, z) == log.changed[#log.changed])
    assert(radius == volume)
    table.insert(log.noises, radius)
end

function F.target(kind,sq) if not sq.unsuitable then return {plant={waterLvl=0}} end end
local crops = {}
function F.seedList() return crops end
function F.seedType(item, available) assert(available == crops) return item.crop end
function F.apply(kind, sq, who, held, seed)
    assert(who == player and held == tool and kind == F.kind(tool))
    if kind == "RowDibbler" then
        assert(seed and seed.crop and seed.container == inv)
    else
        assert(seed == nil)
    end
    if sq.unsuitable or (sq.needs and sq.needs ~= kind) then return false end
    table.insert(log.changed, sq)
    sq.seed = seed
    return true
end

client, server = true, false
dofile("Fieldworks/42/media/lua/server/Fieldworks_Work.lua")
assert(not F.work, "a client loaded the mutation handler")
client, server = false, true
require "Fieldworks_Work"

local function mutations()
    return #log.changed + log.doses + #log.synced + log.bags + #log.noises + log.grass + #log.removed
end
local function reject(...)
    local before, count, bag = mutations(), #inv.items, tool.data.FWClippings
    assert(F.work(player, ...) == false, "accepted invalid work")
    assert(before == mutations() and count == #inv.items and bag == tool.data.FWClippings,
           "failed action changed state")
end
local function remaining(it, amount)
    assert(math.abs(it.fluid.amount - amount) < 1e-7, "incorrect fluid charge")
end

-- Only the actual carried item can authorize work. Dropping, moving or
-- replacing it between preview and completion invalidates the request.
reset("BedRoller")
assert(F.owned(player, tool) == tool)
reject(nil, first, 3, 1)
reject(carry("Other.BedRoller"), first, 3, 1)
reject(carry("Fieldworks.Unknown"), first, 3, 1)
first.needs = "WheelHoe"
reject(tool, first, 3, 1)
first.needs = "BedRoller"
player.dead = true
reject(tool, first, 3, 1)
player.dead, player.vehicle = false, {}
reject(tool, first, 3, 1)
player.vehicle, tool.container = nil, {}
reject(tool, first, 3, 1)
tool.container = inv
inv:Remove(tool)
reject(tool, first, 3, 1)
carry("Fieldworks.WheelHoe").id = tool.id
reject(tool, first, 3, 1)

reset("WheelHoe")
reject(tool, nil, 3, 1)
player.here = nil
reject(tool, first, 3, 1)
player.here = square(0, 0, 1)
reject(tool, first, 3, 1)
player.here = grid[-2][0]
reject(tool, first, 3, 1)
player.here = grid[-1][-1]
player.here.wallTo = first
reject(tool, first, 3, 1)
player.here.wallTo = nil
assert(F.work(player, tool, first, 3, 1))
player.here = first
assert(F.work(player, tool, first, 3, 1))
assert(#log.changed == 2 and mutations() == 4)

-- Exact request whitelist, including the mower's inventory-only operation.
for kind in pairs(F.types) do
    for n = -1, 10 do
        local allowed = n == 1 or (kind == "BagMower" and n == 0)
                        or (kind == "SprayLine" and n >= 1 and n <= 8)
        assert(F.validRequest(kind, 1, n) == allowed)
    end
end
reset("SprayLine")
fluid(Fluid.Water, 2)
for _, dir in ipairs({0, -1, 1.5, 5, "3", false}) do reject(tool, first, dir, 4) end
for _, n in ipairs({-1, 0, 2.5, 4.5, 7.1, 9, 999999, "4"}) do reject(tool, first, 3, n) end
reject(tool, first, nil, 1)
reject(tool, first, 1, nil)
for dir, step in ipairs({{-1,0}, {0,-1}, {1,0}, {0,1}}) do
    reset("SprayLine")
    local water = fluid(Fluid.Water, 1.125)
    assert(F.supply(player, "SprayLine", nil, true) == 9)
    assert(F.work(player, tool, first, dir, 8))
    assert(#log.changed == 8 and log.doses == 8 and #log.synced == 8)
    for i, sq in ipairs(log.changed) do
        assert(sq == grid[(i-1)*step[1]][(i-1)*step[2]])
    end
    remaining(water, .125)
    assert(F.supply(player, "SprayLine", nil, true) == 1)
end

-- Physical obstructions stop the line, even when more plants lie beyond.
for _, flag in ipairs({"noFloor", "indoors", "tree", "stairs", "grave", "car", "protected", "wall", "missing"}) do
    reset("SprayLine")
    local water = fluid(Fluid.Water, 1)
    if flag == "wall" then grid[1][0].wallTo = grid[2][0]
    elseif flag == "missing" then grid[2][0] = nil
    else grid[2][0][flag] = true end
    assert(F.work(player, tool, first, 3, 8), flag)
    assert(#log.changed == 2 and log.changed[2] == grid[1][0] and log.doses == 2, flag)
    remaining(water, .75)
end
reset("SprayLine")
local water = fluid(Fluid.Water, 1)
assert(#F.row(player, first, 3, 4) == 4)
first.protected = true
reject(tool, first, 3, 4)
server, client = false, true
assert(#F.row(player, first, 3, 4) == 0)
client = false
assert(#F.row(player, first, 3, 4) == 4)
server = true
grid[0][0] = nil
reject(tool, first, 3, 4)
grid[0][0] = square(0, 0)
grid[0][0].unsuitable = true
reject(tool, first, 3, 1)
remaining(water, 1)

-- No blending, pooling partial doses, watering gaps or overdrawing stock.
reset("SprayLine")
local petrol = fluid(Fluid.Petrol, 1)
local blend = fluid(Fluid.Water, 1, true)
local low1, low2 = fluid(Fluid.Water, .1), fluid(Fluid.TaintedWater, .1)
assert(F.supply(player, "SprayLine", nil, true) == 0)
reject(tool, first, 3, 4)
local dirty = fluid(Fluid.TaintedWater, .125)
water = fluid(Fluid.Water, .2)
assert(F.supply(player, "SprayLine", nil, true) == 2)
grid[1][0].unsuitable = true
assert(F.work(player, tool, first, 3, 4))
assert(#log.changed == 2 and log.changed[1] == first and log.changed[2] == grid[2][0])
assert(log.doses == 2 and #log.synced == 2 and log.synced[1] == dirty and log.synced[2] == water)
remaining(petrol, 1) remaining(blend, 1) remaining(low1, .1) remaining(low2, .1)
remaining(dirty, 0) remaining(water, .075)
reject(tool, first, 3, 4)

reset("PowerTiller")
fluid(Fluid.Water, 1)
fluid(Fluid.Petrol, 1, true)
fluid(Fluid.Petrol, .039)
reject(tool, first, 3, 1)
petrol = fluid(Fluid.Petrol, .04)
assert(F.supply(player, "PowerTiller") == petrol)
inv:Remove(petrol)
reject(tool, first, 3, 1)
petrol = fluid(Fluid.Petrol, .04)
first.unsuitable = true
reject(tool, first, 3, 1)
remaining(petrol, .04)
first.unsuitable = false
assert(F.work(player, tool, first, 3, 1))
assert(log.noises[1] == 32 and log.synced[1] == petrol and log.doses == 1)
remaining(petrol, 0)

reset("BagMower")
assert(F.capacity == 16 and F.bag(tool) == 0)
reject(tool, nil, 1, 0)
petrol = fluid(Fluid.Petrol, .25)
assert(F.supply(player, "BagMower", nil, true) == 10)
first.unsuitable = true
reject(tool, first, 1, 1)
first.unsuitable = false
for i = 1, 8 do
    assert(F.work(player, tool, grid[i-1][0], 3, 1))
    assert(F.bag(tool) == i*2 and log.bags == i and log.noises[i] == 26)
    player.here = grid[i-1][0]
end
reject(tool, grid[8][0], 3, 1)
remaining(petrol, .05)
inv.failAdd = true
reject(tool, nil, 3, 0)
inv.failAdd, inv.limit = false, 0
reject(tool, nil, 3, 0)
inv.limit = 1
assert(F.work(player, tool, nil, 3, 0) and log.grass == 1 and F.bag(tool) == 15)
reject(tool, grid[8][0], 3, 1)
inv.limit = nil
assert(F.work(player, tool, nil, 3, 0))
assert(log.grass == 16 and F.bag(tool) == 0 and log.bags == 10 and #inv.items == 18)
assert(#log.noises == 8 and log.doses == 8 and #log.synced == 8)
reject(tool, nil, 3, 0)
remaining(petrol, .05)

-- Consume only the selected, still-plantable seed after a successful sow.
reset("RowDibbler")
local corn = carry("Base.CornSeed")
corn.crop = "Corn"
local seed = carry("Base.BeanSeed")
local chosen = seed:getFullType()
reject(tool, first, 3, 1, nil)
reject(tool, first, 3, 1, "Base.Other")
reject(tool, first, 3, 1, chosen)
seed.crop = "Beans"
assert(F.supply(player, "RowDibbler", chosen) == seed)
seed.crop = nil
reject(tool, first, 3, 1, chosen)
local fresh = carry(chosen)
fresh.crop = "Beans"
assert(F.supply(player, "RowDibbler", chosen, true) == 1)
first.unsuitable = true
reject(tool, first, 3, 1, chosen)
first.unsuitable = false
assert(F.work(player, tool, first, 3, 1, chosen))
assert(first.seed == fresh and #log.removed == 1 and log.removed[1] == fresh)
assert(corn.container == inv and seed.container == inv and not fresh.container)
assert(F.supply(player, "RowDibbler", chosen, true) == 0)
reject(tool, first, 3, 1, chosen)

-- A connector is a fixed-size, server-resolved batch, never a client row.
reset("ChemicalInjector")
assert(F.validRequest("ChemicalInjector",1,1))
assert(F.supply(player,"ChemicalInjector","@unknown",true)==0)
local remedy=carry("Base.Fertilizer")
function remedy:getCurrentUses() return self.uses end
remedy.uses=0
assert(not F.supply(player,"ChemicalInjector","@fertilizer"))
remedy.uses=3
remedy.container={}
assert(F.supply(player,"ChemicalInjector","@fertilizer",true)==0)
remedy.container=inv
assert(F.supply(player,"ChemicalInjector","@fertilizer",true)==3)
reject(tool,first,2,1,"@fertilizer",0,"carry","bad-direction","fake")
reject(tool,first,1,8,"@fertilizer",0,"carry","bad-length","fake")
reject(tool,first,1,1,"@fertilizer",70,"carry","water-target","fake")
reject(tool,first,1,1,"@fertilizer",0,"barrel","wrong-source","fake")
reject(tool,first,1,1,"@fertilizer",0,"carry",nil,"fake")
reject(tool,first,1,1,"@fertilizer",0,"carry","no-snapshot")
reject(tool,first,1,1,"@unknown",0,"carry","unknown","fake")
reject(tool,grid[4][0],1,1,"@fertilizer",0,"carry","far","fake")
assert(remedy.uses==3 and not tool.data.FWLife)
print("Work request, resource and completion checks passed")
