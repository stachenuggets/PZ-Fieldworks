if isClient() then return end
require "Fieldworks_Service"
local F=Fieldworks

local function remove(inv,item)
    inv:Remove(item)
    sendRemoveItemFromContainer(inv,item)
end

local function salvage(inv,tool,g)
    local recovered={}
    -- Materialize all output items before removing anything from the owner.
    for _,line in ipairs(F.salvage[g.kind]) do
        for i=1,line[2] do
            local item=instanceItem(line[1])
            if not item then return false end
            recovered[#recovered+1]=item
        end
    end
    remove(inv,tool)
    for _,item in ipairs(recovered) do
        inv:AddItem(item)
        sendAddItemToContainer(inv,item)
    end
    return true
end

function F.service(player,item,op,supply,revision)
    local tool,part,g=F.validateService(player,item,op,supply,revision)
    if not tool then return false end
    local inv=player:getInventory()
    if op=="Salvage" then return salvage(inv,tool,g) end
    if op=="Fill" or op=="Drain" then
        local transfer=F.transferAmount(g,op,part)
        local fc=part:getFluidContainer()
        local before=fc:getAmount()
        if op=="Fill" then
            fc:adjustAmount(math.max(0,before-transfer))
        elseif fc:isEmpty() then
            fc:addFluid(Fluid.Petrol,transfer)
        else
            fc:adjustAmount(before+transfer)
        end
        -- Credit the actual amount accepted by the fluid container.
        local change=before-fc:getAmount()
        if change==0 then return false end
        g.fuel=math.max(0,math.min(g.tank,g.fuel+change))
        syncItemFields(player,part)
    else
        local spec=F.services[op]
        local old
        if spec.give then
            old=instanceItem(spec.give)
            if not old then return false end
        end
        if op=="FitBlade" or op=="FitTines" then g.edge=1000
        elseif op=="FitCanvas" or op=="FitLight" then g.canvas=op=="FitCanvas"
        elseif op=="Repair" then g.life=math.min(1000,g.life+400)
        else return false end
        remove(inv,part)
        if old then
            inv:AddItem(old)
            sendAddItemToContainer(inv,old)
        end
    end
    return F.saveService(player,tool,g)
end
