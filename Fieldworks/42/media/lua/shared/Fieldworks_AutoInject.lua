-- Optional Live Water automation for the Chemical Injector: the four loadable
-- tanks, shared by client and server. Manual pipe passes are in Fieldworks_Injector.
Fieldworks = Fieldworks or {}
local F = Fieldworks

local I = {
    MODULE = "FieldworksAutoInject",
    TYPE = "Fieldworks.ChemicalInjector",
    SLOTS = 4,
    CAPACITY = 40,
    order = { "Mildew", "Flies", "Aphids", "Slugs", "Fertilizer" },
    items = {
        Mildew = "Base.GardeningSprayMilk",
        Flies = "Base.GardeningSprayCigarettes",
        Aphids = "Base.GardeningSprayAphids",
        Slugs = "Base.SlugRepellent",
        Fertilizer = "Base.Fertilizer",
    },
}
F.auto = I

-- Both water mods are optional. Their globals exist only when they are enabled.
function I.active()
    return LiveWater ~= nil and LWTM ~= nil
end

function I.slots(tank)
    local md = tank:getModData()
    if type(md.FWTanks) ~= "table" then md.FWTanks = {} end
    for i = 1, I.SLOTS do
        local slot = md.FWTanks[i]
        if type(slot) ~= "table" or not I.items[slot.kind] or (slot.uses or 0) < 1 then
            md.FWTanks[i] = { kind = "", uses = 0 }
        end
    end
    return md.FWTanks
end

function I.loaded(tank)
    if type(tank:getModData().FWTanks) ~= "table" then return false end
    for _, slot in ipairs(I.slots(tank)) do
        if slot.uses > 0 then return true end
    end
    return false
end

function I.kindOf(item)
    local full = item and item:getFullType()
    for _, kind in ipairs(I.order) do
        if I.items[kind] == full then return kind end
    end
end

-- The slot that already holds this kind and has room, else the first empty one.
function I.slotFor(tank, kind)
    local slots, empty = I.slots(tank), nil
    for i = 1, I.SLOTS do
        if slots[i].kind == kind and slots[i].uses < I.CAPACITY then return i end
        if slots[i].kind == "" then empty = empty or i end
    end
    return empty
end

-- World object and item of a tank lying on a square.
function I.tanksOn(square)
    local out = {}
    if not square then return out end
    local list = square:getWorldObjects()
    for i = 0, list:size() - 1 do
        local item = list:get(i):getItem()
        if item and item:getFullType() == I.TYPE then out[#out + 1] = item end
    end
    return out
end
