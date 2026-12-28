-- Full planner -> snapshot -> live target -> resource debit, with a competing player.
package.path="Fieldworks/42/media/lua/shared/?.lua;Fieldworks/42/media/lua/server/?.lua;"..package.path
function isClient() return false end
function isServer() return true end
local now,registry,grid=10,{},{}
local function list(t)
    function t:size() return #t end
    function t:get(i) return t[i+1] end
    return t
end
function getGameTime() return {getWorldAgeHours=function() return now end} end
ModData={getOrCreate=function(_,_) return registry end}
SafeHouse={isSafeHouse=function(s) return s.protected end}
function getCell() return grid end
function grid:getGridSquare(x,y,z) if y==0 and z==0 then return self[x] end end
ZomboidGlobals={farmingFluidContainerMillilitresPerUse=200}
Fluid={Water="Water",TaintedWater="TaintedWater",Petrol="Petrol"}
IsoFlagType={canBeCut="cut",canBeRemoved="grass",vegitation="weed"}
IsoObjectType={tree="tree"}
IsoPropertyType={GRASS_FLOOR="lawn"}
local function object(name)
    local o={md={unrelated=81}}
    function o:getModData() return self.md end
    function o:getProperties() return self end
    function o:get(key) if key=="CustomName" then return name end end
    function o:has() return true end
    function o:getType() return name end
    function o:getSprite() return self end
    function o:getName() return name end
    function o:hasProperty(key) return key==name end
    function o:getFluidContainer() return self.fc end
    function o:sync() self.synced=(self.synced or 0)+1 end
    return o
end
local function square(x)
    local s={objects=list({object("floor")})}
    function s:getFloor() return self.objects[1] end
    function s:getObjects() return self.objects end
    function s:getX() return x end
    function s:getY() return 0 end
    function s:getZ() return 0 end
    function s:hasGrave() end
    function s:HasTree() end
    function s:HasStairs() end
    function s:isOutside() return true end
    function s:isVehicleIntersecting() end
    function s:isSomethingTo(sq) return self.wall end
    function s:transmitRemoveItemFromSquare(o)
        for i,it in ipairs(self.objects) do if o==it then table.remove(self.objects,i) return end end
        error("unknown object")
    end
    grid[x]=s
    return s
end
local function plant(s,water,max)
    local p={obj=object("crop"),state="seeded",waterLvl=water,waterNeededMax=max,typeOfSeed="Peas"}
    function p:isAlive() return true end
    function p:getIsoObject() return self.obj end
    function p:saveData() self.saved=true end
    function p:water(_,n)
        assert(n>0 and n<=10)
        self.waterLvl=math.min(100,self.waterLvl+n*10)
        assert(self.waterLvl<=self.waterNeededMax)
        self:saveData()
    end
    s.plant=p
    s.objects[2]=p.obj
    return p
end
local function fluid(amount)
    local fc={amount=amount}
    function fc:isMixture() return self.mixed end
    function fc:contains(type) return type==Fluid.Water end
    function fc:getAmount() return self.amount end
    function fc:adjustAmount(n) assert(n>=0 and n<self.amount) self.amount=n end
    return fc
end
for x=-4,4 do square(x) end
local s=grid[0]
local p=plant(s,21,65)
local near=plant(grid[1],98,100)
local barrel=object("Rain Collector Barrel")
barrel.fc=fluid(1)
grid[-3].objects[2]=barrel
SFarmingSystem={instance={getLuaObjectOnSquare=function(_,sq) return sq.plant end,hasWeeds=function() return false end}}
local function player(name)
    local who={items=list({})}
    function who:getCurrentSquare() return grid[-1] end
    function who:getUsername() return name end
    function who:isDead() end
    function who:getVehicle() end
    function who:getInventory() return self end
    function who:getItems() return self.items end
    function who:getItemById(id) for _,it in ipairs(self.items) do if it.id==id then return it end end end
    function who:Remove(it) for i,held in ipairs(self.items) do if held==it then table.remove(self.items,i) return end end end
    function who:add(kind,base)
        local it=object(kind)
        it.id=#self.items+1
        function it:getID() return self.id end
        function it:getFullType() return (base and "Base." or "Fieldworks.")..kind end
        function it:getContainer() return who end
        self.items[it.id]=it
        return it
    end
    return who
