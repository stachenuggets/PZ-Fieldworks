-- Tools that are held by both handles, walked around and parked on the ground.
require "TimedActions/ISBaseTimedAction"
require "Fieldworks_Core"
require "Fieldworks_Gear"
local F=Fieldworks

-- Distances are in tiles from the operator's feet, taken from art/walk.py:
-- (metres / 1.8 m rig) * 1.5, Build 42's character scale.
F.push={
    PowerTiller={mask="fw_tiller_holding", model="FW_Carry_PowerTiller", tines=1.143, centre=.79},
}

function F.pushSpec(item) return item and F.push[F.kind(item)] end

function F.heldTool(player)
    local item=player:getPrimaryHandItem()
    if item and item==player:getSecondaryHandItem() and F.pushSpec(item) then return item end
end

-- A parked tool on this square, optionally one exact item.
function F.groundTool(sq,id)
    local list=sq and sq:getWorldObjects()
    if not list then return nil end
    for i=0,list:size()-1 do
        local object=list:get(i)
        local item=object:getItem()
        if F.pushSpec(item) and (not id or item:getID()==id) then return object,item end
    end
end

-- Park where the tool already stands, in front of the operator. Against a
-- wall or on bad ground it goes on the operator's own square instead.
function F.parkingSpot(player,item)
    local here=player:getCurrentSquare()
    if not here then return nil end
    local dx,dy=player:getForwardDirectionX(),player:getForwardDirectionY()
    local reach=F.pushSpec(item).centre
    local x,y=player:getX()+dx*reach,player:getY()+dy*reach
    local sq=getCell():getGridSquare(math.floor(x),math.floor(y),here:getZ())
    -- The ground model faces west at zero degrees, as in the row preview.
    local turn=(math.deg(math.atan2(dy,dx))+180)%360
    if sq and sq:getFloor() and F.reachable(player,sq) and sq:isFree(false) and not sq:isVehicleIntersecting() then
        return sq,x-math.floor(x),y-math.floor(y),turn
    end
    return here,.5,.5,turn
end

ISFieldworksTake=ISBaseTimedAction:derive("ISFieldworksTake")

function ISFieldworksTake:isValid()
    return not self.character:getVehicle() and F.reachable(self.character,self.sq)
        and F.groundTool(self.sq,self.id)~=nil
end

function ISFieldworksTake:waitToStart()
    self.character:faceLocation(self.sq:getX(),self.sq:getY())
    return self.character:shouldBeTurning()
end

function ISFieldworksTake:start()
    self:setActionAnim("Loot")
    self:setAnimVariable("LootPosition","Mid")
    self:setOverrideHandModelsString(nil,nil)
end

function ISFieldworksTake:perform()
    ISInventoryPage.renderDirty=true
    ISBaseTimedAction.perform(self)
end

function ISFieldworksTake:complete()
    if isClient() then return false end
    local who,sq=self.character,self.sq
    local object,item=F.groundTool(sq,self.id)
    if not object or who:isDead() or who:getVehicle() or not F.reachable(who,sq) then return false end
    forceDropHeavyItems(who)
    local inv=who:getInventory()
    sq:transmitRemoveItemFromSquare(object)
    object:removeFromWorld()
    object:removeFromSquare()
    object:setSquare(nil)
    item:setWorldItem(nil)
    inv:AddItem(item)
    sendAddItemToContainer(inv,item)
    who:setPrimaryHandItem(item)
    who:setSecondaryHandItem(item)
    F.migrateGear(who,item)
    if isServer() then sendEquip(who) end
    return true
end

function ISFieldworksTake:getDuration()
    return self.character:isTimedActionInstant() and 1 or 30
end

function ISFieldworksTake:new(character,sq,id)
    local o=ISBaseTimedAction.new(self,character)
    o.sq,o.id=sq,id
    o.maxTime=o:getDuration()
    return o
end

ISFieldworksPark=ISBaseTimedAction:derive("ISFieldworksPark")

local function offset(n) return type(n)=="number" and n>=0 and n<=1 end

function ISFieldworksPark:isValid()
    local item=F.owned(self.character,self.item)
    return F.pushSpec(item)~=nil and F.reachable(self.character,self.sq)
        and self.sq:getTotalWeightOfItemsOnFloor()+item:getUnequippedWeight()<=50
end

function ISFieldworksPark:perform()
    ISInventoryPage.renderDirty=true
    ISBaseTimedAction.perform(self)
end

function ISFieldworksPark:complete()
    if isClient() then return false end
    if not (self:isValid() and offset(self.x) and offset(self.y) and type(self.turn)=="number") then return false end
    local who,item=self.character,F.owned(self.character,self.item)
    local placed=self.sq:AddWorldInventoryItem(item,self.x,self.y,0,false)
    if not placed then return false end
    placed:setWorldZRotation(self.turn)
    local object=placed:getWorldItem()
    if object then
        object:setIgnoreRemoveSandbox(true)
        object:setExtendedPlacement(false)
        object:transmitCompleteItemToClients()
    end
    if who:getPrimaryHandItem()==item then who:setPrimaryHandItem(nil) end
    if who:getSecondaryHandItem()==item then who:setSecondaryHandItem(nil) end
    local inv=who:getInventory()
    inv:Remove(item)
    sendRemoveItemFromContainer(inv,item)
    if isServer() then sendEquip(who) end
    return true
end

function ISFieldworksPark:getDuration()
    return self.character:isTimedActionInstant() and 1 or 12
end

function ISFieldworksPark:new(character,item,sq,x,y,turn)
    local o=ISBaseTimedAction.new(self,character)
    o.item,o.sq,o.x,o.y,o.turn=item,sq,x,y,turn
    o.stopOnWalk,o.stopOnRun=false,false
    o.maxTime=o:getDuration()
    return o
end
