-- Preview only. Never mutate inventories, crops or tool condition here.
require "Fieldworks_Core"
require "Fieldworks_Gear"
require "Fieldworks_Text"
local F = Fieldworks

function F.rowLimit(kind)
    if kind=="ChemicalInjector" then return 1 end
    return kind=="SprayLine" and 8 or 5
end

-- The dominant axis determines a cardinal row. Keep the first tile inclusive.
function F.rowExtent(x, y, tx, ty, limit)
    local dx, dy = tx-x, ty-y
    if math.abs(dx)>=math.abs(dy) then
        return dx<0 and 1 or 3, math.min(limit, math.abs(dx)+1)
    end
    return dy<0 and 2 or 4, math.min(limit, math.abs(dy)+1)
end

function F.rowPrefs(player,kind,seeds)
    local data=player:getModData().FieldworksPrefs
    local old=type(data)=="table" and data[kind]
    old=type(old)=="table" and old or {}
    local length=tonumber(old.length)
    if not length or length~=math.floor(length) or length<1 or length>F.rowLimit(kind) then length=nil end
    local seed=seeds and seeds[old.seed] and old.seed or nil
    local second=seeds and seeds[old.alternate] and old.alternate~=seed and old.alternate or nil
    -- A missing variety must never turn a saved mixed setup into a monocrop.
    if old.alternate and not second then length=nil end
    local t=kind=="SprayLine" and old.target
    return {
        length=length, seed=seed, alternate=second, mulch=kind=="WheelHoe" and old.mulch==true,
        side=old.side=="Far" and "Far" or "Near",
        spacing=(old.spacing==2 or old.spacing==3) and old.spacing or 1,
        target=(t==50 or t==70 or t==90 or t==100) and t or 0,
        source=kind=="SprayLine" and old.source=="barrel" and "barrel" or "carry"
    }
end

-- Save portable values only. Crop objects and pending actions never enter a save.
function F.rememberRow(player,kind,cfg)
    local md=player:getModData()
    if type(md.FieldworksPrefs)~="table" then md.FieldworksPrefs={} end
    local data=md.FieldworksPrefs
    data.version=2
    data[kind]={length=cfg.length, seed=cfg.seed, alternate=cfg.alternate, mulch=cfg.mulch,
        spacing=cfg.spacing, side=cfg.side, target=cfg.target, source=cfg.source}
end

function F.rowBudget(player,item,cfg)
    local kind=F.kind(item)
    local gear=F.gear(item)
    local b={seeds={}, life=gear.life, edge=gear.edge, bag=gear.clippings, limit=gear.capacity}
    if kind=="RowDibbler" then
        if cfg.seed then b.seeds[cfg.seed]=F.supply(player,kind,cfg.seed,true) end
        if cfg.alternate then b.seeds[cfg.alternate]=F.supply(player,kind,cfg.alternate,true) end
    elseif cfg.mulch then
        b.grass=F.supply(player,"Mulch",nil,true)
    elseif F.types[kind].fuel then
        b.fuel=F.gearRange(item)+F.supply(player,kind,nil,true)
    end
    return b
end

-- Select beside the row, never on it. Prefer the requested side and fall
-- back to the other one only if the chosen standing spot is obstructed.
local function walkingSpot(player,sq,v,side)
    local farming=isClient() and CFarmingSystem or SFarmingSystem
    if not farming or not farming.instance then return nil end
    local here=player:getCurrentSquare()
    local dx,dy=-v[2],v[1]
    local dot=(here:getX()-sq:getX())*dx + (here:getY()-sq:getY())*dy
    if (dot<0)~=(side=="Far") then dx,dy=-dx,-dy end
    for sign=1,-1,-2 do
        local near=getCell():getGridSquare(sq:getX()+sign*dx,sq:getY()+sign*dy,sq:getZ())
        if near and near:getFloor() and near:canStand() and near:isOutside() and not near:HasTree()
                and not near:HasStairs() and not near:hasGrave() and not near:isVehicleIntersecting()
                and not sq:isSomethingTo(near) and not near:isSomethingTo(sq)
                and not ((isClient() or isServer()) and SafeHouse.isSafeHouse(near,player:getUsername(),true))
                and not farming.instance:getLuaObjectOnSquare(near) then
            return near
        end
    end
end

-- A pipe is one connection, even when its outlets form a branched bed.
-- Choose an open neighbour on either axis, starting on the player's side.
local function pipeSpot(player,sq)
    local here=player:getCurrentSquare()
    if not here or here:getZ()~=sq:getZ() then return nil end
    local dx,dy=math.abs(here:getX()-sq:getX()),math.abs(here:getY()-sq:getY())
    local axis=dx>dy and 2 or 1
    return walkingSpot(player,sq,F.directions[axis],"Near") or
           walkingSpot(player,sq,F.directions[3-axis],"Near")
end

