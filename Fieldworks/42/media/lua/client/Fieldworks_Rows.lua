require "Fieldworks_Action"
require "Fieldworks_Plan"
require "Fieldworks_Till"
local F = Fieldworks

-- Only a server result (or the local authority in SP) can complete a plot.
-- Keep this session separate from persistent preferences and game objects.
local sessions, sequence = {}, 0
local function session(player)
    local s=sessions[player:getPlayerNum()]
    if s and s.owner==player then return s end
end

local function finish(player,s)
    if not s.busy then return end
    for _ in pairs(s.pending) do return end
    s.busy=false
    s.resumable=s.worked<s.length and (s.interrupted or s.short or s.failure) and not s.sprayed
    local message=F.text(s.kind=="ChemicalInjector" and "Treated" or "Finished",s.worked,s.length-s.worked)
    local reason=s.interrupted or s.failure or s.short or s.gap
    if reason then message=message.."  ·  "..F.rowReason(reason) end
    HaloTextHelper.addText(player,message)
end

local function count(s,index)
    if not s.done[index] then
        s.done[index]=true
        s.worked=s.worked+1
    end
end

function F.rowResult(player,token,ok,worked,reason,indices)
    local s=session(player)
    local index=s and s.pending[token]
    if not index then return end
    s.pending[token]=nil
    s.lastUpdate=getTimestampMs()
    if ok and worked>0 then
        if s.kind=="SprayLine" or s.kind=="ChemicalInjector" then
            -- One transaction for every outlet. Never replay a partial dose.
            s.sprayed=true
            for digit in string.gmatch(indices or "", "[1-8]") do
                local n=tonumber(digit)
                if n<=s.length then count(s,n) end
            end
        else
            count(s,index)
        end
    end
    if reason and reason~="" then s.failure=s.failure or reason end
    if not ok then s.failure=s.failure or "Unavailable" end
    finish(player,s)
end

function F.rowCancelled(action)
    local player=action.character
    local s=session(player)
    local index=s and s.pending[action.token]
    if not index then return end
    -- Clearing B42's queue can call forceCancel on every later job. Retain
    -- previous requests until their acknowledgements arrive, in any order.
    for i=index,s.length do
        local token=s.tokens[i]
        if token then s.pending[token]=nil end
    end
    s.interrupted=action.reason or "Cancelled"
    finish(player,s)
end

-- Reasons that end a walk early. A plot that merely changed is skipped.
local halts={NoFuel=true,Dull=true,Broken=true,Path=true,Unavailable=true}
function F.rowFailure(player)
    local s=session(player)
    return s and halts[s.failure] and s.failure or nil
end

function F.rowBusy(player)
    local s=session(player)
    if not s or not s.busy then return false end
    if getTimestampMs()-s.lastUpdate<60000 then return true end
    -- A lost acknowledgement must not permanently disable every tool. Let
    -- queued jobs finish, but never offer an automatic replay of unknown work.
    local queue=ISTimedActionQueue.getTimedActionQueue(player)
    for _,job in ipairs(queue.queue) do
        if job.token and s.pending[job.token] then
            s.lastUpdate=getTimestampMs()
            return true
        end
    end
    s.busy,s.pending,s.resumable=false,{},false
    HaloTextHelper.addText(player,F.text("UnknownResult"))
    return false
end

function F.canResume(player,item)
    local s=session(player)
    return s and s.id==item:getID() and s.kind==F.kind(item) and s.resumable
end