end
function syncItemModData() end
function syncItemFields() end
function sendRemoveItemFromContainer() end
local a,b=player("A"),player("B")
local line,other=a:add("SprayLine"),b:add("SprayLine")
require "Fieldworks_Work"
local F=Fieldworks
assert(F.option("FuelMultiplier")==1 and F.option("WearMultiplier")==1 and F.option("BagSize")==16)
SandboxVars={Fieldworks={FuelMultiplier=15,WearMultiplier=-1,NoiseMultiplier=-9,
    LootMultiplier=0/0,BagSize=999,MulchHours=1.99,HoseReach=2}}
assert(F.cost("BagMower")==.125 and F.option("WearMultiplier")==0 and F.option("NoiseMultiplier")==0)
assert(F.option("LootMultiplier")==1 and F.option("BagSize")==60 and F.option("MulchHours")==1)
assert(F.doses(s,0)==1 and F.doses(s,50)==3 and F.doses(s,90)==4 and F.doses(grid[1],100)==1)
assert(F.waterAvailable(a,s,"barrel")==0)
SandboxVars.Fieldworks={}
assert(F.waterAvailable(a,s,"barrel")==5)
grid[-1].wall=true
assert(F.waterAvailable(a,s,"barrel")==0)
grid[-1].wall=nil
grid[-2].protected=true
assert(F.waterAvailable(a,s,"barrel")==0)
grid[-2].protected=nil
barrel.fc.mixed=true
assert(F.waterAvailable(a,s,"barrel")==0)
barrel.fc.mixed=false
local snapshot=F.snapshot(a,s,3,1,"barrel")
local function spray(who,tool,token,snap,target,source)
    return F.work(who,tool,s,3,1,"",target or 50,source or "barrel",token,snap)
end
grid[-3].objects[2]=nil
assert(not spray(a,line,"missing",snapshot))
grid[-3].objects[2]=barrel
assert(spray(a,line,"A1",snapshot))
assert(p.waterLvl==51 and math.abs(barrel.fc.amount-.4)<.00001 and barrel.synced==1)
assert(not spray(b,other,"B1",snapshot,90) and not other.md.FWLife)
assert(not spray(a,line,"A1",F.snapshot(a,s,3,1,"barrel"),90))
assert(not spray(a,line,"bad",F.snapshot(a,s,3,1,"barrel"),800))
assert(p.waterLvl==51 and barrel.synced==1)
local ok,count,reason,indices=F.work(b,other,s,3,2,"",100,"barrel","B2",F.snapshot(b,s,3,2,"barrel"))
assert(ok and count==2 and indices=="12" and not reason)
assert(p.waterLvl==61 and near.waterLvl==100 and F.doses(s,100)==0 and F.findBarrel(a,s)==0)
p.waterLvl=0
local bottle,flask=a:add("Bottle",true),a:add("Flask",true)
bottle.fc,flask.fc=fluid(.45),fluid(.39)
ok,count,reason=spray(a,line,"A2",F.snapshot(a,s,3,1,"carry"),70,"carry")
assert(ok and count==1 and p.waterLvl==30 and reason=="NoWater")
assert(math.abs(bottle.fc.amount-.05)<.00001 and math.abs(flask.fc.amount-.19)<.00001)
local hoe=a:add("WheelHoe")
local function mulch() return F.work(a,hoe,s,3,1,"@mulch") end
a:add("GrassTuft",true)
assert(not mulch())
for i=1,3 do a:add("GrassTuft",true) end
assert(F.supply(a,"Mulch",nil,true)==2)
assert(mulch() and not mulch() and F.mulched(p.obj) and F.supply(a,"Mulch",nil,true)==1)
s.objects[3]=object("weed")
now=81
F.tendMulch()
assert(#s.objects==2 and next(registry))
s.objects[3]=object("weed")
now=82
F.tendMulch()
assert(not next(registry) and #s.objects==3 and not F.mulched(p.obj))
assert(mulch() and #s.objects==2 and F.supply(a,"Mulch",nil,true)==0)
plant(s,0,100)
F.tendMulch()
assert(not next(registry))
local legacy=object("furrow")
legacy.md.FieldworksRolled=true
assert(F.migratePlot(legacy) and F.migratePlot(legacy) and legacy.md.FieldworksRolled)
assert(legacy.md.unrelated==81 and legacy.md.FWPlotRevision==0)
legacy.md.FieldworksRolled,legacy.md.FWPlotRevision="bad",0/0
assert(F.migratePlot(legacy) and not legacy.md.FieldworksRolled and legacy.md.FWPlotRevision==0)
legacy.md.FWPlotVersion=99
assert(not F.migratePlot(legacy,true) and legacy.md.FWPlotVersion==99)
print("PASS target watering, barrel routing, competing jobs, mulch expiry, plot migrations and host settings")
