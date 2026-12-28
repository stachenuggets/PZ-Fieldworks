require "Fieldworks_Rows"
local F = Fieldworks

local function lineList(cursor,p)
    local lines={F.text("Count",p.count,p.length)}
    local cost=F.rowCost(p,cursor.cfg)
    if cost then lines[#lines+1]=cost end
    local groups,order={},{}
    for i=1,p.length do
        local reason=p.reason[i]
        if reason and reason~="Past" then
            if not groups[reason] then groups[reason]={} order[#order+1]=reason end
            local group=groups[reason]
            group[#group+1]=tostring(i)
        end
    end
    for _,reason in ipairs(order) do
        lines[#lines+1]=F.text("Spot",table.concat(groups[reason],", "),F.rowReason(reason))
    end
    if p.short and not groups[p.short] then lines[#lines+1]=F.rowReason(p.short) end
    if cursor.draw then
        lines[#lines+1]=F.text(cursor.anchor and "End" or "Start")
    elseif p.length>1 then
        lines[#lines+1]=F.text("Turn",getKeyName(getCore():getKey(KeybindId.ROTATE_BUILDING)))
    end
    return lines
end

local function drawPanel(ui,cursor,p,right,bottom,maxWidth)
    local font,tm=UIFont.Small,getTextManager()
    local height=tm:getFontHeight(font)+3
    local width,lines=0,{}
    -- Wrap on spaces instead of cutting through translated characters.
    for _,line in ipairs(lineList(cursor,p)) do
        local current=""
        for word in string.gmatch(line,"%S+") do
            local text=current=="" and word or current.." "..word
            local size=tm:MeasureStringX(font,text)
            if size>maxWidth and current~="" then
                lines[#lines+1]=current
                text=word
                size=tm:MeasureStringX(font,text)
            end
            current=text
            width=math.max(width,size)
        end
        lines[#lines+1]=current
    end
    local x,y=right-width-32,bottom-height*#lines-26
    ui:drawRect(x,y,width+20,height*#lines+14,.92,.045,.057,.05)
    for i,line in ipairs(lines) do
        if i==1 then
            ui:drawText(line,x+10,y+7,.81,1,.77,1,font)
        else
            ui:drawText(line,x+10,y+7+(i-1)*height,.96,.94,.86,1,font)
        end
    end
end

local colors={Ready={.31,.96,.52}, Skip={1,.72,.20}, Stop={1,.24,.12}}
local function symbol(p,i)
    if p.active[i] then return "Ready" end
    if p.cells[i] and p.reason[i]~="Path" then return "Skip" end
    return "Stop"
end

-- Register after the game creates the native building cursor class.
Events.OnGameStart.Add(function()
    ISFieldworksCursor=ISBuildingObject:derive("ISFieldworksCursor")
    local Cursor=ISFieldworksCursor

    function Cursor:new(player,item,length,cfg)
        local o=setmetatable({},self)
        self.__index=self
        o:init()
        o.character,o.player=player,player:getPlayerNum()
        o.item,o.kind,o.cfg=item,F.kind(item),cfg
        o.draw,o.length=length==0,math.max(1,length)
        o.name=F.text(cfg.mulch and "Mulch" or o.kind)
        o.noNeedHammer,o.skipBuildAction,o.skipWalk2=true,true,true
        o:setSprite("media/ui/FloorTileCursor2x.png")
        o.northSprite,o.eastSprite,o.southSprite=o.sprite,o.sprite,o.sprite
        -- B42's ISEquippedItem delegates its per-player prompt to this cursor.
        o.isPlace3DCursor=true
        o.refreshAt=0
        return o
    end

    function Cursor:rotateMouse(x,y)
        if not self.draw then return ISBuildingObject.rotateMouse(self,x,y) end
        self.endX,self.endY=x,y
    end

    function Cursor:dimensions(square)
        local first=self.anchor or square
        if self.draw then
            local x,y=self.endX or square:getX(),self.endY or square:getY()
            self.nSprite,self.length=F.rowExtent(first:getX(),first:getY(),x,y,F.rowLimit(self.kind))
        end
        return first
    end

    function Cursor:isValid(square)
        if not square or not F.owned(self.character,self.item) then self.preview=nil return false end
        if not self.isLeftDown and not self.build then self.endX,self.endY=nil,nil end
        local now=getTimestampMs()
        if now>=self.refreshAt then
            self.budget=F.rowBudget(self.character,self.item,self.cfg)
            self.refreshAt=now+300
        end
        local first=self:dimensions(square)
        local p=F.planRow(self.character,self.item,first,self.nSprite,self.length,self.cfg,self.budget)
        self.preview=p
        if self.draw and not self.anchor and p.length==1 then return p.cells[1]~=nil end
        return p.count>0
    end

    function Cursor:render(x,y,z,square)
        local p=self.preview
        if not p then return end
        local v,sprite=F.directions[p.direction],self:getFloorCursorSprite()
        x,y,z=p.first:getX(),p.first:getY(),p.first:getZ()
        for i=1,p.length do
            local color=colors[symbol(p,i)]
            sprite:RenderGhostTileColor(x+v[1]*(i-1),y+v[2]*(i-1),z,
                color[1],color[2],color[3],i==1 and .93 or .76)
        end
    end

    function Cursor:drawPrompt(num,ui)
        local p=self.preview
        if not p or num~=self.player then return end
        local left,top=getPlayerScreenLeft(num),getPlayerScreenTop(num)
        local width,height=getPlayerScreenWidth(num),getPlayerScreenHeight(num)
        local ox,oy=ui:getAbsoluteX(),ui:getAbsoluteY()
        local v,z=F.directions[p.direction],p.first:getZ()
        local size=math.min(30,math.max(16,math.floor(24/getCore():getZoom(num))))
        for i=1,p.length do
            local x=p.first:getX()+v[1]*(i-1)+.5
            local y=p.first:getY()+v[2]*(i-1)+.5
            local sx=isoToScreenX(num,x,y,z)-size/2
            local sy=isoToScreenY(num,x,y,z)-size/2
            if sx>=left and sy>=top and sx+size<=left+width and sy+size<=top+height then
                local icon=getTexture("media/ui/FW_"..symbol(p,i)..".png")
                if icon then ui:drawTextureScaled(icon,sx-ox,sy-oy,size,size,1,1,1,1) end
            end
        end
        local bottom=top+height
        local hotbar=getPlayerHotbar and getPlayerHotbar(num)
        if hotbar and hotbar:isReallyVisible() and hotbar:getRight()>left+width-472 then
            bottom=math.min(bottom,hotbar:getY())
        end
        drawPanel(ui,self,p,left+width-ox,bottom-oy,math.min(width-48,440))
    end

    function Cursor:renderOpaqueObjectsInWorld(x,y,z,square)
        local p=self.preview
        if square and p then
            local first=p.first
            Render3DItem(self.item,first,first:getX()+.5,first:getY()+.5,first:getZ(),90*(p.direction-1))
        end
    end

    function Cursor:create(x,y,z)
        local sq=getCell():getGridSquare(x,y,z)
        if not sq or not self.preview then return end
        local first=self:dimensions(sq)
        if self.draw and not self.anchor and self.length==1 then
            self.anchor=first
            self.endX,self.endY=nil,nil
            return
        end
        if F.queueRow(self.character,self.item,first,self.nSprite,self.length,self.cfg) then
            getCell():setDrag(nil,self.player)
        end
    end
end)
