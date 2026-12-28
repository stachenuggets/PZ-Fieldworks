if isClient() then return end
require "Fieldworks_Core"
require "Fieldworks_World"
local F=Fieldworks

local function emptyBag(player,mower)
    local count=F.bag(mower)
    if count<1 or F.gear(mower).future then return false end
    local inv=player:getInventory()
    local grass=inv:AddItems("Base.GrassTuft",count)
    if not grass or grass:size()==0 then return false end
    F.setBag(player,mower,math.max(0,count-grass:size()))
    sendAddItemsToContainer(inv,grass)
    return true
end

-- Short replay window per connected player, including failed completions.
local receipts=setmetatable({},{__mode="k"})
local function claim(player,token)
    if not token then return true end
    if type(token)~="string" or #token>64 or #token<1 then return false end
    local recent=receipts[player] or {}
    for _,id in ipairs(recent) do if id==token then return false end end
    if #recent>=64 then table.remove(recent,1) end
    recent[#recent+1]=token
    receipts[player]=recent
    return true
end

local function debit(player,item,amount,barrel)
    local fc=item:getFluidContainer()
    fc:adjustAmount(math.max(0,fc:getAmount()-amount))
    if not barrel then syncItemFields(player,item)
    elseif item.sync then item:sync()
    else item:transmitModData() end
end

local function consume(player,kind,tool,supply,sq,tank)
    if kind=="RowDibbler" or kind=="Mulch" then
        local inv=player:getInventory()
        for _,it in ipairs(kind=="Mulch" and supply or {supply}) do
            inv:Remove(it)
            sendRemoveItemFromContainer(inv,it)
        end
    elseif not tank and F.cost(kind) then
        debit(player,supply,F.cost(kind))
    end
    F.useGear(player,tool,sq,tank)
    local spec=F.types[kind]
    if spec and spec.noise then
        local noise=math.floor(spec.noise*F.option("NoiseMultiplier")+.5)
        if noise>0 then addSound(player,sq:getX(),sq:getY(),sq:getZ(),noise,noise) end
    end
end

local function irrigate(player,tool,sq,target,available,barrel)
    local needed=F.doses(sq,target)
    if needed<=0 then return false,nil,0 end
    local n=math.min(needed,available)
    if n<1 then return false,"NoWater",0 end
    if not F.apply("SprayLine",sq,player,tool,nil,n) then return false,"Stale",0 end
    local cost=F.cost("SprayLine")
    if barrel then
        debit(player,barrel,cost*n,true)
    else
        -- Every dose is whole. Do not pool the residues of different bottles.
        for i=1,n do debit(player,F.supply(player,"SprayLine"),cost) end
    end
    F.useGear(player,tool,sq,false)
    return true,n<needed and "NoWater" or nil,n
end

local function workOne(player,tool,kind,sq,seed)
    if kind=="BagMower" and F.bag(tool)+2>F.gear(tool).capacity then return false,"BagFull" end
    local tank=F.gearRange(tool)>0
    local supply=tank or F.supply(player,kind,seed)
    if not supply then
        return false,kind=="Mulch" and "NoGrass" or (kind=="RowDibbler" and "NoSeed" or "NoFuel")
    end
    local ok,reason=F.apply(kind,sq,player,tool,kind=="RowDibbler" and supply or nil)
    if ok then consume(player,kind,tool,supply,sq,tank) end
    return ok,reason
end

local function inject(player,tool,first,mode,snapshot)
    local plan=F.injectPlan(player,first,mode,tool)
    if not plan.snapshot then return false,0,plan.block end
    if plan.snapshot~=snapshot then return false,0,"Stale" end
    if plan.block then return false,0,plan.block end
    local worked,indices,reason=0,"",plan.short
    for i,sq in ipairs(plan.cells) do
        if plan.active[i] then
            local ready,issue=F.gearReady(tool)
            if not ready then reason=issue break end
            -- Reacquire a live container each time. Depletion may replace
            -- one bottle with its empty version and expose another stack.
            local supply=F.injectSupply(player,mode,false)
            if not supply then reason="NoTreatment" break end
            local ok,why=F.apply("ChemicalInjector",sq,player,tool,mode)
            if not ok then reason=why or "Stale" break end
            supply:UseAndSync()
            F.useGear(player,tool,sq,false)
            worked=worked+1
            indices=indices..tostring(i)
        end
    end
    return worked>0,worked,reason,indices
end

local targets={[0]=true,[50]=true,[70]=true,[90]=true,[100]=true}
function F.work(player,item,first,direction,length,seedType,waterTarget,source,token,snapshot)
    local tool=F.owned(player,item)
    local kind=F.kind(tool)
    if not F.validRequest(kind,direction,length) or not targets[waterTarget or 0]
            or (source and source~="carry" and source~="barrel") then return false,0,"Unavailable" end
    if not claim(player,token) then return false,0,"Stale" end
    if length==0 then return emptyBag(player,tool) end
    if not F.reachable(player,first) then return false,0,"Path" end
    if kind=="ChemicalInjector" then
        if not token or type(snapshot)~="string" or not F.treatments[seedType]
                or source~="carry" or waterTarget~=0 then return false,0,"Unavailable" end
        return inject(player,tool,first,seedType,snapshot)
    end
    if (snapshot or token) and snapshot~=F.snapshot(player,first,direction,length,source) then
        return false,0,"Stale"
    end
    if kind=="WheelHoe" and seedType=="@mulch" then kind="Mulch" end
    local row,block=F.row(player,first,direction,length)
    local available,barrel
    if kind=="SprayLine" then
        if source=="barrel" then available,barrel=F.findBarrel(player,first)
        else available=F.supply(player,kind,nil,true) end
    end
    local worked,indices,reason=0,"",nil
    for i,sq in ipairs(row) do
        local ready,issue=F.gearReady(tool)
        if not ready then reason=issue break end
        local ok,used
        if kind=="SprayLine" then
            ok,reason,used=irrigate(player,tool,sq,waterTarget,available,barrel)
            available=available-used
        else
            ok,reason=workOne(player,tool,kind,sq,seedType)
        end
        if ok then
            worked=worked+1
            indices=indices..tostring(i)
        end
        if reason then break end
    end
    if worked==0 and not reason and not block then reason="Stale" end
    return worked>0,worked,reason or block,indices
end
