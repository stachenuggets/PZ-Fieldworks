-- Shared preview and authoritative network discovery. Never accept a list of
-- crops or pipe coordinates from a client. Only the inlet and mode are inputs.
Fieldworks = Fieldworks or {}
local F=Fieldworks

-- Match ISFertilizeAction and ISCurePlantAction. The insecticide targets
-- flies. The separate native aphid spray is not interchangeable with it.
F.treatments={
    ["@fertilizer"]={item="Base.Fertilizer", field="fertilizer"},
    ["@mildew"]={item="Base.GardeningSprayMilk", field="mildewLvl"},
    ["@insecticide"]={item="Base.GardeningSprayCigarettes", field="fliesLvl"},
    ["@slugs"]={item="Base.SlugRepellent", field="slugsLvl"},
    ["@aphids"]={item="Base.GardeningSprayAphids", field="aphidLvl"},
}

function F.injectSupply(player,mode,countOnly)
    local spec=F.treatments[mode]
    if not spec or not player then return countOnly and 0 or nil end
    local inv=player:getInventory()
    local items,total=inv:getItems(),0
    for i=0,items:size()-1 do
        local it=items:get(i)
        if it:getFullType()==spec.item and it:getContainer()==inv then
            local n=it:getCurrentUses()
            if n>=1 then
                if not countOnly then return it end
                total=total+math.floor(n)
            end
        end
    end
    if countOnly then return total end
end

local function composted(plant)
    -- Match the native server's handling of pre-boolean crop saves.
    return plant.compost==true or plant.compost=="true"
end

function F.injectIssue(plant,mode)
    local spec=F.treatments[mode]
    if not spec then return "NoTreatment" end
    local level=plant[spec.field]
    if type(level)~="number" or level-level~=0 or level<0 then return "Unavailable" end
    if mode=="@fertilizer" then
        -- Even a second native fertilizer dose can harm this plant.
        if level>0 or composted(plant) then return "Fertilized" end
    elseif level==0 then
        return "Healthy"
    end
end

-- Each tile with an intact, dropped metal pipe is one segment. Stacks do
-- not extend reach. Select by item ID so client and server agree on ties.
function F.pipeAt(sq)
    local objects=sq and sq:getWorldObjects()
    if not objects then return nil end
    local pipe
    for i=0,objects:size()-1 do
        local item=objects:get(i):getItem()
        if item and item:getFullType()=="Base.MetalPipe" and item:getCondition()>0
                and (not pipe or item:getID()<pipe:getID()) then
            pipe=item
        end
    end
    return pipe
end

local function discover(player,first,inlet,mode,plan)
    -- Reach counts cardinal steps, including the final step from pipe to
    -- plant. Visit each square once. Walls can be bypassed only by a real
    -- connected branch, so blocked edges never mark their far side seen.
    local reach=F.option("HoseReach")
    local seen,head={[first]=true},1
    local queue={{sq=first,depth=0,path=tostring(inlet:getID())}}
    local crops,eligible={},0
    while head<=#queue do
        local node=queue[head]
        head=head+1
        local sq=node.sq
        plan.pipes[#plan.pipes+1]=sq
        for i,v in ipairs(F.directions) do
            local near=getCell():getGridSquare(sq:getX()+v[1],sq:getY()+v[2],sq:getZ())
            if near and not seen[near] and not F.obstruction(player,near,sq) then
                seen[near]=true
                local nextPipe=F.pipeAt(near)
                if nextPipe then
                    if node.depth+1<reach then
                        queue[#queue+1]={sq=near,depth=node.depth+1,
                            path=node.path.."/"..i..":"..nextPipe:getID()}
                    end
                else
                    local work=F.target("ChemicalInjector",near)
                    if work then
                        local reason=F.injectIssue(work.plant,mode)
                        crops[#crops+1]={sq=near,work=work,reason=reason,path=node.path}
                        if not reason then eligible=eligible+1 end
                    end
                end
            end
        end
    end
    return crops,eligible
end

function F.injectPlan(player,first,mode,item)
    local p={cells={},pipes={},active={},reason={},count=0,supply=0,block="Unavailable"}
    local here=player and player:getCurrentSquare()
    if not first or not here or here:getZ()~=first:getZ() then return p end
    p.block=F.obstruction(player,first)
    if p.block then return p end
    local inlet=F.pipeAt(first)
    if not inlet then p.block="Pipe" return p end
    if not F.treatments[mode] then p.block="NoTreatment" return p end
    p.supply=F.injectSupply(player,mode,true)
    local crops,eligible=discover(player,first,inlet,mode,p)
    if #crops==0 then p.block="Crop" return p end
    local gear=item and F.gear(item)
    local life=gear and gear.life
    local parts={mode,first:getX(),first:getY(),first:getZ()}
    -- One action can address eight plants. Reserve slots for the nearest
    -- treatable crops first so a row of healthy plants cannot hide sick ones.
    local gaps=math.max(0,8-eligible)
    for _,crop in ipairs(crops) do
        if #p.cells>=8 then break end
        if not crop.reason or gaps>0 then
            local i,sq,reason=#p.cells+1,crop.sq,crop.reason
            local plant=crop.work.plant
            local md=crop.work.object:getModData()
            p.cells[i]=sq
            -- Pin the exact pipe path and crop condition. A supply shortage
            -- can shorten a batch without redirecting it to different crops.
            parts[#parts+1]=table.concat({crop.path,sq:getX(),sq:getY(),
                plant.typeOfSeed or "",plant.nbOfGrow or 0,
                reason=="Unavailable" and "-" or plant[F.treatments[mode].field],
                composted(plant) and 1 or 0,F.plotRevision(md)},",")
            if reason then
                gaps=gaps-1
            elseif life and (life<=0 or gear.future) then
                reason="Broken"
            elseif p.count>=p.supply then
                reason="NoTreatment"
            else
                p.active[i]=true
                p.count=p.count+1
                if life then life=life-F.gearWear(item,sq) end
            end
            p.reason[i]=reason
            if reason=="NoTreatment" or reason=="Broken" then p.short=reason end
        end
    end
    p.snapshot=table.concat(parts,"|")
    if p.count==0 then p.block=p.short or p.reason[1] or "Crop" end
    return p
end
