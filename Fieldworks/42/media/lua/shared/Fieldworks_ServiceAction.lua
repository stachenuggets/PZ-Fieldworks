require "TimedActions/ISBaseTimedAction"
require "Fieldworks_Service"
local F=Fieldworks
ISFieldworksService=ISBaseTimedAction:derive("ISFieldworksService")

function ISFieldworksService:isValid()
    return F.validateService(self.character,self.item,self.op,self.part,self.revision)~=nil
end

function ISFieldworksService:getDuration()
    local spec=F.services[self.op]
    if not spec or self.character:isTimedActionInstant() then return 1 end
    return spec.time
end

function ISFieldworksService:start()
    self.item:setJobType(F.serviceText(self.op))
    self.item:setJobDelta(0)
    self:setActionAnim("Loot")
    self:setAnimVariable("LootPosition","Low")
    self.character:reportEvent("EventLootItem")
end

function ISFieldworksService:update()
    self.item:setJobDelta(self:getJobDelta())
    self.character:setMetabolicTarget(Metabolics.LightWork)
end

function ISFieldworksService:stop()
    if self.item then self.item:setJobDelta(0) end
    ISBaseTimedAction.stop(self)
end

function ISFieldworksService:perform()
    if self.item then self.item:setJobDelta(0) end
    ISBaseTimedAction.perform(self)
end

function ISFieldworksService:complete()
    if isClient() then return false end
    return F.service(self.character,self.item,self.op,self.part,self.revision)
end

function ISFieldworksService:new(character,item,op,part,revision)
    local o=ISBaseTimedAction.new(self,character)
    o.item,o.op,o.part,o.revision=item,op,part,revision
    o.maxTime=o:getDuration()
    return o
end
