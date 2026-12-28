-- Choose a rectangle of any size and work it in back-and-forth lanes.
require "Fieldworks_Push"
require "Fieldworks_Plan"
require "Fieldworks_Rows"
local F=Fieldworks

-- "ready" is worked, "pass" may be walked over, "stop" is gone around.
local function classify(player,kind,x,y,z)
    local sq=getCell():getGridSquare(x,y,z)
    if not sq then return {state="stop",reason="Unavailable"} end
    local reason=F.obstruction(player,sq)
    if reason then return {sq=sq,state="stop",reason=reason} end
    local ok,why=F.inspect(kind,sq,player)
    if ok then return {sq=sq,state="ready"} end
    local farming=isClient() and CFarmingSystem or SFarmingSystem
    local plant=farming and farming.instance and farming.instance:getLuaObjectOnSquare(sq)
    -- Fresh furrows can be crossed. Never push a machine through a crop.
    if why=="Blocked" or (plant and plant.state~="plow") then return {sq=sq,state="stop",reason=why} end
    return {sq=sq,state="pass",reason=why}
end

local function roomBehind(first,v)
    local sq=getCell():getGridSquare(first:getX()-v[1],first:getY()-v[2],first:getZ())
    if not sq or not sq:getFloor() or not sq:canStand() or sq:HasTree() or sq:HasStairs()
            or sq:isVehicleIntersecting() or sq:isSomethingTo(first) then return false end
    local farming=isClient() and CFarmingSystem or SFarmingSystem
    local plant=farming.instance:getLuaObjectOnSquare(sq)
    return not plant or plant.state=="plow"
end

