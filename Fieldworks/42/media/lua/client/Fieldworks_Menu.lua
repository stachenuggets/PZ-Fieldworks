require "Fieldworks_Rows"
require "Fieldworks_ServiceMenu"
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
    F.serviceMenu(menu,player,tool)
    local names,counts,keys
    if kind=="RowDibbler" then names,counts,keys=seeds(player) end
    local prefs=F.rowPrefs(player,kind,names)
    prefs.names=names
    settings(menu,player,kind,prefs,keys)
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
    if F.canResume(player,tool) then menu:addOption(F.text("Resume"),player,F.resumeRow,tool) end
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