function F.pipePreview(player,item,first,treatment)
    local p=F.injectPlan(player,first,treatment,item)
    p.kind,p.direction,p.first="ChemicalInjector",1,first
    p.length=#p.cells
    if not p.block and p.count>0 then
        p.sourceSpot=pipeSpot(player,first)
        if not p.sourceSpot then p.block="Path" end
    end
    if p.block then
        p.count,p.active,p.short=0,{},p.block
    end
    for i=1,p.length do
        if p.reason[i] then p.firstSkip=i break end
    end
    return p
end

local function seedFor(cfg,i)
    local slot=(i-1)/cfg.spacing
    if slot~=math.floor(slot) then return nil,"Spacing" end
    if cfg.alternate and slot%2==1 then return cfg.alternate end
    if not cfg.seed then return nil,"NoSeed" end
    return cfg.seed
end

local function usePlot(plan,player,item,cfg,i,sq,b,done)
    local kind=plan.kind
    local seed=cfg.mulch and "@mulch" or ""
    if done and done[i] then return "Done" end
    if not sq then return (i==#plan.cells+1 and plan.block) or "Past" end
    if kind=="RowDibbler" then
        local reason
        seed,reason=seedFor(cfg,i)
        if reason then return reason end
    end
    local ok,reason=F.inspect(cfg.mulch and "Mulch" or kind,sq,player)
    if not ok then return reason or "Unavailable" end
    local spot=kind=="SprayLine" and plan.sourceSpot
    if kind~="SprayLine" then spot=walkingSpot(player,sq,F.directions[plan.direction],cfg.side) end
    if not spot then return "Path" end
    if plan.life<=0 then return "Broken" end
    if plan.edge<=0 then return "Dull" end
    if kind=="RowDibbler" then
        local used=plan.seeds[seed] or 0
        if used>=(b.seeds[seed] or 0) then return "NoSeed" end
        plan.seeds[seed]=used+1
    elseif kind=="SprayLine" then
        local need=F.doses(sq,cfg.target)
        if need<=0 then return "Wet" end
        local dose=math.min(need,plan.water-plan.doses)
        if dose<=0 then return "NoWater" end
        plan.doses=plan.doses+dose
        if dose<need then plan.short="NoWater" end
    elseif cfg.mulch then
        if plan.count>=b.grass then return "NoGrass" end
    elseif b.fuel then
        if kind=="BagMower" and b.bag+2*(plan.count+1)>b.limit then return "BagFull" end
        if plan.count>=b.fuel then return "NoFuel" end
    end
    local life,edge=F.gearWear(item,sq)
    plan.life,plan.edge=plan.life-life,plan.edge-edge
    plan.count=plan.count+1
    plan.active[i]=true
    plan.steps[#plan.steps+1]={sq=sq,spot=spot,index=i,seed=seed}
end

local stops={NoFuel=true,NoSeed=true,NoWater=true,NoGrass=true,BagFull=true,Dull=true,Broken=true,Path=true}
function F.planRow(player,item,first,direction,length,cfg,b,done)
    local kind=F.kind(item)
    if kind=="ChemicalInjector" then return F.pipePreview(player,item,first,cfg.treatment) end
    local cells,block=F.row(player,first,direction,length)
    local p={cells=cells,block=block or "Blocked",direction=direction,length=length,
        kind=kind,first=first,seeds={},steps={},active={},reason={},count=0,doses=0,
        life=b.life,edge=b.edge,bag=b.bag,limit=b.limit}
    if kind=="SprayLine" and cells[1] then
        p.sourceSpot=walkingSpot(player,cells[1],F.directions[direction],cfg.side)
        p.water=F.waterAvailable(player,cells[1],cfg.source)
    end
    for i=1,length do
        local reason=usePlot(p,player,item,cfg,i,cells[i],b,done)
        p.reason[i]=reason
        if reason and reason~="Done" and reason~="Spacing" then
            if stops[reason] then p.short=p.short or reason end
            if not p.firstSkip then p.firstSkip=i end
        end
    end
    if kind=="BagMower" then p.bag=p.bag+2*p.count end
    return p
end

function F.rowCost(p,cfg)
    if p.kind=="ChemicalInjector" then
        return F.text("DoseCount",p.count,p.supply or 0)
    end
    if cfg.mulch then return F.text("Grass",2*p.count) end
    if p.kind=="RowDibbler" then
        local names=cfg.names or {}
        local function tally(key)
            return F.text("Seeds",p.seeds[key] or 0,names[key] or key)
        end
        if cfg.alternate then return tally(cfg.seed).."  /  "..tally(cfg.alternate) end
        return tally(cfg.seed)
    end
    if p.kind=="SprayLine" then
        return F.text("Units",math.floor(p.doses*F.cost("SprayLine")*1000+.5))
    end
    if F.types[p.kind].fuel then
        local cost=F.text("Fuel",math.floor(p.count*F.cost(p.kind)*1000+.5))
        if p.kind=="BagMower" then cost=cost.."  /  "..F.text("Bag",math.max(0,p.limit-p.bag),p.limit) end
        return cost
    end
end