-- cache keeps unchanged tiles between preview frames. Leave it out to look afresh.
function F.planArea(player,item,x1,y1,x2,y2,z,cache)
    local kind=F.kind(item)
    x1,x2,y1,y2=math.min(x1,x2),math.max(x1,x2),math.min(y1,y2),math.max(y1,y2)
    local p={x1=x1,y1=y1,x2=x2,y2=y2,z=z,width=x2-x1+1,height=y2-y1+1,runs={},count=0,cells={}}
    cache=cache or {}
    local function cell(x,y)
        local key=x..","..y
        local c=cache[key]
        if not c then c=classify(player,kind,x,y,z) c.x,c.y=x,y cache[key]=c end
        return c
    end
    -- Lanes follow the longer side and begin at the corner nearest the player.
    local flat=p.width>=p.height
    local px,py=player:getX(),player:getY()
    local right,down=px<=(x1+x2+1)/2,py<=(y1+y2+1)/2
    local forward,lane,lanes,length
    if flat then forward,lane,lanes,length=right,down,p.height,p.width
    else forward,lane,lanes,length=down,right,p.width,p.height end
    for l=1,lanes do
        local across=lane and l-1 or lanes-l
        local direction=flat and (forward and 3 or 1) or (forward and 4 or 2)
        local v=F.directions[direction]
        local run,prev,used
        for n=1,length do
            local along=forward and n-1 or length-n
            local c=flat and cell(x1+along,y1+across) or cell(x1+across,y1+along)
            p.cells[#p.cells+1]=c
            if c.state=="stop" or (prev and prev:isSomethingTo(c.sq)) then run=nil end
            if c.state=="ready" then
                if not run then
                    run={direction=direction,steps={},behind=roomBehind(c.sq,v)}
                    p.runs[#p.runs+1]=run
                end
                run.steps[#run.steps+1]={x=c.x,y=c.y,z=z}
                p.count,used=p.count+1,true
            end
            prev=c.state~="stop" and c.sq or nil
        end
        if used then forward=not forward end
    end
    return p
end

-- How far the tank, cans, tines and frame will go, and what gives out first.
function F.areaRange(player,item,p)
    local gear,b=F.gear(item),F.rowBudget(player,item,{})
    local life,edge=gear.life,gear.edge
    local n=0
    for _,c in ipairs(p.cells) do
        if c.state=="ready" then
            if n>=b.fuel then return n,"NoFuel" end
            if edge<=0 then return n,"Dull" end
            if life<=0 then return n,"Broken" end
            local wl,we=F.gearWear(item,c.sq)
            life,edge,n=life-wl,edge-we,n+1
        end
    end
    return n
end

local tints={ready={.31,.96,.52},pass={1,.72,.20},stop={1,.24,.12}}
local FULL=1600 -- above this only the outline is drawn, so huge fields stay smooth

Events.OnGameStart.Add(function()
    ISFieldworksAreaCursor=ISBuildingObject:derive("ISFieldworksAreaCursor")
    local Cursor=ISFieldworksAreaCursor

    function Cursor:new(player,item)
        local o=setmetatable({},self)
        self.__index=self
        o:init()
        o.character,o.player,o.item=player,player:getPlayerNum(),item
        o.name=F.text("PlowArea")
        o.noNeedHammer,o.skipBuildAction,o.skipWalk2=true,true,true
        o:setSprite("media/ui/FloorTileCursor2x.png")
        o.northSprite,o.eastSprite,o.southSprite=o.sprite,o.sprite,o.sprite
        o.isPlace3DCursor=true
        return o
    end

    function Cursor:rotateMouse(x,y) self.endX,self.endY=x,y end

    function Cursor:corners(square)
        local a=self.anchor or {x=square:getX(),y=square:getY(),z=square:getZ()}
        return a.x,a.y,self.endX or square:getX(),self.endY or square:getY(),a.z
    end

    function Cursor:isValid(square)
        if not square or not F.owned(self.character,self.item) then self.preview=nil return false end
        if not self.isLeftDown and not self.build then self.endX,self.endY=nil,nil end
        local x1,y1,x2,y2,z=self:corners(square)
        local key=table.concat({x1,y1,x2,y2,z},",")
        local now=getTimestampMs()
        if not self.cache or now>=self.refreshAt then self.cache,self.key={},nil end
        if key~=self.key then
            if not self.key then
                -- Look at the ground again less often the more of it there is.
                self.refreshAt=now+math.max(600,2*(math.abs(x2-x1)+1)*(math.abs(y2-y1)+1))
            end
            self.key=key
            self.preview=F.planArea(self.character,self.item,x1,y1,x2,y2,z,self.cache)
            self.range,self.short=F.areaRange(self.character,self.item,self.preview)
        end
        if not self.anchor and x1==x2 and y1==y2 then return true end
        return self.preview.count>0
    end

    function Cursor:render()
        local p=self.preview
        if not p then return end
        local sprite,all=self:getFloorCursorSprite(),#p.cells<=FULL
        for _,c in ipairs(p.cells) do
            if all or c.x==p.x1 or c.x==p.x2 or c.y==p.y1 or c.y==p.y2 then
                local t=tints[c.state]
                sprite:RenderGhostTileColor(c.x,c.y,p.z,t[1],t[2],t[3],.7)
            end
        end
    end

    function Cursor:drawPrompt(num,ui)
        local p=self.preview
        if not p or num~=self.player then return end
        local lines={F.text("AreaSize",p.width,p.height),F.text("AreaPlots",p.count)}
        lines[#lines+1]=F.text("Fuel",math.floor(p.count*F.cost("PowerTiller")*1000+.5))
        if self.short then lines[#lines+1]=F.text("AreaRange",self.range,F.rowReason(self.short)) end
        lines[#lines+1]=F.text(self.anchor and "AreaEnd" or "AreaStart")
        F.cursorPanel(num,ui,lines)
    end

    function Cursor:renderOpaqueObjectsInWorld() end

    function Cursor:create(x,y,z)
        local sq=getCell():getGridSquare(x,y,z)
        if not sq or not self.preview then return end
        local x1,y1,x2,y2,level=self:corners(sq)
        if not self.anchor and x1==x2 and y1==y2 then
            self.anchor={x=x1,y=y1,z=level}
            self.endX,self.endY,self.key=nil,nil,nil
            return
        end
        if F.queueArea(self.character,self.item,{x1=x1,y1=y1,x2=x2,y2=y2,z=level}) then
            getCell():setDrag(nil,self.player)
        end
    end
end)

function F.startArea(player,item)
    if not F.owned(player,item) then return end
    if F.rowBusy(player) then HaloTextHelper.addText(player,F.text("Pending")) return end
    getCell():setDrag(ISFieldworksAreaCursor:new(player,item),player:getPlayerNum())
end
