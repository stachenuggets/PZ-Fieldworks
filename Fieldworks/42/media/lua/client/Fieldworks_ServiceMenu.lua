require "Fieldworks_ServiceAction"
local F=Fieldworks
local tr=F.serviceText

local function child(menu,title)
    local option=menu:addOption(title,nil,nil)
    local sub=ISContextMenu:getNew(menu)
    menu:addSubMenu(option,sub)
    return sub
end

local function info(menu,label)
    local option=menu:addOption(label,nil,nil)
    option.notAvailable=true
end

local function ml(n) return math.floor(n*1000+.5) end

local function enqueue(player,tool,op,part,revision)
    if F.validateService(player,tool,op,part,revision) then
        ISTimedActionQueue.add(ISFieldworksService:new(player,tool,op,part,revision))
    end
end

local function available(player,g,tool,op)
    local matches={}
    local entries=player:getInventory():getItems()
    for i=0,entries:size()-1 do
        local part=entries:get(i)
        if F.serviceAllowed(g,tool,op,part) then
            matches[#matches+1]=part
            if F.services[op].need then break end
        end
    end
    return matches
end

local function fuel(menu,player,tool,g,op)
    local options=available(player,g,tool,op)
    if #options==0 then
        info(menu,tr(op=="Fill" and "NeedFuel" or "NeedCan"))
        return
    end
    local sub=child(menu,tr(op))
    for _,part in ipairs(options) do
        local litres=F.transferAmount(g,op,part)
        local name=tr("Amount",part:getDisplayName(),ml(litres))
        sub:addOption(name,player,enqueue,tool,op,part,g.revision)
    end
end

local function exchange(menu,player,tool,g,op)
    local part=available(player,g,tool,op)[1]
    if not part then
        info(menu,tr("Need"..op))
        return
    end
    menu:addOption(tr(op),player,enqueue,tool,op,part,g.revision)
end

-- Keep status and repairs available even if a machine is out of fuel or
-- its collector is full. A separate confirmation protects broken equipment.
function F.serviceMenu(parent,player,tool)
    local g=F.gear(tool)
    if not g or not F.owned(player,tool) then return end
    local life=math.ceil(g.life/10)
    local menu=child(parent,tr("Status",life))
    if g.future then info(menu,tr("Future")) return end
    if g.tank>0 then
        info(menu,tr("Range",ml(g.fuel),ml(g.tank),F.gearRange(tool)))
        if g.tank-g.fuel>.000001 then fuel(menu,player,tool,g,"Fill") end
        if g.fuel>.000001 then fuel(menu,player,tool,g,"Drain") end
        info(menu,tr(g.kind=="BagMower" and "Blade" or "Tines",math.ceil(g.edge/10)))
        if g.edge<1000 then exchange(menu,player,tool,g,g.kind=="BagMower" and "FitBlade" or "FitTines") end
    end
    if g.kind=="BagMower" then
        info(menu,tr(g.canvas and "Canvas" or "Light",g.clippings,g.capacity))
        if g.clippings>F.bagLimit(not g.canvas) then info(menu,tr("EmptyFirst"))
        else exchange(menu,player,tool,g,g.canvas and "FitLight" or "FitCanvas") end
    end
    if g.life<1000 then exchange(menu,player,tool,g,"Repair") end
    if g.life<=0 then
        if F.serviceAllowed(g,tool,"Salvage",tool) then
            local sub=child(menu,tr("Salvage"))
            sub:addOption(tr("Confirm"),player,enqueue,tool,"Salvage",tool,g.revision)
        else
            if tool:isEquipped() or tool:isFavorite() then info(menu,tr("Protect")) end
            if g.fuel>.000001 then info(menu,tr("DrainFirst")) end
            if F.auto.loaded(tool) then info(menu,F.text("Auto_DumpFirst")) end
            if g.canvas or g.clippings>0 then info(menu,tr("LightFirst")) end
        end
    end
    local wear,edge=F.gearWear(tool,nil)
    if wear>0 then
        local tiles=math.ceil(g.life/wear)
        if edge>0 then tiles=math.min(tiles,math.ceil(g.edge/edge)) end
        info(menu,tr("Estimate",tiles))
    else info(menu,tr("NoWear")) end
end
