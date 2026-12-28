-- Standalone mock farm. Run from the project root in a clean Lua 5.1 VM.
package.path = "Fieldworks/42/media/lua/shared/?.lua;Fieldworks/42/media/lua/client/?.lua;"..package.path
package.loaded.Fieldworks_Action=true
package.loaded["TimedActions/ISBaseTimedAction"]=true
ISBaseTimedAction={derive=function() return {} end}
Events={OnPlayerUpdate={Add=function() end}}
local messages,jobs={},{}
function isClient() return false end
function isServer() return true end
local now=4397592
function getTimestampMs() return now end
function instanceof(item,name) return item.class==name end
function getText(key,a,b)
    if key=="IGUI_Fieldworks_Reason_Missing" then return key end
    return key:gsub("^IGUI_Fieldworks_","")..(a and " "..a or "")..(b and " "..b or "")
end
HaloTextHelper={addText=function(_,s) messages[#messages+1]=s end}
SafeHouse={isSafeHouse=function(sq) return sq.protected end}
CFarmingSystem={instance={getLuaObjectOnSquare=function(_,sq) return sq.crop end}}
SFarmingSystem=CFarmingSystem
ISTimedActionQueue={add=function(job)
    if job.token then jobs[#jobs+1]=job end
    return jobs
end}
ISWalkToTimedAction={new=function(_,player,sq) assert(not sq.crop and sq:canStand()) return {to=sq} end}
ISFieldworksAction={new=function(_,player,item,sq,dir,len,seed,target,source,token)
    return {character=player,item=item,sq=sq,direction=dir,length=len,seedType=seed,
        waterTarget=target,source=source,token=token}
end}
Fluid={Water="water",Petrol="petrol",TaintedWater="tainted"}
ItemTag={IS_CUTTING=4}
ZomboidGlobals={farmingFluidContainerMillilitresPerUse=200}
local a,b="Base.CarrotSeed","Base.CornSeed"
farming_vegetableconf={props={Carrots={seedName=a},Corn={seedName=b}}}
require "Fieldworks_Rows"
local F=Fieldworks
assert(F.rowReason("Missing")=="Reason_Unavailable")
local world,square={},{}
function square:getFloor() return not self.noFloor end
function square:getX() return self.x end
function square:getY() return self.y end
function square:getZ() return 0 end
function square:isOutside() return not self.indoor end
function square:HasTree() return self.tree end
function square:HasStairs() return self.stairs end
function square:hasGrave() return self.grave end
function square:isVehicleIntersecting() return self.vehicle end
function square:isSomethingTo(other) return self.wall==other end
function square:canStand() return not self.impassable end
local function at(x,y)
    local key=x..","..y
    if not world[key] then world[key]=setmetatable({x=x,y=y},{__index=square}) end
    return world[key]
end
local cell={getGridSquare=function(_,x,y,z) assert(z==0) return at(x,y) end}
function getCell() return cell end
local slots={}
function slots:get(i) return self[i+1] end
function slots:size() return #self end
function slots:getItems() return self end
function slots:getItemById(id) return self[id] end
function slots:Remove(item)
    for i,it in ipairs(self) do
        if it==item then table.remove(self,i) return end
    end
    error("Inventory item already consumed")
end
local function player(i)
    return {md={},getModData=function(self) return self.md end,getPlayerNum=function() return i end,
        getUsername=function() return "Gardener"..i end,getInventory=function() return slots end,
        isDead=function() return false end,getVehicle=function() return nil end,
        getCurrentSquare=function() return at(0,-1) end}
end
local gardener,other=player(0),player(1)
local function add(id,fluid,litres)
    local it={id=#slots+1,md={}}
    function it:getType() return id:match("%.(.+)") end
    function it:getFullType() return id end
    function it:getContainer() return slots end
    function it:getID() return self.id end
    function it:getModData() return self.md end
    function it:getFluidContainer() return self.fc end
    if fluid then
        it.fc={amount=litres,getAmount=function(self) return self.amount end,
            adjustAmount=function(self,n) assert(n>=0 and n<self.amount) self.amount=n end,
            isMixture=function() return false end,contains=function(_,x) return x==fluid end}
    end
    slots[it.id]=it
    return it
end
local dibbler=add("Fieldworks.RowDibbler")
local mower,tiller=add("Fieldworks.BagMower"),add("Fieldworks.PowerTiller")
local hose,hoe=add("Fieldworks.SprayLine"),add("Fieldworks.WheelHoe")
local names={[a]="Zanahoria",[b]="Maíz"}
local prefs={length=5,side="Far",seed=a,alternate=b,spacing=2,names=names}
F.rememberRow(gardener,"RowDibbler",prefs)
assert(gardener.md.FieldworksPrefs.version==2 and not gardener.md.FieldworksPrefs.RowDibbler.names)
assert(F.rowPrefs(gardener,"RowDibbler",names).alternate==b)
local missing=F.rowPrefs(gardener,"RowDibbler",{[a]="Carrot"})
assert(not missing.alternate and not missing.length)
assert(not F.rowPrefs(other,"RowDibbler",names).length)
other.md.FieldworksPrefs={RowDibbler={length="3",seed="old",spacing=32}}
local old=F.rowPrefs(other,"RowDibbler",names)
assert(old.length==3 and old.spacing==1 and not old.seed and old.side=="Near")
other.md.FieldworksPrefs={SprayLine={length=-2,source="lake",target=120}}
old=F.rowPrefs(other,"SprayLine")
assert(not old.length and old.source=="carry" and old.target==0)
other.md.FieldworksPrefs=true
assert(F.rowPrefs(other,"WheelHoe").spacing==1)
add(a)
add(a)
add(b)
local cutting=add(b)
cutting.class="Food"
function cutting:isRotten() return false end
function cutting:isCooked() return false end
function cutting:isBurnt() return false end
function cutting:isFresh() return false end
function cutting:hasTag(t) return t==ItemTag.IS_CUTTING end
function F.inspect(kind,sq,who) return not sq.skip,sq.skip end
function F.doses(sq,target) return sq.dose or 1 end
local function plan(item,cfg,dir,length)
    cfg=cfg or {side="Near"}
    return F.planRow(gardener,item,at(0,0),dir or 3,length or 5,cfg,F.rowBudget(gardener,item,cfg))
end
for dir,v in ipairs(F.directions) do
    local d,n=F.rowExtent(0,0,v[1]*33,v[2]*33,5)
    assert(dir==d and n==5)
    d,n=F.rowExtent(0,0,-v[1]*2,-v[2]*2,8)
    assert(d==(dir+1)%4+1 and n==3)
    local p=plan(dibbler,prefs,dir)
    assert(p.count==3 and p.active[1] and p.active[3] and p.active[5])
    assert(p.steps[2].seed==b and p.steps[3].seed==a and p.reason[2]=="Spacing")
    assert(F.rowCost(p,prefs)=="Seeds 2 Zanahoria  /  Seeds 1 Maíz")
    local middle=at(2*v[1],2*v[2])
    middle.skip="Furrow"
    p=plan(dibbler,prefs,dir)
    assert(p.count==2 and p.steps[2].index==5 and p.steps[2].seed==a)
    middle.skip=nil
    middle.wall=at(3*v[1],3*v[2])
    p=plan(dibbler,prefs,dir)
    assert(p.count==2 and p.reason[4]=="Wall" and p.reason[5]=="Past")
    middle.wall=nil
end
prefs.spacing=1
local p=plan(dibbler,prefs)
assert(p.count==3 and p.reason[4]=="NoSeed" and p.reason[5]=="NoSeed")
prefs.spacing=3
p=plan(dibbler,prefs)
assert(p.count==2 and p.active[4] and p.steps[2].seed==b)

-- Prefer the requested side, fall back around fences, never walk on a crop.
local near,far=at(0,-1),at(0,1)
assert(plan(hoe).steps[1].spot==near)
assert(plan(hoe,{side="Far"}).steps[1].spot==far)
near.crop=true
assert(plan(hoe).steps[1].spot==far)
for _,key in ipairs({"protected","vehicle","tree","grave","stairs","impassable","noFloor","indoor","crop"}) do
    far[key]=true
    assert(plan(hoe).reason[1]=="Path",key)
    far[key]=nil
end
at(0,0).wall=far
assert(plan(hoe).reason[1]=="Path")
at(0,0).wall,near.crop=nil,nil
for key,reason in pairs({protected="Safehouse",tree="Blocked",noFloor="Unavailable",indoor="Inside"}) do
    at(2,0)[key]=true
    assert(plan(hoe).reason[3]==reason)
    at(2,0)[key]=nil
end

local petrol=add("Base.JerryCan",Fluid.Petrol,.049)
add("Base.JerryCan",Fluid.Petrol,.003)
mower.md.FWFuel=.050
assert(plan(mower).count==3)
mower.md.FWClippings=14
p=plan(mower)
assert(p.count==1 and p.short=="BagFull" and F.rowCost(p,{})=="Fuel 25  /  Bag 0 16")
mower.md.FWCanvas=true
assert(plan(mower).count==3)
tiller.md.FWFuel=.04
p=plan(tiller)
assert(p.count==2 and p.short=="NoFuel" and F.rowCost(p,{})=="Fuel 80")
tiller.md.FWEdge=5
assert(plan(tiller).short=="Dull" and plan(tiller).count==1)
tiller.md.FWLife=0
assert(plan(tiller).count==0 and plan(tiller).short=="Broken")
add("Base.GrassTuft")
add("Base.GrassTuft")
add("Base.GrassTuft")
local mulch={mulch=true}
p=plan(hoe,mulch)
assert(p.count==1 and p.steps[1].seed=="@mulch" and p.short=="NoGrass" and F.rowCost(p,mulch)=="Grass 2")
local water=add("Base.Bottle",Fluid.Water,.99)
add("Base.Bottle",Fluid.Water,.05)
at(0,0).dose,at(1,0).dose,at(2,0).dose=0,3,2
local cfg={source="carry",target=70,side="Near"}
p=plan(hose,cfg)
assert(p.reason[1]=="Wet" and p.count==2 and p.doses==4 and p.short=="NoWater" and F.rowCost(p,cfg)=="Units 800")
assert(F.queueRow(gardener,hose,at(0,0),3,5,cfg))
assert(#jobs==1 and jobs[1].source=="carry" and jobs[1].waterTarget==70 and jobs[1].length==5)
F.rowResult(gardener,jobs[1].token,true,2,"NoWater","23")
assert(messages[#messages]=="Finished 2 3  ·  Reason_NoWater" and not F.canResume(gardener,hose))

-- The injector addresses one inlet while the results refer to individual
-- crops on both branches. Re-plan the entire network after an interruption.
do
    local inlet,extension=at(0,0),at(1,0)
    local west,north,south=at(-1,0),at(0,-1),at(0,1)
    local injector=add("Fieldworks.ChemicalInjector")
    local spray=add("Base.GardeningSprayCigarettes")
    local uses=2
    function spray:getCurrentUses() return uses end
    local function pipe(sq,id)
        local item={getFullType=function() return "Base.MetalPipe" end,
            getCondition=function() return 2 end,getID=function() return id end}
        sq.pipes={size=function() return 1 end,
            get=function() return {getItem=function() return item end} end}
    end
    function square:getWorldObjects() return self.pipes end
    local original=F.target
    function F.target(kind,sq)
        if kind~="ChemicalInjector" then return original(kind,sq) end
        if sq.crop then return {plant=sq.crop,object={getModData=function() return {} end}} end
    end
    local mix={treatment="@insecticide",label="Insecticide"}
    local function preview() return F.pipePreview(gardener,injector,inlet,mix.treatment) end
    assert(preview().block=="Pipe" and F.rowLimit("ChemicalInjector")==1)
    pipe(inlet,501)
    pipe(extension,502)
    assert(preview().block=="Crop")
    west.crop,south.crop,at(1,1).crop={fliesLvl=0},{fliesLvl=4},{fliesLvl=2}
    local plan=preview()
    assert(#plan.pipes==2 and plan.sourceSpot==north and plan.count==2 and plan.length==3)
    assert(plan.reason[1]=="Healthy" and plan.active[2] and plan.active[3])
    assert(F.rowCost(plan,mix)=="DoseCount 2 2")
    north.impassable,extension.impassable=true,true
    assert(preview().block=="Path" and preview().count==0)
    extension.impassable=nil
    assert(preview().sourceSpot==extension)
    north.impassable=nil
    uses=1
    assert(preview().short=="NoTreatment" and preview().count==1)
    jobs={}
    assert(F.queueRow(gardener,injector,inlet,1,1,mix) and #jobs==1)
    local batch=jobs[1]
    assert(batch.length==1 and batch.direction==1 and batch.seedType==mix.treatment and batch.sq==inlet)
    F.rowCancelled(batch)
    assert(F.canResume(gardener,injector) and not F.canResume(other,injector))
    inlet.pipes=nil
    assert(not F.resumeRow(gardener,injector) and #jobs==1)
    pipe(inlet,503)
    assert(F.resumeRow(gardener,injector) and #jobs==2)
    F.rowResult(gardener,jobs[2].token,true,1,"NoTreatment","2")
    assert(messages[#messages]=="Treated 1 2  ·  Reason_NoTreatment" and not F.canResume(gardener,injector))
    assert(not F.rowBusy(gardener))
    west.crop,south.crop,at(1,1).crop=nil,nil,nil
    inlet.pipes,extension.pipes=nil,nil
    F.target=original
end

-- Interrupt before each pending step. Completed plots stay eligible in this
-- mock, so the server acknowledgement is the only defense against replay.
local setup={side="Near",spacing=1}
for finished=0,4 do
    jobs={}
    assert(F.queueRow(gardener,hoe,at(0,0),3,5,setup))
    assert(#jobs==5 and F.rowBusy(gardener) and not F.rowBusy(other))
    for i=1,finished do
        F.rowResult(gardener,jobs[i].token,true,1)
        F.rowResult(gardener,jobs[i].token,true,1)
    end
    F.rowCancelled(jobs[finished+1])
    assert(messages[#messages]=="Finished "..finished.." "..(5-finished).."  ·  Reason_Cancelled")
    assert(F.canResume(gardener,hoe) and not F.canResume(gardener,tiller) and not F.canResume(other,hoe))
    local previous=jobs
    jobs={}
    if finished<4 then at(finished,0).skip="Weeds" end
    assert(F.resumeRow(gardener,hoe))
    assert(#jobs==math.max(1,4-finished))
    F.rowResult(gardener,previous[finished+1].token,true,1)
    for i=#jobs,1,-1 do
        assert(jobs[i].sq.x>=finished and not jobs[i].sq.skip)
        F.rowResult(gardener,jobs[i].token,true,1)
    end
    assert(not F.rowBusy(gardener) and not F.canResume(gardener,hoe))
    if finished<4 then
        assert(messages[#messages]=="Finished 4 1  ·  Reason_Weeds")
    else
        assert(messages[#messages]=="Finished 5 0")
    end
    at(finished,0).skip=nil
end
jobs={}
assert(F.queueRow(gardener,hose,at(0,0),3,5,cfg))
F.rowCancelled(jobs[1])
water.fc.amount=.01
assert(not F.resumeRow(gardener,hose) and #jobs==1)
water.fc.amount=1
assert(F.resumeRow(gardener,hose) and #jobs==2)
F.rowResult(gardener,jobs[2].token,true,2,"NoWater","23")
assert(not F.canResume(gardener,hose))
ISTimedActionQueue.add=function() return nil end
assert(not F.queueRow(gardener,hoe,at(0,0),3,5,setup) and not F.rowBusy(gardener))
local q={queue={}}
ISTimedActionQueue.getTimedActionQueue=function() return q end
ISTimedActionQueue.add=function(job) q.queue[#q.queue+1]=job return q end
assert(F.queueRow(gardener,hoe,at(0,0),3,5,setup))
now=now+60001
assert(F.rowBusy(gardener))
q.queue={}
now=now+60001
assert(not F.rowBusy(gardener) and not F.canResume(gardener,hoe) and messages[#messages]=="UnknownResult")
-- Run the real debit path against the same mock farm, including tank first,
-- separate near-empty containers, actual seed removal and a near-full bag.
package.path="Fieldworks/42/media/lua/server/?.lua;"..package.path
require "Fieldworks_Work"
function syncItemFields() end
function syncItemModData() end
function sendRemoveItemFromContainer() end
function addSound() end
function F.apply(kind,sq,who) return F.inspect(kind,sq,who) end
local function run(tool,cfg)
    local p=plan(tool,cfg)
    local initial=gardener.getCurrentSquare
    if tool==hose then
        local ok,n=F.work(gardener,tool,at(0,0),3,p.length,"",cfg.target,cfg.source)
        assert(ok and n==p.count)
    else
        for _,step in ipairs(p.steps) do
            gardener.getCurrentSquare=function() return step.spot end
            assert(F.work(gardener,tool,step.sq,3,1,step.seed))
        end
        gardener.getCurrentSquare=initial
    end
    return p
end
local function close(x,y) assert(math.abs(x-y)<.000001) end
mower.md.FWCanvas=false
p=run(mower,{})
assert(F.bag(mower)==p.bag and p.count==1 and petrol.fc.amount==.049)
close(.05-F.gear(mower).fuel,p.count*F.cost("BagMower"))
tiller.md.FWLife,tiller.md.FWEdge=1000,1000
p=run(tiller,{})
assert(p.count==2 and F.gear(tiller).fuel==0)
close(.04+.049-petrol.fc.amount,p.count*F.cost("PowerTiller"))
water.fc.amount=.99
p=run(hose,cfg)
assert(p.doses==4 and p.count==2)
close(.99-water.fc.amount,p.doses*F.cost("SprayLine"))
prefs.spacing=2
p=run(dibbler,prefs)
assert(p.seeds[a]==2 and p.seeds[b]==1)
assert(F.supply(gardener,"RowDibbler",a,true)==0 and F.supply(gardener,"RowDibbler",b,true)==0)
p=run(hoe,mulch)
assert(p.count==1 and F.supply(gardener,"Mulch",nil,true)==0)
print("Planning, protected paths, 4 directions, mixed crops, actual debits, preferences, cancellation and resume passed")
