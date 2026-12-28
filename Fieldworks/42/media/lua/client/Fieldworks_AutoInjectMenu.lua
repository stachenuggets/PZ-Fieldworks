require "Fieldworks_Core"
local F = Fieldworks
local I = F.auto
local text = F.text -- keys are built per remedy; tests/autoinject.lua checks them
local reports = {} -- tank id -> last reply from the authority

local function send(player, command, square, tank, extra)
    local args = { x = square:getX(), y = square:getY(), z = square:getZ(), id = tank:getID() }
    for k, v in pairs(extra or {}) do args[k] = v end
    sendClientCommand(player, I.MODULE, command, args)
end

local function child(menu, title)
    local option = menu:addOption(title, nil, nil)
    local sub = ISContextMenu:getNew(menu)
    menu:addSubMenu(option, sub)
    return sub
end

local function info(menu, label)
    menu:addOption(label, nil, nil).notAvailable = true
end

local function tankMenu(context, player, square, tank)
    local menu = child(context, text("Auto_Title"))
    local report = reports[tank:getID()]
    for i, slot in ipairs(I.slots(tank)) do
        if slot.kind == "" then
            info(menu, text("Auto_Empty", i))
        else
            local sub = child(menu, text("Auto_Slot", i, text("Auto_" .. slot.kind), slot.uses))
            sub:addOption(text("Auto_Drain"), player, send, "drain", square, tank, { slot = i })
        end
    end
    local items = player:getInventory():getItems()
    local offered = {}
    for n = 0, items:size() - 1 do
        local item = items:get(n)
        local kind = I.kindOf(item)
        if kind and not offered[kind] and item:getCurrentUses() > 0 and I.slotFor(tank, kind) then
            offered[kind] = true
            menu:addOption(text("Auto_Load", item:getDisplayName()), player, send, "load", square, tank,
                { item = item:getID() })
        end
    end
    menu:addOption(text("Auto_Connect"), player, send, "connect", square, tank)
    if report then
        info(menu, text("Auto_Treated", report.treated))
        for _, kind in ipairs(I.order) do
            if report.missing[kind] then info(menu, text("Auto_Missing", text("Auto_" .. kind))) end
        end
    end
end

Events.OnFillWorldObjectContextMenu.Add(function(playerNum, context, worldobjects, test)
    if test or not I.active() then return end
    local player = getSpecificPlayer(playerNum)
    if not player or player:isDead() or player:getVehicle() then return end
    local seen = {}
    for _, object in ipairs(worldobjects) do
        local square = object:getSquare()
        if square and not seen[square] then
            seen[square] = true
            for _, tank in ipairs(I.tanksOn(square)) do tankMenu(context, player, square, tank) end
        end
    end
end)

Events.OnServerCommand.Add(function(module, command, args)
    if module ~= I.MODULE or command ~= "state" then return end
    reports[args.id] = { treated = args.treated, missing = args.missing }
    for _, tank in ipairs(I.tanksOn(getCell():getGridSquare(args.x, args.y, args.z))) do
        if tank:getID() == args.id then tank:getModData().FWTanks = args.slots end
    end
end)
