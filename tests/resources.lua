-- Full planner -> snapshot -> live target -> resource debit, with a competing player.
-- Optional stock-method check in Lua 5.1: pass the game's media/lua folder
-- as an argument to assert(loadfile("tests/resources.lua")).
local nativeLua=...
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

-- A bent pipeline with a branch. The inner crop touches two segments.
if nativeLua then
    -- Load just the native method definitions. Keep our isolated world,
    -- inventory, climate, networking and player fixtures below.
    package.loaded["Map/SGlobalObject"]=true
    SGlobalObject={derive=function() return {} end}
    dofile(nativeLua.."/server/Farming/SPlantGlobalObject.lua")
    farming_vegetableconf={props={Peas={}}}
    function getClimateManager() return {getSeasonName=function() return "Spring" end} end
    function ZombRand() return 5 end
end
local farm={}
function grid:getGridSquare(x,y,z)
    return z==0 and farm[x..","..y] or nil
end
local function plot(x,y)
    local key=x..","..y
    if farm[key] then return farm[key] end
    local sq=square(x)
    sq.loose=list({})
    function sq:getY() return y end
    function sq:getWorldObjects() return self.loose end
    function sq:isSomethingTo(other) return self.wall==other end
    farm[key]=sq
    return sq
end
local function pipe(x,y,id)
    local sq=plot(x,y)
    local segment={hp=4,id=id}
    function segment:getFullType() return "Base.MetalPipe" end
    function segment:getID() return self.id end
    function segment:getCondition() return self.hp end
    table.insert(sq.loose,{getItem=function() return segment end})
    return segment
end
local function crop(x,y,mildew)
    local q=plant(plot(x,y),100,100)
    q.fertilizer,q.mildewLvl,q.fliesLvl,q.slugsLvl=0,mildew,0,0
    function q:fertilize(args)
        assert(args.skill==3 and not args.compost and self.fertilizer==0)
        self.fertilizer=1
        self:saveData()
    end
    local function cure(field)
        return function(self,source,n,skill)
            assert(not source and n==1 and skill==3 and self[field]>0)
            self[field]=math.max(0,self[field]-10-skill)
            self:saveData()
        end
    end
    q.cureMildew=cure("mildewLvl")
    q.cureFlies=cure("fliesLvl")
    q.cureSlugs=cure("slugsLvl")
    if nativeLua then
        q.health,q.nextGrowing,q.nbOfGrow=70,100,1
        q.fertilize,q.fertilize2=SPlantGlobalObject.fertilize,SPlantGlobalObject.fertilize2
        q.cureMildew=SPlantGlobalObject.cureMildew
        q.cureFlies=SPlantGlobalObject.cureFlies
        q.cureSlugs=SPlantGlobalObject.cureSlugs
        function q:hasVisibleFlies() return self.fliesLvl>0 end
        function q:getSquare() return nil end
    end
    return q
end
local function supply(who,name,amount)
    local it=who:add(name,true)
    it.uses=amount
    function it:getCurrentUses() return self.uses end
    function it:UseAndSync() assert(self.uses>0) self.uses=self.uses-1 end
    return it
end
local here=plot(-1,0)
local inlet=plot(0,0)
local operator,competitor=player("Operator"),player("Competitor")
Perks={Farming="Farming"}
for _,who in ipairs({operator,competitor}) do
    function who:getCurrentSquare() return here end
    function who:getPerkLevel(k) assert(k==Perks.Farming) return 3 end
end
local tool=operator:add("ChemicalInjector")
local second=competitor:add("ChemicalInjector")
local milk="@mildew"
local function inspect(mode)
    return F.injectPlan(operator,inlet,mode or milk,tool)
end
local function apply(key,mode,snap)
    mode=mode or milk
    snap=snap or F.snapshot(operator,inlet,1,1,"carry",mode)
    return F.work(operator,tool,inlet,1,1,mode,0,"carry",key,snap)
