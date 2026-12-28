-- Run from Fieldworks in an isolated Lua runtime. The service test uses
-- real gear, service, menu and action code with an in-memory inventory.
package.path="Fieldworks/42/media/lua/shared/?.lua;Fieldworks/42/media/lua/server/?.lua;Fieldworks/42/media/lua/client/?.lua;"..package.path
local client=false
function isClient() return client end
function isServer() return not client end
local opts = {BagSize=16,WearMultiplier=1}
Fluid={Petrol="Petrol",Water="Water"}
ItemTag={PETROL="PETROL"}
IsoPropertyType={GRASS_FLOOR="grass"}
Fieldworks={}
local F=Fieldworks
function F.option(key) return opts[key] end
function F.cost(kind) return kind=="BagMower" and .025 or .040 end
function F.kind(it)
    if it then return it.full:match("^Fieldworks%.(.+)$") end
end
function F.owned(player,it)
    if not player or player.dead or not it or it.container~=player.inv or
       player.inv:getItemById(it:getID())~=it then return nil end
    return it
end
package.loaded.Fieldworks_Core=true
package.loaded["TimedActions/ISBaseTimedAction"]=true
ISBaseTimedAction={}
function ISBaseTimedAction:derive() return setmetatable({}, {__index=self}) end
function ISBaseTimedAction:new(who) return setmetatable({character=who},{__index=self}) end
function ISBaseTimedAction:stop() self.stopped=true end
function ISBaseTimedAction:perform() self.done=true end
function ISBaseTimedAction:setActionAnim(anim) assert(anim=="Loot") end
function ISBaseTimedAction:setAnimVariable(k,v) assert(k=="LootPosition" and v=="Low") end
function ISBaseTimedAction:getJobDelta() return .25 end
ISTimedActionQueue={add=function(job) ISTimedActionQueue.last=job end}
Metabolics={LightWork=true}
function getText(name) return name end
require "Fieldworks_ServiceServer"
require "Fieldworks_ServiceMenu"
local function list()
    local items={}
    function items:get(i) return self[i+1] end
    function items:size() return #self end
    return items
end
local player={inv={items=list()}}
local inv=player.inv
function player:getInventory() return self.inv end
function player:isTimedActionInstant() return false end
function player:setMetabolicTarget(t) assert(t==true) end
function player:reportEvent(k) assert(k=="EventLootItem") end
function inv:getItems() return self.items end
function inv:getItemById(id)
    for _,v in ipairs(self.items) do if v.id==id then return v end end
end
function inv:AddItem(it)
    assert(not it.container)
    table.insert(self.items,it)
    it.container=self
    return it
end
function inv:Remove(it)
    for n,v in ipairs(self.items) do
        if v==it then table.remove(self.items,n) v.container=nil return end
    end
    error("Not carried")
end
local nextID,synced,added,removed=0,0,0,0
function syncItemFields(who,it) assert(who==player and it.container==inv) end
function syncItemModData(who,it) assert(who==player and it.container==inv) synced=synced+1 end
function sendRemoveItemFromContainer(where,it) assert(where==inv and not it.container) removed=removed+1 end
function sendAddItemToContainer(where,it) assert(where==inv and it.container==inv) added=added+1 end
local fail=nil
function instanceItem(full)
    if fail==full then return nil end
    nextID=nextID+1
    local it={full=full,id=nextID,data={},weight=0}
    function it:getID() return self.id end
    function it:getFullType() return self.full end
    function it:getDisplayName() return self.full end
    function it:getContainer() return self.container end
    function it:getModData() return self.data end
    function it:getActualWeight() return self.weight end
    function it:setActualWeight(n) self.weight=n end
    function it:setCustomWeight(v) self.custom=v end
    function it:getFluidContainer() return self.fluid end
    function it:hasTag(tag) return tag==ItemTag.PETROL and self.petrol end
    function it:isFavorite() return self.favorite end
    function it:isEquipped() return self.equipped end
    function it:setJobType(n) self.job=n end
    function it:setJobDelta(v) self.progress=v end
    return it
end
local function equip(name)
    return inv:AddItem(instanceItem("Fieldworks."..name))
end
local function can(kind,amount,capacity,mixture,tag)
    local bottle=inv:AddItem(instanceItem("Base.PetrolCan"))
    bottle.petrol=tag
    local fluid={litres=amount,kind=kind,capacity=capacity,mixture=mixture}
    bottle.fluid=fluid
    function fluid:getAmount() return self.litres end
    function fluid:contains(k) return self.kind==k end
    function fluid:isMixture() return self.mixture end
    function fluid:isEmpty() return self.litres==0 end
    function fluid:getFreeCapacity() return self.capacity-self.litres end
    function fluid:adjustAmount(n)
        assert(n>=0 and n<=self.capacity+.000001)
        self.litres=n
    end
    function fluid:addFluid(k,n)
        assert(self:isEmpty() and k==Fluid.Petrol)
        self.kind=k
        self:adjustAmount(n)
    end
    return bottle
