-- Walk a held tool over its field. The operator's own walk moves it; each plot
-- is worked as the tines cross its centre, so the machine never stops to reset.
require "Fieldworks_Push"
require "Fieldworks_Plan"
local F=Fieldworks
ISFieldworksTill=ISBaseTimedAction:derive("ISFieldworksTill")
local WARM=900 -- milliseconds for the engine to catch before moving off

local function along(self,x,y)
    return (x-self.ox)*self.vx+(y-self.oy)*self.vy
end

local function walkTo(self,d)
    self.character:getPathFindBehavior2():pathToLocationF(self.ox+d*self.vx,self.oy+d*self.vy,self.z)
end

-- Measure one lane from the centre of its first plot.
local function enter(self,n)
    local run=self.runs[n]
    self.lane,self.run,self.next=n,run,1
    if not run then self.token=nil return end
    local v,first=F.directions[run.direction],run.steps[1]
    self.vx,self.vy=v[1],v[2]
    self.ox,self.oy,self.z=first.x+.5,first.y+.5,first.z
    self.token=first.token
    -- Start with the tines at the first plot's near edge. Without room behind
    -- it, start inside the plot; the tines are then already past its centre.
    self.from=run.behind and -1.35 or -.3
    local last=run.steps[#run.steps]
    self.to=math.max(self.from+.25,along(self,last.x+.5,last.y+.5)-self.lead+.35)
end

local function approach(self)
    self.phase="approach"
    if self.motor then self.character:clearVariable("FWTilling") end
    walkTo(self,self.from)
end

function ISFieldworksTill:isValid()
    local who=self.character
    if getGameSpeed()>2 or who:getVehicle() or F.heldTool(who)~=self.item or not F.owned(who,self.item) then return false end
    local ready,reason=F.gearReady(self.item)
    if not ready then self.reason=reason end
    return ready
end

function ISFieldworksTill:start()
    self.action:setPathfinding(true)
    self.item:setJobType(F.text("PowerTiller"))
    approach(self)
end

local function silence(self)
    if self.sound and self.sound~=0 then self.character:getEmitter():stopOrTriggerSound(self.sound) end
    self.sound=nil
end

-- Line up before the tines go in. The engine starts once, at the first lane.
local function lineUp(self)
    self.phase,self.since="turn",getTimestampMs()
    if not self.motor then
        self.motor,self.since=true,self.since+WARM
        F.engineModel(self.character,self.item,self)
        self.sound=self.character:playSound("FW_PowerTillerStart")
    end
    self.character:setVariable("FWTilling",true)
end

local function commit(self,step,sq)
    local who,direction=self.character,self.run.direction
    self.next=self.next+1
    local after=self.run.steps[self.next] or (self.runs[self.lane+1] and self.runs[self.lane+1].steps[1])
    self.token=after and after.token or nil
    if not F.inspect(F.kind(self.item),sq,who) then F.rowSkip(who,step.token,"Stale") return end
    local snapshot=F.snapshot(who,sq,direction,1,"carry","")
    if isClient() then
        sendClientCommand(who,"Fieldworks","till",{id=self.item:getID(),x=step.x,y=step.y,z=step.z,
            direction=direction,token=step.token,snapshot=snapshot})
    else
        local ok,n,reason,indices=F.work(who,self.item,sq,direction,1,"",0,"carry",step.token,snapshot)
        F.rowResult(who,step.token,ok,n or 0,reason,indices)
    end
end

-- Give up on what is left of a lane, and carry on with the next one.
local function leaveLane(self)
    for i=self.next,#self.run.steps do F.rowSkip(self.character,self.run.steps[i].token,"Path") end
    enter(self,self.lane+1)
    if self.run then approach(self) else self:forceComplete() end
end

function ISFieldworksTill:update()
    local who=self.character
    if who:pressedMovement(false) or who:pressedCancelAction() then self:forceStop() return end
    who:setMetabolicTarget(Metabolics.HeavyDomestic)
    F.holdPose(who)
    if self.phase=="turn" then
        who:faceLocationF(self.ox+(self.to+3)*self.vx,self.oy+(self.to+3)*self.vy)
        if getTimestampMs()<self.since or who:shouldBeTurning() then return end
        if not self.running then
            silence(self)
            self.running=true
            self.sound=who:playSound("FW_PowerTillerRun")
        end
        self.phase="till"
        walkTo(self,self.to)
        return
    end
    local result=who:getPathFindBehavior2():update()
    if result==BehaviorResult.Failed then leaveLane(self) return end
    if self.phase=="approach" then
        if result==BehaviorResult.Succeeded then lineUp(self) end
        return
    end
    local position=along(self,who:getX(),who:getY())+self.lead
    local facing=who:getForwardDirectionX()*self.vx+who:getForwardDirectionY()*self.vy
    local step=self.run.steps[self.next]
    while step and facing>.8 and position>=along(self,step.x+.5,step.y+.5) do
        -- Squares are looked up when needed: a big field can unload behind the walk.
        local sq=getCell():getGridSquare(step.x,step.y,step.z)
        if not sq or not F.reachable(who,sq) then break end
        commit(self,step,sq)
        local stop=F.rowFailure(who)
        if stop then self.reason=stop self:forceStop() return end
        step=self.run.steps[self.next]
    end
    if result==BehaviorResult.Succeeded then leaveLane(self) end
end

local function finish(self)
    local who=self.character
    who:getPathFindBehavior2():cancel()
    who:setPath2(nil)
    silence(self)
    if self.motor then
        self.motor=nil
        F.engineModel(who,self.item,nil)
        who:clearVariable("FWTilling")
        who:playSound("FW_PowerTillerStop")
        self.action:stopTimedActionAnim()
    end
    self.item:setJobDelta(0)
end

function ISFieldworksTill:forceCancel()
    if self.token and F.rowCancelled then F.rowCancelled(self) end
    self.token=nil
end

function ISFieldworksTill:stop()
    finish(self)
    self:forceCancel()
    ISBaseTimedAction.stop(self)
end

function ISFieldworksTill:perform()
    finish(self)
    ISBaseTimedAction.perform(self)
end

-- Purely local: with no complete() B42 sends no network action for the walk.
function ISFieldworksTill:new(character,item,runs)
    local o=ISBaseTimedAction.new(self,character)
    o.item,o.runs,o.lead=item,runs,F.pushSpec(item).tines
    enter(o,1)
    o.stopOnWalk,o.stopOnRun,o.maxTime=false,false,-1
    o.caloriesModifier=2
    return o
end

-- Hands and arms. The game picks the right-hand pose from the item, but works
-- the left one out as for any heavy load, and drops both when models change.
local posed=setmetatable({},{__mode="k"})
local MASKS={"RightHandMask","LeftHandMask"}

function F.holdPose(player)
    local item=F.heldTool(player)
    local mask=item and F.pushSpec(item).mask
    if mask then
        local job=player:getVariableString("PerformingAction")
        if job and job~="" then return end
        for _,name in ipairs(MASKS) do
            if player:getVariableString(name)~=mask then player:setVariable(name,mask) end
        end
        posed[player]=mask
    elseif posed[player] then
        for _,name in ipairs(MASKS) do
            if player:getVariableString(name)==posed[player] then player:clearVariable(name) end
        end
        posed[player]=nil
    end
end

-- Six wheel positions cover half a turn, after which the wheel looks the same.
-- They advance with the ground covered, but never faster than the eye follows.
local wheels=setmetatable({},{__mode="k"})
local POSES,STEP,PAUSE=6,math.pi/6*.118/1.2,60

local function modelName(item,stem,pose)
    local finish=F.gear(item).finish
    return stem..(pose>0 and "_"..pose or "")..(finish=="Clean" and "" or "_"..finish)
end

local function show(player,item,w)
    if w.job then
        w.job:setOverrideHandModelsString(modelName(item,w.pose>0 and "FW_Frame_PowerTiller" or "FW_Held_PowerTiller",w.pose),
            modelName(item,"FW_Drive_PowerTiller",0))
    else
        item:getModData().staticModel=modelName(item,"FW_Carry_PowerTiller",w.pose)
        player:resetEquippedHandsModels()
    end
end

local function wheel(player)
    local w=wheels[player]
    if not w then w={x=player:getX(),y=player:getY(),roll=0,pose=0,at=0} wheels[player]=w end
    return w
end

-- While its engine runs, the frame and tines are separate so the tines can spin.
function F.engineModel(player,item,job)
    local w=wheel(player)
    w.job=job
    if job then show(player,item,w) end
end

function F.rollWheels(player)
    local item=F.heldTool(player)
    if not item then wheels[player]=nil return end
    local w=wheel(player)
    local dx,dy=player:getX()-w.x,player:getY()-w.y
    w.x,w.y=player:getX(),player:getY()
    local d=math.sqrt(dx*dx+dy*dy)
    if d==0 or d>1 then return end
    local job=player:getVariableString("PerformingAction")
    if job and job~="" then return end
    if dx*player:getForwardDirectionX()+dy*player:getForwardDirectionY()<0 then d=-d end
    w.roll=w.roll+d
    local now=getTimestampMs()
    if math.abs(w.roll)<STEP or now-w.at<PAUSE then return end
    w.pose=(w.pose+(w.roll>0 and 1 or -1))%POSES
    w.roll,w.at=0,now
    show(player,item,w)
end

Events.OnPlayerUpdate.Add(function(player)
    F.holdPose(player)
    F.rollWheels(player)
end)

function F.takeHold(player,item)
    ISTimedActionQueue.add(ISEquipHeavyItem:new(player,item))
end

function F.putDown(player,item)
    if F.owned(player,item)~=item then return end
    local sq,x,y,turn=F.parkingSpot(player,item)
    if sq then ISTimedActionQueue.add(ISFieldworksPark:new(player,item,sq,x,y,turn)) end
end

function F.takeFromGround(player,sq,id)
    if not F.groundTool(sq,id) then return end
    if F.reachable(player,sq) or luautils.walkAdj(player,sq) then
        ISTimedActionQueue.add(ISFieldworksTake:new(player,sq,id))
    end
end
