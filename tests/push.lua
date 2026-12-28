-- The held Power Tiller: hand pose, walking a row, parking and taking hold.
package.path="Fieldworks/42/media/lua/shared/?.lua;Fieldworks/42/media/lua/client/?.lua;Fieldworks/42/media/lua/server/?.lua;"..package.path
next=nil -- absent from the game's Lua
local client,server=false,false
function isClient() return client end
function isServer() return server end
local now=0
function getTimestampMs() return now end
function getGameSpeed() return 1 end
function getText(id) return (id:gsub("^IGUI_Fieldworks_","")) end
local hooks={}
Events=setmetatable({},{__index=function(t,k)
    local e={Add=function(fn) hooks[k]=fn end}
    rawset(t,k,e)
    return e
end})
BehaviorResult={Working=1,Failed=2,Succeeded=3}
Metabolics={HeavyDomestic=1}
HaloTextHelper={addText=function(_,s) hooks.halo=s end}
ISInventoryPage={}
local base={}
ISBaseTimedAction=base
package.loaded["TimedActions/ISBaseTimedAction"]=true
function base:derive(name) return setmetatable({Type=name},{__index=self}) end
function base:new(who) return setmetatable({character=who,stopOnWalk=true},{__index=self}) end
function base:setActionAnim(n) self.character.vars.PerformingAction=n end
function base:setAnimVariable() end
function base:setOverrideHandModelsString(a,b) self.character.models={a,b} end
function base:stop() self.over="stop" end
function base:perform() self.over="perform" end
function base:forceStop() self:stop() end
function base:forceComplete() self:perform() end

local Square={}
Square.__index=Square
local grid={}
local function square(x,y)
    local k=x..":"..y
    if not grid[k] then grid[k]=setmetatable({x=x,y=y,items={}},Square) end
    return grid[k]
