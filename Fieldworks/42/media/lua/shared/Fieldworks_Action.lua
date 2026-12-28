require "TimedActions/ISBaseTimedAction"
require "Fieldworks_Core"
local F = Fieldworks
ISFieldworksAction = ISBaseTimedAction:derive("ISFieldworksAction")

function ISFieldworksAction:isValid()
    local tool=F.owned(self.character,self.item)
    local kind=F.kind(tool)
    if not F.validRequest(kind,self.direction,self.length) then return false end
    if self.length==0 then return not F.gear(tool).future and F.bag(tool)>0 end
    if kind=="ChemicalInjector" and (not F.treatments[self.seedType] or not self.token
            or not self.snapshot or self.source~="carry" or self.waterTarget~=0) then return false end
    return self.sq~=nil and F.gearReady(tool) and
        (kind~="BagMower" or F.bag(tool)+2<=F.gear(tool).capacity)
end

function ISFieldworksAction:getDuration()
    local spec=F.types[F.kind(self.item)]
    if not spec or self.character:isTimedActionInstant() then return 1 end
    if self.length==0 then return 90 end
    -- Opening bare soil by hand is slower than rolling a finished furrow.
    if spec.till and self.sq then
        local farming=isClient() and CFarmingSystem or SFarmingSystem
        local system=farming and farming.instance
        if system and not system:getLuaObjectOnSquare(self.sq) then return spec.till end
    end
    return spec.time+12*(self.length-1)
end

function ISFieldworksAction:waitToStart()
    if self.length==0 then return false end
    self.character:faceLocation(self.sq:getX(),self.sq:getY())
    return self.character:isTurning() or self.character:shouldBeTurning()
end

-- The action clip animates Prop1 and Prop2 continuously. Its own normalized
-- timeline also selects the nearest wheel mesh, including the return stroke.
function ISFieldworksAction:animEvent(event,param)
    if event~="FW_Wheel" or not self.pushModelActive or not self.motor then return end
    local pose=tonumber(param)
    if not pose or pose<0 or pose>16 or pose~=math.floor(pose) or pose==self.pose then return end
    self.pose=pose
    local frame=pose==0 and "FW_Held_"..self.motor or "FW_Roll_"..self.motor.."_"..tostring(pose)
    self:setOverrideHandModelsString(frame..self.finish,self.drive)
end

function ISFieldworksAction:start()
    local kind=F.kind(self.item)
    local spec=F.types[kind]
    local empty=self.length==0
    local job=empty and "EmptyBag" or (self.seedType=="@mulch" and "Mulch" or kind)
    self.item:setJobType(F.text(job))
    self.item:setJobDelta(0)
    local finish=F.gear(self.item).finish
    self.finish=finish=="Clean" and "" or "_"..finish
    local anim,frame,drive="FW_Push"..kind,"FW_Held_"..kind,"FW_Drive_"..kind
    if empty then
        anim,frame,drive="FW_EmptyBag","FW_Service_Mower","FW_Service_Catcher"
    elseif kind=="ChemicalInjector" then
        anim,frame,drive="FW_ConnectInjector","FW_Service_Connector","FW_Service_Selector"
    elseif kind=="SprayLine" then
        anim,frame,drive="FW_SetSprinkler","FW_Service_Reel","FW_Service_Stake"
    end
    self.pose,self.drive,self.pushModelActive=0,drive..self.finish,true
    -- B42 takes its initial network snapshot when the action state starts.
    self:setOverrideHandModelsString(frame..self.finish,self.drive)
    self:setActionAnim(anim)
    if spec.fuel and not empty then
        self.motor=kind
        self.sound=self.character:playSound("FW_"..kind.."Start")
    else
        self.sound=self.character:playSound(empty and "DropSoilFromSandBag" or spec.sound)
    end
end

local function silence(job)
    if job.sound and job.sound~=0 then job.character:getEmitter():stopOrTriggerSound(job.sound) end
    job.sound=nil
end

function ISFieldworksAction:update()
    local progress=self:getJobDelta()
    self.item:setJobDelta(progress)
    self.character:setMetabolicTarget(Metabolics.HeavyDomestic)
    if self.motor and not self.running and progress>=.25 then
        silence(self)
        self.running=true
        self.sound=self.character:playSound("FW_"..self.motor.."Run")
    end
end

function ISFieldworksAction:finishJob()
    if self.pushModelActive then
        self:setOverrideHandModelsString(nil,nil)
        self.pushModelActive=nil
    end
    silence(self)
    if self.motor then
        self.character:playSound("FW_"..self.motor.."Stop")
        self.running,self.motor=nil,nil
    end
    if self.item then self.item:setJobDelta(0) end
end

function ISFieldworksAction:forceCancel()
    if self.pushModelActive then self:finishJob() end
    if self.token and F.rowCancelled then F.rowCancelled(self) end
end

function ISFieldworksAction:stop()
    self:finishJob()
    self:forceCancel()
    ISBaseTimedAction.stop(self)
end

function ISFieldworksAction:perform()
    self:finishJob()
    ISBaseTimedAction.perform(self)
end

function F.reportRow(player,token,ok,n,reason,indices)
    if isServer() then
        sendServerCommand(player,"Fieldworks","rowResult",{token=token,ok=ok,
            worked=n or 0,reason=reason or "",indices=indices or "",id=player:getOnlineID()})
    elseif F.rowResult then
        F.rowResult(player,token,ok,n or 0,reason,indices)
    end
end

function ISFieldworksAction:complete()
    if isClient() then return false end
    local ok,n,reason,indices=F.work(self.character,self.item,self.sq,self.direction,self.length,
        self.seedType,self.waterTarget,self.source,self.token,self.snapshot)
    if self.token and type(self.token)=="string" and #self.token<=64 and self.length~=0 then
        F.reportRow(self.character,self.token,ok,n,reason,indices)
    end
    return ok
end

-- B42 serializes constructor arguments by field name. Keep the original
-- snapshot when the server reconstructs this action from the client.
function ISFieldworksAction:new(character,item,sq,direction,length,seedType,waterTarget,source,token,snapshot)
    local o=ISBaseTimedAction.new(self,character)
    o.item,o.sq,o.direction,o.length,o.seedType=item,sq,direction,length,seedType
    o.waterTarget,o.source,o.token=waterTarget or 0,source or "carry",token
    o.animEvent=ISFieldworksAction.animEvent
    if token and length~=0 and sq and F.validRequest(F.kind(item),direction,length) then
        o.snapshot=snapshot or F.snapshot(character,sq,direction,length,o.source,seedType)
    end
    o.maxTime=o:getDuration()
    o.caloriesModifier=2
    return o
end