end
assert(not F.pipeAt(nil) and inspect().block=="Pipe")
assert(F.injectPlan(operator,nil,milk).block=="Unavailable")
local firstPipe=pipe(0,0,100)
pipe(0,0,101)
assert(F.pipeAt(inlet)==firstPipe and inspect().block=="Crop")
local bridge=pipe(1,0,102)
pipe(2,0,103)
pipe(2,1,104)
local north,south,inside,far=crop(0,-1,28),crop(0,1,0),crop(1,1,3),crop(3,1,2)
local isolated=crop(5,1,22)
pipe(4,1,105)
assert(inspect().block=="NoTreatment" and inspect("@unknown").block=="NoTreatment")
local one=supply(operator,"GardeningSprayMilk",1)
local two=supply(operator,"GardeningSprayMilk",2)
local rival=supply(competitor,"GardeningSprayMilk",8)
local layout=inspect()
assert(layout.supply==3 and layout.count==3 and #layout.cells==4 and #layout.pipes==4)
assert(layout.active[1] and layout.active[3] and layout.active[4] and layout.reason[2]=="Healthy")
assert(layout.snapshot==F.snapshot(operator,inlet,1,1,"carry",milk))
SandboxVars.Fieldworks.HoseReach=1
assert(inspect().count==1 and #inspect().pipes==1)
SandboxVars.Fieldworks.HoseReach=3
assert(inspect().count==2)
SandboxVars.Fieldworks.HoseReach=nil
inlet.protected=true
assert(inspect().block=="Safehouse")
inlet.protected=nil
plot(1,0).protected=true
assert(inspect().count==1)
plot(1,0).protected=nil
inlet.wall=plot(1,0)
assert(inspect().count==1)
inlet.wall=nil
plot(3,1).protected=true
assert(inspect().count==2)
plot(3,1).protected=nil
bridge.hp=0
assert(inspect().count==1 and not apply("disconnected",milk,layout.snapshot))
bridge.hp=4
bridge.id=111
assert(not apply("replaced-pipe",milk,layout.snapshot))
bridge.id=102
assert(one.uses==1 and two.uses==2 and not tool.md.FWLife)
local function compete(snapshot)
    return F.work(competitor,second,inlet,1,1,milk,0,"carry","other",snapshot)
end
ok,count,reason,indices=apply("treat",milk,layout.snapshot)
assert(ok and count==3 and indices=="134" and not reason)
assert(north.mildewLvl==15 and south.mildewLvl==0 and inside.mildewLvl==0 and far.mildewLvl==0)
assert(inside.obj.md.FWPlotRevision==1 and not south.saved and isolated.mildewLvl==22)
assert(one.uses==0 and two.uses==0 and tool.md.FWGearRevision==3 and F.pipeAt(inlet)==firstPipe)
assert(not compete(layout.snapshot) and rival.uses==8 and not second.md.FWLife)
two.uses=1
assert(not apply("treat") and two.uses==1)
north.mildewLvl=0
assert(inspect().block=="Healthy" and not apply("healthy") and two.uses==1)
local fertilizer=supply(operator,"Fertilizer",8)
south.compost=true
north.compost="false"
inside.fertilizer=1
assert(inspect("@fertilizer").count==2)
assert(apply("feed","@fertilizer") and fertilizer.uses==6)
assert(north.fertilizer==1 and far.fertilizer==1 and inside.fertilizer==1 and south.fertilizer==0)
if nativeLua then assert(north.nextGrowing==60 and north.health==80 and north.bonusYield) end
assert(not apply("overfeed","@fertilizer") and fertilizer.uses==6)
local aphids=supply(operator,"GardeningSprayAphids",3)
south.aphidLvl,south.fliesLvl,far.fliesLvl=29,5,10
assert(inspect("@insecticide").block=="NoTreatment")
local insecticide=supply(operator,"GardeningSprayCigarettes",1)
ok,count,reason,indices=apply("flies","@insecticide")
assert(ok and count==1 and reason=="NoTreatment" and indices=="2")
assert(south.fliesLvl==0 and far.fliesLvl==10 and south.aphidLvl==29 and aphids.uses==3 and insecticide.uses==0)
local slugs=supply(operator,"SlugRepellent",4)
north.slugsLvl,inside.slugsLvl=1,18
tool.md.FWLife=.1
assert(inspect("@slugs").count==1)
ok,count,reason=apply("slugs","@slugs")
assert(ok and count==1 and reason=="Broken" and slugs.uses==3)
assert(north.slugsLvl==0 and inside.slugsLvl==18 and tool.md.FWLife==0)
tool.md.FWLife=900
assert(apply("slugs2","@slugs") and inside.slugsLvl==5 and slugs.uses==2)
assert(inside.waterLvl==100 and inside.fertilizer==1)

-- A long run of healthy plants cannot hide a sick one. Enforce eight
-- unique targets per action even on a network with more available doses.
farm={}
here=plot(-1,0)
inlet=plot(0,0)
local beds={}
for x=0,7 do
    pipe(x,0,200+x)
    beds[#beds+1]=crop(x,1,0)
    beds[#beds+1]=crop(x,-1,0)
end
beds[16].mildewLvl=4
assert(inspect().count==1 and #inspect().cells==8 and inspect().active[8])
for _,q in ipairs(beds) do q.mildewLvl=8 end
supply(operator,"GardeningSprayMilk",9)
assert(inspect().count==8 and #inspect().cells==8)
ok,count,reason,indices=apply("eight")
assert(ok and count==8 and indices=="12345678" and F.injectSupply(operator,milk,true)==2)
assert(inspect().count==2 and beds[9].mildewLvl==8)
print("PASS injector reach, branching, shared targets, four native remedies, pipe removal, replay and crop limits")