end
local function server(tool,op,part)
    return F.service(player,tool,op,part,F.gear(tool).revision)
end
local function near(a,b) assert(math.abs(a-b)<.000001,tostring(a).." / "..tostring(b)) end
local mower=equip("BagMower")
local tiller=equip("PowerTiller")
-- Migrate existing and damaged data, including temporarily overfull bags.
mower.data={FWClippings=13,untouched={n=8}}
opts.BagSize=6
assert(F.gear(mower).clippings==13 and F.gear(mower).capacity==6)
assert(not mower.data.FWGearVersion)
assert(F.migrateGear(player,mower) and mower.data.FWGearVersion==1)
assert(mower.data.untouched.n==8 and mower.data.FWClippings==13)
assert(F.migrateGear(player,mower) and synced==1)
near(mower.weight,9.3)
assert(not F.useGear(player,mower,nil,false))
assert(F.setBag(player,mower,0))
opts.BagSize=16
tiller.data={FWLife=0/0,FWFuel="x",FWClippings=-4,FWCanvas=true,FWEdge=1300,FWGearRevision=-3}
assert(F.migrateGear(player,tiller))
local g=F.gear(tiller)
assert(g.life==1000 and g.edge==1000 and g.fuel==0 and g.revision==0 and not g.canvas)
tiller.data.FWGearVersion=42
assert(not F.migrateGear(player,tiller) and not F.gearReady(tiller))
tiller.data.FWGearVersion=1
-- Reject mixtures, non-fuel and duplicate or changed requests.
local mix=can(Fluid.Petrol,3,10,true,true)
local dirty=can(Fluid.Water,.4,1,false,false)
local fuel=can(Fluid.Petrol,1.9,10,false,true)
local small=can(Fluid.Petrol,.45,.5,false,true)
local waterBottle=can(nil,0,1,false,false)
local empty=can(nil,0,.25,false,true)
assert(not server(tiller,"Fill",mix) and not server(tiller,"Fill",dirty))
assert(not server(tiller,"NotAService",fuel))
local rev=F.gear(tiller).revision
assert(server(tiller,"Fill",fuel))
near(fuel.fluid.litres,.4)
near(tiller.weight,10.5)
assert(F.gearRange(tiller)==37)
assert(not F.service(player,tiller,"Drain",small,rev))
assert(not server(tiller,"Fill",fuel) and not server(tiller,"Drain",waterBottle))
assert(server(tiller,"Drain",small) and server(tiller,"Drain",empty))
near(small.fluid.litres,.5)
near(empty.fluid.litres,.25)
near(F.gear(tiller).fuel,1.2)
assert(F.useGear(player,tiller,nil,true))
near(F.gear(tiller).fuel,1.16)
near(F.gear(tiller).fuel+small.fluid.litres+empty.fluid.litres+fuel.fluid.litres,1.9+.45-.04)
assert(server(mower,"Fill",fuel))
near(F.gear(mower).fuel,.4)
assert(F.gearRange(mower)==16)
-- A full collector prevents both wear and fuel cost. Downsizing only
-- succeeds when it retains every tuft and returns the previous bag.
local canvas=equip("CanvasCatcher")
assert(server(mower,"FitCanvas",canvas) and not canvas.container)
local light=inv.items[#inv.items]
assert(light.full=="Fieldworks.LightCatcher" and F.gear(mower).capacity==32)
near(mower.weight,8.70)
for _=1,16 do assert(F.useGear(player,mower,nil,true)) end
near(mower.weight,11.5)
local full=F.gear(mower)
assert(full.clippings==32 and F.gearRange(mower)==0)
assert(not F.useGear(player,mower,nil,false) and F.gear(mower).life==full.life)
assert(not server(mower,"FitLight",light) and light.container==inv)
assert(F.setBag(player,mower,9) and server(mower,"FitLight",light))
near(mower.weight,8.90)
assert(F.gear(mower).clippings==9 and F.gear(mower).capacity==16)
assert(not F.useGear(player,mower,nil,true))
-- Hard ground increases wear. Each accepted pass changes the condition
-- exactly once, while attempts after a part hits zero never charge.
local function square(grass)
    local props={has=function(_,tag) assert(tag=="grass") return grass end}
    local floor={getProperties=function() return props end}
    return {getFloor=function() return floor end}
end
local grass,hard=square(true),square(false)
near(F.gearWear(tiller,grass),2)
near(F.gearWear(tiller,hard),3)
opts.WearMultiplier=0
local life=F.gear(tiller).life
assert(F.useGear(player,tiller,hard,false) and F.gear(tiller).life==life)
opts.WearMultiplier=1
local replaced,repairs=0,0
for i=1,1000 do
    local ok,reason=F.gearReady(tiller)
    if not ok then
        local before=F.gear(tiller).revision
        assert(not F.useGear(player,tiller,hard,false) and before==F.gear(tiller).revision)
        if reason=="Broken" then
            assert(server(tiller,"Repair",equip("ServiceKit")))
            repairs=repairs+1
        end
        if F.gear(tiller).edge<=0 then
            local replacement=equip("TillerTines")
            assert(not server(mower,"FitTines",replacement))
            assert(server(tiller,"FitTines",replacement))
            assert(inv.items[#inv.items].full=="Fieldworks.WornTines")
            replaced=replaced+1
        end
    end
    assert(F.useGear(player,tiller,i%2==0 and grass or hard,false))
end
assert(replaced>5 and repairs>1)
local blade=equip("MowerBlade")
blade.favorite=true
assert(not server(mower,"FitBlade",blade))
blade.favorite=false
fail="Fieldworks.BluntBlade"
assert(not server(mower,"FitBlade",blade) and blade.container==inv)
fail=nil
assert(server(mower,"FitBlade",blade) and not blade.container and F.gear(mower).edge==1000)
assert(inv.items[#inv.items].full=="Fieldworks.BluntBlade")
-- Salvage must never yield as much material as building the same item.
local file=assert(io.open("Fieldworks/42/media/scripts/Fieldworks_Recipes.txt","r"))
local recipes=file:read("*a")
file:close()
for kind,items in pairs(F.salvage) do
    local recipe=recipes:match("craftRecipe CraftFW"..kind.."%s*{(.-)outputs")
    if kind=="SprayLine" then
        -- The retired v0.4 reel can still return parts in existing saves.
        assert(not recipe)
        recipe="item 3 [Base.RubberHose], item 2 [Base.ScrapMetal],"
    end
    assert(recipe,kind)
    for _,row in ipairs(items) do
        local input=tonumber(recipe:match("item (%d+) %["..row[1]:gsub("%.","%%.").."%]"))
        assert(input and input>row[2] and row[2]>0)
    end
    local target=equip(kind)
    assert(not server(target,"Salvage",target))
    target.data.FWLife=0
    target.equipped=true
    assert(not server(target,"Salvage",target))
    target.equipped=false
    target.favorite=true
    assert(not server(target,"Salvage",target))
    target.favorite=false
    if kind=="BagMower" then
        target.data.FWClippings=3
        assert(not server(target,"Salvage",target))
        target.data.FWClippings=0
    end
    local count=added
    assert(server(target,"Salvage",target) and added>count)
    assert(not server(target,"Salvage",target))
end
-- The service submenu queues a timed action, with no transfer on cancel.
ISContextMenu={}
function ISContextMenu:getNew() return setmetatable({},{__index=self}) end
function ISContextMenu:addOption(label,who,fn,...)
    local args={...}
    local option={name=label,click=function() fn(who,(table.unpack or unpack)(args)) end}
    table.insert(self,option)
    return option
end
function ISContextMenu:addSubMenu(opt,menu) opt.child=menu end
local context=ISContextMenu:getNew()
F.serviceMenu(context,player,mower)
local service=context[1].child
local fill
for _,opt in ipairs(service) do
    if opt.name=="ContextMenu_FWService_Fill" then fill=opt.child[1] end
end
assert(fill)
fill.click()
local job=ISTimedActionQueue.last
assert(job:isValid())
job:start()
job:update()
assert(mower.progress==.25)
job:stop()
assert(mower.progress==0 and job.stopped and F.gear(mower).fuel==0)
fill.click()
job=ISTimedActionQueue.last
client=true
assert(not job:complete())
client=false
assert(job:complete() and not job:complete() and not job:isValid())
job:perform()
assert(job.done and F.gear(mower).fuel>0)
-- Worn finishes follow frame condition. A blocked salvage menu shows
-- only the steps that still apply to that particular machine.
local function options(tool)
    local menu=ISContextMenu:getNew()
    F.serviceMenu(menu,player,tool)
    local byKey={}
    for _,entry in ipairs(menu[1].child) do
        local key=entry.name:match("^ContextMenu_FWService_(.+)")
        if key then byKey[key]=entry end
    end
    return byKey
end
assert(F.gear(mower).finish=="Clean")
mower.data.FWLife=700
assert(F.gear(mower).finish=="Scuffed")
mower.data.FWLife=300
assert(F.gear(mower).finish=="Rusty")
mower.data.FWLife=0
mower.favorite=true
local blocked=options(mower)
assert(blocked.Protect and blocked.LightFirst and blocked.DrainFirst and not blocked.Salvage)
assert(not server(mower,"Salvage",mower))
local brokenHoe=equip("WheelHoe")
brokenHoe.data.FWLife=0
brokenHoe.equipped=true
local caution=options(brokenHoe)
assert(caution.Protect and not caution.LightFirst and not caution.DrainFirst)
brokenHoe.equipped=false
local salvage=options(brokenHoe).Salvage
assert(salvage.child[1].name=="ContextMenu_FWService_Confirm")
salvage.child[1].click()
assert(brokenHoe.container==inv)
assert(ISTimedActionQueue.last:complete() and not brokenHoe.container)
print("Gear checks passed, including fuel conservation, 1000 work tiles, bag swaps, service and salvage")
