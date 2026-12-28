-- Live Water automation: optional activation, loading, targeted doses, fertilizer safety.
local handlers,subs={},{}
Events=setmetatable({},{__index=function(_,n) return {Add=function(f) handlers[n]=f end} end})
function isClient() return false end
function isServer() return false end
function triggerEvent() end
local now=10
function getGameTime() return {getWorldAgeHours=function() return now end} end
local data={}
ModData={getOrCreate=function(n) data[n]=data[n] or {} return data[n] end}
local function list(t) return {size=function() return #t end,get=function(_,i) return t[i+1] end} end
local function item(full,id,uses)
    local md={}
    local it={uses=uses}
    function it:getFullType() return full end
    function it:getType() return full:match("[^.]+$") end
    function it:getID() return id end
    function it:getModData() return md end
    function it:getCurrentUses() return self.uses end
    function it:UseAndSync() self.uses=self.uses-1 end
    return it
end
local tank=item("Fieldworks.ChemicalInjector",1)
local ground={{getItem=function() return tank end}}
local square={getWorldObjects=function() return list(ground) end}
function getCell() return {getGridSquare=function() return square end} end
package.path="Fieldworks/42/media/lua/shared/?.lua;"..package.path
package.loaded["LiveWater/LWT_GameSettings"]={scale=function() end}
dofile("Fieldworks/42/media/lua/server/Fieldworks_AutoInjectServer.lua")
local I=Fieldworks.auto

assert(not I.active(),"inactive without the water mods")
handlers.OnInitGlobalModData()

LiveWater={Events={on=function(n,f) subs[n]=f end},
    Server={network={networkAt=function() return 7 end}},
    Parts={first=function(_,_,hook) if hook=="outlet" then return nil,nil,"sprinkler" end return 0 end}}
LWTM={inRange=function() return true end}
handlers.OnInitGlobalModData()
assert(subs.waterDelivered,"subscribed")

local bag={}
local player={isDead=function() return false end,getZ=function() return 0 end,getX=function() return 5 end,
    getY=function() return 5 end,getInventory=function() return {getItemById=function(_,i) return bag[i] end} end}
local at={x=5,y=5,z=0,id=1}
local function load(id,full,uses)
    bag[id]=item(full,id,uses)
    I.command(player,"load",{x=5,y=5,z=0,id=1,item=id})
    return bag[id]
end
assert(load(2,"Base.GardeningSprayAphids",10).uses==0,"remedy consumed")
load(3,"Base.Fertilizer",8)
assert(I.slots(tank)[1].uses==10 and I.slots(tank)[2].uses==8)

local plant={state="seeded",aphidLvl=40,mildewLvl=40,fliesLvl=0,slugsLvl=1,fertilizer=0,aphids=0,fed=0}
function plant:isAlive() return true end
function plant:cureAphids(source,uses) assert(source==nil and uses==1) self.aphids=self.aphids+1 end
function plant:cureMildew() error("no mildew remedy loaded") end
function plant:fertilize() self.fed=self.fed+1 self.fertilizer=self.fertilizer+1 end
SFarmingSystem={instance={getLuaObjectAt=function() return plant end}}
local part={x=5,y=5,z=0}

subs.waterDelivered(part,4)
assert(plant.aphids==0,"no sensor, no treatment")
data.LiveWaterMgmt={sensors={s={x=5,y=5,z=0}}}
subs.waterDelivered(part,4)
assert(plant.aphids==1 and plant.fed==1,"treats what is wrong and feeds once")
assert(I.slots(tank)[1].uses==9 and I.slots(tank)[2].uses==7)
local record=next(data.FieldworksAutoInjectors)
assert(data.FieldworksAutoInjectors[record].missing.Mildew,"reports the empty remedy")
local view=I.status(7)[1]
assert(view.slots[1].kind=="Aphids" and view.slots[1].uses==9 and view.treated==2 and not view.broken)
assert(view.missing[1]=="Mildew" and #view.missing==1 and #I.status(8)==0,"computer status")
subs.waterDelivered(part,4)
assert(plant.aphids==1,"cooldown")
now=now+2
subs.waterDelivered(part,4)
assert(plant.aphids==2 and plant.fed==1,"never a second fertilizer dose")

assert(I.loaded(tank))
tank:getModData().FWTanks[1]={kind="",uses=0}
tank:getModData().FWTanks[2]={kind="",uses=0}
assert(not I.loaded(tank))
ground={}
now=now+2
subs.waterDelivered(part,4)
assert(plant.aphids==2 and next(data.FieldworksAutoInjectors)==nil,"picked-up tank stops")
for _,lang in ipairs({"EN","ES"}) do
    local f=assert(io.open("Fieldworks/42/media/lua/shared/Translate/"..lang.."/IG_UI.json"))
    local labels=f:read("*a") f:close()
    local keys={"DumpFirst","Title","Empty","Slot","Drain","Load","Connect","Treated","Missing"}
    for _,kind in ipairs(I.order) do keys[#keys+1]=kind end
    for _,k in ipairs(keys) do assert(labels:find('"IGUI_Fieldworks_Auto_'..k..'"',1,true),lang.." "..k) end
end
print("Automatic injector checks passed")

-- Right-click menu: hidden without the water mods, correct arguments with them.
package.loaded["Fieldworks_Core"]=true
local sent,options
getText=function(k) return k end
sendClientCommand=function(_,module,command,args) sent={module=module,command=command,args=args} end
local function menu() return {addOption=function(_,label,target,fn,...)
    local o={label=label,target=target,fn=fn,args={...}} options[#options+1]=o return o end,
    addSubMenu=function() end} end
ISContextMenu={getNew=function() return menu() end}
local aphids=item("Base.GardeningSprayAphids",9,4)
local spot={getX=function() return 5 end,getY=function() return 5 end,getZ=function() return 0 end,
    getWorldObjects=function() return list({{getItem=function() return tank end}}) end}
local user={isDead=function() return false end,getVehicle=function() end,
    getInventory=function() return {getItems=function() return list({aphids}) end} end}
function aphids:getDisplayName() return "Aphid Spray" end
getSpecificPlayer=function() return user end
dofile("Fieldworks/42/media/lua/client/Fieldworks_AutoInjectMenu.lua")
local object={getSquare=function() return spot end}
local mods=LWTM
options,LWTM={},nil
handlers.OnFillWorldObjectContextMenu(0,menu(),{object},false)
assert(#options==0,"no menu without the water mods")
LWTM=mods
handlers.OnFillWorldObjectContextMenu(0,menu(),{object,object},false)
local pour
for _,o in ipairs(options) do if o.label=="IGUI_Fieldworks_Auto_Load" then assert(not pour) pour=o end end
pour.fn(pour.target,unpack(pour.args))
assert(sent.module==I.MODULE and sent.command=="load" and sent.args.item==9 and sent.args.id==1 and sent.args.x==5)
print("Automatic injector menu passed")