function F.queueRow(player,item,first,direction,length,cfg,resume)
    if F.rowBusy(player) then HaloTextHelper.addText(player,F.text("Pending")) return false end
    if not F.owned(player,item) then return false end
    local ready,reason=F.gearReady(item)
    if not ready then HaloTextHelper.addText(player,F.rowReason(reason)) return false end
    local kind=F.kind(item)
    local s=resume or {owner=player,id=item:getID(),kind=kind,done={},worked=0}
    local plan=F.planRow(player,item,first,direction,length,cfg,F.rowBudget(player,item,cfg),s.done)
    if plan.count==0 then
        local issue=plan.short or plan.reason[plan.firstSkip]
        HaloTextHelper.addText(player,issue and F.rowReason(issue) or F.text("NoRow"))
        return false
    end
    if kind=="ChemicalInjector" then
        -- The queue needs the crop count for its summary. The action itself
        -- always addresses just one connection, with no direction or row.
        direction,length=1,plan.length
    else
        cfg.length=length
        F.rememberRow(player,kind,cfg)
    end
    s.x,s.y,s.z=first:getX(),first:getY(),first:getZ()
    s.direction,s.length,s.cfg=direction,length,cfg
    s.busy,s.pending,s.resumable=true,{},false
    s.tokens,s.lastUpdate={},getTimestampMs()
    s.interrupted,s.failure,s.short,s.gap=nil,nil,plan.short,plan.reason[plan.firstSkip]
    sessions[player:getPlayerNum()]=s

    -- Reserve every token before starting any actions, including instant jobs.
    local jobs={}
    local here=player:getCurrentSquare()
    local function push(sq,spot,index,len,seed)
        sequence=sequence+1
        local token=tostring(getTimestampMs()).."-"..tostring(sequence)
        s.pending[token]=index
        s.tokens[index]=token
        if here~=spot then jobs[#jobs+1]=ISWalkToTimedAction:new(player,spot) end
        jobs[#jobs+1]=ISFieldworksAction:new(player,item,sq,direction,len,seed,cfg.target,cfg.source,token)
        here=spot
    end
    if kind=="ChemicalInjector" then
        push(first,plan.sourceSpot,1,1,cfg.treatment)
    elseif kind=="SprayLine" then
        push(first,plan.sourceSpot,1,length,"")
    else
        for _,step in ipairs(plan.steps) do push(step.sq,step.spot,step.index,1,step.seed) end
    end
    for _,job in ipairs(jobs) do
        if not s.busy then break end
        if not ISTimedActionQueue.add(job) then
            -- B42 refuses actions while asleep or dragging a corpse.
            for _,queued in ipairs(jobs) do
                if queued.token and s.pending[queued.token] then
                    F.rowCancelled(queued)
                    break
                end
            end
            return false
        end
    end
    return true
end

-- One session and one walk for a whole field, however many lanes it takes.
function F.queueArea(player,item,area)
    if F.rowBusy(player) then HaloTextHelper.addText(player,F.text("Pending")) return false end
    if not F.owned(player,item) then return false end
    local ready,reason=F.gearReady(item)
    if not ready then HaloTextHelper.addText(player,F.rowReason(reason)) return false end
    local plan=F.planArea(player,item,area.x1,area.y1,area.x2,area.y2,area.z)
    if plan.count==0 then HaloTextHelper.addText(player,F.text("NoArea")) return false end
    local now=getTimestampMs()
    local s={owner=player,id=item:getID(),kind=F.kind(item),done={},worked=0,area=area,length=plan.count,
        busy=true,pending={},tokens={},lastUpdate=now}
    local index=0
    for _,run in ipairs(plan.runs) do
        for _,step in ipairs(run.steps) do
            index,sequence=index+1,sequence+1
            step.token=tostring(now).."-"..tostring(sequence)
            s.pending[step.token],s.tokens[index]=index,step.token
        end
    end
    sessions[player:getPlayerNum()]=s
    local job=ISFieldworksTill:new(player,item,plan.runs)
    if F.heldTool(player)~=item and not ISTimedActionQueue.add(ISEquipHeavyItem:new(player,item)) then
        job:forceCancel()
        return false
    end
    if not ISTimedActionQueue.add(job) then job:forceCancel() return false end
    return true
end

-- A plot that could not be reached or changed since planning. The rest goes on.
function F.rowSkip(player,token,reason)
    local s=session(player)
    if not s or not s.pending[token] then return end
    s.pending[token]=nil
    s.short=s.short or reason
    finish(player,s)
end

function F.resumeRow(player,item)
    if not F.canResume(player,item) then return false end
    local s=session(player)
    -- Finished plots are furrows now, so a fresh plan leaves them out.
    if s.area then return F.queueArea(player,item,s.area) end
    local first=getCell():getGridSquare(s.x,s.y,s.z)
    if not first then HaloTextHelper.addText(player,F.rowReason("Unavailable")) return false end
    return F.queueRow(player,item,first,s.direction,s.length,s.cfg,s)
end
