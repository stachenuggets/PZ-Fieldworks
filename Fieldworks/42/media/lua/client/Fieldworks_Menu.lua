require "Fieldworks_Rows"
require "Fieldworks_ServiceMenu"
require "Fieldworks_Area"
local F = Fieldworks
local shortRows,longRows={1,3,5},{1,4,8}

local function disabled(menu,label)
    local option=menu:addOption(label,nil,nil)
    option.notAvailable=true
end

local function submenu(menu,label)
    local parent=menu:addOption(label,nil,nil)
    local child=ISContextMenu:getNew(menu)
    menu:addSubMenu(parent,child)
    return child
end

local function empty(player,tool)
    if F.owned(player,tool) and F.bag(tool)>0 then
        ISTimedActionQueue.add(ISFieldworksAction:new(player,tool,player:getCurrentSquare(),1,0,""))
    end
end

local function start(player,tool,length,cfg)
    if not F.owned(player,tool) then return end
    if F.rowBusy(player) then HaloTextHelper.addText(player,F.text("Pending")) return end
    local cursor=ISFieldworksCursor:new(player,tool,length,cfg)
    getCell():setDrag(cursor,player:getPlayerNum())
end

-- Selecting a treatment from inventory starts a pipe cursor. A right-click
-- on an actual pipe can use it directly, with the same fresh planning pass.
local treatments={
    {"@fertilizer","Fertilizer"}, {"@mildew","Mildew"},
    {"@insecticide","Insecticide"}, {"@slugs","Slugs"},
    {"@aphids","Aphids"}
}
local function connect(player,tool,cfg,pipe)
    F.queueRow(player,tool,pipe,1,1,cfg)
end

local function injectorMenu(menu,player,tool,pipe)
    local ready,reason=F.gearReady(tool)
    if not ready then disabled(menu,F.rowReason(reason)) return end
    if F.rowBusy(player) then disabled(menu,F.text("Pending")) return end
    if F.canResume(player,tool) then menu:addOption(F.text("ResumePipe"),player,F.resumeRow,tool) end
    if not pipe then disabled(menu,F.text("PipeHint")) end
    for _,choice in ipairs(treatments) do
        local cfg={treatment=choice[1],label=choice[2]}
        local label=F.text(cfg.label)
        if pipe then
            local plan=F.pipePreview(player,tool,pipe,cfg.treatment)
            if plan.count>0 then
                menu:addOption(F.text("ApplyTreatment",label,plan.count),player,connect,tool,cfg,pipe)
            else
                disabled(menu,label.." · "..F.rowReason(plan.short))
            end
        else
            local supply=F.supply(player,"ChemicalInjector",cfg.treatment,true)
            local name=F.text("TankLabel",label,supply)
            if supply>0 then menu:addOption(name,player,start,tool,1,cfg)
            else disabled(menu,name) end
        end
    end
end

local function sizes(menu,player,tool,prefs,seed,mulch)
    local choices=F.kind(tool)=="SprayLine" and longRows or shortRows
    local cfg={}
    for k,v in pairs(prefs) do cfg[k]=v end
    cfg.seed,cfg.mulch=seed,mulch
    if cfg.alternate==seed then cfg.alternate=nil end
    menu:addOption(F.text("Draw",choices[3]),player,start,tool,0,cfg)
    for _,n in ipairs(choices) do
        menu:addOption(n==1 and F.text("One") or F.text("Row",n),player,start,tool,n,cfg)
    end
end

