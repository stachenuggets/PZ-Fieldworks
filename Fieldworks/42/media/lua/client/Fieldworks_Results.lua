require "Fieldworks_Rows"
Events.OnServerCommand.Add(function(module,command,args)
    if module~="Fieldworks" or command~="rowResult" or not args then return end
    for i=0,getNumActivePlayers()-1 do
        local player=getSpecificPlayer(i)
        if player and player:getOnlineID()==args.id then
            Fieldworks.rowResult(player,args.token,args.ok,args.worked,args.reason,args.indices)
            return
        end
    end
end)