end
function Square:getX() return self.x end
function Square:getY() return self.y end
function Square:getZ() return 0 end
function Square:getFloor() return true end
function Square:isOutside() return true end
function Square:canStand() return not self.solid end
function Square:isFree() return not self.solid end
for _,n in ipairs({"HasTree","HasStairs","hasGrave","isVehicleIntersecting"}) do Square[n]=function() return false end end
function Square:isSomethingTo(o) return self.wall==o or o.wall==self end
function Square:getTotalWeightOfItemsOnFloor() return self.load or 0 end
function Square:getWorldObjects()
    local l=self.items
    return {size=function() return #l end,get=function(_,i) return l[i+1] end}
end
function Square:transmitRemoveItemFromSquare(o)
    for i,v in ipairs(self.items) do if v==o then table.remove(self.items,i) end end
end
function Square:AddWorldInventoryItem(item,x,y)
    if self.refuses then return nil end
    local object={item=item,x=x,y=y,getItem=function() return item end}
    for _,n in ipairs({"setIgnoreRemoveSandbox","setExtendedPlacement","removeFromWorld","removeFromSquare","setSquare"}) do object[n]=function() end end
    function object:transmitCompleteItemToClients() self.sent=true end
    item.world=object
    self.items[#self.items+1]=object
    return item
end
function getCell() return {getGridSquare=function(_,x,y) return square(x,y) end} end
SFarmingSystem={instance={getLuaObjectOnSquare=function() return nil end}}
CFarmingSystem=SFarmingSystem
SafeHouse={isSafeHouse=function() return false end}

local who={x=10.5,y=10.5,fx=1,fy=0,vars={},data={}}
local inv={list={}}
function inv:getItemById(id) for _,v in ipairs(self.list) do if v.id==id then return v end end end
function inv:AddItem(v) self.list[#self.list+1]=v v.container=self end
function inv:Remove(v) for i,x in ipairs(self.list) do if x==v then table.remove(self.list,i) v.container=nil end end end
function inv:getItems() return {size=function() return #inv.list end,get=function(_,i) return inv.list[i+1] end} end
local function tool(id)
    local it={id=id,data={FWFuel=1.5}}
    function it:getID() return self.id end
    function it:getType() return "PowerTiller" end
    function it:getFullType() return "Fieldworks.PowerTiller" end
    function it:getContainer() return self.container end
    function it:getModData() return self.data end
    function it:getUnequippedWeight() return 10 end
    function it:setWorldItem(o) self.world=o end
    function it:getWorldItem() return self.world end
    function it:setWorldZRotation(z) self.turn=z end
    function it:getFluidContainer() return nil end
    function it:setJobType() end
    function it:setJobDelta() end
    return it
end
function sendRemoveItemFromContainer() end
function sendAddItemToContainer() end
function syncItemModData() end
function syncItemFields() end
function sendEquip() hooks.equipped=true end
function forceDropHeavyItems(p) hooks.dropped=p:getPrimaryHandItem() end
function who:getInventory() return inv end
function who:getPlayerNum() return 0 end
function who:getOnlineID() return 4 end
function who:getUsername() return "t" end
function who:isDead() return false end
function who:getVehicle() return self.car end
function who:getModData() return self.data end
function who:getX() return self.x end
function who:getY() return self.y end
function who:getCurrentSquare() return square(math.floor(self.x),math.floor(self.y)) end
function who:getForwardDirectionX() return self.fx end
function who:getForwardDirectionY() return self.fy end
function who:getPrimaryHandItem() return self.right end
function who:getSecondaryHandItem() return self.left end
function who:setPrimaryHandItem(v) self.right=v end
function who:setSecondaryHandItem(v) self.left=v end
function who:getVariableString(n) return self.vars[n] or "" end
function who:setVariable(n,v) self.vars[n]=v end
function who:clearVariable(n) self.vars[n]=nil end
function who:pressedMovement() return self.keys end
function who:pressedCancelAction() return false end
function who:setMetabolicTarget() end
function who:shouldBeTurning() return false end
function who:faceLocationF(x,y)
    local d=math.sqrt((x-self.x)^2+(y-self.y)^2)
    self.fx,self.fy=(x-self.x)/d,(y-self.y)/d
end
function who:setPath2() end
function who:isTimedActionInstant() return false end
function who:playSound(n) self.sound=n return n end
function who:getEmitter() return self end
function who:stopOrTriggerSound(n) assert(self.sound==n) self.sound=nil end
local resets=0
function who:resetEquippedHandsModels() resets=resets+1 end
local path={}
function who:getPathFindBehavior2() return path end
function path:pathToLocationF(x,y) self.tx,self.ty=x,y end
function path:cancel() self.tx=nil end
function path:update()
    if self.fail then return BehaviorResult.Failed end
    local dx,dy=self.tx-who.x,self.ty-who.y
    local d=math.sqrt(dx*dx+dy*dy)
    if d<.03 then return BehaviorResult.Succeeded end
    who.fx,who.fy=dx/d,dy/d
    who.x,who.y=who.x+who.fx*math.min(d,.02),who.y+who.fy*math.min(d,.02)
    return BehaviorResult.Working
end

local queue={}
ISTimedActionQueue={add=function(a) queue[#queue+1]=a return true end,getTimedActionQueue=function() return {queue=queue} end}
ISEquipHeavyItem={new=function(_,p,it) return {equip=it} end}
package.loaded["Fieldworks_World"]=true
require "Fieldworks_Push"
require "Fieldworks_Area"
local F=Fieldworks
F.option=function(n) return n=="BagSize" and 16 or 1 end
local bad={}
function F.inspect(_,sq) if bad[sq] then return false,"Soil" end return true end
local worked={}
local answer=function() return true,1,nil,"1" end
function F.work(p,it,sq,dir,len,seed,water,source,token,snapshot)
    assert(p==who and len==1 and source=="carry" and token and snapshot)
    assert(F.reachable(who,sq),"worked out of reach")
    worked[#worked+1]=sq
    return answer(sq)
end
package.loaded["Fieldworks_Work"]=true
require "Fieldworks_TillServer"

local tiller=tool(71)
inv:AddItem(tiller)
local function hold() who.right,who.left=tiller,tiller end

-- Pose: both masks while held, untouched during other actions, cleared after.
hold()
hooks.OnPlayerUpdate(who)
assert(who.vars.RightHandMask=="fw_tiller_holding" and who.vars.LeftHandMask=="fw_tiller_holding")
who.vars={PerformingAction="Loot"}
hooks.OnPlayerUpdate(who)
assert(not who.vars.RightHandMask)
who.vars={}
hooks.OnPlayerUpdate(who)
who.left=nil
hooks.OnPlayerUpdate(who)
assert(not who.vars.RightHandMask and not who.vars.LeftHandMask)
who.vars.RightHandMask="holdingbagright"
hooks.OnPlayerUpdate(who)
assert(who.vars.RightHandMask=="holdingbagright","another item's pose must be left alone")
who.vars={}

local function run(job,limit,each)
    job.action={setPathfinding=function() end,stopTimedActionAnim=function() who.models=nil end}
    assert(job:isValid())
    job:start()
    for i=1,limit or 5000 do
        if job.over then return i end
        now=now+16
        if not job:isValid() then job:stop() return i end
        if each then each(job,i) end
        job:update()
    end
    error("walk never ended")
end
local function area(x1,y1,x2,y2)
    queue,worked={},{}
    assert(F.queueArea(who,tiller,{x1=x1,y1=y1,x2=x2,y2=y2,z=0}))
    return queue[#queue]
end
local function clean()
    assert(not who.models and not who.vars.FWTilling and who.sound=="FW_PowerTillerStop")
end
-- The world after tilling: a furrow is occupied, but can be walked over.
local furrow={state="plow"}
answer=function(sq) sq.crop=furrow return true,1,nil,"1" end
local plain=F.inspect
function F.inspect(kind,sq,p)
    if sq.crop then return false,"Occupied" end
    if sq.solid then return false,"Blocked" end
    return plain(kind,sq,p)
end
SFarmingSystem.instance.getLuaObjectOnSquare=function(_,sq) return sq.crop end

-- Not held yet: take hold first. Both shapes from all four corners. Every
-- plot is worked once, one engine start, tool ahead, neighbours in sequence.
who.right,who.left=nil,nil
local starts=0
local play=who.playSound
function who:playSound(n) if n=="FW_PowerTillerStart" then starts=starts+1 end return play(self,n) end
local base=100
for _,shape in ipairs({{7,4},{3,6}}) do
    for _,corner in ipairs({{-2,-2},{12,-2},{-2,12},{12,12}}) do
        base,starts=base+40,0
        who.x,who.y=base+corner[1],base+corner[2]
        local job=area(base,base,base+shape[1]-1,base+shape[2]-1)
        if not who.right then assert(#queue==2 and queue[1].equip==tiller) hold() else assert(#queue==1) end
        assert(F.rowBusy(who))
        local frames={}
        run(job,20000,function(j)
            if j.phase=="till" then
                assert(who.models[2]=="FW_Drive_PowerTiller" and who.vars.FWTilling)
                assert(who.vars.RightHandMask=="fw_tiller_holding")
                assert(who.fx*j.vx+who.fy*j.vy>.99,"pushed sideways")
            elseif j.phase=="approach" then assert(not who.vars.FWTilling) end
            hooks.OnPlayerUpdate(who)
            if who.models then frames[who.models[1]]=true end
        end)
        assert(job.over=="perform" and #worked==shape[1]*shape[2] and starts==1)
        local seen={}
        for i,sq in ipairs(worked) do
            assert(not seen[sq])
            seen[sq]=true
            local last=worked[i-1]
            assert(not last or math.abs(last.x-sq.x)+math.abs(last.y-sq.y)==1,"lanes must alternate")
        end
        assert(math.abs(worked[1].x-who.x)<20 and (worked[1].x==base)==(corner[1]<0) and (worked[1].y==base)==(corner[2]<0))
        for i=1,5 do assert(frames["FW_Frame_PowerTiller_"..i],"wheel pose "..i) end
        assert(frames.FW_Held_PowerTiller)
        clean()
        assert(not F.rowBusy(who) and not F.canResume(who,tiller))
    end
end

-- A field of 1,200 plots, then the same field again has nothing left.
who.x,who.y=998.5,998.5
local job=area(1000,1000,1039,1029)
run(job,400000)
assert(#worked==1200 and job.over=="perform")
assert(not F.queueArea(who,tiller,{x1=1000,y1=1000,x2=1039,y2=1029,z=0}) and hooks.halo:find("NoArea"))

-- Obstacles and growing crops split a lane. Poor soil is crossed, not worked.
who.x,who.y=2000.5,2000.5
square(2003,2001).solid=true
square(2005,2000).crop={state="seeded"}
bad[square(2002,2000)]=true
local p=F.planArea(who,tiller,2007,2001,2000,2000,0)
assert(p.count==13 and #p.runs==4 and p.width==8 and p.height==2)
job=area(2000,2000,2007,2001)
run(job,20000,function()
    local sq=who:getCurrentSquare()
    if job.phase=="till" then assert(sq~=square(2003,2001) and sq~=square(2005,2000)) end
end)
assert(#worked==13 and not square(2002,2000).crop and square(2005,2000).crop.state=="seeded")
assert(not F.canResume(who,tiller))
-- No room behind the first plot: begin on it. One plot alone works too.
square(2099,2100).solid=true
who.x,who.y=2098.5,2100.5
run(area(2100,2100,2104,2100))
assert(#worked==5)
run(area(2100,2110,2100,2110))
assert(#worked==1)
clean()

-- Moving cancels and says so. Continuing plows only what is left.
who.x,who.y=2198.5,2200.5
job=area(2200,2200,2204,2202)
run(job,nil,function() who.keys=#worked==7 end)
who.keys=false
assert(job.over=="stop" and #worked==7)
clean()
assert(F.canResume(who,tiller) and hooks.halo:find("Cancelled"))
queue,worked={},{}
assert(F.resumeRow(who,tiller))
run(queue[1])
assert(#worked==8 and not F.canResume(who,tiller))

-- Running dry stops the machine and says why. More fuel continues it.
local dry=3
answer=function(sq)
    if dry==0 then return false,0,"NoFuel" end
    dry=dry-1
    sq.crop=furrow
    return true,1,nil,"1"
end
who.x,who.y=2298.5,2300.5
job=area(2300,2300,2304,2300)
run(job)
assert(job.over=="stop" and #worked==4 and hooks.halo:find("NoFuel") and F.canResume(who,tiller))
clean()
dry,queue,worked=99,{},{}
assert(F.resumeRow(who,tiller))
run(queue[1])
assert(#worked==2)

-- A lane that cannot be reached is left out and reported; the rest is done.
who.x,who.y=2398.5,2400.5
job=area(2400,2400,2403,2402)
run(job,nil,function(j) path.fail=j.lane==2 end)
path.fail=false
assert(job.over=="perform" and #worked==8 and hooks.halo:find("Path") and F.canResume(who,tiller))
job=area(2400,2400,2403,2402)
path.fail=true
run(job)
path.fail=false
assert(#worked==0 and not F.rowBusy(who))
-- Letting go of the tool or clearing the queue releases the field.
who.x,who.y=2498.5,2500.5
job=area(2500,2500,2504,2500)
run(job,nil,function() if #worked==1 then who.left=nil end end)
assert(job.over=="stop" and not F.rowBusy(who))
clean()
hold()
area(2500,2500,2504,2500):forceCancel()
assert(not F.rowBusy(who))

-- Carried wheels roll with the ground covered, backwards too, and only then.
resets=0
who.fx,who.fy=1,0
hooks.OnPlayerUpdate(who)
for _=1,30 do now=now+16 hooks.OnPlayerUpdate(who) end
assert(resets==0,"standing still must not turn the wheels")
local order={}
local function roll(d)
    for _=1,80 do
        now,who.x=now+16,who.x+d
        local before=tiller.data.staticModel
        hooks.OnPlayerUpdate(who)
        if tiller.data.staticModel~=before then order[#order+1]=tonumber(tiller.data.staticModel:match("_(%d)$") or 0) end
    end
end
roll(.03)
assert(resets>=15 and resets<=22,"wheel rate "..resets)
for i=2,#order do assert(order[i]==(order[i-1]+1)%6) end
order={}
roll(-.03)
for i=3,#order do assert(order[i]==(order[i-1]-1)%6) end
tiller.data.FWLife=600
roll(.03)
assert(tiller.data.staticModel:find("^FW_Carry_PowerTiller.*_Scuffed$"))
tiller.data.FWLife=nil
local count=resets
who.vars.PerformingAction="Loot"
roll(.03)
assert(resets==count)
who.vars.PerformingAction=nil

-- The cursor: two clicks or one drag, any size, with fuel and wear limits.
ISBuildingObject={derive=function(_,n) return {Type=n} end}
hooks.OnGameStart()
local Cursor=ISFieldworksAreaCursor
function Cursor:init() end
function Cursor:setSprite(v) self.sprite=v end
local drawn=0
function Cursor:getFloorCursorSprite() return {RenderGhostTileColor=function() drawn=drawn+1 end} end
local cell,drag=getCell(),nil
function getCell() return {getGridSquare=cell.getGridSquare,setDrag=function(_,c) drag=c end} end
queue={}
F.startArea(who,tiller)
local c=drag
who.x,who.y=2600.5,2600.5
assert(c:isValid(square(2600,2600)))
c:create(2600,2600,0)
assert(c.anchor and drag==c and #queue==0)
assert(c:isValid(square(2659,2649)) and c.preview.count==3000)
c:render()
assert(drawn==2*60+2*48,"a huge field draws its outline")
assert(c.range==37 and c.short=="NoFuel")
local panel
F.cursorPanel=function(_,_,lines) panel=table.concat(lines,"|") end
c:drawPrompt(0,{})
assert(panel:find("AreaSize") and panel:find("AreaRange") and panel:find("AreaEnd"))
c:create(2659,2649,0)
assert(not drag and #queue==1 and #queue[1].runs==50)
queue[1]:forceCancel()
queue={}
F.startArea(who,tiller)
c=drag
c.isLeftDown=true
c:rotateMouse(2702,2701)
assert(c:isValid(square(2700,2700)) and c.preview.count==6)
c.isLeftDown,c.build=false,true
assert(c:isValid(square(2700,2700)))
c:create(2700,2700,0)
assert(not drag and #queue==1 and #queue[1].runs==2)
queue[1]:forceCancel()

-- Multiplayer: the client asks, only the server works the ground.
local sent={}
function sendClientCommand(p,module,command,args) sent[#sent+1]={module,command,args} end
function sendServerCommand(p,module,command,args) hooks.reply=args end
client=true
answer=function() return true,1,nil,"1" end
who.x,who.y=70.5,30.5
job=area(70,30,71,30)
run(job)
assert(job.over=="perform" and #sent==2 and #worked==0 and F.rowBusy(who))
client,server=false,true
who.x,who.y=69.5,30.5
hooks.OnClientCommand(sent[1][1],sent[1][2],who,sent[1][3])
assert(#worked==1 and hooks.reply.ok and hooks.reply.token==sent[1][3].token and hooks.reply.id==4)
for _,change in ipairs({{id=5},{x=1.5},{direction="1"},{snapshot=false}}) do
    local args={}
    for k,v in pairs(sent[2][3]) do args[k]=v end
    for k,v in pairs(change) do args[k]=v end
    hooks.OnClientCommand("Fieldworks","till",who,args)
    assert(#worked==1 and hooks.reply.ok==false)
end
who.left=nil
hooks.OnClientCommand("Fieldworks","till",who,sent[2][3])
assert(#worked==1 and hooks.reply.ok==false,"must be held in both hands")
hold()
hooks.OnClientCommand("Fieldworks","till",who,{})
hooks.OnClientCommand("Other","till",who,sent[2][3])
assert(#worked==1)
server=false
for i=1,2 do F.rowResult(who,sent[i][3].token,true,1,nil,"1") end

-- Park it facing the way it was pushed, then take hold of the same machine.
who.x,who.y,who.fx,who.fy=80.5,80.5,1,0
queue={}
F.putDown(who,tiller)
local park=queue[1]
assert(park.sq==square(81,80) and math.abs(park.x-.29)<.001 and park.turn==180 and not park.stopOnWalk)
square(81,80).refuses=true
assert(park:isValid() and not park:complete())
assert(who.right==tiller and inv:getItemById(71)==tiller,"a refused square must not lose the tool")
square(81,80).refuses=false
park.x=7
assert(not park:complete() and who.right==tiller)
park.x=.29
square(81,80).load=45
assert(not park:isValid())
square(81,80).load=0
assert(park:complete())
assert(not who.right and not who.left and not inv:getItemById(71) and #square(81,80).items==1)
assert(tiller.turn==180 and tiller.world.sent)
assert(not park:complete() and #square(81,80).items==1,"parked twice")
queue={}
F.takeFromGround(who,square(81,80),71)
local take=queue[1]
who.x=78.5
assert(not take:isValid() and not take:complete())
who.x=80.5
tiller.data.FWLife=200
client=true
assert(not take:complete())
client=false
assert(take:isValid() and take:complete())
assert(who.right==tiller and who.left==tiller and tiller.container==inv and #square(81,80).items==0)
assert(tiller.data.staticModel=="FW_Carry_PowerTiller_Rusty")
assert(#F.planArea(who,tiller,90,90,91,91,0).runs==2)
assert(not take:complete() and #inv.list==1,"taken twice")
-- Facing a wall it goes on the operator's own square. Four headings.
square(80,80).wall=square(81,80)
local sq,x,y=F.parkingSpot(who,tiller)
assert(sq==square(80,80) and x==.5 and y==.5)
square(80,80).wall=nil
for i,v in ipairs(F.directions) do
    who.fx,who.fy=v[1],v[2]
    local _,_,_,turn=F.parkingSpot(who,tiller)
    assert(math.abs(turn-(i-1)*90)<.001 or math.abs(turn-(i-1)*90-360)<.001,"heading "..i)
end
print("Held tiller: pose, fields of any size, wheels, area cursor, continuing, multiplayer requests, parking and taking hold passed")
