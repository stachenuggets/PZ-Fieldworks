-- Run from the project root in a fresh Lua 5.1 interpreter.
-- Use the actual menu, cursor, action, inventory and seed code. The world
-- tests exercise tile selection separately, so plans here have fixed gaps.
package.path = "Fieldworks/42/media/lua/shared/?.lua;Fieldworks/42/media/lua/client/?.lua;" .. package.path
local mp, now = true, 1000
function isClient() return mp end
function isServer() return false end
function getTimestampMs() return now end
function getText(id,a,b)
    local text=id:gsub("^IGUI_Fieldworks_", "")
    return text..(a and " "..a or "")..(b and " "..b or "")
end
function getKeyName() return "R" end
function getTexture(path) return path end
function getPlayerScreenWidth() return 900 end
function getPlayerScreenHeight() return 800 end
function getPlayerScreenLeft() return 100 end
function getPlayerScreenTop() return 150 end
function isoToScreenX(n,x,y,z) assert(n==1) return 300+(x-y+14)*32 end
function isoToScreenY(n,x,y,z) assert(n==1) return 185+(x+y-30)*16 end
UIFont={Small=1}
function getTextManager()
    return {getFontHeight=function() return 17 end,MeasureStringX=function(_,f,s) return #s*10 end}
end
function instanceof(it, class) return it.class == class end
local hooks = {}
Events = {
    OnGameStart = {Add=function(fn)
        local before=hooks.start
        hooks.start=function() if before then before() end fn() end
    end},
    OnFillInventoryObjectContextMenu = {Add=function(fn) hooks.fill = fn end},
    OnFillWorldObjectContextMenu = {Add=function(fn) hooks.pipe = fn end},
    OnPlayerUpdate = {Add=function(fn) hooks.pose = fn end},
}
local function derive(base, name) return setmetatable({Type=name}, {__index=base}) end
if not ISBaseTimedAction then
    ISBaseTimedAction = {derive=derive}
    function ISBaseTimedAction:new(who) return setmetatable({character=who}, {__index=self}) end
    function ISBaseTimedAction:setActionAnim(name) self.action:setActionAnim(name) end
    function ISBaseTimedAction:setOverrideHandModelsString(primary, secondary, reset)
        self.action:setOverrideHandModelsString(primary, secondary, reset or true)
    end
    function ISBaseTimedAction:setAnimVariable(k,v) self.action:setAnimVariable(k,v) end
    function ISBaseTimedAction:getJobDelta() return self.action:getJobDelta() end
    function ISBaseTimedAction:perform() ISTimedActionQueue.getTimedActionQueue(self.character):onCompleted(self) end
    function ISBaseTimedAction:stop() ISTimedActionQueue.getTimedActionQueue(self.character):resetQueue() end
end
package.loaded["TimedActions/ISBaseTimedAction"] = true
ISBuildingObject = ISBuildingObject or {
    derive=derive, init=function(self) self.nSprite = 1 end,
    setSprite=function(self, path) self.sprite = path end,
    getFloorCursorSprite=function(self) return self.floorCursorSprite end,
    rotateKey=function(self) self.nSprite = self.nSprite % 4 + 1 end,
    tryBuild=function(self,x,y,z) self:create(x,y,z) end,
}
KeybindId, ISBuildMenu = {ROTATE_BUILDING="rotate"}, {cheat=false}
function getCore() return {getKey=function() return 1 end, getZoom=function() return 1 end,isKey=function(_,key,input) return key == input end} end
DebugType, ISLogSystem = {Lua={debugln=function() end}}, {logAction=function() end}
Fluid, Metabolics = {Water="water", TaintedWater="dirty", Petrol="fuel"}, {HeavyDomestic="heavy"}
ZomboidGlobals = {farmingFluidContainerMillilitresPerUse=200}
farming_vegetableconf = {props={Carrots={seedName="Base.CarrotSeed"}, Corn={seedName="Base.CornSeed"}}}

local slots, inv, player = {}, {}, {}
function slots:size() return #self end
function slots:get(i) return self[i + 1] end
function inv:getItems() return slots end
function inv:getItemById(id) return slots[id] end
local function add(fullType, label, fluid, litres)
    local it = {id=#slots+1, container=inv, data={}, class="InventoryItem"}
    function it:getID() return self.id end
    function it:getContainer() return self.container end
    function it:getType() return fullType:match("%.(.+)") end
    function it:getFullType() return fullType end
    function it:getDisplayName() return label end
    function it:getModData() return self.data end
    function it:setJobType(job) self.job = job end
    function it:setJobDelta(delta) self.progress = delta end
    if fluid then
        it.fc = {litres=litres, getAmount=function(self) return self.litres end,
            contains=function(_,what) return fluid == what end, isMixture=function() return false end}
    end
    function it:getFluidContainer() return self.fc end
    slots[it.id] = it
    return it
end
local square,grid,cell={},{},{}
function square:getX() return self.x end
function square:getY() return self.y end
function square:getZ() return 0 end
function square:getFloor() return true end
function square:isOutside() return true end
function square:HasTree() return false end
function square:HasStairs() return false end
function square:isVehicleIntersecting() return false end
function square:hasGrave() return false end
function square:isSomethingTo() return self.blocked end
function square:canStand() return true end
function cell:getGridSquare(x,y,z)
    assert(z==0)
    local key=x..":"..y
    if not grid[key] then grid[key]=setmetatable({x=x,y=y},{__index=square}) end
    return grid[key]
end
local first,gap,last=cell:getGridSquare(14,27,0),cell:getGridSquare(14,26,0),cell:getGridSquare(14,25,0)
gap.skip=true
local here=cell:getGridSquare(15,27,0)
CFarmingSystem={instance={getLuaObjectOnSquare=function() return nil end}}
SFarmingSystem=CFarmingSystem
SafeHouse={isSafeHouse=function() return false end}
function cell:setDrag(drag, num) assert(num==1) self.drag = drag end
function getCell() return cell end
function getSpecificPlayer(num) assert(num==1) return player end
function player:getPlayerNum() return 1 end
function player:getInventory() return inv end
function player:getPrimaryHandItem() end
function player:getSecondaryHandItem() end
function square:getWorldObjects() return nil end
function player:getCurrentSquare() return here end
function player:getUsername() return "Planner" end
function player:getModData() self.data=self.data or {} return self.data end
function player:isDead() return self.dead end
function player:getVehicle() return self.car end
function player:isTimedActionInstant() return self.instant end
function player:faceLocation(x,y) assert(x==14 and y==27) end
function player:isTurning() return self.turn end
function player:shouldBeTurning() return false end
function player:reportEvent(name)
    assert(name=="EventLootItem")
    self.lootEvents = self.lootEvents+1
end
function player:playSound(name)
    self.lastSound=name
    if not name:find("Stop$") then self.sound=name end
    return 19
end
function player:getEmitter() return self end
function player:stopOrTriggerSound(id) assert(id==19 and self.sound) self.sound = nil end
function player:setMetabolicTarget(target) assert(target==Metabolics.HeavyDomestic) end
function player:setIsFarming(value) assert(not value) end
HaloTextHelper = {addText=function(who) assert(who==player) end}

-- Menu callbacks retain the target player and any extra parameters.
ISInventoryPane = ISInventoryPane or {getActualItems=function(items) return items end}
ISContextMenu = {}
function ISContextMenu:getNew() return setmetatable({}, {__index=ISContextMenu}) end
function ISContextMenu:addOption(name, target, fn, ...)
    local args, unpackArgs = {...}, table.unpack or unpack
    local option = {name=name, click=function() fn(target, unpackArgs(args)) end}
    self[#self+1] = option
    return option
end
function ISContextMenu:setOptionChecked(option,checked) option.checked=checked end
function ISContextMenu:addSubMenu(option, child) option.child = child end
local function menu(...)
    local context = ISContextMenu:getNew()
    hooks.fill(1, context, {...})
    return context
end
local function entry(options,label)
    for _,item in ipairs(options) do
        if item.name==label then return item end
    end
    error("Missing option "..label)
end
local queue,drawing,model={}, {}, nil
ISTimedActionQueue = {
    add=function(action) queue[#queue+1] = action return queue end,
    getTimedActionQueue=function(who) assert(who==player) return queue end,
}
function queue:onCompleted(action)
    assert(not player.handModel, "held model leaked into the next job")
    self.done = action
end
function queue:resetQueue()
    assert(not player.handModel, "held model leaked after cancellation")
    self.cancelled = true
end
ISWalkToTimedAction = {new=function(_,who,where) assert(who==player) return {walk=where} end}
ISBuildingObject.floorCursorSprite = {RenderGhostTileColor=function(_,x,y,z,r,g,b,a)
    drawing[#drawing+1] = {x=x,y=y,r=r,g=g}
end}
function Render3DItem(item,sq,x,y,z,angle) model = {item=item, sq=sq, x=x, y=y, angle=angle} end

require "Fieldworks_Cursor"
package.loaded.Fieldworks_ServiceMenu=true
require "Fieldworks_Menu"
local F = Fieldworks
function F.serviceMenu(child) child:addOption("Service",nil,nil) end
function F.row(who,start,dir,len)
    if len==1 then return {start} end
    assert(who==player and start==first and F.directions[dir])
    return len==1 and {first} or {first,gap,last},"Wall"
end
function F.inspect(kind,sq,who)
    assert(who==player and (F.types[kind] or kind=="Mulch"))
    return not sq.skip,sq.skip and "Soil" or nil
end
function F.doses() return 1 end
local mower,tiller=add("Fieldworks.BagMower"),add("Fieldworks.PowerTiller")
local line,dibbler=add("Fieldworks.SprayLine"),add("Fieldworks.RowDibbler")
assert(#menu(mower)==0)
hooks.start()
player.dead=true
assert(#menu(mower)==0)
player.dead=false
assert(#menu(mower,add("Fieldworks.BagMower"),add("Other.BagMower"),line)==2)
local function options(tool) return menu(tool)[1].child end
player.car=true
assert(entry(options(dibbler),"OnFoot").notAvailable)
player.car=nil
assert(entry(options(tiller),"FuelPrompt").notAvailable)
assert(entry(options(line),"WaterPrompt").notAvailable)
assert(entry(options(dibbler),"SeedPrompt").notAvailable)
local water=add("Base.Bottle",nil,Fluid.Water,.4)
add("Base.GasCan",nil,Fluid.Petrol,1)
add("Base.CornSeed","Corn")
add("Base.CarrotSeed","Carrot")
add("Base.CarrotSeed","Carrot")
local seeds=options(dibbler)
entry(entry(seeds,"Carrot (2)").child,"Row 5").click()
local cursor=cell.drag
assert(cursor.item==dibbler and cursor.length==5 and cursor.cfg.seed=="Base.CarrotSeed")
assert(cursor.skipWalk2 and cursor.skipBuildAction and cursor.noNeedHammer)
cursor:rotateKey("rotate")
assert(cursor.nSprite==2 and cursor:isValid(first))
cursor:render(14,27,0,first)
assert(#drawing==5 and drawing[1].g>drawing[1].r and drawing[2].g>drawing[4].g)
assert(drawing[3].x==14 and drawing[3].y==25 and drawing[3].g>drawing[3].r)
cursor:renderOpaqueObjectsInWorld(14,27,0,first)
assert(model.item==dibbler and model.sq==first and model.x==14.5 and model.y==27.5 and model.angle==90)
local icons,lines={},{}
local ui={
    getAbsoluteX=function() return 120 end, getAbsoluteY=function() return 160 end,
    drawRect=function(_,x,y,w,h) assert(w>20 and h>30 and x+w<=880 and y+h<=790) end,
    drawText=function(_,line) lines[line]=true end,
    drawTextureScaled=function(_,path,x,y,w,h) assert(x>=-20 and y>=-10 and w==h) icons[#icons+1]=path end,
}
cursor:drawPrompt(1,ui)
assert(icons[1]:find("FW_Ready") and icons[2]:find("FW_Skip") and icons[4]:find("FW_Stop"))
assert(lines["Count 2 5"] and lines["Spot 2 Reason_Soil"] and lines["Spot 4 Reason_Wall"])
cursor:tryBuild(14,27,0)
assert(not cell.drag and #queue==3)
assert(queue[1].sq==first and queue[2].walk==cell:getGridSquare(15,25,0) and queue[3].sq==last)
assert(queue[3].seedType=="Base.CarrotSeed" and queue[3].direction==2 and queue[3].length==1)
local action=queue[1]

local function exercise(job,kind)
    local animName,hand,drive,sound,motor
    if kind=="ChemicalInjector" then
        animName,sound="FW_ConnectInjector",F.types[kind].sound
        local suffix=F.gear(job.item).finish
        suffix=suffix=="Clean" and "" or "_"..suffix
        hand,drive="FW_Service_Connector"..suffix,"FW_Service_Selector"..suffix
    elseif kind then
        motor=F.types[kind].fuel~=nil
        sound=motor and "FW_"..kind.."Run" or F.types[kind].sound
        animName,hand,drive="FW_Push"..kind,"FW_Held_"..kind,"FW_Drive_"..kind
    elseif job.length==0 then
        animName,hand,drive,sound="FW_EmptyBag","FW_Service_Mower","FW_Service_Catcher","DropSoilFromSandBag"
    else
        animName,hand,drive,sound="FW_SetSprinkler","FW_Service_Reel","FW_Service_Stake","WaterCrops"
    end
    assert(job:isValid())
    for _,cancel in ipairs({true,false}) do
        local calls,anim=0,nil
        queue.done,queue.cancelled=nil,nil
        job.action={
            setActionAnim=function(_,name)
                assert(not anim and name==animName and player.handModel==hand and player.driveModel==drive)
                anim=name
            end,
            setOverrideHandModelsString=function(_,primary,secondary,reset)
                assert(((calls==0 and not anim) or anim==animName) and reset==true)
                if calls==0 then
                    assert(not player.handModel and not player.driveModel)
                    assert(primary==hand and secondary==drive)
                elseif motor and calls==1 then
                    assert(primary=="FW_Roll_"..kind.."_3" and secondary==drive)
                else
                    assert(primary==nil and secondary==nil)
                end
                player.handModel,player.driveModel,calls=primary,secondary,calls+1
            end,
            getJobDelta=function() return .45 end,
        }
        job:start()
        assert(anim==animName and player.handModel==hand and player.driveModel==drive)
        if motor then assert(player.sound=="FW_"..kind.."Start") end
        job:animEvent("FW_Wheel","3")
        job:animEvent("FW_Wheel","3")
        job:update()
        assert(job.item.progress==.45 and player.sound==sound)
        if cancel then
            job:stop()
            assert(queue.cancelled and not queue.done)
        else
            job:perform()
            assert(queue.done==job and not queue.cancelled)
        end
        if motor then assert(player.lastSound=="FW_"..kind.."Stop") end
        assert(not player.sound and job.item.progress==0)
        assert(not player.handModel and not player.driveModel)
        assert(calls==(motor and 3 or 2))
    end
end
assert(action:isValid() and action.maxTime==F.types.RowDibbler.time)
player.turn=true
assert(action:waitToStart())
player.turn=false
assert(not action:waitToStart())
exercise(action,"RowDibbler")
exercise(ISFieldworksAction:new(player,tiller,first,1,1,""),"PowerTiller")
exercise(ISFieldworksAction:new(player,mower,first,4,1,""),"BagMower")
local roller=add("Fieldworks.BedRoller")
exercise(ISFieldworksAction:new(player,roller,first,3,1,""),"BedRoller")
local completed
function F.work(who,it,sq,dir,len,seed)
    assert(who==player and it==dibbler and sq==first and dir==2 and len==1 and seed=="Base.CarrotSeed")
    completed=true
    return true,1
end
assert(not action:complete() and not completed)
mp=false
assert(action:complete() and completed)
mp=true
dibbler.container={}
assert(not action:isValid())
dibbler.container=inv
assert(entry(options(dibbler),"Resume"))
assert(entry(options(dibbler),"Repeat 5 · Carrot"))

local choices=options(line)
assert(entry(choices,"WaterRange 2").notAvailable)
entry(choices,"Row 8").click()
cursor=cell.drag
assert(cursor.length==8 and cursor:isValid(first) and cursor.preview.active[3])
water.fc.litres,now=.2,now+5000
assert(cursor:isValid(first) and not cursor.preview.active[3])
cursor:tryBuild(14,27,0)
local job=queue[#queue]
assert(job.length==8 and job.sq==first and job.maxTime==F.types.SprayLine.time+7*12)
exercise(job)
player.instant=true
assert(job:getDuration()==1)
player.instant=false

-- The treatment cursor follows actual pipe branches. It never treats the
-- three plots between the operator and the farthest branch as a straight row.
do
    local injector=add("Fieldworks.ChemicalInjector")
    local function treatmentMenu() return options(injector) end
    local disabled=treatmentMenu()
    assert(entry(disabled,"PipeHint").notAvailable and entry(disabled,"TankLabel Mildew 0").notAvailable)
    local pipe=add("Base.MetalPipe")
    function pipe:getCondition() return 10 end
    local function obj(sq)
        return {getSquare=function() return sq end,getItem=function() return pipe end}
    end
    function square:getWorldObjects()
        if self~=first and self~=gap then return nil end
        return {size=function() return 1 end,get=function() return obj(self) end}
    end
    local target=F.target
    local side=cell:getGridSquare(13,26,0)
    function F.target(kind,sq)
        if kind~="ChemicalInjector" then return target(kind,sq) end
        if sq~=last and sq~=side then return end
        local crop={mildewLvl=5,fliesLvl=1,slugsLvl=2,fertilizer=0,typeOfSeed="Carrots"}
        return {plant=crop,object={getModData=function() return {} end}}
    end
    local bottle=add("Base.GardeningSprayMilk")
    local doses=1
    function bottle:getCurrentUses() return doses end
    for _,key in ipairs({"@slugs","@fertilizer","@insecticide"}) do
        local it=add(F.treatments[key].item)
        function it:getCurrentUses() return 2 end
    end
    for _,label in ipairs({"Slugs","Fertilizer","Insecticide"}) do
        entry(treatmentMenu(),"TankLabel "..label.." 2").click()
        assert(cell.drag:isValid(first) and cell.drag.preview.count==2)
    end
    entry(treatmentMenu(),"TankLabel Mildew 1").click()
    cursor=cell.drag
    assert(not cursor:isValid(last) and cursor.preview.block=="Pipe")
    drawing,icons,lines={},{},{}
    cursor:render(14,25,0,last)
    cursor:drawPrompt(1,ui)
    assert(#icons==1 and icons[1]:find("Stop") and lines.Reason_Pipe)
    assert(cursor:isValid(first) and cursor.preview.count==1 and cursor.preview.short=="NoTreatment")
    drawing,icons,lines={},{},{}
    cursor:render(14,27,0,first)
    cursor:drawPrompt(1,ui)
    assert(#drawing==4 and drawing[3].x==13 and drawing[3].y==26)
    assert(drawing[4].x==14 and drawing[4].y==25)
    assert(#icons==2 and icons[1]:find("Ready") and icons[2]:find("Skip"))
    assert(lines["DoseCount 1 1"] and lines["PipeCount 2"])
    local prior=#queue
    doses=0
    cursor:create(14,27,0)
    assert(#queue==prior and cell.drag==cursor)
    doses=2
    cursor:tryBuild(14,27,0)
    local batch=queue[#queue]
    assert(not cell.drag and batch.item==injector and batch.seedType=="@mildew")
    assert(batch.direction==1 and batch.length==1 and batch.maxTime==145)
    assert(batch.source=="carry" and batch.waterTarget==0 and batch.snapshot:find("@mildew"))
    local rebuilt=ISFieldworksAction:new(player,injector,first,1,1,"@mildew",0,"carry",batch.token,batch.snapshot)
    assert(rebuilt.snapshot==batch.snapshot and rebuilt:isValid())
    assert(not ISFieldworksAction:new(player,injector,first,1,1,"@bogus"):isValid())
    exercise(batch,"ChemicalInjector")
    -- Click a pipe directly. Only the selected treatment is queued and
    -- cancellation restores both model slots, including worn finishes.
    ISWorldObjectContextMenu={setTest=function() return "found" end}
    local world=ISContextMenu:getNew()
    hooks.pipe(1,world,{obj(last)},false)
    assert(#world==0 and hooks.pipe(1,world,{obj(first)},true)=="found")
    hooks.pipe(1,world,{obj(first)},false)
    local actions=entry(world,"ChemicalInjector").child
    entry(actions,"ApplyTreatment Slugs 2").click()
    local treatment=queue[#queue]
    assert(treatment.item==injector and treatment.seedType=="@slugs" and treatment.sq==first)
    injector.data.FWLife=200
    exercise(treatment,"ChemicalInjector")
    -- A direct world-menu action supplies the identical one-inlet contract
    -- on completion, even when a client reconstructed the action earlier.
    local previous=F.work
    entry(actions,"ApplyTreatment Fertilizer 2").click()
    local direct=queue[#queue]
    local calls=0
    function F.work(who,item,sq,dir,len,mode,targetLevel,source,token,snapshot)
        assert(who==player and item==injector and sq==first and dir==1 and len==1)
        assert(mode=="@fertilizer" and targetLevel==0 and source=="carry" and token==direct.token)
        assert(snapshot==F.injectPlan(player,first,mode,injector).snapshot)
        calls=calls+1
        return true,2,nil,"12"
    end
    assert(not direct:complete() and calls==0)
    mp=false
    assert(direct:complete() and calls==1 and not F.rowBusy(player))
    mp=true
    assert(not F.canResume(player,injector))
    F.work=previous
    F.target=target
end

mower.data.FWClippings=F.capacity-2
entry(options(mower),"Row 5").click()
cursor=cell.drag
assert(cursor:isValid(first) and cursor.preview.active[1] and not cursor.preview.active[3])
mower.data.FWClippings=F.capacity
local before=#queue
cursor:create(14,27,0)
assert(#queue==before)
choices=options(mower)
assert(entry(choices,"Service") and entry(choices,"Reason_BagFull").notAvailable)
entry(choices,"EmptyBag (16/16)").click()
job=queue[#queue]
assert(job.length==0 and job:isValid() and not job:waitToStart())
exercise(job)
mower.data.FWClippings=0
assert(not job:isValid() and entry(options(mower),"EmptyBag (0/16)").notAvailable)
mower.data.FWLife=0
assert(entry(options(mower),"Service") and entry(options(mower),"Reason_Broken").notAvailable)

local hoe=add("Fieldworks.WheelHoe")
first.blocked,last.blocked=true,true
entry(options(hoe),"Row 3").click()
assert(not cell.drag:isValid(first))
assert(cell.drag.preview.reason[1]=="Path")
before=#queue
cell.drag:tryBuild(14,27,0)
assert(#queue==before)
first.blocked=false
entry(options(hoe),"Draw 5").click()
cursor=cell.drag
assert(cursor:isValid(first))
cursor:tryBuild(14,27,0)
assert(cursor.anchor==first and cell.drag==cursor)
assert(cursor:isValid(last) and cursor.length==3 and cursor.nSprite==2)
cursor:tryBuild(14,25,0)
assert(#queue==before+1 and queue[#queue].item==hoe and queue[#queue].sq==first)
exercise(queue[#queue],"WheelHoe")
add("Base.GrassTuft")
add("Base.GrassTuft")
entry(entry(options(hoe),"Mulch").child,"Draw 5").click()
cursor=cell.drag
cursor.square,cursor.isLeftDown=first,true
cursor:rotateMouse(14,12)
assert(cursor:isValid(first) and cursor.length==5)
cursor.build,cursor.isLeftDown=true,false
assert(cursor:isValid(first))
cursor.build=false
cursor:tryBuild(14,27,0)
assert(queue[#queue].seedType=="@mulch")
queue[#queue]:forceCancel()
local function adjust(tool,key,value)
    local menu=entry(options(tool),"Adjust").child
    entry(entry(menu,key).child,value).click()
end
adjust(line,"Target","70%")
adjust(line,"Source","Barrel")
adjust(dibbler,"Spacing","EveryN 2")
adjust(dibbler,"Alternating","Alternate Corn")
adjust(dibbler,"Side","Far")
entry(options(line),"Draw 8").click()
assert(cell.drag.cfg.source=="barrel" and cell.drag.cfg.target==70)
entry(entry(options(dibbler),"Carrot (2) + Corn").child,"Draw 5").click()
cursor=cell.drag
assert(cursor.cfg.alternate=="Base.CornSeed" and cursor.cfg.spacing==2 and cursor.cfg.side=="Far")
-- Optional offline check with the installed Build 42 cursor base preloaded.
if DoTileBuilding then
    JoypadState={players={}}
    function player:isBuildButtonDown() return self.down end
    function player:isBuildButtonReleased() return self.released end
    local function frame(sq,down,up)
        player.down,player.released=down,up
        DoTileBuilding(cursor,true,sq.x,sq.y,0,sq)
        player.down,player.released=false,false
    end
    for _,drag in ipairs({true,false}) do
        entry(options(hoe),"Draw 5").click()
        cursor=cell.drag
        frame(first,false,false)
        frame(first,true,false)
        if not drag then
            frame(first,false,true)
            assert(cursor.anchor==first and cell.drag==cursor)
            frame(last,false,false)
        end
        frame(last,true,false)
        frame(last,false,true)
        assert(cursor.length==3 and cursor.nSprite==2 and not cell.drag)
        assert(queue[#queue].sq==first and queue[#queue].item==hoe)
        queue[#queue]:forceCancel()
    end
end
print("Client menus, pipe network, keyboard, drag, two-click, overlay, eight animations, audio and cancellation passed")
