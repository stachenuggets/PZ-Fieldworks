if isClient() then return end
require "Fieldworks_Push"
require "Fieldworks_Action"
require "Fieldworks_Work"
local F=Fieldworks

local function whole(n) return type(n)=="number" and n==math.floor(n) end

-- One plot, asked for as the tines pass over it. F.work repeats every rule
-- about reach, soil, fuel, wear, safehouses and replays.
Events.OnClientCommand.Add(function(module,command,player,args)
    if module~="Fieldworks" or command~="till" or not player or type(args)~="table" then return end
    if type(args.token)~="string" or #args.token<1 or #args.token>64 then return end
    local item=F.heldTool(player)
    local ok,n,reason,indices=false,0,"Unavailable",""
    if item and item:getID()==args.id and type(args.snapshot)=="string"
            and whole(args.x) and whole(args.y) and whole(args.z) and whole(args.direction) then
        local sq=getCell():getGridSquare(args.x,args.y,args.z)
        if sq then ok,n,reason,indices=F.work(player,item,sq,args.direction,1,"",0,"carry",args.token,args.snapshot) end
    end
    F.reportRow(player,args.token,ok,n,reason,indices)
end)