local function seeds(player)
    local items=player:getInventory():getItems()
    local list,names,counts,keys=F.seedList(),{},{},{}
    for i=0,items:size()-1 do
        local it=items:get(i)
        if F.seedType(it,list) then
            local key=it:getFullType()
            if not names[key] then
                names[key]=it:getDisplayName()
                keys[#keys+1]=key
            end
            counts[key]=(counts[key] or 0)+1
        end
    end
    table.sort(keys,function(a,b) return names[a]<names[b] end)
    return names,counts,keys
end

-- Each settings choice writes only the scalar values of its local player.
local function settings(menu,player,kind,prefs,keys)
    local options=submenu(menu,F.text("Adjust"))
    local function choice(child,key,value,label)
        local option=child:addOption(label,player,function(who)
            prefs[key]=value
            if key=="alternate" and value==prefs.seed then prefs.seed=nil end
            F.rememberRow(who,kind,prefs)
            HaloTextHelper.addText(who,F.text("Set",label))
        end)
        child:setOptionChecked(option,prefs[key]==value)
    end
    local side=submenu(options,F.text("Side"))
    choice(side,"side","Near",F.text("Near"))
    choice(side,"side","Far",F.text("Far"))
    if kind=="SprayLine" then
        local supply=submenu(options,F.text("Source"))
        choice(supply,"source","carry",F.text("Carry"))
        choice(supply,"source","barrel",F.text("Barrel"))
        local target=submenu(options,F.text("Target"))
        choice(target,"target",0,F.text("Dose"))
        for _,t in ipairs({50,70,90,100}) do choice(target,"target",t,t.."%") end
    elseif kind=="RowDibbler" then
        local spacing=submenu(options,F.text("Spacing"))
        choice(spacing,"spacing",1,F.text("Every"))
        for n=2,3 do choice(spacing,"spacing",n,F.text("EveryN",n)) end
        if #keys>1 then
            local alternate=submenu(options,F.text("Alternating"))
            choice(alternate,"alternate",nil,F.text("OnlyOne"))
            for _,key in ipairs(keys) do
                choice(alternate,"alternate",key,F.text("Alternate",prefs.names[key]))
            end
        end
    end
end

local function toolMenu(context,player,tool,kind)
    local menu=submenu(context,F.text(kind))
    if not F.owned(player,tool) then disabled(menu,F.text("OnFoot")) return end
    if F.pushSpec(tool) then
        if F.heldTool(player)==tool then menu:addOption(F.text("PutDown"),player,F.putDown,tool)
        else menu:addOption(F.text("TakeHold"),player,F.takeHold,tool) end
    end
    F.serviceMenu(menu,player,tool)
    if kind=="ChemicalInjector" then return injectorMenu(menu,player,tool) end
    local names,counts,keys
    if kind=="RowDibbler" then names,counts,keys=seeds(player) end
    local prefs=F.rowPrefs(player,kind,names)
    prefs.names=names
    if not F.pushSpec(tool) then settings(menu,player,kind,prefs,keys) end
    if kind=="BagMower" then
        local gear=F.gear(tool)
        if gear.future then return end
        local n,limit=gear.clippings,gear.capacity
        local label=F.text("EmptyBag").." ("..n.."/"..limit..")"
        if n==0 then disabled(menu,label) else menu:addOption(label,player,empty,tool) end
        if n+2>limit then disabled(menu,F.rowReason("BagFull")) return end
    end
    local ok,reason=F.gearReady(tool)
    if not ok then disabled(menu,F.rowReason(reason)) return end
    if F.rowBusy(player) then disabled(menu,F.text("Pending")) return end
    if F.canResume(player,tool) then
        menu:addOption(F.text(F.pushSpec(tool) and "ResumeArea" or "Resume"),player,F.resumeRow,tool)
    end
    if kind=="SprayLine" and prefs.source=="barrel" then
        disabled(menu,F.text("Barrel"))
    elseif F.cost(kind) then
        local uses=F.supply(player,kind,nil,true)+F.gearRange(tool)
        if uses==0 then
            disabled(menu,F.text(kind=="SprayLine" and "WaterPrompt" or "FuelPrompt"))
            return
        end
        disabled(menu,F.text(kind=="SprayLine" and "WaterRange" or "FuelRange",uses))
    end
    if F.pushSpec(tool) then menu:addOption(F.text("PlowArea"),player,F.startArea,tool) return end
    if prefs.length and (kind~="RowDibbler" or prefs.seed) then
        local label=F.text("Repeat",prefs.length)
        if prefs.mulch then label=label.." · "..F.text("Mulch") end
        if prefs.seed then label=label.." · "..names[prefs.seed] end
        if prefs.alternate then label=label.." + "..names[prefs.alternate] end
        menu:addOption(label,player,start,tool,prefs.length,prefs)
    end
    if kind=="RowDibbler" then
        if #keys==0 then disabled(menu,F.text("SeedPrompt")) end
        for _,key in ipairs(keys) do
            local label=names[key].." ("..counts[key]..")"
            if prefs.alternate and prefs.alternate~=key then label=label.." + "..names[prefs.alternate] end
            sizes(submenu(menu,label),player,tool,prefs,key)
        end
    else
        sizes(menu,player,tool,prefs)
        if kind=="WheelHoe" then
            local mulch=submenu(menu,F.text("Mulch"))
            if F.supply(player,"Mulch",nil,true)==0 then
                disabled(mulch,F.text("GrassPrompt"))
            else
                sizes(mulch,player,tool,prefs,nil,true)
            end
        end
    end
end

Events.OnFillInventoryObjectContextMenu.Add(function(num,context,items)
    local player=getSpecificPlayer(num)
    if not player or player:isDead() or not ISFieldworksCursor then return end
    local seen={}
    for _,item in ipairs(ISInventoryPane.getActualItems(items)) do
        local kind=F.kind(item)
        if kind and not seen[kind] then
            seen[kind]=true
            toolMenu(context,player,item,kind)
        end
    end
end)

Events.OnFillWorldObjectContextMenu.Add(function(num,context,objects,test)
    if test and ISWorldObjectContextMenu.Test then return true end
    local player=getSpecificPlayer(num)
    if not player or player:isDead() or player:getVehicle() then return end
    local pipe,seen=nil,{}
    local held,parked=F.heldTool(player),nil
    for _,obj in ipairs(objects) do
        local sq=obj:getSquare()
        local _,item=F.groundTool(sq)
        if item then parked={sq=sq,item=item} break end
    end
    if test and (held or parked) then return ISWorldObjectContextMenu.setTest() end
    if held then toolMenu(context,player,held,F.kind(held)) end
    if parked then
        context:addOption(F.text("TakeHoldOf",parked.item:getDisplayName()),player,F.takeFromGround,
            parked.sq,parked.item:getID())
    end
    for _,obj in ipairs(objects) do
        local sq=obj:getSquare()
        if sq and not seen[sq] then
            seen[sq]=true
            if F.pipeAt(sq) then pipe=sq break end
        end
    end
    if not pipe then return end
    local items=player:getInventory():getItems()
    local tool
    for i=0,items:size()-1 do
        local item=items:get(i)
        if F.kind(item)=="ChemicalInjector" and F.owned(player,item) then
            tool=item
            if F.gearReady(item) then break end
        end
    end
    if not tool then return end
    if test then return ISWorldObjectContextMenu.setTest() end
    injectorMenu(submenu(context,F.text("ChemicalInjector")),player,tool,pipe)
end)
