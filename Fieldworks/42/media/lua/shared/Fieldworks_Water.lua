local F=Fieldworks

function F.doses(sq,target)
    local work=F.target("SprayLine",sq)
    if not work then return 0 end
    local p=work.plant
    if not target or target==0 then return 1 end
    local level,limit,n=p.waterLvl,math.min(100,p.waterNeededMax or 100),0
    while n<10 and level<target and math.min(100,level+10)<=limit do
        level,n=math.min(100,level+10),n+1
    end
    return n
end

local function barrelAt(sq)
    local list=sq:getObjects()
    for i=0,list:size()-1 do
        local obj=list:get(i)
        local props=obj:getProperties()
        if props and props:get("CustomName")=="Rain Collector Barrel" then
            local fc=obj:getFluidContainer()
            if fc and not fc:isMixture() and (fc:contains(Fluid.Water) or fc:contains(Fluid.TaintedWater)) then
                local n=math.floor((fc:getAmount()+.000001)/F.cost("SprayLine"))
                if n>0 then
                    local key=table.concat({sq:getX(),sq:getY(),sq:getZ(),i},",")
                    return n,obj,key
                end
            end
        end
    end
end

-- The feed hose follows cardinal steps. Do not reach through walls or protected plots.
function F.findBarrel(player,first)
    if not first or F.obstruction(player,first) then return 0 end
    local limit=F.option("HoseReach")
    local queue,seen,head={{first,0}},{[first]=true},1
    while head<=#queue do
        local sq,d=queue[head][1],queue[head][2]
        head=head+1
        local n,obj,key=barrelAt(sq)
        if obj then return n,obj,key end
        if d<limit then
            for _,v in ipairs(F.directions) do
                local near=getCell():getGridSquare(sq:getX()+v[1],sq:getY()+v[2],sq:getZ())
                if near and not seen[near] and not F.obstruction(player,near,sq) then
                    seen[near]=true
                    queue[#queue+1]={near,d+1}
                end
            end
        end
    end
    return 0
end

-- Preview cache only. The server always resolves the object and amount afresh.
local preview={}
function F.waterAvailable(player,first,source)
    if source~="barrel" then return F.supply(player,"SprayLine",nil,true) end
    local now=getTimestampMs and getTimestampMs()
    if now and player==preview.player and first==preview.first and now>=preview.time and now-preview.time<180 then
        return preview.count
    end
    local n=F.findBarrel(player,first)
    preview={time=now,player=player,first=first,count=n}
    return n
end

-- Pin the original barrel and crop revisions to the timed action. Soil and
-- grass still require live suitability checks when there is no plant object.
function F.snapshot(player,first,direction,length,source,seedType)
    if F.treatments[seedType] then
        return F.injectPlan(player,first,seedType).snapshot
    end
    local out={}
    if source=="barrel" then
        local _,_,key=F.findBarrel(player,first)
        out[1]=key or "empty"
    end
    local system=(isClient() and CFarmingSystem or SFarmingSystem)
    local row=F.row(player,first,direction,length)
    for i=1,length do
        local p=row[i] and system and system.instance and system.instance:getLuaObjectOnSquare(row[i])
        local obj=p and p:getIsoObject()
        local md=obj and obj:getModData()
        out[#out+1]=md and table.concat({p.state or "",p.typeOfSeed or "",p.waterLvl or 0,
            F.plotRevision(md),md.FieldworksRolled==true and 1 or 0},",") or (row[i] and "-" or "x")
    end
    return table.concat(out,"|")
end
