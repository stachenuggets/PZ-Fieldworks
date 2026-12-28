-- Authority side of the injector. LiveWater waters; this only adds remedies to a delivery.
if isClient() then return end
require "Fieldworks_Core"
local F = Fieldworks
local I = F.auto

local THRESHOLD = 5 -- disease level at which a dose is spent
local COOLDOWN = 1  -- game hours between doses of one remedy on one plant
local LEVELS = { Mildew = "mildewLvl", Flies = "fliesLvl", Aphids = "aphidLvl", Slugs = "slugsLvl" }
local CURES = { Mildew = "cureMildew", Flies = "cureFlies", Aphids = "cureAphids", Slugs = "cureSlugs" }
local AROUND = { { 0, 0 }, { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }

local function registry()
    return ModData.getOrCreate("FieldworksAutoInjectors")
end

local function hours()
    return getGameTime():getWorldAgeHours()
end

local function find(x, y, z, id)
    local square = getCell():getGridSquare(x, y, z)
    for _, tank in ipairs(I.tanksOn(square)) do
        if tank:getID() == id then return tank, square end
    end
    return nil, square
end

local function register(x, y, z, id)
    local key = x .. "," .. y .. "," .. z .. "#" .. id
    local all = registry()
    all[key] = all[key] or { x = x, y = y, z = z, id = id, last = {}, missing = {}, treated = 0 }
    return all[key]
end

local function onNetwork(record, net)
    local network = LiveWater.Server.network
    for _, v in ipairs(AROUND) do
        if network:networkAt(record.x + v[1], record.y + v[2], record.z) == net then return true end
    end
    return false
end

-- Live Water Management does the identifying: it needs a sensor on this network.
local function monitored(net, part)
    local sensors = ModData.getOrCreate("LiveWaterMgmt").sensors or {}
    local network = LiveWater.Server.network
    for _, sensor in pairs(sensors) do
        if network:networkAt(sensor.x, sensor.y, sensor.z) == net
                and LWTM.inRange(sensor.x, sensor.y, part.x, part.y) then
            return true
        end
    end
    return false
end

-- Tanks on the sprinkler's network. A loaded square without its tank is forgotten.
local function tanksFor(net)
    local out, all = {}, registry()
    for key, record in pairs(all) do
        local tank, square = find(record.x, record.y, record.z, record.id)
        if tank then
            for id, at in pairs(record.last) do
                if hours() - at >= COOLDOWN then record.last[id] = nil end
            end
            if F.gearReady(tank) and onNetwork(record, net) then out[#out + 1] = { tank = tank, record = record } end
        elseif square then
            all[key] = nil
        end
    end
    return out
end

local function dose(tanks, plant, plantKey, kind)
    local now = hours()
    for _, entry in ipairs(tanks) do
        local at = entry.record.last[plantKey .. kind]
        if at and now - at < COOLDOWN then return end
    end
    for _, entry in ipairs(tanks) do
        for _, slot in ipairs(I.slots(entry.tank)) do
            if slot.kind == kind then
                if kind == "Fertilizer" then
                    plant:fertilize({ compost = false, skill = 0 })
                else
                    plant[CURES[kind]](plant, nil, 1, 0)
                end
                slot.uses = slot.uses - 1
                if slot.uses < 1 then slot.kind, slot.uses = "", 0 end
                entry.record.last[plantKey .. kind] = now
                for _, other in ipairs(tanks) do other.record.missing[kind] = nil end
                entry.record.treated = entry.record.treated + 1
                return
            end
        end
    end
    -- Fertilizer is optional; only an untreated problem is worth reporting.
    if kind ~= "Fertilizer" then
        for _, entry in ipairs(tanks) do entry.record.missing[kind] = true end
    end
end

local function onDelivered(part, litres)
    if not litres or litres <= 0 or not LiveWater.Server then return end
    local catalog = LiveWater.Parts
    local _, _, outlet = catalog:first(part, "outlet")
    if outlet ~= "sprinkler" then return end
    local net = LiveWater.Server.network:networkAt(part.x, part.y, part.z)
    if not net or not monitored(net, part) then return end
    local tanks = tanksFor(net)
    local system = SFarmingSystem and SFarmingSystem.instance
    if #tanks == 0 or not system then return end
    local settings = require "LiveWater/LWT_GameSettings"
    local radius = catalog:first(part, "spray", { scale = settings.scale }) or 0
    for dx = -radius, radius do
        for dy = -radius, radius do
            local x, y = part.x + dx, part.y + dy
            local plant = system:getLuaObjectAt(x, y, part.z)
            if plant and plant.state ~= "plow" and plant:isAlive() then
                local key = x .. "," .. y .. "," .. part.z .. ":"
                for _, kind in ipairs(I.order) do
                    local level = LEVELS[kind] and (plant[LEVELS[kind]] or 0)
                    if level and level >= THRESHOLD then
                        dose(tanks, plant, key, kind)
                    -- A second dose harms a plant. Share the manual pass's check.
                    elseif kind == "Fertilizer" and plant.state == "seeded"
                            and not F.injectIssue(plant, "@fertilizer") then
                        dose(tanks, plant, key, kind)
                    end
                end
            end
        end
    end
end

-- For Live Water Management's computer: connected injectors on a network. Read only.
function I.status(net)
    local out = {}
    for _, record in pairs(registry()) do
        if onNetwork(record, net) then
            local tank, square = find(record.x, record.y, record.z, record.id)
            if tank or not square then
                local entry = { x = record.x, y = record.y, z = record.z, treated = record.treated,
                    capacity = I.CAPACITY, away = tank == nil, slots = {}, missing = {} }
                if tank then
                    entry.broken = not F.gearReady(tank)
                    for i, slot in ipairs(I.slots(tank)) do
                        entry.slots[i] = { kind = slot.kind, uses = slot.uses }
                    end
                end
                for _, kind in ipairs(I.order) do
                    if record.missing[kind] then entry.missing[#entry.missing + 1] = kind end
                end
                out[#out + 1] = entry
            end
        end
    end
    table.sort(out, function(a, b)
        if a.x ~= b.x then return a.x < b.x end
        if a.y ~= b.y then return a.y < b.y end
        return a.z < b.z
    end)
    return out
end

local function reply(player, args, tank, record)
    local data = { x = args.x, y = args.y, z = args.z, id = args.id, slots = I.slots(tank),
        treated = record.treated, missing = record.missing }
    if isServer() then
        sendServerCommand(player, I.MODULE, "state", data)
    else
        triggerEvent("OnServerCommand", I.MODULE, "state", data)
    end
end

local commands = {}

function commands.connect() end

function commands.load(player, args, tank, record)
    local item = player:getInventory():getItemById(args.item)
    local kind = I.kindOf(item)
    local index = kind and I.slotFor(tank, kind)
    if not index then return end
    local slot = I.slots(tank)[index]
    local n = math.min(item:getCurrentUses(), I.CAPACITY - slot.uses)
    if n < 1 then return end
    slot.kind, slot.uses = kind, slot.uses + n
    record.missing[kind] = nil
    for _ = 1, n do item:UseAndSync() end
end

function commands.drain(_, args, tank)
    local slot = I.slots(tank)[args.slot]
    if slot then slot.kind, slot.uses = "", 0 end
end

function I.command(player, command, args)
    local handler = commands[command]
    if not handler or not I.active() or not player or player:isDead() or type(args) ~= "table"
            or type(args.x) ~= "number" or type(args.y) ~= "number" or type(args.z) ~= "number" then return end
    if math.floor(player:getZ()) ~= args.z or math.abs(player:getX() - args.x) > 3
            or math.abs(player:getY() - args.y) > 3 then return end
    local tank, square = find(args.x, args.y, args.z, args.id)
    if not tank then return end
    if isServer() and SafeHouse.isSafeHouse(square, player:getUsername(), true) then return end
    local record = register(args.x, args.y, args.z, args.id)
    handler(player, args, tank, record)
    reply(player, args, tank, record)
end

Events.OnClientCommand.Add(function(module, command, player, args)
    if module == I.MODULE then I.command(player, command, args) end
end)

-- Subscribe once every mod's files have loaded.
Events.OnInitGlobalModData.Add(function()
    if I.active() then LiveWater.Events.on("waterDelivered", onDelivered) end
end)
